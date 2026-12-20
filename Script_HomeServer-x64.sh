#!/bin/bash

# ══════════════════════════════════════════════════════════════════════════════
#  HOME SERVER SETUP - Linux Mint 22.3 (Noble/Ubuntu 24.04 base)
#  Created by João Andrade aka Phobos
#  Tested on: Linux Mint 22.3 XFCE x64
#  GitHub: https://github.com/joaoandradegp-wq/LinuxMint-HomeServer
#  Note: Run as root or with sudo. The real user is detected automatically.
#  Usage: sudo ./Script_HomeServer-x64.sh            (full install)
#         sudo ./Script_HomeServer-x64.sh --update   (update an existing install, keeps your data)
# ══════════════════════════════════════════════════════════════════════════════

if [ -n "$SUDO_USER" ]; then
    CURRENT_USER="$SUDO_USER"
else
    CURRENT_USER="$(whoami)"
fi
USER_HOME="$(eval echo ~"$CURRENT_USER")"

echo "=== User detected: $CURRENT_USER (home: $USER_HOME) ==="

LOG_FILE="$USER_HOME/homeserver-setup-$(date +%Y%m%d_%H%M%S).log"
exec > >(tee -a "$LOG_FILE") 2>&1
echo "=== Log iniciado: $LOG_FILE ==="

# ══════════════════════════════════════════════════════════════════════════════
#  FUNCTIONS (shared by the full install and by --update)
# ══════════════════════════════════════════════════════════════════════════════

GREEN="\033[0;32m"
RED="\033[0;31m"
RESET="\033[0m"

apply_cpu_governor() {
GOV_AVAILABLE="$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors 2>/dev/null)"
CPU_GOV=""

if echo "$GOV_AVAILABLE" | grep -qw schedutil; then
    CPU_GOV="schedutil"
elif echo "$GOV_AVAILABLE" | grep -qw powersave; then
    # intel_pstate (active mode) has no schedutil; powersave is its dynamic governor
    CPU_GOV="powersave"
fi

if [ -n "$CPU_GOV" ]; then
    echo "CPU governor: $CPU_GOV (available: $GOV_AVAILABLE)"

    sudo bash -c 'cat > /etc/systemd/system/cpu-governor.service << EOF
[Unit]
Description=CPU Governor

[Service]
Type=oneshot
ExecStart=/bin/bash -c "for cpu in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo __GOV__ > \$cpu; done"

[Install]
WantedBy=multi-user.target
EOF'

    sudo sed -i "s/__GOV__/$CPU_GOV/" /etc/systemd/system/cpu-governor.service

    sudo systemctl daemon-reload
    sudo systemctl enable cpu-governor
    sudo systemctl restart cpu-governor
else
    echo "cpufreq governors not available on this machine - skipping CPU governor service."
fi
}

apply_hdd_scheduler() {
sudo bash -c 'cat > /etc/udev/rules.d/60-ioschedulers.rules << EOF
ACTION=="add|change", KERNEL=="sd[a-z]", ATTR{queue/rotational}=="1", ATTR{queue/scheduler}="mq-deadline"
EOF'

sudo udevadm control --reload-rules
sudo udevadm trigger
}

apply_hdd_spindown() {
[ -f /etc/hdparm.conf.bak ] || sudo cp /etc/hdparm.conf /etc/hdparm.conf.bak 2>/dev/null || true

HDPARM_CONF=""

for blk in /sys/block/sd*; do
    [ -e "$blk/queue/rotational" ] || continue
    [ "$(cat "$blk/queue/rotational")" = "1" ] || continue

    disk="$(basename "$blk")"
    dev="/dev/$disk"

    # prefers the stable /dev/disk/by-id path, since sdX names can change between boots
    for link in /dev/disk/by-id/ata-*; do
        [ -e "$link" ] || continue
        case "$link" in *-part*) continue ;; esac
        if [ "$(readlink -f "$link")" = "/dev/$disk" ]; then
            dev="$link"
            break
        fi
    done

    HDPARM_CONF+="$dev {
    spindown_time = 180
    apm = 254
}

"
    echo "HDD detected: $disk -> $dev"
done

if [ -n "$HDPARM_CONF" ]; then
    printf '%s' "$HDPARM_CONF" | sudo tee /etc/hdparm.conf > /dev/null
