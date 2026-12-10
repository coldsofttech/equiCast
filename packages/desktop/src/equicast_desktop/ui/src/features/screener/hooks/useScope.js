import { useCallback, useEffect, useRef, useState } from 'react';
import config from '../../../config/config.json';
import {
  getScreenerScope,
  getScreenerScopeOptions,
  previewScreenerScope,
  saveScreenerScope,
} from '../../../api/screener/index.js';
import { toRequest } from '../helpers/scope.js';

const DEBOUNCE_MS = config.screener.scope.debounceMs;

/** @param {unknown} err */
const messageOf = (err) => (err instanceof Error ? err.message : String(err));

/**
 * The scope being edited: what is saved, the draft, the choices each field offers and what the
 * draft would cover. Returns the draft with ways to change it, and `save`, which resolves to
 * whether it was saved.
 */
export function useScope() {
  const [draft, setDraft] = useState(
    /** @type {{everything: boolean, rules: {id: number, field: string, values: string[]}[], limit: number | null, growth_years: number} | null} */ (
      null
    ),
  );
  const [options, setOptions] = useState(
    /** @type {{total: number, details_ready: boolean, fields: {field: string, values: {value: string, count: number}[]}[]} | null} */ (
      null
    ),
  );
  const [impact, setImpact] = useState(
    /** @type {{total: number, in_scope: number, to_download: number, seconds: number} | null} */ (
      null
    ),
  );
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const nextId = useRef(0);

  useEffect(() => {
    let current = true;
    Promise.all([getScreenerScope(), getScreenerScopeOptions()])
      .then(([scope, found]) => {
        if (!current) return;
        setOptions(found);
        setDraft({
          everything: scope.everything,
          limit: scope.limit,
          growth_years: scope.growth_years,
          rules: scope.rules.map((/** @type {{field: string, values: string[]}} */ rule) => ({
            ...rule,
            id: nextId.current++,
          })),
        });
      })
      .catch((err) => current && setError(messageOf(err)));
    return () => {
      current = false;
    };
  }, []);

  useEffect(() => {
    if (!draft) return undefined;
    let current = true;
    const request = toRequest(draft);
    const timer = setTimeout(() => {
      previewScreenerScope(request)
        .then((found) => {
          if (current) setImpact(found);
        })
        .catch((err) => current && setError(messageOf(err)));
    }, DEBOUNCE_MS);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [draft]);

  const change = useCallback(
    /** @param {(current: NonNullable<typeof draft>) => NonNullable<typeof draft>} update */
    (update) => {
      setError('');
      setDraft((current) => (current ? update(current) : current));
    },
    [],
  );

  /** @param {boolean} everything */
  const setEverything = (everything) => change((current) => ({ ...current, everything }));

  /** @param {number | null} limit */
  const setLimit = (limit) => change((current) => ({ ...current, limit }));

  /** @param {number} growth_years */
  const setGrowthYears = (growth_years) => change((current) => ({ ...current, growth_years }));

  /** @param {string} field */
  const addRule = (field) =>
    change((current) => ({
      ...current,
      rules: [...current.rules, { id: nextId.current++, field, values: [] }],
    }));

  /** @param {number} id */
  const removeRule = (id) =>
    change((current) => ({ ...current, rules: current.rules.filter((rule) => rule.id !== id) }));

  /**
   * @param {number} id
   * @param {Partial<{field: string, values: string[]}>} changes
   */
  const updateRule = (id, changes) =>
    change((current) => ({
      ...current,
      rules: current.rules.map((rule) => (rule.id === id ? { ...rule, ...changes } : rule)),
    }));

  const save = useCallback(async () => {
    if (!draft) return false;
    setSaving(true);
    setError('');
    try {
      await saveScreenerScope(toRequest(draft));
      return true;
    } catch (err) {
      setError(messageOf(err));
      return false;
    } finally {
      setSaving(false);
    }
  }, [draft]);

  return {
    draft,
    options,
    impact,
    error,
    saving,
    setEverything,
    setLimit,
    setGrowthYears,
    addRule,
    removeRule,
    updateRule,
    save,
  };
}
