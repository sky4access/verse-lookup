const refs = document.getElementById("refs");
const lookupButton = document.getElementById("lookup");
const markdownButton = document.getElementById("markdown");
const addRefButton = document.getElementById("add-ref");
const languageSelect = document.getElementById("pick-language");
const bookSelect = document.getElementById("pick-book");
const chapterSelect = document.getElementById("pick-chapter");
const startSelect = document.getElementById("pick-start");
const endSelect = document.getElementById("pick-end");
const statusEl = document.getElementById("status");
const translationEl = document.getElementById("translation");
const resultsEl = document.getElementById("results");

let lastLookup = null;
let structure = null;

function setStatus(message) {
  statusEl.textContent = message || "";
}

function render(data) {
  lastLookup = data;
  resultsEl.innerHTML = "";
  markdownButton.disabled = !data.results.length;

  if (data.translations.length && !data.mixed) {
    translationEl.hidden = false;
    translationEl.textContent = data.translations[0];
  } else {
    translationEl.hidden = true;
    translationEl.textContent = "";
  }

  for (const item of data.results) {
    const li = document.createElement("li");
    if (!item.ok) {
      li.className = "error";
      li.textContent = item.line;
    } else {
      if (data.mixed) {
        const meta = document.createElement("span");
        meta.className = "meta";
        meta.textContent = item.translation;
        li.appendChild(meta);
      }
      li.appendChild(document.createTextNode(item.text));
    }
    resultsEl.appendChild(li);
  }
}

async function lookup() {
  const text = refs.value;
  if (!text.trim()) {
    lastLookup = null;
    resultsEl.innerHTML = "";
    translationEl.hidden = true;
    markdownButton.disabled = true;
    setStatus("Enter a Bible reference.");
    return;
  }
  setStatus("Looking up…");
  const response = await fetch("/api/lookup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  const data = await response.json();
  if (!response.ok) {
    setStatus(data.error || "Lookup failed.");
    return;
  }
  render(data);
  const failures = data.results.filter((item) => !item.ok).length;
  setStatus(failures ? `${failures} reference${failures === 1 ? "" : "s"} could not be read.` : "");
}

function downloadMarkdown() {
  if (!lastLookup) return;
  const blob = new Blob([lastLookup.markdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "verses.md";
  link.click();
  URL.revokeObjectURL(url);
}

function fillSelect(select, values, selected) {
  select.innerHTML = "";
  for (const value of values) {
    const option = document.createElement("option");
    option.value = String(value);
    option.textContent = String(value);
    select.appendChild(option);
  }
  if (selected != null && values.map(String).includes(String(selected))) {
    select.value = String(selected);
  }
}

function currentBooks() {
  return structure ? structure[languageSelect.value] : [];
}

function currentBook() {
  const number = Number(bookSelect.value);
  return currentBooks().find((book) => book.number === number) || null;
}

function fillBooks() {
  const books = currentBooks();
  bookSelect.innerHTML = "";
  for (const book of books) {
    const option = document.createElement("option");
    option.value = String(book.number);
    option.textContent = book.name;
    bookSelect.appendChild(option);
  }
  fillChapters();
}

function fillChapters() {
  const book = currentBook();
  const chapters = book ? book.chapters.map((_, index) => index + 1) : [];
  fillSelect(chapterSelect, chapters, 1);
  fillVerses();
}

function fillVerses() {
  const book = currentBook();
  const chapter = Number(chapterSelect.value);
  const lastVerse = book && chapter ? book.chapters[chapter - 1] : 0;
  const verses = [];
  for (let verse = 1; verse <= lastVerse; verse += 1) {
    verses.push(verse);
  }
  const start = Number(startSelect.value) || 1;
  fillSelect(startSelect, verses, Math.min(start, lastVerse || 1));
  fillEndVerses();
}

function fillEndVerses() {
  const start = Number(startSelect.value) || 1;
  const lastVerse = startSelect.options.length;
  const verses = [];
  for (let verse = start; verse <= lastVerse; verse += 1) {
    verses.push(verse);
  }
  const end = Number(endSelect.value) || start;
  fillSelect(endSelect, verses, Math.max(start, Math.min(end, lastVerse || start)));
}

function formatReference() {
  const book = currentBook();
  if (!book) return "";
  const chapter = Number(chapterSelect.value);
  const start = Number(startSelect.value);
  const end = Number(endSelect.value);
  if (start === end) {
    return `${book.name} ${chapter}:${start}`;
  }
  return `${book.name} ${chapter}:${start}-${end}`;
}

function addReference() {
  const reference = formatReference();
  if (!reference) {
    setStatus("Choose a book, chapter, and verse.");
    return;
  }
  const current = refs.value.replace(/\s+$/, "");
  refs.value = current ? `${current}\n${reference}` : reference;
  setStatus(`Added ${reference}.`);
}

async function loadStructure() {
  addRefButton.disabled = true;
  const response = await fetch("/api/structure");
  const data = await response.json();
  if (!response.ok) {
    setStatus(data.error || "Could not load the book list.");
    return;
  }
  structure = data;
  fillBooks();
  addRefButton.disabled = false;
}

languageSelect.addEventListener("change", fillBooks);
bookSelect.addEventListener("change", fillChapters);
chapterSelect.addEventListener("change", fillVerses);
startSelect.addEventListener("change", fillEndVerses);
addRefButton.addEventListener("click", addReference);
lookupButton.addEventListener("click", lookup);
markdownButton.addEventListener("click", downloadMarkdown);
refs.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
    lookup();
  }
});

loadStructure();
