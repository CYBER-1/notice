/** What is glazed onto the tiles: the title, a staff that reads the water's height, and the line where the water belongs. */

const FACE = '"Hammersmith One", "Gill Sans", sans-serif';

/** The colours of the glaze by day and by night. */
const STAFF = { staff: "#ffd428", mark: "#14191f", figure: "#14191f" };
const DAY = { ...STAFF, title: "#0a3b86", line: "#cf2c14" }, NIGHT = { ...STAFF, title: "#ffffff", line: "#ff5a3c" };

/** Draws onto a canvas the size of the first part of the page. `at(mm)` gives the height on the page for a depth of water. */
export function paintWall(canvas, { width, height, fine, night, title, staff, at, right }) {
  canvas.width = Math.round(width * fine);
  canvas.height = Math.round(height * fine);
  const c = canvas.getContext("2d"), color = night ? NIGHT : DAY;
  c.scale(fine, fine);

  c.fillStyle = color.title;
  c.textBaseline = "alphabetic";
  for (const { text, x, y, size, spacing } of title) {
    c.font = `400 ${size}px ${FACE}`;
    if ("letterSpacing" in c) c.letterSpacing = `${spacing}px`;
    const { fontBoundingBoxAscent: up, fontBoundingBoxDescent: down } = c.measureText(text);
    c.fillText(text, x, y + (size - (up + down)) / 2 + up);
  }
  if ("letterSpacing" in c) c.letterSpacing = "0px";

  // The line where the published equation puts the water.
  const { left, wide, from } = staff, y = Math.round(at(right));
  c.strokeStyle = color.line;
  c.lineWidth = 4;
  c.setLineDash([16, 9]);
  c.beginPath();
  c.moveTo(from, y);
  c.lineTo(left - 8, y);
  c.stroke();
  c.setLineDash([]);

  // The staff, as it stands in rivers: black on yellow, 50 mm at a time, with a figure every 100 mm.
  const step = at(0) - at(10), bar = wide * .30, { top, foot } = staff;
  c.fillStyle = color.mark;
  c.fillRect(left, top, wide, foot - top);
  c.fillStyle = color.staff;
  c.fillRect(left + 2.5, top + 2.5, wide - 5, foot - top - 5);
  for (let mm = 0; mm < 1000; mm += 100) {
    c.fillStyle = color.mark;
    c.fillRect(left + 2, at(mm + 50), bar, 5 * step);
    if (step > 3.4) for (let small = 60; small < 100; small += 20) c.fillRect(left + 2, at(mm + small + 10), bar * .6, step);
  }
  c.fillStyle = color.figure;
  c.textAlign = "right";
  for (let mm = 0; mm <= 1000; mm += 100) {
    const size = Math.min(wide * .34, 7.6 * step);
    c.font = `400 ${size}px ${FACE}`;
    c.fillText(String(mm), left + wide - 6, at(mm) + size * .36);
  }
  c.textAlign = "left";
}
