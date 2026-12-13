import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render } from '@testing-library/react';
import { Icon } from './Icon.jsx';
import { ACCOUNT_ICONS } from './helpers/iconSets.js';

const KEY = ACCOUNT_ICONS[0].key;

describe('Icon', () => {
  it('draws a registered icon, hidden from screen readers', () => {
    const { container } = render(<Icon name={KEY} />);
    const svg = container.querySelector('svg');
    expect(svg).toBeInTheDocument();
    expect(svg).toHaveAttribute('aria-hidden', 'true');
  });

  it('is 22px unless a size is given', () => {
    const { container, rerender } = render(<Icon name={KEY} />);
    expect(container.querySelector('svg')).toHaveAttribute('height', '22');
    rerender(<Icon name={KEY} size={40} />);
    expect(container.querySelector('svg')).toHaveAttribute('height', '40');
  });

  it.each([
    ['empty', ''],
    ['missing', undefined],
    ['unknown', 'bs:BsNope'],
    ['an object property name', 'constructor'],
  ])('renders nothing for a name that is %s', (_label, name) => {
    const { container } = render(<Icon name={name} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<Icon name={KEY} />);
    expect(await axe(container)).toHaveNoViolations();
  });
});
