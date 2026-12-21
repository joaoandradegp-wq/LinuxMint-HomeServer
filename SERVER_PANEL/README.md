<h1 align="center">🖥️ Server Panel</h1>

<p align="center">
Server Panel is a lightweight graphical management application designed to manage and monitor essential components of a Linux home server.
It provides a simple Tkinter interface for managing Samba shares, Conky disk monitoring, FileBrowser, Tailscale Funnel and an integrated Server Monitor API.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Status-Stable-success">
  <img src="https://img.shields.io/badge/Platform-Linux%20Mint%2022.3%20XFCE-blue">
  <img src="https://img.shields.io/badge/Language-Python-purple">
  <img src="https://img.shields.io/badge/GUI-Tkinter-green">
  <img src="https://img.shields.io/badge/API-FastAPI-orange">
</p>

---

## ✨ Overview

The graphical interface is built with <b>Python and Tkinter</b>, with one tab per area: Samba Shares, Conky Disks, FileBrowser, Tailscale and Server Monitor.

The integrated monitoring service uses <b>FastAPI, Uvicorn and psutil</b>, running as a dedicated <code>systemd</code> service on port <b>8181</b>.

---

## 🚀 Features

<table>

<tr>

<td width="50%" valign="top">

<h3>📁 Samba Shares</h3>

<ul>
<li>Add, edit and delete network shares (double-click to edit)</li>
<li>Creates missing folders with <code>755</code> permissions</li>
<li>Applies the configuration and restarts Samba after saving</li>
</ul>

<p><b>Configuration:</b> <code>/etc/samba/smb.conf</code></p>

<p><b>Service:</b> <code>smbd</code></p>
<br>
</td>

<td width="50%" valign="top">

<h3>📊 Conky Disks</h3>

<ul>
<li>Add, edit and remove monitored disks (double-click to edit)</li>
<li>Generates the disk lines automatically</li>
<li>Updates <code>~/.conkyrc</code> and restarts Conky after changes</li>
</ul>

<p><b>Configuration:</b> <code>~/.conkyrc</code></p>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>🌐 FileBrowser</h3>

<ul>
<li>Shows the service status and the configured root path</li>
<li>Start, stop and refresh the service</li>
<li>Start/Stop controls follow the service state</li>
</ul>

<p><b>Service:</b> <code>filebrowser</code></p>

<p>The root path is read from the systemd unit (<code>-r</code> parameter). Internet access is configured in the <b>Tailscale</b> tab.</p>

</td>

<td width="50%" valign="top">

<h3>⛓️ Tailscale</h3>

<ul>
<li>Shows the <code>tailscaled</code> and Funnel status (ONLINE/OFFLINE)</li>
<li>Lists every published route with its public HTTPS URL and local destination</li>
<li>Add, edit and remove routes individually, or disable all at once</li>
<li>Presets for FileBrowser, Monitor page and Monitor API</li>
<li>Public port: 443, 8443 or 10000</li>
</ul>

<p>Requires Tailscale with Funnel allowed on the tailnet. Visitors do not need Tailscale installed.</p>

<p>⚠️ Every published route is open to the whole internet. Use a strong password on FileBrowser and a token or password on any API.</p>
<br>
</td>

</tr>

</table>

<p><i>Click a section below to expand it.</i></p>

<details>
<summary><h2>📡 Server Monitor</h2></summary>

The <b>Server Monitor</b> is installed and managed from its own tab.

<ul>
<li>Installs the environment automatically: Python virtual environment, FastAPI, Uvicorn, psutil and a systemd service</li>
<li>Start, stop and restart the service</li>
<li>Real-time view of CPU, RAM, Swap, disk, network, services and uptime</li>
</ul>

<p><b>Files:</b> <code>~/Monitor/api.py</code>, <code>~/Monitor/web/</code>, <code>~/Monitor/web.bat</code> and <code>/etc/systemd/system/monitor.service</code></p>

</details>

<details>
<summary><h2>📊 Monitoring API</h2></summary>

The API returns one metric per line, in plain text, using the <code>KEY=VALUE</code> format:

<pre><code>http://SERVER_NAME:8181/api/monitor</code></pre>

or, when the route is published in the Tailscale tab:

<pre><code>https://SERVER.TAILNET.ts.net/api/monitor</code></pre>

The exact values depend on the hardware, network configuration and services running on the server.

<table>

<tr>
<td><b>System</b></td>
<td><code>HOSTNAME</code>, <code>UPTIME</code></td>
</tr>

<tr>
<td><b>CPU</b></td>
<td><code>CPU_MODEL</code>, <code>CPU_CORES</code>, <code>CPU_THREADS</code>, <code>CPU_FREQ</code> (GHz), <code>CPU_TEMP</code> (when available), <code>CPU_USAGE</code> (%)</td>
</tr>

<tr>
<td><b>Memory</b></td>
<td><code>RAM_USED</code>, <code>RAM_TOTAL</code>, <code>RAM_PERCENT</code>, <code>SWAP_USED</code>, <code>SWAP_TOTAL</code>, <code>SWAP_PERCENT</code> (GB and %)</td>
</tr>

