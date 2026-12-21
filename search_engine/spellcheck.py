def edit_distance(a, b, max_distance=None):
    if a == b:
        return 0
    if max_distance is not None and abs(len(a) - len(b)) > max_distance:
        return max_distance + 1

    previous = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        current = [i] + [0] * len(b)
        row_min = current[0]
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            current[j] = min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + cost,
            )
            if current[j] < row_min:
                row_min = current[j]
        if max_distance is not None and row_min > max_distance:
            return max_distance + 1
        previous = current
    return previous[len(b)]


class SpellChecker:
    def __init__(self, word_frequencies, max_distance=2):
        self.word_frequencies = word_frequencies
        self.max_distance = max_distance

    def is_known(self, word):
        return word in self.word_frequencies

    def suggestions(self, word, limit=3):
        word = word.lower()
        if self.is_known(word):
            return [(word, 0)]
        candidates = []
        for known, freq in self.word_frequencies.items():
            d = edit_distance(word, known, self.max_distance)
            if d <= self.max_distance:
                candidates.append((d, -freq, known))
        candidates.sort()
        return [(known, d) for d, _, known in candidates[:limit]]

    def correct(self, word):
        best = self.suggestions(word, limit=1)
        return best[0] if best else (word, None)
