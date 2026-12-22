import { capital, copy, h, plural } from "./dom.js";

const FEW = 10;
const MANY = 100;
const BATCH = 1000;
const DEEPEST = 4;
const READABLE = 40000;
const CHOICES = /^([\s\S]*?:\s)((?:[^\s,]+,\s){3,}(?:and |or )?[^\s,]+?)(\.?)$/;
const INLINE = /`([^`]{1,300})`|(?<![\w*])\*\*(?=[\w"'(`])([^*]{1,300})\*\*(?![\w*])|(?<!\w)_([^_\s][^_]{0,300})_(?!\w)|\[([^\]]{1,300})\]\((https?:\/\/[^\s)]{1,2000})\)|(https?:\/\/[^\s<>"')\]]{1,2000}[^\s<>"')\].,;:])/g;
const ADDRESS = /(https?:\/\/[^\s<>"')\]]{1,2000}[^\s<>"')\].,;:])/;
const MARKDOWN = /^#{1,6} |^```|\]\(https?:/m;
const ITEM = /^(\s*)(?:[-*+]|(\d+)[.)])\s+/;
const COLUMNS = /^\s*\|.*\||\S {3,}\S|^[│├└]/;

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

function points(lines) {
  const items = [];
  for (const line of lines) {
    const mark = ITEM.exec(line);
    if (mark) items.push({ deep: mark[1].length > 1, text: line.slice(mark[0].length) });
    else items.at(-1).text += ` ${line.trim()}`;
  }
  const first = ITEM.exec(lines[0])[2];
  return h(first ? "ol" : "ul", { start: first }, items.map(({ deep, text }) => h("li", { class: deep && "is-deep" }, inline(text))));
}

function block(lines) {
  const heading = /^#{1,6}\s+(.*)$/.exec(lines[0]);
  if (heading) return [h("p", { class: "an-h" }, inline(heading[1])), ...(lines.length > 1 ? block(lines.slice(1)) : [])];
  if (lines.some((line) => COLUMNS.test(line))) return [h("pre", { tabindex: "0" }, lines.join("\n"))];
  const start = lines.findIndex((line) => ITEM.test(line));
  if (start < 0) return [paragraph(lines.join("\n"))];
  return [start > 0 && paragraph(lines.slice(0, start).join("\n")), points(lines.slice(start))].filter(Boolean);
}

function prose(all) {
  const text = all.slice(0, READABLE);
  const parts = text.split(/^```.*$/m);
  return h("div", { class: "an-text" }, parts.flatMap((part, i) => {
    if (i % 2) return [h("pre", { tabindex: "0" }, part.replace(/^\n|\n$/g, ""))];
    return part.split(/\n\s*\n/).map((chunk) => chunk.split("\n").filter((line) => line.trim())).filter((lines) => lines.length).flatMap(block);
  }), all.length > READABLE && h("p", { class: "an-none" }, `This is the first ${READABLE.toLocaleString("en")} characters. Raw shows the rest.`));
}

function some(holder, items, first, show) {
  holder.append(...items.slice(0, first).map(show));
  let shown = first;
  if (items.length <= shown) return holder;
  const label = () => (items.length - shown > BATCH ? `Show ${BATCH.toLocaleString("en")} more` : `Show all ${items.length.toLocaleString("en")}`);
  const more = h("button", { type: "button", class: "an-more", onclick: () => {
    holder.append(...items.slice(shown, shown + BATCH).map((item, i) => show(item, shown + i)));
    shown += BATCH;
    more.textContent = label();
    if (shown >= items.length) more.remove();
  } }, label());
  return h("div", { class: "an-part" }, holder, more);
}

function simple(value) {
  if (value === null || value === "") return "-";
  if (typeof value === "boolean") return value ? "yes" : "no";
  if (typeof value !== "string") return String(value);
  if (value.length > READABLE || MARKDOWN.test(value)) return prose(value);
  return value.split(ADDRESS).map((part, i) => (i % 2 ? link(part, part) : part));
}

function list(items, depth) {
  const holder = h("div", { class: "an-list" });
  if (!items.length) return h("p", { class: "an-none" }, "None");
  if (items.every((item) => !isObject(item) && String(item).length < 40)) return some(h("ul", { class: "an-chips" }), items, MANY, (item) => h("li", {}, String(item)));
  if (items.every((item) => !isObject(item))) return some(holder, items, FEW, (item) => h("div", {}, simple(item)));
  return some(holder, items, FEW, (item, i) => {
    const title = isObject(item) && [item.title, item.name, item.id].find((name) => typeof name === "string" && name);
    return h("details", { open: items.length <= 3 }, h("summary", {}, title || `Item ${i + 1}`), data(item, depth + 1));
  });
}

function row([key, item], depth) {
  const wide = isObject(item);
  const count = Array.isArray(item) && item.length > 0 && h("span", {}, ` ${item.length.toLocaleString("en")}`);
  return h("div", { class: wide && "is-wide" }, h("dt", {}, words(key), count), h("dd", {}, wide ? data(item, depth + 1) : simple(item)));
}

function data(value, depth = 0) {
  if (!isObject(value)) return h("div", {}, simple(value));
  if (depth > DEEPEST) return h("pre", { tabindex: "0" }, JSON.stringify(value, null, 2));
  if (Array.isArray(value)) return list(value, depth);
  const rows = Object.entries(value);
  if (!rows.length) return h("p", { class: "an-none" }, "Empty");
  return some(h("dl", { class: "an-rows" }), rows, MANY, (entry) => row(entry, depth));
}

const exactly = (_, value, seen) => (typeof value === "number" && seen?.source ? seen.source : value);

function parsed(text) {
  if (!/^\s*[[{]/.test(text)) return undefined;
  try {
    return JSON.parse(text, exactly);
  } catch {
    return undefined;
  }
}

export function answer({ text, isError, ms }) {
  const value = parsed(text);
  const nice = h("div", { class: "an-nice" }, value === undefined ? text.trim() ? prose(text) : h("p", { class: "an-none" }, "The tool sent back nothing.") : data(value));
  const raw = h("pre", { tabindex: "0", hidden: true }, text);
  const flip = h("button", { type: "button", "aria-pressed": "false", onclick: () => {
    raw.hidden = !raw.hidden;
    nice.hidden = !raw.hidden;
    flip.setAttribute("aria-pressed", String(!raw.hidden));
  } }, "Raw");
  const head = h("div", { class: "an-head" }, h("p", {}, h("b", {}, isError ? "The tool returned an error" : "Answered"), h("span", {}, `${ms.toLocaleString("en")} ms, ${plural(text.length, "character")}`)), flip, h("button", { type: "button", onclick: (event) => copy(event.currentTarget, text) }, "Copy"));
  return h("div", { class: isError ? "an is-error" : "an" }, head, h("div", { class: "an-body" }, nice, raw));
}
