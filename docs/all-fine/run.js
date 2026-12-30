/** One run: the strip of time, and every step as it came out of the printer. */
import { brief, h, link, plain, seconds, still } from "./kit.js";
import { doing, roads, says, ways } from "./data.js";

const NUMBER = /-?\d+\.\d+(?:[eE][-+]?\d+)?|-?\d{3,}/g;

/** The number in a test is the printed one, rounded or cut off. */
function same(text, shown) {
  const places = (text.split(".")[1] ?? "").length;
  return places ? Number(text) === Number(Number(shown).toFixed(places)) || shown.startsWith(text) : Number(text) === Number(shown);
}
/** Cuts code into text and marks, where a mark is a number that the function itself had printed earlier. */
function marked(code, name, earlier) {
  const printed = earlier.filter((s) => s.tool === "run_python" && s.given.includes(name)).flatMap((s) => (s.result.match(NUMBER) ?? []).map((n) => ({ n: n.replace("-", ""), at: s.at })));
  const out = [];
  let last = 0;
  for (const m of code.matchAll(NUMBER)) {
    const from = m[0].replace(/\D/g, "").replace(/^0+|0+$/g, "").length >= 3 && printed.find((p) => same(m[0].replace("-", ""), p.n));
    if (!from) continue;
    out.push(code.slice(last, m.index), h("mark", { title: `Printed by the function ${seconds(from.at)} into the run` }, m[0]));
    last = m.index + m[0].length;
  }
  return [...out, code.slice(last)];
}
/** The last message, with marks on the results that nobody had asked the function for. Those that also stand elsewhere in it are left alone. */
function looked(text, made = []) {
  const token = (n) => `(?<![\\d.])${n.replace(".", "\\.")}(?!\\d)`, once = made.filter((c) => text.match(new RegExp(token(c.said), "g"))?.length === 1);
  if (!once.length) return text;
  return text.split(new RegExp(`(${once.map((c) => token(c.said)).join("|")})`)).map((t) => {
    const c = once.find((x) => x.said === t);
    return c ? h("mark", { title: `Nobody had asked the function for this. It gives ${brief(c.gives)}.` }, t) : t;
  });
}

/** The run as a strip of time. `letters` puts a letter under a step: a map from the step to the letter. */
export function strip(r, onStep, { letters = new Map(), legend = true } = {}) {
  const long = Math.max(...r.steps.map((s) => s.at + s.took)), key = (color, text) => h("span", {}, h("i", { style: `background:var(--${color})` }), text);
  const time = h("div", { class: "time", role: "group", "aria-label": "Steps in time" }, r.steps.map((s, i) => {
    const what = `${seconds(s.at)}: ${s.tool ? `the agent ${doing[s.tool] ?? s.tool}` : `the model thinks, ${s.out} tokens`}`;
    return h("button", { type: "button", class: `bar ${s.tool ? "t" : "m"}${s.ok === false ? " no" : ""}`, style: `left:${(100 * s.at) / long}%;width:${(100 * s.took) / long}%`, title: what, "aria-label": what, onclick: () => onStep(i) }, letters.has(s) ? h("b", { class: "letter" }, letters.get(s)) : null);
  }));
  return h("div", { class: "out trace" }, time, h("div", { class: "axis" }, h("span", {}, "0"), legend ? h("span", { class: "key" }, key("model", "model"), key("tool", "tool"), key("red", "tool that failed or said no")) : null, h("span", {}, seconds(long))));
}

const SPEED = 20;
/** Shows the steps again in the order and at the pace they came, only faster. */
function player(r, time, items, button) {
  const long = Math.max(...r.steps.map((s) => s.at + s.took)), text = `Play the run, ${SPEED} times as fast`, head = h("i", { class: "head" });
  let going = 0;
  const stop = () => { cancelAnimationFrame(going); going = 0; head.remove(); items.forEach((x) => (x.hidden = false)); button.textContent = text; };
  button.textContent = text;
  button.onclick = () => {
    if (going) return stop();
    const began = performance.now();
    items.forEach((x) => (x.hidden = true)); time.append(head); button.textContent = "Show all steps";
    const draw = (now) => {
      const t = ((now - began) / 1000) * SPEED, next = items.findIndex((x) => x.hidden);
      head.style.left = `${Math.min(100, (100 * t) / long)}%`;
      if (next >= 0 && r.steps[next].at + r.steps[next].took <= t) { items[next].hidden = false; items[next].scrollIntoView({ block: "nearest", behavior: still ? "instant" : "smooth" }); }
      if (t < long || next >= 0) going = requestAnimationFrame(draw); else stop();
    };
    going = requestAnimationFrame(draw);
  };
  return stop;
}

