const present = (children) => children.flat().filter((child) => child !== undefined && child !== null && child !== false);

export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (value !== undefined && value !== false) node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...present(children));
  return node;
}

export const fill = (node, ...children) => node.replaceChildren(...present(children));

export const plural = (n, word) => `${n.toLocaleString("en")} ${word}${n === 1 ? "" : "s"}`;
export const capital = (text) => text[0].toUpperCase() + text.slice(1);

export const shell = (address) => (/^[\w.:/@%+=,~-]+$/.test(address) ? address : `'${address.replaceAll("'", "%27")}'`);

export async function copy(button, text) {
  const label = button.textContent;
  try {
    await navigator.clipboard.writeText(text);
    button.textContent = "Copied";
  } catch {
    button.textContent = "Copy was blocked";
  }
  setTimeout(() => { button.textContent = label; }, 1600);
}

export function command(text) {
  const button = h("button", { type: "button", onclick: (event) => copy(event.currentTarget, text) }, "Copy");
  return h("p", { class: "sc-cmd" }, h("span", { "aria-hidden": "true" }, "$"), h("code", { tabindex: "0" }, text), button);
}

export function within(promise, ms) {
  let timer;
  const late = new Promise((_, fail) => { timer = setTimeout(() => fail(new Error("The server took too long to answer.")), ms); });
  return Promise.race([promise, late]).finally(() => clearTimeout(timer));
}
