# Chrome Web Store & Commercial Distribution Kit

## 1. Store Listing Copy
- **Extension Name:** Brave Shield Pop-Under Killer
- **Category:** Privacy & Security (or Productivity)
- **Short Description (<=132 chars):**
  Kills `about:blank` and `window.open()` pop-under ad tabs in `<10ms` without breaking video playback or user-opened tabs.

- **Detailed Description:**
  Standard ad-blockers and scriptlet injections often miss `about:blank` pop-unders or trigger anti-adblock checks that break media players.

  **Brave Shield Pop-Under Killer** operates cleanly at the browser navigation layer (`chrome.webNavigation.onCreatedNavigationTarget`) to intercept and close unwanted pop-under tabs spawned by guarded domains in under 10ms—keeping focus on your active tab while leaving `Ctrl+T`, `+` new tabs, bookmarks, and same-site navigation 100% untouched.

  **Key Features:**
  - Zero-telemetry, 100% local execution (no remote servers, no tracking).
  - Never modifies page DOM or video player scripts.
  - Preserves user-initiated tabs (`Ctrl+T` / `+`) and intentional links.

## 2. Chrome Web Store Review Justifications
- **Single Purpose Statement:** Automatically detect and close unwanted pop-under tabs spawned by guarded websites while preserving user-initiated tabs.
- **`webNavigation` Justification:** Required solely to listen to `chrome.webNavigation.onCreatedNavigationTarget` so the extension can distinguish webpage-spawned pop-unders (`sourceTabId`) from user-opened tabs (`Ctrl+T` / `+`).
- **`tabs` Justification:** Required solely to read the opener tab's hostname (`tabInfoMap`), close the offending pop-under tab (`chrome.tabs.remove`), and return focus to the opener tab (`chrome.tabs.update`).
- **Privacy Policy:** This extension collects, stores, and transmits **zero** user data, browsing history, or analytics. All host matching runs strictly in-memory on the user's device.

## 3. Monetization Fronts
1. **Chrome Web Store (\$5 one-time dev fee):** Publish `dist/brave-shield-popunder-killer-v1.0.0.zip` free to build install base, then upsell **Pro Custom Rule Sync & Enterprise Policy Pack** via Gumroad / Stripe.
2. **B2B Endpoint Hardening:** Bundle `harden_brave.py` + MV3 extension into managed workstation hardening engagements.
