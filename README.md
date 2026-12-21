<h1 align="center">
  <img width="400" src="https://github.com/user-attachments/assets/73b6b519-5af7-4bb3-8346-5e91be7a7f7f" />
</h1>

<p align="center">
Lightweight Home Server is an automated setup script that transforms old or low-spec machines into efficient always-on home servers.
It focuses on minimal resource usage while providing file sharing, secure remote access, a built-in firewall, web-based file management, remote desktop support, system monitoring with a built-in API, and a graphical Server Panel.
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

```bash
curl -fsSL https://raw.githubusercontent.com/joaoandradegp-wq/LinuxMint-HomeServer/refs/heads/main/Script_HomeServer-x64.sh | sudo bash
```

> If an existing installation is detected, the script offers **update mode** automatically.
> A full install **overwrites** `smb.conf`, the FileBrowser database and `.conkyrc`, so it asks you to type `YES` first.

#### 🖥️ Server Panel + Server Monitor API Add-on

The main script offers to install the **Server Panel** during setup. It can also be installed on its own:

```bash
curl -fsSL https://raw.githubusercontent.com/joaoandradegp-wq/LinuxMint-HomeServer/refs/heads/main/SERVER_PANEL/install.sh | bash
```

> **Recommended:** manage Samba shares, Conky disks, FileBrowser, Tailscale Funnel and the Server Monitor API through a graphical interface.

<br>

| Version | Architecture | Release | Download |
|----------|-------------|---------|----------|
| Linux Mint 22.3 XFCE | **64-bit (x64)** | **v2.4** | <a href="https://raw.githubusercontent.com/joaoandradegp-wq/LinuxMint-HomeServer/refs/heads/main/Script_HomeServer-x64.sh"><b>Click here</b></a> |
| Server Panel + Server Monitor API | **Python 3** | **v1.5** | <a href="https://github.com/joaoandradegp-wq/LinuxMint-HomeServer/tree/main/SERVER_PANEL"><b>Click here</b></a> |

---

## ✨ Script Details

<table>

<tr>

<td width="50%" valign="top">

<h3>📁 File Server (Samba)</h3>

<ul>
<li>Share <code>~/Server</code>, created automatically for the detected user</li>
<li>SMB2 or newer, authentication required, no guest access</li>
<li>One password (minimum 12 characters) shared with FileBrowser</li>
<li>Starts on boot and works with Windows, Linux and mobile devices</li>
</ul>

<br>

</td>

<td width="50%" valign="top">

<h3>🌐 Remote Access (VPN)</h3>

<ul>
<li>Tailscale VPN, no port forwarding required</li>
<li>Shows the assigned Tailscale IP after installation</li>
<li>Optional Tailscale Funnel to publish FileBrowser (asked during install, disabled by default)</li>
<li>Funnel can be changed later from the Server Panel</li>
</ul>

<br>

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

<br>

</td>

<td width="50%" valign="top">

<h3>💻 Web File Manager</h3>

<ul>
<li>FileBrowser installed as a systemd service</li>
<li>Admin user created with your system username</li>
<li>Upload, download and manage files from the browser</li>
<li>Start/Stop from the Server Panel</li>
</ul>

<pre><code>http://SERVER_IP:8080</code></pre>

<br>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>⚡ System Optimization</h3>

<ul>
<li>Removes unnecessary packages (LibreOffice, Thunderbird, Firefox and others)</li>
<li>Disables unused services (Bluetooth, CUPS, Avahi, ModemManager, Speech Dispatcher)</li>
<li>Mint Report tray disabled to avoid constant CPU use</li>
<li>Tracker indexing and desktop animations disabled</li>
<li>Kernel memory tuning and ZRAM</li>
<li>Journal kept in RAM (50 MB limit) to reduce disk writes</li>
</ul>

<br>

</td>

<td width="50%" valign="top">

<h3>⚙️ Kernel & Storage Tuning</h3>

<ul>
<li>CPU governor <code>schedutil</code> (falls back to <code>powersave</code> on <code>intel_pstate</code>, skipped without cpufreq)</li>
<li>HDD scheduler <code>mq-deadline</code> on rotational disks</li>
<li>HDD power management with spindown after 15 minutes, using stable <code>/dev/disk/by-id</code> paths</li>
<li><code>noatime</code> and <code>nodiratime</code></li>
<li>Persistent through systemd and udev</li>
</ul>

