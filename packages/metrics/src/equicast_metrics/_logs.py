"""The metrics package's logger; the application decides where its records go."""

import logging

_logger = logging.getLogger("equicast.metrics")
_logger.addHandler(logging.NullHandler())