else
    echo "No rotational disks found - /etc/hdparm.conf left unchanged."
fi
}

apply_firewall() {
command -v ufw >/dev/null 2>&1 || sudo apt install -y ufw

sudo ufw default deny incoming
sudo ufw default allow outgoing

# SSH is only opened when an SSH server exists, so nobody gets locked out
if command -v sshd >/dev/null 2>&1; then
    sudo ufw allow ssh
fi

sudo ufw allow samba   2>/dev/null || sudo ufw allow 445/tcp   # Samba (LAN)
sudo ufw allow 8080/tcp                                         # FileBrowser
sudo ufw allow 8181/tcp                                         # Server Monitor API
sudo ufw allow 28501/udp                                        # QuakeWorld server (qwsv)
sudo ufw allow in on tailscale0                                 # everything arriving through Tailscale

sudo ufw --force enable
}

get_desktop_dir() {
    DESKTOP_DIR=$(sudo -u "$CURRENT_USER" xdg-user-dir DESKTOP 2>/dev/null)
    if [ -z "$DESKTOP_DIR" ]; then
        DESKTOP_DIR="$USER_HOME/Desktop"
    fi
    mkdir -p "$DESKTOP_DIR"
}

# Downloads, compiles and creates the desktop shortcut of the Server Panel.
# Returns 0 only when the new version was compiled; a previous working
# version (if any) is kept when the download or the build fails.
install_panel() {
    get_desktop_dir

    PANEL_DIR="$USER_HOME/Server Panel"
    PANEL_URL="https://raw.githubusercontent.com/joaoandradegp-wq/LinuxMint-HomeServer/refs/heads/main/SERVER_PANEL/server_panel.py"
    local panel_ok=1

    sudo apt-get update -qq
    sudo apt install -y python3-venv python3-tk
    sudo -u "$CURRENT_USER" mkdir -p "$PANEL_DIR"

    if sudo -u "$CURRENT_USER" wget -q -O "$PANEL_DIR/server_panel.py.new" "$PANEL_URL" \
        && [ -s "$PANEL_DIR/server_panel.py.new" ]; then

        sudo -u "$CURRENT_USER" mv -f "$PANEL_DIR/server_panel.py.new" "$PANEL_DIR/server_panel.py"

        echo "Compiling Server Panel (this may take a minute)..."

        if sudo -u "$CURRENT_USER" bash -c '
            set -e
            cd "$1"
            rm -rf .build-venv build dist-new
            python3 -m venv .build-venv
            .build-venv/bin/pip install --quiet pyinstaller
            .build-venv/bin/pyinstaller --onefile --windowed --noconfirm --distpath dist-new --workpath build --specpath build --name server_panel "$PWD/server_panel.py"
            [ -x dist-new/server_panel ]
            rm -rf dist
            mv dist-new dist
        ' _ "$PANEL_DIR"; then
            panel_ok=0
        else
            echo "WARNING: Server Panel compilation failed (the previous version, if any, was kept)."
        fi

        sudo -u "$CURRENT_USER" rm -rf "$PANEL_DIR/.build-venv" "$PANEL_DIR/build" "$PANEL_DIR/dist-new"
    else
        echo "WARNING: could not download server_panel.py from $PANEL_URL"
        sudo -u "$CURRENT_USER" rm -f "$PANEL_DIR/server_panel.py.new"
    fi

    # the shortcut is only created when there is a compiled panel
    if [ -x "$PANEL_DIR/dist/server_panel" ]; then

        cat > "$DESKTOP_DIR/Server Panel.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Server Panel
Comment=Server Panel
Exec="$PANEL_DIR/dist/server_panel"
Icon=unity-tweak-tool
Terminal=false
Categories=Utility;
EOF

        chmod +x "$DESKTOP_DIR/Server Panel.desktop"
        chown "$CURRENT_USER:$CURRENT_USER" "$DESKTOP_DIR/Server Panel.desktop"
        [ "$panel_ok" -eq 0 ] && echo "Server Panel installed."
    else
        echo "Server Panel NOT installed - no desktop shortcut created."
    fi

    return "$panel_ok"
}

