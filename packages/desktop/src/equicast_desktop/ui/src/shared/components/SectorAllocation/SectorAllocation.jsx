import './SectorAllocation.css';
import { useState } from 'react';
import { BarRow } from './BarRow.jsx';
import { SectorDetail } from './SectorDetail.jsx';

/**
 * @typedef {{name: string, percent: number, rounded_percent?: number | null,
 *   industries?: {name: string, percent: number, rounded_percent?: number | null}[],
 *   contributors?: {symbol: string, value: number, percent: number, via_fund: boolean}[]}} Group
 */

/** @param {Group} group */
const canOpen = (group) => Boolean(group.industries?.length || group.contributors?.length);

/**
 * A card of bars showing each group's share of a total, such as sectors, asset classes or market
 * cap bands. A group with contributors or industries can be clicked to show them.
 * @param {object} props
 * @param {Group[]} props.sectors In the order to show them.
 * @param {string} [props.title]
 * @param {import('react').ReactNode} [props.badge] Shown beside the title.
 * @param {(amount: number) => string} [props.money]
 * @param {import('react').ReactNode} [props.header] Shown above the bars.
 * @param {import('react').ReactNode} [props.footer] Shown under the bars.
 */
export function SectorAllocation({
  sectors,
  title = 'Sector allocation',
  money = String,
  badge,
  header,
  footer,
}) {
  const [selected, setSelected] = useState('');
  const drill = sectors.some(canOpen);
  const open = sectors.find((sector) => sector.name === selected && canOpen(sector));
  return (
    <section className="sector-allocation profile-card" aria-label={title}>
      <h3 className="sector-allocation__title">
        {title}
        {badge && <> {badge}</>}
      </h3>
      {header}
      <div className={`sector-allocation__body${open ? ' sector-allocation__body--split' : ''}`}>
        <div className="sector-allocation__rows">
          {sectors.map((sector) => (
            <BarRow
              key={sector.name}
              name={sector.name}
              percent={sector.percent}
              shown={sector.rounded_percent}
              selected={sector.name === selected}
              onSelect={
                canOpen(sector)
                  ? () => setSelected(sector.name === selected ? '' : sector.name)
                  : undefined
              }
            />
          ))}
        </div>
        {!drill ? null : open ? (
          <SectorDetail sector={open} money={money} />
        ) : (
          <p className="sector-allocation__hint sector-allocation__detail">
            Click a sector to see what is in it.
          </p>
        )}
      </div>
      {footer}
    </section>
  );
}
