/**
 * Moves through the pages of a long list; nothing for a single page.
 * @param {{ page: number, pages: number, onPage: (page: number) => void }} props
 */
export function TablePager({ page, pages, onPage }) {
  if (pages <= 1) return null;
  return (
    <div className="watchlist-pages">
      <button
        type="button"
        className="button-outline"
        disabled={page === 0}
        onClick={() => onPage(page - 1)}
      >
        Previous
      </button>
      <span>
        Page {page + 1} of {pages}
      </span>
      <button
        type="button"
        className="button-outline"
        disabled={page === pages - 1}
        onClick={() => onPage(page + 1)}
      >
        Next
      </button>
    </div>
  );
}
