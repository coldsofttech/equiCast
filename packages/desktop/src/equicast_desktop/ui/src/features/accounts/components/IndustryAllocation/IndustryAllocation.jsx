import './IndustryAllocation.css';
import { useId, useState } from 'react';
import { BsChevronDown } from 'react-icons/bs';
import { SectorAllocation } from '../../../../shared/components/SectorAllocation/SectorAllocation.jsx';
import { percentText } from '../../../../utils/percent.js';
import { ConcentrationSummary } from '../ConcentrationSummary/ConcentrationSummary.jsx';
import { ProBadge } from '../../../../shared/components/ProBadge/ProBadge.jsx';
import { ProNote } from '../../../../shared/components/ProNote/ProNote.jsx';
import { industryRows } from './industryRows.js';

const TITLE = 'Industry allocation';

/**
 * The industries of directly held stocks, for all sectors or one. Hidden without direct stocks, and
 * locked without the Pro add-on.
 * @param {object} props
 * @param {import('../../../../api/accounts/pieAllocation.js').SectorAllocationData} props.data
 */
export function IndustryAllocation({ data }) {
  const [sector, setSector] = useState('');
  const id = useId();
  if (!data.coverage?.direct) return null;
  if (data.pro_locked) {
    return (
      <SectorAllocation
        title={TITLE}
        badge={<ProBadge locked />}
        sectors={[]}
        footer={<ProNote>the industries of the stocks you hold directly.</ProNote>}
      />
    );
  }
  const { industries } = data;
  if (!industries?.sectors.length) return null;
  const chosen = industries.sectors.find(({ name }) => name === sector);
  return (
    <SectorAllocation
      title={TITLE}
      badge={<ProBadge />}
      sectors={chosen ? chosen.industries : industryRows(industries.sectors)}
      header={
        <div className="industry-allocation__header">
          <p>
            Covers {percentText(industries.concentration.coverage)} of your value: stocks held
            directly only.
          </p>
          <label htmlFor={id}>Sector</label>
          <span className="industry-allocation__select">
            <select
              id={id}
              value={chosen ? sector : ''}
              onChange={(e) => setSector(e.target.value)}
            >
              <option value="">All sectors</option>
              {industries.sectors.map(({ name }) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
            <BsChevronDown aria-hidden="true" />
          </span>
        </div>
      }
      footer={
        <ConcentrationSummary title="Industries" data={industries.concentration} badges={false} />
      }
    />
  );
}
