import os

from .inverted_index import InvertedIndex
from .spellcheck import SpellChecker
from .tokenizer import STOP_WORDS, tokenize
from .trie import Trie

DEFAULT_DOCS = os.path.join(os.path.dirname(os.path.dirname(__file__)), "dataset", "docs")


class SearchEngine:
    def __init__(self, docs_folder=DEFAULT_DOCS):
        self.index = InvertedIndex().load_folder(docs_folder)
        self.trie = Trie()
        for word, count in self.index.word_counts.items():
            self.trie.insert(word, count)
        self.spell = SpellChecker(self.index.word_counts)

    @property
    def document_count(self):
        return len(self.index.documents)

    @property
    def vocabulary_size(self):
        return len(self.index.word_counts)

    @property
    def total_words(self):
        return sum(self.index.word_counts.values())

    def autocomplete(self, text, limit=8):
        if not text or text[-1].isspace():
            return []
        words = text.split()
        prefix = tokenize(words[-1])
        if not prefix:
            return []
        prefix = prefix[-1]
        head = " ".join(words[:-1])
        found = [w for w in self.trie.autocomplete(prefix, limit * 2)
                 if w not in STOP_WORDS or w == prefix][:limit]
        return [(head + " " + w).strip() for w in found]

    def correct_query(self, query):
        changes = []
        fixed = []
        for word in tokenize(query):
            if self.spell.is_known(word) or word.isdigit():
                fixed.append(word)
                continue
            right, distance = self.spell.correct(word)
            if distance:
                changes.append((word, right, distance))
                fixed.append(right)
            else:
                fixed.append(word)
        if not changes:
            return None, []
        return " ".join(fixed), changes

    def search(self, query, limit=10):
        results = self.index.search(query, limit)
        return [
            {
                "score": score,
                "filename": doc.filename,
                "title": doc.title,
                "snippet": self.index.snippet(doc, matched),
                "matched": sorted(matched),
                "text": doc.text,
            }
            for score, doc, matched in results
        ]
