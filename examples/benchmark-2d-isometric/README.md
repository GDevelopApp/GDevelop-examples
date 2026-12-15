A copy of the [Isometric game](../isometric-game) example, used to benchmark the game engine on a complete 2D game: many textured and animated sprites, depth sorting, navigation meshes, top-down movement and a camera following the player. It adds 67 villagers walking between random tiles with the navigation mesh, and 24 more bats.

It is not listed in the examples (see `IGNORED.md`). Its gameplay tests are only `Benchmark: …` tests, each measuring a few seconds of play with `harness.benchmark`:

- **Villagers walking around**: the pathfinding, the animations and the depth sorting of the villagers.
- **Walking through the village**: the player's movement, the camera and drawing what comes into view.
- **Whole village in view**: the camera zoomed out, to draw every sprite of the level at once.

The GDevelop repository exports this game and runs these benchmarks on phones, at a resolution of 1280×720. Without a GPU, like in the CI of this repository, each test only runs 40 frames at 160×90, to check that it still runs.
