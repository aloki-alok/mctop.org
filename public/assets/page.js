import { animate } from "./motion.js";
import { tablist } from "./tabs.js";

export const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
export const q = (s, r = document) => r.querySelector(s);
export const qa = (s, r = document) => [...r.querySelectorAll(s)];

document.documentElement.classList.add("js");

function say(btn, word) {
  const icon = q(".ico-copy", btn);
  if (icon) btn.dataset.said = word;
  else btn.textContent = word;
  btn.classList.add("is-copied");
  clearTimeout(btn.reset);
  btn.reset = setTimeout(() => {
    btn.classList.remove("is-copied");
    if (!icon) btn.textContent = "Copy";
  }, 1600);
}

function copy() {
  const status = q("[data-status]");
  qa("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(btn.dataset.copy);
        say(btn, "Copied");
        status.textContent = "Command copied";
      } catch {
        getSelection().selectAllChildren(q("[data-inst-code]", btn.closest("[data-install]")));
        say(btn, "Selected");
        status.textContent = "The browser blocked copying. The command is selected, so you can copy it with the keyboard.";
      }
    });
  });
}

function installs() {
  qa("[data-install]").forEach((box) => {
    const list = q("[role=tablist]", box);
    if (!list) return;
    const btn = q("[data-copy]", box);
    const code = q("[data-inst-code]", box);
    tablist(list, (tab) => {
      btn.dataset.copy = tab.dataset.cmd;
      code.textContent = tab.dataset.cmd;
      if (!reduce) animate(code, { opacity: [0.3, 1], x: [-4, 0] }, { type: "spring", bounce: 0, duration: 0.3 });
    });
  });
}

copy();
installs();
