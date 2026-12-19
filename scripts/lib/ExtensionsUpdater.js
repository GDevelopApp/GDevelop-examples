// @ts-check
/**
 * Update the extensions embedded in an example game to newer versions, the
 * way the editor imports an extension, while rewriting in the project file
 * only the extensions that the import changed: the rest of the file stays
 * byte for byte the same.
 */
const { loadSerializedProject } = require('./LocalProjectOpener');

/** @typedef {import('../types').libGDevelop} libGDevelop */
/** @typedef {import('../types').gdProject} gdProject */

/**
 * @typedef {Object} ExtensionData
 * @property {string} name
 * @property {string} version
 * @property {Array<{ version: string, breaking?: string | string[] }>} [changelog]
 */

/**
 * @typedef {Object} ExtensionUpdate
 * @property {string} name
 * @property {string} fromVersion
 * @property {string} toVersion
 * @property {string[]} breakingChanges Like the editor, the changes marked as
 * breaking in the changelog of the versions after `fromVersion`.
 */

/**
 * Project files are written with `JSON.stringify(project, null, indentation)`
 * (2 spaces by the editor, 1 in some older examples): the list of extensions
 * is a top level key, and each extension starts and ends at exactly two
 * indentation levels.
 * @param {string} projectText
 */
const getProjectTextLayout = (projectText) => {
  const indentation = (projectText.match(/^{\n( +)"/) || ['', '  '])[1];
  return {
    indentation,
    extensionsListStart: `\n${indentation}"eventsFunctionsExtensions": [\n`,
    extensionStart: `${indentation}${indentation}{\n`,
    extensionEnd: `\n${indentation}${indentation}}`,
  };
};

/**
 * @param {string} version
 * @returns {number[] | null} Null for a version that is not only numbers
 * separated by dots.
 */
const parseVersion = (version) =>
  /^\d+(\.\d+)*$/.test(version) ? version.split('.').map(Number) : null;

/**
 * @param {string} version
 * @param {string} otherVersion
 * @returns {boolean | null} Null when one of the versions can't be compared.
 */
const isVersionNewer = (version, otherVersion) => {
  const parts = parseVersion(version);
  const otherParts = parseVersion(otherVersion);
  if (!parts || !otherParts) return null;
  for (
    let index = 0;
    index < Math.max(parts.length, otherParts.length);
    index++
  ) {
    const part = parts[index] || 0;
    const otherPart = otherParts[index] || 0;
    if (part !== otherPart) return part > otherPart;
  }
  return false;
};

/**
 * @param {Array<ExtensionData>} embeddedExtensions The extensions of a project.
 * @param {Map<string, ExtensionData>} availableExtensions By name.
 * @returns {{ extensionUpdates: ExtensionUpdate[], warnings: string[] }}
 */
const findExtensionUpdates = (embeddedExtensions, availableExtensions) => {
  /** @type {ExtensionUpdate[]} */
  const extensionUpdates = [];
  /** @type {string[]} */
  const warnings = [];
  for (const embeddedExtension of embeddedExtensions) {
    const availableExtension = availableExtensions.get(embeddedExtension.name);
    if (!availableExtension) continue;
    const isNewer = isVersionNewer(
      availableExtension.version,
      embeddedExtension.version
    );
    if (isNewer === null) {
      warnings.push(
        `${embeddedExtension.name}: versions "${embeddedExtension.version}" and "${availableExtension.version}" can't be compared.`
      );
    } else if (isNewer) {
      extensionUpdates.push({
        name: embeddedExtension.name,
        fromVersion: embeddedExtension.version,
        toVersion: availableExtension.version,
        breakingChanges: (availableExtension.changelog || [])
          .filter(
            ({ version, breaking }) =>
              breaking &&
              isVersionNewer(version, embeddedExtension.version) !== false
          )
          .map(
            ({ version, breaking }) =>
              `${version}: ${
                Array.isArray(breaking) ? breaking.join(' ') : breaking
              }`
          ),
      });
    }
  }
  return { extensionUpdates, warnings };
};

/**
 * @param {string} projectText
 * @returns {Map<string, { start: number, end: number }>} The position of
 * each extension in the project file, by name.
 */
const findExtensionPositions = (projectText) => {
  /** @type {Map<string, { start: number, end: number }>} */
  const extensionPositions = new Map();
  const { extensionsListStart, extensionStart, extensionEnd } =
    getProjectTextLayout(projectText);
  const listStart = projectText.indexOf(extensionsListStart);
  if (listStart === -1) return extensionPositions;
  let start = listStart + extensionsListStart.length;
  while (projectText.startsWith(extensionStart, start)) {
    // Strings can't contain a line break: the first line closing an object
    // at this indentation closes the extension.
    const end = projectText.indexOf(extensionEnd, start) + extensionEnd.length;
    const { name } = JSON.parse(projectText.slice(start, end));
    extensionPositions.set(name, { start, end });
    if (!projectText.startsWith(',\n', end)) break;
    start = end + ',\n'.length;
  }
  return extensionPositions;
};

/**
 * Replace some extensions in a project file, keeping the rest of its text.
 * @param {string} projectText
 * @param {Map<string, Object>} serializedExtensions The new content of the
 * extensions to replace, by name.
 * @returns {string}
 */
const replaceExtensionsInProjectText = (projectText, serializedExtensions) => {
  const extensionPositions = findExtensionPositions(projectText);
  const replacements = [...serializedExtensions.entries()]
    .map(([name, serializedExtension]) => {
      const position = extensionPositions.get(name);
      if (!position)
        throw new Error(`Extension ${name} not found in the project file.`);
      return { position, serializedExtension };
    })
    .sort((a, b) => b.position.start - a.position.start);

  const { indentation } = getProjectTextLayout(projectText);
  let newProjectText = projectText;
  for (const { position, serializedExtension } of replacements) {
    const extensionText = JSON.stringify(serializedExtension, null, indentation)
      .split('\n')
      .map((line) => indentation + indentation + line)
      .join('\n');
    newProjectText =
      newProjectText.slice(0, position.start) +
      extensionText +
      newProjectText.slice(position.end);
  }

  // The new text must be the project with only these extensions replaced.
  const expectedProject = JSON.parse(projectText);
  expectedProject.eventsFunctionsExtensions =
    expectedProject.eventsFunctionsExtensions.map(
      /** @param {ExtensionData} extension */
      (extension) => serializedExtensions.get(extension.name) || extension
    );
  if (
    JSON.stringify(JSON.parse(newProjectText)) !==
    JSON.stringify(expectedProject)
  ) {
    throw new Error(
      'The extensions could not be replaced in the project file.'
    );
  }
  return newProjectText;
};

/**
 * @param {libGDevelop} gd
 * @param {any} serializable
 * @returns {Object}
 */
const serializeToJSObject = (gd, serializable) => {
  const element = new gd.SerializerElement();
  serializable.serializeTo(element);
  const object = JSON.parse(gd.Serializer.toJSON(element));
  element.delete();
  return object;
};

/**
 * @param {libGDevelop} gd
 * @param {gdProject} project
 * @returns {Map<string, Object>}
 */
const serializeAllExtensions = (gd, project) => {
  /** @type {Map<string, Object>} */
  const serializedExtensions = new Map();
  for (
    let index = 0;
    index < project.getEventsFunctionsExtensionsCount();
    index++
  ) {
    const extension = project.getEventsFunctionsExtensionAt(index);
    serializedExtensions.set(
      extension.getName(),
      serializeToJSObject(gd, extension)
    );
  }
  return serializedExtensions;
};

/**
 * @param {libGDevelop} gd
 * @param {gdProject} project
 * @returns {string}
 */
const serializeProjectWithoutExtensions = (gd, project) => {
  /** @type {any} */
  const serializedProject = serializeToJSObject(gd, project);
  delete serializedProject.eventsFunctionsExtensions;
  return JSON.stringify(serializedProject);
};

/**
 * Like `complyVariantsToEventsBasedObjectOf` of the editor, run after an
 * extension is imported: the variants of the custom objects get what the new
 * version of their extension added to the default variant.
 * @param {libGDevelop} gd
 * @param {gdProject} project
 * @param {string[]} extensionNames
 */
const complyVariantsOfExtensions = (gd, project, extensionNames) => {
  /** @type {Set<string>} */
  const objectTypes = new Set();
  for (const extensionName of extensionNames) {
    const eventsBasedObjects = project
      .getEventsFunctionsExtension(extensionName)
      .getEventsBasedObjects();
    for (let index = 0; index < eventsBasedObjects.getCount(); index++) {
      const objectType = gd.PlatformExtension.getObjectFullType(
        extensionName,
        eventsBasedObjects.getAt(index).getName()
      );
      objectTypes.add(objectType);
      const childrenObjectTypes =
        gd.EventsBasedObjectVariantHelper.findAllChildrenCustomObjectType(
          project,
          project.getEventsBasedObject(objectType)
        );
      for (let i = 0; i < childrenObjectTypes.size(); i++) {
        objectTypes.add(childrenObjectTypes.at(i));
      }
    }
  }
  for (const objectType of objectTypes) {
    gd.EventsBasedObjectVariantHelper.complyVariantsToEventsBasedObject(
      project,
      project.getEventsBasedObject(objectType)
    );
  }
};

/**
 * Import new versions of extensions in a project, like the editor does.
 * @param {libGDevelop} gd
 * @param {string} projectText The content of the project file.
 * @param {Object[]} newExtensions The serialized new versions.
 * @returns {string} The content of the updated project file.
 */
const updateExtensionsInProjectText = (gd, projectText, newExtensions) => {
  const project = loadSerializedProject(gd, JSON.parse(projectText));
  try {
    const extensionsBefore = serializeAllExtensions(gd, project);
    const projectWithoutExtensionsBefore = serializeProjectWithoutExtensions(
      gd,
      project
    );

    const newExtensionsElement = gd.Serializer.fromJSObject(newExtensions);
    project.unserializeAndInsertExtensionsFrom(newExtensionsElement);
    newExtensionsElement.delete();
    complyVariantsOfExtensions(
      gd,
      project,
      newExtensions.map(
        (extension) => /** @type {ExtensionData} */ (extension).name
      )
    );

    if (
      serializeProjectWithoutExtensions(gd, project) !==
      projectWithoutExtensionsBefore
    ) {
      throw new Error(
        'Importing the extensions changed the project outside of its extensions.'
      );
    }
    /** @type {Map<string, Object>} */
    const changedExtensions = new Map();
    for (const [name, extension] of serializeAllExtensions(gd, project)) {
      if (
        JSON.stringify(extension) !== JSON.stringify(extensionsBefore.get(name))
      ) {
        changedExtensions.set(name, extension);
      }
    }
    return replaceExtensionsInProjectText(projectText, changedExtensions);
  } finally {
    project.delete();
  }
};

module.exports = {
  isVersionNewer,
  findExtensionUpdates,
  replaceExtensionsInProjectText,
  updateExtensionsInProjectText,
};
