const GUARDED_HOSTS = new Set([
  "koddo.to",
  "cine.su",
  "watch.cinewave.qzz.io",
  "v2.streameast.ga"
]);

const ALLOWED_DESTINATIONS = ["discord.gg"];
const tabInfoMap = new Map();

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
    if (t.id && t.url) {
      tabInfoMap.set(t.id, { host: extractHost(t.url), url: t.url });
    }
  }
});

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  const url = changeInfo.url || tab.url;
  if (url) {
    tabInfoMap.set(tabId, { host: extractHost(url), url });
  }
});

chrome.tabs.onRemoved.addListener((tabId) => {
  tabInfoMap.delete(tabId);
});

// Only fires when a webpage (window.open / <a target="_blank"> / iframe) spawns a new tab;
// NEVER fires for user Ctrl+T, + button, bookmarks, or address-bar new tabs.
chrome.webNavigation.onCreatedNavigationTarget.addListener((details) => {
  const opener = tabInfoMap.get(details.sourceTabId);
  if (!opener || !isGuardedHost(opener.host)) return;

  const targetUrl = details.url || "";
  if (isAllowedDest(targetUrl)) return;

  const targetHost = extractHost(targetUrl);
  const isBlankOrEmpty = !targetUrl || targetUrl === "about:blank";
  const isSameUrlClone = targetUrl === opener.url;
  const isExternalRedirect = Boolean(targetHost) && targetHost !== opener.host;

  if (!isBlankOrEmpty && !isSameUrlClone && !isExternalRedirect) return;

  chrome.tabs.remove(details.tabId, () => {
    void chrome.runtime.lastError;
    chrome.tabs.update(details.sourceTabId, { active: true }, () => {
      void chrome.runtime.lastError;
    });
  });
});
