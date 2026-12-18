import './HoldingDetail.css';
import { useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import { getInstrument, getMarketStatus, useLiveQuote } from '../../../../api/instruments/index.js';
import { CagrCard } from '../../../../charts/cagr/CagrCard.jsx';
import { normalise } from '../../../../charts/price/helpers/compareTypes.js';
import { PriceChart } from '../../../../charts/price/PriceChart.jsx';
import { DividendsCard } from '../../../../charts/dividends/DividendsCard.jsx';
import { PressureCard } from '../../../../charts/pressure/PressureCard.jsx';
import { AboutCard } from '../../components/AboutCard/AboutCard.jsx';
import { FundHoldingsCard } from '../../components/FundHoldingsCard/FundHoldingsCard.jsx';
import { HoldingCompactBar } from '../../components/HoldingCompactBar/HoldingCompactBar.jsx';
import { HoldingHeading } from '../../components/HoldingHeading/HoldingHeading.jsx';
import { useChartSettled } from '../../../../hooks/useChartSettled.js';
import { useHoldingAccounts } from '../../hooks/useHoldingAccounts.js';
import { useHoldingRisk } from '../../hooks/useHoldingRisk.js';
import { useScrolledPast } from '../../hooks/useScrolledPast.js';
import { HoldingSummary } from '../../components/HoldingSummary/HoldingSummary.jsx';
import { OwnedShares } from '../../components/OwnedShares/OwnedShares.jsx';
import { Transactions } from '../../../../shared/components/Transactions/Transactions.jsx';
import { NewsCard } from '../../components/NewsCard/NewsCard.jsx';
import { StatsCard } from '../../components/StatsCard/StatsCard.jsx';
import { HoldingSkeleton } from '../../components/HoldingSkeleton/HoldingSkeleton.jsx';
import { chartAverage } from '../../utils/chartAverage.js';

/**
 * @typedef {object} Instrument
 * @property {string} symbol
 * @property {string} [name]
 * @property {string} [icon_url]
 * @property {string} [exchange]
 * @property {string} [quote_type]
 * @property {string} [tax_domicile]
 */

/**
 * One security: its name, ticker, icon and identifying details.
 *
 * @param {{ user?: {
 *   id: number,
 *   live_refresh_minutes?: number,
 *   default_period?: string,
 *   news_days?: number,
 *   currency?: string,
 * } | null, balancesHidden?: boolean }} props
 */
export function HoldingDetail({ user, balancesHidden = false }) {
  const symbol = useParams().symbol ?? '';
  // Each result is tagged with the symbol it was fetched for, so a stale one is ignored
  // on navigation without resetting state inside the effects.
  const [loaded, setLoaded] = useState(
    /** @type {{ symbol: string, item?: Instrument, error?: string } | null} */ (null),
  );
  const [market, setMarket] = useState(
    /** @type {{ symbol: string, open: boolean | null } | null} */ (null),
  );
  const headingRef = useRef(null);
  const { rows, ownedRows, accounts, account, owned, pick, reload } = useHoldingAccounts(symbol);
  const live = useLiveQuote(symbol, user?.live_refresh_minutes ?? 5);
  const risk = useHoldingRisk(symbol);
  // The growth reads the same stored prices as the chart, so it loads once the chart has answered.
  const [chartSettled, onChartSettled] = useChartSettled(symbol, 0);

  const current = loaded?.symbol === symbol ? loaded : null;
  const instrument = current?.item ?? null;
  const loadError = current?.error ?? '';
  const marketOpen = market?.symbol === symbol ? market.open : null;
  const compact = useScrolledPast(headingRef, instrument);

  useEffect(() => {
    let active = true;
    getInstrument(symbol)
      .then((item) => {
        if (active) setLoaded({ symbol, item });
      })
      .catch((err) => {
        if (active) setLoaded({ symbol, error: err.message });
      });
    return () => {
      active = false;
    };
  }, [symbol]);

  useEffect(() => {
    let active = true;
    getMarketStatus(symbol)
      .then((status) => {
        if (active) setMarket({ symbol, open: status.open });
      })
      .catch(() => {
        if (active) setMarket({ symbol, open: null });
      });
    return () => {
      active = false;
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
  if (!instrument) return <HoldingSkeleton label={`Loading ${symbol}…`} />;

  return (
    <section className="profile" aria-labelledby="holding-title">
      {compact && (
        <HoldingCompactBar
          instrument={instrument}
          marketOpen={marketOpen}
          account={account}
          risk={risk}
          live={live}
          owned={owned}
          currency={user?.currency}
          balancesHidden={balancesHidden}
        />
      )}
      <HoldingHeading
        headingRef={headingRef}
        instrument={instrument}
        marketOpen={marketOpen}
        showIsin={Boolean(user)}
        accounts={accounts}
        account={account}
        onPick={pick}
        risk={risk}
        live={live}
      />
      {owned && (
        <HoldingSummary holding={owned} currency={user?.currency} balancesHidden={balancesHidden} />
      )}
      <PriceChart
        symbol={instrument.symbol}
        name={instrument.name}
        instrumentType={instrument.quote_type}
        livePrice={live?.price}
        averagePrice={chartAverage(owned, live?.currency)}
        currency={live?.currency}
        refreshMinutes={user?.live_refresh_minutes ?? 5}
        defaultPeriod={user?.default_period ?? '1D'}
        onSettled={onChartSettled}
      />
      <NewsCard symbol={instrument.symbol} days={user?.news_days ?? 30} />
      <div className="holding-split">
        <div className="holding-split-col">
          <CagrCard
            symbol={instrument.symbol}
            ready={chartSettled}
            rateChange={normalise(instrument.quote_type) === 'currency'}
            // Only a total-return index (e.g. ^SP500TR) reinvests dividends; other indices are price-only.
            priceOnly={
              normalise(instrument.quote_type) === 'index' && !/TR$/i.test(instrument.symbol)
            }
            // Funds pay capital gain distributions as well as dividends.
            income={
              ['etf', 'mutualfund'].includes(normalise(instrument.quote_type))
                ? 'distributions'
                : 'dividends'
            }
          />
          {!['mutualfund', 'future', 'currency', 'cryptocurrency'].includes(
            normalise(instrument.quote_type),
          ) && (
            <PressureCard
              symbol={instrument.symbol}
              isIndex={normalise(instrument.quote_type) === 'index'}
            />
          )}
        </div>
        <div className="holding-split-col">
          <StatsCard symbol={instrument.symbol} type={instrument.quote_type} />
        </div>
      </div>
      {['etf', 'mutualfund'].includes(normalise(instrument.quote_type)) && (
        <FundHoldingsCard symbol={instrument.symbol} />
      )}
      {!['index', 'future', 'currency', 'cryptocurrency'].includes(
        normalise(instrument.quote_type),
      ) && <DividendsCard symbol={instrument.symbol} currency={user?.currency ?? 'GBP'} />}
      <OwnedShares
        symbol={instrument.symbol}
        rows={ownedRows}
        onRemoved={reload}
        accountId={account?.id}
        currency={user?.currency}
        balancesHidden={balancesHidden}
      />
      <AboutCard symbol={instrument.symbol} />
      <Transactions
        key={account?.id}
        accountId={account?.id}
        symbol={instrument.symbol}
        currency={user?.currency ?? 'GBP'}
        marketCurrency={rows.find((row) => row.accountId === account?.id)?.listingCurrency}
        balancesHidden={balancesHidden}
        onChanged={reload}
      />
    </section>
  );
}
