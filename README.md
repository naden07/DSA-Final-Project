# DSA Search — DSA Final Project

A desktop search engine for the 30 documents in `dataset/docs/`, written in
Python. It has live **autocomplete**, **"Did you mean?" autocorrect**, and
**ranked results** for one-word and multi-word queries. Every data structure
and algorithm is written from scratch in Python; the only libraries used are
parts of Python's standard library (`http.server`, `json`, `math`, `heapq`,
`os`). The interface is a web page that opens in your browser: it only sends
the query to the Python server and shows what comes back.

## How to run

Requirements: **Python 3.8 or newer** and any web browser. Nothing to install.

```bash
python3 app.py
```

This starts the search server and opens **http://127.0.0.1:8000** in your
browser (the next free port is used if 8000 is busy). Press **Ctrl+C** in the
terminal to stop it. On Windows use `py app.py`. Add `--no-browser` to start
the server without opening a tab.

**In VS Code:** open the folder, then press **F5** (or **⇧⌘B** / **Ctrl+Shift+B**).

Run the tests against `dataset/STANDARD_TEST_CASES.md`:

```bash
python3 -m unittest -v
```

Print the test results as Markdown tables (for the Documentation Paper):

```bash
python3 run_test_cases.py
```

### Online (Vercel)

The project also runs on Vercel: `api/index.py` wraps the same server for
Vercel's Python runtime and `vercel.json` sends every request to it. To deploy,
import this GitHub repository at vercel.com/new and click **Deploy**; no build
settings are needed. Every push to `main` deploys again automatically.

## Using the app

| Action | How |
| :-- | :-- |
| Search | Type a query and press **Enter** or click **Search** |
| Autocomplete | Suggestions appear as you type; **↑ / ↓** to choose, **Enter** to search, **Tab** to fill in, **Esc** to close |
| Autocorrect | A misspelled query shows **"Did you mean: …?"**. If the misspelling finds nothing, the corrected results are shown automatically |
| Read a document | Click a result title (or Tab to it and press Enter). Query words are highlighted. **Esc** closes it |
| Focus the search box | Press **/** |
| Share a search | The address bar keeps the query (e.g. `/?q=binary+search`) |

## Project structure

```
app.py                      starts the server; JSON API over the engine
api/index.py                entry point for Vercel (vercel.json routes requests to it)
web/                        the page: index.html, style.css, app.js
run_test_cases.py           prints test results as Markdown tables
search_engine/
  tokenizer.py              splits text into words, stop words, light stemmer
  inverted_index.py         inverted index (hash table) + BM25 ranking
  trie.py                   trie (prefix tree) for autocomplete
  spellcheck.py             Levenshtein edit distance (dynamic programming) for autocorrect
  engine.py                 connects the parts; the GUI only talks to this
tests/test_standard_cases.py
dataset/                    shared dataset (unchanged)
```

## Data structures and algorithms

| Feature | Data structure / algorithm | Complexity |
| :-- | :-- | :-- |
| Tokenizing | Single pass over the characters | O(n) characters |
| Indexing | **Inverted index**: hash table `term → {doc id → [positions]}` | O(total words) to build, O(1) average per term lookup |
| Ranking | **BM25** scoring + phrase bonus using word positions | O(postings of the query terms) |
| Top results | **Heap** (`heapq.nlargest`) | O(m log k) for m matches, top k |
| Autocomplete | **Trie** with word frequencies, iterative DFS under the prefix | O(P + K): prefix length + nodes below it |
| Autocorrect | **Levenshtein edit distance** (DP, two rows, early exit past distance 2) | O(a·b) per word pair, O(b) memory |

**Why these choices**

- **Inverted index:** a query only looks at documents that contain its words
  instead of reading all 30 files every time. This is how real search engines
  work (see `doc28`).
- **BM25:** improves on plain TF-IDF. Rare words count for more (IDF),
  repeating a word has diminishing returns (k1 = 1.2), and long documents
  don't win just by being long (b = 0.75). A small bonus goes to documents
  where the query words appear side by side ("binary search").
- **Stemming:** a small suffix-stripper so *index / indexes / indexing* and
  *network / networks* count as the same term when ranking. Autocomplete and
  autocorrect still use the real words.
- **Trie:** finding every word that starts with a prefix takes time based on
  the prefix, not on the size of the vocabulary. Storing word counts on the
  nodes ranks the common words first.
- **Edit distance:** measures how many single-letter changes turn a typo into
  a real word, which is exactly what "Did you mean?" needs. Ties go to the
  more common word. The early exit skips words that are already too far away.

## Test results

All cases in `dataset/STANDARD_TEST_CASES.md` pass (`python3 -m unittest -v`):

- **Dataset:** 30 documents, 2,855 words, 1,164 unique words (matches the spec).
- **Search:** the expected #1 document is ranked first for all 5 queries. For
  `dijkstra`, `cache memory`, `inverted index` and `microcontroller`, the
  other expected documents are #2 and #3.
- **Known difference:** for `binary search`, `doc09_graph_traversal_bfs_dfs`
  ranks **6th** instead of in the top 3. It contains *search* five times but
  never *binary*, so BM25 ranks documents containing both words ahead of it
  (`doc06_heaps_priority_queues` is 3rd).
- **Autocomplete:** all 4 prefixes return exactly the expected words, in order.
- **Autocorrect:** all 7 typos are corrected with the expected edit distance.

## Design

The interface uses a minimal, Swiss-style layout: slate greys (`#1E293B`
text, `#475569` secondary), one blue accent (`#2563EB`) for links and the main
button, an off-white background (`#F8FAFC`), white result cards with thin
borders, and text contrast of at least 4.5:1. The search field has a visible
label, autocomplete updates as you type (debounced 120 ms), everything works
from the keyboard with a visible focus ring, and an empty result shows example
searches instead of a blank screen. Suggestion rows and buttons are at least
44 px tall, the layout adapts to phone widths, and animations are turned off
for people who ask their system for reduced motion. The font is Atkinson
Hyperlegible (loaded from Google Fonts; without internet it falls back to the
system font).

The interface runs in the browser instead of a desktop window so that it looks
and behaves the same on Windows, macOS and Linux.

## Team

| Role | Member |
| :-- | :-- |
| Indexing & Ranking Lead | _Ballesteros, Clarisse_ |
| Autocomplete & Autocorrect Lead | _Florentino, Ivan_ |
| GUI Developer | _Mirasol, Naden Aurel_ |
| Integration & Deployment Lead | _Ramos, Jelaine Ashley_ |
| Documentation & Testing Lead | _Sano, Rhian Cassie_ |
