export function tablist(list, pick) {
  const tabs = [...list.querySelectorAll("[role=tab]")];
  const choose = (tab) => {
    tabs.forEach((t) => {
      t.setAttribute("aria-selected", String(t === tab));
      t.tabIndex = t === tab ? 0 : -1;
    });
    pick(tab);
  };
  tabs.forEach((tab) => {
    tab.tabIndex = tab.getAttribute("aria-selected") === "true" ? 0 : -1;
    tab.addEventListener("click", () => choose(tab));
  });
  list.addEventListener("keydown", (e) => {
    const move = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!move) return;
    e.preventDefault();
    const next = tabs[(tabs.indexOf(e.target) + move + tabs.length) % tabs.length];
    choose(next);
    next.focus();
  });
}
