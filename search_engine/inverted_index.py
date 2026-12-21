import heapq
import math
import os

from .tokenizer import STOP_WORDS, stem, tokenize

K1 = 1.2
B = 0.75
PHRASE_BONUS = 1.0


class Document:
    def __init__(self, doc_id, filename, title, text, tokens):
        self.doc_id = doc_id
        self.filename = filename
        self.title = title
        self.text = text
        self.tokens = tokens
        self.length = len(tokens)


class InvertedIndex:
    def __init__(self):
        self.documents = []
        self.postings = {}
        self.word_counts = {}
        self.total_length = 0

    def add_document(self, filename, text):
        doc_id = len(self.documents)
        lines = text.strip().splitlines()
        title = lines[0].strip() if lines else filename
        tokens = tokenize(text)
        self.documents.append(Document(doc_id, filename, title, text, tokens))
        self.total_length += len(tokens)
        for position, word in enumerate(tokens):
            term = stem(word)
            self.postings.setdefault(term, {}).setdefault(doc_id, []).append(position)
            self.word_counts[word] = self.word_counts.get(word, 0) + 1

    def load_folder(self, folder):
        for name in sorted(os.listdir(folder)):
            if name.endswith(".txt"):
                with open(os.path.join(folder, name), encoding="utf-8") as f:
                    self.add_document(name, f.read())
        return self

    @property
    def average_length(self):
        return self.total_length / len(self.documents) if self.documents else 0

    def idf(self, term):
        n = len(self.documents)
        df = len(self.postings.get(term, {}))
        return math.log(1 + (n - df + 0.5) / (df + 0.5))

    def bm25(self, term, doc_id):
        f = len(self.postings[term][doc_id])
        norm = 1 - B + B * self.documents[doc_id].length / self.average_length
        return self.idf(term) * f * (K1 + 1) / (f + K1 * norm)

    def phrase_count(self, terms, doc_id):
        first = self.postings.get(terms[0], {}).get(doc_id, [])
        rest = [set(self.postings.get(t, {}).get(doc_id, [])) for t in terms[1:]]
        return sum(
            1 for start in first
            if all((start + k + 1) in rest[k] for k in range(len(rest)))
        )

    def query_terms(self, query):
        words = tokenize(query)
        content = [w for w in words if w not in STOP_WORDS] or words
        return [stem(w) for w in content]

    def search(self, query, limit=10):
        terms = self.query_terms(query)
        known = [t for t in terms if t in self.postings]
        if not known:
            return []

        scores = {}
        matched = {}
        for term in set(known):
            for doc_id in self.postings[term]:
                scores[doc_id] = scores.get(doc_id, 0.0) + self.bm25(term, doc_id)
                matched.setdefault(doc_id, set()).add(term)

        if len(terms) > 1 and len(known) == len(terms):
            for doc_id in scores:
                phrase = self.phrase_count(terms, doc_id)
                if phrase:
                    scores[doc_id] += PHRASE_BONUS * (1 + math.log(phrase))

        top = heapq.nlargest(limit, scores.items(), key=lambda item: (item[1], -item[0]))
        return [(score, self.documents[doc_id], matched[doc_id]) for doc_id, score in top]

    def snippet(self, document, terms, width=200):
        body = " ".join(document.text.strip().splitlines()[1:]).strip()
        lower = body.lower()
        best = -1
        for t in terms:
            i = lower.find(t)
            if i != -1 and (best == -1 or i < best):
                best = i
        if best == -1:
            return body[:width] + ("…" if len(body) > width else "")
        start = max(0, best - width // 3)
        if start > 0:
            space = body.find(" ", start)
            start = space + 1 if space != -1 and space < best else start
        end = min(len(body), start + width)
        if end < len(body):
            space = body.rfind(" ", start, end)
            end = space if space > best else end
        text = body[start:end].strip()
        return ("…" if start > 0 else "") + text + ("…" if end < len(body) else "")
