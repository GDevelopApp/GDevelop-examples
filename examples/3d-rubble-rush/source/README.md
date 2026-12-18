# Rubble Rush: sources

These scripts generate the Rubble Rush example: the project `../3d-rubble-rush.json` and the generated files in `../assets/` (textures, icons, some sounds). The destruction engine is written here in `engine/` and the building generator in `buildings/`; `extensions.py` puts them in the extensions of the project:

- **Destruction**: the engine, and its generic actions, conditions and expressions (blasts, holes, cuts, rays, what happened during the last frame, statistics, effects, quality), with the behaviors **Destructible** (3D boxes), **Wreckable** (cars) and **Stuck on a piece** (charges).
- **Destructible buildings**: the **Building** object, a building generated in its area, placed and resized in the scene editor.
- Small helpers of the game: **Score popups**, **Number formatting**, **Laser beam (3D)** and **Performance stats**.

The game itself (weapons, score, chain, messages, camera) is made with events.

Changes made in the GDevelop editor are overwritten by a rebuild: either keep working in the editor, or keep working here and rebuild.

## Rebuild the project

The build reads the GDevelop first person starter (`../../starting-first-person-shooter`). It copies models, sounds, particle presets, the title menu and the pause dialog from a checkout of the GDevelop-assets repository, next to GDevelop-examples or in the folder set by `GDEVELOP_ASSETS` (its `assets/public` folder). It takes the extensions of the touch controls, the gamepad and the menus from a checkout of the GDevelop-extensions repository, next to GDevelop-examples or in the folder set by `GDEVELOP_EXTENSIONS` (its `extensions` folder). The scripts need Python 3 with numpy and Pillow.

The project's UUID (`projectUuid`) is set in `build.py`, so a rebuild keeps it and the game stays the same game once published. The `IGNORED.md` file next to the project keeps the game out of the examples listed in GDevelop while it is being worked on.

Regenerate the textures, icons and sounds (only when their scripts change):

```bash
python3 gen_assets.py
```

```bash
python3 gen_sounds.py
```

```bash
python3 gen_materials.py
```

Write the project:

```bash
python3 build.py
```

| File | What it makes |
|---|---|
| `build.py` | The project: the title and city scenes, objects, Building instances, HUD, touch controls, scene events and the gameplay tests (from `tests/*.js`). A rebuild gives the same file when nothing changed. |
| `extensions.py` | The extensions: Destruction (from `engine/*.js`), Destructible buildings (from `buildings/*.js`) and the helpers. |
| `gen_materials.py` | The material textures and their normal maps (`../assets/mat/`): brick, stone, concrete, plaster, floors, roofs, siding, shingles, rubble, signs, clock. |
| `gen_assets.py` | UI images, road textures, weapon icons and touch buttons (`../assets/gen/`). |
| `gen_sounds.py` | The generated sounds (`../assets/sfx/`). |
| `glb_bounds.py` | Reads the size of a GLB model, to scale the models. |

## Scenes and screens

- **Title**: the "Glossy Casual" title menu of the asset store, over the city seen from above, with the best score and the controls of the device. "Play" starts the round.
- **City**: the round starts with the scene. The pause dialog of the asset store (Resume, Restart, Main menu) opens with the pause button, Escape or P, or when the browser's pointer lock is lost; it stops the scene (time scale 0). At 0:00, the results show the score, with "Play again" and "Main menu".

The game is 720 high and as wide as the screen (project setting "adapt width"). The left HUD stays at the left, the weapon bar, hints and dialogs follow the center, and the touch buttons follow the right edge (Anchor behavior). The weapon and the crosshair layers stay centered.

## Controls

The controls follow the last device used: a finger on the screen shows the touch controls, a key or a mouse click hides them, and a gamepad button or stick switches to the gamepad (global variable `ControlKind`, which also picks the hints). Touchscreens start with the touch controls.

| Keyboard and mouse | Touch | Gamepad | Action |
|---|---|---|---|
| Mouse (click to lock the pointer) | Drag on the right half | Right stick | Look around |
| WASD / Space | Floating joystick on the left half / jump button | Left stick / A | Move / jump |
| 1, 2, 3, 4, Q or the mouse wheel | Tap a weapon of the bar | LB, RB or the D-pad | Rocket launcher, cutter, charges, cannon |
| Left click | Quick tap on the right half, or the fire button | RT | Fire a rocket, hold the beam, plant a charge (5 at most), fire the cannon |
| Right click, F or E | Detonate button (shown once a charge is planted) | LT | Detonate the charges |
| Escape or P | Pause button (top right) | Start | Pause |

