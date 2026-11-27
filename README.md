# Brave Shield Hardener

Idempotent, zero-bloat Brave Browser hardening engine that eliminates `window.open()` pop-unders, clickjacking overlays, and third-party ad-iframe redirects on streaming and high-risk sites.

## Why Default Ad-Blockers Miss Pop-Unders
Streaming sites embed third-party video players inside `<iframe>` elements and attach `window.open()` listeners to invisible overlays. Because the user physically clicks "Play," Chromium treats the pop-up as user-initiated and allows it through standard blockers.

**Brave Shield Hardener** enforces three layers simultaneously:
1. **Global & Per-Domain Pop-Up Blocking (`popups = 2`):** Blocks `window.open()` redirects across all top-level pages and embedded third-party iframes.
2. **Scriptlet Injection (`nowoif`, `aopr`):** Defuses `window.open()` at the JavaScript runtime level via Brave's native `adblock-rust` engine (`brave.ad_block.custom_filters` + `developer_mode`).
3. **Drift Protection:** Verifies profile integrity after browser updates and auto-reapplies with automatic `.bak` backups.

## Usage

```powershell
# Audit live Brave profile for configuration drift
python harden_brave.py --verify

# Apply hardening (safely closes Brave, backs up configs, applies rules, restores tabs)
python harden_brave.py --apply

# Add a new domain to the strict anti-popunder ruleset and apply
python harden_brave.py --add-domain example.tv --apply

# Install zero-bloat Windows logon drift check
powershell -ExecutionPolicy Bypass -File install_guard.ps1
```

## Run Tests

```powershell
python -m unittest discover -s tests -v
```

---
Built by **Jayson Quindao** ([djjrip.github.io](https://djjrip.github.io)) · Ecosystem: [`anti-cheat-sdk`](https://github.com/djjrip/anti-cheat-sdk) · [`stripe-webhook-guard`](https://github.com/djjrip/stripe-webhook-guard)
