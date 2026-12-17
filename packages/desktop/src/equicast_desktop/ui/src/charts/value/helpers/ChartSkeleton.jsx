import './ChartSkeleton.css';
import { SkeletonBlock } from '../../../shared/components/SkeletonBlock/SkeletonBlock.jsx';

const PERIODS = [0, 1, 2, 3, 4, 5, 6, 7];

/**
 * A small card that looks like the chart (view and period pills above a faint plot area) while its
 * prices load, so the page does not jump when the chart arrives.
 *
 * @param {object} props
 * @param {string} [props.label] What is loading, read out to assistive technology.
 */
export function ChartSkeleton({ label = 'Loading chart…' }) {
  return (
    <section className="chart-card chart-skeleton" role="status" aria-busy="true">
      <span className="visually-hidden">{label}</span>
      <div className="chart-skeleton__toolbar" aria-hidden="true">
        {PERIODS.map((period) => (
          <SkeletonBlock key={period} width="2.6rem" height="1.6rem" radius="999px" />
        ))}
      </div>
      <div className="chart-skeleton__plot skeleton-block" aria-hidden="true" />
    </section>
  );
}
