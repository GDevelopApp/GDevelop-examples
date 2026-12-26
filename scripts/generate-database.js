// @ts-check
const shell = require('shelljs');
const path = require('path');
const fs = require('fs').promises;
const fsSync = require('fs');
const { constants } = require('fs');
const crypto = require('crypto');
const {
  readFileTree,
  filterIgnoredFolders,
  enhanceFileTreeWithMetadata,
  getAllFiles,
} = require('./lib/FileTreeParser');
const { loadGDevelopCoreAndExtensions } = require('./lib/GDevelopCoreLoader');
const allLicenses = require('./lib/licenses.json');
const args = require('minimist')(process.argv.slice(2));
const { loadSerializedProject } = require('./lib/LocalProjectOpener');
const {
  serializeToJSON,
  writeProjectJSONFile,
} = require('./lib/LocalProjectWriter');
const { getExampleGDevelopVersion } = require('./lib/ExampleGDevelopVersion');
const {
  loadThemeSlotsVocabulary,
  checkStarterThemeSlots,
} = require('./lib/ThemeSlots');
const {
  applyThemeToStarter,
  getThemedStarterFileName,
} = require('./lib/StarterThemer');
const { readPngBox } = require('./lib/PngBox');
const { readGlbSize } = require('./lib/GlbBox');
const { getSizeWarnings } = require('./lib/ThemeSizeCheck');
const { default: axios } = require('axios');

/** @typedef {import('./lib/FileTreeParser.js').DreeWithMetadata} DreeWithMetadata */
/** @typedef {import('./types').libGDevelop} libGDevelop */
/** @typedef {import('./types').gdProject} gdProject */
/** @typedef {import('./types').gdPlatformExtension} gdPlatformExtension */
/** @typedef {import('./types').Example} Example */
/** @typedef {import('./types').ExampleUsedExtension} ExampleUsedExtension */
/** @typedef {import('./types').ExampleEventsBasedExtension} ExampleEventsBasedExtension */
/** @typedef {import('./types').ExampleShortHeader} ExampleShortHeader */

if (!args['gdevelop-root-path']) {
  shell.echo(
    '❌ You must pass --gdevelop-root-path with the path to GDevelop repository with `npm install` ran in `newIDE/app`.'
  );
  shell.exit(1);
}

const sourceExamplesRootPath = path.join(__dirname, '../examples');
const distPath = path.join(__dirname, '../dist');
const examplesRootPath = path.join(distPath, 'examples');
const databaseRootPath = path.join(distPath, 'database');
const gdevelopRootPath = path.resolve(
  process.cwd(),
  args['gdevelop-root-path']
);

/** @param {string} fileOrFolderPath */
const normalizePathSeparators = (fileOrFolderPath) => {
  return fileOrFolderPath.replace(/\\/g, '/');
};

/**
 * Generate the URL used after deployment for a file in the examples folder.
 * @param {string} filePath
 */
const getResourceUrl = (filePath) => {
  const relativeFilePath = normalizePathSeparators(
    path.relative(examplesRootPath, filePath)
  );
  return `https://resources.gdevelop-app.com/examples/${relativeFilePath}`;
};

/**
 * @param {string} name
 */
const formatExampleName = (name) => {
  if (!name.length) return '';

  return name[0].toUpperCase() + name.substr(1).replace(/-/g, ' ');
};

/**
 * Generate a unique id for an example game.
 * @param {string} name
 * @param {string[]} tags
 */
const getExampleUniqueId = (name, tags) => {
  /**
   * @param {string} input
   */
  const computeSha256 = (input) => {
    return crypto.createHash('sha256').update(input).digest('hex');
  };

  const uniqueId = computeSha256(name + tags.join('-'));
  return uniqueId;
};

/**
 * Return only the files that are GDevelop example project files.
 * @param {Object.<string, DreeWithMetadata>} allFiles
 * @returns {DreeWithMetadata[]}
 */
const getAllExampleFiles = (allFiles) => {
  /** @param {DreeWithMetadata} fileWithMetadata */
  const isGame = (fileWithMetadata) => {
    if (fileWithMetadata.name === 'game.json') return true;

    if (fileWithMetadata.name.endsWith('.json')) {
      if (
        path.basename(path.dirname(fileWithMetadata.relativePath)) ===
        path.basename(fileWithMetadata.name, '.json')
      )
        return true;
    }

    return false;
  };

  return Object.values(allFiles).filter((fileWithMetadata) => {
    return isGame(fileWithMetadata);
  });
};

/**
 * Check that the resources in the project all have an existing file
 * in the project folder.
 * @param {gdProject} project
 * @param {string} projectFolderPath
 */
