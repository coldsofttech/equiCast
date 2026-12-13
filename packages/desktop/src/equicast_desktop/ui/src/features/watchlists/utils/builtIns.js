// What the built-in lists are called and how each is shown. The API says what is in them.

export const PERIODS = new Map([
  ['day', 'Day'],
  ['1w', '1W'],
  ['1m', '1M'],
  ['1y', '1Y'],
]);

const CHANGE_COLUMNS = new Map([
  ['day', 'change_day_pct'],
  ['1w', 'change_1w_pct'],
  ['1m', 'change_1m_pct'],
  ['1y', 'change_1y_pct'],
]);

/**
 * `periods` marks a list ranked by change, `byAccount` one that can be narrowed to an account and
 * `column` the figure a list is ranked by. `pro` marks a list that needs Pro.
 *
 * @typedef {{ name: string, description: string, empty: string, periods?: boolean,
 *   byAccount?: boolean, column?: string, pro?: boolean }} BuiltIn
 */
export const BUILT_INS = new Map(
  /** @type {[string, BuiltIn][]} */ ([
    [
      'holdings',
      {
        name: 'Your holdings',
        description: 'Everything you hold, once each, across your accounts and pies.',
        empty: 'Securities you hold show here.',
      },
    ],
    [
      'markets',
      {
        name: 'Global markets',
        description: 'Major indices, currency pairs and commodity futures, as each is quoted.',
        empty: 'The markets could not be read.',
        column: 'change_day_pct',
      },
    ],
    [
      'winners',
      {
        name: 'Top winners',
        description: 'Top {limit} risers.',
        empty: 'Nothing rose, or the Screener has no data yet.',
        periods: true,
      },
    ],
    [
      'losers',
      {
        name: 'Top losers',
        description: 'Top {limit} fallers.',
        empty: 'Nothing fell, or the Screener has no data yet.',
        periods: true,
      },
    ],
    [
      'movers',
      {
        name: 'Your movers',
        description: 'Your holdings, ranked by how much they have moved.',
        empty: 'Securities you hold show here.',
        periods: true,
        byAccount: true,
      },
    ],
    [
      'high',
      {
        name: 'Near 52-week high',
        description: 'Top {limit} near their 52-week high.',
        empty: 'Nothing is near its high, or no history is downloaded yet.',
        column: 'week52',
      },
    ],
    [
      'low',
      {
        name: 'Near 52-week low',
        description: 'Top {limit} near their 52-week low.',
        empty: 'Nothing is near its low, or no history is downloaded yet.',
        column: 'week52',
      },
    ],
    [
      'yield',
      {
        name: 'High dividend yield',
        description: 'Top {limit} dividend yields.',
        empty: 'The Screener has no data yet.',
        column: 'dividend_yield',
      },
    ],
    [
      'ex-dividend',
      {
        name: 'Ex-dividend soon',
        description: 'Your holdings with a declared ex-dividend date in the next 30 days.',
        empty: 'None of your holdings has a declared date coming up.',
        column: 'ex_dividend_date',
        pro: true,
      },
    ],
  ]),
);

/** The column a list adds for what it is ranked by, if any. @param {BuiltIn} list @param {string} period */
export const rankColumn = (list, period) =>
  list.periods ? CHANGE_COLUMNS.get(period) : list.column;
