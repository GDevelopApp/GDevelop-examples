"""The extensions of Rubble Rush, written as GDevelop extension JSON.

- "Destruction": the destruction engine (engine/*.js) and its generic API: damage actions (blasts, holes, cuts),
  rays, what happened during the last frame (for scores and effects), statistics, effects and quality settings,
  and the behaviors Destructible (3D boxes), Wreckable (objects that can be wrecked, like cars) and "Stuck on a
  piece" (objects that follow the piece they are on, like charges).
- "DestructibleBuildings": the "Building" object, generating a building (buildings/*.js) in its area.
- Helpers of the game: "ScorePopups", "NumberFormatting" and "LaserBeam3D".
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def read_js(folder):
    path = os.path.join(HERE, folder)
    return '\n'.join(open(os.path.join(path, f)).read() for f in sorted(os.listdir(path)) if f.endswith('.js'))


# ------------------------------------------------------------------ events helpers
def js(code, objects=''):
    return {'type': 'BuiltinCommonInstructions::JsCode', 'inlineCode': code, 'parameterObjects': objects,
            'useStrict': True, 'eventsSheetExpanded': False}


def call(action_type, *params):
    return {'type': 'BuiltinCommonInstructions::Standard', 'conditions': [],
            'actions': [{'type': {'value': action_type}, 'parameters': list(params)}]}


def param(name, typ, description, extra='', optional=False, default='', long_description=''):
    return {'codeOnly': False, 'defaultValue': default, 'description': description, 'longDescription': long_description,
            'name': name, 'optional': optional, 'supplementaryInformation': extra, 'type': typ}


def choice_param(name, description, choices, default):
    return param(name, 'stringWithSelector', description, json.dumps(choices), default='"%s"' % default)


def func(name, ftype, full, description, events, params=(), sentence='', expression_type=None, private=False,
         group='', objects_param=''):
    if isinstance(events, str):
        events = [js(events, objects_param)]
    f = {'description': description, 'fullName': full, 'functionType': ftype, 'name': name, 'group': group,
         'sentence': sentence or full, 'events': events, 'parameters': list(params), 'objectGroups': []}
    if expression_type:
        f['expressionType'] = {'type': expression_type}
    if private:
        f['private'] = True
    return f


def prop(name, typ, value, label, description='', group='', choices=None, extra=None, hidden=False):
    p = {'value': str(value).lower() if isinstance(value, bool) else str(value), 'type': typ, 'label': label,
         'description': description, 'group': group, 'extraInformation': extra or [], 'name': name}
    if choices:
        p['choices'] = [{'label': l, 'value': v} for v, l in choices]
    if hidden:
        p['hidden'] = True
    return p


def folders(functions, top=()):
    """A folder per group, in the order the groups appear; the lifecycle functions first."""
    children = [{'functionName': n} for n in top]
    by_group = {}
    for f in functions:
        if f['name'] in top:
            continue
        group = f.get('group') or ''
        if not group:
            children.append({'functionName': f['name']})
            continue
        if group not in by_group:
            by_group[group] = {'folderName': group, 'children': []}
            children.append(by_group[group])
        by_group[group]['children'].append({'functionName': f['name']})
    return {'folderName': '__ROOT', 'children': children}


def extension(name, full_name, short, description, category, functions, behaviors=(), objects=(), tags=(), version='1.0.0'):
    return {
        'author': '', 'category': category, 'extensionNamespace': '', 'fullName': full_name, 'gdevelopVersion': '>=5.5.222',
        'helpPath': '', 'iconUrl': '', 'name': name, 'previewIconUrl': '', 'shortDescription': short,
        'description': description, 'dimension': '3D', 'version': version, 'tags': list(tags), 'authorIds': [],
        'dependencies': [], 'globalVariables': [], 'sceneVariables': [], 'eventsFunctions': functions,
        'eventsFunctionsFolderStructure': folders(functions, ('DefineEngine', 'onFirstSceneLoaded', 'onScenePreEvents',
                                                              'onScenePostEvents')),
        'eventsBasedBehaviors': list(behaviors), 'eventsBasedObjects': list(objects),
    }


W = 'const world = gdjs.__destruction.get(runtimeScene);\n'
A = lambda name: 'eventsFunctionContext.getArgument("%s")' % name
ret = lambda expr: W + 'eventsFunctionContext.returnValue = ' + expr + ';\n'
XYZ = [param('X', 'expression', 'X position'), param('Y', 'expression', 'Y position'), param('Z', 'expression', 'Z position')]
DIR = [param('DirectionX', 'expression', 'Direction on X'), param('DirectionY', 'expression', 'Direction on Y'),
       param('DirectionZ', 'expression', 'Direction on Z')]
ORIGIN = 'const o = [%s, %s, %s];\nconst d = [%s, %s, %s];\n' % (A('X'), A('Y'), A('Z'), A('DirectionX'), A('DirectionY'),
                                                               A('DirectionZ'))
DEFINE_ENGINE = call('Destruction::DefineEngine', '', '')


# ------------------------------------------------------------------ Destruction
def destruction_extension():
    engine_code = read_js('engine')
    fs = [
        func('DefineEngine', 'Action', 'Load the destruction engine',
             'Load the code of the destruction engine. The objects and behaviors of the extension do it themselves.',
             engine_code, group='Advanced'),
        func('onFirstSceneLoaded', 'Action', '', '', [DEFINE_ENGINE]),
        func('onScenePreEvents', 'Action', '', '', [DEFINE_ENGINE, js(W + 'world.beginFrame();\n')]),
        func('onScenePostEvents', 'Action', '', '',
             'const world = runtimeScene.__destructionWorld;\n'
             'if (world) world.update(runtimeScene.getElapsedTime() / 1000);\n'),
        # Damage
        func('Explode', 'Action', 'Trigger an explosion', 'Make a blast: it carves a hole in the pieces it reaches, throws debris '
             'away, and pushes and damages the wreckable objects around it.',
             W + 'world.explode([%s, %s, %s], %s, %s);\n' % (A('X'), A('Y'), A('Z'), A('Radius'), A('Power')),
             XYZ + [param('Radius', 'expression', 'Radius of the hole in concrete (in pixels)', default='68'),
                    param('Power', 'expression', 'Power (1 for a rocket, 2 for a demolition charge)', default='1')],
             sentence='Trigger an explosion at _PARAM1_; _PARAM2_; _PARAM3_ with a radius of _PARAM4_ and a power of _PARAM5_',
             group='Damage'),
        func('PunchHole', 'Action', 'Punch a hole along a ray',
             'A heavy shot from a position, in a direction: the glass on its way shatters, a round hole is punched '
             'through the standing pieces it hits, a falling piece or a wreckable object is pushed.',
             W + ORIGIN + 'world.lastPunchCount = world.punchAlongRay(o, d, %s, %s, %s);\n' % (
                 A('MaxDistance'), A('Radius'), A('Depth')),
             XYZ + DIR + [param('MaxDistance', 'expression', 'Maximum distance (in pixels)', default='6000'),
                          param('Radius', 'expression', 'Radius of the hole (in pixels)', default='22'),
                          param('Depth', 'expression', 'How deep the hole goes through (in pixels)', default='44')],
             sentence='Punch a hole of radius _PARAM8_ along a ray from _PARAM1_; _PARAM2_; _PARAM3_ toward '
                      '_PARAM4_; _PARAM5_; _PARAM6_', group='Damage'),
        func('PunchedPieces', 'Expression', 'Pieces hit by the last punch',
             'The number of pieces hit by the last hole punched (0 if it hit nothing that breaks).',
             ret('world.lastPunchCount || 0'), group='Damage', expression_type='expression'),
        func('Cut', 'Action', 'Cut with a beam',
             'A cutting beam from a position, in a direction, for this frame: it cuts a thin slit where it hits, at '
             'a speed set by the material. Use this action every frame while the beam is on: the cut follows how '
             'the beam moves. The end of the beam is the hit of the last ray.',
             W + ORIGIN + 'world.cutAlongRay(o, d, %s, %s, runtimeScene.getElapsedTime() / 1000);\n' % (
                 A('MaxDistance'), A('Power')),
             XYZ + DIR + [param('MaxDistance', 'expression', 'Maximum distance (in pixels)', default='1600'),
                          param('Power', 'expression', 'Power (1 cuts 1 m of brick in about 3 seconds)', default='1')],
             sentence='Cut with a beam from _PARAM1_; _PARAM2_; _PARAM3_ toward _PARAM4_; _PARAM5_; _PARAM6_',
             group='Damage'),
        # Rays
        func('CastRay', 'Action', 'Cast a ray',
             'Cast a ray from a position, in a direction. The "ray end" expressions give where it ended: the point '
             'it hit, or its end when it hit nothing. The "ray hit" expressions tell what it hit.',
             W + ORIGIN + 'const mode = {Stop: "stop", Ignore: "ignore", Shatter: "shatter"}[%s] || "stop";\n'
             'world.castRay(o, d, %s, mode);\n' % (A('Glass'), A('MaxDistance')),
             XYZ + DIR + [param('MaxDistance', 'expression', 'Maximum distance (in pixels)', default='6000'),
                          param('Glass', 'stringWithSelector', 'Glass', '["Stop", "Ignore", "Shatter"]', default='"Stop"',
                                long_description='Stop: the glass stops the ray. Ignore: the ray goes through. '
                                                 'Shatter: the glass on the way shatters.')],
             sentence='Cast a ray from _PARAM1_; _PARAM2_; _PARAM3_ toward _PARAM4_; _PARAM5_; _PARAM6_ (glass: _PARAM8_)',
             group='Rays'),
        func('Raycast', 'Condition', 'Ray hits something',
             'Cast a ray from a position, in a direction: check if it hits a piece, a wreckable object, a building '
             'or the ground. The hit is given by the "ray hit" expressions.',
             W + ORIGIN + 'const mode = {Stop: "stop", Ignore: "ignore", Shatter: "shatter"}[%s] || "stop";\n'
             'eventsFunctionContext.returnValue = !!world.castRay(o, d, %s, mode);\n' % (A('Glass'), A('MaxDistance')),
             XYZ + DIR + [param('MaxDistance', 'expression', 'Maximum distance (in pixels)', default='6000'),
                          param('Glass', 'stringWithSelector', 'Glass', '["Stop", "Ignore", "Shatter"]', default='"Stop"',
                                long_description='Stop: the glass stops the ray. Ignore: the ray goes through. '
                                                 'Shatter: the glass on the way shatters.')],
             sentence='A ray from _PARAM1_; _PARAM2_; _PARAM3_ toward _PARAM4_; _PARAM5_; _PARAM6_ hits something '
                      '(glass: _PARAM8_)', group='Rays'),
    ]
    for name, desc, expr in [('RayHitX', 'X position of the last ray hit', 'x'),
                             ('RayHitY', 'Y position of the last ray hit', 'y'),
                             ('RayHitZ', 'Z position of the last ray hit', 'z'),
                             ('RayHitNormalX', 'X of the direction the surface hit by the last ray faces', 'nx'),
                             ('RayHitNormalY', 'Y of the direction the surface hit by the last ray faces', 'ny'),
                             ('RayHitNormalZ', 'Z of the direction the surface hit by the last ray faces', 'nz'),
                             ('RayHitDistance', 'Distance of the last ray hit (-1 if the ray hit nothing)', 't')]:
        fs.append(func(name, 'Expression', desc, desc + '.', ret('world.lastRay ? world.lastRay.%s : %s' % (
            expr, '-1' if expr == 't' else '0')), group='Rays', expression_type='expression'))
    for axis in 'XYZ':
        desc = '%s position of the end of the last ray' % axis
        fs.append(func('RayEnd' + axis, 'Expression', desc,
                       desc + ': the point it hit, or its end when it hit nothing.',
                       ret('world.lastRayEnd[%d]' % 'XYZ'.index(axis)), group='Rays', expression_type='expression'))
    fs.append(func('RayHitKind', 'StringExpression', 'What the last ray hit',
                   'What the last ray hit: "Piece", "Glass", "Object" (a wreckable object), "Building" (a building '
                   'that does not break), "Ground", or "" if it hit nothing.',
                   ret('!world.lastRay ? "" : world.lastRay.kind === "piece" ? (world.lastRay.piece.material.kind === '
                       '"glass" ? "Glass" : "Piece") : {object: "Object", backdrop: "Building", ground: "Ground"}'
                       '[world.lastRay.kind] || ""'), group='Rays', expression_type='string'))
    # What happened during the last frame.
    for name, desc, expr in [
        ('TonsDown', 'Tons of buildings brought down during the last frame', 'world.facts.tonsDown'),
        ('CollapsedTons', 'Tons of the sections of buildings that started to fall during the last frame',
         'world.facts.collapsedTons'),
        ('ImpactIntensity', 'How strong the strongest blast or collapse of the last frame was (from 0 to 1)',
         'world.facts.impact'),
        ('ExplosionsCount', 'Number of explosions during the last frame', 'world.facts.explosions.length'),
        ('DemolishedBuildingsCount', 'Number of buildings demolished during the last frame',
         'world.facts.demolished.length'),
    ]:
        fs.append(func(name, 'ExpressionAndCondition', desc, desc + '.', ret(expr), sentence='the ' + desc[0].lower() + desc[1:],
                       group='Last frame', expression_type='expression'))
    fs += [
        func('DemolishedBuildingName', 'StringExpression', 'Name of a building demolished during the last frame',
             'The name of a building demolished during the last frame (the first one, or the one at an index).',
             ret('world.facts.demolished[Math.max(0, Math.floor(%s))] || ""' % A('Index')),
             [param('Index', 'expression', 'Index (0 for the first one)', optional=True, default='0')],
             group='Last frame', expression_type='string'),
        func('IsInBlast', 'Condition', 'In a blast',
             'Check if objects were in a blast during the last frame (their center was in the radius of the blast, '
             'multiplied by a factor).',
             W + 'const factor = %s;\neventsFunctionContext.returnValue = gdjs.evtTools.object.pickObjectsIf('
             '(obj) => world.isInBlast(obj, factor), eventsFunctionContext.getObjectsLists("Objects"), false, null);\n'
             % A('Factor'),
             [param('Objects', 'objectList', 'Objects'),
              param('Factor', 'expression', 'Factor of the blast radius', default='1.5')],
             sentence='_PARAM1_ was in a blast (radius x _PARAM2_) during the last frame', group='Last frame'),
    ]
    # Statistics.
    for name, desc, expr in [
        ('Tons', 'Tons of buildings brought down', 'world.getTons()'),
        ('BuildingsDown', 'Number of demolished buildings', 'world.buildingsDown'),
        ('BuildingsCount', 'Number of destructible buildings', 'world.getBuildingsCount()'),
        ('StandingPieces', 'Number of standing pieces', 'world.ready ? world.getStandingPieces() : 0'),
        ('MovingPieces', 'Number of falling pieces', 'world.ready ? world.getMovingPieces() : 0'),
        ('PiecesBroken', 'Number of pieces broken off the buildings', 'world.piecesDetached'),
    ]:
        fs.append(func(name, 'ExpressionAndCondition', desc, desc + '.', ret(expr), sentence='the ' + desc[0].lower() + desc[1:],
                       group='Statistics', expression_type='expression'))
    # Effects.
    fs += [
        func('SetEffectObject', 'Action', 'Effect object',
             'Set the object created (at its center) for an effect of the destruction: a 3D particle emitter, '
             'usually. Leave the name empty for no effect.',
             W + 'world.settings.effects[%s] = %s;\n' % (A('Effect'), A('ObjectName')),
             [choice_param('Effect', 'Effect', ['Explosion', 'ExplosionSmoke', 'Dust', 'DebrisSmoke', 'Sparks'], 'Explosion'),
              param('ObjectName', 'string', 'Name of the object')],
             sentence='Use _PARAM2_ as the effect object of _PARAM1_', group='Effects'),
        func('SetSound', 'Action', 'Effect sound',
             'Set the sound played for an event of the destruction. Several sounds separated by commas: one of '
             'them, at random.',
             W + 'world.settings.sounds[%s] = %s;\n' % (A('Event'), A('Sounds')),
             [choice_param('Event', 'Event', ['Explosion', 'Collapse', 'Crush', 'Impact'], 'Explosion'),
              param('Sounds', 'string', 'Sounds (names of the sound resources, separated by commas)')],
             sentence='Use the sounds _PARAM2_ for _PARAM1_', group='Effects'),
        func('SetDemolishedRatio', 'Action', 'Demolished ratio',
             'Set the part of its mass a building must lose to be counted as demolished (from 0 to 1).',
             W + 'world.settings.demolishedRatio = Math.min(1, Math.max(0.01, %s));\n' % A('Ratio'),
             [param('Ratio', 'expression', 'Ratio (from 0 to 1)', default='0.5')],
             sentence='Count a building as demolished when it lost _PARAM1_ of its mass', group='Effects'),
        # Quality.
        func('SetQuality', 'Action', 'Quality preset',
             'Set how many falling pieces and debris are simulated and drawn, and how many dust clouds and smoke '
             'trails are created. Use "Low" on slower devices.',
             W + 'const quality = gdjs.__destruction.QUALITY[String(%s).toLowerCase()];\n'
             'if (quality) {\n  Object.assign(world.settings, quality);\n  world.qualityName = %s;\n'
             '  if (world.ready) world.applyQuality();\n}\n' % (A('Quality'), A('Quality')),
             [choice_param('Quality', 'Quality', ['Low', 'Medium', 'High'], 'High')],
             sentence='Set the quality of the destruction to _PARAM1_', group='Quality'),
        func('Quality', 'StringExpression', 'Quality preset',
             'The last quality preset set ("High" by default, "Custom" after a quality setting is changed).',
             ret('world.qualityName || "High"'), group='Quality', expression_type='string'),
        func('SetMaxFallingPieces', 'Action', 'Maximum falling pieces',
             'Set how many pieces and sections of buildings fall at once, at most: the slowest ones stop or turn '
             'into small debris.',
             W + 'world.settings.maxSections = Math.max(10, %s);\nworld.qualityName = "Custom";\n' % A('Count'),
             [param('Count', 'expression', 'Count', default='240')],
             sentence='Set the maximum number of falling pieces to _PARAM1_', group='Quality'),
        func('SetMaxDebris', 'Action', 'Maximum debris',
             'Set how many small debris fly and lie on the ground, at most: the oldest ones disappear.',
             W + 'world.settings.maxFlying = Math.max(50, %s);\nworld.settings.maxResting = Math.max(50, %s);\n'
             'world.qualityName = "Custom";\n' % (A('Flying'), A('Lying')),
             [param('Flying', 'expression', 'Flying debris', default='2400'),
              param('Lying', 'expression', 'Debris lying on the ground', default='7000')],
             sentence='Set the maximum debris to _PARAM1_ flying and _PARAM2_ lying', group='Quality'),
        func('SetDebrisShadows', 'Action', 'Shadows of the debris',
             'Make the falling pieces and the debris cast shadows, or not.',
             W + 'world.settings.debrisShadows = !!%s;\nworld.qualityName = "Custom";\nif (world.ready) world.applyQuality();\n'
             % A('Shadows'),
             [param('Shadows', 'yesorno', 'Cast shadows', default='yes')],
             sentence='Make the falling pieces and debris cast shadows: _PARAM1_', group='Quality'),
        func('SetEffectsRate', 'Action', 'Dust and smoke',
             'Set how many dust clouds and smoke trails are created per second, at most.',
             W + 'world.settings.dustRate = Math.max(0, %s);\nworld.settings.smokeRate = Math.max(0, %s);\n'
             'world.qualityName = "Custom";\n' % (A('Dust'), A('Smoke')),
             [param('Dust', 'expression', 'Dust clouds per second', default='6'),
              param('Smoke', 'expression', 'Smoke trails per second', default='5')],
             sentence='Create at most _PARAM1_ dust clouds and _PARAM2_ smoke trails per second', group='Quality'),
    ]
    for name, desc, key in [('MaxFallingPieces', 'Maximum falling pieces', 'maxSections'),
                            ('MaxFlyingDebris', 'Maximum flying debris', 'maxFlying'),
                            ('MaxLyingDebris', 'Maximum debris lying on the ground', 'maxResting')]:
        fs.append(func(name, 'Expression', desc, desc + '.', ret('world.settings.%s' % key), group='Quality',
                       expression_type='expression'))
    return extension(
        'Destruction', 'Destruction (3D)',
        'Destructible 3D boxes and buildings with fine fracture and structural collapse, blasts, holes and cuts.',
        'Pieces of buildings and 3D boxes made destructible (walls, piers, slabs, frames, glass, furniture) are '
        'drawn by a few instanced meshes and simulated with the 3D physics engine (Jolt). Blasts carve holes in the '
        'pieces they reach, shots punch round holes, beams cut thin slits, and the pieces that lose their support '
        'fall as sections that break on impact; overloaded supports give way, so buildings collapse progressively.\n\n'
        'The events make the weapons with the damage actions (explosion, hole, cut) and the rays, and the score with '
        'what happened during the last frame (tons brought down, buildings demolished, objects wrecked). The scene '
        'needs the 3D physics engine (a 3D physics behavior on an object) and the material images of the extension.\n\n'
        'Distances are in scene units, at 44 units per meter (the "world scale" of the 3D physics).',
        'Game mechanic', fs, behaviors=[destructible_behavior(), wreckable_behavior(), stuck_behavior()],
        tags=['destruction', 'demolition', '3d', 'physics', 'buildings'])


MATERIALS = [('brickWall', 'Brick wall'), ('brickPier', 'Brick pier (carries more)'), ('stoneWall', 'Stone wall'),
             ('concreteWall', 'Concrete wall'), ('concreteCol', 'Concrete column (carries more)'),
             ('paintWall', 'Painted wall'), ('partition', 'Plaster partition'), ('slabConcrete', 'Concrete slab'),
             ('wood', 'Wood'), ('woodPost', 'Wood post'), ('metalFurn', 'Metal'), ('glass', 'Glass'),
             ('sidewalk', 'Sidewalk (concrete with a pavement top)')]


def behavior(name, full, description, functions, properties, object_type=''):
    return {'description': description, 'fullName': full, 'name': name, 'objectType': object_type,
            'quickCustomizationVisibility': 'hidden', 'eventsFunctions': functions, 'propertyDescriptors': properties,
            'sharedPropertyDescriptors': [],
            'eventsFunctionsFolderStructure': folders(functions, ('onCreated', 'onDestroy', 'doStepPostEvents')),
            'propertiesFolderStructure': {'folderName': '__ROOT', 'children': [{'propertyName': p['name']} for p in properties]}}


def obj_params(behavior_type):
    return [param('Object', 'object', 'Object'), param('Behavior', 'behavior', 'Behavior', behavior_type)]


B = ('const object = objects[0];\nconst behavior = object.getBehavior(eventsFunctionContext.getBehaviorName("Behavior"));\n'
     'const world = gdjs.__destruction.get(runtimeScene);\n')


def bfunc(behavior_type, name, ftype, full, description, code, params=(), sentence='', expression_type=None, group=''):
    return func(name, ftype, full, description, [js(code, 'Object')], obj_params(behavior_type) + list(params),
                sentence=sentence, expression_type=expression_type, group=group)


def lifecycle(behavior_type, name, code):
    return func(name, 'Action', '', '', [DEFINE_ENGINE, js(B + code, 'Object')], obj_params(behavior_type))


def destructible_behavior():
    t = 'Destruction::Destructible'
    functions = [
        lifecycle(t, 'onCreated', '''if (world.editorMode) return;
// The setup waits for the start of the next frame: every object of the scene (and the physics) is there.
world.defer(() => {
    if (behavior.__destroyed) return;
    const engine = gdjs.__destruction;
    const material = engine.deriveMaterial(behavior._getMaterial(), {
        res: behavior._getStrength(), dens: behavior._getDensity(), chunk: behavior._getFragmentSize(),
        cant: behavior._getSidewaysReach(), hang: behavior._getHangingReach() });
    const w = object.getWidth(), h = object.getHeight(), d = object.getDepth();
    const center = [object.getCenterXInScene(), object.getCenterYInScene(), object.getZ() + d / 2];
    const q = object.getAngle() ? engine.qAxis(0, 0, 1, object.getAngle() * engine.DEG) : null;
    if (behavior._getBreakable()) {
        behavior.__building = world.makeDestructible(object, material, behavior._getPartSize());
        // Its collisions are the ones of the pieces now.
        for (const other of object._behaviors || []) {
            if (other.type && other.type.startsWith('Physics3D::')) object.activateBehavior(other.getName(), false);
        }
    } else {
        // Drawn with the other pieces (one draw call for all of them): it never breaks.
        const piece = new engine.Piece(material, center, [w / 2, h / 2, d / 2]);
        piece.q = q;
        piece.faces = engine.ALL_SKIN;
        if (object.getColor) {
            const [r, g, b] = object.getColor().split(';').map((v) => Number(v) / 255);
            if (r < 1 || g < 1 || b < 1) piece.col = engine.linear(new THREE.Color(r, g, b).getHex());
        }
        const box = { c: center, h: [w / 2, h / 2, d / 2], q };
        behavior.__backdrop = world.addBackdrop([piece], behavior._getGroundForDebris() ? null : box, false);
        if (behavior._getGroundForDebris()) {
            const bb = piece.computeBB();
            behavior.__ground = world.addGround([bb[0], bb[1], bb[3], bb[4], bb[5]], box);
        }
    }
    object.hide(true);
});
'''),
        lifecycle(t, 'onDestroy', '''behavior.__destroyed = true;
if (behavior.__building) world.removeBuilding(behavior.__building);
if (behavior.__backdrop) world.removeBackdrop(behavior.__backdrop);
if (behavior.__ground) world.removeGround(behavior.__ground);
behavior.__building = behavior.__backdrop = behavior.__ground = null;
'''),
        bfunc(t, 'IsDemolished', 'Condition', 'Demolished', 'Check if the object lost the demolished ratio of its mass.',
              B + 'eventsFunctionContext.returnValue = !!(behavior.__building && behavior.__building.down);\n',
              sentence='_PARAM0_ is demolished'),
        bfunc(t, 'StandingRatio', 'ExpressionAndCondition', 'Standing ratio',
              'The part of its mass still standing (from 0 to 1).',
              B + 'const b = behavior.__building;\n'
                  'eventsFunctionContext.returnValue = b && b.massInit > 0 ? Math.max(0, b.standing / b.massInit) : 1;\n',
              sentence='the standing ratio', expression_type='expression'),
    ]
    properties = [
        prop('Material', 'Choice', 'concreteWall', 'Material', 'How it looks, how strong and heavy it is.', 'Material',
             choices=MATERIALS),
        prop('Breakable', 'Boolean', True, 'Can break',
             'Uncheck for a box that never breaks: it is still drawn with the other pieces, all at once.', 'Material'),
        prop('GroundForDebris', 'Boolean', False, 'Debris land on it',
             'For a box that does not break, like a sidewalk: debris rest on its top.', 'Material'),
        prop('PartSize', 'Number', 2, 'Size of the parts (in meters)',
             'The box is made of parts of about this size, which can break apart.', 'Structure'),
        prop('Strength', 'Number', 0, 'Strength', 'Resistance to blasts (1 for concrete). 0 keeps the one of the '
             'material.', 'Structure'),
        prop('Density', 'Number', 0, 'Density (t/m3)', '0 keeps the one of the material.', 'Structure'),
        prop('FragmentSize', 'Number', 0, 'Fragment size (in meters)', 'Size of the chunks it breaks into. 0 keeps the one '
             'of the material.', 'Structure'),
        prop('SidewaysReach', 'Number', 0, 'Holds sideways (in meters)', 'How far it can reach past the edge of what '
             'holds it. 0 keeps the one of the material.', 'Structure'),
        prop('HangingReach', 'Number', 0, 'Holds hanging (in meters)', 'How far it can hang below what holds it. 0 keeps '
             'the one of the material.', 'Structure'),
    ]
    return behavior('Destructible', 'Destructible box',
                    'Make a 3D box destructible: it becomes pieces of a material that break, fall and collapse. A box '
                    'that does not break is drawn with the other pieces (for many boxes, it is much faster).',
                    functions, properties, object_type='Scene3D::Cube3DObject')


def wreckable_behavior():
    t = 'Destruction::Wreckable'
    functions = [
        lifecycle(t, 'onCreated', 'if (!world.editorMode) behavior.__wreckable = world.addWreckable(object, behavior);\n'),
        lifecycle(t, 'onDestroy', 'if (behavior.__wreckable) world.removeWreckable(behavior.__wreckable);\n'),
        bfunc(t, 'WasWrecked', 'Condition', 'Was wrecked',
              'Check if the object was wrecked during the last frame. Replace it by its wreck, or delete it.',
              B + 'const w = behavior.__wreckable;\n'
                  'eventsFunctionContext.returnValue = !!(w && w.wrecked && w.wreckedFrame >= world.frameNumber);\n',
              sentence='_PARAM0_ was wrecked during the last frame'),
        bfunc(t, 'IsWrecked', 'Condition', 'Is wrecked', 'Check if the object is wrecked.',
              B + 'eventsFunctionContext.returnValue = !!(behavior.__wreckable && behavior.__wreckable.wrecked);\n',
              sentence='_PARAM0_ is wrecked'),
        bfunc(t, 'IsHitByLastRay', 'Condition', 'Hit by the last ray', 'Check if the object is what the last ray hit.',
              B + 'eventsFunctionContext.returnValue = !!(world.lastRay && world.lastRay.wreckable && '
                  'world.lastRay.wreckable.obj === object);\n',
              sentence='_PARAM0_ is hit by the last ray'),
        bfunc(t, 'Damage', 'Action', 'Damage', 'Lower the health of the object: at 0, it is wrecked.',
              B + 'if (behavior.__wreckable) world.damageWreckable(behavior.__wreckable, %s, 0);\n' % A('Damage'),
              [param('Damage', 'expression', 'Damage')], sentence='Damage _PARAM0_ by _PARAM2_'),
        bfunc(t, 'Wreck', 'Action', 'Wreck', 'Wreck the object now.',
              B + 'if (behavior.__wreckable) world.wreck(behavior.__wreckable);\n', sentence='Wreck _PARAM0_'),
        bfunc(t, 'Health', 'ExpressionAndCondition', 'Health', 'The health of the object.',
              B + 'eventsFunctionContext.returnValue = behavior._getHealth();\n', sentence='the health',
              expression_type='expression'),
    ]
    properties = [
        prop('Health', 'Number', 140, 'Health', 'A rocket blast takes up to 200, a cannon shot 60, the cutter 120 per '
             'second.'),
        prop('ExplosionRadius', 'Number', 70, 'Explosion radius (in pixels)', 'The blast when it is wrecked (0 for none).'),
    ]
    return behavior('Wreckable', 'Wreckable object',
                    'An object that blasts push (with its 3D physics behavior) and damage, that rays hit, and that is '
                    'wrecked (with a blast) when its health reaches 0, like a car.', functions, properties)


def stuck_behavior():
    t = 'Destruction::StuckOnPiece'
    functions = [
        lifecycle(t, 'onCreated', '''if (world.editorMode) return;
// At the start of the next frame: the events that created the object have placed it.
world.defer(() => { if (!behavior.__destroyed) behavior.__stuck = world.stick(object, behavior); });
'''),
        lifecycle(t, 'onDestroy', 'behavior.__destroyed = true;\nif (behavior.__stuck) world.unstick(behavior.__stuck);\n'),
        bfunc(t, 'IsStuck', 'Condition', 'Is stuck on a piece', 'Check if the object is stuck on a piece.',
              B + 'const s = behavior.__stuck;\neventsFunctionContext.returnValue = !!(s && s.host && !s.lost);\n',
              sentence='_PARAM0_ is stuck on a piece'),
        bfunc(t, 'HasLostItsPiece', 'Condition', 'Lost its piece',
              'Check if the piece the object was stuck on broke, with nothing left where the object was.',
              B + 'eventsFunctionContext.returnValue = !!(behavior.__stuck && behavior.__stuck.lost);\n',
              sentence='_PARAM0_ lost the piece it was stuck on'),
    ]
    properties = [prop('Margin', 'Number', 0, 'Extra distance (in pixels)', 'How far from a piece the center of the '
                                                                            'object can be to stick on it (8 pixels more).')]
    return behavior('StuckOnPiece', 'Stuck on a piece',
                    'The object sticks on the standing piece under its center when it is created: it moves with it '
                    'when it falls. When the piece breaks, it sticks on what is left there, if anything.',
                    functions, properties)


# ------------------------------------------------------------------ DestructibleBuildings
STYLE_CHOICES = [('Hotel', 'Hotel (stone, shops on the ground floor)'), ('Apartments', 'Brick apartments (fire escapes)'),
                 ('Warehouse', 'Warehouse (loading docks)'), ('GlassTower', 'Glass tower (curtain wall, lobby)'),
                 ('Shops', 'Shops with flats above (balconies)'), ('OfficeBlock', 'Office block (ribbon windows, lobby)'),
                 ('ClockTower', 'Clock tower'), ('House', 'Wood house (2 floors, gable roof, porch)')]


def buildings_extension(area_placeholder):
    code = ('if (gdjs.__destructibleBuildings) return;\ngdjs.__destructibleBuildings = {};\n\n'
            'const installBuildings = (engine) => {\n'
            'const { Piece, MAT, MATERIAL_LIST, LOOKS, M, DEG, ALL_SKIN, faceCode, setFace, qAxis, qMul, qRot, seeded, '
            'linear, hashString } = engine;\n'
            'const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);\n\n' + read_js('buildings') + '\n};\n\n'
            'if (gdjs.__destruction) installBuildings(gdjs.__destruction);\n'
            'else (gdjs.__destructionUsers || (gdjs.__destructionUsers = [])).push(installBuildings);\n')
    t = 'DestructibleBuildings::Building'
    O = 'const object = objects[0];\n'
    define = [DEFINE_ENGINE, call('DestructibleBuildings::DefineGenerator', '', '')]
    obj_param = [param('Object', 'object', 'Object', t)]

    def ofunc(name, ftype, full, description, code_, params=(), sentence='', expression_type=None, group='',
              lifecycle_=False):
        return func(name, ftype, full, description, (define if lifecycle_ else []) + [js(O + code_, 'Object')],
                    obj_param + list(params), sentence=sentence, expression_type=expression_type, group=group)

    object_functions = [
        ofunc('onCreated', 'Action', '', '', '''// The area placeholder only gives the default size of the object.
for (const child of object.getChildrenContainer().getAdhocListOfAllInstances()) child.deleteFromScene();
if (object.__building) object.__building.dispose();
object.__building = new gdjs.__destructibleBuildings.BuildingOfObject(object);
''', lifecycle_=True),
        ofunc('onDestroy', 'Action', '', '', 'if (object.__building) object.__building.dispose();\n'),
        ofunc('doStepPostEvents', 'Action', '', '', 'if (object.__building) object.__building.update();\n'),
        ofunc('onHotReloading', 'Action', '', '', 'if (object.__building) object.__building.onHotReloading();\n'),
        ofunc('IsDemolished', 'Condition', 'Demolished', 'Check if the building lost the demolished ratio of its mass.',
              'const b = object.__building && object.__building.getBuilding();\neventsFunctionContext.returnValue = !!(b && b.down);\n',
              sentence='_PARAM0_ is demolished'),
        ofunc('StandingRatio', 'ExpressionAndCondition', 'Standing ratio', 'The part of its mass still standing (from 0 to 1).',
              'const b = object.__building && object.__building.getBuilding();\n'
              'eventsFunctionContext.returnValue = b && b.massInit > 0 ? Math.max(0, b.standing / b.massInit) : 1;\n',
              sentence='the standing ratio', expression_type='expression'),
        ofunc('Floors', 'Expression', 'Floors', 'The number of floors of the building (from the height of the object).',
              'const styles = {Hotel: "hotel", Apartments: "brick", Warehouse: "warehouse", GlassTower: "tower", '
              'Shops: "shops", OfficeBlock: "office", ClockTower: "clock", House: "house"};\n'
              'eventsFunctionContext.returnValue = gdjs.__destructibleBuildings.floorsForHeight(styles[object._getStyle()] '
              '|| "brick", object.getDepth() / 44);\n', expression_type='expression'),
    ]
    properties = [
        prop('Style', 'Choice', 'Apartments', 'Style', 'The facades, the ground floor, the inside and the roof.',
             'Building', choices=STYLE_CHOICES),
        prop('BuildingName', 'String', '', 'Name', 'Given when it is demolished. Copies of an object without a name all '
             'differ a bit.', 'Building'),
        prop('Signs', 'String', '', 'Shop signs', 'Rows of the sign atlas (0 to 7) of the shops, separated by commas. '
             'Empty: chosen at random.', 'Building'),
        prop('Destructible', 'Boolean', True, 'Destructible', 'Uncheck for a building that never breaks, like the '
             'buildings around the play area: it is only drawn, uploaded once.', 'Destruction'),
        prop('Simplified', 'Boolean', False, 'Simplified (facades only)', 'For a building that does not break: windows '
             'of one pane, no interior, blank walls on the sides without facade. About 5 times fewer pieces.',
             'Destruction'),
        prop('Facades', 'Choice', 'Front', 'Facades of a simplified building', 'Seen from above with the front at the '
             'top. Towers and office blocks always have facades all around.', 'Destruction',
             choices=[('Front', 'Front only'), ('FrontAndLeft', 'Front and left side'),
                      ('FrontAndRight', 'Front and right side'), ('AllSides', 'All sides')]),
        prop('Collisions', 'Boolean', True, 'Collisions', 'A building that does not break: characters walk against it.',
             'Destruction'),
        prop('Entrance', 'Choice', 'None', 'Open entrance', 'An open door on a side.', 'Inside',
             choices=[('None', 'None'), ('Front', 'Front'), ('Back', 'Back')]),
        prop('Stairs', 'Choice', 'None', 'Stairs', 'A stairwell on a side, at the opposite of the entrance.', 'Inside',
             choices=[('None', 'None'), ('Left', 'Left'), ('Right', 'Right')]),
        prop('StairsTop', 'Choice', 'Roof', 'Stairs go up to', '', 'Inside',
             choices=[('Roof', 'The roof'), ('TopFloor', 'The top floor')]),
    ]
    building_object = {
        'areaMaxX': 600, 'areaMaxY': 450, 'areaMaxZ': 650, 'areaMinX': 0, 'areaMinY': 0, 'areaMinZ': 0,
        'defaultName': 'Building', 'description': 'A building made of thousands of pieces (walls, piers, slabs, window '
        'frames, glass, furniture, stairs) that break and collapse. Its width and height are its footprint and its '
        'depth its height: the number of floors follows. Turn it to choose where its front faces.',
        'fullName': 'Destructible building', 'helpPath': '', 'iconUrl': '', 'is3D': True,
        'isUsingLegacyInstancesRenderer': True, 'name': 'Building', 'previewIconUrl': '',
        'objects': [area_placeholder], 'objectsFolderStructure': {'folderName': '__ROOT', 'children': [{'objectName': 'AreaPlaceholder'}]},
        'objectsGroups': [], 'layers': [{
            'ambientLightColorB': 200, 'ambientLightColorG': 200, 'ambientLightColorR': 200,
            'camera2DPlaneMaxDrawingDistance': 5000, 'camera3DFarPlaneDistance': 10000, 'camera3DFieldOfView': 45,
            'camera3DNearPlaneDistance': 3, 'cameraType': '', 'followBaseLayerCamera': False, 'isLightingLayer': False,
            'isLocked': False, 'name': '', 'renderingType': '', 'visibility': True,
            'cameras': [{'defaultSize': True, 'defaultViewport': True, 'height': 0, 'viewportBottom': 1, 'viewportLeft': 0,
                         'viewportRight': 1, 'viewportTop': 0, 'width': 0}], 'effects': []}],
        'instances': [{'angle': 0, 'customSize': True, 'depth': 650, 'height': 450, 'keepRatio': True, 'layer': '',
                       'name': 'AreaPlaceholder', 'persistentUuid': '7b0c8f52-9a51-4c43-8d0e-6a4f0b1d2e01', 'width': 600,
                       'x': 0, 'y': 0, 'zOrder': 1, 'numberProperties': [], 'stringProperties': [], 'initialVariables': []}],
        'editionSettings': {}, 'searchPhrases': ['building', 'destructible building', 'house', 'skyscraper'],
        'eventsFunctions': object_functions,
        'eventsFunctionsFolderStructure': folders(object_functions, ('onCreated', 'onDestroy', 'doStepPostEvents', 'onHotReloading')),
        'propertyDescriptors': properties,
        'propertiesFolderStructure': {'folderName': '__ROOT', 'children': [{'propertyName': p['name']} for p in properties]},
    }
    fs = [func('DefineGenerator', 'Action', 'Load the building generator',
               'Load the code generating the buildings. The Building object does it itself.', code, group='Advanced')]
    ext = extension('DestructibleBuildings', 'Destructible buildings',
                    'Buildings made of thousands of pieces that break and collapse, drawn in the scene editor.',
                    'The "Building" object generates a building in its area: hotel, brick apartments, warehouse, glass '
                    'tower, shops, office block, clock tower or wood house, with facades, floors, columns, partitions, '
                    'furniture, roofs and, optionally, an open entrance and stairs up to the roof. It is made of the '
                    'pieces of the Destruction extension: it breaks and collapses like them. Buildings that never break '
                    '(around the play area) are only drawn, and can be simplified (facades only).\n\nIts width and '
                    'height are its footprint, its depth its height (the number of floors follows). Turn it to choose '
                    'where its front faces (90 degree steps keep the structure exact).',
                    'Game mechanic', fs, objects=[building_object], tags=['buildings', 'destruction', '3d'])
    ext['dependencies'] = []
    return ext


# ------------------------------------------------------------------ helpers of the game
def helper_extensions():
    popups = extension(
        'ScorePopups', 'Score popups', 'Floating texts showing the points scored, stacked near the center of the screen.',
        'Texts (like "+1,200  3.4 t") rising and fading out, stacked at the right of the center of a layer.',
        'User interface', [
            func('Show', 'Action', 'Show a popup', 'Show a popup with a text object.',
                 'const popups = runtimeScene.__scorePopups || (runtimeScene.__scorePopups = []);\n'
                 'const obj = runtimeScene.createObject(%s);\nif (!obj) return;\nobj.setLayer(%s);\n'
                 'const big = %s;\nif (obj.setCharacterSize) obj.setCharacterSize(big ? 34 : 24);\n'
                 'if (obj.setColor) obj.setColor(big ? "255;200;60" : "255;255;255");\nobj.setText(%s);\n'
                 'for (const other of popups) other.targetY -= big ? 44 : 34;\n'
                 'popups.push({ obj, age: 0, targetY: 330, y: 360 });\n'
                 '// Keep the stack short.\nwhile (popups.length > 4) popups.shift().obj.deleteFromScene();\n'
                 % (A('TextObject'), A('Layer'), A('Big'), A('Text')),
                 [param('TextObject', 'objectListOrEmptyIfJustDeclared', 'Text object', 'TextObject::Text'),
                  param('Layer', 'layer', 'Layer', default='""'), param('Text', 'string', 'Text'),
                  param('Big', 'yesorno', 'Big (bigger and golden)', default='no')],
                 sentence='Show the popup _PARAM3_ with _PARAM1_ on layer _PARAM2_ (big: _PARAM4_)'),
            func('Update', 'Action', 'Animate the popups', 'Make the popups rise and fade out. Run it every frame.',
                 'const popups = runtimeScene.__scorePopups || [];\nconst dt = runtimeScene.getElapsedTime() / 1000;\n'
                 'for (let i = popups.length - 1; i >= 0; i--) {\n  const popup = popups[i];\n'
                 '  // Right of the center of the layer, whatever the width of the screen.\n'
                 '  const x = runtimeScene.getLayer(popup.obj.getLayer()).getCameraX() + 60;\n'
                 '  popup.age += dt;\n  popup.y += (popup.targetY - popup.y) * Math.min(1, dt * 10);\n'
                 '  popup.obj.setX(x);\n  popup.obj.setY(popup.y);\n'
                 '  const fadeOut = Math.min(1, Math.max(0, (2.2 - popup.age) / 0.5)), fadeIn = Math.min(1, popup.age / 0.12);\n'
                 '  popup.obj.setOpacity(255 * fadeOut * fadeIn);\n'
                 '  if (popup.age > 2.2) { popup.obj.deleteFromScene(); popups.splice(i, 1); }\n}\n',
                 sentence='Animate the score popups'),
        ], tags=['score', 'popup', 'text'])
    popups['dimension'] = ''
    formatting = extension(
        'NumberFormatting', 'Number formatting', 'Format numbers as times (m:ss) and with thousands separators.',
        'Expressions to format numbers: a time in seconds as minutes and seconds ("2:05"), and a number with '
        'thousands separators ("12,500").', 'General', [
            func('FormatTime', 'StringExpression', 'Time as m:ss', 'A time in seconds as minutes and seconds (rounded up).',
                 'const s = Math.max(0, Math.ceil(%s));\n'
                 'eventsFunctionContext.returnValue = Math.floor(s / 60) + ":" + String(s %% 60).padStart(2, "0");\n'
                 % A('Seconds'), [param('Seconds', 'expression', 'Seconds')], expression_type='string'),
            func('FormatNumber', 'StringExpression', 'Number with separators', 'A number rounded, with thousands separators.',
                 'eventsFunctionContext.returnValue = Math.round(%s).toLocaleString("en-US");\n' % A('Value'),
                 [param('Value', 'expression', 'Value')], expression_type='string'),
        ], tags=['format', 'time', 'number'])
    formatting['dimension'] = ''
    beam = extension(
        'LaserBeam3D', 'Laser beam (3D)', 'A glowing beam between two points of a 3D layer.',
        'Draw a glowing beam (a bright core in an additive glow) between two points of a 3D layer, like a laser or a '
        'cutting beam.', 'Visual effect', [
            func('Draw', 'Action', 'Draw a beam', 'Draw the beam of a layer between two points, for this frame and the next ones.',
                 'const layer = runtimeScene.getLayer(%s);\nconst group = layer.getRenderer().getThreeGroup();\n'
                 'if (!group) return;\nconst THREE = globalThis.THREE;\n'
                 'let beam = group.__laserBeam;\nif (!beam) {\n'
                 '  beam = new THREE.Group();\n'
                 '  const core = new THREE.Mesh(new THREE.CylinderGeometry(1, 0.3, 1, 6, 1, true),\n'
                 '    new THREE.MeshBasicMaterial({ color: 0xfff2d0, transparent: true, opacity: 0.95, depthWrite: false }));\n'
                 '  const glow = new THREE.Mesh(new THREE.CylinderGeometry(1, 0.3, 1, 8, 1, true),\n'
                 '    new THREE.MeshBasicMaterial({ color: 0xff4a1c, transparent: true, opacity: 0.45, depthWrite: false,\n'
                 '      blending: THREE.AdditiveBlending }));\n'
                 '  beam.add(core);\n  beam.add(glow);\n  beam.userData = { core, glow };\n'
                 '  group.add(beam);\n  group.__laserBeam = beam;\n}\n'
                 'const a = new THREE.Vector3(%s, %s, %s);\n'
                 'const dir = new THREE.Vector3(%s, %s, %s).sub(a);\nconst length = dir.length();\n'
                 'beam.visible = length > 0;\nif (!beam.visible) return;\n'
                 'beam.position.copy(a).addScaledVector(dir, 0.5);\n'
                 'beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());\n'
                 'const pulse = 1 + Math.sin(runtimeScene.getTimeManager().getTimeFromStart() / 1000 * 60) * 0.2;\n'
                 'const width = %s;\n'
                 'beam.userData.core.scale.set(1.2 * width * pulse, length, 1.2 * width * pulse);\n'
                 'beam.userData.glow.scale.set(3.5 * width * pulse, length, 3.5 * width * pulse);\n'
                 % (A('Layer'), A('X1'), A('Y1'), A('Z1'), A('X2'), A('Y2'), A('Z2'), A('Width')),
                 [param('Layer', 'layer', 'Layer', default='""'),
                  param('X1', 'expression', 'Start X'), param('Y1', 'expression', 'Start Y'), param('Z1', 'expression', 'Start Z'),
                  param('X2', 'expression', 'End X'), param('Y2', 'expression', 'End Y'), param('Z2', 'expression', 'End Z'),
                  param('Width', 'expression', 'Width (in pixels)', default='1')],
                 sentence='Draw the beam of layer _PARAM1_ from _PARAM2_; _PARAM3_; _PARAM4_ to _PARAM5_; _PARAM6_; _PARAM7_'),
            func('Hide', 'Action', 'Hide the beam', 'Hide the beam of a layer.',
                 'const group = runtimeScene.getLayer(%s).getRenderer().getThreeGroup();\n'
                 'if (group && group.__laserBeam) group.__laserBeam.visible = false;\n' % A('Layer'),
                 [param('Layer', 'layer', 'Layer', default='""')], sentence='Hide the beam of layer _PARAM1_'),
        ], tags=['laser', 'beam', '3d'])
    stats = extension(
        'PerformanceStats', 'Performance stats', 'The frame rate, draw calls and triangles of the last frame, as a text.',
        'A text with the frame rate (smoothed), the draw calls and the triangles drawn during the last frame, every '
        'layer and every pass included. Use it once per frame, in a text shown while testing the performance.',
        'Advanced', [
            func('Summary', 'StringExpression', 'Frame rate, draw calls and triangles',
                 'The frame rate, the draw calls and the triangles of the last frame. Use it once per frame.',
                 'const renderer = runtimeScene.getGame().getRenderer().getThreeRenderer();\n'
                 'const stats = runtimeScene.__performanceStats || (runtimeScene.__performanceStats = { fps: 60, calls: 0, triangles: 0 });\n'
                 'if (renderer) {\n'
                 '  // Counted over the whole frame (every layer and every pass), from one call to the next.\n'
                 '  renderer.info.autoReset = false;\n'
                 '  stats.calls = renderer.info.render.calls;\n  stats.triangles = renderer.info.render.triangles;\n'
                 '  renderer.info.reset();\n}\n'
                 'const dt = runtimeScene.getElapsedTime() / 1000;\n'
                 'if (dt > 0) stats.fps += (1 / dt - stats.fps) * 0.1;\n'
                 'eventsFunctionContext.returnValue = Math.round(stats.fps) + " fps   " + stats.calls + " draw calls   " + '
                 'Math.round(stats.triangles / 1000) + "k triangles";\n', expression_type='string'),
        ], tags=['performance', 'fps', 'debug'])
    stats['dimension'] = ''
    return [popups, formatting, beam, stats]
