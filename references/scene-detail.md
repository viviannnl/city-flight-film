# Making it read as a real place

Contents: how big is it on screen · building fronts · signs · street life · the landmark scene (towers, hills, boats, wake, wheel) · working from reference pictures.

## First: how big is it on screen?

Two numbers decide what is worth modelling.

- **Metres per pixel** at the subject: `2 * distance * tan(fov / 2) / 1080`. A skyline 1500 m away through a 34° lens is 0.85 m per pixel, so a 3.9 m storey is 4-5 pixels and a window is one or two. A hill 2600 m away is 1.5 m per pixel.
- **Squeeze of flat things**: a horizontal surface of depth `d` seen from height `h` at distance `D` covers about `h * d / D²` radians of screen height. From 8 m up, a 67 m wide wake 235 m away is under 20 pixels tall, and a 2 m foam line inside it is half a pixel.

Consequences:

- Details smaller than a pixel sparkle. Either melt them into an even glow with distance (`fwidth`-based fade) or make them bigger than life.
- Anything flat on water or ground seen from a low camera must be drawn broad and bright, and given something that stands up (foam with height), or it will not exist on screen. If the user wants it to look like a photo taken from a hill, say that the camera height is the limit and offer to raise it.
- Stacking layers in depth adds no screen height at a grazing angle.

Crop and enlarge the area before deciding it is done.

## Building fronts

Random procedural facades are what users reject first: "no logic, I can't tell where a building starts or what it is". What works is a small set of hand-designed elevations.

- Each front is a drawing in metres on a canvas (40 px per metre is enough), with a clear frame, floor plates, and rooms you can see into.
- Give each building one readable idea: a restaurant building; an upstairs-shops building with a different trade on each floor (clinic, salon, tutorial centre, mahjong) and a floor directory; an old tenement over a pawn shop; a department store; a bank.
- Stand them as shallow boxes just in front of the real blocks. Street side walls are flat planes along the measured facade lines, divided by a table of z ranges and heights taken from the data, each segment carrying a designed elevation.
- Keep a source copy of the elevation code in its own file. It is the most re-edited code in the project.
- Typed facades for the rest (office, bank, hotel, old block) can be chosen per building in the shader.

## Signs

- Lay signs out **in the flat frame first** (a hero list placed by hand, then a packer for the rest), then push each one back to its real depth. The flat frame is where they are read; a layout made in 3D never stacks cleanly when flattened.
- Many signs, varied in shape and type, but with a few heroes and dark gaps. Dense and uniformly bright reads as noise.
- A few switched-off signs add realism on a wall, but check every sign against the flight, not only the flat frame: a dark sign hung low over the roadway becomes a black slab filling the middle of the picture when the camera passes under it. Light any that the camera flies close to, and keep such a change out of the random sequence and the light lists so the rest of the approved street does not shift (diff stills across the film to confirm only that sign changed).
- Whole sections of a building can glow as a sign. Put adverts only on walls that face the road, so the flanks of the flat frame stay dark.
- Sign light should spill: a couple of dozen sign lights fed to the facade and road shaders tint nearby walls, tarmac, cars and people.

## Street life

Buses, minibuses and taxis with lit destination boards, lamp posts, a planted divider, walking people, overhead cables. In the flight nobody reads them; in the 3D hold their motion is the only thing moving, which is what makes a locked-off hold feel alive.

## The landmark scene

The ending is held longest and viewed through the tightest lens, so boxes show.

### Towers across the water

Real geometry, one shader, every look derived from the building's part id and height:

- **Glass is not black.** Give each tower a tint (navy, teal, bronze, violet), a little lighter toward the top.
- **Windows**: two or three facade types (small punched, larger punched, ribbon floors). Split bays into panes with only some lit; mix warm light with some cool-white floors; dark plant floors every 20-odd storeys; lit podium and lobby levels; faint spandrels and mullions.
- **Readable from far**: multiply by a coarse block pattern of lit and unlit floors, and fade the fine grid into an even glow when cells get near a pixel.
- **Crowns**: each tower its own colour, height and pattern, some with none. One identical white cap on every tower is the thing people notice.
- **Colour**: about a third of towers carry a wash, vertical fins, a rainbow strip or a band of colour every eight floors; some have a rooftop name sign in invented block letters.
- **Landmarks** picked out by height: the tallest gets gold bands and the brightest crown; one gets a white criss-cross.
- A bright waterfront level feeds the reflections, and an additive glow plane behind the towers gives the city its haze.

### Hills behind

A flat plane with a ridge function, drawn in its shader:

- Lights are small round points of mixed size and warmth, clustered in terraces that follow the slope, dense low down and thinning to nothing at the ridge. Square cells scattered evenly look like a grid of pixels.
- Housing on the slope: groups of tall slim blocks (70-125 m, uneven width and height) in two rows, the back row higher and dimmer. Each face a few flats across with a dark lift core, some roofs with a plant room and a red aviation light, car-park decks and road lamps at the foot. Short isolated blocks look like stickers; a faint body colour and hiding the hill's own lights behind them makes them buildings.
- Dotted "road lamp" curves across the hill read as strings of beads. Leave them out.

### Boats

- Loft the hull from a plan curve with sheer (the deck line rising to bow and stern), not a box.
- Draw **one side elevation** on a large canvas (4096 px for a 36 m ferry) and map horizontal strips of it onto bands of different inset: hull, lower deck, upper deck. Windows, posts, benches, passengers, lifebuoys, fenders and the name are then drawn, not modelled, and still line up.
- Real pieces on top: wheelhouses, funnel, masts with a white masthead light and red and green side lights, a festoon of coloured bulbs, liferaft canisters, lamps under the roof edge.
- A lit saloon should be mostly warm light; openings on the far side are small and dim, or the deck reads dark.
- A second, smaller boat and a few moored lighters with lamps stop the water looking empty. Keep small craft out of the hero boat's silhouette at the final frame.
- Text is mirrored on the far side of a lofted hull, so do not turn a boat round to reverse it.

### Wake

Flat texture: apex at the bow, two wide arms opening behind, pale patchy water between them, fading astern and at the edges. Plus foam that stands up: a line along the waterline, a bow wave curling off each side, churn behind the stern, low ridges along the arms, all fading with distance. Check which end of the texture is at the bow for each direction of travel; a reversed texture shows as a hard edge at the tail.

### Observation wheel

Twin rims with LED points, thin cable spokes, hanging cabins counter-rotated every tick so they stay level, a lit hub disc, A-frame legs with cross ties, and a lit boarding hall at the foot.

## Working from reference pictures

- Put the reference and your current frame side by side and list the differences in plain terms before coding (shape, what is lit, colour, what is missing).
- Take structure and atmosphere from the reference; replace its brands and names with invented ones.
- When the user circles part of a frame, fix that and then crop the same area again to compare.
- After a detail pass, name what still falls short instead of calling it done. The user will usually pick exactly those points for the next round.
