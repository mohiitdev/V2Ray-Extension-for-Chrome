import base64, json, os, socket, struct, subprocess, sys, threading, time
from urllib.parse import urlsplit, parse_qs, unquote

DIR = os.path.dirname(os.path.abspath(__file__))
XRAY = os.path.join(DIR, "xray.exe" if os.name == "nt" else "xray")
PORT = 10899
proc = None

def b64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)).decode()

def stream(q):
    net = q.get("type") or "tcp"
    sec = q.get("security") or "none"
    s = {"network": net, "security": sec}
    host, path = q.get("host", ""), q.get("path") or "/"
    if net == "ws":
        s["wsSettings"] = {"path": path, "host": host}
    elif net == "grpc":
        s["grpcSettings"] = {"serviceName": q.get("serviceName", q.get("path", "")),
                             "multiMode": q.get("mode") == "multi"}
    elif net in ("xhttp", "httpupgrade"):
        s[net + "Settings"] = {"path": path, "host": host}
        if net == "xhttp" and q.get("mode"):
            s["xhttpSettings"]["mode"] = q["mode"]
    elif net == "tcp" and q.get("headerType") == "http":
        s["tcpSettings"] = {"header": {"type": "http", "request": {
            "path": path.split(","), "headers": {"Host": host.split(",")}}}}
    sni = q.get("sni") or host
    if sec == "tls":
        t = {"serverName": sni, "fingerprint": q.get("fp") or "chrome"}
        if q.get("alpn"):
            t["alpn"] = q["alpn"].split(",")
        s["tlsSettings"] = t
    elif sec == "reality":
        s["realitySettings"] = {"serverName": sni, "fingerprint": q.get("fp") or "chrome",
            "publicKey": q.get("pbk", ""), "shortId": q.get("sid", ""), "spiderX": q.get("spx", "")}
    return s

def outbound(link):
    if link.startswith("vmess://"):
        v = json.loads(b64(link[8:]))
        q = {"type": v.get("net"), "security": v.get("tls") or "none", "host": v.get("host", ""),
             "path": v.get("path", ""), "sni": v.get("sni"), "alpn": v.get("alpn"), "fp": v.get("fp"),
             "headerType": v.get("type"), "mode": v.get("type") if v.get("net") in ("grpc", "xhttp") else ""}
        return {"protocol": "vmess", "streamSettings": stream(q), "settings": {
            "address": v["add"], "port": int(v["port"]), "id": v["id"], "security": v.get("scy") or "auto"}}
    u = urlsplit(link)
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    if u.scheme == "vless":
        return {"protocol": "vless", "streamSettings": stream(q), "settings": {
            "address": u.hostname, "port": u.port, "id": unquote(u.username),
            "encryption": q.get("encryption") or "none", "flow": q.get("flow", "")}}
    if u.scheme == "trojan":
        q.setdefault("security", "tls")
        return {"protocol": "trojan", "streamSettings": stream(q), "settings": {
            "address": u.hostname, "port": u.port, "password": unquote(u.username)}}
    if u.scheme == "ss":
        body = link[5:].split("#")[0].split("?")[0].rstrip("/")
        if "@" not in body:
            body = b64(body)
        cred, server = body.rsplit("@", 1)
        cred = unquote(cred)
        if ":" not in cred:
            cred = b64(cred)
        method, password = cred.split(":", 1)
        s = urlsplit("//" + server)
        return {"protocol": "shadowsocks", "settings": {
            "address": s.hostname, "port": s.port, "method": method, "password": password}}
    raise ValueError("Unsupported config type")

def send(msg):
    data = json.dumps(msg).encode()
    sys.stdout.buffer.write(struct.pack("=I", len(data)) + data)
    sys.stdout.buffer.flush()

def stop():
    global proc
    if proc and proc.poll() is None:
        proc.kill()
        proc.wait()
    proc = None

def port_open():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PORT)) == 0

def watch(p):
    p.wait()
    if p is proc:
        send({"ok": False, "error": "Xray stopped. Check xray.log"})

def start(text):
    global proc
    stop()
    cfg = json.loads(text) if text.startswith("{") else {"outbounds": [outbound(text)]}
    cfg["inbounds"] = [{"listen": "127.0.0.1", "port": PORT, "protocol": "socks",
                        "settings": {"udp": True}}]
    if port_open():
        raise RuntimeError(f"Port {PORT} is already in use")
    path = os.path.join(DIR, "config.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    with open(os.path.join(DIR, "xray.log"), "w") as log:
        proc = subprocess.Popen([XRAY, "run", "-c", path], stdin=subprocess.DEVNULL, stdout=log,
                                stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for _ in range(50):
        if proc.poll() is not None:
            raise RuntimeError("Xray failed to start. Check xray.log")
        if port_open():
            threading.Thread(target=watch, args=(proc,), daemon=True).start()
            return
        time.sleep(0.1)
    raise RuntimeError("Xray did not respond")

def main():
    try:
        while True:
            head = sys.stdin.buffer.read(4)
            if len(head) < 4:
                break
            msg = json.loads(sys.stdin.buffer.read(struct.unpack("=I", head)[0]))
            try:
                start(msg["config"].strip())
                send({"ok": True, "port": PORT})
            except Exception as e:
                stop()
                send({"ok": False, "error": str(e)})
    finally:
        stop()

if __name__ == "__main__":
    main()