# The Server Monitor API (~/Monitor/api.py) is embedded in the panel file.
# After a panel update, the installed copy is refreshed from it.
update_monitor_api() {
    local panel_py="$USER_HOME/Server Panel/server_panel.py"
    local api_path="$USER_HOME/Monitor/api.py"
    local tmp

    [ -f "$panel_py" ] && [ -f "$api_path" ] || return 0

    tmp="$(mktemp)"

    python3 - "$panel_py" "$tmp" << 'PY'
import ast, sys
src = open(sys.argv[1], encoding="utf-8").read()
for node in ast.parse(src).body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "MONITOR_API_PY":
        open(sys.argv[2], "w", encoding="utf-8").write(ast.literal_eval(node.value))
        sys.exit(0)
sys.exit(1)
PY

    if [ $? -ne 0 ] || [ ! -s "$tmp" ]; then
        echo "WARNING: could not read the Monitor API from the panel - ~/Monitor/api.py left unchanged."
        rm -f "$tmp"
        return 1
    fi

    if cmp -s "$tmp" "$api_path"; then
        echo "Monitor API already up to date."
    else
        cp -a "$api_path" "${BACKUP_DIR:-$USER_HOME}/api.py.bak"
        install -m 644 -o "$CURRENT_USER" -g "$CURRENT_USER" "$tmp" "$api_path"
        echo "Monitor API updated (old copy saved as api.py.bak)."

        if systemctl is-active --quiet monitor; then
            sudo systemctl restart monitor
            echo "Monitor service restarted."
        fi
    fi

    rm -f "$tmp"
}

# ══════════════════════════════════════════════════════════════════════════════
#  MODE: full install or update of an existing installation
#  sudo ./Script_HomeServer-x64.sh            full install (offers update if one is detected)
#  sudo ./Script_HomeServer-x64.sh --update   update only, keeps your data and settings
# ══════════════════════════════════════════════════════════════════════════════

MODE="install"
for arg in "$@"; do
    case "$arg" in
        --update|-u) MODE="update" ;;
    esac
done

if [ "$MODE" = "install" ] && [ -f /etc/systemd/system/filebrowser.service ]; then
    echo -e "${RED}An existing installation was detected on this machine.${RESET}"
    echo -e "${GREEN}Run in UPDATE mode (keeps your data and settings)? [Y/n]: ${RESET}"
    read -r UPDATE_ANSWER < /dev/tty

    if [[ ! "$UPDATE_ANSWER" =~ ^[Nn]$ ]]; then
        MODE="update"
    else
        echo -e "${RED}A full install OVERWRITES smb.conf, the FileBrowser database and .conkyrc.${RESET}"
        echo -e "${GREEN}Type YES to continue with the full install: ${RESET}"
        read -r CONFIRM_FULL < /dev/tty

        if [ "$CONFIRM_FULL" != "YES" ]; then
            echo "Aborted."
            exit 1
        fi
    fi
fi

