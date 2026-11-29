import './NewsCard.css';
import { useEffect, useMemo, useRef, useState } from 'react';
import { getNews } from '../../api/api.js';
import { Drawer } from '../Drawer/Drawer.jsx';

const TILE_MIN = 230;
const TILE_GAP = 16;
const MIN_TILES = 2;
const DAY_MS = 86_400_000;

function ago(time) {
  const minutes = Math.max(Math.round((Date.now() - time) / 60_000), 0);
  if (minutes < 60) return `${Math.max(minutes, 1)}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.round(hours / 24);
  if (days < 14) return `${days}d ago`;
  return new Date(time).toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

/** "Today", "Yesterday", "This week" or the month, so a long list reads as a timeline. */
function bucket(time) {
  const startOfToday = new Date().setHours(0, 0, 0, 0);
  if (time >= startOfToday) return 'Today';
  if (time >= startOfToday - DAY_MS) return 'Yesterday';
  if (time >= startOfToday - 6 * DAY_MS) return 'This week';
  return new Date(time).toLocaleDateString(undefined, { month: 'long', year: 'numeric' });
}

function Thumb({ image }) {
  const [failed, setFailed] = useState(false);
  if (!image || failed) return <span className="news-thumb news-thumb-empty" aria-hidden="true" />;
  return (
    <img
      className="news-thumb"
      src={`/api/v1/market/news-image?url=${encodeURIComponent(image)}`}
      alt=""
      loading="lazy"
      onError={() => setFailed(true)}
    />
  );
}

function Meta({ article }) {
  return (
    <span className="news-meta">
      {article.publisher && <span className="news-publisher">{article.publisher}</span>}
      <time dateTime={article.published}>{ago(article.time)}</time>
    </span>
  );
}

function Tile({ article }) {
  return (
    <a className="news-tile" href={article.url} target="_blank" rel="noopener noreferrer">
      <Thumb image={article.image} />
      <Meta article={article} />
      <span className="news-title">{article.title}</span>
    </a>
  );
}

function Row({ article }) {
  return (
    <a className="news-row" href={article.url} target="_blank" rel="noopener noreferrer">
      <Thumb image={article.image} />
      <span className="news-row-text">
        <Meta article={article} />
        <span className="news-title">{article.title}</span>
        {article.summary && <span className="news-summary">{article.summary}</span>}
      </span>
    </a>
  );
}

/** Everything in the window: filter by publisher or text, grouped by when it was published. */
function AllNews({ articles }) {
  const [query, setQuery] = useState('');
  const [publisher, setPublisher] = useState('');
  const publishers = useMemo(
    () => [...new Set(articles.map((article) => article.publisher).filter(Boolean))].sort(),
    [articles],
  );
  const needle = query.trim().toLowerCase();
  const shown = articles.filter(
    (article) =>
      (!publisher || article.publisher === publisher) && article.title.toLowerCase().includes(needle),
  );
  const groups = [];
  for (const article of shown) {
    const name = bucket(article.time);
    const last = groups[groups.length - 1];
    if (last?.name === name) last.items.push(article);
    else groups.push({ name, items: [article] });
  }

  return (
    <div className="news-all">
      <label className="news-filter">
        <span className="visually-hidden">Filter headlines</span>
        <input
          type="search"
          placeholder="Filter headlines"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </label>
      {publishers.length > 1 && (
        <div className="news-chips" role="group" aria-label="Publisher">
          <button type="button" aria-pressed={!publisher} onClick={() => setPublisher('')}>
            All
          </button>
          {publishers.map((name) => (
            <button
              key={name}
              type="button"
              aria-pressed={publisher === name}
              onClick={() => setPublisher(publisher === name ? '' : name)}
            >
              {name}
            </button>
          ))}
        </div>
      )}
      {groups.length === 0 && <p className="muted">No headlines match.</p>}
      {groups.map((group) => (
        <section key={group.name} className="news-group" aria-label={group.name}>
          <h3 className="news-group-title">{group.name}</h3>
          {group.items.map((article) => (
            <Row key={article.url} article={article} />
          ))}
        </section>
      ))}
    </div>
  );
}

/**
 * Recent headlines for one security, newest first, for as many days as the user chose in
 * Settings. Loads on its own like the other cards; a few show as tiles and See all opens the lot.
 */
export function NewsCard({ symbol, days = 30 }) {
  const [articles, setArticles] = useState(null);
  const [error, setError] = useState('');
  const [open, setOpen] = useState(false);
  const [tiles, setTiles] = useState(4);
  const bodyRef = useRef(null);

  // One row of tiles: as many as fit the width, never fewer than MIN_TILES.
  useEffect(() => {
    const body = bodyRef.current;
    if (!body || typeof ResizeObserver === 'undefined') return undefined;
    const observer = new ResizeObserver(([entry]) => {
      const width = entry.contentRect.width;
      setTiles(Math.max(MIN_TILES, Math.floor((width + TILE_GAP) / (TILE_MIN + TILE_GAP))));
    });
    observer.observe(body);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    let current = true;
    setArticles(null);
    setError('');
    getNews(symbol, days)
      .then((body) => {
        if (!current) return;
        setArticles(
          body.articles.map((article) => ({ ...article, time: Date.parse(article.published) })),
        );
      })
      .catch((err) => {
        if (current) setError(err.message);
      });
    return () => {
      current = false;
    };
  }, [symbol, days]);

  return (
    <>
    <section className="news-card" aria-labelledby="news-title" aria-busy={!articles && !error}>
      <div className="stats-head">
        <div>
          <h2 id="news-title" className="cagr-title">
            News
          </h2>
          <p className="news-window">Last {days} days</p>
        </div>
        {articles && articles.length > tiles && (
          <button type="button" className="link-button stats-toggle" onClick={() => setOpen(true)}>
            See all ({articles.length})
          </button>
        )}
      </div>
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      <div ref={bodyRef} className="news-body" style={{ '--tiles': tiles }}>
      {!articles && !error && (
        <div className="news-grid" role="status">
          <span className="visually-hidden">Loading news…</span>
          {Array.from({ length: tiles }, (_, index) => (
            <span key={index} className="news-skeleton" />
          ))}
        </div>
      )}
      {articles && articles.length === 0 && (
        <p className="muted">No news in the last {days} days.</p>
      )}
      {articles && articles.length > 0 && (
        <div className="news-grid">
          {articles.slice(0, tiles).map((article) => (
            <Tile key={article.url} article={article} />
          ))}
        </div>
      )}
      </div>
    </section>
      {/* Outside the card: its entrance animation would otherwise anchor the fixed drawer to it. */}
      <Drawer open={open} title={`News · last ${days} days`} onClose={() => setOpen(false)}>
        {articles && <AllNews articles={articles} />}
      </Drawer>
    </>
  );
}
