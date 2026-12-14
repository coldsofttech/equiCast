"""Turns what the library returns for an import into the API's response models."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.imports import (
        CorporateAction,
        ImportInstrument,
        ImportPreview,
        InvalidRow,
        PlannedPosition,
        TradeRow,
    )

    from equicast_api._schemas._v1 import (
        ImportCorporateActionResponse,
        ImportInstrumentResponse,
        ImportInvalidRowResponse,
        ImportPositionResponse,
        ImportPreviewResponse,
        ImportTradeResponse,
    )


def _position(position: PlannedPosition) -> ImportPositionResponse:
    from equicast_api._schemas._v1 import ImportPositionResponse

    return ImportPositionResponse(
        ticker=position.ticker,
        add_quantity=position.add_quantity,
        add_average_price=position.add_average_price,
        quantity=position.quantity,
        average_price=position.average_price,
        existing=position.existing,
        pie_id=position.pie_id,
        currency=position.currency,
        fx_rate=position.fx_rate,
        original_price=position.original_price,
    )


def _trade(row: TradeRow) -> ImportTradeResponse:
    from equicast.imports import cost_price

    from equicast_api._schemas._v1 import ImportTradeResponse

    return ImportTradeResponse(
        row_number=row.row_number,
        trade_date=row.trade_date,
        ticker=row.ticker,
        side=row.side,
        no_of_shares=row.no_of_shares,
        price=row.price,
        currency=row.currency,
        fx_rate=row.fx_rate,
        fx_rate_date=row.fx_rate_date,
        average_price=cost_price(row),
        sdrt=row.sdrt,
        fx_fee=row.fx_fee,
    )


def _instrument(instrument: ImportInstrument) -> ImportInstrumentResponse:
    from equicast_api._schemas._v1 import ImportInstrumentResponse

    return ImportInstrumentResponse(
        source_ticker=instrument.source_ticker,
        isin=instrument.isin,
        currency=instrument.currency,
        symbol=instrument.symbol,
        match=instrument.match,
        candidates=instrument.candidates,
        rows=instrument.rows,
        name=instrument.name,
        instrument_type=instrument.instrument_type,
    )


def _corporate_action(action: CorporateAction) -> ImportCorporateActionResponse:
    from equicast_api._schemas._v1 import ImportCorporateActionResponse

    return ImportCorporateActionResponse(
        row_number=action.row_number, ticker=action.ticker, action=action.action
    )


def _invalid(row: InvalidRow) -> ImportInvalidRowResponse:
    from equicast_api._schemas._v1 import ImportInvalidRowResponse

    return ImportInvalidRowResponse(row_number=row.row_number, ticker=row.ticker, reason=row.reason)


def _preview_response(preview: ImportPreview) -> ImportPreviewResponse:
    from equicast_api._schemas._v1 import ImportPieResponse, ImportPreviewResponse

    return ImportPreviewResponse(
        import_id=preview.import_id,
        source=preview.source,
        kind=preview.kind,
        positions=[_position(position) for position in preview.positions],
        trades=[_trade(row) for row in preview.trades],
        duplicates=[_trade(row) for row in preview.duplicates],
        invalid_rows=[_invalid(row) for row in preview.invalid_rows],
        instruments=[_instrument(instrument) for instrument in preview.instruments],
        skipped=preview.skipped,
        corporate_actions=[_corporate_action(action) for action in preview.corporate_actions],
        notes=preview.notes,
        already_imported=preview.already_imported,
        pies=[ImportPieResponse(id=pie_id, name=name) for pie_id, name in preview.pies],
    )
