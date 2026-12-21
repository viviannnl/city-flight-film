# The page: hooks, camera, time

One HTML page holds the scene. It never runs its own animation loop: the render scripts set the time and ask for a frame. That is what makes every frame reproducible and lets a render resume.

## Hooks the scripts need

| Hook | Used by | What it does |
|---|---|---|
| `?scale=.5` | previews, stills | Renders at a fraction of 1920x1080. |
| `window.READY` | all | Set to `true` after the first frame has drawn. |
| `#frame` | all | The element that is screenshotted (the canvas or its wrapper). |
| `window.probe(ms)` | `render_fast`, `render_safe` | Screen positions of a fixed set of world points at time `ms`, as `[x*960, y*540, z]`. The scripts compare two times to decide how many sub-frames the motion blur needs. |
| `window.renderMany(list)` | `render_fast`, `stills` | `list` is `[[ms, jitterX, jitterY], ...]`. Renders each into an accumulation target with weight `1/n`, then draws the average. |
| `window.renderManySafe(list)` | `render_safe` | The same picture, but async: after every 4 sub-renders it forces the GPU to finish and rests 10 ms. |

`renderManySafe`, next to an existing `renderMany` (`R` is the renderer, `accRT` a float render target, `step(ms)` advances the scene and places the camera, `draw()` returns the composed frame's texture):

```js
const _px = new Float32Array(4);
window.renderManySafe = async (list, batch = 4, rest = 10) => {
  R.setRenderTarget(accRT); R.setClearColor(0x000000, 1); R.clear(); accMat.uniforms.w.value = 1 / list.length; let i = 0;
  for (const [ms, jx, jy] of list) { window.setJitter(jx, jy); step(Math.min(LOOP - 1, Math.max(0, ms))); const tex = draw();
    accMat.uniforms.t.value = tex; const ac = R.autoClear; R.autoClear = false; R.setRenderTarget(accRT); R.render(accScene, postCam); R.autoClear = ac;
    if (++i % batch === 0 && i < list.length) { R.readRenderTargetPixels(accRT, 0, 0, 1, 1, _px); await new Promise((r) => setTimeout(r, rest)); } }
  R.setRenderTarget(null); R.render(outScene, postCam); window.setJitter(0, 0); };
```

Reading one pixel back is what makes the GPU actually finish; without it the queue still floods. Because the page has no animation loop, nothing else draws during the rests.

Also useful: `?day=0` and `?dayfix=x` to force the time of day while working on one state, and a debug query that shows the mirror texture.

## Hooks the tests need

| Hook | Used by | What it does |
|---|---|---|
| `window.auditValues(list, big)` | `audit_values.mjs` | Renders each `[ms, jx, jy]` sub-sample with every post pass after the scene render disabled, reads the half-float buffer back and returns a record for each sub-sample holding NaN, infinite, clearly negative or over-`big` values, with the pixel's position. |
| `window.__nearK` | `depth_check.mjs` | A multiplier on the camera's near plane, read where the camera is placed: `cam.near = near * (window.__nearK || 1)`. |
| `window.__noGround` | `depth_check.mjs` | When true, the ground/water mesh is left out of the main view. It is one huge triangle pair carrying fine procedural detail; moving the near plane re-clips it and shifts that detail by rounding error, which would drown the depth fights the test is looking for. |

Reading back for the audit, with `comp` the EffectComposer whose first pass is the scene render:

```js
const _half = new Uint16Array(PW * PH * 4);
window.auditValues = (list, big = 64) => { const on = comp.passes.map((q) => q.enabled); comp.passes.forEach((q, i) => { q.enabled = i === 0; });
  const out = [], bigBits = THREE.DataUtils.toHalfFloat(big);
  list.forEach(([ms, jx, jy], k) => { window.setJitter(jx, jy); step(ms); draw(); R.readRenderTargetPixels(comp.readBuffer, 0, 0, PW, PH, _half);
    let nan = 0, inf = 0, neg = 0, hot = 0, at = null, worst = 0;
    for (let i = 0; i < _half.length; i++) { if ((i & 3) === 3) continue; const v = _half[i], m = v & 0x7fff; let bad = 0;
      if (m > 0x7c00) { nan++; bad = 4; } else if (m === 0x7c00) { inf++; bad = 3; } else if (v > 0xb000) { neg++; bad = 1; } else if (v < 0x8000 && m > bigBits) { hot++; bad = 2; }
      if (bad > worst) { worst = bad; const px = i >> 2; at = [px % PW, PH - 1 - Math.floor(px / PW)]; } }
    if (worst) out.push({ k, ms, jit: [jx, jy], nan, inf, neg, hot, at }); });
  comp.passes.forEach((q, i) => { q.enabled = on[i]; }); R.setRenderTarget(null); window.setJitter(0, 0); return out; };
```

Check the bits on the CPU as above. A shader-side `isnan()` did not fire on this GPU even where the read-back showed NaN.

The clean-up pass, added to the composer directly after the scene render and before the bloom:

```js
const sane = new ShaderPass({ uniforms: { tDiffuse: { value: null } }, vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`,
  fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv;
    void main(){ vec3 c = texture2D(tDiffuse, vUv).rgb; bool bad = any(isnan(c)) || any(isinf(c)) || any(lessThan(c, vec3(-1.))) || any(greaterThan(c, vec3(1000.)));
      gl_FragColor = vec4(bad ? vec3(0.) : clamp(c, 0., 60.), 1.); }` });
```

Habits that keep invalid values out in the first place: never divide by something that can pass through zero (`d.y + .15` does, below the horizon); guard `normalize()` of data normals with `dot(n, n) > 1e-8`, since survey data holds triangles with no area; clamp after pushing saturation past 1, which can drive a channel negative; never `pow()` a value that can be negative.

Draw the reflection over a larger view than the frame. Water near the bottom of the picture reflects things above the top of it, and waves push lookups sideways too. With a mirror image only as large as the frame, those lookups clamp to its edge and a whole patch of water takes the colour of whatever touches the top of the frame. After placing the mirrored camera, widen its projection, and scale every lookup in the water shader by the same factors:

```js
const MIRX = 1.2, MIRY = 2.4;                       // mirror view relative to the frame; size the render target to keep its pixel density
// reflection pass, after place(mirrored shot):
const e = cam.projectionMatrix.elements; e[0] /= MIRX; e[8] /= MIRX; e[5] /= MIRY; e[9] /= MIRY;
cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
// water shader: const vec2 MS = vec2(1. / MIRX, 1. / MIRY);
// vec2 suv = vec2(.5 + .5 * MS.x * clip.x / clip.w, .5 - .5 * MS.y * clip.y / clip.w);   and every offset added to suv is multiplied by MS
```

When the water is drawn with a mirrored camera and the water mesh hidden, that camera sees whatever lies below the surface, such as building foundations in survey data. Discard fragments below the water level during the reflection pass.

## Camera

Shots are plain objects from the perspective-illusion rig, `{ x, y, zf, W, fov, H }`: camera side position and height, the focus plane and the width framed there, the lens, and where the horizon sits. Keeping `W` while changing `fov` is the dolly zoom. The camera is never tilted.

- `KEYS` is the timeline: `[[ms, "shotName"], ...]`, eased between neighbours. Holding a shot is two keys with the same name.
- Derive variants instead of retyping them: `openA = { ...open1, fov: 30 }`, `openB = { ...open1, fov: 98, y: 19 }`.
- **Forward travel is a separate function of time** added to `zf`, e.g. a smootherstep from the moment the last fold begins to the arrival. Shots then describe framing only, and the opening can still be finishing while the flight begins.
- Near and far planes follow the camera: `near = max(.3, (dist - 40) * .4)`, `far = dist + 5800`. Keep the near plane low enough that ground close to the camera is not clipped in the wide shots.
- A far backdrop can be dimmed from the flat view and brought up to full once the camera is in the street (one uniform driven by camera z).

## Time

- Everything animated registers a function in a `TICK` list called with `ms`; nothing reads the wall clock.
- `LOOP` is the film length in ms. Clamp, never wrap, in a one-way film.
- Day and night: one `DAY` uniform from a function of time. Each drawn building front has a day canvas and a night canvas; glowing materials are multiplied down in daylight; lamps and windows switch on at their own thresholds so the city lights up piece by piece.
- Running lights (letter-by-letter neon, border chases, bulb chases on a canopy, tri-vision slats turning to a new advert) are cheap `TICK` hooks and are the detail people notice.

## Reflections

three's `Reflector` breaks at a 2° telephoto from kilometres away. Use your own mirror pass: render the scene with the camera mirrored in the ground (`y -> -y`, `H -> -H`, ground hidden) into a half-float target, then sample it in the ground shader with flipped screen coordinates.

- Wet road: blur the sample vertically, add puddles and paint, and add pools of colour from the nearest sign lights.
- Open water: sum a few travelling waves into a slope, and take several mirror samples through slightly different facets with a large vertical and small sideways spread. That is what pulls each light into a long broken streak. Use a Fresnel term so water near the camera is dark and far water is a mirror.
- Billboarded quads built from `cross(dir, toCamera)` (rain, sparks) face away from the camera half the time: give them `side: DoubleSide`.
