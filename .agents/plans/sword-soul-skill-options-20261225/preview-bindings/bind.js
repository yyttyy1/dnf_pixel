// Optional gate for the isolated renderer. Load after the two original runtimes.
// Only a reviewed manifest may resolve aliases; never infer them from a caller's input.
window.SwordBindings = function SwordBindings(manifest) {
  'use strict';
  function requireBinding(ok, key) {
    if (!ok) throw new Error('Missing or mismatched preview binding: ' + key);
  }
  requireBinding(manifest?.schema === 'preview-bindings-v1', 'manifest');
  const registry = structuredClone(manifest.skills);
  function resolve({id, skill}) {
    requireBinding(Object.hasOwn(registry, id) && skill?.id === id, id);
    const row = registry[id];
    requireBinding(skill.sourceId === row.sourceId && skill.totalMs === row.totalMs, id + '/source');
    requireBinding(skill.phases?.length === row.segments.length, id + '/segments');
    for (const [i, phase] of skill.phases.entries()) {
      const seg = row.segments[i];
      requireBinding(seg.anim && seg.anim === phase.anim && seg.id === phase.id &&
        seg.startMs === phase.startMs && seg.durationMs === phase.durationMs && seg.poses.length,
        `${id}/segment${i + 1}/${phase.anim}`);
    }
    // Coalesced cues depend on the entire event list, including accompanying hitboxes.
    requireBinding(skill.events?.length === row.events.length, id + '/events');
    for (const [i, event] of skill.events.entries()) {
      const e = row.events[i];
      requireBinding(event.active === true && event.type === e.type && event.at === e.at &&
        event.segmentIndex === e.segmentIndex && event.index === e.index &&
        (event.ref ?? null) === e.ref && (!['sfx', 'vfx'].includes(e.type) || (e.ref && e.route)),
        `${id}/${e.segmentIndex}:${e.index}/${event.type}/${event.ref}`);
    }
    return {id, skill:structuredClone(skill)};
  }
  function create(options) {
    requireBinding(typeof window.SwordFX?.create === 'function', 'SwordFX.create');
    return window.SwordFX.create(resolve(options));
  }
  function mount(container, options) {
    requireBinding(typeof window.SwordPreview?.mount === 'function', 'SwordPreview.mount');
    requireBinding(typeof window.SwordFX?.create === 'function', 'SwordFX.create');
    return window.SwordPreview.mount(container, resolve(options));
  }
  return Object.freeze({resolve, create, mount});
};
