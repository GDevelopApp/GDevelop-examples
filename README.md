![GDevelop logo](https://raw.githubusercontent.com/4ian/GDevelop/master/newIDE/GDevelop%20banner.png 'GDevelop logo')

GDevelop is a **full-featured, no-code, open-source** game development software. You can build **2D, 3D and multiplayer games** for mobile (iOS, Android), desktop and the web. GDevelop is fast and easy to use: the game logic is built up using an intuitive and powerful event-based system and reusable behaviors.

# GDevelop Examples

This repository hosts the open-source, free example projects for GDevelop.

## Getting started

| ❔ I want to...                 | 🚀 What to do                                                         |
| ------------------------------- | --------------------------------------------------------------------- |
| 🎮 Use GDevelop to make games   | Go to [GDevelop homepage](https://gdevelop.io) to download the app!   |
| Try an example                  | Examples can be **searched and downloaded** directly from GDevelop.   |
| Contribute to GDevelop itself   | Visit [GDevelop GitHub repository](https://github.com/4ian/GDevelop). |
| Create/improve an example       | Read below.                                                           |

## Submit your example

If you've created an example with GDevelop, you can submit it to be shared with the rest of the community.

1. **Create your game** with GDevelop.
2. Make sure to follow the [requirements and best practices on this page](http://wiki.compilgames.net/doku.php/gdevelop5/community/guide-for-submitting-an-example).
   > Note that for now, we're trying to keep a fairly high quality bar for examples, so you might be asked to adapt your game according to reviewer feedbacks.
   > Don't feel bad about this! This is normal process and here to help making examples as good as possible for new users.
   > If we take too much time to review your example, you can send a ping on the issue. ⏰
3. Create a `preview.png` (case sensitive) 16:9 image that will let users see what the game looks like. You can also add a `thumbnail.png` (case sensitive) with a 16:9 ratio (the game logo/banner) shown in the examples list of the game engine or a `square-icon.png` (the game icon). All of these images should be located at the root folder of the game. (If the game will be used in quick customization, then add a `thumbnail-quick-customization.png` (case sensitive) with a 16:9 ratio to be shown on the get started page of GDevelop.)
4. Create a new `README.md` file and write a short description of the game.
5. **Export** your game and all its resources to a zip file (you can save it in a new folder and zip this folder).
6. Submit it! You can either [submit it here](https://github.com/GDevelopApp/GDevelop-examples/issues/new/choose), attaching the _zip file_.

If you know how to create _Pull Requests_, you can also clone this repository and add your example in the examples folder, and then open a PR. Examples are deployed automatically when pushed to the `main` branch: [![CircleCI](https://circleci.com/gh/GDevelopApp/GDevelop-examples/tree/main.svg?style=svg)](https://circleci.com/gh/GDevelopApp/GDevelop-examples/tree/main)

## Developers

To add a game to the homepage the game have to be listed in the `scripts/generate-database.js` file.

### Complexity filter

The choices of the "Complexity" filter of the editor are the `complexities` list of [`scripts/generate-database.js`](scripts/generate-database.js), published in `filters.json`. An example gets a complexity from the tag in its `TAGS.md` file:

| Tag                | Complexity        |
| ------------------ | ----------------- |
| `starter`          | Starters          |
| `expanded-starter` | Expanded starters |
| `game`             | Full games        |
| `technical-demo`   | Technical demos   |

An example can have one of these tags at most. An example in a `starting-` folder must have one: the build fails otherwise.

To add a choice to the filter, add it to the `complexities` list and tag the examples: no new version of the editor is needed. Its label is shown in English until the editor has a translation for it.

### Theme slots

A *theme* replaces the placeholder art of a 3D starter with a coherent set of
assets, so a game created by the AI looks like the setting the user asked for.
Themes and starters never refer to each other: both point at *slots*, roles
such as `character.player` or `env.ground`.

- `theme-slots.json`, at the root, is the list of slots. It is the vocabulary
  shared by every starter and every theme.
- `examples/<starter>/theme-slots.json` says which objects of that starter play
  which slot:

```json
{
  "version": 1,
  "objects": {
    "scene:Game Scene/Player": "character.player",
    "scene:Game Scene/Ground": "env.ground",
    "scene:Game Scene/Crate": { "top": "env.ground", "front": "env.wall" },
    "object:TankConfiguration::CombinedTank/TankBase": "vehicle.tank.base"
  },
  "effects": {
    "effect:Game Scene//SkyBox": "sky.day"
  },
  "ignoredObjects": ["scene:Game Scene/Camera"]
}
```

An object is referred to as `scene:<scene>/<object>`, `global/<object>`, or
`object:<Extension>::<CustomObject>/<child>` for the children of a custom
object. A 3D model maps to one model slot. A 3D cube maps either to one texture
slot for all its faces, or to one slot per face. A skybox effect, referred to
as `effect:<scene>/<layer>/<effect>`, maps to one skybox slot: the theme's
skybox replaces its six faces.

A custom object, like the 3D terrain, maps some of its properties. An image
property maps to a texture slot, a 3D model property (like the model of
scattered models) to a model slot, a color property to a color slot, and the
texture of a terrain layer to a *material* slot, a texture with its normal map,
along with the property that takes the normal map:

```json
"scene:Game Scene/Terrain": {
  "Layer1Texture": { "slot": "terrain.ground", "normalMap": "Layer1NormalMap" },
  "Layer2Texture": { "slot": "terrain.road", "normalMap": "Layer2NormalMap" }
},
"scene:Game Scene/Grass": {
  "BaseColor": "terrain.grass.base",
  "TipColor": "terrain.grass.tip"
},
"scene:Game Scene/PineForest": {
  "Model": "nature.tree"
}
```

A theme whose material has no normal map empties the normal map property: the
bumps of the starter's texture would not match the theme's. A theme model keeps
the other properties of the object, like the density of the scattered copies.
Custom objects don't have to be mapped, except those drawing a 3D model (like
scattered models), which are mapped or listed in `ignoredObjects` like 3D
models. The children of a custom object that are 3D models or cubes are mapped
too (list the placeholders of the terrain and the grass in `ignoredObjects`).

**When you add a 3D starter, add its `theme-slots.json`.** The build refuses to
publish a 3D starter without one, or one where a 3D model or cube is neither
mapped nor listed in `ignoredObjects`, and it names the object:

```
Starter "starting-3d-sailing": the Scene3D::Model3DObject "scene:Game Scene/Boat"
is neither mapped to a slot nor listed in ignoredObjects in theme-slots.json.
```

- **Reuse an existing slot whenever the object plays an existing role.** A new
  starter's hero is `character.player`. Every theme then covers it already.
- **Add a slot to the root `theme-slots.json` only for a genuinely new role.**
  Every theme is missing it until someone fills it in the assets repository:
  those objects keep their placeholder art in the meantime, which is not an
  error. Give it a `description` saying what its objects do in the starters
  and what fits it: the authors of themes choose its asset from it (the gun of
  the FPS starters must shoot, a crop must grow from the soil).
- **Map an object only to a slot whose description fits what it does.** A seed
  planted in a plot is not a small rock: every theme would show a rock (or a
  bone, or a wheel) instead. List it in `ignoredObjects` if no slot fits.
- **List in `ignoredObjects`** what is not meant to be seen as art: the camera
  anchor cube, an invisible collision helper, the faceless player of a first
  person game.
- **Turn a mapped model with the angle of its instances, never with the
  rotation of its object.** A theme model replaces the object's rotation with
  its own, which makes it face the same way as the placeholder at rotation 0.
  A placeholder turned by its object (a monster given a Z rotation of 90 to
  face the player) is drawn facing the player, and every theme model then
  faces sideways.

Renaming or removing an object makes the build fail the same way on the entry
that no longer matches: fix or delete the line it names. HUD sprites, fonts and
sounds are not part of this.

#### Themed starters

The build uses these mappings to write, next to each 3D starter, a copy of it
re-skinned with each theme published by the assets repository:

```
examples/starting-3d-tank/starting-3d-tank.json                # the starter
examples/starting-3d-tank/starting-3d-tank.theme-pirate.json   # its pirate copy
```

When the AI picks a theme, GDevelop opens the copy instead of the starter, so
the game shows the themed assets from the first frame. The copies live in the
starter's folder because a starter refers to its images, sounds and fonts by a
relative path. They are not examples of their own and are never listed:
`themedStarters.json`, in the database, says which themes exist and which
starters each one covers. It is also what the AI prompts read, so a theme is
only offered once its copies are there.

A theme only re-skins what it has an asset for. Anything else keeps the
starter's placeholder art.

A theme model takes the place of the placeholder as drawn in the starter, at
the size its slot means. Each model slot of the root `theme-slots.json` says
it with `fit`:

- `height`: the model is as tall as the placeholder (characters, trees,
  grass), so a player is never a giant or a dwarf next to the level. The
  character slots also have a `scale` of 1.08: a person is much thinner than
  the capsule standing for it, and looks smaller at the same height;
- `length`: the model is as long as the placeholder (vehicles), so a truck
  fills the lane of a car;
- `volume`: the model takes the volume of the placeholder (projectiles, rocks),
  for objects whose shape varies a lot: a ball in the place of a missile, a
  boulder in the place of a flat rock;
- `contain`: the model is as large as it fits in the *room* of the object
  (props, buildings...), so it never overlaps what stands next to it. Models
  don't all face the same direction: a prop is fit whichever way it faces.

This uses the real dimensions of the theme model, published with the themes,
and the size of the placeholder model (its `.glb`) as drawn in its object. The
same goes for an instance given its own size, and for the copies of scattered
models (their "Height of a copy" changes for a model not sized by its height).

The room of an object is its size (width, height and depth). A model keeping
its proportions is drawn as large as it fits in it, and its object takes that
size in the game, so the room can be larger than the placeholder on an axis it
does not fill, without changing the starter. Give the room a theme model may
need: the market of the RTS is flat, but a house can stand where it is, so its
object is as deep as it is wide; the gun of the FPS is thin, but a blaster is
not.

Slots are split by shape when objects of one role differ too much: a
`prop.obstacle` (a cone) and a `prop.barrier` (a long barrier), a
`building.house` and a `building.tower`. Their descriptions say the shape a
theme should give them.

A model of another shape than its placeholder (a squarish house on a long
lot) ends up much smaller, and the build reports it, along with a vehicle much
broader than its placeholder (and the themes giving no real dimensions, whose
models are sized by the volume of the placeholder object):

```
⚠️ starting-expanded-3d-grand-theft-auto: scene:Game Scene/Building_K
(building.house, sized by contain) is drawn at a size far from its placeholder
with 26 themes: battle-royale (60% of the largest dimension of the placeholder), ...
```

It is not an error, but it says what is to fix: a placeholder with too little
room, a slot grouping objects of too different shapes, or a theme model of the
wrong shape. A theme can also give a model a `scale` (0.5 to 2, see the assets
repository) to draw it larger or smaller on purpose: that is not reported.

The copies are rebuilt on every deploy of this repository, and every night by
the `nightly-rebuild` workflow of the CircleCI configuration, which is how they
catch up with a theme or an asset published by the assets repository. A new
theme is therefore available the day after it is merged there (or right away,
by pushing to `main` here or rerunning the last `main` pipeline in CircleCI).

#### Trying a theme before merging

Any branch but `main` is built with `--staging` and deployed next to the live
examples, under `staging/examples` and `staging/examples-database`, like the
assets repository does. A staging build uses the themes of the **staging**
assets, so a theme pushed on a branch of the assets repository can be tried end
to end without merging anything:

1. push the theme on a branch of the assets repository (deployed to staging);
2. push (or rerun the pipeline of) a branch here, so the starters re-skinned
   with it are built and deployed to staging;
3. push a branch of the AI prompts, whose dev prompts list the staging themes;
4. in a development build of GDevelop, turn on "Show staging assets" in the
   asset store, then create a game with the AI.

Staging holds the result of the last branch that was pushed, whoever pushed it.

#### 2D starters

A 2D starter can have a `theme-slots.json` too. It is optional, and maps only
the art of the game: the interface (buttons, joysticks, texts) is left out.

```json
{
  "version": 1,
  "requireAllSlots": true,
  "objects": {
    "scene:Game Scene/Player": { "slot": "2d.side.player", "anchor": "bottom" },
    "scene:Game Scene/Coins": "2d.side.coin",
    "scene:Game Scene/Platform_Ground": "2d.side.ground",
    "scene:Game Scene/Ground_Tilemap": {
      "slot": "2d.overhead.tilemap",
      "tiles": { "0": "ground", "1": "ground.detail1", "3": "area" }
    }
  }
}
```

- A **sprite** maps to a sprite slot. The theme art is drawn where the
  placeholder was (same origin, center and points, so events and instances are
  untouched), covering the same area and never enlarged. `"anchor": "bottom"`
  makes it stand on the bottom of the placeholder instead of being centered on
  it, and `"fit": "width"` or `"height"` makes it take that dimension of the
  placeholder.
- A **tiled sprite** or a **panel sprite** maps to a texture slot.
- A **tile map** maps to a tile map slot, with the role each of its tiles
  plays: the theme gives its own atlas and the tile playing each role.
- A sprite whose animations need precise art of the theme names the
  animations of the theme each one can be played by, the first found being
  used: `"animations": { "Walk0": ["Walk Right", "Right"] }`.
- A sprite showing different things in its animations (the icons of an
  inventory) maps each animation to its own slot instead of `slot`:
  `"animationSlots": { "Rock": "2d.rpg.resource.rock", "Log": "2d.rpg.resource.log" }`.
- `"tileSize"` (64 by default, next to `"version"`) is the size of the tiles
  of the starter. Pixel art, drawn for smaller tiles, is scaled by a whole
  number so its tiles become these.
- Keep `requireAllSlots`: a theme then re-skins the starter only if it fills
  every slot it maps, as 2D theme art next to placeholder art looks broken.

The 2D slots are named after the point of view of the starters using them
(`2d.side.*`, `2d.overhead.*`, `2d.driving.*`...), because 2D art only works
from the point of view it was drawn for.

### Gameplay tests

A game can contain _gameplay tests_: scripts that play the game like a player
would (pressing keys, stepping frames) and check what happens. They are stored
in the game's `.json` file, in a top level `tests` array, and are written and
run from GDevelop itself.

The CI runs them with the latest Linux build of GDevelop, downloaded from the
same S3 bucket GDevelop's own CI publishes to:

- on `main`, every game that has gameplay tests is tested;
- on a branch or Pull Request, only the games it modifies are tested.

To run them yourself (needs `xvfb` and the runtime libraries of Electron on
Linux):

```bash
npm install

# Every game that has gameplay tests.
node scripts/run-gameplay-tests.js

# Only the games changed compared to `main`.
node scripts/run-gameplay-tests.js --only-changed

# One game in particular.
node scripts/run-gameplay-tests.js --projects=examples/starting-platformer/starting-platformer.json

# Just list what would be tested.
node scripts/run-gameplay-tests.js --list
```

The other options are documented at the top of the script: choosing the
GDevelop branch or version to test with, sharding the games across several
machines, where the results and failure screenshots are written...

A gameplay test gets a fixed 30 seconds of wall clock from GDevelop, which a
test cannot ask to raise, and how long a frame takes to render varies a lot
from one CI container to the next. So a game whose run failed **only** with
wall-clock timeouts is run a second time, and the second run is the one that
counts. A failed assertion is never retried — that is a real result.

The CI keeps one folder of artifacts per game (under `gameplay-tests/`),
holding its `results.json`, GDevelop's output, and the screenshots its tests
took with `harness.takeScreenshot(...)` in a `gameplay-test-screenshots/`
folder next to the results — which refer to them by a relative path, so a
downloaded results file still points at the right images.

A handful of tests end with a screenshot of what the game looks like once
the thing they check has happened (the tank's target after the shell
exploded on it, the inventory holding the seed that was harvested, the car
past the finish line with the lap counter at 1...). They are a few kilobytes
each and make a run readable at a glance, so they are worth adding to a test
whose result is something you would want to look at.

The tests of every game can also be run on a branch, without waiting for it to
land on `main`, by triggering a CircleCI pipeline with the
`run-all-gameplay-tests` parameter set to `true`. The number of parallel
containers used is the `all-gameplay-tests-parallelism` pipeline parameter.

### Updating extensions

`scripts/update-extensions.js` updates the extensions embedded in the
examples to their latest version in
[GDevelop-extensions](https://github.com/GDevelopApp/GDevelop-extensions),
imported like the editor does. Only the updated extensions change in the
project files. With `--extensions`, the extensions required in a more recent
version by the updated ones are updated too. Updates with breaking changes (marked in the changelog of the
extension) are listed but not done, unless `--include-breaking-changes` is
passed.

```bash
# What would be updated.
node scripts/update-extensions.js --extensions-path=../GDevelop-extensions/extensions --list

# Update (needs a GDevelop repository with `npm install` done in newIDE/app).
node scripts/update-extensions.js --gdevelop-root-path=../GDevelop \
  --extensions-path=../GDevelop-extensions/extensions --extensions=ButtonStates,SmoothCamera
```

The "Update extensions in examples" GitHub workflow runs it every week for
the extensions listed in its `UPDATED_EXTENSIONS`, and can be run by hand for
other extensions. It opens (or updates) a Pull Request,
on which the gameplay tests of the changed games run.

### Rendering screenshots

A few games have a _rendering test_: a gameplay test named `Rendering: ...`
taking PNG screenshots (`harness.takeScreenshot(label, { width: 640, format: 'png' })`).
The `rendering-screenshots` CI job runs them with the latest build of GDevelop
and compares each screenshot with the expected image,
`rendering-screenshots/<example>/<label>.png`. The games are drawn in software,
which draws the same pixels from one run to the next: an image that differs
when the game did not change is an early warning that the rendering of
GDevelop changed. The job runs on `main`, every night, and on the branches
changing these games, their images or the scripts.

```bash
# Compare the screenshots with the expected images.
node scripts/check-rendering-screenshots.js

# After a change of the rendering made on purpose (in GDevelop or in a game),
# write the screenshots as the expected images, and check them in the diff.
node scripts/check-rendering-screenshots.js --update
```

When a screenshot differs, an image of the differences (in magenta) is written
next to it, in the artifacts of the job (under `rendering-screenshots/`).

Texts are drawn with the font settings of the system, which differ from one
machine to another: hide the layers showing texts in these screenshots
(`hideLayers: ['UI']`).

## License

All examples provided on this repository are MIT licensed, unless specified otherwise.
