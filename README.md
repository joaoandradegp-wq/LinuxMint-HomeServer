<h1 align="center">
  <img width="400" src="https://github.com/user-attachments/assets/73b6b519-5af7-4bb3-8346-5e91be7a7f7f" />
</h1>

<p align="center">
Lightweight Home Server is an automated setup script that transforms old or low-spec machines into efficient always-on home servers.
It focuses on minimal resource usage while providing file sharing, secure remote access, a built-in firewall, web-based file management, remote desktop support, real-time system monitoring, a built-in monitoring API, and an intuitive graphical Server Panel.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Stable-success">
  <img src="https://img.shields.io/badge/Platform-Linux%20Mint%2022.3%20XFCE-blue">
  <img src="https://img.shields.io/badge/Optimized-Home%20Server-orange">
  <img src="https://img.shields.io/badge/Language-EN-purple">
  <img src="https://img.shields.io/badge/Python-Tkinter%20GUI-green">
</p>

---

### ⬇️ Releases

#### 🟢 Linux Mint Home Server (64-bit)

**Full install:**

```bash
curl -fsSL https://raw.githubusercontent.com/joaoandradegp-wq/LinuxMint_HomeServer/refs/heads/main/Script_HomeServer-x64.sh | sudo bash
```

**Update an existing install** (keeps your shares, users, disks and Tailscale login):

```bash
curl -fsSL https://raw.githubusercontent.com/joaoandradegp-wq/LinuxMint-HomeServer/refs/heads/main/Script_HomeServer-x64.sh | sudo bash -s -- --update
```

> If the script detects an existing installation, it offers to run in **update mode** automatically.
> A full install **overwrites** `smb.conf`, the FileBrowser database and `.conkyrc`, so it asks for explicit confirmation (`YES`) before continuing.

#### 🖥️ Server Panel + Server Monitor API Add-on

The main script now offers to install the **Server Panel** during setup (and to update it in update mode).
It can also be installed on its own:

```bash
curl -fsSL https://raw.githubusercontent.com/joaoandradegp-wq/LinuxMint_HomeServer/refs/heads/main/SERVER_PANEL/install.sh | bash
```

> **Recommended:** Install the **Server Panel** to manage your Home Server components through a graphical interface.  
> It provides controls for **Samba Shares, Conky disks, FileBrowser service, Server Monitor API and Tailscale Funnel**, including service status and monitoring data.

<br>

| Version | Architecture | Release | Download |
|----------|-------------|---------|----------|
| Linux Mint 22.3 XFCE | **64-bit (x64)** | **v2.4** | <a href="https://raw.githubusercontent.com/joaoandradegp-wq/LinuxMint_HomeServer/refs/heads/main/Script_HomeServer-x64.sh"><b>Click here</b></a> |
| Server Panel + Server Monitor API | **Python 3** | **v1.5** | <a href="https://github.com/joaoandradegp-wq/LinuxMint-HomeServer/tree/main/SERVER_PANEL"><b>Click here</b></a> |

---

## ✨ Script Details

<table>

<tr>

<td width="50%" valign="top">

<h3>📁 File Server (Samba)</h3>

<ul>

<li>Dynamic user detection (SUDO_USER / current user)</li>

<li>Automatic shared directory creation</li>

</ul>

<pre><code>~/Server</code></pre>

<ul>

<li>Pre-configured Samba service (SMB2 or newer, no guest access)</li>

<li>Local network access</li>

<li>User authentication</li>

<li>Single password (minimum 12 characters) shared with FileBrowser</li>

<li>Auto-start on boot</li>

<li>Compatible with Windows, Linux and mobile devices</li>

<li>Fully manageable through the Server Panel</li>

</ul>

<br>

</td>

<td width="50%" valign="top">

<h3>🌐 Remote Access (VPN)</h3>

<ul>

<li>Secure VPN access using Tailscale</li>

<li>No port forwarding required</li>

<li>Private network access from anywhere</li>

<li>Displays assigned Tailscale IP after installation</li>

<li>Optional Tailscale Funnel to publish FileBrowser on the internet (asked during install, disabled by default)</li>

<li>Funnel can also be enabled/disabled later from the Server Panel</li>

</ul>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>🖥️ Remote Desktop</h3>

