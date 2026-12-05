# apkrun

Abre apps de Android (.apk) en Windows con doble clic, usando el emulador oficial de Android.

## Instalación (una vez)

Requisitos: Windows con virtualización activa, Python 3 y Java 17+.

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
```

Descarga el SDK de Android (~2 GB) en `%LOCALAPPDATA%\Android\Sdk`, crea el emulador `apkrun` (Android 14 con Google Play) y asocia los `.apk` a apkrun para tu usuario.

## Uso

Doble clic en un `.apk`, o:

```powershell
python apkrun.py C:\ruta\app.apk
```

Arranca Android si hace falta, instala el APK y lo abre.

## Limitaciones

- Solo `.apk` sueltos; `.xapk` / `.apks` (APKs divididos) no.
- Apps con detección de emulador (algunos bancos, juegos con anti-trampas) pueden no funcionar.
- Para quitar el doble clic: borrar la clave `HKCU\Software\Classes\.apk`.
