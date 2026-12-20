import tkinter as tk
from tkinter import ttk, messagebox

from pathlib import Path

import json
import subprocess
import re
import socket
import os
import getpass
import time
import urllib.request
from urllib.parse import urlparse

########################################################
# CONSTANTS
########################################################

DIALOG_WIDTH = 420
DIALOG_HEIGHT = 270

STATUS_OK = "#0a7d2c"
STATUS_ERROR = "#c0392b"

########################################################
# STATE
########################################################

SUDO_PASSWORD = None

# Samba: extra options of each share are kept as they are when saving
SHARE_OPTS = {}

# Save buttons stay disabled until something is changed
btn_save_samba = None
btn_save_conky = None


def set_save_state(button, dirty):

    if button is None:
        return

    if dirty:
        button.state(["!disabled"])
    else:
        button.state(["disabled"])

GLOBAL_BODY = None

DEFAULT_GLOBAL_BODY = """
workgroup = WORKGROUP
server string = Linux Home Server

security = user
map to guest = never

min protocol = SMB2
"""

FILEBROWSER_SERVICE = "filebrowser"
FILEBROWSER_PORT = 8080
MONITOR_SERVICE = "monitor"
MONITOR_PORT = 8181

MONITOR_INSTALL_DIR = Path.home() / "Monitor"
MONITOR_VENV_DIR = MONITOR_INSTALL_DIR / ".venv"
MONITOR_API_PATH = MONITOR_INSTALL_DIR / "api.py"
MONITOR_WEB_DIR = MONITOR_INSTALL_DIR / "web"
MONITOR_WEB_BAT_PATH = MONITOR_INSTALL_DIR / "web.bat"
MONITOR_SERVICE_UNIT_PATH = "/etc/systemd/system/monitor.service"
MONITOR_INSTALL_STEPS = 10

MONITOR_WEB_BAT_TEMPLATE = (
    '@echo off\r\n'
    'start "" "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" '
    '--app="http://{host}:8181/monitor" --kiosk\r\n'
)

MONITOR_API_PY = '''from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, HTMLResponse
from contextlib import asynccontextmanager
import uvicorn, psutil, socket, subprocess, platform, os, time, re, threading
from datetime import timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_INTERVAL = 1.0          # seconds between CPU / network samples


# ============================================================
# BACKGROUND SAMPLER (CPU % and network speed)
# ============================================================
# The endpoint only reads these values, so each request is fast
# and several clients (PC, tablet, Funnel) don't disturb each other.

STATS = {"cpu": 0.0, "down": 0.0, "up": 0.0}
STATS_LOCK = threading.Lock()


def sampler():
    global IFACE

    psutil.cpu_percent(interval=None)
    prev = psutil.net_io_counters(pernic=True)
    prev_t = time.time()
    cycles = 0

    while True:
        time.sleep(SAMPLE_INTERVAL)

        try:
            cycles += 1

            # re-detects the interface now and then (network may come up late)
            if cycles % 10 == 0 or not IFACE:
                IFACE = iface() or IFACE

            cpu = psutil.cpu_percent(interval=None)

            now = time.time()
            cur = psutil.net_io_counters(pernic=True)
            dt = max(now - prev_t, 0.001)

            down = up = 0.0

            if IFACE in cur and IFACE in prev:
                down = (cur[IFACE].bytes_recv - prev[IFACE].bytes_recv) / dt / 1024 / 1024
                up = (cur[IFACE].bytes_sent - prev[IFACE].bytes_sent) / dt / 1024 / 1024

            prev, prev_t = cur, now

            with STATS_LOCK:
                STATS["cpu"] = cpu
                STATS["down"] = max(down, 0.0)
                STATS["up"] = max(up, 0.0)

        except Exception:
            pass


@asynccontextmanager
async def lifespan(app):
    threading.Thread(target=sampler, daemon=True).start()
    yield


app = FastAPI(title="monitor Monitor", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

# ============================================================
# PÁGINA WEB
# ============================================================

@app.get("/monitor", response_class=HTMLResponse)
def monitor():
    path = os.path.join(BASE_DIR, "web", "index.html")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return HTMLResponse("web/index.html not found", status_code=404)


# ============================================================
# FUNÇÕES DA API
# ============================================================

def run(cmd):
    try:
        return subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return ""

def svc(name):
    return "ONLINE" if run(f"systemctl is-active {name}") == "active" else "OFFLINE"

def qw_status():
    out = run("pgrep -af '[q]wsv.*-port'")
    if not out:
        return "OFFLINE", ""
    m = re.search(r'-port\\s+(\\d+)', out)
    return "ONLINE", (m.group(1) if m else "")

def cpu_model():
    return run("cat /proc/cpuinfo | grep 'model name' | head -1 | cut -d ':' -f2").strip()

CPU_MODEL = cpu_model()        # never changes, so it is read only once

def cpu_freq():
    f = psutil.cpu_freq()
    return round(f.current / 1000, 2) if f and f.current else 0

def cpu_temp():
    try:
        temps = psutil.sensors_temperatures()

        # prefers the real CPU sensor over NVMe / ACPI ones
        for key in ("coretemp", "k10temp", "zenpower", "cpu_thermal"):
            if temps.get(key):
                return round(temps[key][0].current, 1)

        for v in temps.values():
            if v:
                return round(v[0].current, 1)
    except Exception:
        pass
    return None

def iface():
    try:
        out = subprocess.check_output(
            ["ip", "route", "show", "default"], text=True
        )
        m = re.search(r"dev\\s+(\\S+)", out)
        if m:
            return m.group(1)
    except Exception:
        pass

    for n, s in psutil.net_if_stats().items():
        if s.isup and n != "lo" and not n.startswith(("tailscale", "docker", "br-", "veth", "virbr")):
            return n
    return ""

IFACE = iface()

def ip():
    for a in psutil.net_if_addrs().get(IFACE, []):
        if a.family == socket.AF_INET:
            return a.address
    return "Offline"

def linkspeed():
    p = f"/sys/class/net/{IFACE}/speed"
    try:
        s = int(open(p).read().strip())
        if s <= 0:
            return "Unknown"
        return f"{s//1000} Gb/s" if s >= 1000 else f"{s} Mb/s"
    except Exception:
        return "Unknown"

@app.get("/api/monitor", response_class=PlainTextResponse)
def rain():
    with STATS_LOCK:
        cpu = STATS["cpu"]
        down = round(STATS["down"], 2)
        up = round(STATS["up"], 2)

    mem = psutil.virtual_memory()
    sw = psutil.swap_memory()
    dk = psutil.disk_usage("/")
    qw_state, qw_port = qw_status()
    uptime = str(timedelta(seconds=int(time.time() - psutil.boot_time())))
    tsip = run("ip -4 addr show tailscale0 | grep inet | awk '{print $2}' | cut -d/ -f1") or "Offline"
    lines = [
        f"HOSTNAME={platform.node()}",
        f"CPU_MODEL={CPU_MODEL}",
        f"CPU_CORES={psutil.cpu_count(logical=False)}",
        f"CPU_THREADS={psutil.cpu_count(logical=True)}",
        f"CPU_FREQ={cpu_freq()}",
        f"CPU_TEMP={cpu_temp()}",
        f"CPU_USAGE={cpu}",
        f"RAM_USED={round(mem.used/1024**3,2)}",
        f"RAM_TOTAL={round(mem.total/1024**3,2)}",
        f"RAM_PERCENT={mem.percent}",
        f"SWAP_USED={round(sw.used/1024**3,2)}",
        f"SWAP_TOTAL={round(sw.total/1024**3,2)}",
        f"SWAP_PERCENT={sw.percent}",
        f"DISK_USED={round(dk.used/1024**3,2)}",
        f"DISK_TOTAL={round(dk.total/1024**3,2)}",
        f"DISK_PERCENT={dk.percent}",
        f"LAN_IP={ip()}",
        f"DOWNLOAD={down}",
        f"UPLOAD={up}",
        f"LINK_SPEED={linkspeed()}",
        f"FILEBROWSER={svc('filebrowser')}",
        f"QUAKEWORLD={qw_state}",
        f"QUAKEWORLD_PORT={qw_port}",
        f"TAILSCALE={svc('tailscaled')}",
        f"TAILSCALE_IP={tsip}",
        f"UPTIME={uptime}"
    ]
    return "\\n".join(lines)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8181)
'''

