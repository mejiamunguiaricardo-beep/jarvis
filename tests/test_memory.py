import json
import tempfile
import unittest
from pathlib import Path

from jarvis.memory import Embedder, MemoryStore, hashing_embed


class HashingEmbeddingTest(unittest.TestCase):
    def test_vectors_are_normalized_and_deterministic(self):
        first = hashing_embed("me gusta programar en Python")
        second = hashing_embed("me gusta programar en Python")
        self.assertEqual(first, second)
        norm = sum(value * value for value in first) ** 0.5
        self.assertAlmostEqual(norm, 1.0, places=6)

    def test_similar_text_scores_higher(self):
        from jarvis.memory import _cosine

        base = hashing_embed("mi proyecto favorito es Jarvis")
        similar = hashing_embed("mi proyecto es Jarvis")
        different = hashing_embed("receta de sopa de verduras")
        self.assertGreater(_cosine(base, similar), _cosine(base, different))


class MemoryStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "memory.json"
        self.store = MemoryStore(path=self.path, embedder=Embedder(enabled=False))

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_search_and_dedupe(self):
        self.assertEqual(self.store.count(), 0)
        self.store.add("El usuario estudia ingeniería en sistemas.")
        self.store.add("El usuario prefiere respuestas breves.")
        duplicate = self.store.add("El usuario estudia ingeniería en sistemas.")
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(self.store.count(), 2)
        results = self.store.search("ingeniería", limit=1)
        self.assertEqual(results[0]["text"], "El usuario estudia ingeniería en sistemas.")
        self.assertGreater(results[0]["score"], 0)

    def test_file_is_private_and_json(self):
        self.store.add("dato no secreto")
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 2)
        self.assertEqual(len(data["entries"]), 1)
        self.assertTrue(data["entries"][0]["embedding"])

    def test_legacy_list_is_migrated(self):
        self.path.write_text(json.dumps(["recuerdo antiguo"]), encoding="utf-8")
        results = self.store.search("recuerdo", limit=1)
        self.assertEqual(results[0]["text"], "recuerdo antiguo")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 2)


if __name__ == "__main__":
    unittest.main()
