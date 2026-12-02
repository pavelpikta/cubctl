"""`backup`: JSON profile snapshots."""

from __future__ import annotations

import argparse
import sys

from ..context import (
    run_with_errors,
    client_from_args,
    print_json,
)


from ._migration_common import extras, migration_include


def _run(args: argparse.Namespace) -> int:
    from ...migration import (
        default_backup_path,
        export_profile,
        restore_profile,
        save_export,
    )

    client = client_from_args(args, require_auth=True)
    profile = client.profile
    if not profile:
        raise ValueError("profile required (--profile or --account src|target)")

    include_notifications = "notifications" in (args.include or "bookmarks,timeline,notifications")

    if args.action == "create":
        payload = export_profile(
            client,
            profile,
            include_notifications=include_notifications,
            extras=extras(args),
        )
        output = args.output or default_backup_path(
            profile,
            profile_name=(payload.get("account") or {}).get("profile_name"),
        )
        save_export(output, payload)
        print(f"Backup saved to {output}", file=sys.stderr)
        print_json({"file": output, "summary": payload.get("summary"), "account": payload.get("account")})
        return 0

    if args.action == "restore":
        if not args.input:
            raise ValueError("--input is required for restore")
        include_bookmarks, include_timeline, include_notifications = migration_include(args)
        result = restore_profile(
            client,
            profile,
            args.input,
            dry_run=args.dry_run,
            merge=args.merge,
            include_bookmarks=include_bookmarks,
            include_timeline=include_timeline,
            include_notifications=include_notifications,
            extras=extras(args),
        )
        print_json(result.to_dict())
        return 0

    raise ValueError(f"Unknown backup action: {args.action}")


def run(args: argparse.Namespace) -> int:
    return run_with_errors(lambda: _run(args))


def register(sub: argparse._SubParsersAction, auth_parent: argparse.ArgumentParser, common_parent: argparse.ArgumentParser) -> None:
    backup = sub.add_parser("backup", help="Create or restore a JSON profile backup")
    bk = backup.add_subparsers(dest="action", required=True)

    def _add_backup_args(parser: argparse.ArgumentParser, *, restore: bool = False) -> None:
        parser.add_argument(
            "--include",
            default="bookmarks,timeline,notifications",
            help="Comma-separated: bookmarks,timeline,notifications,history,collections,person,plugins,iptv",
        )
        if restore:
            parser.add_argument("-i", "--input", required=True, help="Backup JSON file")
            parser.add_argument(
                "--merge",
                choices=["skip", "overwrite"],
                default="skip",
                help="skip existing items or overwrite them",
            )
            parser.add_argument("--dry-run", action="store_true", help="Simulate without writing")
        else:
            parser.add_argument(
                "-o", "--output",
                help="Output file (default: cub-backup-<profile>-<timestamp>.json)",
            )

    bk_create = bk.add_parser("create", parents=[auth_parent], help="Download profile data to JSON file")
    _add_backup_args(bk_create)

    bk_restore = bk.add_parser("restore", parents=[auth_parent], help="Restore profile data from JSON file")
    _add_backup_args(bk_restore, restore=True)

    backup.set_defaults(func=run)
