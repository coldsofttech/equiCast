import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { GoalActions } from './GoalActions.jsx';

// The confirm dialog tells the market sync to make way; that call is not what is counted here.
vi.mock('../../../../hooks/useSearchHold.js', () => ({ useSearchHold: () => {} }));

describe('GoalActions', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('reopens an achieved goal and deletes only after asking', async () => {
    const fetch = vi.fn(async () => new Response('{}', { status: 200 }));
    vi.stubGlobal('fetch', fetch);
    const onChanged = vi.fn();
    const onDeleted = vi.fn();
    render(
      <GoalActions
        goal={{ id: 4, name: 'House', status: 'achieved' }}
        onEdit={() => {}}
        onChanged={onChanged}
        onDeleted={onDeleted}
      />,
    );
    await userEvent.click(screen.getByRole('button', { name: 'Reopen' }));
    await waitFor(() => expect(onChanged).toHaveBeenCalled());
    await userEvent.click(screen.getByRole('button', { name: 'Delete' }));
    expect(fetch).toHaveBeenCalledTimes(1);
    await userEvent.click(screen.getByRole('button', { name: 'Delete goal' }));
    await waitFor(() => expect(onDeleted).toHaveBeenCalled());
  });
});
