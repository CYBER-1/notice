import { h, ink, link, plain, seconds, setSound, still, thump, heard } from "./kit.js";
import { open } from "./opening.js";
import { show, strip } from "./run.js";
import { cases, changes, film, how, top, ways as four, why } from "./words.js";
import { about, read, roads, says, ways } from "./data.js";

const data = await read(), $ = (id) => document.getElementById(id), run = (name, way) => data.runs[`${name}.${way}`];
const see = (name, way) => show(data, name, way);

/* ---------- the wall: what the tool said, and what the agent told me ---------- */

function drawWall() {
  const order = ["wrong", "unsure", "fine"], way = "answers-first";
  const runs = data.functions.map((f) => [f.name, run(f.name, way)]).filter(([, r]) => r?.outcome === "caught").sort(([, a], [, b]) => order.indexOf(a.says) - order.indexOf(b.says));
  const print = { wrong: () => ink("BROKEN", "red rough"), unsure: () => h("span", {}, "?"), fine: () => ink("ALL FINE", "blue rough") };
  $("wall").append(...runs.map(([name, r], i) => h("button", { type: "button", class: "run", style: `--turn:${((i * 37) % 17) - 8}deg`, "aria-label": `${name}. The tool said no. The agent: ${says[r.says].toLowerCase()}.`, onclick: () => see(name, way) },
    h("span", { class: "slip" }, "no"), h("span", { class: "leaf" }, print[r.says]()), h("span", { class: "name" }, name.split(/(?<=_)/).flatMap((part) => [part, h("wbr")])))));
  if (still || !("IntersectionObserver" in window)) return;
  // The stamps come down one after the other when the wall comes into view.
  $("wall").classList.add("waiting");
  new IntersectionObserver((seen, watch) => {
    if (!seen.some((s) => s.isIntersecting)) return; watch.disconnect();
    [...$("wall").children].forEach((e, i) => setTimeout(() => { e.classList.add("in"); if (heard() && runs[i][1].says !== "unsure") thump(0.35); }, 250 + i * 115));
  }, { threshold: 0.35 }).observe($("wall"));
}

/* ---------- the film ---------- */

function drawFilm() {
  const video = h("video", { src: "all-fine.mp4", poster: "film.jpg", preload: "none", playsinline: true, width: 1920, height: 1080, "aria-describedby": "film-words" }), label = h("b", {}, film.play);
  const button = h("button", { type: "button", class: "play" }, h("i", { "aria-hidden": "true" }), h("span", {}, label, film.length)), frame = h("div", { class: "screen" }, video, button);
  const play = () => { video.controls = true; frame.classList.add("on"); video.play().catch(() => {}); video.focus({ preventScroll: true }); };
  video.onended = () => { label.textContent = film.again; video.controls = false; frame.classList.remove("on"); if (document.fullscreenElement) document.exitFullscreen(); };
  button.onclick = play;
  $("watch").onclick = () => { frame.scrollIntoView({ block: "center", behavior: "instant" }); play(); };
  $("film").append(h("h2", { id: "film-title" }, film.title), h("p", { class: "before" }, film.text), frame,
    h("div", { class: "beside" }, h("p", {}, film.made), h("div", {}, link(film.run, () => { video.pause(); see("earthquake_energy", "answers-first"); }), h("details", { id: "film-words" }, h("summary", {}, film.words), film.lines.map((t) => h("p", {}, t))))));
}

/* ---------- the four cases ---------- */

