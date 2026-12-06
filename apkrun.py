"""Instala y abre apps de Android en el emulador "apkrun" (creado por setup.ps1).

Uso:
  python apkrun.py               abre la ventana
  python apkrun.py app.apk       instala y abre el APK (lo usa el doble clic)
"""
import glob
import json
import os
import re
import subprocess
import sys
import threading
import time

SDK = os.path.join(os.environ["LOCALAPPDATA"], "Android", "Sdk")
ADB = os.path.join(SDK, "platform-tools", "adb.exe")
EMULATOR = os.path.join(SDK, "emulator", "emulator.exe")
BOOT_TIMEOUT = 300  # segundos; el primer arranque es el mas lento
NO_WINDOW = subprocess.CREATE_NO_WINDOW  # que adb no abra consolas desde la ventana
LABELS = os.path.join(os.environ["APPDATA"], "apkrun", "labels.json")  # nombre real de cada app instalada


class ApkError(Exception):
    pass


def adb(*args, timeout=120):
    return subprocess.run([ADB, *args], capture_output=True, text=True, timeout=timeout,
                          creationflags=NO_WINDOW)


def parse_badging(output):
    """Saca (paquete, nombre visible) de 'aapt2 dump badging'. El nombre puede faltar."""
    pkg = re.search(r"^package: name='([^']+)'", output, re.M)
    label = re.search(r"^application-label:'([^']*)'", output, re.M)
    return (pkg.group(1) if pkg else None), (label.group(1) if label and label.group(1) else None)


