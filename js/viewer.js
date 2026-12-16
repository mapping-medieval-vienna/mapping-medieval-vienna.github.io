/* Mapping Medieval Vienna – edition viewer (v4, Adressen wie /KB-E/013-3) */

const IIIF_BASE = "https://img.typed.fu-berlin.de/iiif/2/";
const TEI_NS = "http://www.tei-c.org/ns/1.0";

const BOOK_TITLES = {
  "KB-E": "Kaufbuch E", "KB-E2": "Kaufbuch E2", "GB-C": "Gewerbuch C",
  "KB-E2_GB-C": "Kaufbuch E2 / Gewerbuch C", "GB-D": "Gewerbuch D", "GB-E": "Gewerbuch E",
};
const PAD = { "KB-E": 3, "KB-E2": 3, "GB-C": 3, "GB-D": 4, "GB-E": 4 };
const KB_E2_OFFSET = 506;

// Seite und Eintrag, mit denen diese Datei aufgerufen wurde (vom Build-Skript eingesetzt)
const MMV = window.MMV || {};
let edition = MMV.edition;

let viewer = null;
let pages = [];
let currentPageIdx = -1;
let xmlDoc = null;
let houseIds = null;      // Set der Haus-IDs mit Biografie
let addressStyle = "canonical";   // "bound": KB-E2 nach Scan (/KB-E2/021), "kbe": KB-E2 als KB-E (/KB-E/527)

/* ── Adressen ── */
function pad(book, n) { return String(parseInt(n, 10)).padStart(PAD[book], "0"); }

// [Buch, Seitenlabel] für pb/@n eines Bandes, in der gewählten Zählweise
function pageRef(n, style = addressStyle) {
  n = parseInt(n, 10);
  if (edition === "KB-E2_GB-C") {
    if (n >= 3 && n <= 80) {
      if (style === "bound") return ["KB-E2", pad("KB-E2", n)];
      if (style === "kbe")   return ["KB-E", pad("KB-E", n + KB_E2_OFFSET)];
      return ["KB-E2", pad("KB-E2", n + KB_E2_OFFSET)];
    }
    return ["GB-C", pad("GB-C", n)];
  }
  return [edition, pad(edition, n)];
}
function pagePath(page, style) { const [b, l] = pageRef(page.n, style); return "/" + b + "/" + l; }

function entryBook(entryN) {
  if (edition !== "KB-E2_GB-C") return edition;
  return parseInt(entryN, 10) >= 509 ? "KB-E2" : "GB-C";
}
// Adresse eines Eintrags; KB-E2 in der Zählung, mit der man gekommen ist (527-1, 021-1 oder KB-E/527-1)
function entryPath(entryN) {
  const book = entryBook(entryN);
  if (book !== "KB-E2") return "/" + book + "/" + entryN;
  const [p, k] = entryN.split("-");
  const [b, l] = pageRef(parseInt(p, 10) - KB_E2_OFFSET);
  return "/" + b + "/" + l + "-" + k;
}

// Pfad /Buch/Seite[-Nr] -> {n, entry} im aktuellen Band
function parsePath(pathname) {
  const m = decodeURIComponent(pathname).match(/^\/(KB-E2|KB-E|GB-[CDE])\/(\d+)(?:-(\d+))?$/);
  if (!m) return null;
  const book = m[1];
  let p = parseInt(m[2], 10);
  let n = p;
  if ((book === "KB-E2" && p >= 509) || (book === "KB-E" && p > 508)) n = p - KB_E2_OFFSET;
  const entryP = (book === "KB-E2" && p <= 80) ? p + KB_E2_OFFSET : p;
  const entry = m[3] ? pad(book, entryP) + "-" + m[3] : null;
  return { n, entry };
}

function styleFromPath(pathname) {
  const m = pathname.match(/^\/(KB-E2|KB-E)\/(\d+)/);
  if (!m || edition !== "KB-E2_GB-C") return "canonical";
  const p = parseInt(m[2], 10);
  if (m[1] === "KB-E2" && p <= 80) return "bound";
  if (m[1] === "KB-E") return "kbe";
  return "canonical";
}

