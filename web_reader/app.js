(function () {
  "use strict";

  const ARCHIVE_BASE = "https://archive.org/details/bibliagermanica10000vari/page/n";
  const ARCHIVE_IMG = "https://archive.org/download/bibliagermanica10000vari/page/n";
  const THEMES = ["light", "sepia", "dark"];
  const BOOK_ALIASES = {
    gen: "01_Genesis", gn: "01_Genesis", ge: "01_Genesis", "1mo": "01_Genesis", "1mose": "01_Genesis",
    ex: "02_Exodus", exo: "02_Exodus", exod: "02_Exodus", "2mo": "02_Exodus", "2mose": "02_Exodus",
    lev: "03_Leviticus", lv: "03_Leviticus", "3mo": "03_Leviticus", "3mose": "03_Leviticus",
    num: "04_Numbers", nu: "04_Numbers", nm: "04_Numbers", "4mo": "04_Numbers", "4mose": "04_Numbers",
    deut: "05_Deuteronomy", deu: "05_Deuteronomy", dt: "05_Deuteronomy", "5mo": "05_Deuteronomy", "5mose": "05_Deuteronomy",
    josh: "06_Joshua", jos: "06_Joshua",
    judg: "07_Judges", jdg: "07_Judges",
    ruth: "08_Ruth", ru: "08_Ruth",
    "1sam": "09_1_Samuel", "1sa": "09_1_Samuel", "2sam": "10_2_Samuel", "2sa": "10_2_Samuel",
    "1kgs": "11_1_Kings", "1ki": "11_1_Kings", "1kg": "11_1_Kings", "2kgs": "12_2_Kings", "2ki": "12_2_Kings", "2kg": "12_2_Kings",
    "1chr": "13_1_Chronicles", "1ch": "13_1_Chronicles", "2chr": "14_2_Chronicles", "2ch": "14_2_Chronicles",
    ezra: "15_Ezra", ezr: "15_Ezra", neh: "16_Nehemiah", est: "17_Esther", esth: "17_Esther",
    job: "18_Job", hiob: "18_Job", ps: "19_Psalms", psa: "19_Psalms", psalm: "19_Psalms", psalms: "19_Psalms",
    prov: "20_Proverbs", pro: "20_Proverbs", pr: "20_Proverbs",
    eccl: "21_Ecclesiastes", ecc: "21_Ecclesiastes", qoh: "21_Ecclesiastes",
    song: "22_Song_of_Songs", sos: "22_Song_of_Songs", sng: "22_Song_of_Songs",
    isa: "23_Isaiah", is: "23_Isaiah", jer: "24_Jeremiah", lam: "25_Lamentations",
    ezek: "26_Ezekiel", eze: "26_Ezekiel", ezk: "26_Ezekiel", dan: "27_Daniel", da: "27_Daniel",
    hos: "28_Hosea", joel: "29_Joel", jol: "29_Joel", amos: "30_Amos", amo: "30_Amos",
    obad: "31_Obadiah", oba: "31_Obadiah", jonah: "32_Jonah", jon: "32_Jonah",
    mic: "33_Micah", nah: "34_Nahum", nam: "34_Nahum", hab: "35_Habakkuk",
    zeph: "36_Zephaniah", zep: "36_Zephaniah", hag: "37_Haggai", zech: "38_Zechariah", zec: "38_Zechariah", mal: "39_Malachi",
    matt: "40_Matthew", mat: "40_Matthew", mt: "40_Matthew",
    mark: "41_Mark", mrk: "41_Mark", mk: "41_Mark",
    luke: "42_Luke", luk: "42_Luke", lk: "42_Luke",
    john: "43_John", jhn: "43_John", jn: "43_John", joh: "43_John",
    acts: "44_Acts", act: "44_Acts", rom: "45_Romans", rm: "45_Romans", ro: "45_Romans",
    "1cor": "46_1_Corinthians", "1co": "46_1_Corinthians", "2cor": "47_2_Corinthians", "2co": "47_2_Corinthians",
    gal: "48_Galatians", eph: "49_Ephesians", phil: "50_Philippians", php: "50_Philippians",
    col: "51_Colossians",
    "1thess": "52_1_Thessalonians", "1th": "52_1_Thessalonians", "2thess": "53_2_Thessalonians", "2th": "53_2_Thessalonians",
    "1tim": "54_1_Timothy", "1ti": "54_1_Timothy", "2tim": "55_2_Timothy", "2ti": "55_2_Timothy",
    titus: "56_Titus", tit: "56_Titus", phlm: "57_Philemon", phm: "57_Philemon",
    heb: "58_Hebrews", ebre: "58_Hebrews", jas: "59_James", jam: "59_James",
    "1pet": "60_1_Peter", "1pe": "60_1_Peter", "2pet": "61_2_Peter", "2pe": "61_2_Peter",
    "1john": "62_1_John", "1jn": "62_1_John", "2john": "63_2_John", "2jn": "63_2_John", "3john": "64_3_John", "3jn": "64_3_John",
    jude: "65_Jude", jud: "65_Jude", rev: "66_Revelation", apoc: "66_Revelation",
    jdt: "67_Judith", judith: "67_Judith", wis: "68_Wisdom", tob: "69_Tobit",
    sir: "70_Sirach", bar: "71_Baruch",
    "1macc": "72_1_Maccabees", "1ma": "72_1_Maccabees", "2macc": "73_2_Maccabees", "2ma": "73_2_Maccabees",
    adddan: "74_Additions_to_Daniel", addesth: "75_Additions_to_Esther", prman: "76_Prayer_of_Manasseh",
  };

  const state = {
    manifest: null,
    booksByFolder: {},
    bookCache: new Map(),
    orderedFolders: [],
    currentFolder: "01_Genesis",
    currentChapter: 1,
    targetVerse: null,
    mode: "bilingual",
    notesInline: false,
    searchToken: 0,
  };

  const el = (id) => document.getElementById(id);

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function normKey(s) {
    return String(s || "").toLowerCase().replace(/ä/g, "a").replace(/ö/g, "o").replace(/ü/g, "u").replace(/ß/g, "ss").replace(/[^a-z0-9]/g, "");
  }

  function applyTheme(theme) {
    const idx = THEMES.indexOf(theme);
    const chosen = idx >= 0 ? theme : "light";
    document.documentElement.setAttribute("data-theme", chosen);
    try { localStorage.setItem("l1545_theme", chosen); } catch (_) {}
    const next = THEMES[(THEMES.indexOf(chosen) + 1) % THEMES.length];
    el("themeBtn").textContent = next.charAt(0).toUpperCase() + next.slice(1);
  }

  function setMode(mode) {
    state.mode = mode;
    document.body.classList.remove("mode-bilingual", "mode-en", "mode-de");
    document.body.classList.add("mode-" + mode);
    document.querySelectorAll(".mode-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.mode === mode);
    });
    try { localStorage.setItem("l1545_mode", mode); } catch (_) {}
  }

  async function loadBook(folder) {
    if (state.bookCache.has(folder)) return state.bookCache.get(folder);
    const res = await fetch(`data/books/${encodeURIComponent(folder)}.json`);
    if (!res.ok) throw new Error(`Failed to load ${folder}`);
    const data = await res.json();
    state.bookCache.set(folder, data);
    return data;
  }

  function populateBookSelect() {
    const sel = el("bookSelect");
    sel.innerHTML = "";
    const order = ["Old Testament", "Apocrypha", "New Testament"];
    for (const sec of order) {
      const grp = document.createElement("optgroup");
      grp.label = sec;
      state.manifest.books.filter((b) => b.section === sec).forEach((b) => {
        const opt = document.createElement("option");
        opt.value = b.folder;
        opt.textContent = b.english;
        grp.appendChild(opt);
      });
      sel.appendChild(grp);
    }
  }

  function populateChapterSelect(meta, activeCh) {
    const sel = el("chapterSelect");
    sel.innerHTML = "";
    for (const c of meta.chapter_numbers) {
      const opt = document.createElement("option");
      opt.value = String(c);
      opt.textContent = `Ch. ${c}`;
      if (c === activeCh) opt.selected = true;
      sel.appendChild(opt);
    }
  }

  function parseRef(query) {
    const q = query.trim();
    const m = q.match(/^([1-3]?\s*[A-Za-zÄÖÜäöüß]+(?:\s+of\s+[A-Za-z]+)?)\s+(\d+)(?:[:.](\d+))?$/i);
    if (!m) return null;
    const rawBook = normKey(m[1]);
    const chapter = parseInt(m[2], 10);
    const verse = m[3] ? parseInt(m[3], 10) : null;

    let folder = BOOK_ALIASES[rawBook];
    if (!folder) {
      const found = state.manifest.books.find((b) => {
        return normKey(b.english) === rawBook || normKey(b.german) === rawBook || normKey(b.short) === rawBook || normKey(b.english).startsWith(rawBook);
      });
      if (found) folder = found.folder;
    }
    if (!folder) return null;
    const meta = state.booksByFolder[folder];
    if (!meta || !meta.chapter_numbers.includes(chapter)) return null;
    return { folder, chapter, verse };
  }

  function scanUrl(leaf) {
    return `${ARCHIVE_BASE}${leaf}/mode/2up`;
  }

  function scanImgUrl(leaf) {
    return `${ARCHIVE_IMG}${leaf}_w1800.jpg`;
  }

  function showTooltip(target, title, enHtml, deText) {
    const tt = el("noteTooltip");
    tt.innerHTML = `<div class="tt-title">${escapeHtml(title)}</div><div>${enHtml}</div>` +
      (deText ? `<div class="tt-de">${escapeHtml(deText)}</div>` : "");
    tt.classList.remove("hidden");
    const rect = target.getBoundingClientRect();
    const tw = tt.offsetWidth;
    const th = tt.offsetHeight;
    let left = Math.min(window.innerWidth - tw - 12, Math.max(12, rect.left));
    let top = rect.bottom + 8;
    if (top + th > window.innerHeight - 12) top = Math.max(12, rect.top - th - 8);
    tt.style.left = `${left}px`;
    tt.style.top = `${top}px`;
  }

  function hideTooltip() {
    el("noteTooltip").classList.add("hidden");
  }

  function buildNotesBoxHtml(v) {
    const parts = [];
    if (v.n && v.n.length) {
      v.n.forEach((pair, idx) => {
        const label = v.n.length > 1 ? `Note ${idx + 1}` : "Luther Note";
        parts.push(
          `<div class="inline-note-item"><span class="inline-note-label">${label}</span>${escapeHtml(pair[0])}` +
          (pair[1] ? `<span class="inline-note-de">1545 DE: ${escapeHtml(pair[1])}</span>` : "") +
          `</div>`
        );
      });
    }
    if (v.x && v.x.length) {
      parts.push(`<div class="inline-xref-item"><strong>Cross-ref</strong>${escapeHtml(v.x.join("; "))}</div>`);
    }
    return parts.length ? `<div class="inline-notes-box">${parts.join("")}</div>` : "";
  }

  function renderChapter(bookData, chapter, targetVerse) {
    const meta = state.booksByFolder[bookData.folder];
    const chObj = bookData.chapters[String(chapter)];
    if (!chObj) return;

    state.currentFolder = bookData.folder;
    state.currentChapter = chapter;
    state.targetVerse = targetVerse || null;

    el("bookSelect").value = bookData.folder;
    populateChapterSelect(meta, chapter);

    const [loLeaf, hiLeaf, verified] = chObj.leaf;
    const leafText = loLeaf === hiLeaf ? `n${loLeaf}` : `n${loLeaf}–n${hiLeaf}`;
    const scanHref = scanUrl(loLeaf);
    el("chapterScanLink").href = scanHref;
    el("chapterScanLink").textContent = `1545 Scan · p. ${leafText}`;
    el("chapterScanLinkBottom").href = scanHref;
    el("chapterScanLinkBottom").textContent = `Open 1545 Wittenberg Scan (${leafText})`;

    el("chapterKicker").textContent = meta.section;
    el("chapterHeading").textContent = `${meta.english} ${chapter}`;
    el("chapterGermanSub").textContent = `${meta.german} · ${chObj.verses.length} verses`;
    el("chapterMetaBadge").innerHTML = verified
      ? `<span class="badge-verified" title="Page numbers anchored from 1545 print audit citations">Verified Scan Leaf</span><div>${leafText}</div>`
      : `<span class="badge-estimated" title="Estimated proportionally in Luther's 1545 folio order">Estimated Scan Leaf</span><div>${leafText}</div>`;

    document.title = `${meta.english} ${chapter} — Luther 1545 Bilingual Reader`;

    const container = el("versesContainer");
    container.innerHTML = "";
    const vCount = chObj.verses.length;

    chObj.verses.forEach((v, idx) => {
      const estLeaf = vCount > 1 ? loLeaf + Math.round((idx / (vCount - 1)) * (hiLeaf - loLeaf)) : loLeaf;
      const row = document.createElement("div");
      row.className = "verse-row" + (targetVerse === v.v ? " targeted" : "");
      row.id = `v-${v.v}`;

      const grid = document.createElement("div");
      grid.className = "verse-grid";
      grid.innerHTML =
        `<div class="col-de"><span class="vnum">${v.v}</span>${escapeHtml(v.de)}</div>` +
        `<div class="col-en"><span class="vnum">${v.v}</span>${escapeHtml(v.en)}</div>`;
      row.appendChild(grid);

      const tools = document.createElement("div");
      tools.className = "verse-tools";

      let notesBox = null;
      const hasNotesOrXrefs = (v.n && v.n.length) || (v.x && v.x.length);
      if (hasNotesOrXrefs) {
        notesBox = document.createElement("div");
        notesBox.innerHTML = buildNotesBoxHtml(v);
        if (!state.notesInline) notesBox.classList.add("hidden");
      }

      if (v.n && v.n.length) {
        const pill = document.createElement("button");
        pill.type = "button";
        pill.className = "pill pill-note";
        pill.textContent = v.n.length === 1 ? "Note" : `${v.n.length} Notes`;
        pill.addEventListener("mouseenter", () => {
          const enHtml = v.n.map((p) => `<div>${escapeHtml(p[0])}</div>`).join("");
          const deText = v.n.map((p) => p[1]).filter(Boolean).join(" / ");
          showTooltip(pill, `Luther Note · ${meta.english} ${chapter}:${v.v}`, enHtml, deText);
        });
        pill.addEventListener("mouseleave", hideTooltip);
        pill.addEventListener("click", () => notesBox.classList.toggle("hidden"));
        tools.appendChild(pill);
      }

      if (v.x && v.x.length) {
        const xpill = document.createElement("button");
        xpill.type = "button";
        xpill.className = "pill pill-xref";
        xpill.textContent = "Xref";
        xpill.addEventListener("mouseenter", () => {
          showTooltip(xpill, `Cross-reference · ${meta.english} ${chapter}:${v.v}`, escapeHtml(v.x.join("; ")), "");
        });
        xpill.addEventListener("mouseleave", hideTooltip);
        xpill.addEventListener("click", () => notesBox.classList.toggle("hidden"));
        tools.appendChild(xpill);
      }

      const scanA = document.createElement("a");
      scanA.className = "pill pill-scan";
      scanA.href = scanUrl(estLeaf);
      scanA.target = "_blank";
      scanA.rel = "noopener";
      scanA.textContent = `1545 n${estLeaf} ↗`;
      scanA.title = `Open 1545 Hans Lufft scan (${verified ? "verified" : "estimated"} leaf n${estLeaf}) — full JPEG: ${scanImgUrl(estLeaf)}`;
      tools.appendChild(scanA);

      row.appendChild(tools);
      if (notesBox) row.appendChild(notesBox);
      container.appendChild(row);
    });

    updatePrevNextState();

    if (targetVerse) {
      const targetEl = el(`v-${targetVerse}`);
      if (targetEl) requestAnimationFrame(() => targetEl.scrollIntoView({ behavior: "smooth", block: "center" }));
    } else {
      window.scrollTo({ top: 0, behavior: "instant" });
    }
  }

  function adjacentChapter(delta) {
    const meta = state.booksByFolder[state.currentFolder];
    const idx = meta.chapter_numbers.indexOf(state.currentChapter);
    if (idx + delta >= 0 && idx + delta < meta.chapter_numbers.length) {
      return { folder: state.currentFolder, chapter: meta.chapter_numbers[idx + delta] };
    }
    const bIdx = state.orderedFolders.indexOf(state.currentFolder);
    const nextBIdx = bIdx + delta;
    if (nextBIdx < 0 || nextBIdx >= state.orderedFolders.length) return null;
    const nextMeta = state.booksByFolder[state.orderedFolders[nextBIdx]];
    const chList = nextMeta.chapter_numbers;
    return { folder: nextMeta.folder, chapter: delta > 0 ? chList[0] : chList[chList.length - 1] };
  }

  function updatePrevNextState() {
    const prev = adjacentChapter(-1);
    const next = adjacentChapter(1);
    el("prevChBtn").disabled = !prev;
    el("prevChBtnBottom").disabled = !prev;
    el("nextChBtn").disabled = !next;
    el("nextChBtnBottom").disabled = !next;
  }

  function navigate(folder, chapter, verse) {
    const hash = verse ? `#/${folder}/${chapter}/${verse}` : `#/${folder}/${chapter}`;
    if (window.location.hash !== hash) {
      window.location.hash = hash;
    } else {
      handleHash();
    }
  }

  async function handleHash() {
    const raw = (window.location.hash || "#/01_Genesis/1").replace(/^#\/?/, "");
    const parts = raw.split("/");
    let folder = parts[0] && state.booksByFolder[parts[0]] ? parts[0] : "01_Genesis";
    const meta = state.booksByFolder[folder];
    let chapter = parts[1] ? parseInt(parts[1], 10) : meta.chapter_numbers[0];
    if (!meta.chapter_numbers.includes(chapter)) chapter = meta.chapter_numbers[0];
    const verse = parts[2] ? parseInt(parts[2], 10) : null;

    try {
      const bookData = await loadBook(folder);
      renderChapter(bookData, chapter, verse);
    } catch (err) {
      el("versesContainer").innerHTML = `<p class="loading-msg">${escapeHtml(err.message)}</p>`;
    }
  }

  function highlightSnippet(text, needle) {
    const safe = escapeHtml(text);
    const escNeedle = needle.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return safe.replace(new RegExp(escNeedle, "gi"), (m) => `<mark>${m}</mark>`);
  }

  async function runSearch(query) {
    const q = query.trim();
    if (!q) return;

    const ref = parseRef(q);
    if (ref) {
      el("searchResultsPanel").classList.add("hidden");
      navigate(ref.folder, ref.chapter, ref.verse);
      return;
    }

    const token = ++state.searchToken;
    const scope = el("searchScope").value;
    const books = state.manifest.books.filter((b) => scope === "all" || b.section === scope);
    const panel = el("searchResultsPanel");
    const list = el("searchResultsList");
    const title = el("searchResultsTitle");
    const prog = el("searchProgress");
    const bar = el("searchProgressBar");
    const fill = bar.querySelector(".progress-fill");

    panel.classList.remove("hidden");
    bar.classList.remove("hidden");
    list.innerHTML = "";
    title.textContent = `Searching “${q}”…`;
    const needle = q.toLowerCase();
    let hits = 0;
    const MAX_HITS = 100;

    for (let i = 0; i < books.length; i++) {
      if (token !== state.searchToken) return;
      const meta = books[i];
      prog.textContent = `(${i + 1}/${books.length} books · ${hits} matches)`;
      fill.style.width = `${Math.round(((i + 1) / books.length) * 100)}%`;

      const bookData = await loadBook(meta.folder);
      for (const chStr of Object.keys(bookData.chapters)) {
        const ch = parseInt(chStr, 10);
        for (const v of bookData.chapters[chStr].verses) {
          let matchType = null;
          let snippet = "";
          if (v.en.toLowerCase().includes(needle)) {
            matchType = "EN";
            snippet = v.en;
          } else if (v.de.toLowerCase().includes(needle)) {
            matchType = "1545 DE";
            snippet = v.de;
          } else if (v.n && v.n.some((p) => p[0].toLowerCase().includes(needle) || p[1].toLowerCase().includes(needle))) {
            matchType = "Note";
            const found = v.n.find((p) => p[0].toLowerCase().includes(needle) || p[1].toLowerCase().includes(needle));
            snippet = found[0].toLowerCase().includes(needle) ? found[0] : found[1];
          }
          if (matchType) {
            hits++;
            const li = document.createElement("li");
            li.innerHTML =
              `<a class="sr-link" href="#/${meta.folder}/${ch}/${v.v}">` +
              `<span class="sr-ref">${escapeHtml(meta.english)} ${ch}:${v.v}</span>` +
              `<span class="sr-badge">${matchType}</span>` +
              `<span class="sr-text">${highlightSnippet(snippet, q)}</span>` +
              `</a>`;
            li.querySelector("a").addEventListener("click", () => {
              panel.classList.add("hidden");
            });
            list.appendChild(li);
            if (hits >= MAX_HITS) break;
          }
        }
        if (hits >= MAX_HITS) break;
      }
      if (hits >= MAX_HITS) break;
    }

    bar.classList.add("hidden");
    title.textContent = hits >= MAX_HITS ? `First ${MAX_HITS} matches for “${q}”` : `${hits} match${hits === 1 ? "" : "es"} for “${q}”`;
    prog.textContent = "";
    if (hits === 0) {
      list.innerHTML = `<li><span class="sr-text">No matches found in the selected scope.</span></li>`;
    }
  }

  async function init() {
    try {
      const savedTheme = localStorage.getItem("l1545_theme");
      if (savedTheme) applyTheme(savedTheme);
      else applyTheme("light");
      const savedMode = localStorage.getItem("l1545_mode");
      setMode(savedMode || "bilingual");
    } catch (_) {
      applyTheme("light");
      setMode("bilingual");
    }

    const res = await fetch("data/manifest.json");
    state.manifest = await res.json();
    const order = ["Old Testament", "Apocrypha", "New Testament"];
    state.orderedFolders = [];
    for (const sec of order) {
      state.manifest.books.filter((b) => b.section === sec).forEach((b) => {
        state.booksByFolder[b.folder] = b;
        state.orderedFolders.push(b.folder);
      });
    }
    populateBookSelect();

    el("bookSelect").addEventListener("change", (e) => {
      const meta = state.booksByFolder[e.target.value];
      navigate(meta.folder, meta.chapter_numbers[0]);
    });
    el("chapterSelect").addEventListener("change", (e) => {
      navigate(state.currentFolder, parseInt(e.target.value, 10));
    });
    ["prevChBtn", "prevChBtnBottom"].forEach((id) =>
      el(id).addEventListener("click", () => {
        const adj = adjacentChapter(-1);
        if (adj) navigate(adj.folder, adj.chapter);
      })
    );
    ["nextChBtn", "nextChBtnBottom"].forEach((id) =>
      el(id).addEventListener("click", () => {
        const adj = adjacentChapter(1);
        if (adj) navigate(adj.folder, adj.chapter);
      })
    );

    document.querySelectorAll(".mode-btn").forEach((b) => {
      b.addEventListener("click", () => setMode(b.dataset.mode));
    });
    el("notesToggle").addEventListener("change", (e) => {
      state.notesInline = e.target.checked;
      document.querySelectorAll(".inline-notes-box").forEach((box) => {
        box.parentElement.classList.toggle("hidden", !state.notesInline);
      });
    });

    el("themeBtn").addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme") || "light";
      applyTheme(THEMES[(THEMES.indexOf(cur) + 1) % THEMES.length]);
    });

    el("searchBtn").addEventListener("click", () => runSearch(el("searchInput").value));
    el("searchInput").addEventListener("keydown", (e) => {
      if (e.key === "Enter") runSearch(el("searchInput").value);
    });
    el("searchScope").addEventListener("change", () => {
      if (el("searchInput").value.trim()) runSearch(el("searchInput").value);
    });
    el("closeSearchBtn").addEventListener("click", () => {
      state.searchToken++;
      el("searchResultsPanel").classList.add("hidden");
    });

    el("aboutBtn").addEventListener("click", () => el("aboutModal").classList.remove("hidden"));
    el("closeAboutBtn").addEventListener("click", () => el("aboutModal").classList.add("hidden"));
    el("aboutModal").addEventListener("click", (e) => {
      if (e.target === el("aboutModal")) el("aboutModal").classList.add("hidden");
    });

    window.addEventListener("hashchange", handleHash);
    window.addEventListener("scroll", hideTooltip, { passive: true });
    await handleHash();
  }

  init();
})();