const checkProjectResourceFiles = async (project, projectFolderPath) => {
  /** @type {string[]} */
  const errors = [];

  const resourcesManager = project.getResourcesManager();
  const allResourceNames = resourcesManager.getAllResourceNames().toJSArray();
  await Promise.all(
    allResourceNames.map(
      /** @param {string} resourceName */
      async (resourceName) => {
        const resource = resourcesManager.getResource(resourceName);
        const resourceFile = resource.getFile();

        try {
          await fs.access(
            path.join(projectFolderPath, resourceFile),
            constants.R_OK
          );
        } catch (error) {
          errors.push(`${resourceFile} not found.`);
        }
      }
    )
  );

  return errors;
};

const sortedStarterSlugs = new Set([
  'platformer',
  '3d-car-coin-hunt',
  '3d-road-crosser',
  'multiplayer-platformer-arrow-fight',
  'top-down-rpg',
  '3d-platformer',
  'multiplayer-jump-game',
  'multiplayer-platformer-pickup',
  'spherez',
  'multiplayer-bounce-puzzle',
  '3d-tile-based-city-builder',
  'plinko',
  'parking-jam',
  '3d-lane-runner',
  'paddle-battle',
  'tappy-plane',
  '3d-shark-frenzy',
  'game-feel-demo',
  'conviction-of-gun-dude-desktop',
  'tower-defense-war',
  'duck-game',
  'ball-cup-boom',
  'particle-effects-demo',
  'space-shooter',
  'run-dino-run',
  'sokoban',
  'bounce-and-hook',
  '3d-racing-game',
  'simple-platformer',
  'absorbus',
  '3d-shooting-gallery',
  'downhill-bike-physics-demo',
  '3d-bomber-bunny',
  'space-asteroids',
  'pairs',
  'wave-defense-shooter',
  'smoothy',
  'isometric-game',
  'geometry-monster',
]);

const sortedStartingPointConfigs = [
  {
    slug: 'starting-platformer',
    pixelArtSlug: 'starting-platformer-pixel',
    title: 'Platformer Controls',
  },
  {
    slug: 'starting-top-down',
    pixelArtSlug: 'starting-top-down-pixel',
    title: 'Top-down Controls',
  },
  {
    slug: 'starting-physics',
    pixelArtSlug: 'starting-physics-pixel',
    title: 'Physics Controls',
  },
  { slug: 'starting-3D-platformer', title: '3D Platformer Controls' },
  { slug: 'starting-first-person', title: '3D First Person Controls' },
  { slug: 'starting-3d-driving', title: '3D Driving Controls' },
  {
    slug: 'starting-point-and-click',
    pixelArtSlug: 'starting-point-and-click-pixel',
    title: 'Point and Click Controls',
  },
];
const sortedStartingPointSlugs = new Set(
  sortedStartingPointConfigs.map(({ slug }) => slug)
);
// Starting points that only set up the controls, without any game rules.
const basicControlsStartingPointSlugs = new Set([
  'starting-3d-driving',
  'starting-3d-flight-sim',
  'starting-3D-platformer',
  'starting-card-game',
  'starting-first-person',
  'starting-physics',
  'starting-physics-pixel',
  'starting-platformer',
  'starting-platformer-pixel',
  'starting-point-and-click',
  'starting-point-and-click-pixel',
  'starting-top-down',
  'starting-top-down-pixel',
]);
// The choices of the "Complexity" filter of the editor, in their order. An
// example is given a complexity by the tag in its TAGS.md file.
const complexities = [
  { id: 'starter', label: 'Starters', tag: 'starter' },
  {
    id: 'expanded-starter',
    label: 'Expanded starters',
    tag: 'expanded-starter',
  },
  { id: 'full-game', label: 'Full games', tag: 'game' },
  { id: 'technical-demo', label: 'Technical demos', tag: 'technical-demo' },
];

const sortedStartingPointPixelArtSlugs = new Set(
  sortedStartingPointConfigs
    .filter(({ pixelArtSlug }) => !!pixelArtSlug)
    .map(({ pixelArtSlug }) => pixelArtSlug)
);

/**
 *
 * @param {ExampleShortHeader} exampleShortHeader
 * @returns {ExampleShortHeader}
 */