<ul>

<li>Automatic AnyDesk installation</li>

<li>Fallback to x11vnc if unavailable</li>

<li>Full remote desktop control</li>

</ul>

</td>

<td width="50%" valign="top">

<h3>💻 Web File Manager</h3>

<ul>

<li>Automatic FileBrowser installation</li>

<li>Runs as a systemd service</li>

<li>Admin user created automatically with your system username</li>

<li>Start/Stop directly from the Server Panel</li>

</ul>

<p><b>Access:</b></p>

<pre><code>http://SERVER_IP:8080</code></pre>

<ul>

<li>Upload / Download files</li>

<li>Browser-based file management</li>

<li>Remote access via web interface</li>

</ul>

<br>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>⚡ System Optimization</h3>

<ul>

<li>Removal of unnecessary packages (LibreOffice, Thunderbird, Firefox, Hexchat, Pidgin, Rhythmbox and others)</li>

<li>Disabled unnecessary background services (Bluetooth, CUPS, Avahi, ModemManager, Speech Dispatcher)</li>

<li>Tracker indexing disabled</li>

<li>Desktop animations disabled</li>

<li>Kernel memory tuning (swappiness, cache pressure, dirty ratios)</li>

<li>System journal kept in RAM (limited to 50 MB)</li>

<li>Reduced disk writes</li>

<li>ZRAM enabled</li>

</ul>

<br>

</td>

<td width="50%" valign="top">

<h3>⚙️ Kernel & Storage Tuning</h3>

<ul>

<li>CPU governor set to <code>schedutil</code> (falls back to <code>powersave</code> on <code>intel_pstate</code>; skipped if cpufreq is unavailable)</li>

<li>HDD I/O scheduler set to <code>mq-deadline</code> (rotational disks only)</li>

<li>HDD power management (APM)</li>

<li>Automatic HDD spindown after 15 minutes of inactivity</li>

<li>HDDs identified by stable <code>/dev/disk/by-id</code> paths</li>

<li>Filesystem optimizations:</li>

<ul>

<li>noatime</li>

<li>nodiratime</li>

</ul>

<li>Persistent configuration via systemd and udev</li>

</ul>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>📊 Monitoring (Conky HUD)</h3>

<ul>

<li>CPU usage & temperature</li>

<li>RAM & swap usage</li>

<li>Disk usage</li>

<li>LAN IP</li>

<li>Ethernet Link Speed</li>

<li>Network interface detected automatically</li>

<li>FileBrowser status</li>

<li>Tailscale IP</li>

<li>System uptime</li>

</ul>

<p>Auto-starts as a lightweight desktop overlay.</p>

<br>

</td>

<td width="50%" valign="top">

<h3>📡 Server Monitor API <sup>NEW</sup></h3>

<ul>

<li>Integrated FastAPI monitoring server</li>

<li>Real-time server metrics</li>

<li>System information</li>

<li>CPU monitoring</li>

<li>RAM monitoring</li>

<li>Swap monitoring</li>

<li>Disk monitoring</li>

<li>Network traffic monitoring</li>

<li>Service status monitoring</li>

<li>Tailscale status</li>

<li>Server uptime</li>

<li>Refreshed automatically when the Server Panel is updated</li>

</ul>

<pre><code>http://SERVER_NAME:8181/api/monitor</code></pre>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>🛡️ Firewall (UFW) <sup>NEW</sup></h3>

<ul>

<li>Deny all incoming traffic by default</li>

<li>Allow all outgoing traffic</li>

<li>Allowed incoming:</li>

<ul>

<li>SSH (only if an SSH server is installed, to avoid lockouts)</li>

<li>Samba (LAN)</li>

<li>FileBrowser (<code>8080/tcp</code>)</li>

<li>Server Monitor API (<code>8181/tcp</code>)</li>

<li>QuakeWorld server (<code>28501/udp</code>)</li>

<li>Everything arriving through Tailscale</li>

</ul>

<li>In update mode, the currently listening ports are shown and the firewall is only applied after your confirmation</li>

</ul>

<br>

</td>

<td width="50%" valign="top">

<h3>🔄 Update Mode <sup>NEW</sup></h3>

<ul>

