# Rubble Rush

Tear a city block down in 3 minutes with a rocket launcher, a cutter beam and demolition charges. Blasts carve holes in the walls, the cutter cuts thin slits, and floors that lose their supports come down, sometimes only on one side of the building.

This first person 3D game shows how to make destructible buildings. The "Demolition" extension generates detailed buildings (facades, windows, storefronts, floors, furniture) as thousands of pieces, draws them with a few instanced meshes, and simulates them with the Jolt physics engine of the 3D physics behavior. A structural solver finds which pieces are still supported: unsupported parts fall as whole sections that break on impact, and overloaded supports give way, so buildings collapse progressively. Any 3D box can also be made destructible with an action. The game also has a timer, a score with a chain multiplier, a best score, and gameplay tests.

3D models, sounds, particles and skybox: GDevelop asset store (3D models by Kenney). Material textures were generated for this game.
