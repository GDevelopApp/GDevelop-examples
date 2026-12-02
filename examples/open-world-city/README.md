# Open world city

A small 3D city to try the open world extensions: deliver the packages, and do not get caught by the police.

- **Traffic**: the cars follow paths drawn with markers along the middle of the roads ("Follow a path" behavior, Path follower extension): with a **lane offset**, they keep to the right, so two-way traffic shares one path. They slow down in the curves of the ring road and around the roundabout, follow a slower car at a distance and stop for what is ahead of them ("Stop for obstacles ahead").
- **Pedestrians** walk along the sidewalks ("Follow a path", mode Random, with lane variation: they do not walk on one line) and step aside for each other. When a crime happens, or a police car comes close, their brain takes over and they flee ("Enemy" behavior of the Enemy AI extension, reaction "Flee"), staying on the sidewalk.
- **Police**: punching a pedestrian adds a star to the **wanted level** (Wanted level extension). Police officers come on foot ("Enemy movement (top-down)", reaction "Chase") with a **police car**: a 3D physics car driven by the enemy brain ("Enemy movement (3D car)", chase style "Ram"). It drives along the roads to the player (its patrol points are planned along the roads), rams it, backs off and comes again, driving around the other cars ("Enemies (3D car): avoid obstacles"). Buildings hide the player ("Look for a target, hidden by obstacles"). Out of sight, the stars blink and are lost. Three hits and you are busted.
- **Delivery mission**: the **objective marker** (Objective marker extension) shows where to go, above the delivery zone or on the edge of the screen, with the distance; the **objective tracker** (Objectives extension) counts the packages.

Controls: arrows or WASD to move, Space to punch.

Buildings, roads, trees, street lights and cars by Kenney (City Kit Commercial, City Kit Roads, City Kit Suburban, Car Kit, CC0). Characters by Quaternius (CC0). Interface: Glossy Casual style (CC0).
