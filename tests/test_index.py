"""Unit tests for the BM25 + filter search index and SQLite persistence."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from patent_jdih_mcp.connectors import build_default_index
from patent_jdih_mcp.index import PatentJdihIndex, tokenize


class TestPatentJdihIndex(unittest.TestCase):
    def setUp(self) -> None:
        self.index = build_default_index()

    def test_tokenize_splits_ipc_slashes(self) -> None:
        tokens = tokenize("Patent G06N3/08 and A61K36/28")
        self.assertIn("g06n3/08", tokens)
        self.assertIn("g06n3", tokens)
        self.assertIn("g06n", tokens)
        self.assertIn("08", tokens)
        self.assertIn("a61k36/28", tokens)

    def test_search_patents_with_filters(self) -> None:
        hits = self.index.search_patents(
            query="federated",
            jurisdiction="ID",
            ipc_prefix="G06N",
        )
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].doc_id, "PAT-IDP000089412")
        self.assertGreater(hits[0].score, 0.0)
        self.assertEqual(hits[0].metadata["jurisdiction"], "ID")

    def test_search_patents_by_year_and_assignee(self) -> None:
        hits = self.index.search_patents(
            query="",
            assignee="BRIN",
            year_from=2023,
            year_to=2024,
        )
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].doc_id, "PAT-WO2024102345A1")

    def test_search_regulations_by_type_and_query(self) -> None:
        hits = self.index.search_regulations(
            query="program komputer",
            reg_type="UU",
        )
        self.assertGreaterEqual(len(hits), 2)
        doc_ids = {h.doc_id for h in hits}
        self.assertIn("JDIH-UU-13-2016", doc_ids)
        self.assertIn("JDIH-UU-65-2024", doc_ids)

    def test_search_regulations_status_filter(self) -> None:
        hits = self.index.search_regulations(status="Diubah Sebagian")
        self.assertEqual([h.doc_id for h in hits], ["JDIH-UU-13-2016"])

    def test_search_all_returns_mixed_results(self) -> None:
        hits = self.index.search_all("inverter", limit=5)
        doc_types = {h.doc_type for h in hits}
        self.assertEqual(doc_types, {"patent", "jdih"})

    def test_sqlite_save_and_load_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "store.sqlite"
            self.index.save_sqlite(db_path)
            reloaded = PatentJdihIndex.load_sqlite(db_path)

            self.assertEqual(reloaded.stats(), self.index.stats())
            doc = reloaded.get_document("JDIH-UU-27-2022")
            self.assertIsNotNone(doc)
            self.assertEqual(doc.title, "Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi")


if __name__ == "__main__":
    unittest.main()
