import { describe, expect, it } from 'vitest';
import { countEntries } from './countEntries.js';

describe('countEntries', () => {
  it('counts the lines after the header, ignoring blank ones', () => {
    expect(countEntries('a,b\r\n1,2\r\n\r\n3,4\r\n')).toBe(2);
    expect(countEntries('')).toBe(0);
  });
});
