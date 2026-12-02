"""CUB REST API client (v1.31)."""

from ..spec import load_spec
from .base import CubClient
from .transport import DEFAULT_BASE_URL

__all__ = ["CubClient", "DEFAULT_BASE_URL", "load_spec"]
