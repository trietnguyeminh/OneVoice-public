import unittest
from tools.compare_reports import compare


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.report = dict(release_id="fixture", platform="test", direction="vi_en",
                           source_text="a", translation="b", status="COMMIT", input_sha256="1"*64,
                           model_fingerprint="2"*64, model_manifest_sha256="3"*64, output_sha256="4"*64)

    def test_equal(self):
        self.assertTrue(compare(self.report, dict(self.report))["text_and_decision_match"])

    def test_different(self):
        result = compare(self.report, dict(self.report, status="FLAG"))
        self.assertFalse(result["text_and_decision_match"])
        self.assertIn("status", result["differences"])

    def test_missing(self):
        with self.assertRaises(ValueError):
            compare(self.report, {})


if __name__ == "__main__":
    unittest.main()
