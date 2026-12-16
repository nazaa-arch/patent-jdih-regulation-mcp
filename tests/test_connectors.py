"""Unit tests for connectors, ingestion, validation, and JDIH cross-referencing."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from patent_jdih_mcp.connectors import (
    ConnectorError,
    build_default_index,
    cross_reference_patent_to_jdih,
    load_documents_from_file,
    normalize_jdih_record,
    normalize_patent_record,
)


class TestConnectors(unittest.TestCase):
    def setUp(self) -> None:
        self.index = build_default_index()

    def test_normalize_patent_valid_and_invalid(self) -> None:
        pat = normalize_patent_record(
            {
                "publication_number": "IDP000099999",
                "title": "Sistem Pemantauan Gempa",
                "ipc_classes": ["g01v1/00"],
            }
        )
        self.assertEqual(pat.doc_id, "PAT-IDP000099999")
        self.assertEqual(pat.ipc_classes, ["G01V1/00"])

        with self.assertRaises(ConnectorError):
            normalize_patent_record({"title": "Missing publication number"})

    def test_normalize_jdih_valid_and_invalid(self) -> None:
        reg = normalize_jdih_record(
            {
                "reg_type": "PP",
                "reg_number": "46",
                "year": 2020,
                "title": "Peraturan Pemerintah tentang Syarat dan Tata Cara Pencatatan Pengalihan Paten",
            }
        )
        self.assertEqual(reg.doc_id, "JDIH-PP-46-2020")
        self.assertEqual(reg.year, 2020)

        with self.assertRaises(ConnectorError):
            normalize_jdih_record(
                {
                    "reg_type": "PP",
                    "reg_number": "46",
                    "year": "not-a-year",
                    "title": "Bad Year",
                }
            )

    def test_load_bundle_json_and_ndjson(self) -> None:
        sample_bundle = Path(__file__).resolve().parent.parent / "data" / "sample_bundle.json"
        summary = load_documents_from_file(self.index, sample_bundle)
        self.assertEqual(summary, {"patents_added": 1, "regulations_added": 1})
        self.assertIsNotNone(self.index.get_document("PAT-IDP000091204"))
        self.assertIsNotNone(self.index.get_document("JDIH-PP-71-2019"))

        with tempfile.TemporaryDirectory() as tmpdir:
            ndjson_path = Path(tmpdir) / "extra.ndjson"
            lines = [
                json.dumps(
                    {
                        "doc_type": "patent",
                        "publication_number": "US12000001B1",
                        "title": "Edge AI Anomaly Sensor",
                    }
                ),
                json.dumps(
                    {
                        "doc_type": "jdih",
                        "reg_type": "Perpres",
                        "reg_number": "95",
                        "year": 2018,
                        "title": "Sistem Pemerintahan Berbasis Elektronik",
                    }
                ),
            ]
            ndjson_path.write_text("\n".join(lines), encoding="utf-8")
            nd_summary = load_documents_from_file(self.index, ndjson_path)
            self.assertEqual(nd_summary, {"patents_added": 1, "regulations_added": 1})

    def test_cross_reference_fintech_ai_patent(self) -> None:
        matches = cross_reference_patent_to_jdih(
            self.index,
            patent_id="PAT-IDP000089412",
            limit=5,
        )
        self.assertGreaterEqual(len(matches), 2)
        reg_ids = {m.regulation_id for m in matches}
        # Expect both Patent Law (software/technical effect) and PDP Law (personal data)
        self.assertTrue("JDIH-UU-13-2016" in reg_ids or "JDIH-UU-65-2024" in reg_ids)
        self.assertIn("JDIH-UU-27-2022", reg_ids)

    def test_cross_reference_genetic_resource_patent(self) -> None:
        matches = cross_reference_patent_to_jdih(
            self.index,
            patent_id="PAT-WO2024102345A1",
            limit=5,
        )
        articles = {(m.regulation_id, m.article_number) for m in matches}
        self.assertIn(("JDIH-UU-13-2016", "Pasal 26"), articles)

    def test_cross_reference_adhoc_description(self) -> None:
        matches = cross_reference_patent_to_jdih(
            self.index,
            description="Grid-forming solar inverter controller for rooftop PLTS microgrid",
            ipc_classes=["H02J3/38"],
            limit=3,
        )
        self.assertTrue(any(m.regulation_id == "JDIH-PERMEN-ESDM-2-2024" for m in matches))

    def test_cross_reference_missing_patent_raises(self) -> None:
        with self.assertRaises(ConnectorError):
            cross_reference_patent_to_jdih(self.index, patent_id="PAT-DOES-NOT-EXIST")


if __name__ == "__main__":
    unittest.main()
