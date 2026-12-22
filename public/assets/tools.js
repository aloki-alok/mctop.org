import { capital, h, plural } from "./dom.js";
import { RANK } from "./rules.js";
import { attempt } from "./try.js";

const STATUS = { works: "Works", limit: "Over a limit" };

function findings(list) {
  if (!list.length) return h("p", { class: "sc-ok" }, "Nothing to fix here.");
  return h("ul", { class: "sc-find" }, [...list].sort((a, b) => RANK[b.severity] - RANK[a.severity]).map((f) =>
    h("li", {}, h("span", { class: `sc-sev ${f.severity}` }, f.severity), h("div", {}, h("p", {}, capital(f.message)), h("p", { class: "fix" }, `Fix: ${f.fix}`)))));
}

export function tools(url, data) {
  const byTool = Map.groupBy(data.report.findings.filter((f) => f.tool), (f) => f.tool);
  const worst = (tool) => Math.max(0, ...(byTool.get(tool.name) ?? []).map((f) => RANK[f.severity]));
  const order = [...data.tools].sort((a, b) => worst(b) - worst(a) || data.report.tool_tokens[b.name] - data.report.tool_tokens[a.name]);
  const main = h("div", { class: "sc-main" });
  const buttons = order.map((tool) => {
    const list = byTool.get(tool.name) ?? [];
    const level = Object.keys(RANK).find((key) => RANK[key] === worst(tool)) ?? "";
    return h("button", { type: "button", onclick: (event) => open(tool, event.currentTarget) }, h("b", {}, tool.name), h("small", {}, plural(data.report.tool_tokens[tool.name], "token")), list.length > 0 && h("em", { class: level, "aria-label": plural(list.length, "finding") }, String(list.length)));
  });
  function open(tool, button) {
    buttons.forEach((item) => item.removeAttribute("aria-current"));
    button.setAttribute("aria-current", "true");
    main.replaceChildren(h("h2", {}, tool.name), h("p", { class: "sc-reads" }, "What an agent reads"), h("p", { class: "sc-desc", tabindex: "0" }, tool.description || "Nothing. This tool has no description."), findings(byTool.get(tool.name) ?? []), ...attempt(url, tool));
  }
  if (order.length) open(order[0], buttons[0]);
  const pick = (name) => { const at = order.findIndex((tool) => tool.name === name); if (at >= 0) open(order[at], buttons[at]); };
  return { pick, body: h("div", { class: "sc-tools" }, h("nav", { class: "sc-list", "aria-label": "Tools" }, buttons), main) };
}

export function apps(data) {
  const known = data.clients.filter((c) => c.status !== "unknown").sort((a, b) => b.breaks.length - a.breaks.length);
  const silent = data.clients.filter((c) => c.status === "unknown").map((c) => c.client);
  return h("div", { class: "sc-pane" }, h("ul", { class: "sc-clients" }, known.map((c) =>
    h("li", {}, h("p", {}, h("b", {}, c.client)), h("div", {}, h("p", {}, STATUS[c.status]), c.breaks.map((b) => h("p", {}, `${b.message}. Fix: ${b.fix}.`))))),
  silent.length > 0 && h("li", {}, h("p", {}, h("b", {}, "No answer yet")), h("div", {}, h("p", {}, silent.join(", ")), h("p", {}, "These apps do not publish all their limits. We found no problem with the limits they do publish.")))));
}
