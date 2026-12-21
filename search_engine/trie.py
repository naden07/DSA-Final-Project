class TrieNode:
    __slots__ = ("children", "is_word", "frequency")

    def __init__(self):
        self.children = {}
        self.is_word = False
        self.frequency = 0


class Trie:
    def __init__(self):
        self.root = TrieNode()
        self.size = 0

    def insert(self, word, count=1):
        node = self.root
        for ch in word:
            if ch not in node.children:
                node.children[ch] = TrieNode()
            node = node.children[ch]
        if not node.is_word:
            node.is_word = True
            self.size += 1
        node.frequency += count

    def contains(self, word):
        node = self._find(word)
        return node is not None and node.is_word

    def _find(self, prefix):
        node = self.root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    def words_with_prefix(self, prefix):
        start = self._find(prefix)
        if start is None:
            return []
        results = []
        stack = [(start, prefix)]
        while stack:
            node, word = stack.pop()
            if node.is_word:
                results.append((word, node.frequency))
            for ch, child in node.children.items():
                stack.append((child, word + ch))
        return results

    def autocomplete(self, prefix, limit=8):
        prefix = prefix.lower()
        if not prefix:
            return []
        matches = self.words_with_prefix(prefix)
        matches.sort(key=lambda pair: (-pair[1], len(pair[0]), pair[0]))
        return [word for word, _ in matches[:limit]]