/* ── Toggle form/line mode ── */
function setFormMode(isForm) {
  const toggleBtn = document.getElementById("toggle-form");
  const labelLine = document.getElementById("toggle-label-line");
  const labelForm = document.getElementById("toggle-label-form");
  toggleBtn.setAttribute("aria-checked", isForm ? "true" : "false");
  labelLine.classList.toggle("active", !isForm);
  labelForm.classList.toggle("active", isForm);
  const params = new URLSearchParams(location.search);
  if (isForm) params.set("ansicht", "formular"); else params.delete("ansicht");
  const qs = params.toString();
  history.replaceState(history.state, "", location.pathname + (qs ? "?" + qs : "") + location.hash);
  if (currentPageIdx >= 0) renderTranscript(currentPageIdx);
}

/* ── Bootstrap ── */
document.addEventListener("DOMContentLoaded", () => {
  initOSD();
  if (!edition) { showStatus("Keine Edition angegeben."); return; }
  addressStyle = styleFromPath(location.pathname);

  const toggleBtn = document.getElementById("toggle-form");
  const labelLine = document.getElementById("toggle-label-line");
  const labelForm = document.getElementById("toggle-label-form");

  const ansicht = new URLSearchParams(location.search).get("ansicht");
  toggleBtn.setAttribute("aria-checked", ansicht === "formular" ? "true" : "false");
  labelLine.classList.toggle("active", ansicht !== "formular");
  labelForm.classList.toggle("active", ansicht === "formular");

  toggleBtn.addEventListener("click", () => {
    setFormMode(toggleBtn.getAttribute("aria-checked") !== "true");
  });
  labelLine.addEventListener("click", () => setFormMode(false));
  labelForm.addEventListener("click", () => setFormMode(true));
  labelLine.style.cursor = "pointer";
  labelForm.style.cursor = "pointer";

  document.getElementById("btn-prev").addEventListener("click", () => showPage(currentPageIdx - 1));
  document.getElementById("btn-next").addEventListener("click", () => showPage(currentPageIdx + 1));

  // Browser zurück/vor
  window.addEventListener("popstate", () => {
    const target = parsePath(location.pathname);
    if (!target) return;
    const idx = pages.findIndex(p => parseInt(p.n, 10) === target.n);
    if (idx >= 0) {
      showPage(idx, false);
      if (target.entry) requestAnimationFrame(() => highlightEntry(target.entry));
    }
  });

  loadEdition("/data/" + edition + ".xml", MMV.n, MMV.entry);
});

/* ── Load & parse TEI ── */
function loadEdition(url, startN, targetEntry) {
  showStatus("Lade Edition…");
  const houses = fetch("/data/haeuser.json").then(r => r.ok ? r.json() : []).catch(() => []);
  const tei = fetch(url).then(r => {
    if (!r.ok) throw new Error("HTTP " + r.status + " beim Laden von " + url);
    return r.text();
  });
  Promise.all([tei, houses])
    .then(([text, ids]) => {
      houseIds = new Set(ids);
      const parser = new DOMParser();
      xmlDoc = parser.parseFromString(text, "application/xml");
      const err = xmlDoc.querySelector("parsererror");
      if (err) throw new Error("XML-Fehler: " + err.textContent.slice(0, 200));
      buildPageIndex();
      renderNav();
      let idx = pages.findIndex(p => parseInt(p.n, 10) === parseInt(startN, 10));
      if (idx < 0) idx = 0;
      showPage(idx, false, true);   // Titel der aufgerufenen Seite (ggf. Eintrag) behalten
      if (targetEntry) requestAnimationFrame(() => highlightEntry(targetEntry));
    })
    .catch(e => showStatus("Fehler: " + e.message));
}

/* ── Briefly highlight a specific entry div ── */
function highlightEntry(entryN) {
  const entryEl = document.querySelector(`#transcript-pane .entry[data-entry="${entryN}"]:not(.entry-continuation)`);
  if (entryEl) {
    entryEl.scrollIntoView({ block: "start", behavior: "smooth" });
    entryEl.classList.add("entry-highlight");
    setTimeout(() => entryEl.classList.remove("entry-highlight"), 2000);
  }
}