########################################################
# ROOT
########################################################

root = tk.Tk()

root.title("Home Server Control Panel")
root.geometry("640x480")
root.minsize(430, 280)

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True)

tab_shares = ttk.Frame(notebook)
tab_conky = ttk.Frame(notebook)
tab_filebrowser = ttk.Frame(notebook)
tab_tailscale = ttk.Frame(notebook)
tab_monitor = ttk.Frame(notebook)

notebook.add(tab_shares, text="Shares")
notebook.add(tab_conky, text="Conky")
notebook.add(tab_filebrowser, text="FileBrowser")
notebook.add(tab_tailscale, text="Tailscale")
notebook.add(tab_monitor, text="Server Monitor")

########################################################
# LAYOUT HELPERS
########################################################

def build_page(parent, title, subtitle):
    """Creates the standard page skeleton: header, bottom toolbar, content area."""

    header = ttk.Frame(parent, padding=10)
    header.pack(fill="x")

    ttk.Label(header, text=title, font=("Segoe UI", 16, "bold")).pack(anchor="w")
    ttk.Label(header, text=subtitle).pack(anchor="w")

    toolbar = ttk.Frame(parent, padding=10)
    toolbar.pack(fill="x", side="bottom")

    content = ttk.Frame(parent, padding=10)
    content.pack(fill="both", expand=True)

    return content, toolbar


def build_treeview(content, columns, headings, widths):

    tree = ttk.Treeview(content, columns=columns, show="headings")

    for col, head, width in zip(columns, headings, widths):
        tree.heading(col, text=head)
        tree.column(col, width=width)

    scroll = ttk.Scrollbar(content, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)

    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")

    return tree


def status_badge(parent):
    """Plain colored-text label used to show ONLINE / OFFLINE."""
    return ttk.Label(parent, text="-")


def set_status_badge(label, active):

    if active:
        label.config(text="ONLINE", foreground=STATUS_OK)
    else:
        label.config(text="OFFLINE", foreground=STATUS_ERROR)


def center_dialog(win, width, height):

    root.update_idletasks()

    x = root.winfo_x() + root.winfo_width() // 2 - width // 2
    y = root.winfo_y() + root.winfo_height() // 2 - height // 2

    win.geometry(f"{width}x{height}+{x}+{y}")


def open_dialog(title, width=DIALOG_WIDTH, height=DIALOG_HEIGHT):

    win = tk.Toplevel(root)

    win.title(title)

    center_dialog(win, width, height)

    win.resizable(False, False)
    win.transient(root)
    win.grab_set()

    return win

########################################################
# SUDO HELPER
########################################################