if [ "$MODE" = "update" ]; then

    echo "=== UPDATE MODE ==="
    echo "Kept untouched: Samba shares, FileBrowser users/database, Conky disks, Tailscale login, installed programs."
    echo "Updated: CPU governor, disk tuning, Conky network interface, firewall (asks), Server Panel (asks)."

    if [ ! -f /etc/systemd/system/filebrowser.service ]; then
        echo -e "${RED}Warning: no previous installation was found. Update mode only refreshes the items above.${RESET}"
    fi

    # ---- backups ----
    BACKUP_DIR="$USER_HOME/homeserver-backup-$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$BACKUP_DIR"

    for f in /etc/hdparm.conf \
             /etc/udev/rules.d/60-ioschedulers.rules \
             /etc/systemd/system/cpu-governor.service \
             "$USER_HOME/.conkyrc"; do
        [ -e "$f" ] && sudo cp -a "$f" "$BACKUP_DIR/"
    done

    sudo ufw status numbered 2>&1 | tee "$BACKUP_DIR/ufw-status.txt" > /dev/null
    sudo chown -R "$CURRENT_USER:$CURRENT_USER" "$BACKUP_DIR"
    echo "Backup saved in: $BACKUP_DIR"

    # ---- CPU governor ----
    echo ""
    echo "=== CPU GOVERNOR ==="
    apply_cpu_governor

    # ---- disks ----
    echo ""
    echo "=== DISK TUNING ==="
    apply_hdd_scheduler
    apply_hdd_spindown

    # ---- Conky network interface ----
    echo ""
    echo "=== CONKY NETWORK INTERFACE ==="

    if [ -f "$USER_HOME/.conkyrc" ]; then
        CONKY_IFACE="$(grep -oP 'downspeed \K[^}\s]+' "$USER_HOME/.conkyrc" | head -1)"
        NET_IFACE="$(ip route show default 2>/dev/null | awk '/default/ {print $5; exit}')"

        if [ -z "$CONKY_IFACE" ]; then
            echo "No network interface found in .conkyrc - skipping."
        elif [ -e "/sys/class/net/$CONKY_IFACE" ]; then
            echo "Interface $CONKY_IFACE exists on this machine - nothing to change."
        elif [ -n "$NET_IFACE" ]; then
            sed -i "s/$CONKY_IFACE/$NET_IFACE/g" "$USER_HOME/.conkyrc"
            chown "$CURRENT_USER:$CURRENT_USER" "$USER_HOME/.conkyrc"
            echo "Conky interface changed: $CONKY_IFACE -> $NET_IFACE (restart Conky to apply)."
        else
            echo "Could not detect the active network interface - skipping."
        fi
    else
        echo ".conkyrc not found - skipping."
    fi

    # ---- firewall ----
    echo ""
    echo "=== FIREWALL ==="
    echo "Ports currently listening on the network (review before enabling the firewall):"
    ss -tuln | awk 'NR==1 || ($5 !~ /^127\./ && $5 !~ /^\[?::1\]?:/)'
    echo ""
    echo "The installer rules deny all incoming traffic except: SSH (if installed), Samba, 8080/tcp,"
    echo "8181/tcp, 28501/udp and everything arriving through Tailscale."
    echo -e "${RED}Anything else listed above will stop being reachable from the network.${RESET}"
    echo -e "${GREEN}Apply the firewall rules now? [y/N]: ${RESET}"
    read -r FW_ANSWER < /dev/tty

    if [[ "$FW_ANSWER" =~ ^[Yy]$ ]]; then
        apply_firewall
        sudo ufw status | head -15
    else
        echo "Firewall skipped."
    fi

    # ---- Server Panel ----
    echo ""
    echo "=== SERVER PANEL ==="
    echo -e "${GREEN}Update the Server Panel (download and recompile)? [Y/n]: ${RESET}"
    read -r PANEL_ANSWER < /dev/tty

    if [[ ! "$PANEL_ANSWER" =~ ^[Nn]$ ]]; then
        if install_panel; then
            update_monitor_api
        fi
    else
        echo "Server Panel skipped."
    fi

    echo ""
    echo "═════════════════════════════════════════════"
    echo "  UPDATE COMPLETED"
    echo "═════════════════════════════════════════════"
    echo "  Backup: $BACKUP_DIR"
    echo "  Recommended: reboot (disk power settings apply at boot)."
    echo "═════════════════════════════════════════════"
    exit 0
fi


# ══════════════════════════════════════════════════════════════════════════════
echo "=== UPDATING SYSTEM ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo apt update && sudo apt upgrade -y

# ══════════════════════════════════════════════════════════════════════════════
echo "=== REMOVING UNNECESSARY PACKAGES ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo apt remove -y --ignore-missing \
    'libreoffice*' thunderbird hexchat \
    transmission-gtk pidgin drawing \
    rhythmbox simple-scan cheese

sudo apt autoremove -y

# ══════════════════════════════════════════════════════════════════════════════
echo "=== DISABLING UNUSED SERVICES ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo systemctl disable bluetooth           2>/dev/null
sudo systemctl disable cups                2>/dev/null
sudo systemctl disable avahi-daemon        2>/dev/null

sudo systemctl disable ModemManager.service    2>/dev/null
sudo systemctl stop    ModemManager.service    2>/dev/null

sudo systemctl disable speech-dispatcher.service 2>/dev/null
sudo systemctl stop    speech-dispatcher.service 2>/dev/null

# ══════════════════════════════════════════════════════════════════════════════
echo "=== DISABLING TRACKER (if present) ==="
# ══════════════════════════════════════════════════════════════════════════════

