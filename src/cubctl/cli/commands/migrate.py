"""`migrate`: copy data between profiles/accounts."""

from __future__ import annotations

import argparse
import os

from ...client import DEFAULT_BASE_URL
from ...config import (
    ACCOUNT_CHOICES,
    default_token as get_default_token,
    load_config,
)
from ..context import (
    run_with_errors,
    client_from_credentials,
    credentials_from_saved_account,
    print_json,
)


from ._migration_common import extras, migration_include, migration_progress


def _resolve_migration_endpoints(args: argparse.Namespace) -> tuple[str, str, str, str, bool]:
    """Return from_token, from_profile, to_token, to_profile, cross_account."""
    from ...migration import resolve_migration_tokens

    from_account = getattr(args, "from_account", None)
    to_account = getattr(args, "to_account", None)

    if from_account and to_account:
        if not args.from_profile:
            raise ValueError(
                "--from-profile is required (saved account default is the main profile, not named profiles)"
            )
        if not args.to_profile:
            raise ValueError("--to-profile is required")
        from_token, from_profile = credentials_from_saved_account(from_account, args.from_profile)
        to_token, to_profile = credentials_from_saved_account(to_account, args.to_profile)
        return from_token, from_profile, to_token, to_profile, from_token != to_token

    config = load_config()
    from_token, to_token, cross_account = resolve_migration_tokens(
        from_token=args.from_token or os.environ.get("CUB_FROM_TOKEN"),
        to_token=args.to_token or os.environ.get("CUB_TO_TOKEN"),
        default_token=args.token or os.environ.get("CUB_TOKEN") or get_default_token(),
        cross_account=getattr(args, "cross_account", False),
    )
    if not args.from_profile or not args.to_profile:
        raise ValueError("--from-profile and --to-profile are required")
    return from_token, str(args.from_profile), to_token, str(args.to_profile), cross_account


def _run(args: argparse.Namespace) -> int:
    from ...migration import (
        clients_for_migration,
        export_profile,
        import_export_file,
        load_export,
        migrate_profile,
        resolve_migration_tokens,
        save_export,
    )

    include_bookmarks, include_timeline, include_notifications = migration_include(args)
    merge = args.merge
    config = load_config()
    base_url = args.base_url or os.environ.get("CUB_BASE_URL") or config.get("base_url") or DEFAULT_BASE_URL
    reporter, on_progress = migration_progress(args)
    delay = getattr(args, "delay", 0.0) or 0.0
    quiet = getattr(args, "quiet", False)

    if args.action == "export":
        from_account = getattr(args, "from_account", None) or getattr(args, "account", None)
        if from_account:
            if not args.from_profile:
                raise ValueError(
                    "--from-profile is required (saved account default is the main profile, not named profiles)"
                )
            from_token, from_profile = credentials_from_saved_account(from_account, args.from_profile)
        else:
            from_token, _, _ = resolve_migration_tokens(
                from_token=args.from_token or os.environ.get("CUB_FROM_TOKEN"),
                to_token=None,
                default_token=args.token or os.environ.get("CUB_TOKEN") or get_default_token(),
                cross_account=False,
            )
            if not args.from_profile:
                raise ValueError("--from-profile is required")
            from_profile = str(args.from_profile)
        client = client_from_credentials(args, token=from_token, profile=from_profile)
        reporter.message(f"Exporting profile {from_profile}…")
        payload = export_profile(
            client,
            from_profile,
            include_notifications=include_notifications,
            extras=extras(args),
        )
        if args.output:
            save_export(args.output, payload)
            reporter.message(f"Exported to {args.output}")
        print_json(payload.get("summary") if quiet else payload, compact=quiet)
        return 0

    if args.action == "import":
        to_account = getattr(args, "to_account", None) or getattr(args, "account", None)
        if to_account:
            if not args.to_profile:
                raise ValueError("--to-profile is required")
            to_token, to_profile = credentials_from_saved_account(to_account, args.to_profile)
        else:
            _, to_token, _ = resolve_migration_tokens(
                from_token=None,
                to_token=args.to_token or os.environ.get("CUB_TO_TOKEN"),
                default_token=args.token or os.environ.get("CUB_TOKEN") or get_default_token(),
                cross_account=False,
            )
            if not args.to_profile:
                raise ValueError("--to-profile is required")
            to_profile = str(args.to_profile)
        if not args.input:
            raise ValueError("--input is required for import")
        client = client_from_credentials(args, token=to_token, profile=to_profile)
        payload = load_export(args.input)
        reporter.message(f"Importing into profile {to_profile}…")
        result = import_export_file(
            client,
            to_profile,
            payload,
            dry_run=args.dry_run,
            merge=merge,
            include_bookmarks=include_bookmarks,
            include_timeline=include_timeline,
            include_notifications=include_notifications,
            extras=extras(args),
            on_progress=on_progress,
            delay_seconds=delay,
        )
        print_json(result.to_dict(), compact=quiet)
        return 0

    if args.action == "run":
        from_token, from_profile, to_token, to_profile, cross_account = _resolve_migration_endpoints(args)
        clients = clients_for_migration(
            from_token=from_token,
            from_profile=from_profile,
            to_token=to_token,
            to_profile=to_profile,
            base_url=base_url,
            timeout=args.timeout,
        )
        reporter.message(
            "Cross-account migration" if cross_account else "Same-account migration"
        )
        reporter.message(f"{from_profile} → {to_profile}")
        result = migrate_profile(
            clients.source,
            from_profile,
            clients.target,
            to_profile,
            include_bookmarks=include_bookmarks,
            include_timeline=include_timeline,
            include_notifications=include_notifications,
            extras=extras(args),
            dry_run=args.dry_run,
            merge=merge,
            cross_account=clients.cross_account,
            delay_seconds=delay,
            on_progress=on_progress,
        )
        print_json(result.to_dict(), compact=quiet)
        return 0

    raise ValueError(f"Unknown migrate action: {args.action}")