def ask_sudo_password():

    global SUDO_PASSWORD

    win = open_dialog("Administrator Password", 380, 190)

    frame = ttk.Frame(win, padding=20)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text="Administrator Password", font=("Segoe UI", 11, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Required to manage system services.").pack(anchor="w", pady=(2, 12))

    entry = ttk.Entry(frame, show="*")
    entry.pack(fill="x")
    entry.focus()

    result = {"value": None}

    def confirm():
        result["value"] = entry.get()
        win.destroy()

    def cancel():
        result["value"] = None
        win.destroy()

    btns = ttk.Frame(frame)
    btns.pack(fill="x", pady=(20, 0))

    ttk.Button(btns, text="Cancel", command=cancel).pack(side="right")
    ttk.Button(btns, text="Confirm", command=confirm).pack(side="right", padx=5)

    win.bind("<Return>", lambda e: confirm())
    win.bind("<Escape>", lambda e: cancel())

    win.wait_window()

    SUDO_PASSWORD = result["value"] if result["value"] else None


def run_sudo(cmd):
    global SUDO_PASSWORD

    if SUDO_PASSWORD is None:

        ask_sudo_password()

        if SUDO_PASSWORD is None:
            return False, "Cancelled by user"

    try:
        result = subprocess.run(
            ["sudo", "-S", "-p", ""] + cmd,
            input=SUDO_PASSWORD + "\n",
            capture_output=True,
            text=True,
            timeout=120
        )

    except Exception as e:
        return False, str(e)

    if result.returncode != 0:

        stderr = (result.stderr or "").lower()

        if "incorrect password" in stderr or "sorry" in stderr or "authentication" in stderr:
            SUDO_PASSWORD = None

        return False, (result.stderr or "Command failed").strip()

    return True, result.stdout.strip()


def service_is_active(name):

    try:
        result = subprocess.run(
            ["systemctl", "is-active", name],
            capture_output=True,
            text=True
        )
        return result.stdout.strip() == "active"

    except Exception:
        return False


def service_is_installed(name):

    try:
        result = subprocess.run(
            ["systemctl", "list-unit-files", name + ".service"],
            capture_output=True,
            text=True
        )
        return name in result.stdout

    except Exception:
        return False


def start_service(name):

    ok, msg = run_sudo(["systemctl", "start", name])

    if not ok:
        messagebox.showerror("Error", f"Failed to start {name}:\n{msg}")

    return ok


def stop_service(name):

    ok, msg = run_sudo(["systemctl", "stop", name])

    if not ok:
        messagebox.showerror("Error", f"Failed to stop {name}:\n{msg}")

    return ok


def restart_service(name):

    ok, msg = run_sudo(["systemctl", "restart", name])

    if not ok:
        messagebox.showerror("Error", f"Failed to restart {name}:\n{msg}")

    return ok

########################################################
# SHARES TAB
########################################################

def build_shares_tab(parent):

    global tree_shares, btn_save_samba

    content, toolbar = build_page(
        parent,
        "Samba Shares",
        "Manage folders shared on the network via Samba."
    )

    tree_shares = build_treeview(
        content,
        columns=("name", "path"),
        headings=("Share", "Path"),
        widths=(240, 240)
    )

    def on_double_click(event):

        item = tree_shares.identify_row(event.y)

        if item:
            tree_shares.selection_set(item)
            edit_share(True)

    tree_shares.bind("<Double-1>", on_double_click)

    btn_save_samba = ttk.Button(toolbar, text="Save", command=save_samba)
    btn_save_samba.pack(side="right")
    set_save_state(btn_save_samba, False)

    ttk.Button(toolbar, text="Delete", command=delete_share).pack(side="right", padx=5)
    ttk.Button(toolbar, text="Edit", command=lambda: edit_share(True)).pack(side="right", padx=5)
    ttk.Button(toolbar, text="Add", command=edit_share).pack(side="right", padx=5)


def load_samba():

    global GLOBAL_BODY

    tree_shares.delete(*tree_shares.get_children())
    SHARE_OPTS.clear()
    GLOBAL_BODY = None

    set_save_state(btn_save_samba, False)

    path = Path("/etc/samba/smb.conf")

    if not path.exists():
        return

    txt = path.read_text()

    shares = re.finditer(
        r'\[(.*?)\](.*?)(?=\n\[|\Z)',
        txt,
        re.S
    )

    ignore = ["printers", "print$"]

    for s in shares:

        name = s.group(1).strip()
        body = s.group(2)

        if name.lower() == "global":
            GLOBAL_BODY = body.strip("\n")
            continue

        if name.lower() in ignore:
            continue

        m = re.search(r'^\s*path\s*=\s*(.+)', body, re.M)

        path_value = m.group(1).strip() if m else ""

        # keeps every other option of the share exactly as it is in the file
        opts = [
            line.rstrip()
            for line in body.splitlines()
            if line.strip() and not re.match(r'^\s*path\s*=', line)
        ]

        iid = tree_shares.insert("", "end", values=(name, path_value))
        SHARE_OPTS[iid] = opts


def edit_share(edit=False):

    item = None
    name = ""
    path_value = ""

    if edit:

        sel = tree_shares.selection()

        if not sel:
            return

        item = sel[0]

        name, path_value = tree_shares.item(item)["values"]

    win = open_dialog("Share")

    # buttons first, so they are never cut off by the form
    btns = ttk.Frame(win, padding=(20, 12))
    btns.pack(side="bottom", fill="x")

    frame = ttk.Frame(win, padding=20)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text="Share name").pack(anchor="w")

    e_name = ttk.Entry(frame)
    e_name.insert(0, name)
    e_name.pack(fill="x", pady=(5, 12))

    ttk.Label(frame, text="Path").pack(anchor="w")

    e_path = ttk.Entry(frame)
    e_path.insert(0, path_value)
    e_path.pack(fill="x", pady=(5, 12))

    ttk.Label(
        frame,
        text="The folder will be created automatically if it doesn't exist."
    ).pack(anchor="w")

    def save():

        new_name = e_name.get().strip()
        new_path = e_path.get().strip()

        if not new_name or not new_path:
            messagebox.showwarning("Warning", "Please fill in both fields")
            return

        values = (new_name, new_path)

        # nothing changed: just closes, Save stays disabled
        if edit and (str(name), str(path_value)) == values:
            win.destroy()
            return

        # only touches the folder when it is new or its path changed
        if not edit or str(path_value) != new_path:

            existed = Path(new_path).exists()

            ok1, m1 = run_sudo(["mkdir", "-p", new_path])
            ok2, m2 = run_sudo(["chmod", "755", new_path])
            ok3, m3 = True, ""

            # only folders created now change owner (existing ones, like mount points, are left alone)
            if not existed:
                user = getpass.getuser()
                ok3, m3 = run_sudo(["chown", f"{user}:{user}", new_path])

            if not (ok1 and ok2 and ok3):
                messagebox.showerror("Error", f"Failed to prepare the folder:\n{m1 or m2 or m3}")
                return

        if edit:
            tree_shares.item(item, values=values)
        else:
            iid = tree_shares.insert("", "end", values=values)
            SHARE_OPTS[iid] = [
                "browseable = yes",
                "read only = no",
                "guest ok = no",
                f"valid users = {getpass.getuser()}",
            ]

        set_save_state(btn_save_samba, True)

        win.destroy()

    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right")
    ttk.Button(btns, text="Save", command=save).pack(side="right", padx=5)

    e_name.focus()

    win.bind("<Return>", lambda e: save())
    win.bind("<Escape>", lambda e: win.destroy())