<br>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>📊 Monitoring (Conky HUD)</h3>

<ul>
<li>CPU usage and temperature, RAM, swap and disk usage</li>
<li>LAN IP, link speed and Tailscale IP</li>
<li>FileBrowser status and system uptime</li>
<li>Network interface detected automatically</li>
<li>Auto-starts as a lightweight desktop overlay</li>
</ul>

<br>

</td>

<td width="50%" valign="top">

<h3>📡 Server Monitor API</h3>

<ul>
<li>Integrated FastAPI monitoring server</li>
<li>Real-time CPU, RAM, swap, disk, network, services, Tailscale and uptime</li>
<li>Refreshed automatically when the Server Panel is updated</li>
</ul>

<pre><code>http://SERVER_NAME:8181/api/monitor</code></pre>

<br>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>🛡️ Firewall (UFW) <sup>NEW</sup></h3>

<ul>
<li>Denies all incoming traffic by default and allows outgoing</li>
<li>Allowed: SSH (only if installed), Samba, <code>8080/tcp</code>, <code>8181/tcp</code>, <code>28501/udp</code> (QuakeWorld) and all Tailscale traffic</li>
<li>In update mode, the listening ports are shown and the rules are only applied after your confirmation</li>
</ul>

<br>

</td>

<td width="50%" valign="top">

<h3>🔄 Update Mode <sup>NEW</sup></h3>

<ul>
<li>Run with <code>--update</code> (or <code>-u</code>)</li>
<li>Keeps Samba shares, FileBrowser users, Conky disks, Tailscale login and installed programs</li>
<li>Refreshes CPU governor, disk tuning, Mint Report tray and Conky network interface</li>
<li>Optionally applies the firewall and recompiles the Server Panel</li>
<li>Backs up changed configs to <code>~/homeserver-backup-DATE_TIME</code></li>
</ul>

<br>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>🖥️ Server Panel</h3>

<ul>
<li>Tkinter application offered during install, compiled into a single executable</li>
<li>Desktop shortcut created automatically</li>
<li>Previous working version kept if a download or build fails</li>
<li>Tabs: Samba Shares, Conky, FileBrowser, Tailscale Funnel and Server Monitor</li>
</ul>

<br>

</td>

<td width="50%" valign="top">

<h3>🧠 Smart Installer</h3>

<ul>
<li>Detects an existing installation and offers update mode</li>
<li>Confirmation before overwriting an existing install</li>
<li>Password validation (minimum 12 characters, with confirmation)</li>
<li>Desktop shortcuts for Server Folder, Conky and Server Panel</li>
<li>Log saved to <code>~/homeserver-setup-DATE_TIME.log</code>, plus a validation report</li>
</ul>

<br>

</td>

</tr>

</table>

---

## 🎯 Target Use Cases

<ul>
<li>Old laptops and desktops</li>
<li>Home NAS / file server</li>
<li>Personal cloud storage</li>
<li>Remote access node</li>
<li>Low-power always-on machine</li>
</ul>

---

## 📌 Access Points

<h3>🏠 Internal Network (LAN)</h3>

<pre><code>Samba               smb://SERVER_IP/server
FileBrowser         http://SERVER_IP:8080
Server Monitor      http://SERVER_NAME:8181/monitor
Server Monitor API  http://SERVER_NAME:8181/api/monitor</code></pre>

<h3>🔒 Tailscale (VPN)</h3>

<pre><code>Samba               smb://TAILSCALE_IP/server
FileBrowser         http://TAILSCALE_IP:8080
Server Monitor      http://TAILSCALE_IP:8181/monitor
Server Monitor API  http://TAILSCALE_IP:8181/api/monitor</code></pre>

<h3>🌐 Tailscale Funnel (Public)</h3>

<pre><code>Server Monitor      https://SERVER_NAME.TAILNET_NAME.ts.net/monitor
Server Monitor API  https://SERVER_NAME.TAILNET_NAME.ts.net/api/monitor</code></pre>

---

## ⚠️ Notes

<ul>
<li>Designed for Linux Mint 22.3 XFCE (64-bit), requires sudo and an internet connection during installation</li>
<li>Firefox is removed during a full install, so keep another browser if you need one</li>
<li>The firewall blocks any incoming port not listed above; open extra ports with <code>sudo ufw allow</code></li>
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
