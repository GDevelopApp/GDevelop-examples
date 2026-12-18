"""Patch the MousePointerLock extension (0.3.3 -> 0.4.0):

- A followed finger is tracked with a boolean, not with the sign of its identifier: iOS Safari gives large negative
  touch identifiers, which the extension took for "no finger" (the camera did not turn on iPhones).
- Where the browser refuses the lock for good (a sandboxed frame, like embedded players), the extension knows it:
  new condition "Pointer lock is unavailable". The refused requests no longer throw uncaught errors.
- "Pointer is actually locked" becomes public: a game pausing when the lock is lost must not take the camera
  following a held mouse button (where the lock is refused) for a lock.

Usage: python3 patch_pointer_lock.py <MousePointerLock.json> [output]
"""
import copy
import json
import sys

path = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else path
ext = json.load(open(path))
assert ext['version'] == '0.3.3', ext['version']
ext['version'] = '0.4.0'


def cond(value, *params, inverted=False):
    t = {'value': value}
    if inverted:
        t['inverted'] = True
    return {'type': t, 'parameters': list(params)}


def act(value, *params):
    return {'type': {'value': value}, 'parameters': list(params)}


def ev(conditions, actions, events=None):
    e = {'type': 'BuiltinCommonInstructions::Standard', 'conditions': conditions, 'actions': actions}
    if events:
        e['events'] = events
    return e


def js(code):
    return {'type': 'BuiltinCommonInstructions::JsCode', 'inlineCode': code.split('\n'), 'parameterObjects': '',
            'useStrict': True, 'eventsSheetExpanded': False}


def comment(text):
    return {'type': 'BuiltinCommonInstructions::Comment',
            'color': {'b': 109, 'g': 230, 'r': 255, 'textB': 0, 'textG': 0, 'textR': 0}, 'comment': text}


def function(name):
    return next(f for f in ext['eventsFunctions'] if f['name'] == name)


RETURN_TRUE = [act('SetReturnBoolean', 'True')]
FOLLOWING = cond('BooleanVariable', 'IsFollowingTouch', 'True', '')
NOT_FOLLOWING = cond('BooleanVariable', 'IsFollowingTouch', 'False', '')
# GDevelop gives the identifier 1 to the mouse (gdjs.InputManager.MOUSE_TOUCH_ID).
IS_MOUSE = cond('NumberVariable', 'TouchId', '=', '1')
NOT_MOUSE = cond('NumberVariable', 'TouchId', '!=', '1')

ext['sceneVariables'].append({'name': 'IsFollowingTouch', 'type': 'boolean', 'value': False})
loaded = function('onSceneLoaded')
sync_code = [e for e in loaded['events'] if e['type'] == 'BuiltinCommonInstructions::JsCode']
assert len(sync_code) == 1
lines = sync_code[0]['inlineCode']
index = next(i for i, line in enumerate(lines) if 'get("TouchSpeedFactor").disableSynchronization()' in line)
lines.insert(index + 1, lines[index].replace('TouchSpeedFactor', 'IsFollowingTouch'))

HANDLER = '''class PointerLockHandler {
    movementX = 0;
    movementY = 0;
    retried = false;
    hasBeenLocked = false;
    usesPromises = false;
    /** The browser refuses to lock the pointer for good (in a sandboxed frame, for example). */
    unavailable = false;
    /**
     * @type {gdjs.RuntimeGame}
     */
    game;

    /**
     * @param {gdjs.RuntimeGame} game
     */
    constructor(game) {
        this.game = game;
        const canvas = game.getRenderer().getCanvas();
        this.unavailable = !canvas || !canvas.requestPointerLock;

        canvas.addEventListener("pointermove", event => {
            if (!!document.pointerLockElement) {
                this.movementX += event.movementX || 0;
                this.movementY += event.movementY || 0;
            }
        }, false);

        document.addEventListener("pointerlockchange", () => {
            if (!document.pointerLockElement) return;
            this.hasBeenLocked = true;
            this.unavailable = false;
        });

        // Browsers that do not return a promise only tell about a refusal with this event: refused twice in a
        // row before ever giving the lock, it is taken as unavailable.
        document.addEventListener("pointerlockerror", () => {
            if (this.usesPromises) return;
            if (!this.retried) {
                this.retried = true;
                canvas.requestPointerLock();
            } else if (!this.hasBeenLocked) {
                this.unavailable = true;
            }
        });
    }

    requestPointerLock() {
        const canvas = this.game.getRenderer().getCanvas();
        if (!canvas.requestPointerLock || document.pointerLockElement) return;
        this.retried = false;
        this.request(canvas, { unadjustedMovement: true });
    }

    request(canvas, options) {
        let request;
        try {
            request = canvas.requestPointerLock(options);
        } catch (error) {
            this.onRequestFailed(canvas, error);
            return;
        }
        this.usesPromises = !!(request && request.catch);
        if (this.usesPromises) request.catch(error => this.onRequestFailed(canvas, error));
    }

    onRequestFailed(canvas, error) {
        const name = error && error.name;
        if (name === "NotSupportedError" && !this.retried) {
            // The unadjusted movement is not supported on every platform.
            this.retried = true;
            this.request(canvas, undefined);
        } else if (name === "SecurityError" || name === "WrongDocumentError") {
            // A frame that is not allowed to lock the pointer (a sandboxed iframe, like embedded players).
            // Other refusals (no user gesture yet, just after leaving the lock) are temporary.
            this.unavailable = true;
        }
    }

    exitPointerLock() {
        if (document.exitPointerLock) {
            document.exitPointerLock();
        }
    }

    isPointerLocked() {
        return !!document.pointerLockElement;
    }

    resetMovement() {
        this.movementX = 0;
        this.movementY = 0;
    }
};

gdjs._MousePointerLockExtension = { handler: new PointerLockHandler(runtimeScene.getGame()) };
'''

