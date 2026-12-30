/** The wall of planted mistakes: one tile for each, and what came of the one that is picked. */

const ENDS = { passed: "A wrong answer passed", noticed: "The tests noticed", same: "No answer changed" };
const escape = (text) => text.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);

function number(value) {
  if (typeof value !== "number") return value;
  const size = Math.abs(value);
  if (size !== 0 && (size >= 1e7 || size < 1e-3)) return value.toExponential(2).replace(/e\+?(-?)(\d+)/, " × 10<sup>$1$2</sup>").replace("<sup>-", "<sup>−");
  return value.toLocaleString("en-US", { maximumSignificantDigits: 4 }).replace("-", "−");
}
/** How full two glasses are that hold the right answer and the one the test was given. */
function glasses(from, to) {
  if (typeof from !== "number" || typeof to !== "number") return [.5, 0];
  const most = Math.max(Math.abs(from), Math.abs(to)) || 1;
  return [Math.abs(from) / most, Math.abs(to) / most];
}

export function marks(data, { calm, tile }) {
  const $ = (id) => document.getElementById(id);
  const wall = $("tiles"), panel = $("marks"), one = $("one"), legend = [...$("legend").querySelectorAll("button")];
  let kind = data[0], picked = 0, wide = 1;

  $("packages").innerHTML = data.map((p) => `<button type="button" data-key="${p.key}">${p.label}</button>`).join("");
  $("counts").innerHTML = data.map((p) => {
    const count = (end) => p.marks.filter((m) => m.end === end).length;
    return `<tr><th scope="row">${p.label}</th><td>${p.tests.toLocaleString("en-US")}</td><td>${p.marks.length}</td><td>${count("noticed")}</td><td>${count("passed")}</td><td>${count("same")}</td></tr>`;
  }).join("");

  /** Puts the wall on the grid of the tiles behind it. */
  function fit() {
    const size = tile();
    panel.style.margin = "0";
    const box = panel.getBoundingClientRect(), left = box.left + scrollX, top = box.top + scrollY, start = Math.ceil(left / size) * size;
    wide = Math.min(Math.floor((left + panel.parentElement.clientWidth - start) / size) - 2, 32);
    wall.style.setProperty("--tile", `${size}px`);
    wall.style.gridTemplateColumns = `repeat(${wide}, ${size}px)`;
    panel.style.marginLeft = `${start - left}px`;
    panel.style.marginTop = `${Math.ceil(top / size + .4) * size - top}px`;
  }

  function name(m) {
    const after = m.end === "passed" ? `a test was given ${typeof m.to === "number" ? m.to.toPrecision(3) : m.to} and passed` : ENDS[m.end].toLowerCase();
    return `${m.what}, line ${m.line}${m.in ? ` in ${m.in}` : ""}: ${after}`;
  }

  function came(m) {
    const run = m.tests === 1 ? "One test runs this line" : `${m.tests} tests run this line`;
    if (m.end === "passed") return `<span class="long"><code>${escape(m.test)}</code> was given a wrong answer from <code>${escape(m.by)}</code>, and it passed.</span>`;
    if (m.end === "noticed") return m.tests === 1 ? `${run}. It notices.` : `${run}, and at least one of them notices.`;
    return `${run}, and no answer changes.<span class="long"> The mistake is harmless, or no test uses data that would show it.</span>`;
  }

  function open(key) {
    kind = data.find((p) => p.key === key);
    for (const button of $("packages").children) button.setAttribute("aria-pressed", button.dataset.key === key);
    const count = (end) => kind.marks.filter((m) => m.end === end).length;
    $("about").innerHTML = `${kind.what} <strong>${kind.marks.length} mistakes, ${kind.tests.toLocaleString("en-US")} tests, and ${count("passed")} wrong ${count("passed") === 1 ? "answer" : "answers"} that ${count("passed") === 1 ? "passes" : "pass"}.</strong>`;
    for (const button of legend) button.querySelector("b").textContent = count(button.dataset.end);
    wall.replaceChildren(...kind.marks.map((m, i) => {
      const square = document.createElement("span");
      square.className = m.end;
      square.id = `m${i}`;
      square.setAttribute("role", "option");
      square.setAttribute("aria-label", name(m));
      square.tabIndex = -1;
      return square;
    }));
    if (!calm()) wall.animate([{ opacity: .2 }, { opacity: 1 }], { duration: 420, easing: "ease-out" });
    pick(kind.start);
  }

  /** Brings a tile into sight when it is outside the window or behind the explanation at its lower edge. */
  function reveal(square) {
    const { top, bottom } = square.getBoundingClientRect(), covered = one.getBoundingClientRect(), below = square.offsetHeight * 1.5;
    const floor = Math.min(innerHeight, covered.top > top - panel.offsetHeight && covered.bottom < innerHeight + 1 ? covered.top : innerHeight) - below;
    const by = bottom > floor ? bottom - floor : top < below ? top - below : 0;
    if (by) scrollBy({ top: by, behavior: calm() ? "auto" : "smooth" });
  }

  function pick(i, focus) {
    wall.children[picked]?.removeAttribute("aria-selected");
    if (wall.children[picked]) wall.children[picked].tabIndex = -1;
    picked = i;
    const square = wall.children[i], m = kind.marks[i];
    square.setAttribute("aria-selected", "true");
    square.tabIndex = 0;
    if (focus) square.focus({ preventScroll: true });
    const before = escape(m.code.slice(0, m.at)), after = escape(m.code.slice(m.at + m.was.length));
    const [full, given] = glasses(m.from, m.to);
    one.dataset.end = m.end;
    one.innerHTML = `
      <div class="what">
        <p class="where">${m.file}, line ${m.line}${m.in ? `, in ${m.in}` : ""}</p>
        <pre><code>${before}<del>${escape(m.was)}</del><ins>${escape(m.now)}</ins>${after}</code></pre>
        <p>${m.what[0].toUpperCase()}${m.what.slice(1)}. ${came(m)}</p>
      </div>
      ${m.end === "passed" ? `<dl class="measure">
        <div style="--full:${full}"><dt>Should be</dt><dd>${number(m.from)}</dd></div>
        <div style="--full:${given}" class="given${given > 0.999 && full < .5 ? " over" : ""}"><dt>The test got</dt><dd>${number(m.to)}</dd></div>
      </dl>` : ""}
      <button type="button" id="next">Next wrong answer</button>`;
    $("next").hidden = !kind.marks.some((x, n) => n !== i && x.end === "passed");
    if (focus !== undefined) reveal(square);
  }

  /** The next tile of a kind, from the one that is picked. */
  function next(end) {
    const n = kind.marks.length;
    for (let step = 1; step <= n; step++) if (kind.marks[(picked + step) % n].end === end) return (picked + step) % n;
    return picked;
  }

  $("packages").addEventListener("click", (event) => { const key = event.target.dataset.key; if (key) open(key); });
  one.addEventListener("click", (event) => { if (event.target.id === "next") { pick(next("passed"), false); $("next").focus({ preventScroll: true }); } });
  wall.addEventListener("click", (event) => { const at = [...wall.children].indexOf(event.target); if (at >= 0) pick(at, true); });
  wall.addEventListener("keydown", (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: wide, ArrowUp: -wide, Home: -picked, End: kind.marks.length - 1 - picked }[event.key];
    if (step === undefined || event.metaKey || event.ctrlKey || event.altKey) return;
    event.preventDefault();
    const to = picked + step;
    if (to >= 0 && to < kind.marks.length) pick(to, true);
  });
  for (const button of legend) {
    button.addEventListener("click", () => {
      const on = button.getAttribute("aria-pressed") !== "true";
      for (const other of legend) other.setAttribute("aria-pressed", on && other === button);
      wall.dataset.only = on ? button.dataset.end : "";
      if (on) pick(kind.marks[picked].end === button.dataset.end ? picked : next(button.dataset.end));
    });
  }

  fit();
  open(data[0].key);
  return { fit };
}
