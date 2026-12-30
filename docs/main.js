import { pool } from "./water.js";
import { paintWall } from "./paint.js";
import { scene } from "./scene.js";
import { marks } from "./marks.js";
import { mosaic, glasses } from "./mosaic.js";
import { lanes } from "./lanes.js";

const $ = (id) => document.getElementById(id);
const root = document.documentElement, wall = $("wall"), canvas = wall.querySelector("canvas"), hero = $("pool"), board = $("board"), reading = $("reading");
const still = matchMedia("(prefers-reduced-motion: reduce)"), dark = matchMedia("(prefers-color-scheme: dark)");
const calm = () => still.matches;
const night = () => (root.dataset.theme ? root.dataset.theme === "dark" : dark.matches);
const tile = () => (root.clientWidth < 700 ? 27 : 34);
const MORE = 160;  // pixels of wall drawn above and below the window, so that it is there before a fast scroll arrives

const story = await (await fetch("story.json")).json();
const painted = document.createElement("canvas");
let water = pool(canvas), fine = Math.min(devicePixelRatio || 1, 2), dirty = true, place = null, clock = 40;
const top = scene(story, { calm, changed: (size) => { dirty = true; if (size) layout(); } });

/* ---------- where things are ---------- */

function layout() {
  const width = root.clientWidth, height = hero.offsetHeight, narrow = width < 900;
  const gutter = parseFloat(getComputedStyle(hero).paddingRight), wide = narrow ? 46 : 78;
  const high = $("title").offsetTop + $("title").offsetHeight + (narrow ? 26 : 22), low = narrow ? board.offsetTop - 34 : height - 50;
  place = { width, height, narrow, high, board: board.offsetTop, at: (mm) => low - mm * (low - high) / 1000 };
  const left = width - gutter - wide, staff = { left, wide, top: high - 16, foot: low + 12, from: left - (narrow ? 200 : 316) };
  const title = [...$("title").children].map((line) => {
    const box = line.getBoundingClientRect(), style = getComputedStyle(line);
    return { text: line.textContent, x: box.left + scrollX, y: box.top + scrollY + (box.height - parseFloat(style.fontSize)) / 2, size: parseFloat(style.fontSize), spacing: parseFloat(style.letterSpacing) || 0 };
  });
  const sharp = Math.min(devicePixelRatio || 1, 2, water ? water.limit / Math.max(width, height) : 2);
  paintWall(painted, { width, height, fine: sharp, night: night(), title, staff, at: place.at, right: top.right });
  $("published").style.cssText = `right: ${width - left + 12}px; top: ${place.at(top.right)}px`;
  reading.style.right = narrow ? "" : `${width - left + 22}px`;
  if (water) {
    canvas.style.height = `${innerHeight + 2 * MORE}px`;
    water.fit(width, innerHeight + 2 * MORE, fine, tile(), [left, staff.top, left + wide, staff.foot]);
    water.paint(painted, width, height);
  }
  dirty = true;
}

/* ---------- every picture ---------- */

let last = 0, drawn = -1, pace = 16, count = 0;
function frame(now) {
  requestAnimationFrame(frame);
  if (document.hidden) { last = now; return; }
  const moving = dirty || top.moving() || scrollY !== drawn;
  if (!moving && (calm() || now - last < 30)) return;  // for water that only glitters, thirty pictures a second are enough
  const seconds = Math.min((now - last) / 1000, .05);
  if (moving && !dirty && now - last < 200) pace += (now - last - pace) * .06;
  last = now;
  drawn = scrollY;
  dirty = false;
  if (!calm()) clock += seconds;
  top.flow(seconds);

  const level = place.at(top.water.mm);
  board.style.setProperty("--line", `${level - place.board}px`);
  if (!place.narrow) {
    const tall = reading.offsetHeight, y = Math.max(place.at(top.right) + 12, level + 16);
    reading.style.transform = `translateY(${y + tall > place.height - 10 ? level - tall - 16 : y}px)`;
    reading.classList.toggle("above", level < place.high - 20);
  }
  if (!water) { $("flat").style.top = `${level}px`; return; }
  const from = Math.max(0, scrollY - MORE);
  canvas.style.transform = `translateY(${from}px)`;
  const stir = calm() ? .8 : Math.min(3, .9 + Math.abs(top.water.speed) / 420);
  water.draw({ top: from, level, time: clock, night: night() ? 1 : 0, stir, depth: root.scrollHeight, foot: $("floor").offsetTop + $("floor").offsetHeight - 170, rope: 1 });
  // A slow machine gets a coarser picture rather than a jerky one.
  if (++count > 40 && pace > 27 && fine > .8) { fine = Math.max(.75, fine * .75); pace = 16; count = 0; layout(); }
}

function flat() {
  water = null;
  document.body.classList.add("flat");
  const pond = document.createElement("div");
  pond.id = "flat";
  wall.replaceChildren(painted, pond);
}

/* ---------- start ---------- */

if (!water) flat();
canvas.addEventListener("webglcontextlost", () => { flat(); layout(); });
const FACES = ['400 60px "Hammersmith One"', "400 17px Cabin", "600 17px Cabin", '400 16px "Red Hat Mono"'];
await Promise.race([Promise.all(FACES.map((face) => document.fonts.load(face, "Aa0"))), new Promise((done) => { setTimeout(done, 2500); })]);
$("years").innerHTML = story.releases.map((r) => `<tr><th scope="row">${r.release}</th><td>${r.date}</td><td>${Math.round(r.year)} mm</td><td>${r.tests.filter((t) => t[2]).length} of ${r.tests.length}</td></tr>`).join("");
glasses($("glasses").querySelector("ul"), story.sources);
lanes(await (await fetch("lanes.json")).json(), { calm });

let tiles = null, width = 0;
function resize() {
  layout();
  if (root.clientWidth !== width) { width = root.clientWidth; mosaic($("mosaic"), "3.1880204359100004"); }
  tiles?.fit();
}
resize();
document.body.classList.add("ready");
new ResizeObserver(resize).observe(hero);
addEventListener("resize", resize);
for (const wish of [dark, still]) wish.addEventListener("change", layout);
new MutationObserver(layout).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
requestAnimationFrame(frame);
if (calm() || location.hash === "#still") top.release(story.releases.findIndex((r) => r.release === "1.3.1")); else top.play();
hero.addEventListener("pointerdown", (event) => { if (event.target.closest("label, button")) top.stop(); });

tiles = marks((await (await fetch("marks.json")).json()).packages, { calm, tile });
layout();
