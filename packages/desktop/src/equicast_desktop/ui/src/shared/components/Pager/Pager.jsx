import './Pager.css';
import config from '../../../config/config.js';

const { pageSizes } = config.imports;

/**
 * Previous and Next buttons with the page number, and optionally a rows-per-page choice at the
 * right. Left out when there is only one page, unless a larger page size was picked, so the
 * reader can still go back.
 *
 * @param {{ page: number, pages: number, onPage: (page: number) => void,
 *   pageSize?: number, onPageSize?: (size: number) => void, label?: string }} props
 * `label` names the navigation, and must differ between pagers on one page.
 */
export function Pager({ page, pages, onPage, pageSize, onPageSize, label = 'Pages' }) {
  const sizable = Boolean(onPageSize) && pageSize !== undefined;
  if (pages <= 1 && !(sizable && pageSize !== pageSizes[0])) return null;
  return (
    <nav className="pager" aria-label={label}>
      <span className="pager-pages">
        <button type="button" disabled={page === 0} onClick={() => onPage(page - 1)}>
          Previous
        </button>
        <span className="muted">
          Page {page + 1} of {pages}
        </span>
        <button type="button" disabled={page + 1 >= pages} onClick={() => onPage(page + 1)}>
          Next
        </button>
      </span>
      {sizable && (
        <label className="pager-size">
          <span className="muted">Rows per page</span>
          <select value={pageSize} onChange={(event) => onPageSize?.(Number(event.target.value))}>
            {pageSizes.map((size) => (
              <option key={size} value={size}>
                {size}
              </option>
            ))}
          </select>
        </label>
      )}
    </nav>
  );
}
