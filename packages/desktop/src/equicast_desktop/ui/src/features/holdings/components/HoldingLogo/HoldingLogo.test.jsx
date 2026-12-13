import { fireEvent, render } from '@testing-library/react';
import { expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { HoldingLogo } from './HoldingLogo.jsx';

it('falls back to a glyph when the icon cannot be loaded', async () => {
  const instrument = { symbol: 'AAPL', icon_url: '/icons/apple.png' };
  const { container } = render(<HoldingLogo instrument={instrument} className="holding-logo" />);
  expect(await axe(container)).toHaveNoViolations();
  fireEvent.error(container.querySelector('img'));
  expect(container.querySelector('img')).toBeNull();
  expect(container.querySelector('svg.holding-logo')).not.toBeNull();
});
