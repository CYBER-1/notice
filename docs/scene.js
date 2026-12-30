/** The pool at the top of the page: its height is what the program says, its lamps are the program's tests. */

const MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const whole = (n) => Math.round(n).toLocaleString("en-US");

const SAID = {
  "1.0.1": "The answer is a quarter too low from the start. The tests pass.",
  "1.1.0": "Still a quarter too low. There are more tests now, and all of them pass.",
  "1.2.1": "Still a quarter too low. One test fails, over another formula.",
  "1.2.2": "<strong>The authors correct the formula,</strong> and the pool stands where it should. No test comes with the correction. Three tests fail, over other formulas.",
  "1.3.1": "<strong>The code is rearranged and the correction gets lost.</strong> A quarter of the water is gone. All 41 tests pass.",
  "1.4.0": "Eighteen months later nobody has noticed. All 41 tests pass.",
  "1.5.0": "<strong>The newest release is still wrong,</strong> and all 41 tests pass. Someone reported it on December 23, 2026, after 33 months.",
};

// The lines of the formula that hold the thirteen places, as in pyet 1.5.0 but with aw and bw put right.
// A place is written as [n], and ~ is where a line turns on a narrow screen.
const CODE = `def penman(…, aw=[0], bw=[1],~ a=[2], b=-[3],
           albedo=[4],~ as1=[5], bs1=[6], …):
    fu   = aw [7] bw * wind
    num1 = dlt * ([8]) [9] den [10] lambd
    num2 = gamma * ([11]) * fu [12] den
    pet  = num1 + num2`;
const PLACES = [
  ["2.626", "26.26", "The first of the two numbers that were lost is ten times too large."],
  ["1.381", "13.81", "The second of the two numbers that were lost is ten times too large."],
  ["1.35", "13.5", "A number in the heat that the ground gives off is ten times too large."],
  ["0.35", "3.5", "A number in the heat that the ground gives off is ten times too large."],
  ["0.23", "2.3", "The share of sunlight that the ground throws back is ten times too large."],
  ["0.25", "2.5", "This number only counts when you give hours of sunshine instead of sunlight. No test of this formula does that."],
  ["0.5", "5", "This number only counts when you give hours of sunshine instead of sunlight. No test of this formula does that."],
  ["+", "-", "Now wind slows evaporation down instead of speeding it up."],
  ["rn - g", "g - rn", "The sun’s warmth now counts the wrong way round."],
  ["/", "*", "It multiplies where it should divide."],
  ["/", "*", "It multiplies where it should divide."],
  ["es - ea", "ea - es", "Dry air now slows evaporation down instead of speeding it up."],
  ["/", "*", "It multiplies where it should divide."],
];
const SPOKEN = { "/": "divided by", "*": "times", "+": "plus", "-": "minus" };