def delete_share():

    sel = tree_shares.selection()

    if sel:
        SHARE_OPTS.pop(sel[0], None)
        tree_shares.delete(sel[0])
        set_save_state(btn_save_samba, True)


def save_samba():

    global_body = GLOBAL_BODY if GLOBAL_BODY else DEFAULT_GLOBAL_BODY.strip("\n")

    txt = "[global]\n" + global_body + "\n"

    for item in tree_shares.get_children():

        name, path_value = tree_shares.item(item)["values"]

        opts = SHARE_OPTS.get(item) or [
            "browseable = yes",
            "read only = no",
            "guest ok = no",
            f"valid users = {getpass.getuser()}",
        ]

        txt += f"\n\n[{name}]\npath = {path_value}\n" + "\n".join(opts) + "\n"

    Path("/tmp/smb.conf").write_text(txt)

    # validates the syntax before touching the real file
    try:
        check = subprocess.run(
            ["testparm", "-s", "/tmp/smb.conf"],
            capture_output=True,
            text=True
        )
        if check.returncode != 0:
            messagebox.showerror("Error", f"Invalid Samba configuration:\n{check.stderr}")
            return
    except FileNotFoundError:
        pass

    run_sudo(["cp", "/etc/samba/smb.conf", "/etc/samba/smb.conf.bak"])

    ok1, m1 = run_sudo(["cp", "/tmp/smb.conf", "/etc/samba/smb.conf"])
    ok2, m2 = run_sudo(["systemctl", "restart", "smbd"])

    if not (ok1 and ok2):
        messagebox.showerror("Error", f"Failed to apply the Samba configuration:\n{m1 or m2}")
        return

    set_save_state(btn_save_samba, False)

    messagebox.showinfo("Saved", "Samba configuration updated")


########################################################
# CONKY TAB
########################################################

def build_conky_tab(parent):

    global tree_conky, btn_save_conky

    content, toolbar = build_page(
        parent,
        "Conky Disks",
        "Disks displayed in the Conky system monitor."
    )

    tree_conky = build_treeview(
        content,
        columns=("idx", "name", "path"),
        headings=("#", "Name", "Path"),
        widths=(50, 220, 350)
    )

    def on_double_click(event):

        item = tree_conky.identify_row(event.y)

        if item:
            tree_conky.selection_set(item)
            edit_conky(True)

    tree_conky.bind("<Double-1>", on_double_click)

    btn_save_conky = ttk.Button(toolbar, text="Save", command=save_conky)
    btn_save_conky.pack(side="right")
    set_save_state(btn_save_conky, False)

    ttk.Button(toolbar, text="Delete", command=delete_conky).pack(side="right", padx=5)
    ttk.Button(toolbar, text="Edit", command=lambda: edit_conky(True)).pack(side="right", padx=5)
    ttk.Button(toolbar, text="Add", command=edit_conky).pack(side="right", padx=5)

    # closes and reopens Conky with the current configuration
    ttk.Button(toolbar, text="Refresh", command=refresh_conky).pack(side="left")


def load_conky():

    tree_conky.delete(*tree_conky.get_children())

    set_save_state(btn_save_conky, False)

    path = Path.home() / ".conkyrc"

    if not path.exists():
        return

    txt = path.read_text()

    pattern = re.findall(
        r'DISK\s+(\d+)\s+\((.*?)\):\$\{color\}\s+\$\{fs_used_perc\s+(.*?)\}',
        txt
    )

    for idx, name, mount in pattern:
        tree_conky.insert("", "end", values=(int(idx), name.strip(), mount.strip()))


def edit_conky(edit=False):

    item = None

    idx = 0
    name = ""
    path_value = ""

    if edit:

        sel = tree_conky.selection()

        if not sel:
            return

        item = sel[0]

        idx, name, path_value = tree_conky.item(item)["values"]

    else:
        idx = len(tree_conky.get_children()) + 1

    win = open_dialog("Conky Disk")

    # buttons first, so they are never cut off by the form
    btns = ttk.Frame(win, padding=(20, 12))
    btns.pack(side="bottom", fill="x")

    frame = ttk.Frame(win, padding=20)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text="Name").pack(anchor="w")

    e_name = ttk.Entry(frame)
    e_name.insert(0, name)
    e_name.pack(fill="x", pady=(5, 12))

    ttk.Label(frame, text="Path").pack(anchor="w")

    e_path = ttk.Entry(frame)
    e_path.insert(0, path_value)
    e_path.pack(fill="x", pady=(5, 12))

    ttk.Label(
        frame,
        text="This disk will be displayed in the Conky panel."
    ).pack(anchor="w")

    def save():

        new_name = e_name.get().strip()
        new_path = e_path.get().strip()

        if not new_name or not new_path:
            messagebox.showwarning("Warning", "Please fill in both fields")
            return

        # nothing changed: just closes, Save stays disabled
        if edit and (str(name), str(path_value)) == (new_name, new_path):
            win.destroy()
            return

        values = (idx, new_name, new_path)

        if edit:
            tree_conky.item(item, values=values)
        else:
            tree_conky.insert("", "end", values=values)

        set_save_state(btn_save_conky, True)

        win.destroy()

    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right")
    ttk.Button(btns, text="Save", command=save).pack(side="right", padx=5)

    e_name.focus()

    win.bind("<Return>", lambda e: save())
    win.bind("<Escape>", lambda e: win.destroy())


