"""Resolve tokens/clients for same-account and cross-account migrations."""

from __future__ import annotations

from ..client import CubClient
from .models import MigrationClients


def resolve_migration_tokens(
    *,
    from_token: str | None = None,
    to_token: str | None = None,
    default_token: str | None = None,
    cross_account: bool = False,
) -> tuple[str, str, bool]:
    """
    Resolve source/target tokens for migration.

    Same account (one token):
      - ``from_token`` or ``default_token`` used for both sides

    Cross account (two tokens):
      - ``from_token`` reads source profile
      - ``to_token`` writes target profile
      - When ``cross_account=True``, both must be provided explicitly
    """
    source = from_token or default_token
    if not source:
        raise ValueError(
            "Source token required: use --from-token, --token, CUB_FROM_TOKEN, or CUB_TOKEN"
        )

    if cross_account:
        if not to_token:
            raise ValueError(
                "Cross-account migration requires two tokens: --from-token and --to-token "
                "(or CUB_FROM_TOKEN and CUB_TO_TOKEN)"
            )
        target = to_token
        return source, target, True

    target = to_token or source
    return source, target, source != target


def clients_for_migration(
    *,
    from_token: str,
    from_profile: int | str,
    to_token: str,
    to_profile: int | str,
    base_url: str,
    timeout: float = 30.0,
) -> MigrationClients:
    """Build source/target clients. Use two different tokens for cross-account migration."""
    cross_account = from_token != to_token
    return MigrationClients(
        source=CubClient(
            token=from_token,
            profile=from_profile,
            base_url=base_url,
            timeout=timeout,
        ),
        target=CubClient(
            token=to_token,
            profile=to_profile,
            base_url=base_url,
            timeout=timeout,
        ),
        cross_account=cross_account,
    )