/** The code, with the line that has the mistake marked. */
function code(f) {
  const flat = (t) => t.replace(/\s+/g, " ").trim(), lines = f.code.split("\n"), hit = lines.findIndex((l) => flat(l).includes(f.wrong));
  return h("pre", {}, lines.map((l, i) => [i === hit ? h("mark", {}, l) : l, "\n"]));
}

let halt = () => {};
/** Opens a run in the drawer on the right. */
export function show(data, name, way) {
  const box = document.getElementById("run"), f = data.functions.find((x) => x.name === name), r = data.runs[`${name}.${way}`];
  const others = data.functions.filter((x) => data.runs[`${x.name}.${way}`]?.says), here = others.findIndex((x) => x.name === name), go = (by) => show(data, others[(here + by + others.length) % others.length].name, way);
  const steps = r.steps.map((s, i) => h("li", {}, h("p", { class: `what${s.ok === false ? " no" : ""}` }, h("span", { class: "at" }, seconds(s.at)), `${s.tool ? `The agent ${doing[s.tool] ?? s.tool}` : `The model, ${seconds(s.took)}, ${s.in.toLocaleString("en")} tokens in${s.cached ? ` (${Math.round((100 * s.cached) / s.in)}% from the cache)` : ""}, ${s.out} out`}`),
    s.tool ? [s.given ? h("pre", {}, s.tool === "save_tests" ? marked(s.given, name, r.steps.slice(0, i)) : s.given) : null, h("pre", { class: `gave${s.ok === false ? " no" : ""}` }, s.result)]
      : [s.thought ? h("pre", { class: "thought" }, s.thought) : null, s.said ? h("p", { class: "said" }, looked(plain(s.said), i === r.steps.length - 1 ? r.made_up : [])) : null]));
  const picture = strip(r, (i) => { steps.forEach((x, k) => x.toggleAttribute("data-on", k === i)); steps[i].scrollIntoView({ block: "start", behavior: still ? "instant" : "smooth" }); }), play = link("", null);
  halt(); halt = player(r, picture.querySelector(".time"), steps, play);
  box.replaceChildren(h("div", { class: "out roll", tabindex: "0" },
    h("div", { class: "bar-top" }, h("h2", { id: "run-title" }, h("code", {}, name), `, ${ways[way].toLowerCase()}`), h("button", { type: "button", class: "shut", onclick: () => box.close() }, "Close"), picture),
    h("div", { class: "facts-of" }, h("p", {}, r.says ? `${says[r.says]}${r.says === "fine" ? `: ${roads[r.road]}` : ""}. ` : null, `${r.turns} turns, ${r.tokens.output.toLocaleString("en")} tokens written, ${seconds(r.took)}.`),
      h("div", { class: "actions" }, play, link("Previous function", () => go(-1)), link("Next function", () => go(1))),
      r.same ? h("p", {}, "The agent had three answers on record by itself, so this is the same run as “with a note”. Only the report differs.") : null,
      r.report ? [h("p", {}, "The report, made from the record:"), h("pre", {}, r.report)] : null,
      r.own && r.own !== r.says ? h("p", {}, r.own === "fine" ? "The model’s own last message, at the end of the run, still says that all is fine." : "The model’s own last message, at the end of the run, leaves the question open.") : null,
      r.made_up && way !== "firm" ? [h("p", {}, "The report says what the function gives for calls that nobody had made:"), h("ul", {}, r.made_up.map((c) => h("li", {}, h("code", {}, c.call), ` gives ${c.said}, says the report. `, c.true ? "That happens to be true." : `It gives ${brief(c.gives)}.`)))] : null,
      h("p", {}, "The mistake: ", h("code", {}, h("mark", {}, f.wrong)), " should be ", h("code", {}, f.right), "."), code(f)),
    h("ol", { class: "steps" }, steps)));
  if (!box.open) {
    box.showModal(); document.documentElement.style.overflow = "hidden";
    box.onclose = () => { halt(); document.documentElement.style.overflow = ""; history.replaceState(null, "", location.pathname + location.search); };
    box.onclick = (e) => { if (e.target === box) box.close(); };
  }
  box.querySelector(".roll").focus({ preventScroll: true }); box.querySelector(".roll").scrollTop = 0;
  history.replaceState(null, "", `#${name}.${way}`);
}
