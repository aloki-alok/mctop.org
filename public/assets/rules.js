import { plural } from "./dom.js";

const tools = (n) => plural(n, "tool");
const names = (n) => plural(n, "tool name");

export const RANK = { high: 3, medium: 2, low: 1 };
export const WEIGHT = { high: 25, medium: 10, low: 3 };

export const QUESTIONS = [
  ["Does it know what each tool does?", "The description is all an agent has to go on when it picks a tool."],
  ["Can it tell your tools apart?", "When two tools look alike, an agent guesses between them."],
  ["Does it know what to fill in?", "An agent reads the input list to build each call."],
  ["Can it use what comes back?", "Answers with a known shape and size are read right the first time."],
  ["How much of its memory do you take?", "Your whole tool list is sent again on every turn."],
  ["Can it call your tools without risk?", "An app decides when to ask the user first from what you mark on each tool."],
  ["Can it trust the text you send?", "Tool text goes straight into the model, so hidden or pushy text is a risk."],
  ["Do you speak the current MCP?", "Apps are dropping older ways to connect."],
];

export const RULES = {
  "empty-description": [0, "Has a description", (n) => `Describe ${tools(n)}`],
  "short-description": [0, "Says enough", (n) => `Say more about ${tools(n)}`],
  "duplicate-name": [1, "Unique names", (n) => `Rename ${tools(n)}`],
  "bad-tool-name": [1, "Valid names", (n) => `Fix ${names(n)}`],
  "duplicate-description": [1, "Own description", (n) => `Rewrite the copied text on ${tools(n)}`],
  "overlapping-tools": [1, "Easy to tell apart", (n) => `Say when to pick ${tools(n)}`],
  "undocumented-params": [2, "Inputs explained", (n) => `Explain the inputs on ${tools(n)}`],
  "invalid-schema": [2, "Valid schema", (n) => `Repair the schema on ${tools(n)}`],
  "unresolved-ref": [2, "Complete schema", (n) => `Fill the schema gaps on ${tools(n)}`],
  "no-output-schema": [3, "Output shape declared", (n) => `Declare what ${tools(n)} ${n === 1 ? "returns" : "return"}`],
  "no-size-control": [3, "Answer size can be set", (n) => `Let agents limit the answer from ${tools(n)}`],
  "result-size-cap": [3, "Within the size cap", (n) => `Lower the size cap on ${tools(n)}`],
  "heavy-tool": [4, "Short definitions", (n) => `Shorten ${tools(n)}`],
  "heavy-tool-list": [4, "Short tool list", () => "Split the tool list into sets"],
  "no-annotations": [5, "Reads and writes marked", (n) => `Mark ${tools(n)} as read or write`],
  "credential-param": [5, "No passwords as inputs", (n) => `Take credentials out of ${tools(n)}`],
  "exec-surface": [5, "No open command inputs", (n) => `Narrow the command input on ${tools(n)}`],
  "open-url": [5, "No open web address inputs", (n) => `Limit which addresses ${tools(n)} can open`],
  injection: [6, "No orders to the model", (n) => `Remove the orders to the model in ${tools(n)}`],
  "data-exfiltration": [6, "No text that moves data out", (n) => `Remove the data-moving text in ${tools(n)}`],
  "hidden-unicode": [6, "No hidden characters", (n) => `Strip hidden characters from ${tools(n)}`],
  "leaked-secret": [6, "No leaked secrets", (n) => `Remove the secret in ${tools(n)}`],
  "no-tools": [7, "Lists its tools", () => "Make the server list its tools"],
  "old-protocol": [7, "Current version", () => "Move to the current MCP version"],
  "deprecated-logging": [7, "No retired logging", () => "Drop the retired logging feature"],
  "sse-transport": [7, "Current connection type", () => "Move off the retired connection type"],
};

export const questionOf = (rule) => RULES[rule]?.[0] ?? 7;
export const cost = (list) => list.reduce((sum, f) => sum + WEIGHT[f.severity], 0);

const left = (points) => Math.max(0, 100 - points);

function tally(findings) {
  const points = new Map();
  let server = 0;
  for (const f of findings) {
    if (f.tool) points.set(f.tool, (points.get(f.tool) ?? 0) + WEIGHT[f.severity]);
    else server += WEIGHT[f.severity];
  }
  return { points, server };
}

export function scoreOf(findings, tools) {
  const { points, server } = tally(findings);
  const total = tools.reduce((sum, tool) => sum + left(points.get(tool.name) ?? 0), 0);
  return Math.max(0, Math.floor(tools.length ? total / tools.length : 0) - server);
}

export function groupByRule(findings) {
  return [...Map.groupBy(findings, (f) => f.rule)].map(([rule, list]) => ({ rule, list }));
}

export function pathTo100(findings, tools) {
  const copies = new Map();
  for (const tool of tools) copies.set(tool.name, (copies.get(tool.name) ?? 0) + 1);
  const { points, server } = tally(findings);
  const count = tools.length || 1;
  let groups = groupByRule(findings).map((group) => ({ ...group, ...tally(group.list) }));
  let total = [...copies].reduce((sum, [name, n]) => sum + n * left(points.get(name) ?? 0), 0);
  let off = server;
  const gain = (group) => [...group.points].reduce((sum, [name, lost]) => {
    const now = points.get(name);
    return sum + (copies.get(name) ?? 0) * (left(now - lost) - left(now));
  }, 0);
  const steps = [];
  while (groups.length) {
    const best = groups.map((group) => ({ group, tools: gain(group) })).reduce((a, b) => (b.tools + b.group.server * count > a.tools + a.group.server * count ? b : a));
    for (const [name, lost] of best.group.points) points.set(name, points.get(name) - lost);
    total += best.tools;
    off -= best.group.server;
    groups = groups.filter((group) => group !== best.group);
    steps.push({ rule: best.group.rule, list: best.group.list, score: Math.max(0, Math.floor(total / count) - off) });
  }
  return steps;
}

export const todo = ({ rule, list }) => RULES[rule]?.[2](list.length) ?? list[0].fix;
