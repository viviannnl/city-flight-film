---
name: city-flight-film
description: Make a short realistic film (10-30 s, 1080p60) of a real city street built in three.js from real building data, that opens as a flat telephoto "2D" frame, snaps open into 3D, dives into the street, flies down it fast and ends on a landmark view (a harbour skyline, a tower, a bridge, a square). Covers getting and converting real building geometry, designing building fronts and signs that read as real tenants, the flat-to-3D choreography and day-to-night change, detailing a far landmark scene from reference photos (boats, a wheel, lit towers, hills, water), checking every change on stills, and rendering full quality without freezing a small laptop. Use whenever the user wants a fly-through, flight, dolly-zoom or "2D to 3D" video of a real place or neighbourhood (Mong Kok, Shibuya, Times Square, their own street), a realistic rather than illustrated perspective-illusion clip, a city film from OSM or government 3D tiles, to add detail to a skyline, harbour or landmark in such a scene, or to render a heavy three.js film safely. For a short illustrated line-art loop with no real data, use perspective-illusion instead.
---

# City flight film

A one-way short film of a real street: a flat, drawing-like frame of building fronts opens into deep 3D, the camera drops into the street and flies down it, and the film ends on a landmark view. Everything is one three.js page rendered frame by frame through a headless browser.

This skill sits on top of `perspective-illusion`, which owns the dolly-zoom camera rig, the shot table and the fast preview renderer. Read that skill's SKILL.md first if it is installed and start from its `scramble_night.html` template. What this skill adds is what that one does not cover: real geometry, a believable city, a route, a landmark ending, and a render that survives a laptop.

## How the work goes

The order matters more than any single technique, because each stage is cheap to change only until the next one is built on it.

1. **Agree the film in words.** Place, which way the camera faces, where it ends, era and mood, length. Restate any described camera move as world motion versus screen motion before building it ("the camera stays still and the lens opens" is not "the camera pushes in"), because the two readings produce different films and a wrong guess costs a full iteration.
2. **Get real geometry** and block the street out: see [references/data.md](references/data.md).
3. **Route first, detail after.** Get the whole camera path approved on a rough half-size preview before polishing any building. A change of direction or ending throws away detail work.
4. **The opening frame**, designed building by building, shown as a full-size still before any video is re-rendered. It is on screen longest and it is where "this looks fake" comes from.
5. **Street walls, signs, street life**, then **the landmark ending**: see [references/scene-detail.md](references/scene-detail.md).
6. **Final render** only after the preview is approved, with `render_safe.mjs`.

Testing runs alongside every stage, in three tiers (see "Tests: three tiers"): quick checks after every edit, preview-quality motion tests before anything is shown, and a frame-by-frame test of the final. A preview that has not been through tier 2 is not ready to show.

Show stills before video, previews before finals, and ask before starting a final. The person steering the film can judge a still in seconds; a wrong final costs ten minutes and their attention.

## Set up the project folder

```
mkdir -p <project>/stills && cd <project>
printf '{"type":"module"}' > package.json && npm i three@0.170.0 playwright@1.60.0
cp ~/.claude/skills/city-flight-film/scripts/*.mjs ~/.claude/skills/city-flight-film/scripts/*.sh ~/.claude/skills/city-flight-film/scripts/*_check.py .
```

Copy the scripts in rather than running them from the skill folder: they import `playwright`, and node looks for it beside the script, not in the folder you run from.

## Choreography that worked

Timings below are from a 20.3 s film and are a starting point, not a rule.

- **Flat frame** (0-0.8 s): level camera, very long lens, far back and high enough that the frame's bottom edge sits at street level. An empty reflective foreground reads as water, so crop it out.
- **Open and fold, twice, quickly**: a shallow opening first (lens to about 30°), back to flat, then a much deeper one (about 98°, camera a few metres lower). Each takes roughly a second each way. Two quick in-outs read as a trick; one slow one reads as a camera move.
- **The 3D hold is locked off.** No drift at all while it holds: only the street moves. A motion check will report it as a still; that is intended.
- **Day in 2D, night in 3D.** The flat frame is daylight; it falls to night as the street opens, returns to day when it folds flat, and stays night for good during the dive. Give every glowing material a day and a night state and switch lights on at staggered thresholds, so the change is not a fade.
- **Glide, then dive.** After the last fold the camera flies level for a moment, then the floor drops away and it plunges to street level with signs overhead.
- **Flight.** Forward travel is its own track, separate from the shot table, starting gently while the lens is still opening and peaking mid-street. If the travel only starts when a shot finishes, the film stalls for a beat between the opening and the flight. The flight should feel fast: legibility of signs in flight does not matter, the whoosh does.
- **Arrival.** A wide shot at the water's edge or square, then the lens tightens on the landmark.
- A one-way film clamps time at both ends. Never wrap it like a loop, or the last motion-blurred frame blends with the first.