def delete_conky():

    sel = tree_conky.selection()

    if sel:
        tree_conky.delete(sel[0])
        set_save_state(btn_save_conky, True)


def save_conky():

    path = Path.home() / ".conkyrc"

    if not path.exists():
        return

    txt = path.read_text()

    disk_lines = []

    for item in tree_conky.get_children():

        idx, name, path_value = tree_conky.item(item)["values"]

        disk_lines.extend([
            f"${{color grey}}DISK {int(idx):02d} ({name}):${{color}} ${{fs_used_perc {path_value}}}%",
            f"${{fs_bar 8 {path_value}}}",
            f"${{fs_used {path_value}}} / ${{fs_size {path_value}}}",
            ""
        ])

    disks = "\n".join(disk_lines)

    pattern = re.compile(
        r'\$\{color grey\}DISK.*?(?=\n\$\{color grey\}NETWORK)',
        re.S
    )

    txt = pattern.sub(disks, txt)

    path.write_text(txt)

    subprocess.run(["pkill", "conky"])
    subprocess.Popen(["conky"])

    set_save_state(btn_save_conky, False)

    messagebox.showinfo("Saved", "Conky updated")


def refresh_conky():

    subprocess.run(["pkill", "conky"])

    time.sleep(0.5)

    subprocess.Popen(["conky"])

########################################################
# FILEBROWSER TAB
########################################################

def build_filebrowser_tab(parent):

    global en_fb_path, lbl_fb_status, btn_fb_stop, btn_fb_start

    content, toolbar = build_page(
        parent,
        "FileBrowser",
        "Web-based file manager exposed on the local network."
    )

    ttk.Label(content, text="Root Path").pack(anchor="w")

    en_fb_path = ttk.Entry(content)
    en_fb_path.pack(fill="x", pady=(6, 20))

    ttk.Label(content, text="Service Status").pack(anchor="w")

    lbl_fb_status = status_badge(content)
    lbl_fb_status.pack(anchor="w", pady=(6, 0))

    ttk.Button(toolbar, text="Refresh Status", command=refresh_filebrowser_status).pack(side="left")

    btn_fb_stop = ttk.Button(toolbar, text="Stop", command=stop_filebrowser)
    btn_fb_stop.pack(side="left", padx=5)

    btn_fb_start = ttk.Button(toolbar, text="Start", command=start_filebrowser)
    btn_fb_start.pack(side="left")


def load_filebrowser():

    path = Path("/etc/systemd/system/filebrowser.service")

    if not path.exists():
        return

    txt = path.read_text()

    m = re.search(r'-r\s+(.*?)\s', txt)

    if m:
        en_fb_path.insert(0, m.group(1))

    en_fb_path.config(state="readonly")


def refresh_filebrowser_status():

    active = service_is_active(FILEBROWSER_SERVICE)

    set_status_badge(lbl_fb_status, active)

    if active:
        btn_fb_start.state(["disabled"])
        btn_fb_stop.state(["!disabled"])
    else:
        btn_fb_start.state(["!disabled"])
        btn_fb_stop.state(["disabled"])


def start_filebrowser():

    if start_service(FILEBROWSER_SERVICE):
        refresh_filebrowser_status()


def stop_filebrowser():

    if stop_service(FILEBROWSER_SERVICE):
        refresh_filebrowser_status()

########################################################
# TAILSCALE TAB
########################################################

FUNNEL_PORTS = ("443", "8443", "10000")

# name: (public port, public path, local port, local path)
FUNNEL_PRESETS = {
    "FileBrowser": ("443", "/", str(FILEBROWSER_PORT), ""),
    "Monitor page": ("443", "/monitor", str(MONITOR_PORT), "/monitor"),
    "Monitor API": ("443", "/api/monitor", str(MONITOR_PORT), "/api/monitor"),
}

# tree item id -> route currently published by Funnel
FUNNEL_ROUTES = {}


def build_tailscale_tab(parent):

    global lbl_ts_service, lbl_ts_funnel, tree_funnel

    content, toolbar = build_page(
        parent,
        "Tailscale",
        "Publish local services to the internet with Tailscale Funnel."
    )

    status = ttk.Frame(content)
    status.pack(fill="x", pady=(0, 12))

    ttk.Label(status, text="Tailscale Service").grid(row=0, column=0, sticky="w")

    lbl_ts_service = status_badge(status)
    lbl_ts_service.grid(row=0, column=1, sticky="w", padx=(10, 30))

    ttk.Label(status, text="Funnel").grid(row=0, column=2, sticky="w")

    lbl_ts_funnel = status_badge(status)
    lbl_ts_funnel.grid(row=0, column=3, sticky="w", padx=10)

    ttk.Label(content, text="Published Routes").pack(anchor="w")

    holder = ttk.Frame(content)
    holder.pack(fill="both", expand=True, pady=(6, 0))

    tree_funnel = build_treeview(
        holder,
        columns=("url", "dest"),
        headings=("Public URL", "Destination"),
        widths=(320, 170)
    )

    def on_double_click(event):

        item = tree_funnel.identify_row(event.y)

        if item:
            tree_funnel.selection_set(item)
            edit_funnel_route(True)

    tree_funnel.bind("<Double-1>", on_double_click)

    ttk.Button(toolbar, text="Refresh Status", command=refresh_tailscale_status).pack(side="left")
    ttk.Button(toolbar, text="Disable All", command=disable_all_funnel).pack(side="left", padx=5)

    ttk.Button(toolbar, text="Remove", command=remove_funnel_route).pack(side="right")
    ttk.Button(toolbar, text="Edit", command=lambda: edit_funnel_route(True)).pack(side="right", padx=5)
    ttk.Button(toolbar, text="Add", command=edit_funnel_route).pack(side="right")


