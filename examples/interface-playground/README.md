# Interface playground

A playground to try dialogs opened above other dialogs, up to 40 at once: info dialogs, choices dialogs, a confirmation, list shops
and grid shops, each one in a different style, above a HUD and a world with targets to click and a ball to drag.

- Only the dialog on top reacts to the mouse, the touches, the keyboard and the gamepad. Closing it gives the focus back to the
  dialog under it.
- Nothing under a dialog reacts to the pointer: the dialogs under it, the buttons and the slider of the HUD, the targets and the
  ball of the world.
- A dark overlay is put under the dialog on top: nothing under it can be clicked. Press O (or the "Overlay" button) to remove it:
  the parts of the dialogs under the top one that are not covered can then be clicked.

Controls: mouse or touch; arrows or Tab to choose, Enter or Space to confirm, Escape to close; the D-pad, A and B of a gamepad.

The panels of the dialogs have the "Interface element" behavior (it makes them modal and block the pointer): the events don't
handle the focus. The events of the scene only open and close the dialogs, and use the condition "The cursor/touch is on an object",
which ignores the parts covered by the interface.