const adaptAndAddLinkedExampleShortHeaders = (exampleShortHeader) => {
  if (sortedStartingPointPixelArtSlugs.has(exampleShortHeader.slug)) {
    const config = sortedStartingPointConfigs.find(
      (config) => config.pixelArtSlug === exampleShortHeader.slug
    );
    if (!config) return exampleShortHeader;
    return {
      ...exampleShortHeader,
      name: `${config.title} (Pixel Art)`,
      linkedExampleShortHeaders: [
        {
          slug: config.slug,
          relation: 'non-pixel-art-version',
        },
      ],
    };
  }

  if (sortedStartingPointSlugs.has(exampleShortHeader.slug)) {
    const config = sortedStartingPointConfigs.find(
      (config) => config.slug === exampleShortHeader.slug
    );
    if (!config) return exampleShortHeader;

    return {
      ...exampleShortHeader,
      // Update title for a friendly one.
      name: config.title,
      linkedExampleShortHeaders: config.pixelArtSlug
        ? [
            {
              slug: config.pixelArtSlug,
              relation: 'pixel-art-version',
            },
          ]
        : [],
    };
  }

  return exampleShortHeader;
};

/**
 * Computes a list of static tags to add to the example based on its slug.
 * @param {string} exampleSlug
 * @returns {string[]}
 */
const getStaticTags = (exampleSlug) => {
  const staticTags = [];
  if (sortedStarterSlugs.has(exampleSlug)) staticTags.push('Starter');

  if (sortedStartingPointSlugs.has(exampleSlug))
    staticTags.push('Starting point');

  if (basicControlsStartingPointSlugs.has(exampleSlug))
    staticTags.push('Basic controls');

  return staticTags;
};

/**
 * @param {string} gameFolderPath
 * @param {Object.<string, DreeWithMetadata>} allFiles
 * @returns {string[]}
 */
const getPreviewImageUrls = (gameFolderPath, allFiles) => {
  const imageUrls = [];
  for (const imageName of ['thumbnail.png', 'preview.png', 'square-icon.png']) {
    const imagePath = normalizePathSeparators(
      path.join(gameFolderPath, imageName)
    );
    const hasImage = !!allFiles[imagePath];
    if (hasImage) imageUrls.push(getResourceUrl(imagePath));
  }
  return imageUrls;
};

/**
 * @param {string} gameFolderPath
 * @param {Object.<string, DreeWithMetadata>} allFiles
 * @returns
 */
const getQuickCustomizationImageUrl = (gameFolderPath, allFiles) => {
  const imagePath = normalizePathSeparators(
    path.join(gameFolderPath, 'thumbnail-quick-customization.png')
  );
  const hasImage = !!allFiles[imagePath];
  return hasImage ? getResourceUrl(imagePath) : undefined;
};

/**
 * Extract example name and descriptions from README content
 * @param {string} readmeFileContent
 * @param {string} slug
 * @returns {{exampleName: string, shortDescription: string, description: string}}
 */