export function scene(data, { calm, changed }) {
  const $ = (id) => document.getElementById(id);
  const lamps = $("lamps").querySelector("ol"), board = $("board"), said = $("said"), verdict = $("verdict"), more = $("more");
  const right = data.right, tests = data.tests, hand = tests.filter((t) => t.hand).length;
  const water = { mm: data.releases[0].year, speed: 0, goal: data.releases[0].year };
  const tried = PLACES.map(() => ({}));  // what came of each mistake, without and with the eight tests
  let broken = -1, tour = null;

  /* ---------- the water ---------- */

  function fill(mm) {
    water.goal = mm;
    if (calm()) { water.mm = mm; water.speed = 0; }
    changed();
  }
  function flow(seconds) {
    water.speed += (15 * (water.goal - water.mm) - 5.4 * water.speed) * seconds;
    water.mm += water.speed * seconds;
    if (Math.abs(water.goal - water.mm) < .2 && Math.abs(water.speed) < 1) { water.mm = water.goal; water.speed = 0; }
    $("mm").textContent = whole(Math.max(0, water.mm));
    const off = Math.round(water.goal - right);
    $("off").textContent = Math.abs(off) < 9 ? "where it should be" : `${whole(Math.abs(off))} mm ${off < 0 ? "short" : "too much"}`;
    $("reading").classList.toggle("wrong", Math.abs(off) >= 9);
  }

  /* ---------- the lamps ---------- */

  function light(states) {
    while (lamps.children.length > states.length) lamps.lastChild.remove();
    while (lamps.children.length < states.length) lamps.append(document.createElement("li"));
    [...lamps.children].forEach((lamp, i) => {
      const { name, ok, hand } = states[i];
      lamp.className = `${ok ? "pass" : "fail"}${hand ? " hand" : ""}`;
      lamp.dataset.name = `${name}: ${ok ? "passes" : "fails"}`;
      if (!calm()) lamp.animate([{ filter: "brightness(.3) saturate(.4)" }, { filter: "none" }], { duration: 260, delay: i * 10, easing: "ease-out", fill: "backwards" });
    });
    const passed = states.filter((s) => s.ok).length;
    $("count").innerHTML = `<b>${passed} of ${states.length}</b> tests pass`;
    $("count").classList.toggle("alarm", passed < states.length);
  }

  /* ---------- the releases ---------- */

  $("releases").insertAdjacentHTML("beforeend", data.releases.map((r, i) => {
    const [year, month] = r.date.split("-");
    return `<label><input type="radio" name="release" value="${i}"><span><b>${r.release}</b><time datetime="${r.date}">${MONTHS[+month].slice(0, 3)} ${year}</time></span></label>`;
  }).join(""));
  const choices = [...$("releases").querySelectorAll("input")];

  function release(i) {
    const r = data.releases[i], [year, month] = r.date.split("-");
    choices[i].checked = true;
    fill(r.year);
    light(r.tests.map(([, name, ok]) => ({ name, ok })));
    said.innerHTML = `<span class="when">${MONTHS[+month]} ${year}.</span> ${SAID[r.release]}`;
  }
  for (const [i, choice] of choices.entries()) choice.addEventListener("change", () => { stop(); release(i); });

  /** Plays the releases once, in the order in which they came out. */
  function play() {
    const stay = { "1.0.1": 2600, "1.1.0": 1500, "1.2.1": 1500, "1.2.2": 4200, "1.3.1": 5200, "1.4.0": 3000 };
    const go = (i) => {
      release(i);
      const next = stay[data.releases[i].release];
      tour = next ? setTimeout(go, next, i + 1) : null;
    };
    go(0);
  }
  function stop() { clearTimeout(tour); tour = null; }

  /* ---------- the formula ---------- */

  $("code").innerHTML = CODE.replace(/^ +/gm, (space) => `<span class="in">${space}</span>`).replace(/~ /g, `<span class="turn">\n</span><span class="in turn">           </span><span class="space"> </span>`)
    .replace(/[&](?!amp;)/g, "&amp;").replace(/\[(\d+)\]/g, (_, n) => `<button type="button" class="place" data-n="${n}">${PLACES[n][0]}</button>`);
  const places = [...$("code").querySelectorAll(".place")].sort((a, b) => a.dataset.n - b.dataset.n);

  const states = (n) => {
    const failed = n < 0 ? [] : data.breaks[n].failed;
    return tests.map((t, i) => ({ ...t, ok: !failed.includes(i) })).filter((t) => more.checked || !t.hand);
  };
  /** noticed, passed (a wrong answer got through) or same (no answer changed) */
  const end = (n, all) => {
    const { failed, year } = data.breaks[n];
    return failed.some((i) => all || !tests[i].hand) ? "noticed" : Math.abs(year - right) < .5 ? "same" : "passed";
  };

  function show() {
    for (const [n, place] of places.entries()) {
      const [was, now] = PLACES[n], on = n === broken, word = (s) => SPOKEN[s] ?? s;
      if (place.textContent !== (on ? now : was)) {
        place.textContent = on ? now : was;
        if (!calm()) place.animate([{ transform: "rotateX(90deg)" }, { transform: "none" }], { duration: 240, easing: "cubic-bezier(.2,.9,.3,1.3)" });
      }
      place.setAttribute("aria-pressed", on);
      place.setAttribute("aria-label", on ? `${word(now)}, wrong. Put back ${word(was)}` : `${word(was)}. Change to ${word(now)}`);
      const came = tried[n][more.checked ? "all" : "own"];
      place.dataset.end = came ?? "";
    }
    $("mend").disabled = broken < 0;
  }

  function mistake(n, quiet) {
    broken = n;
    const list = states(n), failing = list.filter((t) => !t.ok), year = n < 0 ? right : data.breaks[n].year;
    if (n >= 0) tried[n][more.checked ? "all" : "own"] = end(n, more.checked);
    fill(year);
    light(list);
    show();
    if (quiet) return;
    if (n < 0) { verdict.innerHTML = `The pool stands at ${whole(right)} mm, where it should. All ${list.length} tests pass.`; return; }
    const what = PLACES[n][2], comes = `The year comes to ${whole(year)} mm.`;
    const names = failing.map((t) => `<code>${t.name}</code>${t.hand ? ", worked out by hand" : ""}`);
    verdict.innerHTML = {
      passed: `${what} ${comes} <strong class="bad">All ${list.length} tests pass.</strong>`,
      noticed: `${what} ${comes} <strong class="good">${failing.length === 1 ? "One test notices" : "Two tests notice"}:</strong> ${names.join(" and ")}.`,
      same: `${what} Nothing changes, and all ${list.length} tests pass.`,
    }[end(n, more.checked)];
  }

  function total() {
    const all = more.checked, ends = PLACES.map((_, n) => end(n, all)), count = (what) => ends.filter((e) => e === what).length;
    verdict.innerHTML = all
      ? `<strong class="good">With the ${hand} tests added, ${count("noticed")} of the 13 mistakes are noticed</strong> and no wrong answer gets through. The other two change nothing.`
      : `<strong class="bad">pyet’s own tests notice ${count("noticed")} of the 13 mistakes. Three wrong answers get through,</strong> and two of those are the numbers that were really lost. The other two change nothing.`;
  }

  function each() {
    stop();
    $("all").disabled = true;
    const pause = calm() ? 0 : 620;
    const go = (n) => {
      if (n < PLACES.length) { mistake(n, true); verdict.textContent = `Mistake ${n + 1} of 13. ${PLACES[n][2]}`; tour = setTimeout(go, pause, n + 1); return; }
      tour = null;
      mistake(-1, true);
      total();
      $("all").disabled = false;
    };
    go(0);
  }
  const halt = () => { stop(); $("all").disabled = false; };

  for (const [n, place] of places.entries()) place.addEventListener("click", () => { halt(); mistake(n === broken ? -1 : n); });
  $("mend").addEventListener("click", () => { halt(); mistake(-1); verdict.setAttribute("tabindex", "-1"); verdict.focus({ preventScroll: true }); });
  $("all").addEventListener("click", each);
  more.addEventListener("change", () => { halt(); mistake(broken); });

  function turn(breaking) {
    halt();
    $("story").hidden = breaking;
    $("breaking").hidden = !breaking;
    board.classList.toggle("open", breaking);
    if (breaking) mistake(-1); else release(data.releases.length - 1);
    changed(true);
    if (innerWidth < 900) scrollTo({ top: breaking ? $("published").offsetTop - $("lamps").offsetHeight - 50 : 0, behavior: calm() ? "auto" : "smooth" });
    (breaking ? places[0] : $("open")).focus({ preventScroll: true });
  }
  $("open").addEventListener("click", () => turn(true));
  $("close").addEventListener("click", () => turn(false));

  /* ---------- what each lamp is called ---------- */

  lamps.addEventListener("pointerover", (event) => {
    const lamp = event.target.closest("li");
    if (lamp) lamps.dataset.name = lamp.dataset.name;
  });
  lamps.addEventListener("pointerleave", () => { delete lamps.dataset.name; });

  release(0);
  show();
  return { water, right, flow, play, stop, release, playing: () => tour !== null, moving: () => water.speed !== 0 || water.mm !== water.goal };
}