## Rules of thumb that came from mistakes

- **No random billboards.** Procedural, over-dense, over-bright signage is the fastest way to lose the viewer: nobody can tell where one building stops or what it is. Design each front with a readable logic (see scene-detail.md).
- **Invent every brand and name.** Real logos and characters from a reference get replaced by made-up text. Keep any credit line the data licence requires on screen.
- **A random stream per block.** Any code that draws random numbers gets its own local generator. Adding one call to a shared generator reshuffles every approved design that comes after it.
- **Work out what a thing is on screen before modelling it.** Metres per pixel at the subject's distance, and how much a flat surface is squeezed at the camera's height, decide whether a detail is worth building. The arithmetic is in scene-detail.md; skipping it is how you end up with a wake three pixels thin.
- **Back up before each approved change** (`index_route12.html`, `final_old.mp4`). Approval is per version, and the person will ask to go back.
- **Their reference pictures are the brief.** If the session was interrupted and the pictures are gone, recover them with `python3 ~/.claude/skills/city-flight-film/scripts/recover_refs.py <transcript.jsonl> <out_dir>` instead of working from memory of what they showed.

## Checking: every change, the whole film

A change to one shader can break a shot ten seconds away, and a still can look fine while a material failed to compile. This is the first part of tier 1 below.

```
./check.sh index.html 0,4.3,8.6,13,15.6,19.5 name      # stills + grid in stills/, exits 1 on any page or shader error
./contact_sheet.sh final.mp4 sheet.jpg                  # 24 frames across the film in one picture
```

- Run `check.sh` after every edit and read its verdict before looking at pictures.
- Include times from every section, not only the one you touched, and look at the grid.
- For anything small on screen, crop and enlarge it (`ffmpeg -vf "crop=w:h:x:y,scale=1920:-1"`) before judging it. Most of the faults found on this kind of film were invisible at full-frame size.
- Say what you looked at and what you did not. "24 frames spread across the film, not every frame" is the honest claim; let the person watch the whole thing.

## Tests: three tiers

A film can pass every still and contact sheet and still flash, because each frame on its own looks plausible. These tests exist because that happened three times on one film, each time after the work had been reported as checked: single frames where a third of the picture jumped in brightness, a far sign blinking, and blocks of colour popping into the water for six frames. None of them needs the final render to be found. Run the cheapest tier that can catch a fault as early as possible, and treat a later tier catching something as a sign an earlier one is missing a test.

### Tier 1: after every edit (seconds)

```
./check.sh index.html 0,4.3,8.6,13,15.6,19.5 name             # page and shader errors, stills, grid
node depth_check.mjs index.html 0,4.3,8.6,13,15.5,17,19.5      # surfaces too close for the depth buffer
python3 geometry_check.py buildings.bin far_shore.bin          # when the data changes: zero-area and sliver triangles
```

`depth_check.mjs` renders each time twice with the near plane moved slightly. Nothing visible should change; where two surfaces are closer than the depth buffer can separate, the winner flips. It saves `depth_<t>.png` with the unstable pixels in magenta.

### Tier 2: before showing a preview (a minute or two)

```
./preview_test.sh index.html 14 20.3                            # calm stretches: half size, 30 fps, then the flash and pop tests
node audit_values.mjs index.html --to=20.3 --every=4            # NaN, infinite, negative or absurdly bright pixels before the bloom
```

Motion faults live in the calm parts of a film: holds, slow push-ins, the landmark ending. Fast flight hides them and the tests cannot judge it anyway. `preview_test.sh` renders a stretch at preview quality (about 12 s of work per second of film) and runs `flash_check.py` on the frames. Run it over every calm stretch. A fault in the picture's logic shows at any resolution: the colour blocks in the water were found this way in a 35-second run, after two full renders had missed them.

`audit_values.mjs` walks the film with the same sub-samples the final uses and reads each one back before the bloom. One invalid pixel is invisible in a still; the bloom's blurs spread it into nested rectangles and full-height lines for a single frame. The audit names the frame, the sub-sample and the pixel. To find the shader at fault, hide scene objects one at a time at that sub-sample until the count drops to zero. `--every=1` checks everything and takes longer than the render itself; use it on the section that failed.

### Tier 3: after the final render (a minute)

```
python3 flash_check.py frames                                   # every final frame: one-frame flashes, colour pops
./contact_sheet.sh final.mp4 sheet.jpg
```

