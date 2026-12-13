"""The screener's logger; the application decides where its records go."""

import logging

_logger = logging.getLogger("equicast.screener")
_logger.addHandler(logging.NullHandler())
