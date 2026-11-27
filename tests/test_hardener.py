"""Unit tests for brave-shield-hardener."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from harden_brave import (
    DEFAULT_FILTERS_PATH,
    add_domain,
    apply_hardening,
    extract_strict_domains,
    load_filter_rules,
    verify_hardening,
)


class TestBraveShieldHardener(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.user_data = Path(self.tmp.name)
        self.profile_dir = self.user_data / "Default"
        self.profile_dir.mkdir(parents=True)

        (self.profile_dir / "Preferences").write_text(json.dumps({}), encoding="utf-8")
        (self.user_data / "Local State").write_text(json.dumps({}), encoding="utf-8")
        self.rules = [
            "*##+js(nowoif, /popunder|adsterra/i)",
        ]

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_apply_is_idempotent_and_passes_verify(self) -> None:
        backups = apply_hardening(self.user_data, "Default", self.rules)
        self.assertTrue(Path(backups["preferences_backup"]).exists())
        self.assertTrue(Path(backups["local_state_backup"]).exists())

        ok, issues = verify_hardening(self.user_data, "Default", self.rules)
        self.assertTrue(ok, f"Unexpected issues: {issues}")

        # Second apply should not duplicate rules
        apply_hardening(self.user_data, "Default", self.rules)
        ls = json.loads((self.user_data / "Local State").read_text(encoding="utf-8"))
        lines = ls["brave"]["ad_block"]["custom_filters"].splitlines()
        self.assertEqual(len(lines), len(self.rules))

    def test_verify_detects_drift_on_clean_profile(self) -> None:
        ok, issues = verify_hardening(self.user_data, "Default", self.rules)
        self.assertFalse(ok)
        self.assertGreaterEqual(len(issues), 2)

    def test_extract_strict_domains_ignores_wildcard(self) -> None:
        domains = extract_strict_domains(["*##+js(nowoif, /popunder/i)", "koddo.to##+js(nowoif)"])
        self.assertEqual(domains, ["koddo.to"])

    def test_add_domain_appends_clean_rules(self) -> None:
        filters_file = Path(self.tmp.name) / "filters.txt"
        filters_file.write_text("! header\n", encoding="utf-8")
        self.assertTrue(add_domain("https://example.tv/watch", filters_file))
        self.assertFalse(add_domain("example.tv", filters_file))
        content = filters_file.read_text(encoding="utf-8")
        self.assertIn("example.tv##+js(nowoif)", content)

    def test_production_ruleset_has_no_player_breaking_scriptlets(self) -> None:
        rules = load_filter_rules(DEFAULT_FILTERS_PATH)
        self.assertTrue(rules, "Production filter ruleset must not be empty")
        for rule in rules:
            self.assertNotIn("aopr", rule, f"aopr crashes video players: {rule}")
            if rule.startswith("*##+js("):
                for risky in ("|click|", "|track|", "|xyz|", "|top|", "|cfd|"):
                    self.assertNotIn(risky, rule, f"Overly broad global token {risky} in {rule}")


if __name__ == "__main__":
    unittest.main()
