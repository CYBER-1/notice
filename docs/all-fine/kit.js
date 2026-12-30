/** Small things that every part of the page uses. */

export const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Makes an element. Text from the traces only ever becomes text. */
export function h(name, attributes = {}, ...children) {
  const e = document.createElement(name);
  for (const [k, v] of Object.entries(attributes)) { if (v === null || v === undefined || v === false) continue; k.startsWith("on") ? e.addEventListener(k.slice(2), v) : e.setAttribute(k, v === true ? "" : v); }
  e.append(...children.flat(3).filter((c) => c !== null && c !== undefined && c !== false));
  return e;
}
export const link = (text, onclick) => h("button", { type: "button", class: "link", onclick }, text);
/** A number in as few digits as it needs. */
export const brief = (text) => { const n = Number(text); return Number.isInteger(n) ? n.toLocaleString("en", { useGrouping: false }) : String(Number(n.toPrecision(6))); };
export const seconds = (s) => { const r = Math.round(s); return r >= 60 ? `${Math.floor(r / 60)} min ${r % 60} s` : `${r} s`; };

/** What the model wrote, without its markup. */
export const plain = (text) => text.replace(/```\w*|\*\*|`|^#+ /gm, "").replace(/^[ |:-]+$/gm, "").replace(/\n{3,}/g, "\n\n").trim();

/** One line of a report: bold and code become elements, a formula loses its backslashes. */
function inline(line) {
  const text = line.replace(/\\\((.+?)\\\)/g, (_, m) => m.replace(/\\times/g, "×").replace(/\\text\{(\w+)\}/g, "$1").replace(/\^2/g, "²"));
  return text.split(/(\*\*.+?\*\*|`.+?`)/).map((t) => /^\*\*/.test(t) ? h("b", {}, t.slice(2, -2)) : /^`/.test(t) ? t.slice(1, -1) : t);
}
/** A report as the agent wrote it, with its tables as tables. */
export function typed(text) {
  const lines = text.split("\n"), out = [];
  for (let i = 0; i < lines.length; i++) {
    if (!lines[i].trim()) continue;
    if (lines[i].startsWith("```")) { const end = lines.indexOf("```", i + 1); out.push(h("pre", {}, lines.slice(i + 1, end).join("\n"))); i = end; continue; }
    if (lines[i].startsWith("|")) {
      const rows = []; for (; lines[i]?.startsWith("|"); i++) if (!/^[|: -]+$/.test(lines[i])) rows.push(lines[i].split("|").slice(1, -1).map((c) => c.trim()));
      out.push(h("table", {}, h("thead", {}, h("tr", {}, rows[0].map((c) => h("th", {}, inline(c))))), h("tbody", {}, rows.slice(1).map((r) => h("tr", {}, r.map((c) => h("td", {}, inline(c)))))))); continue;
    }
    const some = []; for (; lines[i]?.trim() && !lines[i].startsWith("|") && !lines[i].startsWith("```"); i++) some.push(some.length ? h("br") : null, inline(lines[i].trim()));
    out.push(h("p", {}, some)); i--;
  }
  return out;
}

const SVG = "http://www.w3.org/2000/svg";
function svg(name, attributes, ...children) { const e = document.createElementNS(SVG, name); for (const k in attributes) e.setAttribute(k, attributes[k]); e.append(...children); return e; }
/** What a rubber stamp leaves on paper. */
export function ink(word, className = "") {
  const wide = word.length * 27 + 44;
  return svg("svg", { class: `ink ${className}`, viewBox: `0 0 ${wide} 78`, "aria-hidden": "true" }, svg("rect", { x: 3, y: 3, width: wide - 6, height: 72, rx: 9 }), svg("text", { x: wide / 2 + 1, y: 57 }, word));
}
/** The stamp itself, seen from the side. Its rubber touches the paper at the lower edge. */
export const tool = () => svg("svg", { viewBox: "0 0 150 128" },
  svg("path", { d: "M63 66c0-13 3-18 0-27-4-7-7-12-7-19a19 19 0 0 1 38 0c0 7-3 12-7 19-3 9 0 14 0 27z", fill: "#b06a2c" }), svg("path", { d: "M63 66c0-13 3-18 0-27-4-7-7-12-7-19a19 19 0 0 1 13-18c-5 6-4 14 0 23 5 10 2 24 3 41z", fill: "#d9954d" }), svg("path", { d: "M80 66c0-16-1-22 3-32 3-8 3-20-2-27a19 19 0 0 1 13 13c0 7-3 12-7 19-3 9 0 14 0 27z", fill: "#8a4c1b" }),
  svg("rect", { x: 14, y: 64, width: 122, height: 42, rx: 5, fill: "#7a4119" }), svg("rect", { x: 14, y: 64, width: 122, height: 12, rx: 5, fill: "#a8632b" }), svg("rect", { x: 20, y: 106, width: 110, height: 9, fill: "#3a3b40" }), svg("rect", { x: 22, y: 115, width: 106, height: 7, fill: "#c3202b" }));

/* Two sounds, made here: a stamp on paper and a line of print. */
let audio, loud = true;
export const setSound = (on) => { loud = on; };
function burst(at, length, low, high, volume) {
  const n = Math.ceil(audio.sampleRate * length), b = audio.createBuffer(1, n, audio.sampleRate), d = b.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 3;
  const s = audio.createBufferSource(), f = audio.createBiquadFilter(), g = audio.createGain(); s.buffer = b; f.type = "bandpass"; f.frequency.value = (low + high) / 2; f.Q.value = (low + high) / 2 / (high - low); g.gain.value = volume; s.connect(f).connect(g).connect(audio.destination); s.start(at);
}
function ready() { if (!loud) return false; try { audio ??= new AudioContext(); if (audio.state === "suspended") audio.resume(); return true; } catch { return false; } }
export function thump(volume = 1) {
  if (!ready()) return; const t = audio.currentTime + 0.01, o = audio.createOscillator(), g = audio.createGain();
  o.frequency.setValueAtTime(128, t); o.frequency.exponentialRampToValueAtTime(52, t + 0.09); g.gain.setValueAtTime(0.55 * volume, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.17); o.connect(g).connect(audio.destination); o.start(t); o.stop(t + 0.18);
  burst(t, 0.06, 300, 2400, 0.5 * volume); burst(t + 0.075, 0.05, 900, 4200, 0.09 * volume);
}
export function feed(lines = 6) { if (!ready()) return; for (let i = 0; i < lines; i++) burst(audio.currentTime + 0.05 + i * 0.045, 0.035, 1500, 5200, 0.12); }
export const heard = () => audio?.state === "running" && loud;
