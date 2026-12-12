import { animate, inView, scroll, stagger } from "./motion.js";

export const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
export const q = (s, r = document) => r.querySelector(s);
export const qa = (s, r = document) => [...r.querySelectorAll(s)];
const soft = { type: "spring", bounce: 0, duration: 0.6 };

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

function reveals() {
  const later = qa(".reveal").filter((el) => el.getBoundingClientRect().top > innerHeight);
  later.forEach((el) => { el.style.opacity = "0"; });
  inView(later, (el) => {
    animate(el, { opacity: [0, 1], y: [18, 0] }, { ...soft, duration: 0.8 });
  }, { amount: 0.4 });
}

function marks() {
  qa(".wm").forEach((mark) => {
    const dots = qa(".d", mark);
    dots.forEach((d) => { d.style.opacity = "0"; });
    inView(mark, () => {
      animate(dots, { opacity: [0, 1], scale: [0.3, 1] }, { type: "spring", bounce: 0.25, duration: 0.45, delay: (i) => 0.15 + Number(dots[i].dataset.c) * 0.035 });
    });
  });
}

function grids() {
  [".cl-list li", ".heat [role=cell]"].forEach((sel) => {
    const items = qa(sel);
    if (!items.length) return;
    items.forEach((el) => { el.style.opacity = "0"; });
    inView(items[0].closest("ul, .heat"), () => {
      animate(items, { opacity: [0, 1], y: [8, 0] }, { type: "spring", bounce: 0, duration: 0.5, delay: stagger(0.035) });
    }, { amount: 0.3 });
  });
}

function footGlow() {
  const svg = q(".foot-mark .wm");
  const dots = qa(".u", svg).map((el) => ({ el, x: Number(el.getAttribute("cx")), y: Number(el.getAttribute("cy")), t: 0 }));
  let frame = 0;
  let at = null;
  const light = () => {
    frame = 0;
    const p = new DOMPoint(at.clientX, at.clientY).matrixTransform(svg.getScreenCTM().inverse());
    dots.forEach((d) => {
      if (Math.hypot(d.x - p.x, d.y - p.y) > 15) return;
      d.el.classList.add("hot");
      clearTimeout(d.t);
      d.t = setTimeout(() => d.el.classList.remove("hot"), 80);
    });
  };
  svg.addEventListener("pointermove", (e) => {
    at = e;
    if (!frame) frame = requestAnimationFrame(light);
  });
}

function drift() {
  qa(".drift > .frame-art, .close-art").forEach((img) => {
    scroll(animate(img, { y: ["-4%", "4%"], scale: [1.1, 1.1] }, { ease: "linear" }), { target: img.parentElement, offset: ["start end", "end start"] });
  });
}

copy();
installs();
footGlow();

if (!reduce) {
  reveals();
  marks();
  grids();
  drift();
}