/* ── Build page index via document-order traversal ── */
function buildPageIndex() {
  pages = [];
  let currentPage = null;
  let pendingHeading = null;  // section heading waiting to be attached to the next entry

  function newPage(pbNode) {
    currentPage = {
      n:             pbNode.getAttribute("n"),
      facs:          pbNode.getAttribute("facs"),
      entries:       [],   // entry divs that begin on this page
      continuations: [],   // {entry, parts, startIdx} – Teile von früher begonnenen Einträgen
      headings:      [],
    };
    pages.push(currentPage);
  }

  function walkEntry(entryNode) {
    const startPage = currentPage;
    const startIdx = pages.length - 1;
    let pendingParts = [];
    const entryHeading = pendingHeading;
    pendingHeading = null;

    for (const child of entryNode.childNodes) {
      if (child.nodeType !== 1) continue;
      const local = child.localName;

      if (local === "pb") {
        if (pendingParts.length > 0) {
          if (currentPage === startPage) {
            startPage.entries.push({ entry: entryNode, parts: pendingParts, heading: entryHeading });
          } else {
            currentPage.continuations.push({ entry: entryNode, parts: pendingParts, startIdx });
          }
          pendingParts = [];
        }
        newPage(child);
      } else if (local === "p" || local === "note" || local === "fw") {
        pendingParts.push(child);
      }
    }

    if (pendingParts.length > 0) {
      if (currentPage === startPage) {
        startPage.entries.push({ entry: entryNode, parts: pendingParts, whole: true, heading: entryHeading });
      } else {
        currentPage.continuations.push({ entry: entryNode, parts: pendingParts, startIdx });
      }
    }
  }

  function walk(node) {
    if (node.nodeType !== 1) return;
    const local = node.localName;
    if (local === "pb") {
      newPage(node);
    } else if (local === "div" && node.getAttribute("type") === "entry") {
      if (currentPage) walkEntry(node);
      return;
    } else if (local === "div" && (node.getAttribute("type") === "section-alphabetical" || node.getAttribute("type") === "section-temporal")) {
      const head = Array.from(node.children).find(c => c.localName === "head");
      if (head) pendingHeading = head;
    } else if (local === "head" && node.getAttribute("type") === "heading-main") {
      if (currentPage) currentPage.headings.push(node);
      return;
    }
    for (const child of node.children) walk(child);
  }

  const body = xmlDoc.getElementsByTagNameNS(TEI_NS, "body")[0]
             || xmlDoc.getElementsByTagName("body")[0];
  if (!body) throw new Error("Kein <body> gefunden");
  walk(body);
}

/* ── Navigation ── */
function renderNav() {
  const nav = document.getElementById("page-nav");
  nav.innerHTML = '<h3>Seiten</h3>';
  let lastBook = null;
  pages.forEach((p, i) => {
    const [book, label] = pageRef(p.n);
    if (edition === "KB-E2_GB-C" && book !== lastBook) {
      const sep = document.createElement("a");
      sep.className = "page-nav-book";
      sep.href = "/" + book;
      sep.textContent = book;
      sep.title = "Übersicht " + BOOK_TITLES[book];
      nav.appendChild(sep);
      lastBook = book;
    }
    const a = document.createElement("a");
    a.className = "page-link";
    a.href = "/" + book + "/" + label;
    a.textContent = label;
    if (p.entries.length === 0 && p.continuations.length === 0) a.style.opacity = "0.4";
    a.title = p.entries.length + " Einträge" + (p.continuations.length ? " (+ Fortsetzung)" : "");
    a.onclick = (ev) => {
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button !== 0) return;  // neuer Tab o. ä.
      ev.preventDefault();
      showPage(i);
    };
    nav.appendChild(a);
  });
}