<li>Run with <code>--update</code> (or <code>-u</code>)</li>

<li>Keeps Samba shares, FileBrowser users/database, Conky disks, Tailscale login and installed programs</li>

<li>Refreshes CPU governor, disk tuning and Conky network interface</li>

<li>Optionally applies the firewall rules</li>

<li>Optionally downloads and recompiles the Server Panel</li>

<li>Automatic backup of the changed configs before anything is touched:</li>

<ul>

<li><code>~/homeserver-backup-DATE_TIME</code></li>

</ul>

</ul>

<br>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>🖥️ Server Panel <sup>NEW</sup></h3>

<ul>

<li>Modern Tkinter management application</li>

<li>Offered during the main install, compiled into a single executable (PyInstaller)</li>

<li>Desktop shortcut created automatically</li>

<li>The previous working version is kept if a download or build fails</li>

<li>Tabbed interface</li>

<ul>

<li>📁 Samba Shares</li>

<li>📊 Conky Manager</li>

<li>🌐 FileBrowser</li>

<li>📡 Server Monitor</li>

<li>⛓️ Tailscale VPN</li>

</ul>

<li>Create/Edit/Delete Samba shares</li>

<li>Configure Conky disks</li>

<li>Manage FileBrowser service</li>

<li>Enable/Disable Tailscale Funnel</li>

<li>Install and manage Server Monitor</li>

<li>Live monitoring data viewer</li>

</ul>

<br>

</td>

<td width="50%" valign="top">

<h3>🧠 Smart Installer</h3>

<ul>

<li>Detects an existing installation and offers update mode</li>

<li>Automatic user detection</li>

<li>Automatic desktop shortcuts (Server Folder, Conky Configuration, Server Panel)</li>

<li>Automatic password validation (minimum 12 characters, with confirmation)</li>

<li>Safety confirmation before overwriting an existing install</li>

<li>Full installation log saved to <code>~/homeserver-setup-DATE_TIME.log</code></li>

<li>Validation report and detailed completion summary</li>

<li>Optimized for Linux Mint 22.3 XFCE</li>

</ul>

</td>

</tr>

</table>

---

## 🎯 Target Use Cases

<ul>

<li>Old laptops and desktops</li>

<li>Home NAS / File Server</li>

<li>Personal cloud storage</li>

<li>Remote access node</li>

<li>API monitoring server</li>

<li>Low-power always-on machine</li>

</ul>

---

## 📌 Access Points

<p><b>Samba (LAN)</b></p>

<pre><code>smb://SERVER_IP/server</code></pre>

<p><b>FileBrowser</b></p>

<pre><code>http://SERVER_IP:8080</code></pre>

<p><b>Server Monitor API</b></p>

<pre><code>http://SERVER_NAME:8181/api/monitor</code></pre>

---

## ⚠️ Notes

<ul>

<li>Designed for Linux Mint 22.3 XFCE (64-bit)</li>

<li>Requires sudo privileges</li>

<li>Internet connection required during installation</li>

<li>Network interface is detected automatically, and Conky is adjusted if it changes (update mode)</li>

<li>Firefox is removed during a full install; make sure you have another browser if you need one</li>

<li>The firewall blocks any incoming port not listed above — open extra ports with <code>sudo ufw allow</code></li>

<li>Rebooting after install or update is recommended (disk power settings apply at boot)</li>

</ul>

---

## 📸 Preview

<p align="center">
  <img width="500" alt="image" src="https://github.com/user-attachments/assets/4a9a264e-706a-40cf-89d2-58ab36962737" />
</p>

---

## 📸 Server Project (VHS Case)

<p align="center">
<img width="250" src="https://github.com/user-attachments/assets/865475c4-c716-4783-b014-eb803b48e3a4" />
<img width="250" src="https://github.com/user-attachments/assets/1299835f-8826-4ca6-badc-f688f726b320" /><br>
<img width="250" src="https://github.com/user-attachments/assets/5bc835c1-9d4f-4bac-9c8d-a5916e34a222" />
<img width="250" src="https://github.com/user-attachments/assets/3b29c7b0-6788-467b-95d0-4bbd265b1cb3" />
</p>

---

<p align="center">
Made for lightweight server enthusiasts. 🐧
</p>
