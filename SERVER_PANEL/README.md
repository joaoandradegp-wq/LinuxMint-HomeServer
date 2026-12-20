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

The <b>Server Panel</b> provides a graphical interface for managing common services and configuration files on a lightweight Linux home server.

The application contains five main management areas, one per tab:

<ul>
<li>📁 Samba Shares</li>
<li>📊 Conky Disks</li>
<li>🌐 FileBrowser</li>
<li>⛓️ Tailscale (Funnel)</li>
<li>📡 Server Monitor</li>
</ul>

The graphical interface is built with <b>Python and Tkinter</b>.

The integrated monitoring service uses <b>FastAPI, Uvicorn and psutil</b>, running as a dedicated <code>systemd</code> service on port <b>8181</b>.

The application also provides automatic installation and basic recovery of the Server Monitor components.

---

## 🚀 Features

<table>

<tr>

<td width="50%" valign="top">

<h3>📁 Samba Shares</h3>

<ul>
<li>Read configured Samba shares</li>
<li>Add new network shares</li>
<li>Edit existing shares</li>
<li>Delete shares from the graphical list</li>
<li>Configure shared folder paths</li>
<li>Create missing directories automatically</li>
<li>Apply <code>755</code> directory permissions</li>
<li>Generate and apply the Samba configuration</li>
<li>Restart the Samba service automatically after saving</li>
<li>Double-click a share to edit it</li>
</ul>

<p><b>Configuration:</b></p>

<pre><code>/etc/samba/smb.conf</code></pre>

<p><b>Service:</b></p>

<pre><code>smbd</code></pre>

</td>

<td width="50%" valign="top">

<h3>📊 Conky Disks</h3>

<ul>
<li>Read disks configured in Conky</li>
<li>Add monitored disks</li>
<li>Edit disk names</li>
<li>Edit mount points</li>
<li>Remove disks from the configuration</li>
<li>Automatically generate disk monitoring lines</li>
<li>Update <code>~/.conkyrc</code></li>
<li>Restart Conky after changes</li>
<li>Double-click a disk to edit it</li>
</ul>

<p><b>Configuration:</b></p>

<pre><code>~/.conkyrc</code></pre>

</td>

</tr>

<tr>

<td width="50%" valign="top">

<h3>🌐 FileBrowser</h3>

<ul>
<li>Read the configured FileBrowser root path</li>
<li>Detect the FileBrowser systemd service</li>
<li>Display service status</li>
<li>Start FileBrowser</li>
<li>Stop FileBrowser</li>
<li>Refresh service status</li>
<li>Automatically enable or disable Start/Stop controls according to the service state</li>
</ul>

<p><b>Service:</b></p>

<pre><code>filebrowser</code></pre>

<p><b>Root path:</b></p>

<p>Read from the FileBrowser systemd unit using its <code>-r</code> parameter.</p>

<p>Internet access to FileBrowser is configured in the <b>Tailscale</b> tab.</p>

</td>

<td width="50%" valign="top">

<h3>⛓️ Tailscale</h3>

<ul>
<li>Display the Tailscale service status (<code>tailscaled</code>)</li>
<li>Display the Funnel status (ONLINE/OFFLINE)</li>
<li>List every route published to the internet, with its public HTTPS URL and local destination</li>
<li>Add a new Funnel route</li>
<li>Edit an existing route</li>
<li>Remove a single route without affecting the others</li>
<li>Disable all routes at once</li>
<li>Ready-made presets: FileBrowser, Monitor page and Monitor API</li>
<li>Choose the public port: 443, 8443 or 10000</li>
<li>Refresh the list manually or automatically when the tab is opened</li>
<li>Double-click a route to edit it</li>
</ul>

<p><b>Service:</b></p>

<pre><code>tailscaled</code></pre>

<p>Requires Tailscale with Funnel allowed on the tailnet. Visitors do not need Tailscale installed. See <b>Tailscale Funnel Routes</b> below for the commands used.</p>

<p>⚠️ Every published route is open to the whole internet. Use a strong password on FileBrowser and a token or password on any API.</p>
<br>
</td>

</tr>

</table>

