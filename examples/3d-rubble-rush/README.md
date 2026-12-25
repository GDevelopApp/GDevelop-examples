# Rubble Rush

Tear a city block down in 3 minutes with a rocket launcher, a cutter beam, demolition charges and a cannon. Blasts carve holes in the walls, the cutter cuts thin slits, the cannon punches round holes, and floors that lose their supports come down in smoke, sometimes only on one side of the building. Walk into the house, the office block or the old mill, and climb their stairs: the office block and the mill have stairs up to the roof.

This first person 3D game shows how to make destructible buildings. The "Demolition" extension generates detailed buildings (facades, windows, storefronts, floors, stairs, furniture, and a wood house with a gable roof) as thousands of pieces, draws them with a few instanced meshes, and simulates them with the Jolt physics engine of the 3D physics behavior. A structural solver finds which pieces are still supported: unsupported parts fall as whole sections that break on impact, and overloaded supports give way, so buildings collapse progressively. Any 3D box can also be made destructible with an action. The game also has a timer, a score with a chain multiplier, a best score, a title screen, a pause dialog, and gameplay tests. It plays with the keyboard and the mouse, with a gamepad, or with touch controls on phones and tablets: a floating joystick under the left thumb, the right thumb drags to aim and taps to fire, and buttons to fire, jump, detonate and pause. The game fills the width of any screen.

3D models, sounds, particles, skybox, title menu and pause dialog: GDevelop asset store (3D models by Kenney, "Glossy Casual" interface by Wenrexa). Material textures and the HUD icons were generated for this game.

The scripts that generate the project, the engine and the gameplay tests are in the `source` folder.