if command -v tracker3 >/dev/null 2>&1; then
    systemctl --user mask tracker-miner-fs-3.service 2>/dev/null
    systemctl --user stop tracker-miner-fs-3.service 2>/dev/null
    echo "tracker3 disabled."
else
    echo "tracker3 not found — skipping."
fi

# ══════════════════════════════════════════════════════════════════════════════
echo "=== INSTALLING REQUIRED PACKAGES ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo apt install -y \
    samba cifs-utils curl wget net-tools \
    lm-sensors hdparm dconf-cli conky-all \
    zram-tools

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING KERNEL MEMORY PARAMETERS ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo rm -f /etc/sysctl.d/99-swappiness.conf

sudo tee /etc/sysctl.d/99-homeserver.conf > /dev/null << EOF
vm.swappiness=10
vm.vfs_cache_pressure=50
vm.dirty_background_ratio=2
vm.dirty_ratio=10
EOF

sudo sysctl --system

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING CPU GOVERNOR ==="
# ══════════════════════════════════════════════════════════════════════════════

apply_cpu_governor

# ══════════════════════════════════════════════════════════════════════════════
echo "=== INSTALLING PYTHON ENVIRONMENT ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo apt install -y \
    python3 \
    python3-pip \
    python3-tk

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING HDD SCHEDULER ==="
# ══════════════════════════════════════════════════════════════════════════════

apply_hdd_scheduler

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING JOURNAL IN RAM ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo mkdir -p /etc/systemd/journald.conf.d

sudo tee /etc/systemd/journald.conf.d/ram.conf > /dev/null << EOF
[Journal]
Storage=volatile
RuntimeMaxUse=50M
RuntimeKeepFree=30M
MaxRetentionSec=1day
EOF

sudo systemctl restart systemd-journald
sudo journalctl --vacuum-size=50M

# ══════════════════════════════════════════════════════════════════════════════
echo "=== DISABLING DESKTOP ANIMATIONS ==="
# ══════════════════════════════════════════════════════════════════════════════

gsettings set org.gnome.desktop.interface enable-animations false 2>/dev/null
gsettings set org.cinnamon desktop-effects false                  2>/dev/null
gsettings set org.cinnamon.muffin desktop-effects false           2>/dev/null
xfconf-query -c xfwm4 -p /general/use_compositing -s false       2>/dev/null

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING NOATIME ==="
# ══════════════════════════════════════════════════════════════════════════════

if ! grep -q noatime /etc/fstab; then
    sudo cp /etc/fstab /etc/fstab.backup
    sudo sed -i 's/errors=remount-ro/errors=remount-ro,noatime,nodiratime/' /etc/fstab
    sudo sed -i 's/defaults,nofail/defaults,noatime,nodiratime,nofail/'     /etc/fstab
    echo "noatime applied to /etc/fstab."
else
    echo "noatime already present in /etc/fstab — skipping."
fi

sudo mount -o remount /
sudo mount -o remount /mnt/hd2 2>/dev/null

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CREATING SERVER DIRECTORY ==="
# ══════════════════════════════════════════════════════════════════════════════

mkdir -p "$USER_HOME/Server"
chown "$CURRENT_USER":"$CURRENT_USER" "$USER_HOME/Server"
chmod 755 "$USER_HOME/Server"

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING SAMBA ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo cp /etc/samba/smb.conf /etc/samba/smb.conf.bak 2>/dev/null || true

sudo bash -c "cat > /etc/samba/smb.conf << EOF
[global]
workgroup = WORKGROUP
server string = Linux Home Server
security = user
map to guest = never
min protocol = SMB2
deadtime = 15
aio read size = 1
aio write size = 1

[server]
path = $USER_HOME/Server
browseable = yes
read only = no
guest ok = no
valid users = $CURRENT_USER
EOF"

# ══════════════════════════════════════════════════════════════════════════════
echo "=== SETTING SAMBA AND FILEBROWSER PASSWORD ==="
# ══════════════════════════════════════════════════════════════════════════════

GREEN="\033[0;32m"
RED="\033[0;31m"
RESET="\033[0m"

