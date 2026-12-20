// @ts-check

// The versions end with "-0" so that the mobile app, versioned like
// "5.6.288-mobile", is accepted: semver orders "5.6.288-mobile" before
// "5.6.288", so ">=5.6.288" would reject it.

/**
 * The actions and conditions that need a GDevelop more recent than the one
 * needed by the extensions used by an example.
 * @type {Object.<string, string>}
 */
const gdevelopVersionsByInstructionType = {
  // The "Body type" action of the 3D physics.
  'Physics3D::Physics3DBehavior::SetBodyType': '>=5.6.285-0',
  // The conditions comparing objects in 3D.
  Distance3D: '>=5.6.286-0',
  IsTurnedTowardObject3D: '>=5.6.286-0',
  // The tint of the 3D models, and the conditions comparing the tint of the 3D
  // models and boxes.
  'Scene3D::Model3DObject::SetTint': '>=5.6.290-0',
  'Scene3D::Model3DObject::Tint': '>=5.6.290-0',
  'Scene3D::Cube3DObject::Tint': '>=5.6.290-0',
};

/**
 * The expressions, written in the parameters of the actions and conditions,
 * that need a GDevelop more recent than the one needed by the extensions used
 * by an example.
 * @type {Array<{expressionPattern: RegExp, gdevelopVersion: string}>}
 */
const gdevelopVersionsByExpression = [
  {
    // The conversions of a custom object to and from the space containing it,
    // used by the events of the custom object.
    expressionPattern:
      /\bObject\.(?:To|From)Parent(?:X|Y|Z|Angle|DirectionX|DirectionY|DirectionZ)\(/,
    gdevelopVersion: '>=5.6.286-0',
  },
  {
    // The distances in 3D.
    expressionPattern:
      /::Distance3D\(|::DistanceToPosition3D\(|\bDistanceBetweenPositions3D\(/,
    gdevelopVersion: '>=5.6.286-0',
  },
  {
    // The tint of the 3D models and boxes.
    expressionPattern: /\.Tint\(\)/,
    gdevelopVersion: '>=5.6.290-0',
  },
];

// A 3D model with a tint in its properties: an older GDevelop shows it with
// its original colors, and removes the tint when the project is saved.
const tintedModel3DGDevelopVersion = '>=5.6.290-0';

/**
 * @param {*} value A part of a project, as read from its file.
 * @returns {boolean}
 */
const hasTintedModel3DObject = (value) => {
  if (Array.isArray(value)) return value.some(hasTintedModel3DObject);
  if (!value || typeof value !== 'object') return false;
  if (
    value.type === 'Scene3D::Model3DObject' &&
    value.content &&
    value.content.tint &&
    value.content.tint !== '255;255;255'
  ) {
    return true;
  }
  return Object.values(value).some(hasTintedModel3DObject);
};

/**
 * @param {*} value A part of a project, as read from its file.
 * @param {Set<string>} instructionTypes Filled with the types of the actions
 * and conditions found in it.
 * @param {Set<string>} instructionParameters Filled with the parameters of
 * these actions and conditions.
 */
const collectInstructions = (
  value,
  instructionTypes,
  instructionParameters
) => {
  if (Array.isArray(value)) {
    for (const item of value)
      collectInstructions(item, instructionTypes, instructionParameters);
    return;
  }
  if (!value || typeof value !== 'object') return;
  if (
    value.type &&
    typeof value.type.value === 'string' &&
    Array.isArray(value.parameters)
  ) {
    instructionTypes.add(value.type.value);
    for (const parameter of value.parameters) {
      if (typeof parameter === 'string') instructionParameters.add(parameter);
    }
  }
  for (const key in value)
    collectInstructions(value[key], instructionTypes, instructionParameters);
};

/**
 * @param {string} gdevelopVersion Like ">=5.6.285-0".
 * @returns {Array<number>}
 */
const getVersionNumbers = (gdevelopVersion) =>
  gdevelopVersion.replace('>=', '').replace(/-.*$/, '').split('.').map(Number);

/**
 * @param {string} gdevelopVersion Like ">=5.6.286-0".
 * @param {string} otherGDevelopVersion Like ">=5.6.285-0".
 * @returns {boolean}
 */
const isMoreRecentThan = (gdevelopVersion, otherGDevelopVersion) => {
  const versionNumbers = getVersionNumbers(gdevelopVersion);
  const otherVersionNumbers = getVersionNumbers(otherGDevelopVersion);
  for (let index = 0; index < versionNumbers.length; index++) {
    const difference =
      (versionNumbers[index] || 0) - (otherVersionNumbers[index] || 0);
    if (difference !== 0) return difference > 0;
  }
  return false;
};

/**
 * The versions of GDevelop able to open an example, like ">=5.5.220-0", or an
 * empty string for any version.
 * TODO: set to the GDevelop version used to author the example?
 * @param {*} projectObject The project, as read from its file.
 * @param {Array<string>} usedExtensionNames
 * @returns {string}
 */
const getExampleGDevelopVersion = (projectObject, usedExtensionNames) => {
  /** @type {Set<string>} */
  const instructionTypes = new Set();
  /** @type {Set<string>} */
  const instructionParameters = new Set();
  collectInstructions(projectObject, instructionTypes, instructionParameters);

  const neededGDevelopVersions = [
    ...Object.keys(gdevelopVersionsByInstructionType)
      .filter((instructionType) => instructionTypes.has(instructionType))
      .map(
        (instructionType) => gdevelopVersionsByInstructionType[instructionType]
      ),
    ...gdevelopVersionsByExpression
      .filter(({ expressionPattern }) =>
        [...instructionParameters].some((parameter) =>
          expressionPattern.test(parameter)
        )
      )
      .map(({ gdevelopVersion }) => gdevelopVersion),
    ...(usedExtensionNames.includes('Physics3D') ? ['>=5.5.220-0'] : []),
    ...(hasTintedModel3DObject(projectObject)
      ? [tintedModel3DGDevelopVersion]
      : []),
  ];
  return neededGDevelopVersions.reduce(
    (mostRecentGDevelopVersion, gdevelopVersion) =>
      !mostRecentGDevelopVersion ||
      isMoreRecentThan(gdevelopVersion, mostRecentGDevelopVersion)
        ? gdevelopVersion
        : mostRecentGDevelopVersion,
    ''
  );
};

module.exports = { getExampleGDevelopVersion };
