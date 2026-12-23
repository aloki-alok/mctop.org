import { h } from "./dom.js";
import { FILES } from "./logo-files.js";

const safe = (src) => typeof src === "string" && /^(https:\/\/|data:image\/)/.test(src);

function letter(name, size) {
  const box = h("span", { class: "logo is-letter", "aria-hidden": "true" }, (name.match(/[\p{L}\p{N}]/u)?.[0] ?? "?").toUpperCase());
  box.style.setProperty("--size", `${size}px`);
  return box;
}

export function logo(url, name, size = 28, icons = []) {
  const { hostname } = new URL(url);
  const saved = FILES[hostname];
  const own = icons.map((icon) => icon.src ?? icon).filter(safe);
  const sources = [...(saved ? [`/logos/${saved}`] : []), ...own];
  if (!sources.length) return letter(name, size);
  const image = h("img", { class: "logo", alt: "", width: size, height: size, decoding: "async", referrerpolicy: "no-referrer" });
  image.addEventListener("error", () => {
    const next = sources.shift();
    if (next) image.src = next;
    else image.replaceWith(letter(name, size));
  });
  image.src = sources.shift();
  return image;
}
