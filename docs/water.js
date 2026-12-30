/** The pool behind the page: a tiled wall, what is glazed onto it, and the water in front. One shader on one canvas.
    All places are in page pixels, so the wall belongs to the page and scrolls with it. */

// The small waves whose bending light draws lines on the wall: direction, length in pixels, height.
const WAVES = [[.94, .34, 176, 7.2], [-.71, .70, 148, 5.8], [.26, .97, 127, 4.7], [-.97, -.22, 103, 3.4], [.62, -.78, 88, 2.7], [-.42, .91, 71, 1.9], [.99, -.12, 59, 1.35]];
const wave = ([x, y, length, height]) => {
  const k = (2 * Math.PI) / length, f = (n) => n.toFixed(6);
  return { phase: `dot(p, vec2(${f(x * k)}, ${f(y * k)})) + t * ${f(Math.sqrt(k) * 6.4)}`, slope: `vec2(${f(x * k * height)}, ${f(y * k * height)})`,
    bend: `vec3(${f(x * x * k * k * height)}, ${f(y * y * k * k * height)}, ${f(x * y * k * k * height)})` };
};

const VERTEX = "attribute vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }";
const FRAGMENT = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform vec2 size, painted;      // the picture and the painted part of the wall
uniform vec4 staff;              // left, top, right and bottom of the staff, which is screwed onto the tiles
uniform float scale, top, level, time, night, stir, tile, depth, foot, rope;
uniform sampler2D paint;

float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }

// The surface is a lens. Where it bends light together the wall is bright: one over the determinant of that map.
vec2 slope(vec2 p, float t) { vec2 s = vec2(0.); ${WAVES.map(wave).map((w) => `s += ${w.slope} * cos(${w.phase});`).join(" ")} return s; }
float light(vec2 p, float t, float far) {
  p -= far * slope(p, t);
  vec3 b = vec3(0.); ${WAVES.map(wave).map((w) => `b -= ${w.bend} * sin(${w.phase});`).join(" ")}
  float d = abs((1. + far * b.x) * (1. + far * b.y) - far * far * b.z * b.z);
  return min(.31 / (d + .045 + .0019 * far), 2.1);
}