const extractExampleNameAndDescriptions = (readmeFileContent, slug) => {
  const cleanedContent = readmeFileContent.replace(/\r\n/g, '\n').trim();

  // Extract example name from README header or format from slug
  let exampleName;
  let contentAfterHeader = cleanedContent;

  // Check if README starts with a markdown header
  const headerMatch = cleanedContent.match(/^#\s+(.+)$/m);
  if (headerMatch && cleanedContent.indexOf(headerMatch[0]) === 0) {
    // Use the header text as the example name
    exampleName = headerMatch[1].trim();
    // Remove the header and any immediately following empty lines from content
    contentAfterHeader = cleanedContent
      .substring(headerMatch[0].length)
      .replace(/^\n+/, '');
  } else {
    // Use formatted slug as before
    exampleName = formatExampleName(slug);
  }

  // Split content into short description and description
  const contentParagraphs = contentAfterHeader.split('\n\n');
  const shortDescription = contentParagraphs[0]
    ? contentParagraphs[0].trim()
    : '';
  const description =
    contentParagraphs.length > 1
      ? contentParagraphs.slice(1).join('\n\n').trim()
      : '';

  return { exampleName, shortDescription, description };
};

/**
 * Extract the information about the example games from the examples folder.
 * @param {libGDevelop} gd
 * @param {Record<string, gdPlatformExtension>} platformExtensionsMap
 * @param {Object.<string, DreeWithMetadata>} allFiles
 * @param {DreeWithMetadata[]} allExampleFiles
 * @returns {Promise<{allExamples: Example[], allExampleTags: Set<string>, errors: Error[]}>}
 */
const extractExamples = async (
  gd,
  platformExtensionsMap,
  allFiles,
  allExampleFiles
) => {
  /** @type {Error[]} */
  const errors = [];

  /** @type {Set<string>} */
  const allExampleTags = new Set();

  /** @type {Array<Example | null>} */
  const allExamplesOrNulls = await Promise.all(
    allExampleFiles.map(
      /** @param {DreeWithMetadata} fileWithMetadata */
      async (fileWithMetadata) => {
        // Analyze the project
        const projectObject = fileWithMetadata.parsedContent;
        if (!projectObject) {
          errors.push(
            new Error(
              `Expected valid JSON content in ${fileWithMetadata.path}.`
            )
          );
          return null;
        }

        const project = loadSerializedProject(gd, projectObject);

        /** @type {number} */
        const instructionsCount =
          gd.InstructionsCountEvaluator.scanProject(project);
        /** @type {string} */
        const codeSizeLevel =
          instructionsCount < 20
            ? 'tiny'
            : instructionsCount < 100
            ? 'small'
            : instructionsCount < 200
            ? 'medium'
            : instructionsCount < 500
            ? 'big'
            : 'huge';
        /** @type {ExampleUsedExtension[]} */
        const usedExtensions =
          gd.ExampleExtensionUsagesFinder.getUsedExtensions(project)
            .toNewVectorString()
            .toJSArray()
            .map(
              /** @param {string} name */
              (name) => {
                const platformExtension = platformExtensionsMap[name];
                if (!platformExtension) {
                  return { name, fullName: '', helpPath: '', iconUrl: '' };
                }

                /** @type {ExampleUsedExtension} */
                const usedExtension = {
                  name,
                  fullName: platformExtension.getFullName(),
                  helpPath: platformExtension.getHelpPath(),
                  iconUrl: platformExtension.getIconUrl(),
                  category: platformExtension.getCategory(),
                };
                return usedExtension;
              }
            );
        /** @type {ExampleEventsBasedExtension[]} */
        const eventsBasedExtensions = [];
        for (let i = 0; i < project.getEventsFunctionsExtensionsCount(); ++i) {
          const extension = project.getEventsFunctionsExtensionAt(i);
          eventsBasedExtensions.push({
            name: extension.getName(),
            fullName: extension.getFullName(),
            helpPath: extension.getHelpPath(),
            category: extension.getCategory(),
            previewIconUrl: extension.getPreviewIconUrl(),
            authorIds: extension.getAuthorIds().toJSArray(),
          });
        }

        // Extract example informations
        const slug = path.basename(fileWithMetadata.name, '.json');
        const gameFolderPath = path.dirname(fileWithMetadata.path);
        const readmePath = normalizePathSeparators(
          path.join(gameFolderPath, 'README.md')
        );
        const readmeFileWithMetadata = allFiles[readmePath];
        if (!readmeFileWithMetadata) {
          errors.push(new Error(`Expected a game README at ${readmePath}.`));
          return null;
        }
        if (!readmeFileWithMetadata.parsedContent) {
          errors.push(
            new Error(
              `Expected a game README that is not empty at ${readmePath}.`
            )
          );
          return null;
        }
        const readmeFileContent = readmeFileWithMetadata.parsedContent;

        const { exampleName, shortDescription, description } =
          extractExampleNameAndDescriptions(readmeFileContent, slug);

        const tags = [
          ...fileWithMetadata.tags,
          ...getStaticTags(slug),
          ...usedExtensions.map(({ fullName }) => fullName),
          ...eventsBasedExtensions.map(({ fullName }) => fullName),
        ].filter((tag) => tag.length > 0);
        tags.forEach((tag) => allExampleTags.add(tag));
        const difficultyLevel = tags.includes('simple')
          ? 'simple'
          : tags.includes('advanced')
          ? 'advanced'
          : tags.includes('expert')
          ? 'expert'
          : undefined;

        const exampleComplexities = complexities.filter(({ tag }) =>
          fileWithMetadata.tags.includes(tag)
        );
        if (exampleComplexities.length > 1) {
          errors.push(
            new Error(
              `${gameFolderPath} has more than one complexity tag in its TAGS.md file (${exampleComplexities
                .map(({ tag }) => tag)
                .join(', ')}).`
            )
          );
          return null;
        }
        if (slug.startsWith('starting-') && exampleComplexities.length === 0) {
          errors.push(
            new Error(
              `${gameFolderPath} is a starter: its TAGS.md file must contain one of these tags: ${complexities
                .map(({ tag }) => tag)
                .join(', ')}.`
            )
          );
          return null;
        }
        const complexity = exampleComplexities[0]
          ? exampleComplexities[0].id
          : undefined;

        const authorIds = project.getAuthorIds().toJSArray();

        const resourceErrors = await checkProjectResourceFiles(
          project,
          gameFolderPath
        );
        if (resourceErrors.length > 0) {
          errors.push(
            new Error(
              `Resource errors in ${gameFolderPath}:\n\n${resourceErrors.join(
                '\n\n'
              )}`
            )
          );
          return null;
        }

        /** @type {Example} */
        const example = {
          id: getExampleUniqueId(fileWithMetadata.name, fileWithMetadata.tags),
          slug,
          name: exampleName,
          shortDescription,
          description,
          authorIds,
          tags,
          codeSizeLevel,
          difficultyLevel,
          complexity,
          usedExtensions,
          eventsBasedExtensions,
          previewImageUrls: getPreviewImageUrls(gameFolderPath, allFiles),
          quickCustomizationImageUrl: getQuickCustomizationImageUrl(
            gameFolderPath,
            allFiles
          ),
          license: fileWithMetadata.license,
          projectFileUrl: getResourceUrl(fileWithMetadata.path),
          gdevelopVersion: getExampleGDevelopVersion(
            JSON.parse(serializeToJSON(gd, project)),
            usedExtensions.map(
              (exampleUsedExtension) => exampleUsedExtension.name
            )
          ),
        };

        return example;
      }
    )
  );

  return {
    // @ts-ignore
    allExamples: allExamplesOrNulls.filter(Boolean),
    allExampleTags,
    errors,
  };
};

/**
 * @param {ExampleShortHeader} example1
 * @param {ExampleShortHeader} example2
 * @returns {number}
 */
const examplePreviewImageSortingFunction = (example1, example2) => {
  const difference =
    (example2.previewImageUrls.length ? 1 : 0) -
    (example1.previewImageUrls.length ? 1 : 0);
  return difference;
};

/**
 * Update the example game files to use resources on resources.gdevelop-app.com
 * @param {libGDevelop} gd
 * @param {DreeWithMetadata[]} allExampleFiles
 * @returns {Promise<{errors: Error[]}>}
 */
const updateExampleFiles = async (gd, allExampleFiles) => {
  /** @type {Error[]} */
  const errors = [];

  await Promise.all(
    allExampleFiles.map(async (fileWithMetadata) => {
      const projectObject = fileWithMetadata.parsedContent;
      if (!projectObject) {
        errors.push(
          new Error(`Expected valid JSON content in ${fileWithMetadata.path}.`)
        );
        return;
      }

      const project = loadSerializedProject(gd, projectObject);

      try {
        await writeProjectJSONFile(gd, project, fileWithMetadata.path);
      } catch (error) {
        errors.push(
          new Error(
            `Error while writing the updated project file at ${fileWithMetadata.path}: ` +
              error
          )
        );
      }
    })
  );

  return { errors };
};

/**
 * Generate the "short headers" for the examples, with starters
 * listed first and in the order specified by `sortedStarterSlugs` or `sortedStartingPointSlugs`.
 * @param {Example[]} allExamples
 * @return {ExampleShortHeader[]}
 */
const generateSortedShortHeaders = (allExamples) => {
  const starters = [];
  const startingPoints = [];
  const examplesWithGameTag = [];
  const examplesWithNeitherStarterNorGameTags = [];
  for (const example of allExamples) {
    if (sortedStarterSlugs.has(example.slug)) {
      starters.push(example);
    } else if (sortedStartingPointSlugs.has(example.slug)) {
      startingPoints.push(example);
    } else if (example.tags.includes('game')) {
      examplesWithGameTag.push(example);
    } else {
      examplesWithNeitherStarterNorGameTags.push(example);
    }
  }
  const sortedStarterSlugsArray = [...sortedStarterSlugs];
  const sortedStarters = [...starters].sort((example1, example2) => {
    return (
      sortedStarterSlugsArray.indexOf(example1.slug) -
      sortedStarterSlugsArray.indexOf(example2.slug)
    );
  });

  const sortedStartingPointSlugsArray = [...sortedStartingPointSlugs];
  const sortedStartingPoints = [...startingPoints].sort(
    (example1, example2) => {
      return (
        sortedStartingPointSlugsArray.indexOf(example1.slug) -
        sortedStartingPointSlugsArray.indexOf(example2.slug)
      );
    }
  );

  examplesWithNeitherStarterNorGameTags.sort(
    examplePreviewImageSortingFunction
  );

  return [
    ...sortedStarters,
    ...examplesWithGameTag,
    ...sortedStartingPoints,
    ...examplesWithNeitherStarterNorGameTags,
  ]
    .map((example) => ({
      id: example.id,
      name: example.name,
      slug: example.slug,
      shortDescription: example.shortDescription,
      description: example.description,
      license: example.license,
      previewImageUrls: example.previewImageUrls,
      quickCustomizationImageUrl: example.quickCustomizationImageUrl,
      authorIds: example.authorIds,
      tags: example.tags,
      difficultyLevel: example.difficultyLevel,
      complexity: example.complexity,
      gdevelopVersion: example.gdevelopVersion,
      codeSizeLevel: example.codeSizeLevel,
    }))
    .map(adaptAndAddLinkedExampleShortHeaders);
};

/**
 *
 * @param {libGDevelop} gd
 * @returns {Record<string, gdPlatformExtension>}
 */
const createPlatformExtensionsMap = (gd) => {
  /** @type {Record<string, gdPlatformExtension>} */
  const platformExtensionsMap = {};
  const allPlatformExtensions = gd.JsPlatform.get().getAllPlatformExtensions();
  for (let i = 0; i < allPlatformExtensions.size(); ++i) {
    const platformExtension = allPlatformExtensions.at(i);
    platformExtensionsMap[platformExtension.getName()] = platformExtension;
  }

  return platformExtensionsMap;
};

// With `--staging`, the build is meant for the staging deployment (made from
// any branch but `main`): it uses the themes of the staging assets, so a theme
// and the starters re-skinned with it can be tried before anything is merged.
const staging = args['staging'] !== undefined;
const publicBaseUrl = staging
  ? 'https://resources.gdevelop-app.com/staging'
  : 'https://resources.gdevelop-app.com';

// The themes are built and published by the assets repository.
const THEMES_BASE_URL = `${publicBaseUrl}/assets-database/themes`;

/**
 * The published themes. No theme published yet is a valid answer (the file is
 * then missing); any other failure aborts the build, as publishing an empty
 * list would silently turn the themes off.
 * @returns {Promise<Array<import('./lib/StarterThemer.js').Theme>>}
 */
const fetchThemes = async () => {
  /** @type {Array<{id: string}>} */
  let themeShortHeaders = [];
  try {
    themeShortHeaders = (await axios.get(`${THEMES_BASE_URL}/themes.json`))
      .data;
  } catch (error) {
    const status = error.response && error.response.status;
    if (status === 403 || status === 404) {
      console.info('ℹ️ No theme is published yet: no themed starter to build.');
      return [];
    }
    throw error;
  }

  return Promise.all(
    themeShortHeaders.map(
      async ({ id }) => (await axios.get(`${THEMES_BASE_URL}/${id}.json`)).data
    )
  );
};

/**
 * Write, next to each 3D starter, a copy of it re-skinned with each theme
 * (`<slug>.theme-<id>.json`). They sit in the starter's folder so the resources
 * it refers to by a relative path still resolve, and are not examples of their
 * own: only `themedStarters.json` lists them.
 *
 * A theme model drawn at a size far from the placeholder it replaces is
 * reported (not an error: the theme or the starter is to fix).
 * @param {import('./lib/ThemeSlots').ThemeSlotsVocabulary} themeSlotsVocabulary
 * @param {Object.<string, any>} themeSlotsByStarterSlug
 * @param {Object.<string, string>} starterFilePathBySlug
 * @returns {Promise<Array<{id: string, name: string, description: string, starters: Object.<string, string>}>>}
 */
const generateThemedStarters = async (
  themeSlotsVocabulary,
  themeSlotsByStarterSlug,
  starterFilePathBySlug
) => {
  const themes = await fetchThemes();
  const themedStarters = [];
  /** @type {Object.<string, import('./lib/ThemeSlots').ModelFit>} */
  const modelFitBySlot = {};
  /** @type {Object.<string, number>} */
  const modelScaleBySlot = {};
  themeSlotsVocabulary.slots.forEach((slot) => {
    if (slot.fit) modelFitBySlot[slot.id] = slot.fit;
    if (slot.scale) modelScaleBySlot[slot.id] = slot.scale;
  });
  /** @type {Map<string, import('./lib/GlbBox').GlbSize | null>} */
  const starterModelSizeByPath = new Map();
  /** @param {string} filePath */
  const readStarterModelSize = (filePath) => {
    if (!starterModelSizeByPath.has(filePath)) {
      let size = null;
      try {
        size = readGlbSize(fsSync.readFileSync(filePath));
      } catch (error) {}
      starterModelSizeByPath.set(filePath, size);
    }
    return starterModelSizeByPath.get(filePath) || null;
  };
  // `<starter>: <object> (<slot>)` -> `<theme> (<warning>)`, so that a
  // placeholder or a slot to fix shows on one line.
  /** @type {Map<string, Array<string>>} */
  const sizeWarningsByObject = new Map();
  /** @type {Map<string, number>} */
  const modelsSizedByVolumeCountByTheme = new Map();

  for (const theme of themes) {
    // Starter slug -> URL of its copy re-skinned with the theme.
    /** @type {Object.<string, string>} */
    const starters = {};
    for (const slug of Object.keys(themeSlotsByStarterSlug)) {
      const starterFilePath = starterFilePathBySlug[slug];
      const projectObject = JSON.parse(
        await fs.readFile(starterFilePath, 'utf8')
      );
      const starterThemeSlots = themeSlotsByStarterSlug[slug];
      const starterFolderPath = path.dirname(starterFilePath);
      const {
        changedObjectsCount,
        changedResourcesCount,
        missingSlots,
        sizedModels,
      } = applyThemeToStarter(projectObject, starterThemeSlots, theme, {
        modelFitBySlot,
        modelScaleBySlot,
        getStarterModelSize: (resourceFile) =>
          readStarterModelSize(
            path.join(starterFolderPath, normalizePathSeparators(resourceFile))
          ),
        getStarterImageBox: (resourceFile) => {
          try {
            return readPngBox(
              fsSync.readFileSync(
                path.join(
                  starterFolderPath,
                  normalizePathSeparators(resourceFile)
                )
              )
            );
          } catch (error) {
            return null;
          }
        },
      });
      if (!changedObjectsCount && !changedResourcesCount) continue;
      // A 2D starter with only part of its art themed looks broken.
      if (starterThemeSlots.requireAllSlots && missingSlots.length) continue;

      sizedModels.forEach((sizedModel) => {
        if (!sizedModel.fit) {
          modelsSizedByVolumeCountByTheme.set(
            theme.id,
            (modelsSizedByVolumeCountByTheme.get(theme.id) || 0) + 1
          );
          return;
        }
        const warnings = getSizeWarnings(sizedModel);
        if (!warnings.length) return;
        const objectKey = `${slug}: ${sizedModel.objectPath} (${sizedModel.slotId}, sized by ${sizedModel.fit})`;
        sizeWarningsByObject.set(objectKey, [
          ...(sizeWarningsByObject.get(objectKey) || []),
          `${theme.id} (${warnings.join(', ')})`,
        ]);
      });

      const themedStarterFilePath = path.join(
        path.dirname(starterFilePath),
        getThemedStarterFileName(slug, theme.id)
      );
      await fs.writeFile(themedStarterFilePath, JSON.stringify(projectObject));
      starters[slug] = `${publicBaseUrl}/examples/${normalizePathSeparators(
        path.relative(examplesRootPath, themedStarterFilePath)
      )}`;
    }
    console.info(
      `ℹ️ Theme "${theme.id}": ${
        Object.keys(starters).length
      } themed starters written.`
    );
    themedStarters.push({
      id: theme.id,
      name: theme.name,
      description: theme.description,
      starters,
    });
  }
  modelsSizedByVolumeCountByTheme.forEach((count, themeId) =>
    console.warn(
      `⚠️ Theme "${themeId}": ${count} models sized by the volume of their placeholder, for lack of their real dimensions in the theme.`
    )
  );
  sizeWarningsByObject.forEach((themeWarnings, objectKey) =>
    console.warn(
      `⚠️ ${objectKey} is drawn at a size far from its placeholder with ${
        themeWarnings.length
      } themes: ${themeWarnings.join(', ')}.`
    )
  );

  return themedStarters;
};

/**
 * Discover all examples and extract information from them.
 */
(async () => {
  shell.mkdir('-p', distPath);
  shell.rm('-rf', examplesRootPath);
  shell.cp('-r', sourceExamplesRootPath, examplesRootPath);

  const loadedGDevelop = await loadGDevelopCoreAndExtensions({
    gdevelopRootPath,
  });
  const { gd } = loadedGDevelop;
  if (!gd || loadedGDevelop.errors.length) {
    console.error(
      'Unable to load GDevelop core and the extensions:',
      loadedGDevelop.errors
    );
    shell.exit(1);
  }
  console.info(
    'Loaded GDevelop and extensions',
    loadedGDevelop.extensionLoadingResults
  );

  const fileTree = await readFileTree(examplesRootPath);
  const filteredFileTree = filterIgnoredFolders(fileTree);
  if (!filteredFileTree)
    throw new Error('Expected filteredFileTree not to be null');

  const enhancedTree = await enhanceFileTreeWithMetadata(filteredFileTree, {
    allLicenses,
    allAuthors: [],
    authors: [],
    license: 'MIT', // Unless state otherwise, games are MIT licensed.
    tags: [],
  });
  const { fileTreeWithMetadata } = enhancedTree;
  if (enhancedTree.errors.length) {
    console.error(
      'There were errors while parsing example files:',
      enhancedTree.errors
    );
    console.info('Aborting because of these errors.');
    shell.exit(1);
  }

  const allFiles = getAllFiles(fileTreeWithMetadata);
  const allExampleFiles = getAllExampleFiles(allFiles);
  const platformExtensionsMap = createPlatformExtensionsMap(gd);

  const { allExamples, allExampleTags, errors } = await extractExamples(
    gd,
    platformExtensionsMap,
    allFiles,
    allExampleFiles
  );
  if (errors.length) {
    console.error('There were errors while extracting example files:', errors);
    console.info('Aborting because of these errors.');
    shell.exit(1);
  }

  const updatedExampleFiles = await updateExampleFiles(gd, allExampleFiles);
  if (updatedExampleFiles.errors.length) {
    console.error('There were errors while updating example files:', errors);
    console.info('Aborting because of these errors.');
    shell.exit(1);
  }

  // Which objects of each 3D starter a theme re-skins. Checked against the
  // starter itself so an unmapped object can never ship, then published in
  // one file for the editor.
  const themeSlotsVocabulary = await loadThemeSlotsVocabulary();
  /** @type {Object.<string, any>} */
  const themeSlotsByStarterSlug = {};
  /** @type {Object.<string, string>} */
  const starterFilePathBySlug = {};
  /** @type {Error[]} */
  const themeSlotsErrors = [];
  for (const fileWithMetadata of allExampleFiles) {
    const slug = path.basename(path.dirname(fileWithMetadata.path));
    if (!slug.startsWith('starting-') || !fileWithMetadata.parsedContent) {
      continue;
    }
    const themeSlotsPath = path.join(
      path.dirname(fileWithMetadata.path),
      'theme-slots.json'
    );
    const starterThemeSlots = fsSync.existsSync(themeSlotsPath)
      ? JSON.parse(await fs.readFile(themeSlotsPath, 'utf8'))
      : null;
    themeSlotsErrors.push(
      ...checkStarterThemeSlots(
        themeSlotsVocabulary,
        slug,
        fileWithMetadata.parsedContent,
        starterThemeSlots
      )
    );
    if (starterThemeSlots) {
      themeSlotsByStarterSlug[slug] = starterThemeSlots;
      starterFilePathBySlug[slug] = fileWithMetadata.path;
    }
  }
  if (themeSlotsErrors.length) {
    console.error(
      'There were errors while checking the starter theme slots:',
      themeSlotsErrors
    );
    console.info('Aborting because of these errors.');
    shell.exit(1);
  }

  const themedStarters = await generateThemedStarters(
    themeSlotsVocabulary,
    themeSlotsByStarterSlug,
    starterFilePathBySlug
  );

  try {
    shell.mkdir('-p', databaseRootPath);
    shell.mkdir('-p', path.join(databaseRootPath, 'examples'));

    await Promise.all(
      allExamples.map((example) =>
        fs.writeFile(
          path.join(databaseRootPath, 'examples', example.id + '.json'),
          JSON.stringify(example)
        )
      )
    );

    const exampleShortHeaders = generateSortedShortHeaders(allExamples);
    await fs.writeFile(
      path.join(databaseRootPath, 'exampleShortHeaders.json'),
      JSON.stringify(exampleShortHeaders)
    );

    await fs.writeFile(
      path.join(databaseRootPath, 'themedStarters.json'),
      JSON.stringify({ version: 1, themes: themedStarters })
    );

    await fs.writeFile(
      path.join(databaseRootPath, 'themeSlots.json'),
      JSON.stringify({
        version: themeSlotsVocabulary.version,
        slots: themeSlotsVocabulary.slots,
        starters: themeSlotsByStarterSlug,
      })
    );

    await fs.writeFile(
      path.join(databaseRootPath, 'filters.json'),
      JSON.stringify(
        {
          allTags: [],
          tagsTree: [],
          complexities: complexities.map(({ id, label }) => ({ id, label })),
          defaultTags: Object.values(platformExtensionsMap)
            .map((platformExtension) => platformExtension.getFullName())
            // Ensure we only show by default tags that actually have examples for them.
            .filter((tag) => allExampleTags.has(tag))
            .sort((a, b) => a.localeCompare(b)),
        },
        (key, value) => {
          if (value instanceof Set) {
            return [...value.keys()];
          }

          return value;
        }
      )
    );
  } catch (error) {
    console.error('Error while writing the database files:', error);
    shell.exit(1);
  }
})();
