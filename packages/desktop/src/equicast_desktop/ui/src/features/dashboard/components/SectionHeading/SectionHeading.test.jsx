import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { SectionHeading } from './SectionHeading.jsx';

const show = (props) =>
  render(
    <MemoryRouter>
      <SectionHeading id="t" title="Accounts" to="/accounts" addLabel="New account" {...props} />
    </MemoryRouter>,
  );

describe('SectionHeading', () => {
  it('links to the whole list and adds from the plus button', async () => {
    const onAdd = vi.fn();
    show({ onAdd, seeAll: { to: '/accounts', label: 'See all accounts' } });

    expect(screen.getByRole('link', { name: 'See all accounts' })).toHaveAttribute(
      'href',
      '/accounts',
    );
    await userEvent.click(screen.getByRole('button', { name: 'New account' }));
    expect(onAdd).toHaveBeenCalledOnce();
  });

  it('leaves out See all when there is nothing to list', () => {
    show({ onAdd: vi.fn() });

    expect(screen.queryByRole('link', { name: /see all/i })).not.toBeInTheDocument();
  });
});