def run(args: argparse.Namespace) -> int:
    return run_with_errors(lambda: _run(args))


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    migrate = sub.add_parser("migrate", help="Migrate bookmarks/timeline between profiles or accounts")
    mig = migrate.add_subparsers(dest="action", required=True)

    def _add_migration_args(parser: argparse.ArgumentParser, *, for_run: bool = False) -> None:
        parser.add_argument("--from-profile", help="Source profile ID")
        parser.add_argument("--to-profile", help="Target profile ID")
        parser.add_argument(
            "--from-token",
            help="Source account token (reads data). Env: CUB_FROM_TOKEN",
        )
        parser.add_argument(
            "--to-token",
            help="Target account token (writes data). Env: CUB_TO_TOKEN. "
            "Defaults to --from-token for same-account migration",
        )
        if for_run:
            parser.add_argument(
                "--from",
                dest="from_account",
                choices=list(ACCOUNT_CHOICES),
                metavar="SLOT",
                help="Source account slot: src or target",
            )
            parser.add_argument(
                "--to",
                dest="to_account",
                choices=list(ACCOUNT_CHOICES),
                metavar="SLOT",
                help="Target account slot: src or target",
            )
            parser.add_argument(
                "--cross-account",
                action="store_true",
                help="Require two explicit tokens (--from-token and --to-token)",
            )
        parser.add_argument(
            "--include",
            default="bookmarks,timeline",
            help="Comma-separated: bookmarks,timeline,notifications,history,collections,person,plugins,iptv",
        )
        parser.add_argument(
            "--merge",
            choices=["skip", "overwrite"],
            default="skip",
            help="skip existing items or overwrite them",
        )
        parser.add_argument("--dry-run", action="store_true", help="Simulate without writing")
        parser.add_argument("--progress", action="store_true", help="Print import progress to stderr")
        parser.add_argument("--quiet", action="store_true", help="Compact JSON output (export: summary only)")
        parser.add_argument(
            "--delay",
            type=float,
            default=0.0,
            help="Seconds between API writes during import (rate limiting)",
        )

    mig_run = mig.add_parser("run", parents=[auth_parent], help="Copy data from one profile to another")
    _add_migration_args(mig_run, for_run=True)

    mig_export = mig.add_parser("export", parents=[auth_parent], help="Export profile data to JSON")
    _add_migration_args(mig_export)
    mig_export.add_argument(
        "--from",
        dest="from_account",
        choices=list(ACCOUNT_CHOICES),
        metavar="SLOT",
        help="Source account slot: src or target",
    )
    mig_export.add_argument("-o", "--output", help="Write export to file")

    mig_import = mig.add_parser("import", parents=[auth_parent], help="Import profile data to JSON")
    _add_migration_args(mig_import)
    mig_import.add_argument(
        "--to",
        dest="to_account",
        choices=list(ACCOUNT_CHOICES),
        metavar="SLOT",
        help="Target account slot: src or target",
    )
    mig_import.add_argument("-i", "--input", required=True, help="Export JSON file")

    migrate.set_defaults(func=run)
