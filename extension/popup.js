const $ = (id) => document.getElementById(id);
const labels = { on: "🟢 Connected (Chrome only)", connecting: "🟡 Connecting…", error: "🔴 Error", off: "⚪ Disconnected" };

async function render() {
  const { status = "off", error = "" } = await chrome.storage.local.get(["status", "error"]);
  $("status").textContent = labels[status];
  $("error").textContent = status === "error" ? error + " — Click “Disconnect” to go back to your normal connection." : "";
}
chrome.storage.local.get("config").then((s) => ($("config").value = s.config || ""));
chrome.storage.onChanged.addListener(render);
$("on").onclick = () => {
  const config = $("config").value.trim();
  if (!config) return $("config").focus();
  chrome.storage.local.set({ config });
  chrome.runtime.sendMessage({ on: true, config });
};
$("off").onclick = () => chrome.runtime.sendMessage({ on: false });
render();
