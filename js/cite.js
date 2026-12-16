/* Zitierlinks: ein Klick kopiert die dauerhafte Adresse in die Zwischenablage.
   Links mit der Klasse "cite-link" oder dem Attribut data-cite werden so behandelt;
   mit Strg/Cmd/Umschalt oder der mittleren Maustaste öffnet sich der Link wie gewohnt. */
(function () {
  const SITE = "https://mapping-medieval-vienna.github.io";

  function toast(html) {
    let t = document.getElementById("cite-toast");
    if (!t) {
      t = document.createElement("div");
      t.id = "cite-toast";
      t.setAttribute("role", "status");
      t.setAttribute("aria-live", "polite");
      document.body.appendChild(t);
    }
    t.innerHTML = html;
    t.classList.add("visible");
    clearTimeout(t._timer);
    t._timer = setTimeout(() => t.classList.remove("visible"), 4000);
  }

  function esc(s) {
    return s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  }

  function fallbackCopy(text) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    ta.remove();
    return ok;
  }

  function copyCitation(path) {
    const url = SITE + path;
    const done = () => toast("Zitierlink kopiert:<br><span class=\"cite-url\">" + esc(url) + "</span>");
    const failed = () => toast("Zitierlink (bitte selbst kopieren):<br><span class=\"cite-url\">" + esc(url) + "</span>");
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(url).then(done, () => (fallbackCopy(url) ? done() : failed()));
    } else {
      fallbackCopy(url) ? done() : failed();
    }
  }

  document.addEventListener("click", ev => {
    const a = ev.target.closest("a.cite-link, a[data-cite]");
    if (!a || ev.button !== 0 || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey) return;
    ev.preventDefault();
    copyCitation(new URL(a.href, location.href).pathname);
  });

  window.MMVCite = { copy: copyCitation };
})();
