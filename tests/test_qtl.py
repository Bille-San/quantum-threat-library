import json
import tempfile
import unittest
from pathlib import Path

from qtl import version as ver
from qtl.data import load_entries, validate_entries
from qtl.match import match
from qtl.parsers import collect, parse_pkg_arg

ROOT = Path(__file__).resolve().parent.parent


class VersionTests(unittest.TestCase):
    def test_ordering(self):
        self.assertLess(ver.parse("0.10.1"), ver.parse("0.12.0"))
        self.assertLess(ver.parse("0.9.0"), ver.parse("0.10.0"))
        self.assertLess(ver.parse("0.10.1-rc1"), ver.parse("0.10.1"))
        self.assertEqual(ver.parse("1.0"), ver.parse("1.0.0"))
        self.assertEqual(ver.parse("v5.9.2"), ver.parse("5.9.2"))

    def test_ranges(self):
        self.assertTrue(ver.in_range("0.9.0", "0", "0.10.1"))
        self.assertFalse(ver.in_range("0.10.1", "0", "0.10.1"))
        self.assertTrue(ver.in_range("5.8.4", "5.7.0", "5.9.2"))
        self.assertFalse(ver.in_range("5.6.6", "5.7.0", "5.9.2"))
        self.assertIsNone(ver.in_range("not-a-version", "0", "1.0"))


class EntryTests(unittest.TestCase):
    def test_all_entries_valid(self):
        entries = load_entries(str(ROOT / "entries"))
        self.assertGreaterEqual(len(entries), 10)
        self.assertEqual(validate_entries(entries), [])

    def test_ids_unique_and_every_entry_has_primary_source(self):
        entries = load_entries(str(ROOT / "entries"))
        ids = [e["id"] for e in entries]
        self.assertEqual(len(ids), len(set(ids)))
        for e in entries:
            self.assertTrue(any(s["type"] == "primary" for s in e["sources"]), e["id"])

    def test_bad_entry_is_rejected(self):
        bad = {"id": "nope", "title": "x", "kind": "weakness"}
        self.assertTrue(validate_entries([bad]))


class MatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_entries(str(ROOT / "entries"))

    def test_old_liboqs_is_flagged(self):
        f = match(self.entries, [parse_pkg_arg("liboqs==0.9.0")])
        ids = {x["entry"] for x in f}
        self.assertTrue({"QTL-2026-0006", "QTL-2026-0007", "QTL-2026-0008", "QTL-2026-0009"} <= ids)

    def test_new_liboqs_is_not_flagged(self):
        self.assertEqual(match(self.entries, [parse_pkg_arg("liboqs==0.14.0")]), [])

    def test_liboqs_between_fixes(self):
        ids = {x["entry"] for x in match(self.entries, [parse_pkg_arg("liboqs==0.12.0")])}
        self.assertEqual(ids, {"QTL-2026-0008", "QTL-2026-0009"})

    def test_wolfssl_range(self):
        self.assertTrue(match(self.entries, [parse_pkg_arg("wolfssl==5.8.0")]))
        self.assertFalse(match(self.entries, [parse_pkg_arg("wolfssl==5.9.2")]))
        self.assertFalse(match(self.entries, [parse_pkg_arg("wolfssl==5.6.0")]))

    def test_rust_crate_all_versions(self):
        comp = {"name": "pqc_kyber", "version": "0.7.1", "ecosystem": "crates.io"}
        self.assertTrue(match(self.entries, [comp]))
        wrong = {"name": "pqc_kyber", "version": "0.7.1", "ecosystem": "PyPI"}
        self.assertEqual(match(self.entries, [wrong]), [])

    def test_missing_version_is_reported_as_check(self):
        f = match(self.entries, [parse_pkg_arg("liboqs")])
        self.assertTrue(f and all(x["status"] == "unknown" for x in f))


class ParserTests(unittest.TestCase):
    def test_files(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "requirements.txt").write_text("liboqs-python==0.9.0\nrequests==2.31.0 ; python_version>'3'\n")
            (d / "Cargo.lock").write_text('[[package]]\nname = "pqc_kyber"\nversion = "0.7.1"\n')
            (d / "go.mod").write_text("module x\n\nrequire (\n\tgithub.com/cloudflare/circl v1.3.7\n)\n")
            (d / "bom.json").write_text(json.dumps({
                "bomFormat": "CycloneDX",
                "components": [{"name": "wolfssl", "version": "5.8.0", "purl": "pkg:generic/wolfssl@5.8.0"}],
            }))
            comps = collect([str(d)])
            names = {c["name"] for c in comps}
            self.assertEqual(names, {"liboqs-python", "requests", "pqc_kyber", "github.com/cloudflare/circl", "wolfssl"})
            f = match(load_entries(str(ROOT / "entries")), comps)
            self.assertEqual({x["component"] for x in f}, {"pqc_kyber", "wolfssl"})


if __name__ == "__main__":
    unittest.main()
