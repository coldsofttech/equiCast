import './SectorBreakdown.css';
import { SectorAllocation } from '../../../../shared/components/SectorAllocation/SectorAllocation.jsx';
import { percentText } from '../../../../utils/percent.js';
import { useSectorBreakdown } from '../../hooks/useSectorBreakdown.js';
import { ConcentrationSummary } from '../ConcentrationSummary/ConcentrationSummary.jsx';
import { IndustryAllocation } from '../IndustryAllocation/IndustryAllocation.jsx';
import { ProNote } from '../../../../shared/components/ProNote/ProNote.jsx';
import { SectorCoverage } from '../SectorCoverage/SectorCoverage.jsx';

/** @typedef {import('../../../../api/accounts/pieAllocation.js').SectorAllocationData} SectorData */

/**
 * The sectors with the holdings and industries behind each, which come apart as they are Pro.
 * @param {SectorData} data
 */
const withDetails = (data) =>
  data.sectors.map((sector) => ({
    ...sector,
    contributors: data.contributors?.find(({ sector: name }) => name === sector.name)?.contributors,
    industries: data.industries?.sectors.find(({ name }) => name === sector.name)?.industries,
  }));

/**
 * @param {object} props
 * @param {SectorData} props.data
 * @param {(amount: number) => string} props.money
 */
function Footer({ data, money }) {
  const { coverage, as_of: asOf, stale, pro_locked: locked } = data;
  return (
    <>
      <div className="sector-breakdown__summary">
        <ConcentrationSummary title="Sectors" data={data.sector_concentration} />
        {coverage && data.total > 0 && (
          <p className="sector-breakdown__note">
            {percentText(coverage.direct + coverage.funds)} of your value is classified into
            sectors.
          </p>
        )}
        <SectorCoverage data={data} money={money} />
        {asOf && (
          <p className="sector-breakdown__note sector-breakdown__as-of">
            Fund data fetched {asOf}.{stale && ' It may be out of date.'}
          </p>
        )}
      </div>
      {locked && <ProNote>concentration measures and what is in each sector.</ProNote>}
    </>
  );
}

/**
 * The sector card of a pie or an account, with the industry card under it.
 * @param {object} props
 * @param {() => Promise<SectorData>} props.load It must change identity to reload.
 * @param {(amount: number) => string} props.money
 */
export function SectorBreakdown({ load, money }) {
  const { data, failed } = useSectorBreakdown(load);
  if (!data) {
    return (
      <SectorAllocation
        sectors={[]}
        footer={
          <p className="sector-breakdown__note" role={failed ? 'alert' : 'status'}>
            {failed ? 'Could not load the sector allocation.' : 'Loading sectors…'}
          </p>
        }
      />
    );
  }
  const empty = data.sectors.length === 0 && !(data.total > 0 || data.unclassified?.length);
  return (
    <>
      <SectorAllocation
        sectors={withDetails(data)}
        footer={
          empty ? (
            <p className="sector-breakdown__note">No holdings to break down yet.</p>
          ) : (
            <Footer data={data} money={money} />
          )
        }
      />
      <IndustryAllocation data={data} />
    </>
  );
}