<p><i>Click a section below to expand it.</i></p>

<details>
<summary><h2>📋 Configuration Files</h2></summary>

The Control Panel interacts with the following main files:

<table>

<tr>
<td><b>Samba</b></td>
<td><code>/etc/samba/smb.conf</code></td>
</tr>

<tr>
<td><b>Conky</b></td>
<td><code>~/.conkyrc</code></td>
</tr>

<tr>
<td><b>FileBrowser</b></td>
<td><code>/etc/systemd/system/filebrowser.service</code></td>
</tr>

<tr>
<td><b>Tailscale Funnel</b></td>
<td>Managed through the <code>tailscale</code> CLI (no file edited by the panel)</td>
</tr>

<tr>
<td><b>Monitor API</b></td>
<td><code>~/Monitor/api.py</code></td>
</tr>

<tr>
<td><b>Monitor Web</b></td>
<td><code>~/Monitor/web/</code></td>
</tr>

<tr>
<td><b>Monitor Launcher</b></td>
<td><code>~/Monitor/web.bat</code></td>
</tr>

<tr>
<td><b>Monitor Service</b></td>
<td><code>/etc/systemd/system/monitor.service</code></td>
</tr>

</table>

</details>

<details>
<summary><h2>📡 Server Monitor</h2></summary>

The <b>Server Monitor</b> is installed and managed from its own tab.

<ul>
<li>Install the monitoring environment automatically</li>
<li>Create a Python virtual environment</li>
<li>Install FastAPI, Uvicorn and psutil</li>
<li>Create a systemd monitoring service</li>
<li>Start, stop and restart the monitoring service</li>
<li>Display real-time monitoring data</li>
<li>Monitor CPU, RAM and Swap</li>
<li>Monitor disk usage</li>
<li>Monitor network traffic</li>
<li>Display network link speed and IP address</li>
<li>Monitor FileBrowser and Tailscale services</li>
<li>Detect QuakeWorld Server status and port</li>
<li>Display server uptime</li>
</ul>

<b>API:</b>

<pre><code>http://SERVER_NAME:8181/api/monitor</code></pre>

</details>

<details>
<summary><h2>⛓️ Tailscale Funnel Routes</h2></summary>

Funnel publishes local services on the public HTTPS address of the server. The port never appears in the public URL: it is only used in the <b>destination</b>.

Example setup:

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
<li>The public path is replaced by the destination, and the rest of the URL is appended to it. To avoid surprises, keep the <b>local path equal to the public path</b>.</li>
<li>Funnel always picks the <b>most specific</b> matching path, so <code>/monitor</code> and <code>/api/monitor</code> go to the API while everything else falls back to <code>/</code>.</li>
<li>Publish only the paths you need. Publishing the whole <code>/api</code> would also capture the FileBrowser's own <code>/api/...</code> routes (login, share links), which would stop working.</li>
<li>A page served through Funnel should call the API with a relative path (<code>/api/monitor</code>), which works both inside and outside the local network.</li>
</ul>

</details>

<details>
<summary><h2>📊 Monitoring API</h2></summary>

The Server Monitor exposes a plain-text endpoint:

<pre><code>http://SERVER_NAME:8181/api/monitor</code></pre>

or, when the route is published in the Tailscale tab:

<pre><code>https://SERVER.TAILNET.ts.net/api/monitor</code></pre>

The API returns one metric per line using a simple:

<pre><code>KEY=VALUE</code></pre>

format.

The exact values depend on the hardware, network configuration and services running on the server.

</details>

<details>
<summary><h2>📈 Available Metrics</h2></summary>

<table>

<tr>
<td><b>HOSTNAME</b></td>
<td>Linux hostname</td>
</tr>

<tr>
<td><b>CPU_MODEL</b></td>
<td>Detected CPU model</td>
</tr>

<tr>
<td><b>CPU_CORES</b></td>
<td>Physical CPU cores</td>
</tr>

<tr>
<td><b>CPU_THREADS</b></td>
<td>Logical CPU threads</td>
</tr>

<tr>
<td><b>CPU_FREQ</b></td>
<td>Current CPU frequency in GHz</td>
</tr>

