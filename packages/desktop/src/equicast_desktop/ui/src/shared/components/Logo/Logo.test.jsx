import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { Logo, LogoMark } from './Logo.jsx';
import config from '../../../config/config.json';

describe('LogoMark', () => {
  it('uses the configured size by default', () => {
    const { container } = render(<LogoMark />);
    const mark = container.querySelector('.logo-mark');
    expect(mark).toHaveStyle({
      width: `${config.logo.size}px`,
      height: `${config.logo.size}px`,
    });
  });

  it('uses the size prop when given', () => {
    const { container } = render(<LogoMark size={64} />);
    expect(container.querySelector('.logo-mark')).toHaveStyle({ width: '64px', height: '64px' });
  });

  it('is hidden from assistive technology', () => {
    const { container } = render(<LogoMark />);
    expect(container.querySelector('.logo-mark')).toHaveAttribute('aria-hidden', 'true');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<LogoMark />);
    expect(await axe(container)).toHaveNoViolations();
  });
});

describe('Logo', () => {
  it('shows the brand name', () => {
    render(<Logo />);
    expect(screen.getByText('Cast')).toBeInTheDocument();
    expect(screen.getByText('Cast').closest('.logo-text')).toHaveTextContent('equiCast');
  });

  it('includes the logo mark', () => {
    const { container } = render(<Logo />);
    expect(container.querySelector('.logo-mark')).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<Logo />);
    expect(await axe(container)).toHaveNoViolations();
  });
});
