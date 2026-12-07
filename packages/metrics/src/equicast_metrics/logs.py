"""The metrics package's logger; the application decides where its records go."""

import logging

logger = logging.getLogger("equicast.metrics")
logger.addHandler(logging.NullHandler())