<tr>
<td><b>Disk</b></td>
<td><code>DISK_USED</code>, <code>DISK_TOTAL</code>, <code>DISK_PERCENT</code> (root filesystem)</td>
</tr>

<tr>
<td><b>Network</b></td>
<td><code>LAN_IP</code>, <code>DOWNLOAD</code> and <code>UPLOAD</code> (MB/s), <code>LINK_SPEED</code></td>
</tr>

<tr>
<td><b>Services</b></td>
<td><code>FILEBROWSER</code>, <code>TAILSCALE</code>, <code>TAILSCALE_IP</code>, <code>QUAKEWORLD</code>, <code>QUAKEWORLD_PORT</code></td>
</tr>

</table>

<b>QuakeWorld:</b> the server is detected by the <code>qwsv</code> process and its <code>-port</code> parameter, for example <code>QUAKEWORLD=ONLINE</code> and <code>QUAKEWORLD_PORT=27500</code>.
Server Panel only <b>monitors</b> it. For administration, use the <a href="https://github.com/joaoandradegp-wq/DOS-Game_Launcher/tree/main/DEV/qw_server">QuakeWorld Server Panel</a>.

</details>

<details>
<summary><h2>⛓️ Tailscale Funnel Routes</h2></summary>

Funnel publishes local services on the public HTTPS address of the server. The port never appears in the public URL: it is only used in the <b>destination</b>.

<table>

<tr>
<td><b>Public URL</b></td>
<td><b>Destination</b></td>
</tr>

<tr>
<td><code>https://SERVER.TAILNET.ts.net/</code></td>
<td><code>http://127.0.0.1:8080</code> (FileBrowser)</td>
</tr>

<tr>
<td><code>https://SERVER.TAILNET.ts.net/monitor</code></td>
<td><code>http://127.0.0.1:8181/monitor</code> (Monitor page)</td>
</tr>

<tr>
<td><code>https://SERVER.TAILNET.ts.net/api/monitor</code></td>
<td><code>http://127.0.0.1:8181/api/monitor</code> (Monitor API)</td>
</tr>

</table>

Commands used by the panel:

<pre><code># publish a route
sudo tailscale funnel --bg --https=443 --set-path=/monitor http://127.0.0.1:8181/monitor

# remove a route
sudo tailscale funnel --https=443 --set-path=/monitor off

# remove everything
sudo tailscale funnel reset</code></pre>

How routes work:

<ul>
<li>Funnel serves <b>HTTPS only</b>. Plain <code>http://</code> on port 80 is not published.</li>
<li>The public path is replaced by the destination, so keep the <b>local path equal to the public path</b>. The most specific matching path always wins.</li>
<li>Publish only the paths you need. Publishing the whole <code>/api</code> would capture the FileBrowser's own <code>/api/...</code> routes (login, share links) and break them.</li>
</ul>

</details>

<details>
<summary><h2>🏗️ Architecture</h2></summary>

<pre><code>                         Linux Home Server
                                │
                  ┌─────────────┴─────────────┐
                  │                           │
                  ▼                           ▼
              Server Panel             QuakeWorld Server
                  │                           │
   ┌────────┬─────┴────┬───────────┐          │
   │        │          │           │          │
 Samba    Conky   FileBrowser  Tailscale      │
   │        │          │           │          │
   └────────┴─────┬────┴───────────┘          │
                  │                           │
                  ▼                           │
            Server Monitor ◄──────────────────┘
                  │
                  ▼
              FastAPI
                  │
                  ├── /monitor
                  │
                  └── /api/monitor
                         │
                       :8181

   Internet ──► Tailscale Funnel (HTTPS :443)
                  │
                  ├── /             ──► FileBrowser  :8080
                  ├── /monitor      ──► Monitor      :8181
                  └── /api/monitor  ──► Monitor API  :8181</code></pre>

</details>

---

## 🛠️ Technologies

<table>

<tr>
<td><b>Language</b></td>
<td>Python 3</td>
</tr>

<tr>
<td><b>GUI</b></td>
<td>Tkinter / ttk</td>
</tr>

<tr>
<td><b>API Framework</b></td>
<td>FastAPI</td>
</tr>

<tr>
<td><b>API Server</b></td>
<td>Uvicorn</td>
</tr>

<tr>
<td><b>System Monitoring</b></td>
<td>psutil</td>
</tr>

<tr>
<td><b>File Sharing</b></td>
<td>Samba</td>
</tr>

<tr>
<td><b>Disk Monitoring</b></td>
<td>Conky</td>
</tr>

<tr>
<td><b>File Management</b></td>
<td>FileBrowser</td>
</tr>

<tr>
<td><b>Remote Access</b></td>
<td>Tailscale (VPN and Funnel)</td>
</tr>

<tr>
<td><b>Game Server</b></td>
<td>QuakeWorld Server</td>
</tr>

<tr>
<td><b>Service Management</b></td>
<td>systemd</td>
</tr>

</table>

---

<p align="center">
  <b>Home Server Control Panel</b><br>
  Lightweight server management, service control and system monitoring.
</p>
