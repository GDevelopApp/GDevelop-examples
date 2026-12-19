# Mouse Pointer Lock 0.4.0

`MousePointerLock.json` is the "Mouse Pointer Lock" extension of the store (0.3.3) with two fixes, made by
`patch_pointer_lock.py` (run it on the 0.3.3 file of the GDevelop-extensions repository to get this file again).
The build embeds it instead of the version of the first person starter. Once the store has these fixes, the build
can take the extension from the starter again.

## iOS: the drag on the right of the screen did not turn the camera

The extension follows the finger that drags the camera by its touch identifier, and took the sign of that identifier
for its state: -1 meant "no finger", 0 and more a followed finger, under 2 the mouse (GDevelop gives the identifier 1
to the mouse and adds 2 to the identifiers of the browser for touches). iOS Safari gives large negative touch
identifiers, so the finger was never followed, and the extension asked the browser to lock the pointer for it
instead. The joystick and the buttons do not depend on the sign, so they worked.

A boolean scene variable, `IsFollowingTouch`, now says if a finger (or the mouse) is followed, and only the mouse
(identifier 1) asks for the lock.

## Embedded players: the pause dialog opened as soon as the mouse button was released

A frame of another website that does not allow it (a sandboxed iframe without `allow-pointer-lock`, like embedded
players) refuses the pointer lock. While a button is held, the extension makes the mouse drag the camera, and
"Pointer is locked" is true then: a game pausing when the lock is lost (like this one) paused when the button was
released. The refused requests were also uncaught errors.

- New condition "Pointer lock is unavailable": true when the browser refuses the lock for good (a `SecurityError`,
  or, for browsers that do not return a promise, the retry refused too before any lock). The other refusals (no user
  gesture yet, just after leaving the lock) are temporary.
- "Pointer is actually locked" is public: it is the condition to use to know when the lock of the browser is lost.
- The refused requests are caught. A `NotSupportedError` (the unadjusted movement is not supported everywhere) asks
  again without it.

Where the lock is unavailable, the game lets the mouse drag the camera, fires with a quick click, cuts while the
button is held, and tells it in the hint.
