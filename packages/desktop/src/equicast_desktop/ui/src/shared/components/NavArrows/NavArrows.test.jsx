import { StrictMode } from 'react';
import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Link, MemoryRouter, useLocation } from 'react-router-dom';
import { NavArrows } from './NavArrows.jsx';

function Where() {
  return <p data-testid="where">{useLocation().pathname}</p>;
}

function setup() {
  const view = render(
    <StrictMode>
      <MemoryRouter initialEntries={['/dashboard']}>
        <NavArrows />
        <Link to="/settings">Settings</Link>
        <Where />
      </MemoryRouter>
    </StrictMode>,
  );
  return { ...view, user: userEvent.setup() };
}

const back = () => screen.queryByRole('button', { name: 'Go back' });
const forward = () => screen.queryByRole('button', { name: 'Go forward' });

describe('NavArrows', () => {
  it('shows each arrow only when there is a page to go to', async () => {
    const { user, container } = setup();
    expect(back()).not.toBeInTheDocument();
    expect(forward()).not.toBeInTheDocument();

    await user.click(screen.getByRole('link', { name: 'Settings' }));
    expect(forward()).not.toBeInTheDocument();
    await user.click(back());

    expect(screen.getByTestId('where')).toHaveTextContent('/dashboard');
    expect(back()).not.toBeInTheDocument();
    await user.click(forward());
    expect(screen.getByTestId('where')).toHaveTextContent('/settings');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('goes back and forward with Alt and the arrow keys', async () => {
    const { user } = setup();
    await user.click(screen.getByRole('link', { name: 'Settings' }));

    await user.keyboard('{Alt>}{ArrowLeft}{/Alt}');
    expect(screen.getByTestId('where')).toHaveTextContent('/dashboard');

    await user.keyboard('{Alt>}{ArrowRight}{/Alt}');
    expect(screen.getByTestId('where')).toHaveTextContent('/settings');
  });
});
