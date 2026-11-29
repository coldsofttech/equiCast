import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { getInstrument, getMarketStatus } from '../api.js';
import { CagrCard } from '../components/charts/CagrCard.jsx';
import { PriceChart } from '../components/charts/PriceChart.jsx';
import { PressureCard } from '../components/charts/PressureCard.jsx';
import { AboutCard } from '../components/AboutCard.jsx';
import { IsinCard } from '../components/IsinCard.jsx';
import { NewsCard } from '../components/NewsCard.jsx';
import { StatsCard } from '../components/StatsCard.jsx';
import { LivePrice } from '../components/LivePrice.jsx';
import { LogoMark } from '../components/Logo.jsx';
import { useLiveQuote } from '../hooks/useLiveQuote.js';

const BADGES = ['exchange', 'quote_type', 'tax_domicile'];

/** One security: its name, ticker, icon and identifying details. */
export function HoldingDetail({ user }) {
  const { symbol } = useParams();
  const [instrument, setInstrument] = useState(null);
  const [iconFailed, setIconFailed] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [marketOpen, setMarketOpen] = useState(null);
  const live = useLiveQuote(symbol, user?.live_refresh_minutes ?? 5);

  useEffect(() => {
    let current = true;
    setInstrument(null);
    setIconFailed(false);
    setLoadError('');
    getInstrument(symbol)
      .then((item) => {
        if (current) setInstrument(item);
      })
      .catch((err) => {
        if (current) setLoadError(err.message);
      });
    return () => {
      current = false;
    };
  }, [symbol]);

  useEffect(() => {
    let current = true;
    setMarketOpen(null);
    getMarketStatus(symbol)
      .then((status) => {
        if (current) setMarketOpen(status.open);
      })
      .catch(() => {
        if (current) setMarketOpen(null);
      });
    return () => {
      current = false;
    };
  }, [symbol]);

  if (loadError) {
    return (
      <section className="profile">
        <p className="login-error" role="alert">
          {loadError}
        </p>
      </section>
    );
  }
  if (!instrument) {
    return (
      <section className="profile" aria-busy="true">
        <div className="holding-loading" role="status">
          <span className="holding-spinner">
            <LogoMark size={48} />
          </span>
          <span className="visually-hidden">Loading {symbol}…</span>
        </div>
      </section>
    );
  }

  return (
    <section className="profile" aria-labelledby="holding-title">
      <div className="page-heading">
        <div className="account-card-summary">
          {instrument.icon_url && !iconFailed && (
            <img
              className="holding-logo"
              src={instrument.icon_url}
              alt=""
              width={72}
              height={72}
              onError={() => setIconFailed(true)}
            />
          )}
          <div className="holding-heading">
            <h2 className="eyebrow">Holding</h2>
            <h1 id="holding-title" className="page-title">
              {instrument.name || instrument.symbol}
            </h1>
            <p className="muted">{instrument.symbol}</p>
            <div className="holding-badges">
              {marketOpen !== null && (
                <span className={`chip ${marketOpen ? 'market-open' : 'market-closed'}`}>
                  {marketOpen ? 'Market open' : 'Market closed'}
                </span>
              )}
              {BADGES.filter((key) => instrument[key]).map((key) => (
                <span key={key} className="chip">
                  {instrument[key]}
                </span>
              ))}
              {user && (
                <IsinCard
                  key={`${instrument.symbol}|${instrument.exchange}`}
                  userId={user.id}
                  instrument={instrument}
                />
              )}
            </div>
          </div>
        </div>
        <LivePrice quote={live} />
      </div>
      <PriceChart
        symbol={instrument.symbol}
        name={instrument.name}
        livePrice={live?.price}
        refreshMinutes={user?.live_refresh_minutes ?? 5}
        defaultPeriod={user?.default_period ?? 'MAX'}
      />
      <NewsCard symbol={instrument.symbol} days={user?.news_days ?? 30} />
      <CagrCard symbol={instrument.symbol} />
      <PressureCard symbol={instrument.symbol} />
      <StatsCard symbol={instrument.symbol} />
      <AboutCard symbol={instrument.symbol} />
    </section>
  );
}