function showPage(idx, pushHistory = true, keepTitle = false) {
  if (idx < 0 || idx >= pages.length) return;
  currentPageIdx = idx;
  const page = pages[idx];
  const [book, label] = pageRef(page.n);

  if (pushHistory) {
    history.pushState({ idx }, "", "/" + book + "/" + label + location.search);
  }
  if (!keepTitle) document.title = book + " " + label + " – " + BOOK_TITLES[book] + " – Mapping Medieval Vienna";
  const edTitle = document.getElementById("edition-title");
  edTitle.textContent = BOOK_TITLES[book];
  edTitle.href = "/" + book;
  const pageCite = document.getElementById("page-cite");
  if (pageCite) {
    pageCite.href = "/" + book + "/" + label;
    pageCite.querySelector(".page-cite-label").textContent = book + " " + label;
  }

  // Update nav highlight
  document.querySelectorAll(".page-link").forEach((el, i) => el.classList.toggle("active", i === idx));
  const active = document.querySelector(".page-link.active");
  if (active) active.scrollIntoView({ block: "nearest" });

  // Update prev/next button state
  document.getElementById("btn-prev").disabled = idx === 0;
  document.getElementById("btn-next").disabled = idx === pages.length - 1;

  renderTranscript(idx);
  loadFacsimile(idx);
}

/* ── Render transcript ── */
function renderTranscript(idx) {
  const formMode = document.getElementById("toggle-form").getAttribute("aria-checked") === "true";
  const pane = document.getElementById("transcript-pane");
  const controls = document.getElementById("pane-controls");
  const page = pages[idx];

  pane.innerHTML = "";
  pane.classList.toggle("mode-line", !formMode);
  pane.classList.toggle("mode-form", formMode);
  pane.appendChild(controls);

  // Render headings (always, including on pages without entries)
  for (const head of (page.headings || [])) {
    pane.appendChild(teiToHtml(head));
  }

  const hasContent = page.entries.length > 0 || page.continuations.length > 0;
  if (!hasContent) {
    const msg = document.createElement("p");
    msg.style.cssText = "color:var(--col-muted);font-family:var(--font-ui);font-size:13px;margin-top:1rem;";
    msg.textContent = "Keine Einträge auf dieser Seite.";
    pane.appendChild(msg);
    return;
  }

  // Zeilengetreu: zuerst Fortsetzungen, dann die hier beginnenden Einträge.
  // Formularansicht: Fortsetzungen nur als Hinweis, denn das Formular steht vollständig auf der Anfangsseite.
  for (const cont of page.continuations) {
    if (!formMode) {
      pane.appendChild(renderEntryParts(cont.entry, cont.parts, /* isContinuation */ true));
    } else {
      pane.appendChild(continuationNote(cont));
    }
  }

  for (const item of page.entries) {
    // Render a section heading (section-temporal / section-alphabetical) that
    // immediately precedes this entry in document order.
    if (item.heading) {
      pane.appendChild(teiToHtml(item.heading));
    }

    const wrapper = document.createElement("div");
    wrapper.className = "entry";
    const entryNode = item.entry;
    wrapper.dataset.entry = entryNode.getAttribute("n") || "";
    wrapper.appendChild(buildEntryHead(entryNode, false));

    for (const note of Array.from(entryNode.children).filter(c => c.localName === "note" && c.getAttribute("type") === "kommentar")) {
      const commentDiv = document.createElement("div");
      commentDiv.className = "entry-comment";
      commentDiv.textContent = note.textContent.trim();
      wrapper.appendChild(commentDiv);
    }

    if (formMode) {
      const ab = findChild(entryNode, "ab", "formular");
      if (ab) {
        const rendered = teiToHtml(ab);
        linkifyHausIds(rendered);
        wrapper.appendChild(rendered);
      }
    } else {
      for (const part of item.parts) {
        wrapper.appendChild(teiToHtml(part));
      }
    }

    pane.appendChild(wrapper);
  }

  // Hover highlighting
  if (formMode) {
    initSlotHover(pane);
  } else {
    wrapFormLines(pane);
  }
}

/* ── Hinweis in der Formularansicht: Eintrag hat auf einer früheren Seite begonnen ── */
function continuationNote(cont) {
  const n = cont.entry.getAttribute("n") || "";
  const startPage = pages[cont.startIdx];
  const [book, label] = pageRef(startPage.n);
  const div = document.createElement("div");
  div.className = "entry entry-continuation";
  div.dataset.entry = n;
  div.innerHTML = '<div class="entry-head"></div><p class="continuation-note"></p>';
  div.querySelector(".entry-head").textContent = n + " (Forts.)";
  const p = div.querySelector(".continuation-note");
  p.append("Fortsetzung des Eintrags " + n + ". In der Formularansicht steht er vollständig auf ");
  const a = document.createElement("a");
  a.href = "/" + book + "/" + label;
  a.textContent = "Seite " + label;
  a.onclick = (ev) => { ev.preventDefault(); showPage(cont.startIdx); requestAnimationFrame(() => highlightEntry(n)); };
  p.append(a, ".");
  return div;
}

