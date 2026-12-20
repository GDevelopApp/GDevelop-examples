// @ts-check
/**
 * Update the extensions embedded in the examples to the versions of the
 * extensions repository, the way the editor imports an extension.
 *
 * Usage:
 *   node scripts/update-extensions.js --gdevelop-root-path=../GDevelop \
 *     --extensions-path=../GDevelop-extensions/extensions [options]
 *
 *   --gdevelop-root-path=...    A GDevelop repository, with `npm install` done
 *                               in newIDE/app (for libGD.js and the runtime).
 *   --extensions-path=...       Folder searched for the extension files.
 *   --extensions=A,B            Only update these extensions.
 *   --projects=a.json,b.json    Only update these project files.
 *   --include-breaking-changes  Also do the updates with breaking changes,
 *                               which the editor asks to confirm.
 *   --list                      Only print the updates to do.
 *   --changed-projects-file=... Where to write the updated project files, one
 *                               per line, to run their gameplay tests with
 *                               `run-gameplay-tests.js --projects-file=...`.
 *   --summary-file=...          Where to write a Markdown summary.
 */
const fs = require('fs');
const path = require('path');
const args = require('minimist')(process.argv.slice(2));
const { loadGDevelopCoreAndExtensions } = require('./lib/GDevelopCoreLoader');
const { listExampleProjectFiles } = require('./lib/GameplayTestsProjectFinder');
const {
  findExtensionUpdates,
  updateExtensionsInProjectText,
} = require('./lib/ExtensionsUpdater');

/** @typedef {import('./lib/ExtensionsUpdater').ExtensionUpdate} ExtensionUpdate */
/** @typedef {{ projectFile: string, extensionUpdates: ExtensionUpdate[] }} ProjectUpdate */

const repositoryPath = path.resolve(__dirname, '..');

/**
 * @param {unknown} value
 * @returns {string[]}
 */
const parseList = (value) =>
  typeof value === 'string'
    ? value
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean)
    : [];

/**
 * @param {string} extensionsPath
 * @returns {Map<string, any>} The serialized extensions, by name.
 */
const readExtensions = (extensionsPath) => {
  /** @type {Map<string, any>} */
  const extensions = new Map();
  /** @param {string} folderPath */
  const readFolder = (folderPath) => {
    for (const entry of fs.readdirSync(folderPath, { withFileTypes: true })) {
      const entryPath = path.join(folderPath, entry.name);
      if (entry.isDirectory()) {
        readFolder(entryPath);
      } else if (entry.name.endsWith('.json')) {
        const extension = JSON.parse(fs.readFileSync(entryPath, 'utf8'));
        if (
          typeof extension.name === 'string' &&
          typeof extension.version === 'string' &&
          Array.isArray(extension.eventsFunctions)
        ) {
          extensions.set(extension.name, extension);
        }
      }
    }
  };
  readFolder(extensionsPath);
  return extensions;
};

/**
 * @param {ExtensionUpdate} extensionUpdate
 * @returns {string}
 */
const formatExtensionUpdate = ({ name, fromVersion, toVersion }) =>
  `${name} ${fromVersion} → ${toVersion}`;

/**
 * @param {ProjectUpdate[]} projectUpdates
 * @returns {string}
 */
