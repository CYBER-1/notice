/** The desk at the top: three pairs of reports, a stamp, and the one number that settles it. */
import { feed, h, ink, still, thump, tool, typed } from "./kit.js";
import { opening as say } from "./words.js";

const $ = (id) => document.getElementById(id);
const between = (x, lo, hi) => Math.min(Math.max(lo, hi), Math.max(lo, x));

export function open(pairs, onward) {
  const holder = $("pair"), next = $("next"), stamp = h("div", { id: "stamp" }, tool()), rows = pairs.map((p) => ({ ...p, order: Math.random() < 0.5 ? ["wrong", "right"] : ["right", "wrong"] }));
  let found = 0;
  document.body.append(stamp);
  addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse") return;
    const over = holder.classList.contains("ready") && e.target.closest?.(".sheet");
    stamp.classList.toggle("on", !!over); stamp.style.transform = `translate(${e.clientX - 75}px, ${e.clientY - 116}px)`;
  });

  const sheet = (p, letter, version, onstamp) => {
    const button = onstamp ? h("button", { type: "button", class: "here", "aria-label": `${say.button}: report ${letter}` }, say.button) : null;
    const e = h("article", { class: "sheet", "aria-label": `Report ${letter}` }, h("header", {}, h("b", {}, `${letter}: ${p.name}()`), h("span", {}, p.about)), typed(p[version].text), button);
    if (onstamp) e.addEventListener("click", (event) => {
      const r = e.getBoundingClientRect(), b = button.getBoundingClientRect(), byHand = event.detail > 0 && !event.target.closest(".here");
      const x = (byHand ? event.clientX : b.left + b.width / 2) - r.left, y = (byHand ? event.clientY : b.top + b.height / 2) - r.top;
      onstamp(e, x, y, event.detail === 0);
    });
    return e;
  };
  /** The stamp comes down on a sheet. */
  const press = (e, x, y) => {
    stamp.classList.add("down"); setTimeout(() => stamp.classList.remove("down", "on"), 190); thump();
    e.append(h("span", { class: "printed hit", style: `left:${between(x, 104, e.offsetWidth - 104)}px;top:${between(y, 60, e.offsetHeight - 46)}px;rotate:${(Math.random() * 14 - 9).toFixed(1)}deg` }, ink("BROKEN", "rough")));
  };
  const printout = ({ answers }) => h("div", { class: "out" }, h("p", {}, h("b", {}, say.told)), answers.map((a) => h("p", { class: a.no ? "no" : null }, a.call, h("br"), a.said)));

  function pair(i) {
    const p = rows[i]; let done = false;
    $("question").textContent = say.ask; $("task").textContent = i ? say.again(i + 1, rows.length) : say.task; next.replaceChildren();
    const reports = p.order.map((version, k) => {
      const box = h("div", { class: "report" });
      box.append(sheet(p, "AB"[k], version, (e, x, y, byKey) => {
        if (done) return; done = true; holder.className = "stamped"; press(e, x, y);
        const hit = version === "wrong"; found += hit;
        reports.forEach((r, n) => r.append(printout(p[p.order[n]]))); feed(8);
        const go = h("button", { type: "button", class: "plate", onclick: (event) => { i + 1 < rows.length ? pair(i + 1) : six(); scrollTo({ top: 0 }); if (event.detail === 0) document.querySelector("#desk .here, #next .plate").focus({ preventScroll: true }); } }, i + 1 < rows.length ? say.next : say.last);
        next.replaceChildren(h("p", {}, h("strong", {}, hit ? say.right : say.wrong), ` ${say.because(p.wrong.no)}`), go); if (byKey) go.focus({ preventScroll: true });
        // On a low screen the strip below would hide the printout with the "no".
        const hidden = reports[p.order.indexOf("wrong")].getBoundingClientRect().bottom + 14 - (innerHeight - next.offsetHeight);
        if (hidden > 0) scrollBy({ top: hidden, behavior: still ? "instant" : "smooth" });
      }));
      return box;
    });
    holder.className = "ready"; holder.replaceChildren(...reports);
  }
  function six() {
    $("question").textContent = say.found(found); $("task").textContent = say.six;
    holder.className = "six"; feed(12);
    holder.replaceChildren(...rows.flatMap((p, i) => p.order.map((version, k) => {
      const e = sheet(p, "AB"[k], version), { no } = p[version];
      return h("div", { class: "little", style: `--n:${i * 2 + k}` }, h("div", { class: "frame" }, e), h("p", { class: `out${no ? " no" : ""}` }, say.said, h("b", { class: no ? "no" : null }, String(no))));
    })));
    next.replaceChildren(h("p", {}, say.span), h("button", { type: "button", class: "plate", onclick: onward }, say.onward));
  }
  pair(0);
}
