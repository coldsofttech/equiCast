import { LogoMark } from './Logo.jsx';

export function Footer() {
  return (
    <footer className="footer">
      <div className="footer-row">
        <LogoMark size={36} />
        <p className="footer-links">
          <span>© {new Date().getFullYear()} equiCast</span>
          <a href="#/terms">Terms and Conditions</a>
          <a href="#/privacy">Privacy Policy</a>
          <a href="#/cookies">Cookie Policy</a>
        </p>
      </div>
      <p className="disclaimer disclaimer-strong">
        Market data refreshes on a periodic ingestion cycle (once a day), not a live real-time feed
        — prices and figures shown may lag the market by up to a day. equiCast is built for
        long-term investment analysis and forecasting, not intraday or high-frequency trading.
      </p>
      <p className="disclaimer">
        Market, dividend and corporate-events data referenced on this page is sourced via Yahoo
        Finance (through the open-source yfinance library), for educational and informational
        purposes only — this is not financial advice, and equiCast is not a registered investment
        adviser or broker-dealer. Risk and valuation metrics such as volatility, Sharpe ratio, max
        drawdown and CAGR are calculated by equiCast itself where Yahoo Finance doesn&apos;t provide
        them directly, and are not sourced from a licensed data provider.
      </p>
    </footer>
  );
}
