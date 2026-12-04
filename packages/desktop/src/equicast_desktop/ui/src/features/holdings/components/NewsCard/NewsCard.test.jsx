import { StrictMode } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { axe } from 'vitest-axe';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { NewsCard } from './NewsCard.jsx';

/** @param {number} index */
function article(index) {
  return {
    url: `https://news.example.com/${index}`,
    title: `Headline ${index}`,
    publisher: index % 2 ? 'Reuters' : 'BBC',
    summary: `Summary ${index}`,
    image: null,
    published: new Date(Date.now() - index * 60_000).toISOString(),
  };
}

/** @param {number} count */
function mockNews(count) {
  const articles = Array.from({ length: count }, (_, index) => article(index + 1));
  const fetchMock = vi.fn(async () => new Response(JSON.stringify({ articles }), { status: 200 }));
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

/** @param {{ symbol?: string, days?: number }} [props] */
function renderCard({ symbol = 'VWRL', days = 30 } = {}) {
  return render(
    <StrictMode>
      <NewsCard symbol={symbol} days={days} />
    </StrictMode>,
  );
}

describe('NewsCard', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows the first headlines as tiles that open in a new tab', async () => {
    const fetchMock = mockNews(6);
    const { container } = renderCard();
    expect(screen.getByRole('status')).toHaveTextContent('Loading news');
    const first = await screen.findByRole('link', { name: /Headline 1/ });
    expect(first).toHaveAttribute('href', 'https://news.example.com/1');
    expect(first).toHaveAttribute('target', '_blank');
    expect(first).toHaveAttribute('rel', 'noopener noreferrer');
    expect(screen.getAllByRole('link')).toHaveLength(4);
    expect(screen.getByText('Last 30 days')).toBeInTheDocument();
    const [path] = /** @type {[string][]} */ (/** @type {unknown} */ (fetchMock.mock.calls))[0];
    expect(path).toContain('/news?days=30');
    expect(await axe(container)).toHaveNoViolations();
  });

  it('has no See all when every headline fits', async () => {
    mockNews(3);
    renderCard();
    await screen.findByRole('link', { name: /Headline 1/ });
    expect(screen.queryByRole('button', { name: /See all/ })).not.toBeInTheDocument();
  });

  it('says so when there is no news', async () => {
    mockNews(0);
    renderCard({ days: 7 });
    expect(await screen.findByText('No news in the last 7 days.')).toBeInTheDocument();
  });

  it('opens every headline and filters them by text and publisher', async () => {
    mockNews(6);
    renderCard();
    await userEvent.click(await screen.findByRole('button', { name: 'See all (6)' }));
    const dialog = within(await screen.findByRole('dialog', { name: 'News · last 30 days' }));
    expect(dialog.getAllByRole('link')).toHaveLength(6);

    await userEvent.type(dialog.getByRole('searchbox', { name: 'Filter headlines' }), 'headline 3');
    expect(dialog.getAllByRole('link')).toHaveLength(1);
    await userEvent.clear(dialog.getByRole('searchbox'));

    await userEvent.click(dialog.getByRole('button', { name: 'BBC' }));
    expect(dialog.getByRole('button', { name: 'BBC' })).toHaveAttribute('aria-pressed', 'true');
    expect(dialog.getAllByRole('link')).toHaveLength(3);
    await userEvent.click(dialog.getByRole('button', { name: 'All' }));
    expect(dialog.getAllByRole('link')).toHaveLength(6);

    await userEvent.type(dialog.getByRole('searchbox'), 'nothing like this');
    expect(dialog.getByText('No headlines match.')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'Close' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('shows an error when the news cannot be loaded', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('{}', { status: 500 })),
    );
    renderCard();
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('starts again when the symbol changes', async () => {
    const fetchMock = mockNews(2);
    const { rerender } = renderCard();
    await screen.findByRole('link', { name: /Headline 1/ });
    fetchMock.mockImplementation(
      async () =>
        new Response(JSON.stringify({ articles: [{ ...article(9), title: 'Other news' }] }), {
          status: 200,
        }),
    );
    rerender(
      <StrictMode>
        <NewsCard symbol="SGLN" days={30} />
      </StrictMode>,
    );
    expect(screen.queryByRole('link', { name: /Headline 1/ })).not.toBeInTheDocument();
    expect(await screen.findByRole('link', { name: /Other news/ })).toBeInTheDocument();
  });
});
