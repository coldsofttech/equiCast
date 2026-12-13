import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render } from '@testing-library/react';
import config from '../../config/config.json';
import { EyeIcon, FunnelIcon, InfoIcon, SearchIcon, SettingsIcon, SunIcon } from './glyphs.jsx';

const GLYPHS = { EyeIcon, FunnelIcon, InfoIcon, SearchIcon, SettingsIcon, SunIcon };

describe('UI glyphs', () => {
  it.each(Object.entries(GLYPHS))('%s draws a hidden svg at the given size', async (_, Glyph) => {
    const { container } = render(<Glyph size={32} />);
    const svg = container.querySelector('svg');
    expect(svg).toHaveAttribute('width', '32');
    expect(svg).toHaveAttribute('height', '32');
    expect(svg).toHaveAttribute('aria-hidden', 'true');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('takes its default size and stroke from the config', () => {
    const svg = render(<SearchIcon />).container.querySelector('svg');
    expect(svg).toHaveAttribute('width', String(config.glyphs.size));
    expect(svg).toHaveAttribute('stroke-width', String(config.glyphs.strokeWidth));
  });

  it('strikes the eye through only when crossed', () => {
    const open = render(<EyeIcon />).container.querySelectorAll('path');
    const crossed = render(<EyeIcon crossed />).container.querySelectorAll('path');
    expect(open).toHaveLength(1);
    expect(crossed).toHaveLength(2);
  });
});
