import { expect, it } from 'vitest';
import { formatFigure } from './figures.js';

it('shows an index or a currency pair without a currency', () => {
  expect(formatFigure(1.27345, '')).toBe(
    (1.27345).toLocaleString(undefined, { maximumFractionDigits: 4 }),
  );
  expect(formatFigure(null, '')).toBe('—');
  expect(formatFigure(2, 'GBP')).toContain('£');
});
