A copy of the [2D Light Playground](../2d-light-playground) example, used to benchmark the 2D lights of the game engine: lights casting shadows of many light obstacles. Its lighting layers have the "Global illumination" effect: the versions of the game engine having this effect draw the lights with it, the others draw them as usual.

It is not listed in the examples (see `IGNORED.md`). Its gameplay tests are only `Benchmark: …` tests, each measuring a few seconds of a scene with `harness.benchmark`, waiting for the GPU at the end of each frame so that the drawing of the lights is measured:

- **Dungeon**: 205 bricks, all light obstacles, lit by 7 lights.
- **Moving lights and obstacles**: lights going around, crates and doors turning, pillars sliding.
- **Crowded room**: 320 crates, all light obstacles, lit by 9 lights.
- **Crowded room with 64 lights**: the same room, with 55 more lights.
- **Crowded room, global illumination without margin** and **at a quarter of the resolution**: the same room, with other settings of the effect (the versions of the game engine without the effect draw the lights as usual).

The GDevelop repository exports this game and runs these benchmarks on phones, at a resolution of 1280×720. Without a GPU, like in the CI of this repository, each test only runs 40 frames at 160×90, to check that it still runs.
