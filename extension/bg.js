const HOST = "com.v2chrome.host";
let port = null;

const setState = (status, error = "") => {
  chrome.storage.local.set({ status, error });
  chrome.action.setBadgeText({ text: status === "on" ? "ON" : status === "error" ? "!" : "" });
};

function connect(config) {
  port?.disconnect();
  setState("connecting");
  const p = (port = chrome.runtime.connectNative(HOST));
  p.onMessage.addListener(async (m) => {
    if (!m.ok) return setState("error", m.error);
    await chrome.proxy.settings.set({ scope: "regular", value: {
      mode: "fixed_servers",
      rules: {
        singleProxy: { scheme: "socks5", host: "127.0.0.1", port: m.port },
        bypassList: ["localhost", "127.0.0.1", "<local>"]
      }
    }});
    // Prevent WebRTC from leaking the real IP
    await chrome.privacy.network.webRTCIPHandlingPolicy.set({ value: "disable_non_proxied_udp" });
    setState("on");
  });
  p.onDisconnect.addListener(() => {
    const msg = chrome.runtime.lastError?.message || "The native host closed";
    if (port === p) { port = null; setState("error", msg); }
  });
  p.postMessage({ config });
}

async function disconnect() {
  const p = port; port = null; p?.disconnect();
  await chrome.proxy.settings.clear({ scope: "regular" });
  await chrome.privacy.network.webRTCIPHandlingPolicy.clear({});
  setState("off");
}

chrome.runtime.onMessage.addListener((m) => { m.on ? connect(m.config) : disconnect(); });
chrome.runtime.onStartup.addListener(disconnect);
