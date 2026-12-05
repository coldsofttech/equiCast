import { StrictMode } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import config from '../../../../config/config.json';
import { AboutCard } from './AboutCard.jsx';

const profile = {
  country: 'United Kingdom',
  region: 'England',
  sector: 'Financial Services',
  industry: 'Asset Management',
  description: 'Short description.',
  ceos: [{ name: 'Jane   Doe', role: 'CEO' }],
  website: 'https://www.example.com/',
  address: '1 High Street',
  employees: 12345,
  first_trade_date: null,
};

/** @param {object} body */
function mockProfile(body) {
  const fetchMock = vi.fn(async () => new Response(JSON.stringify(body), { status: 200 }));
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

function renderCard(symbol = 'VWRL') {
  return render(
    <StrictMode>
      <AboutCard symbol={symbol} />
    </StrictMode>,
  );
}

describe('AboutCard', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows the company profile once loaded', async () => {
    mockProfile(profile);
    const { container } = renderCard();
    expect(screen.getByRole('status')).toHaveTextContent('Loading company profile');
    expect(await screen.findByText('Financial Services')).toBeInTheDocument();
    expect(screen.getByText('Asset Management')).toBeInTheDocument();
    expect(screen.getByText('Short description.')).toBeInTheDocument();
    expect(screen.getByText('Jane Doe (CEO)')).toBeInTheDocument();
    expect(screen.getByText('United Kingdom · England')).toBeInTheDocument();
    expect(screen.getByText('12,345')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'www.example.com' })).toHaveAttribute(
      'href',
      'https://www.example.com/',
    );
    expect(await axe(container)).toHaveNoViolations();
  });

  it('shows a website that is not a web link as plain text', async () => {
    mockProfile({ ...profile, website: 'ftp://files.example.com' });
    renderCard();
    expect(await screen.findByText('ftp://files.example.com')).toBeInTheDocument();
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
  });

  it('collapses a long description until asked to show more', async () => {
    mockProfile({ ...profile, description: 'x'.repeat(config.holdings.aboutLongDescription + 1) });
    renderCard();
    const toggle = await screen.findByRole('button', { name: 'Show more' });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    await userEvent.click(toggle);
    expect(screen.getByRole('button', { name: 'Show less' })).toHaveAttribute(
      'aria-expanded',
      'true',
    );
  });

  it('has no toggle for a short description', async () => {
    mockProfile(profile);
    renderCard();
    await screen.findByText('Short description.');
    expect(screen.queryByRole('button')).not.toBeInTheDocument();
  });

  it('shows an error when the profile cannot be loaded', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('{}', { status: 500 })),
    );
    renderCard();
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('starts again when the symbol changes', async () => {
    const fetchMock = mockProfile(profile);
    const { rerender } = renderCard('VWRL');
    await screen.findByText('Short description.');
    fetchMock.mockImplementation(
      async () =>
        new Response(JSON.stringify({ ...profile, description: 'Other.' }), { status: 200 }),
    );
    rerender(
      <StrictMode>
        <AboutCard symbol="SGLN" />
      </StrictMode>,
    );
    expect(screen.queryByText('Short description.')).not.toBeInTheDocument();
    expect(await screen.findByText('Other.')).toBeInTheDocument();
  });
});
