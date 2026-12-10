import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { LoginBrand } from './LoginBrand.jsx';

describe('LoginBrand', () => {
  it('renders the headline and tagline', () => {
    render(<LoginBrand />);
    expect(
      screen.getByRole('heading', { name: "Know where you stand, and where you're heading." }),
    ).toBeInTheDocument();
    expect(
      screen.getByText('Your money, your goals and your forecast, kept on this computer.'),
    ).toBeInTheDocument();
  });

  it('lists the selling points', () => {
    render(<LoginBrand />);
    expect(screen.getAllByRole('listitem').map((li) => li.textContent)).toEqual([
      'Track every account in one place',
      'Set goals and watch them progress',
    ]);
  });

  it('has no accessibility violations', async () => {
    const { container } = render(<LoginBrand />);
    expect(await axe(container)).toHaveNoViolations();
  });
});
