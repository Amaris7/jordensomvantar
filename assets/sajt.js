/* Jorden som väntar – temaknapp (Auto → Ljust → Mörkt), delas av alla sidor. */
(() => {
  const b = document.getElementById("theme-btn");
  if (!b) return;
  const lbl = document.getElementById("theme-lbl");
  let mode = document.documentElement.getAttribute("data-theme") || "auto";
  const set = m => {
    mode = m; b.dataset.mode = m; lbl.textContent = {auto: "Auto", light: "Papper", dark: "Natt"}[m];
    b.setAttribute("aria-label", `${lbl.textContent} – byt färgtema`);
    if (m === "auto") document.documentElement.removeAttribute("data-theme"); else document.documentElement.setAttribute("data-theme", m);
    try { m === "auto" ? localStorage.removeItem("tema") : localStorage.setItem("tema", m) } catch (e) {}
  };
  set(mode);
  b.onclick = () => set({auto: "light", light: "dark", dark: "auto"}[mode]);
})();

/* Menyknapp på smala skärmar: fäller ut alla sidor som en lista. Esc eller ett klick utanför stänger. */
(() => {
  const hdr = document.querySelector("header.site"), b = document.getElementById("menu-btn"), nav = document.getElementById("site-nav");
  if (!hdr || !b || !nav) return;
  hdr.classList.add("har-meny");
  const satt = o => { hdr.classList.toggle("oppen", o); b.setAttribute("aria-expanded", o ? "true" : "false") };
  b.onclick = () => satt(b.getAttribute("aria-expanded") !== "true");
  nav.addEventListener("click", e => { if (e.target.closest("a")) satt(false) });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && hdr.classList.contains("oppen")) { satt(false); b.focus() } });
  document.addEventListener("click", e => { if (!hdr.contains(e.target)) satt(false) });
})();
