# V2Ray for Chrome Only

A Chrome extension that routes **only Chrome** through your own V2Ray/Xray server. The rest of your system keeps its normal IP address.

## Features
- Supports `vless://`, `vmess://`, `trojan://`, `ss://` links and full Xray JSON configs
- One-click Windows installer with progress output
- If Xray stops unexpectedly, Chrome does not fall back to a direct connection
- Limits WebRTC IP leaks while connected

## How it works
Chrome extensions cannot speak V2Ray protocols. The extension starts a small Python native messaging host, which runs Xray as a local SOCKS5 proxy on `127.0.0.1:10899`. The extension then points Chrome at that proxy.

## Requirements
- Windows 10/11
- Google Chrome
- Python 3.8+ (the installer tries to install it with `winget` if missing)

Xray-core is downloaded by the installer from the official repository: <https://github.com/XTLS/Xray-core>

## Installation
1. Download this repository (**Code > Download ZIP**) and extract it.
2. Run `install.bat`.
3. Open `chrome://extensions` and enable **Developer mode**.
4. Click **Load unpacked** and select `%LOCALAPPDATA%\V2Chrome\extension` (the installer copies this path to your clipboard).

## Usage
Click the extension icon, paste your config and press **Connect**. Check your IP at <https://ipinfo.io>. Press **Disconnect** to return to your normal connection.

A JSON config's `inbounds` section is replaced with the local SOCKS5 proxy.

## Updating
Run `install.bat` again, then restart Chrome. An existing Xray copy is kept. To update Xray, delete `%LOCALAPPDATA%\V2Chrome\host\xray.exe` first.

## Troubleshooting
The log file is `%LOCALAPPDATA%\V2Chrome\host\xray.log`.

## Uninstall
1. Press **Disconnect** and remove the extension from `chrome://extensions`.
2. Delete `%LOCALAPPDATA%\V2Chrome`.
3. Delete the registry key `HKCU\Software\Google\Chrome\NativeMessagingHosts\com.v2chrome.host`.

## Project structure
```
install.bat          Starts the installer
setup.ps1            Checks requirements and installs
extension/           Chrome extension (Manifest V3)
host/host.py         Native messaging host that runs Xray
host/install.py      Registers the host with Chrome
```