The touch controls come from the first person starter: the "Multitouch joystick" extension moves the player, and the "Mouse pointer lock" extension follows the finger that drags on the right half, as it follows the mouse. The game embeds a fixed version of that extension (`extensions/`, see its README): it follows the fingers of iOS, whose touch identifiers are negative, and it tells when the browser refuses the lock for good (embedded players). There, the mouse drags the camera while its button is held, a quick click fires, and the round does not pause when the button is released. Holding the fire button keeps firing while the finger slides off it to aim, which is how the cutter cuts.

The gamepad controls use the "Gamepads" extension: its first person mapper turns the camera with the right stick, its shooter mapper walks and jumps, and the scene events map the triggers and bumpers. Big blasts make the gamepad vibrate. The title menu and the pause dialog are navigated with the stick or the D-pad and A; on the results screen, A plays again and B goes to the main menu.

The "First person camera" events put the camera at the eyes of the player every frame. The mouse-look behavior only moves the camera while the pointer is locked: a finger only "locks" it while it drags to aim, and a browser can refuse to lock it again just after Escape left the lock. Without these events, the camera would stay behind while the player walks, then jump to the player.

Scoring (in the "Score" events): every ton of building brought down is worth 40 points, a wrecked car 750 and a building that loses half its mass 5,000. Each blast, hole or collapse within 2.5 seconds of the previous one makes the chain longer, and every 6 of them add 1 to the multiplier (up to x5).

F2 shows the frame rate, the draw calls, the triangles and the pieces; F3 changes the quality preset of the destruction (High, Medium, Low).

## The Destruction extension

### What the events use

| Group | Actions, conditions and expressions |
|---|---|
| Damage | `Explode` (position, radius, power), `PunchHole` (a ray: position, direction, distance, radius, depth), `Cut` (a beam for this frame: position, direction, distance, power), `PunchedPieces()` |
| Rays | `CastRay` (action) and `Raycast` (condition: it hit something), glass: stop, ignore or shatter; `RayEndX/Y/Z()` (the point hit, or the end of the ray when it hit nothing), `RayHitX/Y/Z()`, `RayHitNormalX/Y/Z()`, `RayHitDistance()`, `RayHitKind()` (Piece, Glass, Object, Building, Ground) |
| Last frame | `TonsDown()`, `CollapsedTons()`, `ImpactIntensity()`, `ExplosionsCount()`, `DemolishedBuildingsCount()`, `DemolishedBuildingName(index)`, `IsInBlast` (picks the objects in a blast) |
| Statistics | `Tons()`, `BuildingsDown()`, `BuildingsCount()`, `StandingPieces()`, `MovingPieces()`, `PiecesBroken()` |
| Effects | `SetEffectObject` (explosion, smoke, dust, debris smoke, sparks: the objects created), `SetSound` (explosion, collapse, crush, impact), `SetDemolishedRatio` |
| Quality | `SetQuality` (Low, Medium, High), `SetMaxFallingPieces`, `SetMaxDebris`, `SetDebrisShadows`, `SetEffectsRate`, `Quality()` |

The engine is updated by the extension at the end of each frame. What happened during a frame (tons brought down, explosions, demolished buildings, wrecked objects) is read by the events of the next frame: the scoring in the game's events is `Destruction::TonsDown() * 40 * Multiplier`, a demolished building is `Destruction::DemolishedBuildingsCount()`, and so on.

Behaviors:

