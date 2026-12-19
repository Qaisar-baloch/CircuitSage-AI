import unittest

from circuitsage.rag.ingest import ingest_text, split_text
from circuitsage.rag.retrieval import reciprocal_rank_fusion, retrieve


class RagTests(unittest.TestCase):
    def setUp(self):
        _, self.chunks = ingest_text(
            "ESP32 board power input is 5 V.\fESP32 boot mode is selected by GPIO0.",
            title="ESP32 board manual", model="ESP32-DEVKIT-V1", revision="1.2",
            url="https://example.invalid/manual.pdf",
        )

    def test_chunks_preserve_pages_and_citations(self):
        self.assertEqual([chunk.page for chunk in self.chunks], [1, 2])
        self.assertIn("p. 2", self.chunks[1].citation)
        self.assertIn("ESP32-DEVKIT-V1", self.chunks[1].citation)

    def test_model_mismatch_abstains_instead_of_using_another_model(self):
        result = retrieve("boot mode", self.chunks, model="ESP32-DEVKIT-V2")
        self.assertFalse(result.chunks)
        self.assertIn("model_mismatch", result.warnings)

    def test_keyword_retrieval_marks_missing_semantic_index(self):
        result = retrieve("GPIO0 boot mode", self.chunks, model="ESP32-DEVKIT-V1")
        self.assertEqual(result.mode, "keyword_only")
        self.assertIn("semantic_index_not_configured", result.warnings)
        self.assertEqual(result.chunks[0].page, 2)

    def test_hybrid_mode_fuses_semantic_and_keyword_rankings(self):
        semantic = lambda query, chunks, limit: [chunks[0].chunk_id, chunks[1].chunk_id]
        result = retrieve(
            "GPIO0 boot mode", self.chunks, model="ESP32-DEVKIT-V1",
            semantic_retriever=semantic,
        )
        self.assertEqual(result.mode, "hybrid")
        self.assertEqual(result.chunks[0].page, 2)

    def test_rrf_deduplicates_results(self):
        result = reciprocal_rank_fusion((["a", "b"], ["b", "a"]))
        self.assertEqual(set(result), {"a", "b"})

    def test_chunking_rejects_invalid_overlap(self):
        with self.assertRaises(ValueError):
            split_text("some words", chunk_size=10, overlap=10)


if __name__ == "__main__":
    unittest.main()
