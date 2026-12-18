import { describe, expect, it } from 'vitest';
import { defaultSorting, nextSorting } from './accountColumns.js';

describe('nextSorting', () => {
  it('starts on total value, biggest first', () => {
    expect(defaultSorting).toEqual({ sort: 'value', order: 'desc' });
  });

  it('flips the order of the column already sorted by', () => {
    expect(nextSorting({ sort: 'value', order: 'desc' }, 'value')).toEqual({
      sort: 'value',
      order: 'asc',
    });
  });

  it('starts a text column ascending and a figure column descending', () => {
    expect(nextSorting(defaultSorting, 'name')).toEqual({ sort: 'name', order: 'asc' });
    expect(nextSorting({ sort: 'name', order: 'asc' }, 'pies')).toEqual({
      sort: 'pies',
      order: 'desc',
    });
  });
});