const makeUpdatesTable = (projectUpdates) => {
  /** @type {Map<string, { fromVersions: Set<string>, toVersion: string, examples: string[] }>} */
  const updatesByExtension = new Map();
  for (const { projectFile, extensionUpdates } of projectUpdates) {
    for (const { name, fromVersion, toVersion } of extensionUpdates) {
      const update = updatesByExtension.get(name) || {
        fromVersions: new Set(),
        toVersion,
        examples: [],
      };
      update.fromVersions.add(fromVersion);
      update.examples.push(path.basename(projectFile, '.json'));
      updatesByExtension.set(name, update);
    }
  }
  return [
    '| Extension | From | To | Examples |',
    '|---|---|---|---|',
    ...[...updatesByExtension.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(
        ([name, { fromVersions, toVersion, examples }]) =>
          `| ${name} | ${[...fromVersions].join(', ')} | ${toVersion} | ` +
          `${examples.join(', ')} |`
      ),
  ].join('\n');
};

/**
 * @param {ProjectUpdate[]} doneProjectUpdates
 * @param {ProjectUpdate[]} breakingProjectUpdates
 * @param {string[]} failedProjectFiles
 * @returns {string}
 */
const makeSummary = (
  doneProjectUpdates,
  breakingProjectUpdates,
  failedProjectFiles
) => {
  const lines = [
    `Updates ${doneProjectUpdates.length} example(s) to the latest version ` +
      'of their extensions, imported like the editor does.',
    '',
    makeUpdatesTable(doneProjectUpdates),
  ];
  if (breakingProjectUpdates.length > 0) {
    lines.push(
      '',
      '**Not updated, because of breaking changes** (update them in the ' +
        'editor, or run the script with `--include-breaking-changes`, then ' +
        'check the games):',
      ''
    );
    for (const { projectFile, extensionUpdates } of breakingProjectUpdates) {
      for (const extensionUpdate of extensionUpdates) {
        lines.push(
          `- ${path.basename(projectFile, '.json')}: ` +
            `${formatExtensionUpdate(extensionUpdate)}. ` +
            extensionUpdate.breakingChanges.join(' ').replace(/\s+/g, ' ')
        );
      }
    }
  }
  if (failedProjectFiles.length > 0) {
    lines.push('', '**Failed to update:** ' + failedProjectFiles.join(', '));
  }
  return lines.join('\n') + '\n';
};

(async () => {
  if (!args['extensions-path']) {
    console.error('❌ Pass --extensions-path, the folder of the extensions.');
    process.exit(1);
  }
  const onlyExtensionNames = parseList(args['extensions']);
  const onlyProjectFiles = parseList(args['projects']);
  const includeBreakingChanges = !!args['include-breaking-changes'];

  const availableExtensions = readExtensions(
    path.resolve(args['extensions-path'])
  );
  if (onlyExtensionNames.length > 0) {
    for (const name of [...availableExtensions.keys()]) {
      if (!onlyExtensionNames.includes(name)) availableExtensions.delete(name);
    }
  }

  /** @type {ProjectUpdate[]} */
  const projectUpdates = [];
  /** @type {ProjectUpdate[]} */
  const breakingProjectUpdates = [];
  const projectFiles =
    onlyProjectFiles.length > 0
      ? onlyProjectFiles
      : listExampleProjectFiles(path.join(repositoryPath, 'examples'));
  for (const projectFile of projectFiles) {
    const project = JSON.parse(
      fs.readFileSync(path.join(repositoryPath, projectFile), 'utf8')
    );
    const { extensionUpdates, warnings } = findExtensionUpdates(
      project.eventsFunctionsExtensions || [],
      availableExtensions
    );
    for (const warning of warnings)
      console.warn(`⚠️ ${projectFile}: ${warning}`);

    const updatesToDo = extensionUpdates.filter(
      ({ breakingChanges }) =>
        includeBreakingChanges || breakingChanges.length === 0
    );
    const breakingUpdates = extensionUpdates.filter(
      (extensionUpdate) => !updatesToDo.includes(extensionUpdate)
    );
    if (updatesToDo.length > 0) {
      projectUpdates.push({ projectFile, extensionUpdates: updatesToDo });
      console.info(
        `ℹ️ ${projectFile}: ${updatesToDo
          .map(formatExtensionUpdate)
          .join(', ')}`
      );
    }
    if (breakingUpdates.length > 0) {
      breakingProjectUpdates.push({
        projectFile,
        extensionUpdates: breakingUpdates,
      });
      console.info(
        `⏭️ ${projectFile}: skipped because of breaking changes: ` +
          breakingUpdates.map(formatExtensionUpdate).join(', ')
      );
    }
  }
  if (projectUpdates.length === 0) {
    console.info('✅ No extension to update.');
  }
  if (args['list'] || projectUpdates.length === 0) return;

  if (!args['gdevelop-root-path']) {
    console.error('❌ Pass --gdevelop-root-path, a GDevelop repository.');
    process.exit(1);
  }
  const { gd, errors } = await loadGDevelopCoreAndExtensions({
    gdevelopRootPath: path.resolve(args['gdevelop-root-path']),
  });
  if (!gd) {
    console.error('❌ Unable to load GDevelop core:', errors);
    process.exit(1);
  }

  /** @type {ProjectUpdate[]} */
  const doneProjectUpdates = [];
  /** @type {string[]} */
  const failedProjectFiles = [];
  for (const projectUpdate of projectUpdates) {
    const projectPath = path.join(repositoryPath, projectUpdate.projectFile);
    try {
      const newProjectText = updateExtensionsInProjectText(
        gd,
        fs.readFileSync(projectPath, 'utf8'),
        projectUpdate.extensionUpdates.map(({ name }) =>
          availableExtensions.get(name)
        )
      );
      fs.writeFileSync(projectPath, newProjectText);
      doneProjectUpdates.push(projectUpdate);
    } catch (error) {
      console.error(`❌ ${projectUpdate.projectFile}: ${error}`);
      failedProjectFiles.push(projectUpdate.projectFile);
    }
  }
  console.info(
    `✅ Updated ${doneProjectUpdates.length} project file(s).` +
      (failedProjectFiles.length > 0
        ? ` ❌ ${failedProjectFiles.length} failed.`
        : '')
  );

  if (args['changed-projects-file']) {
    fs.writeFileSync(
      args['changed-projects-file'],
      doneProjectUpdates.map(({ projectFile }) => projectFile).join('\n') + '\n'
    );
  }
  if (args['summary-file']) {
    fs.writeFileSync(
      args['summary-file'],
      makeSummary(
        doneProjectUpdates,
        breakingProjectUpdates,
        failedProjectFiles
      )
    );
  }
})();
