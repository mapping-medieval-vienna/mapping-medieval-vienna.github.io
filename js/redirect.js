/* Mapping Medieval Vienna – Weiterleitung alter Adressen
   viewer.html?e=KB-E#13           -> /KB-E/013
   viewer.html?e=KB-E2_GB-C#3      -> /KB-E2/509
   viewer.html?entry=GB-E-0015-2   -> /GB-E/0015-2
   info.html?p=edition/ueber-die-edition -> /edition
   info.html?p=daten/haeuser/biografien/DB0070 -> /haeuser/DB0070
   search.html?person=enntl        -> /suche?person=enntl
   Dieselbe Logik steht für die Links in den Markdown-Seiten in build/build.py. */
(function () {
  const PAD = { "KB-E": 3, "KB-E2": 3, "GB-C": 3, "GB-D": 4, "GB-E": 4 };
  const EDITIONS = ["KB-E", "KB-E2_GB-C", "GB-D", "GB-E"];
  const pad = (b, n) => String(parseInt(n, 10)).padStart(PAD[b], "0");

  function pageRef(ed, n) {
    n = parseInt(n, 10);
    if (ed === "KB-E2_GB-C") {
      if (n >= 3 && n <= 80) return ["KB-E2", pad("KB-E2", n + 506)];
      return ["GB-C", pad("GB-C", n)];
    }
    return [ed, pad(ed, n)];
  }

  const file = location.pathname.split("/").pop();
  const q = new URLSearchParams(location.search);
  let target = "/";

  if (file === "viewer.html") {
    const suffix = q.get("ansicht") === "formular" ? "?ansicht=formular" : "";
    const entry = q.get("entry") || "";
    const m = entry.match(/^(KB-E2|KB-E|GB-[CDE])-(\d+)-(\d+)$/);
    if (m) {
      let book = m[1];
      if (book === "KB-E" && parseInt(m[2], 10) > 508) book = "KB-E2";
      target = "/" + book + "/" + pad(book, m[2]) + "-" + m[3] + suffix;
    } else {
      const ed = q.get("e");
      if (EDITIONS.includes(ed)) {
        const n = decodeURIComponent(location.hash.slice(1)).match(/^\d+/);
        if (n) {
          const [book, label] = pageRef(ed, n[0]);
          target = "/" + book + "/" + label + suffix;
        } else {
          target = "/" + ed;
        }
      }
    }
  } else if (file === "info.html") {
    const p = q.get("p") || "projekt/index";
    const m = p.match(/^daten\/haeuser\/biografien\/(DB\d{4})[a-z]*$/);
    if (m) target = "/haeuser/" + m[1];
    else target = "/" + ((window.MMV_INFO || {})[p] || p) + location.hash;
  } else if (file === "search.html") {
    target = "/suche" + location.search;
  }
  location.replace(target);
})();
