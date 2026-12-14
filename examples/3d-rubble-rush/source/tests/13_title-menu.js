// The title screen shows the menu over the city seen from above; "Play" starts the round.
await harness.goToScene('Title');
await harness.stepFrames(30);
const scene = harness.getCurrentRuntimeScene();
const menu = scene.getObjects('Menu')[0];
harness.assert(menu && !menu.isHidden(), 'the title menu is shown');
harness.assert(scene.__destructionWorld.piecesTotal > 10000, 'the city is built behind the menu (' + scene.__destructionWorld.piecesTotal + ' pieces)');
const camera = harness.getCameraState('');
await harness.stepFrames(30);
const cameraLater = harness.getCameraState('');
harness.assert(Math.hypot(cameraLater.x - camera.x, cameraLater.y - camera.y) > 1, 'the camera circles above the city');
await harness.takeScreenshot('title');
// A phone in landscape: the game gets wider, the "how to play" card follows the right edge.
harness.setGameResolutionSize(1560, 720);
await harness.stepFrames(3);
const card = scene.getObjects('HowToPanel')[0];
harness.assert(Math.abs(card.getX() + card.getWidth() - (1560 - 24)) < 2, 'the card stays at the right edge (' + Math.round(card.getX() + card.getWidth()) + ')');
await harness.takeScreenshot('title on a phone');
harness.setKeyPressed('Return', true); await harness.stepFrames(2);
harness.setKeyPressed('Return', false); await harness.stepFrames(5);
harness.assert(harness.getSceneName() === 'City', 'Enter on "Play" starts the round (scene: ' + harness.getSceneName() + ')');
