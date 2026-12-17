import { useState } from 'react';
import { ImportAccordion } from '../ImportAccordion/ImportAccordion.jsx';
import { InstrumentTable } from '../InstrumentTable/InstrumentTable.jsx';
import { LeftOutTable } from '../LeftOutTable/LeftOutTable.jsx';
import { SkippedTable } from '../SkippedTable/SkippedTable.jsx';

/**
 * The sections below the positions: the symbol chosen for each ticker, the rows that are not
 * trades, and the rows left out.
 *
 * @param {{ instruments: object[], symbols: Record<string, string>,
 *   onSymbol: (ticker: string, symbol: string) => void, pies: { id: number, name: string }[],
 *   destinations: Record<string, number>, onDestination: (ticker: string, pieId: number) => void,
 *   skipped: [string, number][], invalid: object[], leftOut: object[],
 *   errorSort: { key: string, ascending: boolean }, onErrorSort: (key: string) => void }} props
 */
export function ExtraSections({
  instruments,
  symbols,
  onSymbol,
  pies,
  destinations,
  onDestination,
  skipped,
  invalid,
  leftOut,
  errorSort,
  onErrorSort,
}) {
  const [instrumentsOpen, setInstrumentsOpen] = useState(true);
  const [skippedOpen, setSkippedOpen] = useState(false);
  const [leftOutOpen, setLeftOutOpen] = useState(true);
  return (
    <>
      {instruments.length > 0 && (
        <ImportAccordion
          id="import-instruments"
          title="Instruments"
          count={instruments.length}
          open={instrumentsOpen}
          onToggle={() => setInstrumentsOpen((open) => !open)}
        >
          <p className="muted">
            Each ticker in your file is matched to a market symbol. Correct a wrong one or fill in a
            missing one; an instrument with no symbol is left out. Your choices are remembered for
            the next import. Pick a pie to import an instrument into it instead of the account; it
            starts at a 0% target, so set its target in the pie.
          </p>
          <InstrumentTable
            instruments={instruments}
            symbols={symbols}
            onChange={onSymbol}
            pies={pies}
            destinations={destinations}
            onDestination={onDestination}
          />
        </ImportAccordion>
      )}

      {skipped.length > 0 && (
        <ImportAccordion
          id="import-skipped"
          title="Not trades"
          count={skipped.reduce((sum, [, rows]) => sum + rows, 0)}
          open={skippedOpen}
          onToggle={() => setSkippedOpen((open) => !open)}
        >
          <SkippedTable skipped={skipped} />
        </ImportAccordion>
      )}

      <ImportAccordion
        id="import-left-out"
        title="Left out"
        count={invalid.length}
        open={leftOutOpen}
        onToggle={() => setLeftOutOpen((open) => !open)}
      >
        {leftOut.length === 0 ? (
          <p className="muted">
            {invalid.length === 0 ? 'No rows were left out.' : 'No rows match.'}
          </p>
        ) : (
          <LeftOutTable rows={leftOut} sort={errorSort} onSort={onErrorSort} />
        )}
      </ImportAccordion>
    </>
  );
}