def funnel_routes():
    """Routes that Funnel is publishing to the internet right now."""

    try:
        result = subprocess.run(
            ["tailscale", "funnel", "status", "--json"],
            capture_output=True,
            text=True,
            timeout=5
        )
        data = json.loads(result.stdout or "{}")

    except Exception:
        return []

    allowed = data.get("AllowFunnel") or {}
    routes = []

    for host_port, web in (data.get("Web") or {}).items():

        if not allowed.get(host_port):
            continue

        host, _, port = host_port.rpartition(":")

        if not host:
            host, port = port, "443"

        for path, handler in (web.get("Handlers") or {}).items():

            dest = handler.get("Proxy") or handler.get("Path") or handler.get("Text") or ""

            url = "https://" + host + ("" if port == "443" else ":" + port) + path

            routes.append({
                "host": host,
                "port": port,
                "path": path,
                "dest": dest,
                "url": url,
            })

    routes.sort(key=lambda r: (int(r["port"]), r["path"]))

    return routes


def refresh_tailscale_status():

    set_status_badge(lbl_ts_service, service_is_active("tailscaled"))

    routes = funnel_routes()

    set_status_badge(lbl_ts_funnel, bool(routes))

    tree_funnel.delete(*tree_funnel.get_children())
    FUNNEL_ROUTES.clear()

    for r in routes:
        iid = tree_funnel.insert("", "end", values=(r["url"], r["dest"]))
        FUNNEL_ROUTES[iid] = r


def normalize_route_path(path):

    path = path.strip()

    if not path.startswith("/"):
        path = "/" + path

    if len(path) > 1:
        path = path.rstrip("/") or "/"

    return path


def funnel_route_on(port, path, local_port, local_path):

    cmd = ["tailscale", "funnel", "--bg", f"--https={port}"]

    if path != "/":
        cmd += ["--set-path=" + path]

    cmd.append(f"http://127.0.0.1:{local_port}{local_path}")

    return run_sudo(cmd)


def funnel_route_off(port, path):

    return run_sudo(["tailscale", "funnel", f"--https={port}", "--set-path=" + path, "off"])


def edit_funnel_route(edit=False):

    old = None
    port_value = "443"
    path_value = "/"
    local_port_value = ""
    local_path_value = ""

    if edit:

        sel = tree_funnel.selection()

        if not sel:
            return

        old = FUNNEL_ROUTES.get(sel[0])

        if not old:
            return

        dest = urlparse(old["dest"])

        if not dest.port:
            messagebox.showwarning("Warning", "This route is not a proxy to a local port and can't be edited here.")
            return

        port_value = old["port"]
        path_value = old["path"]
        local_port_value = str(dest.port)
        local_path_value = dest.path

    win = open_dialog("Funnel Route", height=450)

    # buttons first, so they are never cut off by the form
    btns = ttk.Frame(win, padding=(20, 12))
    btns.pack(side="bottom", fill="x")

    frame = ttk.Frame(win, padding=20)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text="Preset").pack(anchor="w")

    cb_preset = ttk.Combobox(frame, values=list(FUNNEL_PRESETS), state="readonly")
    cb_preset.pack(fill="x", pady=(5, 10))

    ttk.Label(frame, text="Public port").pack(anchor="w")

    cb_port = ttk.Combobox(frame, values=FUNNEL_PORTS, state="readonly")
    cb_port.set(port_value)
    cb_port.pack(fill="x", pady=(5, 10))

    ttk.Label(frame, text="Public path").pack(anchor="w")

    e_path = ttk.Entry(frame)
    e_path.insert(0, path_value)
    e_path.pack(fill="x", pady=(5, 10))

    ttk.Label(frame, text="Local port").pack(anchor="w")

    e_local_port = ttk.Entry(frame)
    e_local_port.insert(0, local_port_value)
    e_local_port.pack(fill="x", pady=(5, 10))

    ttk.Label(frame, text="Local path").pack(anchor="w")

    e_local_path = ttk.Entry(frame)
    e_local_path.insert(0, local_path_value)
    e_local_path.pack(fill="x", pady=(5, 10))

    ttk.Label(
        frame,
        text="Empty local path = same as the public path. This route will be open to the whole internet.",
        wraplength=360
    ).pack(anchor="w")

    def on_preset(event):

        p_port, p_path, p_local_port, p_local_path = FUNNEL_PRESETS[cb_preset.get()]

        cb_port.set(p_port)

        for entry, value in ((e_path, p_path), (e_local_port, p_local_port), (e_local_path, p_local_path)):
            entry.delete(0, "end")
            entry.insert(0, value)

    cb_preset.bind("<<ComboboxSelected>>", on_preset)

    def save():

        new_port = cb_port.get().strip()
        new_path = normalize_route_path(e_path.get())
        new_local_port = e_local_port.get().strip()
        raw_local_path = e_local_path.get().strip()

        if not new_local_port.isdigit():
            messagebox.showwarning("Warning", "Please enter a valid local port")
            return

        if raw_local_path:
            new_local_path = normalize_route_path(raw_local_path)
        else:
            new_local_path = "" if new_path == "/" else new_path

        # the new route goes first; the old one is only removed afterwards,
        # so a failure never leaves the user without the original route
        ok, msg = funnel_route_on(new_port, new_path, new_local_port, new_local_path)

        if not ok:
            messagebox.showerror("Error", f"Failed to publish the route:\n{msg}")
            return

        if old and (old["port"], old["path"]) != (new_port, new_path):

            ok, msg = funnel_route_off(old["port"], old["path"])

            if not ok:
                messagebox.showerror(
                    "Error",
                    f"The new route was published, but the old one could not be removed:\n{msg}"
                )

        win.destroy()
        refresh_tailscale_status()

    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right")
    ttk.Button(btns, text="Save", command=save).pack(side="right", padx=5)

    win.bind("<Return>", lambda e: save())
    win.bind("<Escape>", lambda e: win.destroy())