void main() {
  vec2 at = vec2(gl_FragCoord.x, size.y * scale - gl_FragCoord.y) / scale + vec2(0., top);
  float wave = (sin(at.x * .021 + time * 1.7) * 1.5 + sin(at.x * .047 - time * 2.3) * .8 + sin(at.x * .0083 + time * .9) * 2.1) * stir;
  float below = at.y - level - wave;
  bool wet = below > 0.;

  vec2 q = at;
  float shine;
  if (wet) {
    float far = mix(30., 52., clamp(below / 900., 0., 1.));
    shine = light(vec2(at.x + .22 * below, at.y * 1.18), time * .62, far);
    float bend = min(below * .06, 1.);
    q += bend * vec2(3.4 * sin(at.y * .031 + time * 1.3) + 1.9 * sin(at.y * .083 - time * 1.9), 2.2 * cos(at.x * .027 + time * 1.1));
  } else {
    // what the water throws back at the dry wall: long soft lines that fade with height
    shine = light(vec2(at.x * .8, (2. * level - at.y) * .42 + 900.), time * .5, 46.) * exp(below * .0085) * .75;
  }

  // Below the foot of the wall lies the floor of the pool, seen in perspective, with the dark line of a lane.
  bool ground = q.y > foot;
  float lane = 0.;
  if (ground) {
    float away = 1. / (1. + (q.y - foot) * .011);
    q = vec2((q.x - size.x * .5) * away, foot + 620. * (1. - away));
    q.x += size.x * .5;
    float across = abs(q.x - size.x * .5);
    lane = max(step(across, tile * 1.5), step(across, tile * 4.5) * step(q.y - foot, tile * 3.) * step(tile, q.y - foot));
  }
  vec2 cell = floor(q / tile), inside = fract(q / tile) * tile;
  vec2 edge = min(inside, tile - inside);
  float near = min(edge.x, edge.y);
  float glazed = smoothstep(.45, 1.25, near), lip = 1. - smoothstep(1.2, 3.6, near);
  float screwed = q.x > staff.x && q.x < staff.z && q.y > staff.y && q.y < staff.w ? 1. : 0.;
  glazed = max(glazed, screwed);
  lip *= 1. - screwed;
  float tone = hash(cell) - .5, warm = hash(cell + 7.3) - .5;
  vec3 glaze = vec3(.918, .950, .940) + tone * .040 + warm * vec3(.016, 0., -.018);

  vec4 color = q.x > 0. && q.y > 0. && q.x < painted.x && q.y < painted.y ? texture2D(paint, q / painted) : vec4(0.);
  glaze = mix(glaze, color.rgb * (1. + tone * .16), color.a);
  if (ground) glaze = mix(glaze, vec3(.05, .12, .24) * (1. + tone), lane) * 1.06;
  // each tile has a rounded lip: light from above on its upper side, shadow on its lower one
  float up = edge.y < edge.x ? (inside.y < tile * .5 ? 1. : -1.) : (inside.x < tile * .5 ? .35 : -.35);
  glaze += lip * up * .060;
  // and a soft gleam of the sky across its face
  glaze += .030 * smoothstep(.75, 0., length(inside / tile - vec2(.30, .24)));
  vec3 wall = mix(vec3(.645, .735, .740), glaze, glazed);

  vec3 day = wall * mix(1.02, .93, smoothstep(0., 900., at.y)) + shine * vec3(.10, .125, .12);
  vec3 dark = wall * mix(vec3(.085, .125, .19), vec3(.19, .30, .38), exp(-abs(below) * .0055)) + shine * vec3(.04, .20, .23) * .75;
  if (wet) {
    float deep = clamp(at.y / depth, 0., 1.), thick = 1. - exp(-below * .0075);
    vec3 shallow = vec3(.72, .965, .985), middle = vec3(.22, .775, .870), low = vec3(.075, .500, .680), bottom = vec3(.028, .205, .360);
    vec3 tint = mix(shallow, deep < .4 ? mix(middle, low, deep / .4) : mix(low, bottom, (deep - .4) / .6), .30 + .70 * thick);
    tint = mix(tint, vec3(1., .985, .90), screwed * .55);  // it is bright enamel and close to the eye
    float strong = mix(1., .56, smoothstep(300., 1100., at.y)) * mix(1., .45, smoothstep(.1, .9, deep));
    day = wall * tint * mix(1., .90, thick) + (shine - .28) * mix(vec3(.36, .46, .44), vec3(.16, .34, .38), thick) * strong;
    dark = wall * tint * mix(vec3(.13, .40, .50), vec3(.05, .16, .27), smoothstep(0., .8, deep)) + (shine - .22) * vec3(.07, .43, .50) * strong * .62;
  }
  dark += color.rgb * color.a * (ground ? 0. : 1.) * (wet ? vec3(.20, .50, .56) : vec3(.72, .78, .84));  // at night the lettering and the staff are lit
  vec3 result = mix(day, dark, night);
  if (at.y > foot - 60.) result *= 1. - .30 * exp(-abs(at.y - foot) * .035);  // the corner is a little darker

  // the surface itself: a bright thread, and the darker mirror just under it
  float thread = exp(-abs(below - .5) * .8), mirror = wet ? exp(-below * .16) : 0.;
  result = mix(result, mix(vec3(.30, .70, .76), vec3(.03, .20, .27), night), mirror * .55);
  result += thread * mix(vec3(.34, .36, .36), vec3(.22, .44, .46), night);

  // the lane rope that floats on it: discs in groups of six
  float ride = below + 1.5;
  if (rope > .5 && abs(ride) < 12.) {
    float n = floor(at.x / 15.), x = fract(at.x / 15.) * 15. - 7.5, group = mod(floor(n / 6.), 2.);
    vec2 d = abs(vec2(x, ride)) - vec2(6.1 - 2.6, 9.4 - 2.6);
    float shape = length(max(d, 0.)) + min(max(d.x, d.y), 0.) - 2.6;
    float cover = 1. - smoothstep(-.6, .5, shape);
    vec3 disc = mix(vec3(.93, .24, .13), vec3(.985, .985, .97), group);
    float round_ = ride / 9.4;
    disc *= .80 + .34 * exp(-pow((round_ + .42) * 2.6, 2.)) - .24 * smoothstep(-.2, 1., round_) - .10 * smoothstep(3.2, 6., abs(x));
    disc = mix(disc, disc * vec3(.50, .86, .92), smoothstep(-.5, .8, below));
    disc *= mix(1., .55, night);
    result = mix(result, disc, cover);
  }
  gl_FragColor = vec4(result, 1.);
}`;

export function pool(canvas) {
  const gl = canvas.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power", preserveDrawingBuffer: location.hash === "#still" });
  if (!gl) return null;
  const program = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const shader = gl.createShader(kind);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) { console.warn(gl.getShaderInfoLog(shader)); return null; }
    gl.attachShader(program, shader);
  }
  gl.bindAttribLocation(program, 0, "p");
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const names = ["size", "painted", "staff", "scale", "top", "level", "time", "night", "stir", "tile", "depth", "foot", "rope"];
  const place = Object.fromEntries(names.map((name) => [name, gl.getUniformLocation(program, name)]));
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, side, gl.CLAMP_TO_EDGE);
  for (const way of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, way, gl.LINEAR);

  return {
    limit: gl.getParameter(gl.MAX_TEXTURE_SIZE),
    /** The size of the picture in page pixels, and how many of its own it has for each. */
    fit(width, height, fine, tile, staff) {
      canvas.width = Math.round(width * fine);
      canvas.height = Math.round(height * fine);
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2f(place.size, width, height);
      gl.uniform1f(place.scale, fine);
      gl.uniform1f(place.tile, tile);
      gl.uniform4f(place.staff, ...staff);
    },
    /** What is glazed onto the tiles: a drawing that covers the wall from its top left corner. */
    paint(drawing, width, height) {
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, drawing);
      gl.uniform2f(place.painted, width, height);
    },
    draw(now) {
      for (const name of ["top", "level", "night", "stir", "depth", "foot", "rope"]) gl.uniform1f(place[name], now[name]);
      gl.uniform1f(place.time, now.time % 3000);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
  };
}
