# Enemy AI

Four small levels showing the behaviors of the Enemy AI extension. Press 1, 2, 3 or 4 to change the level.

- **Zombies** (top-down): the zombies wander, chase the player when they see it and bite. The soldiers patrol, see only in front of them, are hidden by the crates, circle around the player while they shoot (attack style "Ranged"), and search for it, looking around, when they lose it. The civilians flee. Shots knock the enemies back ("Enemy movement (top-down)" behavior).
- **Platformer**: the slimes walk around, chase the hero and jump over the walls on their way; jump on them to squash them. The fire slime spits fireballs from its platform when no platform is in the way. The snail just walks around ("Enemy movement (platformer)" behavior).
- **Monsters 3D**: zombies with the 3D physics character wander, chase the hero around the pillars and hit it; a hazmat gunner circles around it and shoots; punches knock them back ("Enemy movement (3D physics character)" behavior).
- **Navmesh 3D**: a two-floor house with rooms, a corridor and stairs. The zombies patrol through the rooms, notice the hero, chase it around the walls and up the stairs, search where it went, groan to call the others ("Alert to a position") and surround it; upstairs, a hazmat gunner shoots through the doors ("Enemy movement (3D navmesh pathfinding)" behavior, with the "Pathfinding character (navmesh)": the floors and the stairs are "Floor/obstacle for pathfinding", the walls and the furniture "Obstacle only").

In each level, some enemies fight up close and some shoot (attack style "Ranged"): the soldiers, the fire slime and the hazmat gunners fire a bullet on "Attack hit" ("Fire bullets toward an angle" of the FireBullet extension) at the angle given by the expression "Aim angle" of the enemy, ahead of the player. The bullets stop in the walls and the platforms, and after a while: turn back to dodge them.

Every hit uses one action, "React to a hit" of the Hit feedback extension, with the position the hit comes from: the character flashes (3D models blink), is squashed and springs back, is pushed away, holds the impact for a moment and the camera shakes. While the player "Is reacting", it can't be hurt again. A hit also plays a sound and creates a "-1" text that rises and fades out by itself ("Float and fade" behavior of the Floating text extension).

Every enemy calls the action "Look for a target" in the events, and the conditions "Attack started", "Attack hit", "Is running"... play the animations and remove health. A target seen far away is noticed after a short reaction time: a "?" shows above the enemy while it "Is suspicious" (and while it searches), and a "!" when the "Target spotted" condition is true.

Top-down characters and platformer art by Kenney (Top-down Shooter, New Platformer Pack, CC0). 3D characters and props by Quaternius (Zombie Apocalypse Kit, CC0). Furniture by Kenney (Furniture Kit, CC0). Trees and bushes by Quaternius (Stylized Nature MegaKit, Ultimate Nature, CC0). Hazmat gunner by Quaternius (Toon Shooter Game Kit, CC0). Hurt sound by Kenney (New Platformer Pack, CC0).
