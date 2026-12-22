import { q, reduce } from "./page.js";

const word = q("[data-foot-word]");
const STREAM = "mctop lint clients auth test eval fix explore call record tasks mcp ";
const FADE_MS = 900;
const FLIP_MS = 90;
const SWEEP_MS = 1300;

function letters() {
  const text = word.firstChild;
  const origin = word.getBoundingClientRect();
  return [...text.data].map((char, i) => {
    const range = document.createRange();
    range.setStart(text, i);
    range.setEnd(text, i + 1);
    return { char, x: range.getBoundingClientRect().left - origin.left };
  });
}

function drawMask(canvas, view, style) {
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.scale(view.ratio, view.ratio);
  ctx.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
  ctx.fillStyle = view.butter;
  const box = ctx.measureText("mctop");
  const base = (view.height - box.fontBoundingBoxAscent - box.fontBoundingBoxDescent) / 2 + box.fontBoundingBoxAscent;
  for (const { char, x } of letters()) ctx.fillText(char, x, base);
  return ctx.getImageData(0, 0, canvas.width, canvas.height).data;
}

function grid(pixels, mask, { width, height, ratio, cellW, cellH }) {
  const cols = Math.ceil(width / cellW);
  return Array.from({ length: cols * Math.ceil(height / cellH) }, (_, i) => {
    const x = (i % cols) * cellW;
    const y = Math.floor(i / cols) * cellH;
    const px = Math.min(mask.width - 1, Math.round((x + cellW / 2) * ratio));
    const py = Math.min(mask.height - 1, Math.round((y + cellH / 2) * ratio));
    return { x, y, inside: pixels[(py * mask.width + px) * 4 + 3] > 127, heat: 0 };
  });
}

function measure(canvas, mask) {
  const style = getComputedStyle(word);
  const width = word.clientWidth;
  const cellW = Math.max(9, Math.round(width / 96));
  const view = {
    width,
    height: word.clientHeight,
    ratio: Math.min(devicePixelRatio || 1, 2),
    butter: style.getPropertyValue("--butter").trim(),
    cellW,
    cellH: Math.round(cellW * 1.6),
    mask,
  };
  for (const c of [canvas, mask]) {
    c.width = Math.round(view.width * view.ratio);
    c.height = Math.round(view.height * view.ratio);
  }
  view.cells = grid(drawMask(mask, view, style), mask, view);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(view.ratio, 0, 0, view.ratio, 0, 0);
  ctx.font = `400 ${Math.round(view.cellH * 0.82)}px ${style.getPropertyValue("--mono")}`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  paint(ctx, view, 0);
  return view;
}

function paint(ctx, { width, height, cellW, cellH, cells, butter, mask }, now) {
  ctx.clearRect(0, 0, width, height);
  ctx.drawImage(mask, 0, 0, width, height);
  const step = Math.floor(now / FLIP_MS);
  cells.forEach((cell, i) => {
    if (cell.heat <= 0) return;
    ctx.clearRect(cell.x, cell.y, cellW, cellH);
    if (!cell.inside && cell.heat < 0.55) return;
    ctx.globalAlpha = cell.inside ? 1 : (cell.heat - 0.55) * 1.2;
    ctx.fillStyle = cell.heat > 0.7 ? "#fff" : butter;
    ctx.fillText(STREAM[(i + step) % STREAM.length], cell.x + cellW / 2, cell.y + cellH / 2);
  });
  ctx.globalAlpha = 1;
}

function warm({ cells, cellW, cellH, width }, x, y) {
  const radius = Math.max(48, width / 13);
  for (const cell of cells) {
    const gap = Math.hypot(cell.x + cellW / 2 - x, cell.y + cellH / 2 - y);
    if (gap < radius) cell.heat = Math.max(cell.heat, 1.15 - (gap / radius) * 0.7);
  }
}

function sweepOver({ cells, cellW, width, height }, passed) {
  const at = (passed / SWEEP_MS) * (width + height);
  for (const cell of cells) {
    const gap = at - cell.x - cell.y * 0.6;
    if (gap > 0 && gap < cellW * 5) cell.heat = 1;
  }
  return at <= width + height;
}

function setup() {
  const canvas = document.createElement("canvas");
  const mask = document.createElement("canvas");
  const ctx = canvas.getContext("2d");
  let view = measure(canvas, mask);
  let frame = 0;
  let sweep = 0;
  let last = 0;
  let visible = false;

  function tick(now) {
    const passed = Math.min(50, now - last);
    last = now;
    for (const cell of view.cells) cell.heat = Math.max(0, cell.heat - passed / FADE_MS);
    if (sweep && !sweepOver(view, now - sweep)) sweep = 0;
    paint(ctx, view, now);
    frame = visible && (sweep || view.cells.some((cell) => cell.heat > 0)) ? requestAnimationFrame(tick) : 0;
  }

  function wake() {
    if (frame || !visible) return;
    last = performance.now();
    frame = requestAnimationFrame(tick);
  }

  word.append(canvas);
  word.dataset.live = "";
  word.addEventListener("pointermove", (e) => {
    const box = word.getBoundingClientRect();
    warm(view, e.clientX - box.left, e.clientY - box.top);
    wake();
  });
  new IntersectionObserver(
    ([entry]) => {
      if (entry.isIntersecting && !visible) sweep = performance.now();
      visible = entry.isIntersecting;
      wake();
    },
    { threshold: 0.4 },
  ).observe(word);
  new ResizeObserver(() => {
    if (word.clientHeight && word.clientWidth !== view.width) view = measure(canvas, mask);
  }).observe(word);
}

function whenSized() {
  const sizes = new ResizeObserver(() => {
    if (!word.clientHeight) return;
    sizes.disconnect();
    requestAnimationFrame(setup);
  });
  sizes.observe(word);
}

if (word && !reduce) document.fonts.ready.then(whenSized);
