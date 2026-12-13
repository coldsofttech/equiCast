import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { ErrorBoundary } from './ErrorBoundary.jsx';
import { logger } from '../../../logs/logger.js';

vi.mock('../../../logs/logger.js', () => ({ logger: { error: vi.fn() } }));

/** @returns {import('react').ReactNode} */
function Broken() {
  throw new Error('boom');
}

function renderBroken() {
  return render(
    <ErrorBoundary>
      <Broken />
    </ErrorBoundary>,
  );
}

describe('ErrorBoundary', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.clearAllMocks();
  });

  it('renders its children when nothing fails', () => {
    render(
      <ErrorBoundary>
        <p>All good</p>
      </ErrorBoundary>,
    );
    expect(screen.getByText('All good')).toBeInTheDocument();
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('shows a message and logs the error when a child throws', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    renderBroken();
    expect(screen.getByRole('alert')).toHaveTextContent('Something went wrong');
    expect(screen.getByRole('button', { name: 'Reload' })).toBeInTheDocument();
    expect(logger.error).toHaveBeenCalledWith(
      'boom',
      expect.objectContaining({ source: 'ErrorBoundary', error: expect.any(Error) }),
    );
  });

  it('has no accessibility violations once it has caught an error', async () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    const { container } = renderBroken();
    expect(await axe(container)).toHaveNoViolations();
  });
});
