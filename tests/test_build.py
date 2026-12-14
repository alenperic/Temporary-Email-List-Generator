"""Offline release checks. No feed requests, credentials or third-party packages."""
import hashlib
import json
import tempfile
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import patch

import build
import safeguards as safe


class WeeklyBuild(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.feeds = root / "sources.txt"
        self.feeds.write_text("2 https://one.test/domains\nhttps://two.test/domains\n")
        self.extra = root / "partners.txt"
        self.extra.write_text("Partner.com\n")
        self.output = root / "domains.txt"
        self.report = root / "report.json"
        both = ("gmail.com outlook.com uk.outlook.com mail.partner.com partner.com "
                "webcorp.com staff.mailcorp.com temp.com temp.net").split()
        self.inputs = {
            "https://one.test/domains": ["# comment", "  ", "only.com", "ONLY.com.", *both],
            "https://two.test/domains": ["a.only.com", *(d.upper() + "." for d in both)],
            safe.RANKINGS["email"][0]: ["rank,key", "1,gmail.com", "2,outlook.com", "3,mailcorp.com"],
            safe.RANKINGS["web"][0]: ["GlobalRank,Domain", "1,google.com", "2,microsoft.com", "3,webcorp.com"],
            safe.PSL: ["com", "net", "co.uk", "github.io", "*.ck", *(f"s{i}.net" for i in range(9000))],
        }
        for target in ("build.fetch", "safeguards.fetch"):
            mock = patch(target, side_effect=self.inputs.__getitem__)
            mock.start()
            self.addCleanup(mock.stop)
        small = patch("safeguards.ranked", partial(safe.ranked, limit=3))
        small.start()
        self.addCleanup(small.stop)

    def test_exact_votes_and_protections(self):
        build.build(self.feeds, self.output, self.extra)
        data = self.output.read_bytes()
        self.assertEqual(data, b"temp.com\ntemp.net\n")
        report = json.loads(self.report.read_text())
        self.assertEqual(report["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual((report["count"], report["consensus"], report["excluded"]), (2, 9, 7))
        self.assertEqual(report["feed_sizes"], [10, 10])

    def assert_build_stops(self):
        self.output.write_bytes(b"temp.com\ntemp.net\n")
        self.report.write_bytes(b"{}\n")
        with self.assertRaises((ValueError, OSError)):
            build.build(self.feeds, self.output, self.extra)
        self.assertEqual(self.output.read_bytes(), b"temp.com\ntemp.net\n")
        self.assertEqual(self.report.read_bytes(), b"{}\n")

    def test_bad_input_keeps_previous_snapshot(self):
        first, second = "https://one.test/domains", "https://two.test/domains"
        for url, data in [(first, ["x.com"]), (first, self.inputs[second]),
                          (first, ["temp.com", "temp.net", "<html>"]),
                          (second, ["other.com"]), (safe.PSL, ["com", "net"]),
                          (safe.RANKINGS["email"][0], ["rank,key", "1,gmail.com"])]:
            with self.subTest(url=url, sample=data[0]), patch.dict(self.inputs, {url: data}):
                self.assert_build_stops()

    def test_unreadable_or_invalid_allowlist(self):
        self.extra.unlink()
        self.assert_build_stops()
        for data in ("", "*.company.com", "user@example.com"):
            self.extra.write_text(data)
            self.assert_build_stops()

    def test_missing_ranking_preserves_snapshot(self):
        with patch("safeguards.fetch", side_effect=TimeoutError("ranking unavailable")):
            self.assert_build_stops()

    def test_duplicate_source_url(self):
        self.feeds.write_text("https://one.test/domains\nhttps://one.test/domains\n")
        with self.assertRaises(ValueError):
            build.collect(self.feeds)

    def test_inputs_cannot_be_replaced_by_either_output(self):
        for path in (self.output, self.report):
            with self.subTest(path=path), patch("build.collect") as collect:
                with self.assertRaises(ValueError):
                    build.build(self.feeds, self.output, path)
                collect.assert_not_called()
        with self.assertRaises(ValueError):
            build.build(self.feeds, self.feeds)


class Guards(unittest.TestCase):
    def test_rank_order_duplicates_format_and_anchor(self):
        for pair in [("1,a.com", "3,b.com"), ("1,a.com", "2,A.com"),
                     ("1,a.com", "2,*"), ("1,b.com", "2,c.com")]:
            with self.subTest(rows=pair), self.assertRaises(ValueError):
                safe.ranked(["rank,key", *pair], "rank", "key", {"a.com"}, limit=2)

    def test_invalid_feed_urls_never_opened(self):
        with patch("safeguards.build_opener") as opener:
            for url in ("http://one.test", "file:///tmp/input", "https://name@one.test",
                        "https://:secret@one.test", "https://one.test/#fragment"):
                with self.subTest(url=url), self.assertRaises(ValueError):
                    list(safe.fetch(url))
            opener.assert_not_called()
        with self.assertRaises(ValueError):
            safe.NoRedirects().redirect_request(None, None, 302, "", {}, "http://two.test")

    def test_domain_only(self):
        for item in ("https://a.com", "a.com/path", "a..com", "-a.com", "x-.com",
                     "127.0.0.1", "example", "*.mail.com", "a" * 64 + ".com"):
            with self.subTest(item=item), self.assertRaises(ValueError):
                safe.domain(item)

    def test_protection_boundaries(self):
        rules = {"com", "uk", "co.uk", "ck", "*.ck", "edu"}
        for item in ("a.ck", "co.uk", "a.invalid", "a.edu", "gmail.com", "x.y.gmail.com"):
            self.assertTrue(safe.excluded(item, {"gmail.com"}, rules), item)
        for item in ("notgmail.com", "gmail.com.other.com", "mail.example.co.uk"):
            self.assertFalse(safe.excluded(item, {"gmail.com"}, rules), item)

    def test_drift_in_either_direction_or_same_size_swap(self):
        old = set("abcd")
        safe.check_change(set("abce"), old)  # Exactly 25% added and removed.
        for new in (set(), set("ab"), set("abcdef"), set("abef")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                safe.check_change(new, old)
        with self.assertRaises(ValueError):
            safe.check_change(old, set())
