/** A number laid in small tiles, and the glasses that show how many answers have no source. */

const DIGITS = {
  0: "01110 10001 10011 10101 11001 10001 01110", 1: "00100 01100 00100 00100 00100 00100 01110", 2: "01110 10001 00001 00110 01000 10000 11111",
  3: "01110 10001 00001 00110 00001 10001 01110", 4: "00010 00110 01010 10010 11111 00010 00010", 5: "11111 10000 11110 00001 00001 10001 01110",
  6: "00110 01000 10000 11110 10001 10001 01110", 8: "01110 10001 10001 01110 10001 10001 01110", 9: "01110 10001 10001 01111 00001 00010 01100",
  ".": "0 0 0 0 0 0 1",
};
const PALE = ["#f2faf8", "#e6f4f3", "#dcf0f1", "#edf7f3", "#d3ebee"], BLUE = ["#0a3b86", "#0d4595", "#083274", "#1350a3"], EDGE = ["#1aa3bd", "#2bb2c8", "#1493ae"];

export function mosaic(canvas, text) {
  const room = canvas.parentElement.clientWidth, fine = Math.min(devicePixelRatio || 1, 2);
  const lines = room < 620 ? [text.slice(0, 9), text.slice(9)] : [text];
  const long = Math.max(...lines.map((line) => [...line].reduce((sum, c) => sum + DIGITS[c].indexOf(" ") + 1, -1)));
  const columns = long + 6, rows = lines.length * 9 + 5, size = Math.floor(room / columns * fine) / fine;
  canvas.width = columns * size * fine;
  canvas.height = rows * size * fine;
  canvas.style.width = `${columns * size}px`;
  const c = canvas.getContext("2d");
  c.scale(fine, fine);
  c.fillStyle = "#9fc3c9";
  c.fillRect(0, 0, columns * size, rows * size);
  // the same scatter of shades every time
  let seed = 7;
  const any = (list) => { seed = (seed * 48271) % 2147483647; return list[seed % list.length]; };
  const gap = Math.max(.6, size * .1), lay = (x, y, color) => {
    c.fillStyle = color;
    c.beginPath();
    c.roundRect(x * size + gap / 2, y * size + gap / 2, size - gap, size - gap, size * .12);
    c.fill();
  };
  for (let y = 0; y < rows; y++) for (let x = 0; x < columns; x++) lay(x, y, any(x === 0 || y === 0 || x === columns - 1 || y === rows - 1 ? EDGE : PALE));
  lines.forEach((line, row) => {
    let x = 3;
    for (const char of line) {
      const shape = DIGITS[char].split(" ");
      shape.forEach((bits, y) => [...bits].forEach((bit, dx) => { if (bit === "1") lay(x + dx, 3 + row * 9 + y, any(BLUE)); }));
      x += shape[0].length + 1;
    }
  });
}

export function glasses(list, sources) {
  list.innerHTML = sources.map(({ label, answers, silent, long }) => `<li style="--full:${silent / answers}">
    <span class="glass" aria-hidden="true"><i></i></span>
    <b>${Math.round(silent / answers * 100)}%</b> <span>${label}</span> <small>${silent.toLocaleString("en-US")} of ${answers.toLocaleString("en-US")}</small></li>`).join("");
}
