import { price } from './priceFormat.js';

/**
 * The values under the pointer, or the latest bar when it is away from the chart.
 * @param {object} props
 * @param {{ date: string, open: number, high: number, low: number, close: number }} props.shown
 *   The bar to read out.
 * @param {string} props.symbol Symbol of the main instrument, shown when comparing.
 * @param {boolean} props.comparing Whether a comparison is plotted.
 * @param {{ symbol: string } | null} [props.compare] The compared instrument.
 * @param {{ close: number } | null} [props.compareShown] The compared instrument's bar to read out.
 */
export function PriceReadout({ shown, symbol, comparing, compare, compareShown }) {
  return (
    <p className="chart-readout">
      <strong>{shown.date}</strong>
      {comparing ? (
        <>
          <span>
            {symbol} {price(shown.close)}
          </span>
          {compare && compareShown && (
            <span>
              {compare.symbol} {price(compareShown.close)}
            </span>
          )}
        </>
      ) : (
        <>
          <span>O {price(shown.open)}</span>
          <span>H {price(shown.high)}</span>
          <span>L {price(shown.low)}</span>
          <span>C {price(shown.close)}</span>
        </>
      )}
    </p>
  );
}
