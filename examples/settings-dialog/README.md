# Settings dialog

An interactive showcase of the **SettingsDialog** extension: full tabbed Settings Dialog, Compact Settings Dialog, and opening Settings from a Pause Dialog while the game is paused.

- **General tab**: Master volume and Music volume sliders, Sound effects toggle, Difficulty selector (changes the orbiting star speed).
- **Gameplay tab**: Screen shake toggle, Show hints toggle, Camera zoom slider.
- **Display tab**: Color theme selector (changes the background palette immediately), Show FPS toggle.
- **Single source of truth across dialogs & scenes**: Both Settings and Quick settings share the same storage name (`SettingsDialogExample`) and stay automatically in sync; any scene can read saved values with `SettingsDialog::NumberValue`, `SettingsDialog::ChoiceValue`, and `SettingsDialog::IsToggleOn`.
- **Auto-save & Reset**: Changes are saved automatically to device storage and restored on reload; Reset to defaults restores every value.
- **Full input support**: Mouse, touch, keyboard (Arrows, Enter/Space, Q/E, Escape) and gamepad (D-pad, A, LB/RB, B).

Interface art by pzUH (Free Game GUI, CC0) and Wenrexa (Free UI Hologram Interface, CC0).
