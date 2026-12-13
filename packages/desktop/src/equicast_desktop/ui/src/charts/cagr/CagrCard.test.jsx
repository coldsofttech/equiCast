import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, waitFor } from '@testing-library/react';
import { getCagr } from '../../api/instruments/index.js';
import { CagrCard } from './CagrCard.jsx';

vi.mock('../../api/instruments/index.js', () => ({ getCagr: vi.fn() }));

describe('CagrCard', () => {
  beforeEach(() => {
    // Skip the count-up so the figures are at their final value straight away.
    vi.stubGlobal('matchMedia', () => ({ matches: true }));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.resetAllMocks();
  });

  it('shows a loading state until the rates arrive', () => {
    vi.mocked(getCagr).mockReturnValue(new Promise(() => {}));
    render(<CagrCard symbol="AAA" />);
    expect(screen.getByRole('status')).toHaveTextContent('Loading growth…');
  });

  it('shows the longest available window as the headline and each window as a row', async () => {
    vi.mocked(getCagr).mockResolvedValue({
      cagr: { 10: null, 5: 0.0712, 3: 0.05, 2: -0.02, 1: 0.1 },
    });
    render(<CagrCard symbol="AAA" />);
    expect(await screen.findByText('per year, last 5 years')).toBeInTheDocument();
    expect(await screen.findAllByText('+7.12%')).toHaveLength(2);
    expect(screen.getByText('-3Y')).toBeInTheDocument();
    expect(screen.getByText('-2.00%')).toBeInTheDocument();
    expect(screen.queryByText('-10Y')).not.toBeInTheDocument();
    expect(getCagr).toHaveBeenCalledWith('AAA');
  });

  it('is left out when there is not enough history', async () => {
    vi.mocked(getCagr).mockResolvedValue({ cagr: {} });
    const { container } = render(<CagrCard symbol="AAA" />);
    await waitFor(() => expect(container).toBeEmptyDOMElement());
  });

  it('shows a failed call', async () => {
    vi.mocked(getCagr).mockRejectedValue(new Error('Boom'));
    render(<CagrCard symbol="AAA" />);
    expect(await screen.findByRole('alert')).toHaveTextContent('Boom');
  });

  it('explains which kind of growth it shows', async () => {
    vi.mocked(getCagr).mockResolvedValue({ cagr: { 1: 0.1 } });
    const { rerender } = render(<CagrCard symbol="AAA" income="distributions" />);
    expect(await screen.findByText(/including reinvested distributions/)).toBeInTheDocument();
    rerender(<CagrCard symbol="AAA" priceOnly />);
    expect(screen.getByText(/price return excluding dividends/)).toBeInTheDocument();
    rerender(<CagrCard symbol="AAA" rateChange />);
    expect(screen.getByRole('heading', { name: 'Rate change' })).toBeInTheDocument();
    expect(screen.getByText(/change in the exchange rate/)).toBeInTheDocument();
  });

  it('has no accessibility violations', async () => {
    vi.mocked(getCagr).mockResolvedValue({ cagr: { 5: 0.07, 1: -0.01 } });
    const { container } = render(<CagrCard symbol="AAA" />);
    await screen.findByText('per year, last 5 years');
    expect(await axe(container)).toHaveNoViolations();
  });
});