def remove_funnel_route():

    sel = tree_funnel.selection()

    if not sel:
        return

    route = FUNNEL_ROUTES.get(sel[0])

    if not route:
        return

    if not messagebox.askyesno("Remove", f"Stop publishing\n{route['url']} ?"):
        return

    ok, msg = funnel_route_off(route["port"], route["path"])

    if not ok:
        messagebox.showerror("Error", f"Failed to remove the route:\n{msg}")

    refresh_tailscale_status()


def disable_all_funnel():

    if not messagebox.askyesno("Disable All", "Remove ALL routes published by Funnel?"):
        return

    ok, msg = run_sudo(["tailscale", "funnel", "reset"])

    if not ok:
        messagebox.showerror("Error", f"Failed to reset Funnel:\n{msg}")

    refresh_tailscale_status()

########################################################
# SERVER MONITOR TAB
########################################################

def build_monitor_tab(parent):

    global lbl_monitor_status, tree_monitor, progress_monitor
    global btn_monitor_install, btn_monitor_refresh, btn_monitor_restart
    global btn_monitor_stop, btn_monitor_start

    content, toolbar = build_page(
        parent,
        "Server Monitor",
        "Controls the monitoring API used to feed a system dashboard."
    )

    info = ttk.Frame(content)
    info.pack(fill="x", pady=(0, 10))

    lbl_monitor_status = status_badge(info)
    lbl_monitor_status.pack(side="left")

    ttk.Label(
        info,
        text=f"Endpoint: http://{socket.gethostname()}:{MONITOR_PORT}/api/monitor"
    ).pack(side="left", padx=(12, 0))

    progress_monitor = ttk.Progressbar(
        content,
        mode="determinate",
        maximum=MONITOR_INSTALL_STEPS
    )
    progress_monitor.pack(fill="x", pady=(0, 10))

    tree_monitor = build_treeview(
        content,
        columns=("metric", "value"),
        headings=("Metric", "Value"),
        widths=(240, 460)
    )

    btn_monitor_refresh = ttk.Button(toolbar, text="Refresh Data", command=fetch_monitor_data)
    btn_monitor_refresh.pack(side="right")

    btn_monitor_restart = ttk.Button(toolbar, text="Restart", command=restart_monitor)
    btn_monitor_restart.pack(side="left", padx=(0, 5))

    btn_monitor_stop = ttk.Button(toolbar, text="Stop", command=stop_monitor)
    btn_monitor_stop.pack(side="left", padx=5)

    btn_monitor_start = ttk.Button(toolbar, text="Start", command=start_monitor)
    btn_monitor_start.pack(side="left", padx=(0, 5))

    btn_monitor_install = ttk.Button(toolbar, text="Install Monitor", command=install_monitor)
    btn_monitor_install.pack(side="left")


def update_monitor_buttons(installed, active):

    if not installed:
        btn_monitor_install.state(["!disabled"])
        btn_monitor_refresh.state(["disabled"])
        btn_monitor_restart.state(["disabled"])
        btn_monitor_stop.state(["disabled"])
        btn_monitor_start.state(["disabled"])
    elif active:
        btn_monitor_install.state(["disabled"])
        btn_monitor_refresh.state(["!disabled"])
        btn_monitor_restart.state(["!disabled"])
        btn_monitor_stop.state(["!disabled"])
        btn_monitor_start.state(["disabled"])
    else:
        btn_monitor_install.state(["disabled"])
        btn_monitor_refresh.state(["!disabled"])
        btn_monitor_restart.state(["disabled"])
        btn_monitor_stop.state(["disabled"])
        btn_monitor_start.state(["!disabled"])


def ensure_monitor_files():

    recreated = []

    if not service_is_installed(MONITOR_SERVICE):
        return recreated, None

    try:
        if not MONITOR_API_PATH.exists():
            MONITOR_INSTALL_DIR.mkdir(parents=True, exist_ok=True)
            MONITOR_API_PATH.write_text(MONITOR_API_PY)
            recreated.append("api.py")

        if not MONITOR_WEB_DIR.exists():
            MONITOR_WEB_DIR.mkdir(parents=True, exist_ok=True)
            recreated.append("web/")

        if not MONITOR_WEB_BAT_PATH.exists():
            MONITOR_WEB_BAT_PATH.write_text(
                MONITOR_WEB_BAT_TEMPLATE.format(host=socket.gethostname())
            )
            recreated.append("web.bat")

        return recreated, None

    except OSError as e:
        return recreated, str(e)


def refresh_monitor_status():

    installed = service_is_installed(MONITOR_SERVICE)
    active = service_is_active(MONITOR_SERVICE)

    set_status_badge(lbl_monitor_status, active)
    update_monitor_buttons(installed, active)


