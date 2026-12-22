import { animate } from "./motion.js";

export const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
export const q = (s, r = document) => r.querySelector(s);
export const qa = (s, r = document) => [...r.querySelectorAll(s)];

document.documentElement.classList.add("js");

function copy() {
  const status = q("[data-status]");
  qa("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await navigator.clipboard.writeText(btn.dataset.copy);
      btn.classList.add("is-copied");
      status.textContent = btn.dataset.copied || "Install command copied";
      setTimeout(() => btn.classList.remove("is-copied"), 1600);
    });
  });
}

function installs() {
  qa("[data-install]").forEach((box) => {
    const tabs = qa("[data-cmd]", box);
    const btn = q("[data-copy]", box);
    const code = q("[data-inst-code]", box);
    tabs.forEach((tab) => {
      tab.addEventListener("click", () => {
        tabs.forEach((t) => t.setAttribute("aria-selected", String(t === tab)));
        btn.dataset.copy = tab.dataset.cmd;
        code.textContent = tab.dataset.cmd;
        if (!reduce) animate(code, { opacity: [0.3, 1], x: [-4, 0] }, { type: "spring", bounce: 0, duration: 0.3 });
      });
    });
  });
}

copy();
installs();
