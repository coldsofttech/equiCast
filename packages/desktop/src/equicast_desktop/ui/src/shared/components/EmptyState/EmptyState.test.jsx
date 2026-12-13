import { describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { EmptyState } from './EmptyState.jsx';

describe('EmptyState', () => {
  it('shows the title and description', () => {
    render(<EmptyState title="No holdings" description="Add one to get started." />);
    expect(screen.getByRole('heading', { name: 'No holdings' })).toBeInTheDocument();
    expect(screen.getByText('Add one to get started.')).toBeInTheDocument();
  });

  it('hides the button when there is no action', () => {
    render(<EmptyState title="No holdings" description="Nothing here." />);
    expect(screen.queryByRole('button')).toBeNull();
  });

  it('calls onAction when the button is clicked', async () => {
    const onAction = vi.fn();
    render(<EmptyState title="No holdings" action="Add holding" onAction={onAction} />);
    await userEvent.click(screen.getByRole('button', { name: 'Add holding' }));
    expect(onAction).toHaveBeenCalledTimes(1);
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <EmptyState title="No holdings" description="Nothing here." action="Add holding" />,
    );
    expect(await axe(container)).toHaveNoViolations();
  });
});
