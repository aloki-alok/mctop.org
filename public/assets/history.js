const KEY = "mctop-scores";

export function past() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(saved) ? saved.filter((row) => row?.url && Number.isFinite(row.score) && row.at) : [];
  } catch {
    return [];
  }
}

export function remember(row) {
  const before = past().find((old) => old.url === row.url);
  try {
    localStorage.setItem(KEY, JSON.stringify([row, ...past().filter((old) => old.url !== row.url)].slice(0, 8)));
  } catch {
    return before;
  }
  return before;
}

export function forget() {
  localStorage.removeItem(KEY);
}

const secret = (part) => part.length >= 20 && /\d/.test(part) && /[a-z]/i.test(part);

export function keyed(address) {
  const { search, hash, username, password, pathname } = new URL(address);
  return Boolean(search || hash || username || password || pathname.split("/").some(secret));
}

export function bare(address) {
  const { origin, pathname } = new URL(address);
  return origin + pathname.split("/").map((part) => (secret(part) ? "YOUR-KEY" : part)).join("/");
}

export const day = (at) => new Date(at).toLocaleDateString("en-GB", { day: "numeric", month: "short" });
