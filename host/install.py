import json, os, stat, sys

NAME = "com.v2chrome.host"
DIR = os.path.dirname(os.path.abspath(__file__))
ext_id = (sys.argv[1] if len(sys.argv) > 1 else input("Extension ID: ")).strip()
host = os.path.join(DIR, "host.py")

if os.name == "nt":
    launcher = os.path.join(DIR, "run.bat")
    text = f'@echo off\r\nchcp 65001 >nul\r\n"{sys.executable}" -u "{host}" %*\r\n'
else:
    launcher = os.path.join(DIR, "run.sh")
    text = f'#!/bin/sh\nexec "{sys.executable}" -u "{host}" "$@"\n'
with open(launcher, "w", encoding="utf-8", newline="") as f:
    f.write(text)

manifest = {"name": NAME, "description": "Xray for Chrome", "path": launcher, "type": "stdio",
            "allowed_origins": [f"chrome-extension://{ext_id}/"]}

if os.name == "nt":
    target = os.path.join(DIR, NAME + ".json")
else:
    os.chmod(launcher, os.stat(launcher).st_mode | stat.S_IEXEC)
    base = ("~/Library/Application Support/Google/Chrome" if sys.platform == "darwin"
            else "~/.config/google-chrome")
    folder = os.path.join(os.path.expanduser(base), "NativeMessagingHosts")
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, NAME + ".json")
with open(target, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

if os.name == "nt":
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Google\Chrome\NativeMessagingHosts\{NAME}") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, target)
print("OK - installed")
