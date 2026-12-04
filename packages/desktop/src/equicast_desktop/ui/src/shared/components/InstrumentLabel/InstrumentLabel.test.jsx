import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import { fireEvent, render, screen } from '@testing-library/react';
import {
  InstrumentGlyph,
  InstrumentIcon,
  InstrumentLabel,
  TypeBadge,
} from './InstrumentLabel.jsx';

/** @param {HTMLElement} container */
const firstPath = (container) => container.querySelector('svg path')?.getAttribute('d');

const CHART = 'M3 3v18h18';
const METAL = 'M5 18l2-9h10l2 9z';
const ENERGY = 'M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z';
const GRAIN = 'M12 21V8';
const CURRENCY = 'M4 8h14';
const CRYPTO = 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z';

describe('InstrumentGlyph', () => {
  it.each([
    ['AAPL', 'Equity', CHART],
    ['EURUSD=X', 'Currency', CURRENCY],
    ['BTC-USD', 'Cryptocurrency', CRYPTO],
    ['GC=F', 'Future', METAL],
    ['CL=F', 'Future', ENERGY],
    ['ZW=F', 'Future', GRAIN],
    ['GCZ26', 'Future', METAL],
    ['MGCZ26', 'Future', METAL],
    ['XX=F', 'Future', CHART],
    [undefined, 'Future', CHART],
    ['GC=F', undefined, CHART],
  ])('picks the glyph for %s (%s)', (symbol, type, expected) => {
    const { container } = render(<InstrumentGlyph symbol={symbol} type={type} />);
    expect(firstPath(container)).toBe(expected);
  });

  it('is hidden from assistive technology', () => {
    const { container } = render(<InstrumentGlyph symbol="AAPL" type="Equity" />);
    expect(container.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
  });
});

describe('InstrumentIcon', () => {
  it('shows the provider icon when there is a url', () => {
    const { container } = render(<InstrumentIcon url="/icon.png" symbol="AAPL" type="Equity" />);
    expect(container.querySelector('img')).toHaveAttribute('src', '/icon.png');
    expect(container.querySelector('svg')).toBeNull();
  });

  it('falls back to a glyph when there is no url', () => {
    const { container } = render(<InstrumentIcon symbol="GC=F" type="Future" />);
    expect(container.querySelector('img')).toBeNull();
    expect(firstPath(container)).toBe(METAL);
  });

  it('falls back to a glyph when the image fails to load', () => {
    const { container } = render(<InstrumentIcon url="/broken.png" symbol="AAPL" type="Equity" />);
    fireEvent.error(/** @type {HTMLImageElement} */ (container.querySelector('img')));
    expect(container.querySelector('img')).toBeNull();
    expect(firstPath(container)).toBe(CHART);
  });
});

describe('TypeBadge', () => {
  it('renders nothing without a type', () => {
    const { container } = render(<TypeBadge />);
    expect(container).toBeEmptyDOMElement();
  });

  it('labels Equity as Stock', () => {
    render(<TypeBadge type="Equity" />);
    expect(screen.getByText('Stock')).toBeInTheDocument();
  });

  it('shows other types as they are', () => {
    render(<TypeBadge type="ETF" />);
    expect(screen.getByText('ETF')).toBeInTheDocument();
  });
});

describe('InstrumentLabel', () => {
  it('shows the symbol, name and type badge', () => {
    render(
      <InstrumentLabel
        instrument={{ symbol: 'AAPL', name: 'Apple Inc.', instrument_type: 'Equity' }}
      />,
    );
    expect(screen.getByText('AAPL')).toBeInTheDocument();
    expect(screen.getByText('Apple Inc.')).toBeInTheDocument();
    expect(screen.getByText('Stock')).toBeInTheDocument();
  });

  it('uses the ticker when there is no symbol', () => {
    render(<InstrumentLabel instrument={{ ticker: 'MSFT' }} />);
    expect(screen.getByText('MSFT')).toBeInTheDocument();
  });

  it('omits the name and badge when they are missing', () => {
    render(<InstrumentLabel instrument={{ symbol: 'AAPL' }} />);
    expect(screen.getByText('AAPL')).toBeInTheDocument();
    expect(screen.queryByText('Stock')).toBeNull();
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <InstrumentLabel
        instrument={{ symbol: 'AAPL', name: 'Apple Inc.', instrument_type: 'Equity' }}
      />,
    );
    expect(await axe(container)).toHaveNoViolations();
  });
});