def apk_info(apk):
    aapt2 = sorted(glob.glob(os.path.join(SDK, "build-tools", "*", "aapt2.exe")))[-1]
    result = subprocess.run([aapt2, "dump", "badging", apk], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    pkg, label = parse_badging(result.stdout)
    if not pkg:
        raise ApkError(f"Este archivo no es un APK válido:\n{result.stderr.strip()}")
    return pkg, label


def load_labels():
    try:
        with open(LABELS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_label(pkg, label):
    labels = load_labels()
    labels[pkg] = label
    os.makedirs(os.path.dirname(LABELS), exist_ok=True)
    with open(LABELS, "w", encoding="utf-8") as f:
        json.dump(labels, f, ensure_ascii=False, indent=1)


def ensure_emulator(status=print):
    if not os.path.isfile(ADB):
        raise ApkError("Falta el SDK de Android. Ejecuta primero setup.ps1")
    if "\tdevice" in adb("devices").stdout:
        return
    status("Arrancando Android (la primera vez tarda unos minutos)...")
    subprocess.Popen([EMULATOR, "-avd", "apkrun"], creationflags=subprocess.DETACHED_PROCESS)
    deadline = time.time() + BOOT_TIMEOUT
    # boot_completed llega antes de que el gestor de paquetes acepte instalaciones; se esperan ambos.
    while (adb("shell", "getprop", "sys.boot_completed").stdout.strip() != "1"
           or not adb("shell", "pm", "path", "android").stdout.startswith("package:")):
        if time.time() > deadline:
            raise ApkError("Android no terminó de arrancar en 5 minutos. Cierra la ventana del emulador "
                           "y vuelve a intentarlo.")
        time.sleep(2)


def open_app(pkg):
    adb("shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")


def install_and_open(apk, status=print):
    # shortcut: solo .apk sueltos, no .xapk/.apks (APKs divididos); usar "adb install-multiple" si hace falta.
    if not apk.lower().endswith(".apk") or not os.path.isfile(apk):
        raise ApkError(f"Elige un archivo .apk que exista: {apk}")
    pkg, label = apk_info(apk)
    ensure_emulator(status)
    status(f"Instalando {label or pkg}...")
    result = adb("install", "-r", apk, timeout=600)
    if "Success" not in result.stdout:
        raise ApkError(f"No se pudo instalar:\n{result.stdout}{result.stderr}")
    if label:
        save_label(pkg, label)
    open_app(pkg)
    return pkg


def parse_packages(output):
    """Convierte la salida de 'pm list packages' en una lista ordenada de nombres."""
    return sorted(line.split(":", 1)[1].strip() for line in output.splitlines() if line.startswith("package:"))


def installed_apps():
    return parse_packages(adb("shell", "pm", "list", "packages", "-3").stdout)


GENERIC_SEGMENTS = {"android", "app", "apps", "mobile", "client", "main", "free", "pro", "lite"}
TILE_COLORS = ["#1F7A55", "#2F5D9E", "#A0522D", "#6B4FA0", "#A0457A", "#2E7D86", "#C27C0E", "#B3403A"]


def friendly_name(pkg):
    """Nombre aproximado por la marca: com.spotify.music -> Spotify. Solo para apps sin nombre guardado,
    porque adb no da el nombre visible sin bajar el APK."""
    parts = pkg.split(".")
    parts = [p for p in (parts[1:] if len(parts) > 1 else parts) if p.lower() not in GENERIC_SEGMENTS]
    return (parts[0] if parts else pkg).replace("_", " ").title()


def display_name(pkg, labels):
    return labels.get(pkg) or friendly_name(pkg)


def tile_color(pkg):
    return TILE_COLORS[sum(map(ord, pkg)) % len(TILE_COLORS)]  # estable entre ejecuciones, a diferencia de hash()


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    BG, SURFACE, INK, MUTED, ACCENT, ACCENT_DARK, LINE, SELECT = (
        "#EEF1F0", "#FFFFFF", "#1B2421", "#5C6B66", "#1F7A55", "#17603F", "#D5DCD9", "#D7EBE2")
    TEXT, DISPLAY = "Segoe UI Variable Text", "Segoe UI Variable Display"

    try:  # texto nitido en pantallas con escalado (125%, 150%...); sin esto Windows estira la ventana
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    scale = root.winfo_fpixels("1i") / 96  # 1.0 al 100%, 1.5 al 150%

    def px(n):
        return round(n * scale)

    root.title("apkrun")
    root.geometry(f"{px(460)}x{px(560)}")
    root.minsize(px(360), px(420))
    root.configure(bg=BG)

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=INK, font=(TEXT, 10))
    style.configure("Title.TLabel", font=(DISPLAY, 17, "bold"))
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Empty.TLabel", background=SURFACE, foreground=MUTED, font=(TEXT, 11), justify="center")
    style.configure("TButton", padding=(14, 7), background=SURFACE, bordercolor=LINE, focuscolor=ACCENT)
    style.map("TButton", background=[("active", SELECT), ("disabled", BG)], foreground=[("disabled", MUTED)])
    style.configure("Accent.TButton", background=ACCENT, foreground="#FFFFFF", bordercolor=ACCENT,
                    font=(TEXT, 10, "bold"))
    style.map("Accent.TButton", background=[("active", ACCENT_DARK), ("disabled", LINE)],
              foreground=[("disabled", MUTED)])
    style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE, foreground=INK,
                    rowheight=px(44), font=(TEXT, 11), borderwidth=0)
    style.map("Treeview", background=[("selected", SELECT)], foreground=[("selected", INK)])
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])  # sin borde 3D
    style.configure("TProgressbar", background=ACCENT, troughcolor=LINE, bordercolor=BG, thickness=4)
    style.configure("Vertical.TScrollbar", background=LINE, troughcolor=SURFACE, bordercolor=SURFACE,
                    arrowcolor=MUTED, lightcolor=LINE, darkcolor=LINE, gripcount=0)

    # Encabezado: titulo, contador y la accion principal.
    header = ttk.Frame(root, padding=(20, 18, 20, 10))
    header.pack(fill="x")
    ttk.Label(header, text="Tus apps de Android", style="Title.TLabel").grid(row=0, column=0, sticky="w")
    count = tk.StringVar(value="Buscando apps...")
    ttk.Label(header, textvariable=count, style="Muted.TLabel").grid(row=1, column=0, sticky="w")
    install_btn = ttk.Button(header, text="Instalar APK", style="Accent.TButton")
    install_btn.grid(row=0, column=1, rowspan=2, sticky="e")
    header.columnconfigure(0, weight=1)

    # El pie se coloca antes que la lista para que nunca quede cortado al achicar la ventana.
    statusbar = ttk.Frame(root, padding=(20, 8, 20, 16))
    statusbar.pack(side="bottom", fill="x")
    progress = ttk.Progressbar(statusbar, mode="indeterminate", length=px(120))
    status = tk.StringVar(value="")
    ttk.Label(statusbar, textvariable=status, style="Muted.TLabel", wraplength=px(400)).pack(side="left")

    footer = ttk.Frame(root, padding=(20, 10, 20, 0))
    footer.pack(side="bottom", fill="x")
    selected = tk.StringVar()
    ttk.Label(footer, textvariable=selected, style="Muted.TLabel").pack(side="left")
    refresh_btn = ttk.Button(footer, text="Actualizar")
    refresh_btn.pack(side="right")
    open_btn = ttk.Button(footer, text="Abrir", state="disabled")
    open_btn.pack(side="right", padx=(0, 8))

    # Lista de apps sobre una superficie blanca con borde fino.
    card = tk.Frame(root, bg=SURFACE, highlightthickness=1, highlightbackground=LINE)
    card.pack(fill="both", expand=True, padx=20)
    apps = ttk.Treeview(card, show="tree", selectmode="browse")
    apps.column("#0", stretch=True)
    scroll = ttk.Scrollbar(card, orient="vertical", command=apps.yview)

    def autoscroll(first, last):
        """Muestra la barra de desplazamiento solo cuando la lista no cabe."""
        if float(first) <= 0 and float(last) >= 1:
            scroll.pack_forget()
        else:
            scroll.pack(side="right", fill="y", before=apps)
        scroll.set(first, last)

    apps.configure(yscrollcommand=autoscroll)
    apps.pack(side="left", fill="both", expand=True, padx=6, pady=6)
    empty = ttk.Label(card, style="Empty.TLabel",
                      text="Aún no hay apps instaladas.\nUsa Instalar APK para agregar la primera.")

    tiles = {}
    labels = {}
    SIZE, RADIUS = px(24), px(6)

    def tile(color):
        """Cuadro de color con esquinas redondeadas, como un icono de app."""
        if color not in tiles:
            img = tk.PhotoImage(width=SIZE, height=SIZE)
            img.put(color, to=(0, 0, SIZE, SIZE))
            for x in range(RADIUS):
                for y in range(RADIUS):
                    if (RADIUS - x - 0.5) ** 2 + (RADIUS - y - 0.5) ** 2 > RADIUS ** 2:
                        for cx, cy in ((x, y), (SIZE - 1 - x, y), (x, SIZE - 1 - y), (SIZE - 1 - x, SIZE - 1 - y)):
                            img.transparency_set(cx, cy, True)
            tiles[color] = img
        return tiles[color]

    def name(pkg):
        return display_name(pkg, labels)

    def set_status(text):
        root.after(0, status.set, text)

    def set_busy(busy):
        for b in (install_btn, refresh_btn):
            b.config(state="disabled" if busy else "normal")
        open_btn.config(state="disabled" if busy or not apps.selection() else "normal")
        if busy:
            progress.pack(side="right")
            progress.start(12)
        else:
            progress.stop()
            progress.pack_forget()

    def run_in_background(work, done_text):
        """Ejecuta work() sin congelar la ventana y muestra el resultado o el error."""
        def worker():
            try:
                result = work()
                set_status(done_text(result) if callable(done_text) else done_text)
            except (ApkError, subprocess.TimeoutExpired, OSError) as e:
                set_status("No se pudo completar. Revisa el mensaje.")
                root.after(0, messagebox.showerror, "apkrun", str(e))
            finally:
                root.after(0, set_busy, False)
        set_busy(True)
        threading.Thread(target=worker, daemon=True).start()

    def fill_list(pkgs):
        labels.clear()
        labels.update(load_labels())
        apps.delete(*apps.get_children())
        for p in sorted(pkgs, key=lambda p: name(p).lower()):
            apps.insert("", "end", iid=p, text="   " + name(p), image=tile(tile_color(p)))
        count.set("1 app instalada" if len(pkgs) == 1 else f"{len(pkgs)} apps instaladas")
        if pkgs:
            empty.place_forget()
        else:
            empty.place(relx=0.5, rely=0.45, anchor="center")
        on_select()

    def on_select(_event=None):
        sel = apps.selection()
        selected.set(sel[0] if sel else "")
        open_btn.config(state="normal" if sel and str(install_btn["state"]) != "disabled" else "disabled")

    def refresh():
        def work():
            ensure_emulator(set_status)
            set_status("Buscando apps...")
            pkgs = installed_apps()
            root.after(0, fill_list, pkgs)
        run_in_background(work, "Listo.")

    def install():
        apk = filedialog.askopenfilename(title="Elige un APK", filetypes=[("Apps de Android", "*.apk")])
        if apk:
            def work():
                pkg = install_and_open(apk, set_status)
                root.after(0, fill_list, installed_apps())
                return pkg
            run_in_background(work, lambda pkg: f"Abriste {name(pkg)}.")

    def open_selected(_event=None):
        sel = apps.selection()
        if sel and str(open_btn["state"]) != "disabled":
            pkg = sel[0]
            set_status(f"Abriendo {name(pkg)}...")
            run_in_background(lambda: open_app(pkg), f"Abriste {name(pkg)}.")

    install_btn.config(command=install)
    refresh_btn.config(command=refresh)
    open_btn.config(command=open_selected)
    apps.bind("<<TreeviewSelect>>", on_select)
    apps.bind("<Double-Button-1>", open_selected)
    apps.bind("<Return>", open_selected)
    install_btn.focus_set()
    root.after(100, refresh)
    root.mainloop()


def main():
    if len(sys.argv) == 1:
        gui()
    elif len(sys.argv) == 2:
        try:
            print(f"Abierto: {install_and_open(os.path.abspath(sys.argv[1]))}")
        except ApkError as e:
            sys.exit(str(e))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
