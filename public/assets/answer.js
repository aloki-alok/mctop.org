import { capital, copy, h, plural } from "./dom.js";

const FIRST = 10;
const DEEPEST = 4;
const READABLE = 40000;
const CHOICES = /^([\s\S]*?:\s)((?:[^\s,]+,\s){3,}(?:and |or )?[^\s,]+?)(\.?)$/;
const INLINE = /`([^`]{1,300})`|\*\*([^*]{1,300})\*\*|(?<!\w)_([^_\s][^_]{0,300})_(?!\w)|\[([^\]]{1,300})\]\((https?:\/\/[^\s)]{1,2000})\)|(https?:\/\/[^\s<>"')\]]{1,2000}[^\s<>"')\].,;:])/g;

const words = (key) => capital(key.replace(/([a-z\d])([A-Z])/g, "$1 $2").replace(/[_-]+/g, " ").trim().toLowerCase() || key || "-");
const link = (label, href) => h("a", { href, target: "_blank", rel: "noopener noreferrer nofollow ugc" }, label);
const isObject = (value) => value !== null && typeof value === "object";

function inline(text) {
  const out = [];
  let from = 0;
  for (const found of text.matchAll(INLINE)) {
    const [all, code, strong, soft, label, href, plain] = found;
    out.push(text.slice(from, found.index));
    if (code) out.push(h("code", {}, code));
    else if (strong) out.push(h("b", {}, strong));
    else if (soft) out.push(h("i", {}, soft));
    else out.push(link(label ?? plain, href ?? plain));
    from = found.index + all.length;
  }
  return [...out, text.slice(from)].filter(Boolean);
}

const chips = (items) => h("ul", { class: "an-chips" }, items.map((item) => h("li", {}, item)));

function paragraph(text) {
  const found = text.length < 4000 && CHOICES.exec(text);
  if (!found) return h("p", {}, inline(text));
  return h("div", {}, h("p", {}, inline(found[1].trim())), chips(found[2].split(/,\s+/).map((item) => item.replace(/^(and|or) /, ""))));
}

function block(lines) {
  const heading = /^(#{1,6})\s+(.*)$/.exec(lines[0]);
  if (heading) return [h("p", { class: "an-h" }, inline(heading[2])), ...(lines.length > 1 ? block(lines.slice(1)) : [])];
  const item = /^\s*(?:[-*+]|\d+[.)])\s+/;
  const start = lines.findIndex((line) => item.test(line));
  if (start < 0) return [paragraph(lines.join("\n"))];
  const items = lines.slice(start).reduce((all, line) => {
    if (item.test(line)) all.push(line.replace(item, ""));
    else all[all.length - 1] += ` ${line.trim()}`;
    return all;
  }, []);
  const list = h(/^\s*\d/.test(lines[start]) ? "ol" : "ul", {}, items.map((text) => h("li", {}, inline(text))));
  return start ? [paragraph(lines.slice(0, start).join("\n")), list] : [list];
}

function prose(all) {
  const text = all.slice(0, READABLE);
  const parts = text.split(/^```.*$/m);
  return h("div", { class: "an-text" }, parts.flatMap((part, i) => {
    if (i % 2) return [h("pre", { tabindex: "0" }, part.replace(/^\n|\n$/g, ""))];
    return part.split(/\n\s*\n/).map((chunk) => chunk.split("\n").filter((line) => line.trim())).filter((lines) => lines.length).flatMap(block);
  }), all.length > READABLE && h("p", { class: "an-none" }, `This is the first ${READABLE.toLocaleString("en")} characters. Raw shows the rest.`));
}

function some(items, show) {
  const holder = h("div", { class: "an-list" }, items.slice(0, FIRST).map(show));
  if (items.length > FIRST) {
    const more = h("button", { type: "button", class: "an-more", onclick: () => { more.remove(); holder.append(...items.slice(FIRST).map((item, i) => show(item, i + FIRST))); } }, `Show all ${items.length.toLocaleString("en")}`);
    holder.append(more);
  }
  return holder;
}

function simple(value) {
  if (value === null || value === "") return "-";
  if (typeof value === "boolean") return value ? "yes" : "no";
  if (typeof value !== "string") return String(value);
  return value.trim().includes("\n") ? prose(value) : inline(value);
}

function list(items, depth) {
  if (!items.length) return h("p", { class: "an-none" }, "None");
  if (items.every((item) => !isObject(item))) return items.every((item) => String(item).length < 40) ? some([items], () => chips(items.map(String))) : some(items, (item) => h("p", {}, simple(item)));
  return some(items, (item, i) => {
    const title = isObject(item) && [item.title, item.name, item.id].find((name) => typeof name === "string" && name);
    return h("details", { open: items.length <= 3 }, h("summary", {}, title || `Item ${i + 1}`), data(item, depth + 1));
  });
}

function data(value, depth = 0) {
  if (!isObject(value)) return h("p", {}, simple(value));
  if (depth > DEEPEST) return h("pre", { tabindex: "0" }, JSON.stringify(value, null, 2));
  if (Array.isArray(value)) return list(value, depth);
  const rows = Object.entries(value);
  if (!rows.length) return h("p", { class: "an-none" }, "Empty");
  return h("dl", { class: "an-rows" }, rows.map(([key, item]) =>
    h("div", { class: isObject(item) && "is-wide" }, h("dt", {}, words(key), Array.isArray(item) && item.length > 0 && h("span", {}, ` ${item.length.toLocaleString("en")}`)), h("dd", {}, isObject(item) ? data(item, depth + 1) : simple(item)))));
}

function parsed(text) {
  if (!/^\s*[[{]/.test(text)) return undefined;
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

export function answer({ text, isError, ms }) {
  const value = parsed(text);
  const nice = h("div", { class: "an-nice" }, value === undefined ? text.trim() ? prose(text) : h("p", { class: "an-none" }, "The tool sent back nothing.") : data(value));
  const raw = h("pre", { tabindex: "0", hidden: true }, value === undefined ? text : JSON.stringify(value, null, 2));
  const flip = h("button", { type: "button", "aria-pressed": "false", onclick: () => {
    raw.hidden = !raw.hidden;
    nice.hidden = !raw.hidden;
    flip.setAttribute("aria-pressed", String(!raw.hidden));
  } }, "Raw");
  const head = h("div", { class: "an-head" }, h("p", {}, h("b", {}, isError ? "The tool returned an error" : "Answered"), h("span", {}, `${ms.toLocaleString("en")} ms, ${plural(text.length, "character")}`)), flip, h("button", { type: "button", onclick: (event) => copy(event.currentTarget, text) }, "Copy"));
  return h("div", { class: isError ? "an is-error" : "an" }, head, h("div", { class: "an-body" }, nice, raw));
}
