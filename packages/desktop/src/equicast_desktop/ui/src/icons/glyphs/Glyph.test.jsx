import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render } from '@testing-library/react';
import config from '../../config/config.json';
import { Glyph } from './Glyph.jsx';

/** @param {{ size?: number, strokeWidth?: number }} [props] */
function draw(props = {}) {
  const { container } = render(
    <Glyph {...props}>
      <path d="M0 0h24" />
    </Glyph>,
  );
  return container;
}

describe('Glyph', () => {
  it('draws a decorative 24-unit svg that follows the text colour', () => {
    const svg = draw().querySelector('svg');
    expect(svg).toHaveAttribute('viewBox', '0 0 24 24');
    expect(svg).toHaveAttribute('fill', 'none');
    expect(svg).toHaveAttribute('stroke', 'currentColor');
    expect(svg).toHaveAttribute('stroke-linecap', 'round');
    expect(svg).toHaveAttribute('stroke-linejoin', 'round');
    expect(svg).toHaveAttribute('aria-hidden', 'true');
  });

  it('renders its children inside the svg', () => {
    expect(draw().querySelector('svg > path')).toHaveAttribute('d', 'M0 0h24');
  });

  it('takes its default size and stroke width from the config', () => {
    const svg = draw().querySelector('svg');
    expect(svg).toHaveAttribute('width', String(config.glyphs.size));
    expect(svg).toHaveAttribute('height', String(config.glyphs.size));
    expect(svg).toHaveAttribute('stroke-width', String(config.glyphs.strokeWidth));
  });

  it('lets the caller override the size and stroke width', () => {
    const svg = draw({ size: 32, strokeWidth: 1.8 }).querySelector('svg');
    expect(svg).toHaveAttribute('width', '32');
    expect(svg).toHaveAttribute('height', '32');
    expect(svg).toHaveAttribute('stroke-width', '1.8');
  });

  it('has no accessibility violations', async () => {
    expect(await axe(draw())).toHaveNoViolations();
  });
});