- **Destructible** (3D box): the box becomes pieces of a material (brick, stone, concrete, plaster, wood, metal, glass, sidewalk), in parts of a size that can break apart. Its strength, density, fragment size and how far it holds sideways or hanging are properties (0 keeps the material's). Unchecking "Can break" draws the box with the pieces, in one draw call for all such boxes: the sidewalks of the game are drawn like this, with "Debris land on it". A box made breakable is not counted as a building (a demolished wall is not a demolished building). In front of the Grand Hotel, a brick wall, two concrete barriers and wood crates show it.
- **Wreckable**: blasts push the object (with its 3D physics behavior) and lower its health, the cannon and the cutter too; at 0 it is wrecked, with a blast. The condition "Was wrecked" lets the events replace it (the cars become burning wrecks).
- **Stuck on a piece**: the object sticks on the standing piece it is planted on and falls with it; "Lost its piece" tells when that piece broke with nothing left there (a charge then goes off).

### How the engine works (`engine/`)

The files are concatenated in order.

### Pieces (`01_core.js`)

A building is a set of boxes ("pieces"), each with a composite material. A brick wall has brick outside, plaster inside and broken masonry on its cut faces; a slab has a floor on top and a ceiling below. Every face of a piece stores which of these looks it shows, so a piece split in two shows the broken material on the new faces only. Textures are projected from the piece's position in the original wall, so they stay in place when it breaks. Materials set the strength, density, how far a piece can cantilever and the size of its chunks.

### Rendering (`02_render.js`)

- All pieces are drawn by 6 instanced meshes (standing, moving, glass, moving glass, flying debris, resting debris), plus 2 per cell of 55 m for the pieces that never break (the skyline and the sidewalks), whatever their materials. A box object of the scene costs about 6 draw calls (a face per call, in several passes): the sidewalks are boxes drawn by the engine instead (the Destructible behavior, not breakable).
- The shader (a `MeshStandardMaterial` extended with `onBeforeCompile`) reads the look of each face from a material table and samples texture arrays. Signs and the clock face are decals of a texture atlas.
- Cut faces glow red-hot after the cutter, and cool down.
- The layer is drawn in a half-float render target: the shaders clamp their output (and replace NaN by black), because a glint beyond the half-float range would become infinite and the bloom would spread it over the screen as a black frame.

### Physics (`03_physics.js`)

Pieces use the Jolt world of the Physics3D extension directly. Standing pieces are merged in static compound bodies of 4 m cells, rebuilt only when a piece of the cell changes. Falling sections are single compound bodies. Pieces smaller than 12 cm become particles with a simple ballistic motion, and rest on the ground or on the rubble.

### Structure and fracture (`04_world.js`)

- After a change, a path of support is searched from the pieces on the ground: resting on a piece costs nothing, hanging under one costs its height, and holding on the side costs the distance past the edge of the support, divided by how far the material can cantilever. A piece whose cheapest path costs more than 1 has no support. Window frames, glass and furniture never carry walls.
- Pieces without support fall together as sections, which trail smoke and break when they hit something. Each support carries what is above it; overloaded supports give way a few at a time, so collapses are progressive and can stay on one side of a building.
- A rocket or a charge carves a hole: the piece is split around it, and the hole becomes chunks of the material's size. Glass shatters; furniture and signs are knocked loose.
- The cutter removes a 12 cm slit where the beam is, as fast as the material allows.
- The cannon punches a round hole, about 1 m wide, through the pieces along the shot (up to 1 m deep): each piece is split into bands that follow the circle, the hole becomes chunks thrown through the wall, and small or light pieces are knocked away.

## The Destructible buildings extension (`buildings/`)

The **Building** object generates a building in its area: its width and height are the footprint, its depth the height (the number of floors follows), and it can be turned (90 degree steps keep the structure exact). Its properties: the style, a name (given when it is demolished, and the seed of its random details: copies without a name differ by their position), the rows of the shop signs, "Destructible", "Simplified (facades only)" with the sides that have a facade, collisions, an open entrance and stairs. In the scene editor, the building is only drawn, by meshes of the object itself, in its coordinates: a click on it selects the object, and it follows the object when it is moved or turned without being generated again. It is generated again when the object is resized or a property changes.

Each building of the game is an object (`GrandHotel`, `OfficeBlock`...) with one instance; the skyline uses one object per style, with many instances. The styles: hotel, brick apartments with fire escapes, warehouse, glass tower, shops, office block, clock tower and a wood family house. They have facades with windows, storefronts, floors with slabs and columns, partitions, furniture and roofs. The house has clapboard walls on a concrete foundation, shuttered windows, a gable roof of shingles with a brick chimney, a porch and two furnished floors.

Some buildings can be walked into and climbed (the "Entrance" and "Stairs" properties): the Office Block (lobby door, stairs up to the roof), the Old Mill (open roller door, stairs up to the roof) and the house (front door, wood stairs to the upper floor). The stairs are two flights and a landing per floor, in a stairwell whose walls carry the steps, with an opening in each slab and a low wall around the opening where the stairs end. They are made of pieces, so they break and fall like the rest.

The city has about 14,000 pieces and is generated in about 0.2 s when the scene starts.

### Skyline

Around the play area, past a street, about 40 Building instances line the outer blocks (`skyline` in `build.py`), not destructible and simplified: rows facing the city, crossed by the two main roads, with a taller building closing the view at the end of each road. They are generated by the same code and with the same styles and materials as the buildings of the game, at the same scale, in a lighter version: their facades on the streets have windows of one pane and no shop interiors, their other sides are blank party walls (towers and office blocks have facades all around, with a lit ceiling on each floor), and a dark block fills their inside behind the windows. They have about 15,000 pieces, which are only drawn: they are not in the physics, the spatial hash or the structural solver, and a box around each of them stops the shots. The pieces that never break are drawn by meshes per cell of 55 m of the scene, uploaded once and skipped when the cell is out of view.

## Gameplay tests (`tests/`)

They are stored in the project by the build: run them from the editor's gameplay tests panel.

To run them headless, with an unpacked GDevelop for Linux (5.6.289 or newer) and `xvfb-run`:

```bash
GDEVELOP_CLI=/path/to/gdevelop python3 source/run_tests.py
```

`run_tests.py` runs every test of `tests/` from its source (so a changed test runs without a rebuild), each in its own GDevelop process, and writes the screenshots in a `rubble-rush-tests` folder of the temporary folder (`TEST_OUTPUT` changes it). Give it test files, or `@"title menu"` for a test stored in the project, to run only those. The repository's `node scripts/run-gameplay-tests.js --projects=examples/3d-rubble-rush/3d-rubble-rush.json` runs the stored tests too.

| Test | What it checks |
|---|---|
| round start | The round starts with the scene, a click chooses the mouse controls, the timer counts down, the player walks, nothing falls before the first shot |
| rocket | One rocket carves a local hole in the hotel and scores; a volley opens the ground floor facade, and the inner columns keep the hotel up |
| cutter | Dragging the beam cuts a thin glowing slit that splits a brick pier without removing it |
| charges | 5 charges at most; detonated along the ground floor, they bring down a large part of the Brick Flats |
| round end | Results screen at 0:00, and its "Play again" button starts a new round |
| performance | Charges at the foot of the 12-floor Glass Tower: logic time per frame and draw calls during the collapse |
| falling glass | The cutter and rockets hit the glass of the collapsing tower: every falling and moving piece stays consistent |
| bright glint | A piece far brighter than the render target can hold shows as a glint, not a black area |
| cannon | Key 4; two shots punch holes through the Old Mill wall that the crosshair can see through, without bringing the wall down |
| house stairs | The player walks onto the porch, through the front door and up both flights to the upper floor of the house |
| office stairs | The player walks into the Office Block lobby and climbs the 7 floors to the roof |
| mill stairs | The player walks in by the open roller door of the Old Mill and climbs to the first floor |
| title menu | The title menu over the city; on a phone-wide screen the controls card follows the right edge; Enter on "Play" starts the round |
| touch controls | On a phone-wide screen: a tap fires, the joystick walks and the camera follows without aiming, a drag aims without firing, a tap on each weapon chooses it without firing or showing the joystick, the held fire button keeps the cutter on; the buttons follow the right edge |
| pause | Leaving the pointer lock opens the pause dialog and stops the timer; Escape resumes and locks the pointer again; when the browser refuses the lock, the camera still follows the player; the pause button opens it; "Main menu" goes to the title |
| gamepad | With a simulated gamepad: A on the title plays, the left stick walks with the camera following, the right stick aims, RT fires and holds the cutter, LB and RB change the weapon, RT plants and LT detonates the charges, Start pauses and resumes |
| skyline | The skyline is built and drawn by the meshes of its cells, culled out of view, outside the spatial hash; a rocket fired at it explodes on the facade across the street and breaks nothing |
| modular api | The buildings come from Building instances; the sidewalks are drawn by the engine and debris land on them; a blast breaks the brick wall, which is not counted as a building; a blast wrecks a car, which the events replace and score; F2 shows the stats, F3 cycles the quality presets |
| editor preview | The scene editor's path of the Building object, driven by hand in a running game: the building is drawn under the object where the game puts it, a click on it picks the object, moving and turning it does not generate it again, changing the style or the size replaces it (no leftovers) |
| aim | The distance next to the crosshair follows what it points at (none for the sky); after a rocket fired at the hotel, one fired at the sky flies toward the sky |
| refused lock and iOS touches | With iOS-like negative touch identifiers, a tap fires and a drag turns the camera while the joystick is held; where the browser refuses the pointer lock (like in an embedded player), releasing the mouse button does not pause, the hint tells to drag, a drag aims and a quick click fires, and Escape pauses |

The tests that walk drive the player with the keyboard and the mouse, from point to point. What breaks depends on the exact random sequence of the fractures, which any change shifts: the tests check what a shot or a volley must do, not an exact number of tons.

## Publishing (`publishing/`)

`thumbnail.jpg` is the 16:9 thumbnail (1920×1080) and `DESCRIPTION.md` the description of the game. The thumbnail is a frame of the game: `thumbnail-shots.js` plants charges along the Brick Flats, detonates them, fires a rocket and shoots the collapse every few frames at 1920 wide, without the HUD (`python3 source/run_tests.py source/publishing/thumbnail-shots.js`). `shot.jpg` is the frame kept, and `make_thumbnail.py` adds the title (font Chango, from the "Open Font License" folder of the GDevelop-assets repository):

```bash
python3 source/publishing/make_thumbnail.py source/publishing/shot.jpg source/publishing/thumbnail.jpg
```

