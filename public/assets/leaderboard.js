import { q } from "./page.js";

function openLinkedRow() {
  const row = location.hash.startsWith("#ls-") && q(`#${CSS.escape(location.hash.slice(1))}`);
  if (!row) return;
  row.open = true;
  row.scrollIntoView();
}

addEventListener("hashchange", openLinkedRow);
openLinkedRow();
