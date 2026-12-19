// @ts-check
const {
  findExtensionUpdates,
  replaceExtensionsInProjectText,
} = require('../ExtensionsUpdater');

/**
 * @param {string} name
 * @param {string} version
 * @returns {{ name: string, version: string, eventsFunctions: Array<{ name: string }> }}
 */
const createFakeExtension = (name, version) => ({
  name,
  version,
  eventsFunctions: [{ name: `${name}Function` }],
});

/**
 * Written like the editor writes a project file.
 * @param {Array<Object>} extensions
 * @param {number} [indentation]
 * @returns {string}
 */
const createFakeProjectText = (extensions, indentation = 2) =>
  JSON.stringify(
    {
      firstLayout: 'Scene',
      eventsFunctionsExtensions: extensions,
      layouts: [],
    },
    null,
    indentation
  ) + '\n';

describe('findExtensionUpdates', () => {
  it('finds the extensions with a newer version available', () => {
    const { extensionUpdates, warnings } = findExtensionUpdates(
      [
        createFakeExtension('Outdated', '1.9.0'),
        createFakeExtension('UpToDate', '2.0.0'),
        createFakeExtension('NewerThanAvailable', '3.1.0'),
        createFakeExtension('NotInTheStore', '1.0.0'),
      ],
      new Map([
        ['Outdated', createFakeExtension('Outdated', '1.10.0')],
        ['UpToDate', createFakeExtension('UpToDate', '2.0.0')],
        [
          'NewerThanAvailable',
          createFakeExtension('NewerThanAvailable', '3.0.0'),
        ],
      ])
    );

    expect(extensionUpdates).toEqual([
      {
        name: 'Outdated',
        fromVersion: '1.9.0',
        toVersion: '1.10.0',
        breakingChanges: [],
      },
    ]);
    expect(warnings).toEqual([]);
  });

  it('gives the breaking changes made after the embedded version', () => {
    const { extensionUpdates } = findExtensionUpdates(
      [createFakeExtension('Changed', '1.1.0')],
      new Map([
        [
          'Changed',
          {
            ...createFakeExtension('Changed', '3.0.0'),
            changelog: [
              { version: '1.0.0', breaking: 'Already in the project.' },
              { version: '2.0.0', breaking: 'Renamed an action.' },
              { version: '2.1.0' },
            ],
          },
        ],
      ])
    );

    expect(extensionUpdates[0].breakingChanges).toEqual([
      '2.0.0: Renamed an action.',
    ]);
  });

  it("warns about versions that can't be compared", () => {
    const { extensionUpdates, warnings } = findExtensionUpdates(
      [createFakeExtension('Custom', '1.0.0-fork')],
      new Map([['Custom', createFakeExtension('Custom', '1.1.0')]])
    );

    expect(extensionUpdates).toEqual([]);
    expect(warnings).toHaveLength(1);
  });
});

describe('replaceExtensionsInProjectText', () => {
  it('replaces only the given extensions, keeping the rest of the text', () => {
    const projectText = createFakeProjectText([
      createFakeExtension('First', '1.0.0'),
      createFakeExtension('Second', '1.0.0'),
      createFakeExtension('Third', '1.0.0'),
    ]);
    const newSecondExtension = {
      ...createFakeExtension('Second', '2.0.0'),
      description: 'New',
    };

    const newProjectText = replaceExtensionsInProjectText(
      projectText,
      new Map([['Second', newSecondExtension]])
    );

    expect(newProjectText).toBe(
      createFakeProjectText([
        createFakeExtension('First', '1.0.0'),
        newSecondExtension,
        createFakeExtension('Third', '1.0.0'),
      ])
    );
  });

  it('keeps the indentation of the project file', () => {
    const projectText = createFakeProjectText(
      [createFakeExtension('First', '1.0.0')],
      1
    );

    const newProjectText = replaceExtensionsInProjectText(
      projectText,
      new Map([['First', createFakeExtension('First', '2.0.0')]])
    );

    expect(newProjectText).toBe(
      createFakeProjectText([createFakeExtension('First', '2.0.0')], 1)
    );
  });

  it('refuses a project file not written like the editor writes it', () => {
    const projectText = JSON.stringify({
      eventsFunctionsExtensions: [createFakeExtension('First', '1.0.0')],
    });

    expect(() =>
      replaceExtensionsInProjectText(
        projectText,
        new Map([['First', createFakeExtension('First', '2.0.0')]])
      )
    ).toThrow();
  });
});
