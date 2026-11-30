import unittest

from fastapi.testclient import TestClient

import architecture_visualizer


class ArchitectureVisualizerTests(unittest.TestCase):
    def test_extracts_qwen_architecture_metadata(self) -> None:
        payload = {
            "details": {
                "family": "qwen3",
                "parameter_size": "8.2B",
                "quantization_level": "Q4_K_M",
            },
            "model_info": {
                "general.architecture": "qwen3",
                "qwen3.block_count": 36,
                "qwen3.embedding_length": 4096,
                "qwen3.attention.head_count": 32,
                "qwen3.attention.head_count_kv": 8,
                "qwen3.feed_forward_length": 12288,
                "qwen3.context_length": 40960,
            },
        }

        result = architecture_visualizer.extract_architecture(payload)

        self.assertEqual(result["architecture"], "qwen3")
        self.assertEqual(result["layers"], 36)
        self.assertEqual(result["embedding_length"], 4096)
        self.assertEqual(result["attention_heads"], 32)
        self.assertEqual(result["kv_heads"], 8)
        self.assertEqual(result["feed_forward_length"], 12288)
        self.assertEqual(result["context_length"], 40960)

    def test_root_serves_the_interactive_visualizer(self) -> None:
        response = TestClient(architecture_visualizer.app).get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("three.module.js", response.text)


if __name__ == "__main__":
    unittest.main()
