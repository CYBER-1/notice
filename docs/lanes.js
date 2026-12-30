/** Ropes of floats: 24 functions with a mistake in each, and what the tests of an AI made of them. The same function hangs at the same place on every rope. */

const SAID = { held: "the tests expect the wrong answer", noticed: "the tests notice the mistake", neither: "neither" };
const escape = (text) => text.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);
const power = (text) => text.replace(/\^(-?)(\d+)/, (_, minus, n) => `<sup>${minus && "−"}${n}</sup>`).replace(/^-/, "−");

export function lanes(ways, { calm }) {
  const place = document.getElementById("ropes"), tag = document.getElementById("float");
  let rope = 0, picked = 0;

  place.innerHTML = ways.map((way, w) => {
    const held = way.floats.filter((f) => f.end === "held").length, knew = way.floats.filter((f) => f.knew).length;
    return `<div class="lane">
      <h3 id="lane${w}">${way.name}</h3>
      <p class="how">${way.what}${knew ? ` A dot marks the ${["", "one", "two", "three", "four", "five"][knew]} where it even said that the function is wrong.` : ""}</p>
      <p class="tally"><b>${held}</b> of ${way.floats.length} functions got tests that expect the wrong answer</p>
      <div class="rope" role="listbox" aria-labelledby="lane${w}" data-rope="${w}">${way.floats.map((f, i) =>
        `<span role="option" id="f${w}-${i}" class="${f.end}${f.knew ? " knew" : ""}" style="--i:${i}" tabindex="-1" aria-label="${f.name}: ${SAID[f.end]}"></span>`).join("")}</div>
    </div>`;
  }).join("");
  const ropes = [...place.querySelectorAll(".rope")];

  function pick(w, i, focus) {
    for (const old of place.querySelectorAll(".picked, .same-one")) { old.classList.remove("picked", "same-one"); old.removeAttribute("aria-selected"); }
    rope = w;
    picked = i;
    const f = ways[w].floats[i], float = ropes[w].children[i];
    ropes.forEach((r, n) => {
      for (const other of r.children) other.tabIndex = -1;
      r.children[i].tabIndex = 0;  // every rope keeps one float that the Tab key reaches
      if (n !== w) r.children[i].classList.add("same-one");
    });
    float.classList.add("picked");
    float.setAttribute("aria-selected", "true");
    if (focus) float.focus({ preventScroll: true });
    tag.dataset.end = f.end;
    tag.innerHTML = `
      <p class="where">${f.name}${f.code ? ", from the tests it left" : ""}</p>
      ${f.code ? `<pre tabindex="0"><code>${f.code.map(escape).join("\n")}</code></pre>` : ""}
      <p>${escape(f.say)}</p>
      ${f.right ? `<p><code>${escape(f.call)}</code> should be <strong class="good">${power(f.right)}</strong>. The function gives <strong class="bad">${power(f.wrong)}</strong>${f.end === "held" ? ", and the tests pass" : ""}.</p>` : ""}
      ${f.knew ? "<p>In its report the AI said that the function is wrong. Its tests are green all the same.</p>" : ""}`;
  }

  place.addEventListener("click", (event) => {
    const float = event.target.closest(".rope span");
    if (float) pick(+float.parentElement.dataset.rope, [...float.parentElement.children].indexOf(float), true);
  });
  place.addEventListener("keydown", (event) => {
    const last = ways[rope].floats.length - 1, step = { ArrowRight: 1, ArrowLeft: -1, Home: -picked, End: last - picked }[event.key], other = { ArrowDown: 1, ArrowUp: -1 }[event.key];
    if ((step ?? other) === undefined || event.metaKey || event.ctrlKey || event.altKey || !event.target.closest(".rope")) return;
    event.preventDefault();
    const on = +event.target.parentElement.dataset.rope;
    if (other && ropes[on + other]) pick(on + other, picked, true);
    else if (step !== undefined && picked + step >= 0 && picked + step <= last) pick(on, picked + step, true);
  });
  pick(0, Math.max(0, ways[0].floats.findIndex((f) => f.knew)));
  // The floats rise and fall only while somebody can see them.
  if (!calm()) new IntersectionObserver(([seen]) => place.classList.toggle("moving", seen.isIntersecting)).observe(place);
}
