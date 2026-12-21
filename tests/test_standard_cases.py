import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from search_engine.engine import SearchEngine
from search_engine.spellcheck import edit_distance
from search_engine.trie import Trie

SEARCH_CASES = [
    ("dijkstra", "doc10_dijkstra_shortest_path.txt",
     ["doc24_routing_protocols.txt", "doc06_heaps_priority_queues.txt"]),
    ("binary search", "doc08_binary_search_algorithm.txt",
     ["doc04_binary_search_trees.txt", "doc09_graph_traversal_bfs_dfs.txt"]),
    ("cache memory", "doc15_cache_memory_hierarchy.txt",
     ["doc20_virtual_memory_paging.txt", "doc14_cpu_architecture_pipelining.txt"]),
    ("inverted index", "doc28_search_engines_inverted_index.txt",
     ["doc03_hash_tables.txt", "doc27_relational_databases_sql.txt"]),
    ("microcontroller", "doc13_microcontrollers_and_arduino.txt",
     ["doc17_fpga_and_verilog.txt"]),
]

AUTOCOMPLETE_CASES = [
    ("alg", ["algorithms", "algorithm", "algebra"]),
    ("bin", ["binary"]),
    ("net", ["network", "networks", "networking"]),
    ("mem", ["memory", "memoization"]),
]

AUTOCORRECT_CASES = [
    ("algoritm", "algorithm", 1),
    ("dijksta", "dijkstra", 1),
    ("binaary", "binary", 1),
    ("microcontroler", "microcontroller", 1),
    ("databse", "database", 1),
    ("compilor", "compiler", 1),
    ("netwrok", "network", 2),
]

KNOWN_DEVIATIONS = {("binary search", "doc09_graph_traversal_bfs_dfs.txt"): 6}


class StandardCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = SearchEngine()

    def test_dataset_size(self):
        self.assertEqual(self.engine.document_count, 30)
        self.assertEqual(self.engine.total_words, 2855)
        self.assertEqual(self.engine.vocabulary_size, 1164)

    def test_search_top_result(self):
        for query, top, _ in SEARCH_CASES:
            with self.subTest(query=query):
                self.assertEqual(self.engine.search(query)[0]["filename"], top)

    def test_search_other_matches(self):
        for query, _, others in SEARCH_CASES:
            ranked = [r["filename"] for r in self.engine.search(query)]
            for doc in others:
                with self.subTest(query=query, doc=doc):
                    allowed = KNOWN_DEVIATIONS.get((query, doc), 3)
                    self.assertIn(doc, ranked[:allowed])

    def test_autocomplete(self):
        for prefix, expected in AUTOCOMPLETE_CASES:
            with self.subTest(prefix=prefix):
                got = self.engine.autocomplete(prefix)
                self.assertEqual(got[:len(expected)], expected)

    def test_autocorrect(self):
        for wrong, right, distance in AUTOCORRECT_CASES:
            with self.subTest(word=wrong):
                corrected, changes = self.engine.correct_query(wrong)
                self.assertEqual(corrected, right)
                self.assertEqual(changes[0][2], distance)

    def test_multi_word_autocorrect(self):
        corrected, _ = self.engine.correct_query("netwrok algoritm")
        self.assertEqual(corrected, "network algorithm")


class DataStructures(unittest.TestCase):
    def test_edit_distance(self):
        self.assertEqual(edit_distance("kitten", "sitting"), 3)
        self.assertEqual(edit_distance("", "abc"), 3)
        self.assertEqual(edit_distance("same", "same"), 0)
        self.assertEqual(edit_distance("netwrok", "network"), 2)

    def test_edit_distance_early_exit(self):
        self.assertEqual(edit_distance("a", "abcdef", max_distance=2), 3)

    def test_trie(self):
        trie = Trie()
        for word, count in [("tree", 3), ("trie", 5), ("try", 1), ("graph", 2)]:
            trie.insert(word, count)
        self.assertTrue(trie.contains("trie"))
        self.assertFalse(trie.contains("tr"))
        self.assertEqual(trie.autocomplete("tr"), ["trie", "tree", "try"])
        self.assertEqual(trie.autocomplete("x"), [])

    def test_unknown_query_returns_nothing(self):
        self.assertEqual(SearchEngine().search("zzqqxx"), [])


if __name__ == "__main__":
    unittest.main()
