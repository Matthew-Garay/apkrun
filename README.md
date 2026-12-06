# apkrun

Abre apps de Android (.apk) en Windows con doble clic, usando el emulador oficial de Android.

## Instalación (una vez)

Requisitos: Windows con virtualización activa, Python 3 y Java 17+.

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
```

Descarga el SDK de Android (~2 GB) en `%LOCALAPPDATA%\Android\Sdk`, crea el emulador `apkrun` (Android 14 con Google Play) y asocia los `.apk` a apkrun para tu usuario.

## Uso

- **Ventana:** abre "apkrun" desde el menú Inicio (o `python apkrun.py`). "Instalar APK..." instala y abre un APK; la lista muestra tus apps instaladas y se abren con doble clic o Enter.
- **Doble clic en un `.apk`**, o `python apkrun.py C:\ruta\app.apk`: lo instala y lo abre.

Arranca Android si hace falta (la primera vez tarda unos minutos).

## Pruebas

```powershell
python test_apkrun.py
```

## Limitaciones

- Solo `.apk` sueltos; `.xapk` / `.apks` (APKs divididos) no.
- Apps con detección de emulador (algunos bancos, juegos con anti-trampas) pueden no funcionar.
- Para quitar el doble clic: borrar la clave `HKCU\Software\Classes\.apk`.
