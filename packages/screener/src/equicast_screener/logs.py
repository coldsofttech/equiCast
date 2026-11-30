"""The screener's logger; the application decides where its records go."""

import logging

logger = logging.getLogger("equicast.screener")
logger.addHandler(logging.NullHandler())
