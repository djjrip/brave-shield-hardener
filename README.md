# Brave Shield Hardener + Pop-Under Killer (MV3)

Idempotent, zero-bloat Brave Browser hardening engine & Manifest V3 extension that eliminates `about:blank` / `window.open()` pop-under tabs and ad-iframe redirects without breaking video playback.

## Architecture
1. **Manifest V3 Pop-Under Killer (`extension/`):** Uses `chrome.tabs.onCreated` + `openerTabId` tracking to detect and close popup tabs spawned by guarded domains in `<10ms` while preserving focus on the active media tab. Unlike JS-injection blockers (`nowoif`/`aopr`), it never touches player scripts or triggers anti-adblock tamper checks.
2. **Profile Hardening Engine (`harden_brave.py`):** Idempotent CLI (`--verify`, `--apply`, `--add-domain`) enforcing Brave `Preferences` & `Local State` (`developer_mode`, `custom_filters`, `.bak` backups) and relaunching Brave cleanly via WMI `Win32_Process.Create`.
3. **Live Playwright Sandbox (`tests/test_extension_sandbox.py`):** Verifies end-to-end against live target pages that clicking triggers zero surviving popup tabs (`initial_pages=1, final_pages=1`).

## Quick Start

```powershell
# Run unit tests
python -m unittest discover -s tests -v

# Run live Playwright sandbox verification
python tests/test_extension_sandbox.py

# Apply profile hardening & launch Brave with the MV3 extension
python harden_brave.py --apply
```

## Commercial & Distribution Fronts
- **Chrome Web Store / Edge Add-ons:** Package `extension/` (ready in `v1.0.0` GitHub Release) as a lightweight, zero-telemetry anti-popunder extension (freemium model: free core domains, paid custom rule sync / team policy pack).
- **B2B Browser Hardening / Managed Security:** Bundle `harden_brave.py` + MV3 extension into managed workstation hardening profiles for agencies and enterprise endpoints.
- **Portfolio & Proof-of-Work:** [djjrip.github.io](https://djjrip.github.io) · [`anti-cheat-sdk`](https://github.com/djjrip/anti-cheat-sdk) · [`stripe-webhook-guard`](https://github.com/djjrip/stripe-webhook-guard)

---
Built by **Jayson Quindao** · [github.com/djjrip](https://github.com/djjrip) · [Hire / Consulting](https://djjrip.github.io/hire-now.html)
