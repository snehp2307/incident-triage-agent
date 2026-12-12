import io
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from incident_report import report_bytes, write_report


class IncidentReportTests(unittest.TestCase):
    def setUp(self):
        self.diagnosis = {
            "root_cause_service": "cache",
            "fault_type": "unavailable",
            "evidence": "Cache timed out → checkout slowed.",
        }

    def test_archive_contains_complete_diagnosis(self):
        data = report_bytes("Checkout latency high", self.diagnosis, scenario="cache_down")
        with ZipFile(io.BytesIO(data)) as archive:
            self.assertEqual(archive.namelist(), ["incident-report.json"])
            self.assertIsNone(archive.testzip())
            body = json.loads(archive.read("incident-report.json"))
        self.assertEqual(body["scenario"], "cache_down")
        self.assertEqual(body["alert"], "Checkout latency high")
        self.assertEqual(body["diagnosis"], self.diagnosis)

    def test_incomplete_diagnosis_does_not_create_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.zip"
            with self.assertRaises(ValueError):
                write_report(path, "alert", {"evidence": "partial"})
            self.assertFalse(path.exists())

    def test_existing_report_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.zip"
            write_report(path, "first alert", self.diagnosis)
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                write_report(path, "second alert", self.diagnosis)
            self.assertEqual(path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
