"""What the pie routes document for each error status."""

from typing import Any

from fastapi import status

_ACCOUNT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}
_CREATE_ERRORS: dict[int | str, dict[str, Any]] = {
    **_ACCOUNT_ERRORS,
    status.HTTP_409_CONFLICT: {"description": "The account already has a pie with this name."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid pie details."},
}


_PIE_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or pie."},
}
_REPLACE_ERRORS: dict[int | str, dict[str, Any]] = {
    **_PIE_ERRORS,
    status.HTTP_409_CONFLICT: {
        "description": "A holding left out still has a quantity; export it first."
    },
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": "Invalid allocations: duplicates, out of range, or not totalling 100%."
    },
}

_MOVE_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account, pie or holding."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": "Invalid percentage, or no quantity to move."
    },
}
