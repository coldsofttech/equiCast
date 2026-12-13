import './FundHoldingsCard.css';
import { useEffect, useState } from 'react';
import config from '../../../../config/config.json';
import { getFundHoldings } from '../../../../api/instruments/index.js';
import { AllocationBar } from './AllocationBar.jsx';
import { SectorWeights } from './SectorWeights.jsx';
import { TopHoldings } from './TopHoldings.jsx';

/**
 * @typedef {object} FundHoldings
 * @property {{ symbol: string, name: string, weight: number }[]} top_holdings
 * @property {{ sector: string, weight: number }[]} sector_weights
 * @property {{ stocks: number, bonds: number, cash: number, other: number } | null} asset_allocation
 * @property {string | null} as_of
 */

/**
 * What an ETF or mutual fund holds. A fund with no data shows no card.
 * @param {{ symbol: string }} props
 */
export function FundHoldingsCard({ symbol }) {
  // Keyed so a new instrument starts from a clean slate.
  return <FundHoldingsBody key={symbol} symbol={symbol} />;
}

/** @param {{ symbol: string }} props */
function FundHoldingsBody({ symbol }) {
  const [data, setData] = useState(/** @type {FundHoldings | null} */ (null));
  const [error, setError] = useState('');
  const [view, setView] = useState('holdings');

  useEffect(() => {
    let current = true;
    getFundHoldings(symbol)
      .then((body) => {
        if (current) setData(body);
      })
      .catch((err) => {
        if (current) setError(err.message);
      });
    return () => {
      current = false;
    };
  }, [symbol]);

  const holdings = data?.top_holdings.slice(0, config.holdings.fundTopHoldings) ?? [];
  const sectors = data?.sector_weights ?? [];
  if (data && !holdings.length && !sectors.length && !data.asset_allocation) return null;

  const panels = [
    holdings.length > 0 && {
      id: 'holdings',
      title: 'Top holdings',
      body: <TopHoldings holdings={holdings} />,
    },
    sectors.length > 0 && {
      id: 'sectors',
      title: 'Sector weights',
      body: <SectorWeights sectors={sectors} />,
    },
  ].filter((panel) => !!panel);
  const shown = panels.some((panel) => panel.id === view) ? view : panels[0]?.id;

  return (
    <section className="fund-card" aria-labelledby="fund-title" aria-busy={!data && !error}>
      <h2 id="fund-title" className="cagr-title">
        Fund holdings
      </h2>
      {data?.as_of && <p className="fund-as-of muted">As of {data.as_of}</p>}
      {error && (
        <p className="login-error" role="alert">
          {error}
        </p>
      )}
      {!data && !error && (
        <p className="muted" role="status">
          Loading fund holdings…
        </p>
      )}
      {data?.asset_allocation && <AllocationBar allocation={data.asset_allocation} />}
      {panels.length > 1 && (
        <div className="fund-toggle" role="group" aria-label="View">
          {panels.map((panel) => (
            <button
              key={panel.id}
              type="button"
              aria-pressed={shown === panel.id}
              onClick={() => setView(panel.id)}
            >
              {panel.title}
            </button>
          ))}
        </div>
      )}
      {panels.length > 0 && (
        <div className={`fund-panels${panels.length > 1 ? ' fund-panels-split' : ''}`}>
          {panels.map((panel) => (
            <div
              key={panel.id}
              className={`fund-panel${shown === panel.id ? '' : ' fund-panel-inactive'}`}
            >
              <h3 className="fund-panel-title">{panel.title}</h3>
              {panel.body}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