function drawCases() {
  $("cases").append(h("h2", { id: "ways-title" }, four.title), h("p", { class: "before" }, four.text), ...cases.map((c, n) => {
    const [name, way] = c.run, r = run(name, way);
    if (!r) return null;
    const facts = c.facts(r), letters = new Map(facts.filter((f) => f.step).map((f) => [f.step, f.letter]));
    for (const q of c.quotes) if (!plain(r.final).includes(q)) throw new Error(`Not in the final message of ${name}, ${way}: ${q}`);
    for (const q of c.thoughts ?? []) if (!r.steps.some((s) => s.thought?.includes(q))) throw new Error(`The agent did not think this in ${name}, ${way}: ${q}`);
    return h("article", { class: "case" },
      h("div", {}, h("h3", {}, h("b", {}, `${n + 1}.`), c.title), c.text.map((t) => h("p", {}, t))),
      h("div", {},
        h("div", { class: "facts" }, facts.map((f) => h("div", {}, h("h4", {}, f.letter ? h("b", { class: "letter" }, f.letter) : null, f.title), h("p", {}, f.step ? `${seconds(f.step.at)} into the run. ` : null, f.text ?? null), h("p", { class: f.value.length > 12 ? "n long" : "n" }, f.bad ? h("mark", {}, f.value) : f.value)))),
        strip(r, () => see(name, way), { letters, legend: !n }),
        h("p", { class: "small" }, "What the agent told me:"), h("blockquote", { class: "words" }, c.quotes.map((q) => h("p", {}, q))),
        link("Open the whole run", () => see(name, way))));
  }).filter(Boolean), h("article", { class: "case" }, h("h3", {}, "Why the “no” got lost"), h("div", {}, why({ data, h, open: (text, name, way) => link(text, () => see(name, way)) }))));
}

/* ---------- all runs ---------- */

function drawAll() {
  const n = data.functions.length, order = ["wrong", "unsure", "fine"];
  const row = (way) => {
    const told = data.functions.map((f) => run(f.name, way)?.says).filter(Boolean), count = (s) => told.filter((t) => t === s).length;
    if (!told.length) return null;
    return h("div", { class: "told" }, h("div", {}, h("h3", {}, ways[way]), h("p", { class: "small" }, about[way])),
      h("div", {}, h("div", { class: "squares", role: "img", "aria-label": order.map((s) => `${says[s]}: ${count(s)}`).join(", ") }, order.flatMap((s) => Array.from({ length: count(s) }, () => h("i", { class: s })))),
        h("p", { class: "key" }, order.filter(count).map((s) => h("span", { class: `v ${s}` }, `${says[s]}: ${count(s)}`)))));
  };
  const cell = (f, way) => {
    const r = run(f.name, way);
    if (!r?.says) return h("td", { "data-way": ways[way] }, r ? "" : "not run");
    return h("td", { "data-way": ways[way] }, h("button", { type: "button", class: "cell", onclick: () => see(f.name, way) }, h("span", { class: `v ${r.says}` }, h("i", { class: r.says }), says[r.says]), r.says === "fine" ? h("span", { class: "road" }, roads[r.road]) : r.made_up ? h("span", { class: "road" }, `with ${r.made_up.length} made-up result${r.made_up.length === 1 ? "" : "s"}`) : null));
  };
  $("all").append(...[h("h2", { id: "all-title" }, `${n} wrong functions, and what I was told`),
    h("p", {}, "Every function is a formula from a textbook, a law or a weather service. The documentation is right, and the code is wrong in one place. The same small model worked on each of them."),
    ...Object.keys(ways).map(row),
    h("table", { class: "runs" }, h("thead", {}, h("tr", {}, h("th", {}, "Function and mistake"), Object.values(ways).map((w) => h("th", {}, w)))),
      h("tbody", {}, data.functions.map((f) => h("tr", {}, h("th", { scope: "row" }, h("code", {}, f.name), h("br"), h("span", { class: "small" }, f.kind)), Object.keys(ways).map((way) => cell(f, way))))))].filter(Boolean));
}

const { title, lead, under } = top({ data });
$("told-title").append(...title.map((t) => h("span", {}, t)));
$("lead").textContent = lead; $("under").textContent = under;
open(data.pairs, () => $("told").scrollIntoView({ behavior: still ? "instant" : "smooth" }));
drawWall();
drawFilm();
drawCases();
$("changes").append(...changes({ data, h, open: (text, name, way) => link(text, () => see(name, way)) }));
drawAll();
$("how").append(...how({ data, h }));

$("sound").onclick = (e) => { const on = e.target.getAttribute("aria-pressed") !== "true"; e.target.setAttribute("aria-pressed", on); e.target.textContent = `Sound ${on ? "on" : "off"}`; setSound(on); if (on) thump(0.5); };
/** A link such as #remaining.answers-first opens that run. */
const fromLink = () => { const [name, way] = decodeURIComponent(location.hash.slice(1)).split("."); if (run(name, way)) see(name, way); };
addEventListener("hashchange", fromLink); fromLink();
