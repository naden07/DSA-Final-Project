from search_engine.engine import SearchEngine
from tests.test_standard_cases import AUTOCOMPLETE_CASES, AUTOCORRECT_CASES, SEARCH_CASES


def short(name):
    return name.replace(".txt", "")


def main():
    engine = SearchEngine()
    print(f"Dataset: {engine.document_count} documents, {engine.total_words:,} words, "
          f"{engine.vocabulary_size:,} unique words\n")

    print("## Search & Ranking\n")
    print("| Query | Expected #1 | Our top 3 (BM25 score) | Pass |")
    print("| :-- | :-- | :-- | :-: |")
    for query, top, _ in SEARCH_CASES:
        results = engine.search(query)
        ours = ", ".join(f"{short(r['filename'])} ({r['score']:.2f})" for r in results[:3])
        ok = "✅" if results and results[0]["filename"] == top else "❌"
        print(f"| `{query}` | {short(top)} | {ours} | {ok} |")

    print("\n## Autocomplete\n")
    print("| Prefix | Expected | Ours | Pass |")
    print("| :-- | :-- | :-- | :-: |")
    for prefix, expected in AUTOCOMPLETE_CASES:
        got = engine.autocomplete(prefix)
        ok = "✅" if got[:len(expected)] == expected else "❌"
        print(f"| `{prefix}` | {', '.join(expected)} | {', '.join(got)} | {ok} |")

    print("\n## Autocorrect\n")
    print("| Input | Expected | Ours | Distance | Pass |")
    print("| :-- | :-- | :-- | :-: | :-: |")
    for wrong, right, distance in AUTOCORRECT_CASES:
        corrected, changes = engine.correct_query(wrong)
        got_d = changes[0][2] if changes else 0
        ok = "✅" if corrected == right and got_d == distance else "❌"
        print(f"| `{wrong}` | {right} | {corrected} | {got_d} | {ok} |")


if __name__ == "__main__":
    main()
