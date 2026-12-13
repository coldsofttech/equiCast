"""The market package's logger; the application decides where its records go."""

import logging

_logger = logging.getLogger("equicast.market")
_logger.addHandler(logging.NullHandler())