The backstop for what only full size shows: lights smaller than a pixel, and a bad pixel that occurs in one sub-sample of one frame, which a sampled audit can miss.

### Reading the results

- `flash_check.py` runs two tests. *Flashes* (a large area jumps for exactly one frame) had no false alarms, including in fast motion; any hit is real. *Pops* (a block of colour appears for a few frames and returns) is judged only where the picture is calm, and says how many frames that covered. It also reports foreground objects that cross a calm background in a few frames (a palm, a lamp post, a clock tower sweeping past the skyline) and some bright edges sliding by in a slow zoom, so treat its lines as places to look: crop that spot over ten consecutive frames before deciding. A real pop has a sharp edge and appears from nothing.
- When a test names a place and time, look at consecutive frames of that spot, enlarged, before theorising. The cause of the colour blocks was visible in the shape of one of them, after four plausible explanations had each been tested and ruled out.
- When the cause is not obvious, build the experiment that isolates it: hide one object, change one pass, move one parameter. Keep the experiment on a copy of the page so wrong guesses never reach the film.
- Tell the person which tiers ran and what they covered. "Preview tests on 14-20 s, flash test on all final frames, pops judged on 659 of 1218 frames" is the honest claim.
- Give the page a clean-up pass in front of the bloom regardless (see [references/engine.md](references/engine.md)); it turns an invalid pixel into a black one. Then fix the source anyway.

What these found on one film, as a guide to where to look:

| Symptom | Cause | Fix |
|---|---|---|
| Rectangles and thin lines across the whole frame for one frame | The sky shader divided by `d.y + .15`, which is zero just below the horizon; the water reflected that pixel | Divide by a value that cannot reach zero |
| A far sign blinking | Sign plane 7 cm in front of its wall at 1.5 km, near plane at 0.3 m | A clear metre of separation at that distance; near plane as far out as the shot allows |
| A patch of far facade crawling | Survey buildings share wall planes with their neighbours | A tiny fixed depth step per building in the vertex shader |
| Lights and their reflections shimmering on a slow shot | The renderer picks its minimum of four sub-samples exactly when motion is slow | Render that section with `--mink=16` |
| Blocks of white, yellow or pink popping into the near water for a few frames, with sharp edges | The reflection was drawn only as large as the frame; water at the bottom reflects things above the top, the lookup ran off the mirror image and repeated its edge row, so a bright roof touching the top of the frame coloured a whole patch | Draw the reflection over a taller and wider view than the frame (2.4x and 1.2x here) and scale the lookups to match |
| A band of far water that changes with any tiny perturbation | Wave detail finer than a pixel, sampled once per pixel | More sub-samples; it is why `depth_check` leaves the water out |

## Rendering

```
node render_fast.mjs index.html preview.mp4 --preview --to=20.3     # half size, 30 fps, about a minute
node render_safe.mjs index.html frames --to=20.3                    # 1920x1080, one PNG per frame, resumable
ffmpeg -y -framerate 60 -i frames/f%05d.png -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -movflags +faststart final.mp4
```

`--to` defaults to 10 s in both scripts; pass the film's real length or it stops early. `render_safe.mjs` names frames from 0 at `--from`, so a film can be rendered in sections with different `--mink` into separate folders and joined with ffmpeg's concat.

Use `render_fast.mjs` for previews only. At full size it sends up to 32 full-resolution renders to the GPU in one call during fast motion, and on an 8 GB machine that starved the window server until the desktop froze, leaving a half-written video. `render_safe.mjs` produces the same frames but renders in batches of four with a GPU sync and a short rest between them, writes each frame to disk so a stopped run resumes where it left off, restarts the browser every 150 frames, and stops on the first page or shader error. A 20 s film took about nine minutes that way.

The page must provide the hooks these scripts call (`window.renderManySafe` among them); they are listed in [references/engine.md](references/engine.md) with the code to add.

After the final: check the log for errors, count the frames, run `flash_check.py` on the frame folders, make the contact sheet, then open the video. The frame folders are about 2 GB each; offer to delete them once the film is accepted.

## Reference files

- [references/data.md](references/data.md): where real building geometry comes from, the scene frame, converting tiles, when to read it: at the start of a new place.
- [references/engine.md](references/engine.md): the page's render hooks, shot table, travel track, day/night, mirrored water. Read before writing or adapting the page.
- [references/scene-detail.md](references/scene-detail.md): designed building fronts, signs, street life, and the landmark scene (towers across water, hills, a ferry, a wheel, wakes), with the on-screen-size arithmetic. Read when asked to add detail or when something "looks fake".
