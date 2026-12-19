"""Command line: run an engagement, score it, or read the delivery kit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

from fde_kit.app import build_app
from fde_kit.delivery.kit import render_template, template_names
from fde_kit.kernel.models import AccessLevel


def _print_run(record_summary: str) -> None:
    print(record_summary)


def _run(args: argparse.Namespace) -> int:
    app = build_app(args.engagement)
    max_access = AccessLevel(args.access) if args.access else None
    result = app.audit(
        args.request,
        max_access=max_access,
        order=args.order,
    )
    record = result.record
    fmt = args.export or "markdown"
    rendered = app.export(result, fmt)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
        _print_run(
            f"{record.engagement}: {len(record.findings)} finding(s), "
            f"{len(record.review_required())} need review, "
            f"citation validity {record.grounding.validity:.1%} -> {args.out}"
        )
    else:
        print(rendered)
    return 0


def _eval(args: argparse.Namespace) -> int:
    app = build_app(args.engagement)
    result = app.audit()
    scorecard = app.score(result)
    if scorecard is None:
        print(f"{app.manifest.name}: no 'evals' section in the manifest", file=sys.stderr)
        return 2
    print(scorecard.to_json() if args.json else scorecard.to_markdown())
    return 0


def _templates(args: argparse.Namespace) -> int:
    if args.render:
        print(render_template(args.render, engagement=args.engagement))
        return 0
    for name in template_names():
        print(name)
    return 0


def main(argv: list[str] | None = None) -> int:
    # The CLI is the live entry point: load .env from the working tree without
    # overriding variables already exported in the shell. Library callers and
    # tests stay explicit about their environment.
    load_dotenv(find_dotenv(usecwd=True))
    parser = argparse.ArgumentParser(
        prog="fde", description="Modular bricks for forward-deployed engineering."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run one engagement audit")
    run.add_argument("engagement", help="engagement directory or manifest path")
    run.add_argument("--request", default=None, help="override the manifest request")
    run.add_argument(
        "--access",
        choices=[level.value for level in AccessLevel],
        default=None,
        help="maximum document access level for this caller",
    )
    run.add_argument(
        "--order",
        choices=["prefix_first", "request_first"],
        default=None,
        help="override the manifest's packet order",
    )
    run.add_argument("--export", choices=["markdown", "json"], default=None)
    run.add_argument("--out", type=Path, default=None)
    run.set_defaults(handler=_run)

    evaluate = sub.add_parser("eval", help="run the golden-set scorecard")
    evaluate.add_argument("engagement", help="engagement directory or manifest path")
    evaluate.add_argument("--json", action="store_true")
    evaluate.set_defaults(handler=_eval)

    templates = sub.add_parser("templates", help="list or render the FDE delivery kit")
    templates.add_argument("--render", default=None, metavar="NAME")
    templates.add_argument("--engagement", default="example-engagement")
    templates.set_defaults(handler=_templates)

    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except (FileNotFoundError, NotADirectoryError, ValueError, KeyError) as exc:
        print(f"fde: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
