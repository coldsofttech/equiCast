import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import { getPressure } from '../../api/instruments/index.js';
import { PressureCard } from './PressureCard.jsx';

vi.mock('../../api/instruments/index.js', () => ({ getPressure: vi.fn() }));

describe('PressureCard', () => {
  beforeEach(() => {
    // Skip the count-up so the figures are at their final value straight away.
    vi.stubGlobal('matchMedia', () => ({ matches: true }));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.resetAllMocks();
  });

  it('shows a loading state until the split arrives', () => {
    vi.mocked(getPressure).mockReturnValue(new Promise(() => {}));
    render(<PressureCard symbol="AAA" />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading rating…');
  });

  it('shows buyers against sellers as a bar and as figures', async () => {
    vi.mocked(getPressure).mockResolvedValue({ buyers: 0.62, sellers: 0.38 });
    render(<PressureCard symbol="AAA" />);
    expect(await screen.findByRole('img', { name: '38% sellers, 62% buyers' })).toBeInTheDocument();
    expect(await screen.findByText('62%')).toBeInTheDocument();
    expect(screen.getByText('38%')).toBeInTheDocument();
    expect(getPressure).toHaveBeenCalledWith('AAA');
  });

  it('says so when there is not enough trading history', async () => {
    vi.mocked(getPressure).mockResolvedValue({ buyers: null, sellers: null });
    render(<PressureCard symbol="AAA" />);
    expect(await screen.findByText('Not enough trading history yet.')).toBeInTheDocument();
  });

  it('leaves out the card for an index with no usable volume', async () => {
    vi.mocked(getPressure).mockResolvedValue({ buyers: null, sellers: null });
    const { container } = render(<PressureCard symbol="^AAA" isIndex />);
    await vi.waitFor(() => expect(container).toBeEmptyDOMElement());
  });

  it('explains how an index is rated', async () => {
    vi.mocked(getPressure).mockResolvedValue({ buyers: 0.5, sellers: 0.5 });
    render(<PressureCard symbol="^AAA" isIndex />);
    expect(await screen.findByText(/constituents/)).toBeInTheDocument();
  });

  it('shows a failed call', async () => {
    vi.mocked(getPressure).mockRejectedValue(new Error('Boom'));
    render(<PressureCard symbol="AAA" />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Boom');
  });

  it('has no accessibility violations', async () => {
    vi.mocked(getPressure).mockResolvedValue({ buyers: 0.62, sellers: 0.38 });
    const { container } = render(<PressureCard symbol="AAA" />);
    await screen.findByRole('img', { name: '38% sellers, 62% buyers' });
    expect(await axe(container)).toHaveNoViolations();
  });
});
