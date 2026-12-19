#!/usr/bin/env python3
"""Unit tests for the pure plan builder — no network, no credentials."""

import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("site_toggle", ROOT / "site-toggle.py")
site_toggle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site_toggle)


class PlanTests(unittest.TestCase):
    def test_staging_plan(self):
        target, patterns = site_toggle.plan(
            "staging", ["example.com", " www.example.com "],
            "website-staging", "website")
        self.assertEqual(target, "website-staging")
        self.assertEqual(patterns, ["example.com/*", "www.example.com/*"])

    def test_live_plan(self):
        target, patterns = site_toggle.plan(
            "live", ["example.com"], "website-staging", "website")
        self.assertEqual(target, "website")
        self.assertEqual(patterns, ["example.com/*"])

    def test_empty_hostnames_exit(self):
        with self.assertRaises(SystemExit):
            site_toggle.plan("live", ["", " "], "website-staging", "website")


if __name__ == "__main__":
    unittest.main()
