import { useEffect, useState } from 'react';
import { importProgress } from '../api/accounts/index.js';
import config from '../config/config.json';

/**
 * Follow a running import preview, with the time the current stage has left at its speed so far.
 *
 * @param {string | null} progressId Null when nothing is running.
 * @returns {{ stage: string, done: number, total: number, secondsLeft: number | null }}
 */
export function useImportProgress(progressId) {
  /** The latest answer, and the run it belongs to, so a new run never shows the last one's. */
  const [latest, setLatest] = useState({ id: null, progress: START });

  useEffect(() => {
    if (!progressId) return undefined;
    let current = true;
    let timer;
    /** The first answer seen of the stage, to measure its speed from. */
    let first = null;
    async function poll() {
      try {
        const { stage, done, total } = await importProgress(progressId);
        if (!current) return;
        const now = Date.now();
        if (first?.stage !== stage) first = { stage, done, at: now };
        const finished = done - first.done;
        const secondsLeft =
          finished > 0 ? Math.ceil(((total - done) * (now - first.at)) / finished / 1000) : null;
        setLatest({ id: progressId, progress: { stage, done, total, secondsLeft } });
      } catch {
        // Progress is only a courtesy: the preview itself reports what went wrong.
      }
      if (current) timer = setTimeout(poll, config.imports.progressPollMs);
    }
    poll();
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [progressId]);

  return progressId && latest.id === progressId ? latest.progress : START;
}

const START = { stage: 'reading', done: 0, total: 0, secondsLeft: null };
