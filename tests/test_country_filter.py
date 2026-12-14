import unittest

from core.fast_validator import SEA_COUNTRY_CODES, parse_country_filter


class TestCountryFilter(unittest.TestCase):
    def test_sea_alias_expands_to_region(self):
        self.assertEqual(parse_country_filter("SEA"), sorted(SEA_COUNTRY_CODES))

    def test_csv_with_whitespace_and_case(self):
        self.assertEqual(parse_country_filter(" id; Sg ,my "), ["ID", "MY", "SG"])

    def test_region_plus_country(self):
        self.assertIn("JP", parse_country_filter("SEA,JP"))

    def test_empty_means_no_filter(self):
        for value in (None, "", "   ", ",,"):
            self.assertIsNone(parse_country_filter(value))

    def test_invalid_token_fails_fast(self):
        with self.assertRaises(ValueError):
            parse_country_filter("USA")


if __name__ == "__main__":
    unittest.main()
