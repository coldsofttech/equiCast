/**
 * What the reader does on the review: tick positions, and save the ticked ones.
 *
 * @param {{ chosen: Set<string>,
 *   setChosen: (update: (known: Set<string>) => Set<string>) => void,
 *   visible: { ticker: string }[], total: number, importId: string | undefined,
 *   edits: Record<string, string>, where: Record<string, number>,
 *   commit: (importId: string, tickers: string[] | null, mappings: Record<string, string>,
 *     destinations: Record<string, number>) => Promise<any>,
 *   setBusy: (busy: boolean) => void, setError: (message: string) => void,
 *   done: (saved: any) => void }} props
 */
export function useReviewActions({
  chosen,
  setChosen,
  visible,
  total,
  importId,
  edits,
  where,
  commit,
  setBusy,
  setError,
  done,
}) {
  /** @param {string} ticker */
  function toggle(ticker) {
    setChosen((current) => {
      const next = new Set(current);
      if (!next.delete(ticker)) next.add(ticker);
      return next;
    });
  }

  /** Tick every position that matches the filters, or untick them if they all are ticked. */
  function toggleVisible() {
    const every = visible.every((item) => chosen.has(item.ticker));
    setChosen((current) => {
      const next = new Set(current);
      for (const item of visible) {
        if (every) next.delete(item.ticker);
        else next.add(item.ticker);
      }
      return next;
    });
  }

  /** Save the ticked positions, then leave the review. */
  async function submit() {
    setError('');
    setBusy(true);
    try {
      const all = chosen.size === total;
      done(await commit(/** @type {string} */ (importId), all ? null : [...chosen], edits, where));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return { toggle, toggleVisible, submit };
}
