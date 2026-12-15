import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { previewImport } from '../../../api/accounts/index.js';
import { countEntries } from '../../../utils/countEntries.js';

/**
 * The generic reader for a file: the header tells a trades file (date, type) from a positions file.
 * @param {string} content
 */
function genericSource(content) {
  const header = content.replace(/^\uFEFF/, '').split(/\r?\n/, 1)[0] ?? '';
  const columns = header.split(',').map((name) => name.trim().toLowerCase());
  return columns.includes('date') && columns.includes('type') ? 'trades' : 'average_price';
}

/** @param {Record<string, number> | undefined} skipped */
function nothingToImport(skipped) {
  const others = Object.entries(skipped ?? {}).map(([action, count]) => `${count} ${action}`);
  const found = others.length ? ` It only has: ${others.join(', ')}.` : '';
  return `The file has no trades or positions to import.${found}`;
}

/**
 * Pick a CSV for an account, parse it, and open the review page.
 *
 * Render `<input {...inputProps} />` (hidden), `<ImportSourcePicker {...pickerProps} />` and
 * `<ImportProgress {...progressProps} />` once, then call `start(account)` from a button: it asks for the kind of file (detect from file,
 * generic or Trading 212), then opens the file chooser.
 *
 */
export function useImportFile() {
  const navigate = useNavigate();
  const input = useRef(/** @type {HTMLInputElement | null} */ (null));
  const account = useRef(/** @type {{ id: number, name: string } | null} */ (null));
  const source = useRef('auto');
  const [picking, setPicking] = useState(false);
  const [run, setRun] = useState(
    /** @type {null | { id: string, fileName: string, entries: number,
     *   outcome?: 'error' | 'empty', message?: string }} */ (null),
  );
  const abort = useRef(/** @type {AbortController | null} */ (null));

  // Leaving the page cancels, so a late answer never pulls the reader to the review page.
  useEffect(() => () => abort.current?.abort(), []);

  /** @param {{ id: number, name: string }} chosen */
  function start(chosen) {
    account.current = chosen;
    setPicking(true);
  }

  /** @param {string} kind */
  function select(kind) {
    source.current = kind;
    setPicking(false);
    input.current?.click();
  }

  /** @param {import('react').ChangeEvent<HTMLInputElement>} event */
  async function choose(event) {
    const file = event.target.files?.[0];
    event.target.value = '';
    const target = account.current;
    if (!file || !target) return;
    const controller = new AbortController();
    abort.current = controller;
    const shown = { id: crypto.randomUUID(), fileName: file.name, entries: 0 };
    setRun(shown);
    try {
      const content = await file.text();
      shown.entries = countEntries(content);
      setRun({ ...shown });
      const preview = await previewImport(
        target.id,
        {
          source: source.current === 'generic' ? genericSource(content) : source.current,
          content,
          progress_id: shown.id,
        },
        controller.signal,
      );
      if (controller.signal.aborted) return;
      if (preview.instruments?.length === 0 && !preview.invalid_rows?.length) {
        setRun({ ...shown, outcome: 'empty', message: nothingToImport(preview.skipped) });
        return;
      }
      setRun(null);
      navigate('/import/review', {
        state: { preview, accountId: target.id, accountName: target.name, fileName: file.name },
      });
    } catch (err) {
      if (controller.signal.aborted) return;
      const message = err instanceof Error ? err.message : String(err);
      setRun({ ...shown, outcome: 'error', message: message[0]?.toUpperCase() + message.slice(1) });
    }
  }

  function close() {
    abort.current?.abort();
    setRun(null);
  }

  return {
    start,
    busy: run !== null && !run.outcome,
    progressProps: { run, onClose: close },
    pickerProps: { open: picking, onSelect: select, onClose: () => setPicking(false) },
    inputProps: {
      ref: input,
      type: /** @type {const} */ ('file'),
      accept: '.csv,text/csv',
      'aria-label': 'CSV file',
      hidden: true,
      onChange: choose,
    },
  };
}
