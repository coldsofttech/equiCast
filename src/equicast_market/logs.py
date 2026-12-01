"""The market package's logger; the application decides where its records go."""

import logging

logger = logging.getLogger("equicast.market")
logger.addHandler(logging.NullHandler())