first = function('onFirstSceneLoaded')
handler_events = [e for e in first['events'] if e['type'] == 'BuiltinCommonInstructions::JsCode']
assert len(handler_events) == 1
handler_events[0]['inlineCode'] = HANDLER.split('\n')

function('RequestPointerLock')['events'] = [
    ev([cond('HasAnyTouchOrMouseStarted', ''), NOT_FOLLOWING],
       [act('SetNumberVariable', 'TouchId', '=', 'StartedTouchOrMouseId(0)'),
        act('SetBooleanVariable', 'IsFollowingTouch', 'True', ''),
        act('SetNumberVariable', 'OldX', '=', 'MousePointerLock::TouchX(TouchId)'),
        act('SetNumberVariable', 'OldY', '=', 'MousePointerLock::TouchY(TouchId)')]),
    comment('Fingers are followed instead of locking the pointer, because mobile browsers give tiny pointer '
            'movements. Touch identifiers can be any number (iOS gives large negative ones): only the mouse (1) asks '
            'for the lock.'),
    ev([{'type': {'value': 'BuiltinCommonInstructions::Or'}, 'parameters': [], 'subInstructions': [NOT_FOLLOWING, IS_MOUSE]}], [],
       [js('const { handler } = gdjs._MousePointerLockExtension;\n\nhandler.requestPointerLock();\n')]),
]

exit_events = function('ExitPointerLock')['events']
exit_events[0]['actions'] = [act('SetBooleanVariable', 'IsFollowingTouch', 'False', '')]

function('isPointerLocked')['events'] = [
    ev([FOLLOWING], RETURN_TRUE),
    ev([cond('MousePointerLock::isPointerActuallyLocked', '', '')], RETURN_TRUE),
]

function('isEmulatingPointerLock')['events'] = [
    ev([FOLLOWING, cond('MousePointerLock::isPointerActuallyLocked', '', '', inverted=True)], RETURN_TRUE),
    ev([FOLLOWING, NOT_MOUSE], RETURN_TRUE),
]

post = function('onScenePostEvents')
ended = [e for e in post['events'] if e['type'] == 'BuiltinCommonInstructions::Standard'
         and any(c['type']['value'] == 'HasTouchEnded' for c in e['conditions'])]
assert len(ended) == 1
ended[0]['conditions'] = [FOLLOWING, cond('HasTouchEnded', '', 'TouchId')]
ended[0]['actions'] = [act('SetBooleanVariable', 'IsFollowingTouch', 'False', '')]

actually = function('isPointerActuallyLocked')
actually['private'] = False
actually['description'] = ('Check if the browser actually locked the mouse pointer. "Pointer is locked" is also true '
                           'while a finger, or the mouse where the pointer cannot be locked, moves the camera: use '
                           'this condition to know when the lock is lost (to pause the game, for example).')
unavailable = copy.deepcopy(actually)
unavailable.update({
    'name': 'isPointerLockUnavailable',
    'fullName': 'Pointer lock is unavailable',
    'description': 'Check if the browser refuses to lock the mouse pointer, for example in a frame of another '
                   'website that does not allow it (like embedded players). The mouse then only moves the camera '
                   'while a button is held: the game can offer to aim by dragging instead.',
    'sentence': 'The mouse pointer cannot be locked',
    'private': False,
    'events': [js('const { handler } = gdjs._MousePointerLockExtension;\n\n'
                  'eventsFunctionContext.returnValue = handler.unavailable;\n')],
})
ext['eventsFunctions'].insert(ext['eventsFunctions'].index(actually) + 1, unavailable)

json.dump(ext, open(out, 'w'), indent=2, ensure_ascii=False)
open(out, 'a').write('\n')
print('patched', out)
