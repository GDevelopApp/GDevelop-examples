#!/usr/bin/env python3
"""Run gameplay tests of 3D Fuji Drift headless, with the GDevelop desktop app for Linux in command line mode.

usage: python3 source/run_tests.py [test.js | @stored-test-name ...]

With no argument, runs every test of `tests/`. A `.js` file is run from its source, so a test can be changed and run
again without rebuilding; `@name` runs a test stored in the project, by its
name in the project (`@"drift"`). Each test runs in its own GDevelop process, as
GDevelop stops a batch at the first failure.

Environment:
  GDEVELOP_CLI   the `gdevelop` executable of an unpacked GDevelop for Linux (5.6.289 or newer). Required.
  TEST_OUTPUT    where screenshots and results are written (default: <temp folder>/fuji-drift-tests/<test>/).
  TEST_TIMEOUT   time budget of one test in milliseconds (default: 120000).
  TEST_PROJECT   another project file to test (default: ../3d-fuji-drift.json).

Needs `xvfb-run` (package xvfb) and the runtime libraries of Electron.
"""
import base64
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.environ.get('TEST_PROJECT') or os.path.join(HERE, '..', '3d-fuji-drift.json')
GDEVELOP = os.environ.get('GDEVELOP_CLI')
OUTPUT = os.environ.get('TEST_OUTPUT') or os.path.join(tempfile.gettempdir(), 'fuji-drift-tests')
TIMEOUT_MS = int(os.environ.get('TEST_TIMEOUT', '120000'))


def safe(name):
    return re.sub(r'[^\w-]', '_', name)


def run_test(test):
    if test.startswith('@'):
        name, arguments = test[1:], {}
    else:
        name = os.path.splitext(os.path.basename(test))[0]
        arguments = {'source': open(test).read(), 'persist': False}
    arguments.update({'scope': {'type': 'project'}, 'test_name': name, 'timeout_ms': TIMEOUT_MS,
                      'screenshots': os.environ.get('SHOTS','on-failure')})
    folder = os.path.join(OUTPUT, safe(name))
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):
        if os.path.isfile(os.path.join(folder, old)):
            os.remove(os.path.join(folder, old))
    calls_path = os.path.join(folder, 'calls.json')
    result_path = os.path.join(folder, 'cli-result.json')
    json.dump([{'name': 'run_gameplay_test', 'arguments': arguments}], open(calls_path, 'w'))
    # GDevelop writes the code of extensions in a folder of the temp folder: tests running at the same time must not share it.
    temp_folder = os.path.join(folder, 'temp')
    shutil.rmtree(temp_folder, ignore_errors=True)
    os.makedirs(temp_folder)
    started = time.time()
    with open(os.path.join(folder, 'gdevelop.log'), 'w') as log:
        subprocess.run(['timeout', str(TIMEOUT_MS // 1000 + 300), 'xvfb-run', '-a', '-s', '-screen 0 1600x900x24',
                        GDEVELOP, '--no-sandbox', '--disable-update-check',
                        '--user-data-dir=' + os.path.join(OUTPUT, '.gdevelop-user-data'),
                        '--run-command', 'RUN_EDITOR_FUNCTIONS', os.path.abspath(PROJECT), '--json', '--dry-run',
                        '--results-path', result_path, '--cmd-args', calls_path],
                       stdout=log, stderr=subprocess.STDOUT, env={**os.environ, 'TMPDIR': temp_folder})
    shutil.rmtree(temp_folder, ignore_errors=True)
    if not os.path.exists(result_path):
        print('=== %s: no result from GDevelop, see %s' % (name, log.name))
        return False
    result = (json.load(open(result_path)).get('results') or [{}])[0]
    output = result.get('output') or {}
    screenshots = output.get('screenshots') or []
    for index, screenshot in enumerate(screenshots):
        for key, extension in (('jpegBase64', 'jpg'), ('pngBase64', 'png')):
            if screenshot.get(key):
                path = os.path.join(folder, '%02d_%s.%s' % (index, safe(screenshot.get('label') or 'shot'), extension))
                open(path, 'wb').write(base64.b64decode(screenshot[key]))
                screenshot[key] = path
    json.dump(result, open(os.path.join(folder, 'result.json'), 'w'), indent=1)
    print('=== %s: %s in %.0f s' % (name, output.get('status') or 'failed', time.time() - started))
    if output.get('message'):
        print('  ' + output['message'])
    for assertion in output.get('assertions', []):
        print('  %s %s' % ('PASS' if assertion.get('passed') else 'FAIL', assertion.get('message')))
    for error in output.get('errors', []):
        print('  ERROR', json.dumps(error)[:1500])
    if output.get('performance'):
        print('  performance:', json.dumps(output['performance']))
    if screenshots:
        print('  screenshots in', folder)
    return bool(result.get('success')) and output.get('status') == 'passed'


if __name__ == '__main__':
    if not GDEVELOP:
        sys.exit('Set GDEVELOP_CLI to the gdevelop executable of an unpacked GDevelop for Linux.')
    tests = sys.argv[1:] or sorted(glob.glob(os.path.join(HERE, 'tests', '*.js')))
    failed = [test for test in tests if not run_test(test)]
    print('%d passed, %d failed%s' % (len(tests) - len(failed), len(failed),
                                      ': ' + ', '.join(failed) if failed else ''))
    sys.exit(1 if failed else 0)
