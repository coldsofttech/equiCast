import { money } from './dividends.js';

/** @typedef {import('./dividends.js').Payment} Payment */

/** An amount in the shown currency, followed by what it was in the security's own when different. */
export function Amount(
  /** @type {{ payment: Payment, worth: ReturnType<typeof import('./dividends.js').valuation> }} */ {
    payment,
    worth,
  },
) {
  const original = worth.original(payment);
  return (
    <>
      {money(worth.value(payment), worth.currency)}
      {original && (
        <span className="dividends-original"> ({money(original.amount, original.currency)})</span>
      )}
    </>
  );
}
