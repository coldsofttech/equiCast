import { useEffect, useState } from 'react';
import config from '../../../config/config.json';
import { getTickerRequest } from '../../../api/instruments/index.js';
import {
  getScreenerCategories,
  getScreenerExchanges,
  getScreenerFamilies,
  getScreenerIndustries,
  getScreenerSectors,
  screenMarket,
} from '../../../api/screener/index.js';
import { toParams, typeInfo } from '../helpers/screenerFilters.js';

const DEBOUNCE_MS = config.screener.debounceMs;

/**
 * What the Screener lists for the filters, sort and page, and the choices its filters offer.
 * `busy` is true while the answer for the latest request is still on its way.
 * @param {object} args
 * @param {Record<string, string>} args.filters
 * @param {{ key: string, ascending: boolean }} args.sort
 * @param {number} args.page
 * @param {{ state?: string, done?: number, last_completed?: string | null } | null} [args.status]
 * @param {boolean} [args.inScopeOnly] List only the securities in the user's scope.
 */
export function useScreenerData({ filters, sort, page, status, inScopeOnly = false }) {
  // The exchanges of what is being screened, with the type and region they were fetched for.
  const [exchanges, setExchanges] = useState({ key: '', list: [] });
  // The sectors of stocks, and the industries of the chosen sector (all of them if none is).
  const [sectors, setSectors] = useState([]);
  const [industries, setIndustries] = useState({ sector: '', list: [] });
  // The fund families of the chosen type's ETFs or funds.
  const [families, setFamilies] = useState({ type: '', list: [] });
  const [categories, setCategories] = useState({ type: '', list: [] });
  // What the last request returned, with the request it answered; a different request is pending.
  const [settled, setSettled] = useState(
    /** @type {{ key: string, body: { rows: any[], total: number } | null, error: string, requestUrl: string }} */ ({
      key: '',
      body: null,
      error: '',
      requestUrl: '',
    }),
  );
  const info = typeInfo(filters.type);
  const exchangeKey = `${filters.type}|${filters.region}`;
  const params = toParams(filters, sort, page, inScopeOnly).toString();
  // New figures arrive while a refresh runs and when it ends, so the page is asked for again.
  const dataVersion = status?.state === 'running' ? status.done : (status?.last_completed ?? '');

  useEffect(() => {
    if (!info.exchange) return undefined;
    let current = true;
    getScreenerExchanges(filters.type, filters.region)
      .then((list) => {
        if (current) setExchanges({ key: exchangeKey, list });
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [exchangeKey, dataVersion, filters.type, filters.region, info.exchange]);

  useEffect(() => {
    if (!info.valuation) return undefined;
    let current = true;
    getScreenerSectors()
      .then((list) => {
        if (current) setSectors(list);
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [dataVersion, info.valuation]);

  useEffect(() => {
    if (!info.valuation) return undefined;
    let current = true;
    getScreenerIndustries(filters.sector)
      .then((list) => {
        if (current) setIndustries({ sector: filters.sector, list });
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [dataVersion, info.valuation, filters.sector]);

  useEffect(() => {
    if (!info.fund) return undefined;
    let current = true;
    getScreenerFamilies(filters.type)
      .then((list) => {
        if (current) setFamilies({ type: filters.type, list });
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [dataVersion, info.fund, filters.type]);

  useEffect(() => {
    if (!info.fund) return undefined;
    let current = true;
    getScreenerCategories(filters.type)
      .then((list) => {
        if (current) setCategories({ type: filters.type, list });
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [dataVersion, info.fund, filters.type]);

  useEffect(() => {
    let current = true;
    const timer = setTimeout(() => {
      const query = new URLSearchParams(params);
      screenMarket(query)
        .then(async (body) => {
          // Nothing matched a name or ticker, so offer to ask the community to add it.
          const text = query.get('q');
          const requestUrl =
            body.total === 0 && text
              ? await getTickerRequest(text, query.get('type') ?? undefined)
                  .then((request) => request.url)
                  .catch(() => '')
              : '';
          if (current) setSettled({ key: params, body, error: '', requestUrl });
        })
        .catch((err) => {
          if (current) setSettled({ key: params, body: null, error: err.message, requestUrl: '' });
        });
    }, DEBOUNCE_MS);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [params, dataVersion]);

  return {
    busy: settled.key !== params,
    rows: settled.body?.rows ?? [],
    total: settled.body?.total ?? 0,
    error: settled.error,
    requestUrl: settled.requestUrl,
    exchanges: exchanges.key === exchangeKey ? exchanges.list : [],
    sectors,
    industries: industries.sector === filters.sector ? industries.list : [],
    families: families.type === filters.type ? families.list : [],
    categories: categories.type === filters.type ? categories.list : [],
  };
}
