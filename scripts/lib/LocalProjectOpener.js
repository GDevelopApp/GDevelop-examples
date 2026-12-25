/** @typedef {import('../types').libGDevelop} libGDevelop */

module.exports = {
  /**
   * The events are always serialized as JSON after this, even if the file of the
   * project stores them as EventScript: examples are published for all the
   * versions of GDevelop, including the ones which can't read EventScript.
   * @param {libGDevelop} gd
   * @param {Object} projectObject
   */
  loadSerializedProject: (gd, projectObject) => {
    const serializedProject = gd.Serializer.fromJSObject(projectObject);
    const newProject = gd.ProjectHelper.createNewGDJSProject();
    newProject.unserializeFrom(serializedProject);
    const errors = newProject.getEventsReadingErrors().toJSArray();
    if (errors.length > 0)
      throw new Error(`Events can't be read: ${errors.join('\n')}`);
    newProject.setEventsSavedAsEventScript(false);

    return newProject;
  },
};
