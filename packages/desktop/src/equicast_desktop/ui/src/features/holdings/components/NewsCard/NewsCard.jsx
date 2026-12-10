import './NewsCard.css';
import { useEffect, useMemo, useRef, useState } from 'react';
import config from '../../../../config/config.json';
import { apiUrl } from '../../../../api/core/index.js';
import { getNews } from '../../../../api/instruments/index.js';
import { Drawer } from '../../../../shared/components/Drawer/Drawer.jsx';
import { ago, bucket } from '../../../../utils/time.js';

const { tileMin: TILE_MIN, tileGap: TILE_GAP, minTiles: MIN_TILES } = config.holdings.news;

/**
 * @typedef {object} Article
 * @property {string} url
 * @property {string} title
 * @property {string} [publisher]
 * @property {string} [summary]
 * @property {string} [image]
 * @property {string} published
 * @property {number} time
 */

/** @param {{ image?: string }} props */
function Thumb({ image }) {
  const [failed, setFailed] = useState(false);
  if (!image || failed) return <span className="news-thumb news-thumb-empty" aria-hidden="true" />;
  return (
    <img
      className="news-thumb"
      src={apiUrl(`/market/news-image?url=${encodeURIComponent(image)}`)}
      alt=""
      loading="lazy"
      onError={() => setFailed(true)}
    />
  );
}

/** @param {{ article: Article }} props */
function Meta({ article }) {
  return (
    <span className="news-meta">
      {article.publisher && <span className="news-publisher">{article.publisher}</span>}
      <time dateTime={article.published}>{ago(article.time)}</time>
    </span>
  );
}

/** @param {{ article: Article }} props */
function Tile({ article }) {
  return (
    <a className="news-tile" href={article.url} target="_blank" rel="noopener noreferrer">
      <Thumb image={article.image} />
      <Meta article={article} />
      <span className="news-title">{article.title}</span>
    </a>
  );
}

/** @param {{ article: Article }} props */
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

/**
 * Everything in the window: filter by publisher or text, grouped by when it was published.
 * @param {{ articles: Article[] }} props
 */
function AllNews({ articles }) {
  const [query, setQuery] = useState('');
  const [publisher, setPublisher] = useState('');
  const publishers = useMemo(
    () =>
      [
        ...new Set(articles.flatMap((article) => (article.publisher ? [article.publisher] : []))),
      ].sort(),
    [articles],
  );
  const needle = query.trim().toLowerCase();
  const shown = articles.filter(
    (article) =>
      (!publisher || article.publisher === publisher) &&
      article.title.toLowerCase().includes(needle),
  );
  /** @type {{ name: string, items: Article[] }[]} */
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
 * @param {{ symbol: string, days?: number }} props
 */
export function NewsCard({ symbol, days = 30 }) {
  // Keyed so a new instrument or window starts from a clean slate.
  return <NewsBody key={`${symbol}:${days}`} symbol={symbol} days={days} />;
}

/** @param {{ symbol: string, days?: number }} props */
function NewsBody({ symbol, days = 30 }) {
  const [articles, setArticles] = useState(/** @type {Article[] | null} */ (null));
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
    getNews(symbol, days)
      .then((body) => {
        if (!current) return;
        setArticles(
          body.articles.map((/** @type {Omit<Article, 'time'>} */ article) => ({
            ...article,
            time: Date.parse(article.published),
          })),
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
            <button
              type="button"
              className="link-button stats-toggle"
              onClick={() => setOpen(true)}
            >
              See all ({articles.length})
            </button>
          )}
        </div>
        {error && (
          <p className="login-error" role="alert">
            {error}
          </p>
        )}
        <div
          ref={bodyRef}
          className="news-body"
          style={/** @type {import('react').CSSProperties} */ ({ '--tiles': tiles })}
        >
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