while true; do
    echo -e "${GREEN}Enter the password for Samba and FileBrowser (minimum 12 characters): ${RESET}"
    read -s SMB_PASS < /dev/tty
    echo
    echo -e "${GREEN}Confirm password: ${RESET}"
    read -s SMB_PASS2 < /dev/tty
    echo
    if [ ${#SMB_PASS} -lt 12 ]; then
        echo -e "${RED}Password must contain at least 12 characters.${RESET}"
        continue
    fi
    if [ "$SMB_PASS" != "$SMB_PASS2" ]; then
        echo -e "${RED}Passwords do not match.${RESET}"
        continue
    fi
    break
done

sudo smbpasswd -x "$CURRENT_USER" 2>/dev/null || true
printf "%s\n%s\n" "$SMB_PASS" "$SMB_PASS" | sudo smbpasswd -a "$CURRENT_USER"
sudo smbpasswd -e "$CURRENT_USER"

FB_PASS="$SMB_PASS"

sudo systemctl restart smbd
sudo systemctl enable smbd

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING FIREWALL ==="
# ══════════════════════════════════════════════════════════════════════════════

apply_firewall

# ══════════════════════════════════════════════════════════════════════════════
echo "=== INSTALLING TAILSCALE ==="
# ══════════════════════════════════════════════════════════════════════════════

curl -fsSL https://tailscale.com/install.sh | sh

if ! command -v tailscale >/dev/null 2>&1; then
    echo "Tailscale installation failed."
    exit 1
fi

echo ""
echo "============================================================"
echo "TAILSCALE SETUP"
echo "============================================================"
echo ""
echo "Press ENTER to start the authentication process."
read -p "" < /dev/tty

sudo tailscale up --accept-dns=false < /dev/tty

# ══════════════════════════════════════════════════════════════════════════════
echo "=== REMOVING FIREFOX ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo apt purge -y firefox 'firefox-locale-*'
sudo apt autoremove -y
sudo apt autoclean

# ══════════════════════════════════════════════════════════════════════════════
echo "=== INSTALLING FILEBROWSER ==="
# ══════════════════════════════════════════════════════════════════════════════

curl -fsSL https://raw.githubusercontent.com/filebrowser/get/master/get.sh | bash

sleep 2
command -v filebrowser >/dev/null 2>&1 || {
    echo "FileBrowser install failed"
    exit 1
}
mkdir -p "$USER_HOME/Server"

rm -f "$USER_HOME/filebrowser.db"
touch "$USER_HOME/filebrowser.db"

chown "$CURRENT_USER:$CURRENT_USER" "$USER_HOME/filebrowser.db"
chmod 600 "$USER_HOME/filebrowser.db"

chown -R "$CURRENT_USER:$CURRENT_USER" "$USER_HOME/Server"
chmod 755 "$USER_HOME/Server"

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING FILEBROWSER USER ==="
# ══════════════════════════════════════════════════════════════════════════════

rm -f "$USER_HOME/filebrowser.db"

filebrowser config init -d "$USER_HOME/filebrowser.db"
filebrowser config set -d "$USER_HOME/filebrowser.db" --root "$USER_HOME/Server"

filebrowser users rm admin -d "$USER_HOME/filebrowser.db" 2>/dev/null || true

filebrowser users add "$CURRENT_USER" "$FB_PASS" \
    -d "$USER_HOME/filebrowser.db" \
    --perm.admin \
    --scope "$USER_HOME/Server"

chown "$CURRENT_USER":"$CURRENT_USER" "$USER_HOME/filebrowser.db"
chmod 600 "$USER_HOME/filebrowser.db"

sudo bash -c "cat > /etc/systemd/system/filebrowser.service << EOF
[Unit]
Description=File Browser
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$CURRENT_USER
WorkingDirectory=$USER_HOME
ExecStart=/usr/local/bin/filebrowser \\
    -r $USER_HOME/Server \\
    -d $USER_HOME/filebrowser.db \\
    -a 0.0.0.0 \\
    -p 8080

Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF"

sudo systemctl daemon-reload
sudo systemctl enable filebrowser

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING SENSORS ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo sensors-detect --auto || true

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING HDD SPINDOWN AND POWER MANAGEMENT ==="
# ══════════════════════════════════════════════════════════════════════════════

apply_hdd_spindown

# ══════════════════════════════════════════════════════════════════════════════
echo "=== INSTALLING ANYDESK ==="
# ══════════════════════════════════════════════════════════════════════════════

sudo install -m 0755 -d /etc/apt/keyrings

wget -qO - https://keys.anydesk.com/repos/DEB-GPG-KEY \
    | gpg --dearmor \
    | sudo tee /etc/apt/keyrings/anydesk.gpg > /dev/null

echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/anydesk.gpg] \
http://deb.anydesk.com/ all main" \
    | sudo tee /etc/apt/sources.list.d/anydesk.list

sudo apt update

if ! sudo apt install -y anydesk; then
    echo "AnyDesk not available, installing x11vnc as alternative..."
    sudo apt install -y x11vnc
fi

# ══════════════════════════════════════════════════════════════════════════════
echo "=== CONFIGURING CONKY ==="
# ══════════════════════════════════════════════════════════════════════════════

cat > "$USER_HOME/.conkyrc" << 'EOF'
conky.config = {
    alignment = 'top_right',
    gap_x = 20,
    gap_y = 20,

    minimum_width = 300,
    maximum_width = 400,

    background = false,
    update_interval = 1,
    double_buffer = true,

    own_window = true,
    own_window_type = 'dock',
    own_window_transparent = false,
    own_window_argb_visual = true,
    own_window_argb_value = 220,

    draw_shades = false,
    draw_outline = false,
    draw_borders = false,

    use_xft = true,
    font = 'DejaVu Sans:size=11',
};

conky.text = [[
${alignr}${execi 3600 cat /proc/cpuinfo | grep "model name" | head -1 | cut -d ':' -f2 | sed 's/^ //'}

${color grey}Cores:${color} ${execi 60 nproc}
${color grey}Frequency:${color} ${freq_g}GHz 
${color grey}Temperature:${color} ${execi 5 sensors | grep 'Core 0' | awk '{print $3}'}
${color grey}Usage:${color} ${cpu}% 
${cpubar 8}

${color grey}RAM:${color}
$mem / $memmax
${membar 8}

${color grey}SWAP:${color}
$swap / $swapmax
${swapbar 8}

${color grey}DISK 01 (HDD):${color} ${fs_used_perc /}% 
${fs_bar 8 /}
${fs_used /} / ${fs_size /}

${color grey}NETWORK (LAN):${color}
IP: ${execi 10 hostname -I | awk '{print $1}' | sed 's/^$/Offline/'}
Down: ${downspeed __NET_IFACE__}
Up:     ${upspeed __NET_IFACE__}
Link Speed: ${execi 10 bash -c 's=$(cat /sys/class/net/__NET_IFACE__/speed); if [ "$s" -ge 1000 ]; then echo "$((s/1000)) Gb/s"; else echo "${s} Mb/s"; fi'}

${color grey}FILE BROWSER:${color} \
${if_match ${execi 10 systemctl is-active filebrowser | grep -cx active} == 1}\
${color green}ONLINE${color}\
${else}\
${color red}OFFLINE${color}\
${endif}

${color grey}TAILSCALE:${color}
IP: ${if_up tailscale0}${addr tailscale0}${else}Offline${endif}

${color grey}SYSTEM:${color}
Uptime: ${uptime_short}
]];
EOF

NET_IFACE="$(ip route show default 2>/dev/null | awk '/default/ {print $5; exit}')"
if [ -z "$NET_IFACE" ]; then
    NET_IFACE="$(ls /sys/class/net | grep -v -E '^(lo|tailscale0|docker.*|veth.*|br-.*|virbr.*)$' | head -1)"
fi
sed -i "s/__NET_IFACE__/$NET_IFACE/g" "$USER_HOME/.conkyrc"
echo "Conky network interface: $NET_IFACE"

chown "$CURRENT_USER":"$CURRENT_USER" "$USER_HOME/.conkyrc"

# ══════════════════════════════════════════════════════════════════════════════
echo "=== ENABLING CONKY AUTO START ==="
# ══════════════════════════════════════════════════════════════════════════════

mkdir -p "$USER_HOME/.config/autostart"

cat > "$USER_HOME/.config/autostart/conky.desktop" << EOF
[Desktop Entry]
Type=Application
Exec=conky
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
Name=Conky Monitor
EOF

chown -R "$CURRENT_USER":"$CURRENT_USER" "$USER_HOME/.config"

# ══════════════════════════════════════════════════════════════════════════════
echo "=== DESKTOP SHORTCUTS ==="
# ══════════════════════════════════════════════════════════════════════════════

DESKTOP_DIR=$(sudo -u "$CURRENT_USER" xdg-user-dir DESKTOP 2>/dev/null)
if [ -z "$DESKTOP_DIR" ]; then
    DESKTOP_DIR="$USER_HOME/Desktop"
fi
mkdir -p "$DESKTOP_DIR"

cat > "$DESKTOP_DIR/Server.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Link
Name=Server Folder
Comment=
Icon=web-icq
URL=$USER_HOME/Server/
EOF

cat > "$DESKTOP_DIR/Conky.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Link
Name=Conky Configuration
Comment=
Icon=utilities-system-monitor
URL=$USER_HOME/.conkyrc
EOF

chmod +x "$DESKTOP_DIR"/*.desktop 2>/dev/null
chown "$CURRENT_USER:$CURRENT_USER" "$DESKTOP_DIR"/*.desktop 2>/dev/null

# ══════════════════════════════════════════════════════════════════════════════
echo "=== SERVER PANEL (OPTIONAL) ==="
# ══════════════════════════════════════════════════════════════════════════════

echo -e "${GREEN}Install the Server Panel? [Y/n]: ${RESET}"
read -r PANEL_ANSWER < /dev/tty

if [[ ! "$PANEL_ANSWER" =~ ^[Nn]$ ]]; then
    install_panel
else
    echo "Server Panel skipped."
fi

echo "=== STARTING FILEBROWSER ==="
sudo systemctl restart filebrowser
sleep 2

# ══════════════════════════════════════════════════════════════════════════════
echo "=== TAILSCALE FUNNEL (OPTIONAL) ==="
# ══════════════════════════════════════════════════════════════════════════════

echo -e "${RED}WARNING: Funnel makes FileBrowser reachable from the whole internet.${RESET}"
echo -e "${GREEN}Publish FileBrowser with Tailscale Funnel? [y/N]: ${RESET}"
read -r FUNNEL_ANSWER < /dev/tty

if [[ "$FUNNEL_ANSWER" =~ ^[Yy]$ ]]; then
    timeout 60 sudo tailscale funnel --bg --https=443 http://127.0.0.1:8080 \
        || echo "Funnel not enabled. Enable HTTPS and Funnel for this node in the Tailscale admin console."
    sudo tailscale funnel status
else
    echo "Funnel skipped (can be configured later in the Tailscale tab of the Server Panel)."
fi

# ══════════════════════════════════════════════════════════════════════════════
echo ""
echo "===== VALIDATION ====="
# ══════════════════════════════════════════════════════════════════════════════

echo ""
echo "--- CPU Governor ---"
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null || echo "cpufreq not available"

echo ""
echo "--- Kernel Parameters ---"
sysctl vm.swappiness
sysctl vm.vfs_cache_pressure
sysctl vm.dirty_background_ratio
sysctl vm.dirty_ratio

echo ""
echo "--- SWAP / ZRAM ---"
swapon --show

echo ""
echo "--- noatime mounts ---"
mount | grep noatime

echo ""
echo "--- Journal disk usage ---"
journalctl --disk-usage

echo ""
echo "--- I/O Schedulers ---"
for blk in /sys/block/sd*; do
    [ -e "$blk/queue/scheduler" ] || continue
    echo "$(basename "$blk"): $(cat "$blk/queue/scheduler")"
done

echo ""
echo "--- Firewall ---"
sudo ufw status | head -15

echo ""
echo "--- Memory ---"
free -h

echo ""

HOSTNAME_LOCAL=$(hostname)
TAILSCALE_IP=$(tailscale ip -4)

echo "═════════════════════════════════════════════"
echo "  SETUP COMPLETED "
echo "═════════════════════════════════════════════"
echo ""
echo "  Tailscale IP: $TAILSCALE_IP"
echo "  Samba:        smb://$HOSTNAME_LOCAL/server"
echo "  FileBrowser:  http://$TAILSCALE_IP:8080"
echo ""
echo "  Recommended: reboot the system now."
echo "═════════════════════════════════════════════"
