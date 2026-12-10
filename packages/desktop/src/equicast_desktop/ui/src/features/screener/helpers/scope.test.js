import { describe, expect, it } from 'vitest';
import {
  SCOPE_FIELDS,
  describeDuration,
  fieldInfo,
  hidesSome,
  saveLabel,
  settingsWith,
  showAllLabel,
  summarize,
  toRequest,
  valueLabel,
} from './scope.js';

describe('fieldInfo', () => {
  it('knows every field and falls back to the first for an unknown one', () => {
    expect(fieldInfo('sector').label).toBe('Sector');
    expect(fieldInfo('sector').needsDetails).toBe(true);
    expect(fieldInfo('colour')).toBe(SCOPE_FIELDS[0]);
  });
});

describe('valueLabel', () => {
  it('names a region, a type and an exchange', () => {
    expect(valueLabel('region', 'gb')).toBe('United Kingdom');
    expect(valueLabel('region', 'zz')).toBe('ZZ');
    expect(valueLabel('type', 'ETF')).toBe('ETFs');
    expect(valueLabel('exchange', 'NMS')).toContain('NMS');
    expect(valueLabel('sector', 'Energy')).toBe('Energy');
  });
});

describe('toRequest', () => {
  it('leaves out rules with nothing chosen and the ids the panel keeps', () => {
    const draft = {
      everything: false,
      limit: 3000,
      growth_years: 5,
      rules: [
        { id: 1, field: 'region', values: ['us'] },
        { id: 2, field: 'type', values: [] },
      ],
    };
    expect(toRequest(draft)).toEqual({
      everything: false,
      limit: 3000,
      growth_years: 5,
      rules: [{ field: 'region', values: ['us'] }],
    });
  });
});

describe('describeDuration', () => {
  it.each([
    [10, 'under a minute'],
    [1200, '20 min'],
    [3600, '1 h'],
    [5400, '1 h 30 min'],
  ])('says %s seconds as %s', (seconds, text) => {
    expect(describeDuration(seconds)).toBe(text);
  });
});

describe('summarize and saveLabel', () => {
  const impact = { total: 29663, in_scope: 4200, to_download: 1150, seconds: 1200 };

  it('states what is covered and how long the download takes', () => {
    expect(summarize(impact)).toBe('4,200 of 29,663 securities · about 20 min first download');
  });

  it('says nothing is to download when everything has been looked up', () => {
    expect(summarize({ ...impact, to_download: 0 })).toBe(
      '4,200 of 29,663 securities · nothing new to download',
    );
  });

  it('counts while the numbers are not known', () => {
    expect(summarize(null)).toBe('Counting…');
  });

  it('says what saving does', () => {
    expect(saveLabel(impact)).toBe('Save and download 1,150 new securities');
    expect(saveLabel({ ...impact, to_download: 1 })).toBe('Save and download 1 new security');
    expect(saveLabel({ ...impact, to_download: 0 })).toBe('Save');
    expect(saveLabel(null)).toBe('Save');
  });
});

describe('settingsWith', () => {
  it('carries the settings the route needs and the Screener choice', () => {
    const user = {
      currency: 'USD',
      transaction_type: 'average_cost',
      tax_residency: 'UK',
      income_tax_band: 'basic',
    };

    expect(settingsWith(user, true)).toEqual({
      currency: 'USD',
      transaction_type: 'average_cost',
      tax_residency: 'UK',
      income_tax_band: 'basic',
      news_days: 30,
      market_provider: 'yahoo_finance',
      live_refresh_minutes: 5,
      default_period: 'MAX',
      screener_show_all: true,
    });
  });

  it('keeps the choices the user has made', () => {
    const user = {
      currency: 'GBP',
      transaction_type: 'x',
      tax_residency: 'UK',
      income_tax_band: 'higher',
      news_days: 7,
      market_provider: 'p',
      live_refresh_minutes: 15,
      default_period: '1Y',
    };

    expect(settingsWith(user, false)).toMatchObject({
      news_days: 7,
      market_provider: 'p',
      live_refresh_minutes: 15,
      default_period: '1Y',
      screener_show_all: false,
    });
  });
});

describe('showAllLabel', () => {
  it('counts the securities with a thousands separator', () => {
    expect(showAllLabel(29663)).toBe(`Show all ${(29663).toLocaleString()} (price only)`);
  });
});

describe('hidesSome', () => {
  it('is true only when some, not all or none, of the securities are in scope', () => {
    expect(hidesSome({ ready: 100, in_scope: 40 })).toBe(true);
    expect(hidesSome({ ready: 100, in_scope: 100 })).toBe(false);
    expect(hidesSome({ ready: 100, in_scope: 0 })).toBe(false);
    expect(hidesSome({ ready: 100 })).toBe(false);
    expect(hidesSome(null)).toBe(false);
  });
});
