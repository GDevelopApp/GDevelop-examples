A copy of the [3D Horror House Escape Expanded](../starting-expanded-3d-house-horror) example, used to benchmark the game engine on a complete 3D game: navigation meshes, 3D physics, 3D models and cubes, lights and fog.

It is not listed in the examples (see `IGNORED.md`). Its gameplay tests are only `Benchmark: …` tests, each measuring a few seconds of play with `harness.benchmark`:

- **Standing in the house**: the cost of drawing the house.
- **Monster chasing the player**: the pathfinding, the physics and the events of the monster.
- **Walking through the house**: the character physics, the camera and drawing what comes into view.

The GDevelop repository exports this game and runs these benchmarks on phones. The CI of this repository only checks that they still run.
