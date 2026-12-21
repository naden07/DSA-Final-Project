const $ = (id) => document.getElementById(id);
const input = $("q");
const form = $("search-form");
const list = $("suggestions");
const clearBtn = $("clear");
const notice = $("notice");
const statusEl = $("status");
const results = $("results");
const dialog = $("doc");

const DEBOUNCE_MS = 120;
const EXAMPLES = [
  ["dijkstra", ""],
  ["binary search", ""],
  ["cache memory", ""],
  ["inverted index", ""],
  ["microcontroller", ""],
  ["netwrok", "typo"],
];

let suggestions = [];
let active = -1;
let debounceTimer = null;
let suggestSeq = 0;
let lastQuery = "";

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") node.className = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (v !== undefined && v !== null) node.setAttribute(k, v);
  }
  for (const child of children.flat()) {
    if (child == null) continue;
    node.append(child instanceof Node ? child : document.createTextNode(child));
  }
  return node;
}

function markedText(pieces) {
  return pieces.map((p) => (p.hit ? el("mark", {}, p.t) : document.createTextNode(p.t)));
}

async function getJSON(path, params) {
  const url = path + "?" + new URLSearchParams(params).toString();
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

const plural = (n, word) => `${n.toLocaleString()} ${word}${n === 1 ? "" : "s"}`;

function openList() {
  list.hidden = false;
  input.setAttribute("aria-expanded", "true");
}

function closeList() {
  list.hidden = true;
  list.replaceChildren();
  suggestions = [];
  active = -1;
  input.setAttribute("aria-expanded", "false");
  input.removeAttribute("aria-activedescendant");
}

function renderSuggestions(items, typed) {
  suggestions = items;
  active = -1;
  if (!items.length) return closeList();
  const lastTyped = typed.split(/\s+/).pop().toLowerCase();
  list.replaceChildren(
    ...items.map((item, i) => {
      const word = item.word;
      let label;
      if (item.did_you_mean) {
        label = [el("span", { class: "rest" }, word),
                 el("span", { class: "tag" }, `Did you mean? · edit distance ${item.distance}`)];
      } else {
        const head = word.startsWith(lastTyped) ? lastTyped : "";
        label = [el("span", {}, el("span", { class: "typed" }, head),
                    el("span", { class: "rest" }, word.slice(head.length)))];
      }
      return el("li", {
        id: `opt-${i}`, role: "option", "aria-selected": "false",
        onmousedown: (e) => { e.preventDefault(); choose(i, true); },
        onmousemove: () => setActive(i),
      }, label);
    })
  );
  openList();
}

function setActive(i) {
  active = i;
  [...list.children].forEach((li, j) => li.setAttribute("aria-selected", String(j === i)));
  if (i >= 0) {
    input.setAttribute("aria-activedescendant", `opt-${i}`);
    list.children[i].scrollIntoView({ block: "nearest" });
  } else {
    input.removeAttribute("aria-activedescendant");
  }
}

function choose(i, andSearch) {
  const value = suggestions[i].value;
  input.value = andSearch ? value : value + " ";
  closeList();
  updateClear();
  if (andSearch) search(value);
  else requestSuggestions();
}

async function requestSuggestions() {
  const text = input.value;
  const seq = ++suggestSeq;
  if (!text.trim() || /\s$/.test(text)) return closeList();
  try {
    const data = await getJSON("/api/suggest", { q: text });
    if (seq === suggestSeq && document.activeElement === input) {
      renderSuggestions(data.suggestions, text);
    }
  } catch {
    closeList();
  }
}

input.addEventListener("input", () => {
  updateClear();
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(requestSuggestions, DEBOUNCE_MS);
});

input.addEventListener("keydown", (e) => {
  const open = !list.hidden && suggestions.length;
  if (e.key === "ArrowDown") {
    e.preventDefault();
    if (!open) return requestSuggestions();
    setActive((active + 1) % suggestions.length);
  } else if (e.key === "ArrowUp") {
    if (!open) return;
    e.preventDefault();
    setActive(active <= 0 ? suggestions.length - 1 : active - 1);
  } else if (e.key === "Enter" && open && active >= 0) {
    e.preventDefault();
    choose(active, true);
  } else if (e.key === "Tab" && open && !e.shiftKey) {
    e.preventDefault();
    choose(Math.max(active, 0), false);
  } else if (e.key === "Escape") {
    if (open) { e.preventDefault(); closeList(); }
  }
});

input.addEventListener("blur", () => setTimeout(closeList, 100));

function updateClear() {
  clearBtn.hidden = !input.value;
}

clearBtn.addEventListener("click", () => {
  input.value = "";
  updateClear();
  closeList();
  input.focus();
  showHome();
  history.replaceState(null, "", location.pathname);
});

form.addEventListener("submit", (e) => {
  e.preventDefault();
  closeList();
  search(input.value);
});

async function search(query, exact = false) {
  query = query.trim();
  if (!query) return showHome();
  input.value = query;
  updateClear();
  lastQuery = query;
  statusEl.textContent = "Searching…";
  let data;
  try {
    data = await getJSON("/api/search", exact ? { q: query, exact: "1" } : { q: query });
  } catch (err) {
    statusEl.textContent = "";
    notice.hidden = true;
    results.replaceChildren(el("div", { class: "panel" },
      el("h2", {}, "The search server isn't responding"),
      el("p", {}, "Check that python3 app.py is still running in the terminal, then try again.")));
    return;
  }
  if (query !== lastQuery) return;

  const url = new URL(location.href);
  url.searchParams.set("q", query);
  history.replaceState(null, "", url);

  renderNotice(data);
  const n = data.results.length;
  statusEl.textContent = `${plural(n, "result")} for “${data.shown_query}” · ${data.elapsed_ms} ms · ranked by BM25`;
  renderResults(data);
}

function renderNotice(data) {
  if (!data.corrected) {
    notice.hidden = true;
    notice.replaceChildren();
    return;
  }
  const detail = data.changes
    .map((c) => `${c.wrong} → ${c.right} (edit distance ${c.distance})`)
    .join(" · ");
  const line = data.auto_corrected
    ? el("p", { class: "line" }, "Showing results for ", el("strong", {}, data.corrected),
        ". No documents match ",
        el("button", { type: "button", class: "link-btn",
                       onclick: () => search(data.query, true) }, data.query), ".")
    : el("p", { class: "line" }, "Did you mean: ",
        el("button", { type: "button", class: "link-btn",
                       onclick: () => search(data.corrected) }, data.corrected), "?");
  notice.replaceChildren(line, el("p", { class: "detail" }, detail));
  notice.hidden = false;
}

function renderResults(data) {
  if (!data.results.length) {
    results.replaceChildren(el("div", { class: "panel" },
      el("h2", {}, `No documents match “${data.shown_query}”`),
      el("p", {}, "Check the spelling, use fewer words, or try one of these:"),
      chips()));
    return;
  }
  results.replaceChildren(...data.results.map((r) =>
    el("article", { class: "card" },
      el("div", { class: "card-top" },
        el("span", { class: "rank", "aria-label": `Rank ${r.rank}` }, String(r.rank)),
        el("h3", { class: "card-title" },
          el("button", { type: "button", onclick: () => openDoc(r.filename, data.shown_query) }, r.title)),
        el("span", { class: "score", title: "BM25 relevance score" }, `score ${r.score.toFixed(2)}`)),
      el("p", { class: "meta" }, `${r.filename} · matched: ${r.matched.join(", ")}`),
      el("p", { class: "snippet" }, markedText(r.snippet)))
  ));
}

function chips() {
  return el("div", { class: "chips" }, EXAMPLES.map(([q, hint]) =>
    el("button", { type: "button", class: "chip", onclick: () => search(q) },
      q, hint ? el("span", { class: "hint" }, ` · ${hint}`) : null)));
}

function showHome() {
  notice.hidden = true;
  statusEl.textContent = "Start typing to see suggestions. Results are ranked by relevance.";
  results.replaceChildren(
    el("div", { class: "panel" },
      el("h2", {}, "Try a search"),
      el("p", {}, "These come from the project's standard test cases."),
      chips()),
    el("dl", { class: "how" },
      el("div", {}, el("dt", {}, "Inverted index"), el("dd", {}, "Hash table from each word to the documents and positions where it appears.")),
      el("div", {}, el("dt", {}, "BM25 ranking"), el("dd", {}, "Scores documents by word frequency, rarity and length; top results picked with a heap.")),
      el("div", {}, el("dt", {}, "Trie autocomplete"), el("dd", {}, "Prefix tree with word counts, so common words are suggested first.")),
      el("div", {}, el("dt", {}, "Edit-distance autocorrect"), el("dd", {}, "Levenshtein dynamic programming finds the closest real word.")))
  );
}

async function openDoc(filename, query) {
  let doc;
  try {
    doc = await getJSON("/api/doc", { file: filename, q: query });
  } catch {
    return;
  }
  $("doc-title").textContent = doc.title;
  $("doc-meta").textContent = `${doc.filename} · ${plural(doc.words, "word")} · matches for “${query}” highlighted`;
  $("doc-body").replaceChildren(...doc.paragraphs.map((p) => el("p", {}, markedText(p))));
  dialog.showModal();
  $("doc-body").scrollTop = 0;
}

$("doc-close").addEventListener("click", () => dialog.close());
dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });

document.addEventListener("keydown", (e) => {
  const typing = e.target instanceof HTMLInputElement;
  if (e.key === "/" && !typing && !dialog.open) {
    e.preventDefault();
    input.focus();
    input.select();
  }
});

getJSON("/api/stats", {})
  .then((s) => {
    $("stats").textContent =
      `${s.documents} documents · ${s.words.toLocaleString()} words · ${s.unique_words.toLocaleString()} unique words`;
  })
  .catch(() => { $("stats").textContent = "Couldn't reach the search server."; });

const initial = new URLSearchParams(location.search).get("q");
if (initial) search(initial);
else showHome();
input.focus();