def install_monitor():

    proceed = messagebox.askyesno(
        "Install Monitor",
        "This will install python3-venv, curl, the FastAPI dependencies, "
        "and register the \"monitor\" service so the Server Monitor "
        "endpoint comes online.\n\nContinue?"
    )

    if not proceed:
        return

    btn_monitor_install.state(["disabled"])
    progress_monitor["value"] = 0
    root.update_idletasks()

    ok, msg = run_monitor_install()

    progress_monitor["value"] = 0

    if not ok:
        messagebox.showerror("Error", f"Failed to install the Server Monitor:\n{msg}")
    else:
        messagebox.showinfo("Installed", "Server Monitor installed and running.")

    refresh_monitor_status()


def advance_monitor_progress(step, description):

    progress_monitor["value"] = step
    lbl_monitor_status.config(text=f"Installing... ({description})", foreground=STATUS_OK)
    root.update_idletasks()


def run_monitor_install():
    advance_monitor_progress(1, "updating packages")
    ok, msg = run_sudo(["apt-get", "update"])

    if not ok:
        return False, msg

    advance_monitor_progress(2, "installing OS dependencies")
    ok, msg = run_sudo(["apt-get", "install", "-y", "python3", "python3-venv", "python3-pip", "curl"])

    if not ok:
        return False, msg

    advance_monitor_progress(3, "writing api.py")
    try:
        MONITOR_INSTALL_DIR.mkdir(parents=True, exist_ok=True)
        MONITOR_API_PATH.write_text(MONITOR_API_PY)

        MONITOR_WEB_DIR.mkdir(parents=True, exist_ok=True)

        MONITOR_WEB_BAT_PATH.write_text(
            MONITOR_WEB_BAT_TEMPLATE.format(host=socket.gethostname())
        )

    except OSError as e:
        return False, str(e)

    advance_monitor_progress(4, "creating virtual environment")
    if not MONITOR_VENV_DIR.exists():

        result = subprocess.run(
            ["python3", "-m", "venv", str(MONITOR_VENV_DIR)],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            return False, result.stderr.strip()

    pip_bin = MONITOR_VENV_DIR / "bin" / "pip"

    advance_monitor_progress(5, "upgrading pip")
    result = subprocess.run(
        [str(pip_bin), "install", "--upgrade", "pip"],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        return False, result.stderr.strip()

    advance_monitor_progress(6, "installing Python packages")
    result = subprocess.run(
        [str(pip_bin), "install", "fastapi", "uvicorn", "psutil"],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        return False, result.stderr.strip()

    python_bin = MONITOR_VENV_DIR / "bin" / "python"

    unit = f"""[Unit]
Description=monitor Monitor API
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User={os.environ.get("USER", "")}
WorkingDirectory={MONITOR_INSTALL_DIR}
ExecStart={python_bin} {MONITOR_API_PATH}
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
"""

    advance_monitor_progress(7, "writing service file")
    Path("/tmp/monitor.service").write_text(unit)

    ok, msg = run_sudo(["cp", "/tmp/monitor.service", MONITOR_SERVICE_UNIT_PATH])

    if not ok:
        return False, msg

    advance_monitor_progress(8, "reloading systemd")
    ok, msg = run_sudo(["systemctl", "daemon-reload"])

    if not ok:
        return False, msg

    advance_monitor_progress(9, "enabling service")
    ok, msg = run_sudo(["systemctl", "enable", MONITOR_SERVICE])

    if not ok:
        return False, msg

    advance_monitor_progress(10, "starting service")
    ok, msg = run_sudo(["systemctl", "restart", MONITOR_SERVICE])

    if not ok:
        return False, msg

    return True, "Service installed"


def start_monitor():

    recreated, err = ensure_monitor_files()

    if err:
        messagebox.showerror(
            "Error",
            f"Failed to restore monitor files before starting:\n{err}"
        )
        return

    if start_service(MONITOR_SERVICE):
        refresh_monitor_status()
        root.after(1000, lambda: fetch_monitor_data_retry(4))


def stop_monitor():

    if stop_service(MONITOR_SERVICE):
        refresh_monitor_status()


def restart_monitor():

    if restart_service(MONITOR_SERVICE):
        refresh_monitor_status()
        root.after(1000, lambda: fetch_monitor_data_retry(4))


def fetch_monitor_data():

    tree_monitor.delete(*tree_monitor.get_children())

    url = f"http://127.0.0.1:{MONITOR_PORT}/api/monitor"

    try:
        with urllib.request.urlopen(url, timeout=3) as response:
            data = response.read().decode()

    except Exception:
        refresh_monitor_status()
        return False

    for line in data.strip().splitlines():

        if "=" in line:
            key, value = line.split("=", 1)
            tree_monitor.insert("", "end", values=(key, value))

    refresh_monitor_status()
    return True


def fetch_monitor_data_retry(attempts_left):

    if fetch_monitor_data():
        return

    if attempts_left > 0:
        root.after(1000, lambda: fetch_monitor_data_retry(attempts_left - 1))

########################################################
# TAB CHANGE - AUTO REFRESH SERVER MONITOR
########################################################

def on_tab_changed(event):

    selected = event.widget.select()
    tab_text = event.widget.tab(selected, "text")

    if tab_text == "Tailscale":
        refresh_tailscale_status()

    if tab_text == "Server Monitor":
        refresh_monitor_status()
        root.after(200, ensure_monitor_files)


notebook.bind("<<NotebookTabChanged>>", on_tab_changed)

########################################################
# BUILD TABS
########################################################

build_shares_tab(tab_shares)
build_conky_tab(tab_conky)
build_filebrowser_tab(tab_filebrowser)
build_tailscale_tab(tab_tailscale)
build_monitor_tab(tab_monitor)

########################################################
# INITIAL LOAD
########################################################

load_samba()
load_conky()
load_filebrowser()

refresh_filebrowser_status()
refresh_tailscale_status()
refresh_monitor_status()

root.mainloop()