<tr>
<td><b>CPU_TEMP</b></td>
<td>Detected CPU/system temperature when available</td>
</tr>

<tr>
<td><b>CPU_USAGE</b></td>
<td>Current CPU utilization percentage</td>
</tr>

<tr>
<td><b>RAM_USED</b></td>
<td>Used system memory in GB</td>
</tr>

<tr>
<td><b>RAM_TOTAL</b></td>
<td>Total system memory in GB</td>
</tr>

<tr>
<td><b>RAM_PERCENT</b></td>
<td>Memory utilization percentage</td>
</tr>

<tr>
<td><b>SWAP_USED</b></td>
<td>Used Swap memory in GB</td>
</tr>

<tr>
<td><b>SWAP_TOTAL</b></td>
<td>Total Swap memory in GB</td>
</tr>

<tr>
<td><b>SWAP_PERCENT</b></td>
<td>Swap utilization percentage</td>
</tr>

<tr>
<td><b>DISK_USED</b></td>
<td>Used space on the root filesystem</td>
</tr>

<tr>
<td><b>DISK_TOTAL</b></td>
<td>Total space on the root filesystem</td>
</tr>

<tr>
<td><b>DISK_PERCENT</b></td>
<td>Root filesystem utilization</td>
</tr>

<tr>
<td><b>LAN_IP</b></td>
<td>IPv4 address of the detected primary network interface</td>
</tr>

<tr>
<td><b>DOWNLOAD</b></td>
<td>Current download rate in MB/s</td>
</tr>

<tr>
<td><b>UPLOAD</b></td>
<td>Current upload rate in MB/s</td>
</tr>

<tr>
<td><b>LINK_SPEED</b></td>
<td>Detected network link speed</td>
</tr>

<tr>
<td><b>FILEBROWSER</b></td>
<td>FileBrowser systemd service status</td>
</tr>

<tr>
<td><b>QUAKEWORLD</b></td>
<td>QuakeWorld Server process status</td>
</tr>

<tr>
<td><b>QUAKEWORLD_PORT</b></td>
<td>Detected QuakeWorld Server port</td>
</tr>

<tr>
<td><b>TAILSCALE</b></td>
<td>Tailscale systemd service status</td>
</tr>

<tr>
<td><b>TAILSCALE_IP</b></td>
<td>Tailscale IPv4 address</td>
</tr>

<tr>
<td><b>UPTIME</b></td>
<td>Server uptime</td>
</tr>

</table>

</details>

<details>
<summary><h2><img width="32" alt="image" src="https://github.com/user-attachments/assets/051f3e0d-6c82-4089-9f54-f597b60108d3" /> QuakeWorld Monitoring</h2></summary>

The <b>Server Monitor</b> can detect the QuakeWorld Server process running on the system.

Detection is performed by looking for the:

<pre><code>qwsv</code></pre>

process together with its:

<pre><code>-port</code></pre>

parameter.

The API exposes:

<pre><code>QUAKEWORLD
QUAKEWORLD_PORT</code></pre>

Example:

<pre><code>QUAKEWORLD=ONLINE
QUAKEWORLD_PORT=27500</code></pre>

The Home Server Control Panel is responsible only for <b>monitoring</b> the QuakeWorld server.

For server administration, configuration, start and stop controls, use the dedicated project:
  <a href="https://github.com/joaoandradegp-wq/DOS-Game_Launcher/tree/main/DEV/qw_server">QuakeWorld Server Panel</a>

</details>

<details>
<summary><h2>🏗️ Architecture</h2></summary>

<pre><code>                         Linux Home Server
                                │
                  ┌─────────────┴─────────────┐
                  │                           │
                  ▼                           ▼
        Home Server Control Panel       QuakeWorld Server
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

The graphical Control Panel manages the local server configuration and services.

The <b>Server Monitor</b> runs independently as a <code>systemd</code> service and provides system information through FastAPI.

<b>Tailscale Funnel</b> is managed from the Tailscale tab and exposes the selected local services to the internet.

The <b>QuakeWorld Server</b> is monitored by the API but is not administered by this application.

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
