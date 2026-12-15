import { beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ImportProgress } from './ImportProgress.jsx';

const api = vi.hoisted(() => ({ importProgress: vi.fn() }));
vi.mock('../../../api/accounts/index.js', () => api);

const RUN = { id: 'run-1', fileName: 'in.csv', entries: 161 };

describe('ImportProgress', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('shows the entry count and how far the lookups are, and can be cancelled', async () => {
    api.importProgress.mockResolvedValue({ stage: 'tickers', done: 12, total: 40 });
    const onClose = vi.fn();
    render(<ImportProgress run={RUN} onClose={onClose} />);

    expect(screen.getByRole('heading', { name: 'Importing 161 entries' })).toBeInTheDocument();
    expect(await screen.findByText('Looking up symbols: 12 of 40')).toBeInTheDocument();
    expect(screen.getByText('Working out the time left…')).toBeInTheDocument();
    const rules = { region: { enabled: false } };
    expect(await axe(document.body, { rules })).toHaveNoViolations();
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(onClose).toHaveBeenCalled();
  });

  it('says why an import failed', () => {
    const run = { ...RUN, outcome: /** @type {const} */ ('error'), message: 'Bad file' };
    render(<ImportProgress run={run} onClose={() => {}} />);

    expect(screen.getByRole('alert')).toHaveTextContent('Bad file');
    expect(api.importProgress).not.toHaveBeenCalled();
  });
});
