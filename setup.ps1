# Instala el SDK de Android minimo en %LOCALAPPDATA%\Android\Sdk y crea el emulador "apkrun". Se ejecuta una sola vez.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'  # en PowerShell 5.1 la barra de progreso hace Invoke-WebRequest ~100x mas lento
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
$bin = "$sdk\cmdline-tools\latest\bin"
$img = 'system-images;android-34;google_apis_playstore;x86_64'

if (-not (Test-Path "$bin\sdkmanager.bat")) {
    $zip = "$env:TEMP\cmdline-tools.zip"
    Invoke-WebRequest -UseBasicParsing https://dl.google.com/android/repository/commandlinetools-win-13114758_latest.zip -OutFile $zip
    Expand-Archive $zip "$sdk\tmp" -Force
    New-Item -ItemType Directory -Force "$sdk\cmdline-tools" | Out-Null
    Move-Item "$sdk\tmp\cmdline-tools" "$sdk\cmdline-tools\latest"
    Remove-Item "$sdk\tmp", $zip -Recurse -Force
}

# Las licencias de Google las acepta el usuario: responde "y" a cada una.
& "$bin\sdkmanager.bat" --licenses
& "$bin\sdkmanager.bat" platform-tools emulator 'build-tools;34.0.0' $img
# sdkmanager devuelve 0 aunque se salte paquetes por licencias no aceptadas, asi que se comprueba lo instalado.
foreach ($p in 'platform-tools\adb.exe', 'emulator\emulator.exe', 'build-tools\34.0.0\aapt2.exe', 'system-images\android-34\google_apis_playstore\x86_64') {
    if (-not (Test-Path "$sdk\$p")) { throw "Falta $p. Vuelve a ejecutar setup.ps1 y acepta las licencias." }
}

"no" | & "$bin\avdmanager.bat" create avd -n apkrun -k $img -d pixel_6 --force
if ($LASTEXITCODE) { throw "avdmanager fallo (codigo $LASTEXITCODE)" }
# Permite escribir con el teclado de la PC dentro de las apps.
Add-Content "$env:USERPROFILE\.android\avd\apkrun.avd\config.ini" 'hw.keyboard=yes'

# Doble clic en un .apk lo abre con apkrun.py; si falla, la ventana queda abierta para leer el error.
$python = (Get-Command python).Source
$cmd = "cmd /c `"`"$python`" `"$PSScriptRoot\apkrun.py`" `"%1`" || pause`""
New-Item -Force 'HKCU:\Software\Classes\.apk' -Value 'apkrun.apk' | Out-Null
New-Item -Force 'HKCU:\Software\Classes\apkrun.apk\shell\open\command' -Value $cmd | Out-Null
Set-ItemProperty 'HKCU:\Software\Classes\apkrun.apk' -Name '(default)' -Value 'Aplicacion Android'

# Acceso directo "apkrun" en el menu Inicio: abre la ventana sin consola.
$lnk = (New-Object -ComObject WScript.Shell).CreateShortcut("$env:APPDATA\Microsoft\Windows\Start Menu\Programs\apkrun.lnk")
$lnk.TargetPath = Join-Path (Split-Path $python) 'pythonw.exe'
$lnk.Arguments = "`"$PSScriptRoot\apkrun.py`""
$lnk.WorkingDirectory = $PSScriptRoot
$lnk.Save()

& "$sdk\emulator\emulator.exe" -accel-check
"Listo. Uso: python $PSScriptRoot\apkrun.py C:\ruta\app.apk"
