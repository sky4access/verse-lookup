const refs = document.getElementById("refs");
const lookupButton = document.getElementById("lookup");
const markdownButton = document.getElementById("markdown");
const statusEl = document.getElementById("status");
const translationEl = document.getElementById("translation");
const resultsEl = document.getElementById("results");

let lastLookup = null;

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

lookupButton.addEventListener("click", lookup);
markdownButton.addEventListener("click", downloadMarkdown);
refs.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
    lookup();
  }
});
