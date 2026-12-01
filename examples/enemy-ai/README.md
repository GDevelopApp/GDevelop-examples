# Enemy AI

Three small levels showing the behaviors of the Enemy AI extension. Press 1, 2 or 3 to change the level.

- **Zombies** (top-down): the zombies wander, chase the player when they see it and bite. The soldiers patrol, see only in front of them, are hidden by the crates and shoot from afar. The civilians flee. Shots knock the enemies back ("Enemy (top-down)" behavior).
- **Platformer**: the slimes walk around, chase the hero and jump over the walls on their way; jump on them to squash them. The snail just walks around ("Enemy (platformer)" behavior).
- **Monsters 3D**: zombies with the 3D physics character wander, chase the hero around the pillars and hit it; punches knock them back ("Enemy (3D physics character)" behavior).

Every enemy calls the action "Look for a target" in the events, and the conditions "Attack started", "Attack hit", "Is running"... play the animations and remove health.

Top-down characters and platformer art by Kenney (Top-down Shooter, New Platformer Pack, CC0). 3D characters by Quaternius (Zombie Apocalypse Kit, CC0).
