"""Instala y abre un APK en el emulador Android "apkrun" (creado por setup.ps1).

Uso: python apkrun.py C:\\ruta\\app.apk
"""
import glob
import os
import subprocess
import sys
import time

SDK = os.path.join(os.environ["LOCALAPPDATA"], "Android", "Sdk")
ADB = os.path.join(SDK, "platform-tools", "adb.exe")
EMULATOR = os.path.join(SDK, "emulator", "emulator.exe")
BOOT_TIMEOUT = 300  # segundos; el primer arranque es el mas lento


def adb(*args, timeout=120):
    return subprocess.run([ADB, *args], capture_output=True, text=True, timeout=timeout)


def package_name(apk):
    aapt2 = sorted(glob.glob(os.path.join(SDK, "build-tools", "*", "aapt2.exe")))[-1]
    return subprocess.run([aapt2, "dump", "packagename", apk],
                          capture_output=True, text=True, check=True).stdout.strip()


def ensure_emulator():
    if "\tdevice" in adb("devices").stdout:
        return
    print("Arrancando Android...")
    subprocess.Popen([EMULATOR, "-avd", "apkrun"], creationflags=subprocess.DETACHED_PROCESS)
    deadline = time.time() + BOOT_TIMEOUT
    while adb("shell", "getprop", "sys.boot_completed").stdout.strip() != "1":
        if time.time() > deadline:
            sys.exit("El emulador no termino de arrancar. Prueba: emulator -avd apkrun")
        time.sleep(2)


def main():
    # shortcut: solo .apk sueltos, no .xapk/.apks (APKs divididos); usar "adb install-multiple" si hace falta.
    if len(sys.argv) != 2 or not sys.argv[1].lower().endswith(".apk") or not os.path.isfile(sys.argv[1]):
        sys.exit(__doc__)
    if not os.path.isfile(ADB):
        sys.exit("Falta el SDK de Android. Ejecuta primero setup.ps1")
    apk = os.path.abspath(sys.argv[1])
    pkg = package_name(apk)
    ensure_emulator()
    print(f"Instalando {pkg}...")
    result = adb("install", "-r", apk, timeout=600)
    if "Success" not in result.stdout:
        sys.exit(f"No se pudo instalar:\n{result.stdout}{result.stderr}")
    adb("shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")
    print("Abierto.")


if __name__ == "__main__":
    main()
