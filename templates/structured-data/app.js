(function () {
  var FALLBACK_KEY = "sparkbuild_quick_notes_fallback_v1";
  var usePocketData = Boolean(window.Pocket && window.Pocket.data);
  var items = [];

  var form = document.getElementById("noteForm");
  var input = document.getElementById("titleInput");
  var listEl = document.getElementById("noteList");
  var emptyEl = document.getElementById("emptyState");
  var errorEl = document.getElementById("errorBanner");
  var statusEl = document.getElementById("statusText");

  if (!usePocketData) {
    statusEl.textContent = "Browser preview mode (localStorage fallback)";
  }

  function showError(message) {
    if (!message) {
      errorEl.hidden = true;
      errorEl.textContent = "";
      return;
    }
    errorEl.textContent = message;
    errorEl.hidden = false;
  }

  function loadFallback() {
    try {
      return JSON.parse(localStorage.getItem(FALLBACK_KEY) || "[]");
    } catch (_) {
      return [];
    }
  }

  function saveFallback(records) {
    localStorage.setItem(FALLBACK_KEY, JSON.stringify(records));
  }

  async function refresh() {
    showError("");
    try {
      if (usePocketData) {
        var result = await window.Pocket.data.query("Note", {
          orderBy: { field: "createdAt", direction: "desc" },
          limit: 100
        });
        items = result.items || [];
      } else {
        items = loadFallback();
      }
      render();
    } catch (err) {
      showError("Could not load notes: " + (err && err.message ? err.message : String(err)));
    }
  }

  function render() {
    listEl.innerHTML = "";
    emptyEl.hidden = items.length > 0;

    items.forEach(function (note) {
      var li = document.createElement("li");
      li.className = "row" + (note.done ? " done" : "");

      var toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "icon-btn" + (note.done ? " checked" : "");
      toggle.setAttribute("aria-label", note.done ? "Mark incomplete" : "Mark complete");
      toggle.innerHTML = '<span class="icon icon-check" aria-hidden="true"></span>';
      toggle.addEventListener("click", function () { toggleNote(note); });

      var title = document.createElement("span");
      title.className = "row-title";
      title.textContent = note.title;

      var remove = document.createElement("button");
      remove.type = "button";
      remove.className = "icon-btn danger";
      remove.setAttribute("aria-label", "Delete note");
      remove.innerHTML = '<span class="icon icon-trash" aria-hidden="true"></span>';
      remove.addEventListener("click", function () { deleteNote(note); });

      li.appendChild(toggle);
      li.appendChild(title);
      li.appendChild(remove);
      listEl.appendChild(li);
    });
  }

  async function addNote(title) {
    showError("");
    try {
      if (usePocketData) {
        await window.Pocket.data.create("Note", { title: title, done: false });
      } else {
        var next = loadFallback();
        next.unshift({
          id: String(Date.now()),
          title: title,
          done: false,
          createdAt: new Date().toISOString(),
          revision: 1
        });
        saveFallback(next);
      }
      await refresh();
    } catch (err) {
      showError("Could not add note: " + (err && err.message ? err.message : String(err)));
    }
  }

  async function toggleNote(note) {
    showError("");
    try {
      if (usePocketData) {
        await window.Pocket.data.update("Note", note.id, { done: !note.done }, { expectedRevision: note.revision });
      } else {
        var next = loadFallback().map(function (item) {
          return item.id === note.id ? Object.assign({}, item, { done: !item.done }) : item;
        });
        saveFallback(next);
      }
      await refresh();
    } catch (err) {
      showError("Could not update note: " + (err && err.message ? err.message : String(err)));
      await refresh();
    }
  }

  async function deleteNote(note) {
    showError("");
    try {
      if (usePocketData) {
        await window.Pocket.data.remove("Note", note.id, { expectedRevision: note.revision });
      } else {
        var next = loadFallback().filter(function (item) { return item.id !== note.id; });
        saveFallback(next);
      }
      await refresh();
    } catch (err) {
      showError("Could not delete note: " + (err && err.message ? err.message : String(err)));
      await refresh();
    }
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    var text = input.value.trim();
    if (!text) return;
    input.value = "";
    addNote(text);
  });

  refresh();
})();
