const GUARDED_HOSTS = new Set([
  "koddo.to",
  "cine.su",
  "watch.cinewave.qzz.io",
  "v2.streameast.ga"
]);

const ALLOWED_DESTINATIONS = ["discord.gg"];
const tabHostMap = new Map();

function extractHost(url) {
  try {
    return new URL(url).hostname.toLowerCase();
  } catch {
    return "";
  }
}

function isGuardedHost(host) {
  if (!host) return false;
  for (const h of GUARDED_HOSTS) {
    if (host === h || host.endsWith("." + h)) return true;
  }
  return false;
}

function isAllowedDest(url) {
  if (!url) return false;
  return ALLOWED_DESTINATIONS.some((d) => url.includes(d));
}

chrome.tabs.query({}, (tabs) => {
  for (const t of tabs) {
    if (t.id && t.url) tabHostMap.set(t.id, extractHost(t.url));
  }
});

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  const url = changeInfo.url || tab.url;
  if (url) {
    tabHostMap.set(tabId, extractHost(url));
  }
});

chrome.tabs.onRemoved.addListener((tabId) => {
  tabHostMap.delete(tabId);
});

chrome.tabs.onCreated.addListener((tab) => {
  if (!tab.openerTabId) return;
  const openerHost = tabHostMap.get(tab.openerTabId) || "";
  if (!isGuardedHost(openerHost)) return;

  const targetUrl = tab.pendingUrl || tab.url || "";
  if (isAllowedDest(targetUrl)) return;

  chrome.tabs.remove(tab.id, () => {
    void chrome.runtime.lastError;
    chrome.tabs.update(tab.openerTabId, { active: true }, () => {
      void chrome.runtime.lastError;
    });
  });
});
