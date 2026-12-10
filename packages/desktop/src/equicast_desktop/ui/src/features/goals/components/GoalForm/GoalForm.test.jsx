import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { GoalForm } from './GoalForm.jsx';

describe('GoalForm', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('asks what an other goal is for and sends the details', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('[]', { status: 200 })),
    );
    const onSubmit = vi.fn(async () => {});
    render(<GoalForm goals={[]} submitLabel="Add goal" onSubmit={onSubmit} />);
    await userEvent.type(screen.getByLabelText(/^Name/), 'Boat');
    await userEvent.selectOptions(screen.getByLabelText(/^Purpose/), 'other');
    await userEvent.type(screen.getByLabelText(/What is it for/), 'Sailing');
    await userEvent.type(screen.getByLabelText(/Target amount/), '5000');
    const submit = screen.getByRole('button', { name: 'Add goal' });
    await waitFor(() => expect(submit).toBeEnabled());
    await userEvent.click(submit);
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        name: 'Boat',
        custom_purpose: 'Sailing',
        target_amount: 5000,
        target_date: null,
        icon: null,
      }),
      [],
    );
  });
});
