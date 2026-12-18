import unittest
from pipeline.verification import parse_snapshots, scoped

class SnapshotQuoteVerificationTests(unittest.TestCase):
    def setUp(self):
        self.raw = """=== Instagram | Privacy Policy | as of 2024-01-01 ===
We collect device information to provide and improve our services.
=== Instagram | Privacy Policy | as of 2024-07-01 ===
We retain account information for as long as needed to provide services.
"""
        self.snapshots = parse_snapshots(self.raw)

    def test_quote_must_exist_in_the_cited_snapshot(self):
        evidence = {
            "platform": "Instagram",
            "as_of": "2024-01-01",
            "quote": "We collect device information",
        }
        self.assertTrue(scoped(evidence, self.snapshots))

    def test_quote_from_another_date_is_rejected(self):
        evidence = {
            "platform": "Instagram",
            "as_of": "2024-07-01",
            "quote": "We collect device information",
        }
        self.assertFalse(scoped(evidence, self.snapshots))

    def test_impossible_calendar_date_is_rejected(self):
        evidence = {
            "platform": "Instagram",
            "as_of": "2024-99-99",
            "quote": "We collect device information",
        }
        self.assertFalse(scoped(evidence, self.snapshots))

    def test_missing_or_malformed_date_is_rejected(self):
        evidence = {
            "platform": "Instagram",
            "as_of": "not-a-date",
            "quote": "We collect device information",
        }
        self.assertFalse(scoped(evidence, self.snapshots))

if __name__ == "__main__":
    unittest.main()
