import { describe, expect, it } from 'vitest';
import config from './config.js';

/** The sections of every `*.config.json` file, as the merged config should have them. */
const sections = Object.values(
  import.meta.glob('./*.config.json', { eager: true, import: 'default' }),
).flatMap((file) => Object.keys(file));

describe('config', () => {
  it('merges every config file', () => {
    expect(Object.keys(config).sort()).toEqual([...sections].sort());
  });

  it('never defines a section in two files', () => {
    expect(new Set(sections).size).toBe(sections.length);
  });

  it.each(['api', 'dock', 'watchlists', 'benchmark', 'addons', 'imports'])(
    'has the %s section',
    (section) => {
      expect(config).toHaveProperty(section);
    },
  );
});
