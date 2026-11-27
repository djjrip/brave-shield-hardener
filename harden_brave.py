"""Brave Shield Hardener — Idempotent anti-popunder & clickjacking configuration engine."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Iterable


DEFAULT_USER_DATA = (
    Path(os.environ.get("LOCALAPPDATA", ""))
    / "BraveSoftware"
    / "Brave-Browser"
    / "User Data"
)

DEFAULT_FILTERS_PATH = Path(__file__).resolve().parent / "filters" / "anti-popunder.txt"
EXTENSION_DIR = Path(__file__).resolve().parent / "extension"

BRAVE_EXE_CANDIDATES = [
    Path(os.environ.get("ProgramFiles", "")) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
    Path(os.environ.get("ProgramFiles(x86)", "")) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
    Path(os.environ.get("LOCALAPPDATA", "")) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe",
]


def load_filter_rules(filters_path: Path = DEFAULT_FILTERS_PATH) -> list[str]:
    """Load non-empty, non-comment filter rules from a ruleset file."""
    lines = filters_path.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("!")]


def extract_strict_domains(rules: Iterable[str]) -> list[str]:
    """Extract explicit hostnames from domain-scoped scriptlet rules."""
    domains: list[str] = []
    for rule in rules:
        if "##+js(" in rule and not rule.startswith("*"):
            host = rule.split("##+js(", 1)[0].strip()
            if host and host not in domains:
                domains.append(host)
    return domains


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json_with_backup(path: Path, data: dict) -> Path:
    backup = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, backup)
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    return backup


def verify_hardening(
    user_data: Path = DEFAULT_USER_DATA,
    profile: str = "Default",
    rules: list[str] | None = None,
) -> tuple[bool, list[str]]:
    """Check whether Brave Preferences and Local State match required hardening."""
    rules = rules if rules is not None else load_filter_rules()
    issues: list[str] = []

    prefs_path = user_data / profile / "Preferences"
    ls_path = user_data / "Local State"

    if not prefs_path.exists():
        return False, [f"Missing Preferences file: {prefs_path}"]
    if not ls_path.exists():
        return False, [f"Missing Local State file: {ls_path}"]

    prefs = _read_json(prefs_path)
    ls = _read_json(ls_path)

    dcv = prefs.get("profile", {}).get("default_content_setting_values", {})
    if dcv.get("popups") != 2:
        issues.append(f"default_content_setting_values.popups is {dcv.get('popups')!r}, expected 2")

    popups_exc = prefs.get("profile", {}).get("content_settings", {}).get("exceptions", {}).get("popups", {})
    for domain in extract_strict_domains(rules):
        key = f"https://{domain}:443,*"
        if popups_exc.get(key, {}).get("setting") != 2:
            issues.append(f"Missing popup block exception for {domain}")

    ab = ls.get("brave", {}).get("ad_block", {})
    if ab.get("developer_mode") is not True:
        issues.append("brave.ad_block.developer_mode is not True")

    custom = ab.get("custom_filters", "")
    existing_lines = {line.strip() for line in custom.splitlines() if line.strip()}
    for rule in rules:
        if rule not in existing_lines:
            issues.append(f"Missing custom filter rule: {rule}")

    return len(issues) == 0, issues


def apply_hardening(
    user_data: Path = DEFAULT_USER_DATA,
    profile: str = "Default",
    rules: list[str] | None = None,
) -> dict[str, str]:
    """Apply popup blocking and custom scriptlet rules to Brave profile files."""
    rules = rules if rules is not None else load_filter_rules()
    prefs_path = user_data / profile / "Preferences"
    ls_path = user_data / "Local State"

    prefs = _read_json(prefs_path)
    prof = prefs.setdefault("profile", {})
    prof.setdefault("default_content_setting_values", {})["popups"] = 2

    popups_exc = (
        prof.setdefault("content_settings", {})
        .setdefault("exceptions", {})
        .setdefault("popups", {})
    )
    for domain in extract_strict_domains(rules):
        key = f"https://{domain}:443,*"
        if popups_exc.get(key, {}).get("setting") != 2:
            popups_exc[key] = {"last_modified": "13440221000000000", "setting": 2}

    prefs_bak = _write_json_with_backup(prefs_path, prefs)

    ls = _read_json(ls_path)
    ab = ls.setdefault("brave", {}).setdefault("ad_block", {})
    ab["developer_mode"] = True

    ab["custom_filters"] = "\n".join(rules)

    ls_bak = _write_json_with_backup(ls_path, ls)
    return {"preferences_backup": str(prefs_bak), "local_state_backup": str(ls_bak)}


def add_domain(domain: str, filters_path: Path = DEFAULT_FILTERS_PATH) -> bool:
    """Append safe anti-popunder rule for a new domain to filters/anti-popunder.txt."""
    clean = domain.strip().lower().removeprefix("https://").removeprefix("http://").split("/")[0]
    if not clean:
        raise ValueError("Domain cannot be empty")
    current = filters_path.read_text(encoding="utf-8")
    rule = f"{clean}##+js(nowoif)"
    if rule not in current:
        current = current.rstrip("\n") + "\n" + rule + "\n"
        filters_path.write_text(current, encoding="utf-8")
        return True
    return False


def _find_brave_exe() -> Path | None:
    for candidate in BRAVE_EXE_CANDIDATES:
        if candidate.exists():
            return candidate
    return None


def _is_brave_running() -> bool:
    res = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq brave.exe"],
        capture_output=True,
        text=True,
        check=False,
    )
    return "brave.exe" in res.stdout.lower()


def _restart_brave_safe(apply_fn) -> None:
    was_running = _is_brave_running()
    if was_running:
        subprocess.run(["taskkill", "/IM", "brave.exe"], capture_output=True, check=False)
        for _ in range(12):
            if not _is_brave_running():
                break
            time.sleep(0.25)
        if _is_brave_running():
            subprocess.run(["taskkill", "/F", "/IM", "brave.exe"], capture_output=True, check=False)
            for _ in range(12):
                if not _is_brave_running():
                    break
                time.sleep(0.25)
        if _is_brave_running():
            raise RuntimeError("Brave did not exit cleanly; aborting to prevent profile overwrite.")

    apply_fn()

    if was_running:
        exe = _find_brave_exe()
        if exe:
            ext_flag = f'--load-extension="{EXTENSION_DIR}"' if EXTENSION_DIR.exists() else ""
            cmd_line = f'"{exe}" --restore-last-session {ext_flag}'.strip()
            ps_cmd = (
                "Invoke-CimMethod -ClassName Win32_Process -MethodName Create "
                f"-Arguments @{{ CommandLine = '{cmd_line}' }} | Out-Null"
            )
            res = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                capture_output=True,
                check=False,
            )
            if res.returncode != 0:
                flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                subprocess.Popen([str(exe), "--restore-last-session"], creationflags=flags, close_fds=True)
            for _ in range(20):
                if _is_brave_running():
                    break
                time.sleep(0.25)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Brave Shield Hardener")
    parser.add_argument("--verify", action="store_true", help="Verify hardening without modifying files")
    parser.add_argument("--apply", action="store_true", help="Apply hardening (restarts Brave if running)")
    parser.add_argument("--add-domain", metavar="DOMAIN", help="Add strict anti-popunder rules for a domain")
    parser.add_argument("--profile", default="Default", help="Brave profile directory name (default: Default)")
    args = parser.parse_args(argv)

    if args.add_domain:
        added = add_domain(args.add_domain)
        print(f"DOMAIN_RULES {'ADDED' if added else 'ALREADY_PRESENT'}: {args.add_domain}")

    if args.apply:
        _restart_brave_safe(lambda: apply_hardening(profile=args.profile))
        ok, issues = verify_hardening(profile=args.profile)
        print("APPLY_OK" if ok else f"APPLY_DRIFT: {issues}")
        return 0 if ok else 1

    ok, issues = verify_hardening(profile=args.profile)
    if ok:
        print("VERIFY_OK: All Brave anti-popunder and popup-blocking guards active.")
        return 0
    for issue in issues:
        print(f"DRIFT: {issue}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
