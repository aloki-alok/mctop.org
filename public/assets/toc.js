import { q, qa } from "./site.js";

const links = new Map(qa(".toc a").map((a) => [a.hash.slice(1), a]));
const seen = new Set();

function mark() {
  const current = [...links.keys()].findLast((id) => seen.has(id));
  for (const [id, a] of links) {
    if (id === current) a.setAttribute("aria-current", "true");
    else a.removeAttribute("aria-current");
  }
}

const io = new IntersectionObserver(
  (entries) => {
    for (const e of entries) {
      if (e.isIntersecting) seen.add(e.target.id);
      else seen.delete(e.target.id);
    }
    mark();
  },
  { rootMargin: "-80px 0px -55% 0px" },
);

for (const id of links.keys()) {
  const el = q(`#${id}`);
  if (el) io.observe(el);
}
