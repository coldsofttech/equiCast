import config from '../../../../config/config.json';
import { profitClass } from '../../../../utils/profit.js';

const PERCENT_DECIMALS = config.format.percentDecimals;

/** A change in percent, coloured by its direction. @param {{ value?: number | null }} props */
export function PercentCell({ value }) {
  if (value == null) return <td className="num">—</td>;
  return (
    <td className={`num ${profitClass(value)}`}>
      {`${value >= 0 ? '+' : ''}${value.toFixed(PERCENT_DECIMALS)}%`}
    </td>
  );
}
