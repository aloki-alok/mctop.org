import { h, within } from "./dom.js";
import { qa } from "./page.js";

function input(name, schema, required) {
  const type = [schema.type].flat().find((t) => t && t !== "null");
  const props = { name, "data-type": type ?? "string", required };
  const control = schema.enum
    ? h("select", props, !required && h("option", { value: "" }, "Not set"), schema.enum.map((v) => h("option", { value: String(v) }, String(v))))
    : type === "boolean"
      ? h("select", props, h("option", { value: "" }, "Not set"), h("option", { value: "true" }, "true"), h("option", { value: "false" }, "false"))
      : ["object", "array"].includes(type)
        ? h("textarea", { ...props, rows: 3, placeholder: type === "array" ? "[]" : "{}" })
        : h("input", { ...props, type: ["number", "integer"].includes(type) ? "number" : "text", step: "any" });
  return h("label", {}, h("span", {}, name, required && " (required)"), control, schema.description && h("small", {}, schema.description));
}

function values(target) {
  const out = {};
  for (const control of qa("[name]", target)) {
    if (control.value === "") continue;
    const type = control.dataset.type;
    out[control.name] = ["number", "integer", "boolean", "object", "array"].includes(type) ? JSON.parse(control.value) : control.value;
  }
  return out;
}

export function attempt(url, tool) {
  const schema = tool.inputSchema ?? {};
  const required = schema.required ?? [];
  const out = h("div", { class: "sc-out", "aria-live": "polite" });
  const button = h("button", { class: "run", type: "submit" }, "Call this tool");
  const target = h("form", { class: "sc-try", onsubmit: async (event) => {
    event.preventDefault();
    if (button.getAttribute("aria-busy")) return;
    let args;
    try {
      args = values(target);
    } catch {
      out.replaceChildren(h("p", { class: "sc-warn" }, "One of the inputs is not valid JSON."));
      return;
    }
    button.setAttribute("aria-busy", "true");
    button.textContent = "Calling";
    try {
      const answer = await within(window.mctopCall(url, tool.name, JSON.stringify(args)), 30000);
      out.replaceChildren(h("p", {}, `${answer.isError ? "The tool returned an error" : "Answered"} in ${answer.ms.toLocaleString("en")} ms`), h("pre", { tabindex: "0" }, answer.text));
    } catch (reason) {
      out.replaceChildren(h("p", { class: "sc-warn" }, "The call failed."), h("pre", { tabindex: "0" }, String(reason.message ?? reason)));
    } finally {
      button.removeAttribute("aria-busy");
      button.textContent = "Call this tool";
    }
  } }, Object.entries(schema.properties ?? {}).map(([name, value]) => input(name, value ?? {}, required.includes(name))),
  !tool.annotations?.readOnlyHint && h("p", { class: "sc-warn" }, "This tool is not marked read-only, so a call may change something on that server."), button);
  return [h("h3", {}, "Try it"), target, out];
}