/* ── Render a continuation (p[@part M|F] nodes of an entry begun earlier) ── */
function renderEntryParts(entryNode, parts, isContinuation) {
  const wrapper = document.createElement("div");
  wrapper.className = "entry" + (isContinuation ? " entry-continuation" : "");
  wrapper.dataset.entry = entryNode.getAttribute("n") || "";

  wrapper.appendChild(buildEntryHead(entryNode, isContinuation));

  for (const part of parts) {
    wrapper.appendChild(teiToHtml(part));
  }
  return wrapper;
}

/* ── TEI → HTML ── */
function teiToHtml(node, inFormularAb) {
  // inFormularAb: true when direct parent is <ab type="formular"> or a <seg> inside one
  if (node.nodeType === 3) return document.createTextNode(node.textContent);
  if (node.nodeType !== 1) return document.createDocumentFragment();

  const tag = node.localName;

  if (tag === "lb") {
    if (inFormularAb) {
      // lb between slots in formular → visible gap
      const spacer = document.createElement("div");
      spacer.className = "tei-leerzeile";
      return spacer;
    }
    return document.createElement("br");
  }
  if (tag === "pb") return document.createDocumentFragment();

  const tagMap = {
    ab: "div", p: "div", seg: "span", rs: "span",
    date: "span", measure: "span", del: "del", add: "ins",
    fw: "div", head: "div", div: "div", note: "span", hi: "span",
  };
  const el = document.createElement(tagMap[tag] || "span");

  const type = node.getAttribute("type");
  if (type) el.dataset.teiType = type;
  const classes = ["tei-" + tag];
  if (type) classes.push("tei-" + tag + "-" + type);
  if (tag === "rs" && type) classes.push("tei-rs-" + type);
  el.className = classes.join(" ");

  // Is this node the formular ab itself, or a seg directly inside one?
  const isFormularAb = tag === "ab" && type === "formular";
  const isSegInFormular = tag === "seg" && inFormularAb;
  const childInFormular = isFormularAb || isSegInFormular;

  if (childInFormular) {
    // Group each slot (rs/measure/date) together with its preceding annotation tokens
    // into a <div class="tei-slot"> block for correct border and indentation.
    let pendingAnnotation = null; // span holding annotation text before the next slot

    const flushSlot = (slotNode) => {
      const wrapper = document.createElement("div");
      wrapper.className = "tei-slot";
      if (pendingAnnotation) {
        wrapper.appendChild(pendingAnnotation);
        pendingAnnotation = null;
      }
      if (slotNode) wrapper.appendChild(teiToHtml(slotNode, false));
      el.appendChild(wrapper);
    };

    for (const child of node.childNodes) {
      if (child.nodeType === 3) {
        // Text node: annotation token(s) before the next slot
        if (child.textContent.trim()) {
          if (!pendingAnnotation) {
            pendingAnnotation = document.createElement("span");
            pendingAnnotation.className = "tei-annotation";
          }
          pendingAnnotation.appendChild(document.createTextNode(child.textContent));
        }
      } else {
        const cLocal = child.localName;
        if (cLocal === "rs" || cLocal === "measure" || cLocal === "date") {
          flushSlot(child);
        } else {
          // lb → leerzeile, or other elements
          if (pendingAnnotation) { el.appendChild(pendingAnnotation); pendingAnnotation = null; }
          const converted = teiToHtml(child, false);
          if (converted) el.appendChild(converted);
        }
      }
    }
    // Flush any trailing annotation without a slot
    if (pendingAnnotation) el.appendChild(pendingAnnotation);
  } else {
    for (const child of node.childNodes) {
      const converted = teiToHtml(child, false);
      if (converted) el.appendChild(converted);
    }
  }

  // Annotation tooltip for rs/date/measure in line-accurate view —
  // inserted after children so el.firstChild is the first real content node
  if (!inFormularAb && (tag === "rs" || tag === "date" || tag === "measure")) {
    const parts = [];
    if (type) parts.push(type);
    const ref = node.getAttribute("ref");
    if (ref) parts.push(ref.replace(/#/g, "").replace(/\s+/g, ", "));
    const commodity = node.getAttribute("commodity");
    if (commodity) parts.push(commodity);
    const when = node.getAttribute("when");
    if (when) parts.push(when);
    if (parts.length > 0) {
      const tip = document.createElement("span");
      tip.className = "annotation-tip";
      tip.textContent = parts.join(" · ");
      el.insertBefore(tip, el.firstChild);
    }
  }

  return el;
}


/* ── Wrap form-line sections within rs elements (line-accurate view) ──
   Splits the children of each tei-rs-* span at newlines in text nodes into
   <span class="form-line"> wrappers for alternating-colour highlighting.
   <lb facs="..."/> elements that fall within a line stay inside their span. ── */
function wrapFormLines(pane) {
  const selector = "span.tei-rs, span[class*='tei-rs-'], span.tei-date, span.tei-measure";
  for (const rs of pane.querySelectorAll(selector)) {

    // Flatten top-level children into sections split at \n in text nodes.
    // Skip the annotation-tip span — it will be re-attached after wrapping.
    const tipNode = rs.querySelector(":scope > .annotation-tip");
    const sections = [[]];

    for (const child of Array.from(rs.childNodes)) {
      if (child === tipNode) continue; // handled separately
      if (child.nodeType === 3) {
        // Text node: split at newlines
        const parts = child.textContent.split("\n");
        for (let i = 0; i < parts.length; i++) {
          if (i > 0) sections.push([]); // newline → new section
          if (parts[i]) sections[sections.length - 1].push(
            document.createTextNode(parts[i])
          );
        }
      } else {
        sections[sections.length - 1].push(child);
      }
    }

    // Only wrap if there are multiple non-empty sections
    const nonEmpty = sections.filter(s => s.length > 0);
    if (nonEmpty.length < 2) continue;

    rs.innerHTML = "";
    // Re-attach the tooltip first so it stays at the top
    if (tipNode) rs.appendChild(tipNode);
    for (let i = 0; i < nonEmpty.length; i++) {
      const span = document.createElement("span");
      span.className = "form-line form-line-" + (i % 2 === 0 ? "even" : "odd");
      for (const node of nonEmpty[i]) span.appendChild(node);
      rs.appendChild(span);
    }
  }
}

/* ── Form-line hover: js-managed to avoid inline span gap issues ── */

function initSlotHover(pane) {
  for (const slot of pane.querySelectorAll(".tei-slot")) {
    let leaveTimer = null;
    slot.addEventListener("mouseenter", () => {
      if (leaveTimer) { clearTimeout(leaveTimer); leaveTimer = null; }
      slot.classList.add("slot-active");
    });
    slot.addEventListener("mouseleave", () => {
      leaveTimer = setTimeout(() => slot.classList.remove("slot-active"), 150);
    });
  }
}

/* ── Linkify house IDs (DB####[a-z]*) in rendered formular HTML ── */
function linkifyHausIds(el) {
  const idRe = /\bDB\d{4}[a-z]*/g;
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  const toReplace = [];
  let node;
  while ((node = walker.nextNode())) {
    if (idRe.test(node.textContent)) toReplace.push(node);
    idRe.lastIndex = 0;
  }
  for (const textNode of toReplace) {
    const frag = document.createDocumentFragment();
    const text = textNode.textContent;
    let last = 0, m;
    idRe.lastIndex = 0;
    while ((m = idRe.exec(text)) !== null) {
      if (m.index > last) frag.appendChild(document.createTextNode(text.slice(last, m.index)));
      const baseId = m[0].replace(/[a-z]+$/, '');
      if (houseIds && !houseIds.has(baseId)) {
        const span = document.createElement("span");
        span.className = "obj-id";
        span.textContent = m[0];
        frag.appendChild(span);
      } else {
        const a = document.createElement("a");
        a.className = "obj-id-link";
        a.href = `/haeuser/${baseId}`;
        a.textContent = m[0];
        frag.appendChild(a);
      }
      last = m.index + m[0].length;
    }
    if (last < text.length) frag.appendChild(document.createTextNode(text.slice(last)));
    textNode.parentNode.replaceChild(frag, textNode);
  }
}

/* ── Build entry-head div with ID label and house-ID links ── */
function buildEntryHead(entryNode, isContinuation) {
  const id = entryNode.getAttribute("n") || entryNode.getAttributeNS("http://www.w3.org/XML/1998/namespace", "id");
  const label = document.createElement("div");
  label.className = "entry-head";

  // Die ID ist zugleich der Zitierlink des Eintrags: Klick kopiert ihn (js/cite.js)
  const idLink = document.createElement("a");
  idLink.className = "entry-id cite-link";
  idLink.href = entryPath(id);
  idLink.title = "Zitierlink dieses Eintrags kopieren";
  idLink.textContent = id + (isContinuation ? " (Forts.)" : "");
  label.appendChild(idLink);

  // Mini-toggle to switch view mode, then scroll this entry into view
  const mini = document.createElement("button");
  mini.className = "entry-toggle";
  mini.title = "Ansicht wechseln";
  mini.innerHTML = '<span class="entry-toggle-thumb"></span>';
  mini.addEventListener("click", () => {
    const isForm = document.getElementById("toggle-form").getAttribute("aria-checked") === "true";
    setFormMode(!isForm);
    requestAnimationFrame(() => {
      const entryEl = document.querySelector(`#transcript-pane .entry[data-entry="${id}"]`);
      if (entryEl) entryEl.scrollIntoView({ block: "start", behavior: "instant" });
    });
  });
  label.appendChild(mini);

  // Haus-IDs (DB####[a-z]*) aus dem Formular – nur zeilengetreu;
  // in der Formularansicht stehen sie verlinkt im Text (linkifyHausIds).
  const formMode = document.getElementById("toggle-form").getAttribute("aria-checked") === "true";
  if (!formMode) {
    const ab = findChild(entryNode, "ab", "formular");
    if (ab) {
      const abText = ab.textContent;
      const idRe = /DB\d{4}[a-z]*/g;
      const seen = new Set();
      let m;
      while ((m = idRe.exec(abText)) !== null) {
        const fullId = m[0];
        const baseId = fullId.replace(/[a-z]+$/, '');
        if (seen.has(baseId)) continue;
        seen.add(baseId);
        if (houseIds && !houseIds.has(baseId)) continue;
        const a = document.createElement("a");
        a.className = "obj-id-link";
        a.href = `/haeuser/${baseId}`;
        a.textContent = fullId;
        label.appendChild(a);
      }
    }
  }

  return label;
}

/* ── Helpers ── */
function findChild(parent, localName, typeAttr) {
  for (const child of parent.children) {
    if (child.localName === localName &&
        (!typeAttr || child.getAttribute("type") === typeAttr)) return child;
  }
  return null;
}
function findAllByLocalName(parent, localName) {
  return Array.from(parent.children).filter(c => c.localName === localName);
}

/* ── Facsimile / IIIF ── */
function loadFacsimile(idx) {
  const facs = pages[idx].facs;
  if (!facs || !viewer) return;
  const [book, label] = pageRef(pages[idx].n);
  document.getElementById("facs-label").textContent = "Faksimile – " + book + " " + label;

  const infoUrl = IIIF_BASE + facs + "/info.json";
  viewer.open(infoUrl);
}

/* ── OpenSeadragon ── */
function initOSD() {
  viewer = OpenSeadragon({
    id:                    "openseadragon",
    prefixUrl:             "/lib/openseadragon-images/",
    showNavigationControl: true,
    visibilityRatio:       0.8,
    minZoomLevel:          0.3,
    defaultZoomLevel:      0,
    showNavigator:         false,
    navigatorPosition:     "BOTTOM_RIGHT",
    gestureSettingsMouse:  { scrollToZoom: true },
  });
}

/* ── Status ── */
function showStatus(msg) {
  document.getElementById("page-nav").innerHTML =
    '<div style="padding:1rem;font-family:var(--font-ui);font-size:13px;color:var(--col-muted);">' + msg + '</div>';
}
