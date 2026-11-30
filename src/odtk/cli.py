"""Command-line interface: ``odtk <tool> <command> [options]``.

Exit codes: 0 = no errors, 1 = errors found, 2 = usage or I/O problem.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List, Optional

from odtk import __version__
from odtk import csvtool, envtool, jsontool, mdcheck
from odtk.report import Report

EXIT_OK, EXIT_ISSUES, EXIT_USAGE = 0, 1, 2


def _emit(report: Report, args) -> int:
    print(report.render(args.format))
    if report.has_errors:
        return EXIT_ISSUES
    if getattr(args, "strict", False) and report.issues:
        return EXIT_ISSUES
    return EXIT_OK


def _fail(msg: str) -> int:
    print(f"odtk: error: {msg}", file=sys.stderr)
    return EXIT_USAGE


def _write_or_print(text: str, output: Optional[str], force: bool) -> int:
    if output:
        if os.path.exists(output) and not force:
            return _fail(f"{output} already exists (use --force to overwrite)")
        with open(output, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)
    return EXIT_OK


# ---- csv ----------------------------------------------------------------

def cmd_csv_check(args) -> int:
    return _emit(csvtool.check_csv(args.file, args.delimiter, args.encoding), args)


def cmd_csv_clean(args) -> int:
    if os.path.abspath(args.file) == os.path.abspath(args.output):
        return _fail("output must be a different file from input")
    if os.path.exists(args.output) and not args.force:
        return _fail(f"{args.output} already exists (use --force to overwrite)")
    opts = csvtool.CleanOptions(
        trim=not args.no_trim, drop_blank=not args.keep_blank, dedupe=args.dedupe,
        normalize_headers=args.normalize_headers, drop_malformed=args.drop_malformed,
        delimiter=args.delimiter, output_delimiter=args.output_delimiter,
        encoding=args.encoding,
    )
    stats = csvtool.clean_csv(args.file, args.output, opts)
    if args.format == "json":
        print(json.dumps(stats, indent=2))
    else:
        for k, v in stats.items():
            print(f"{k}: {v}")
        print(f"wrote {args.output}")
    return EXIT_OK


# ---- json ---------------------------------------------------------------

def cmd_json_check(args) -> int:
    reports = [jsontool.check_json(f) for f in args.files]
    report = Report()
    for r in reports:
        report.extend(r.issues)
    report.summary = reports[0].summary if len(reports) == 1 else {"files": len(reports)}
    return _emit(report, args)


def cmd_json_format(args) -> int:
    text = sys.stdin.read() if args.file == "-" else jsontool.read_text(args.file)
    report, _ = jsontool.check_json_text(text, args.file)
    if report.has_errors:
        print(report.to_text(), file=sys.stderr)
        return EXIT_ISSUES
    out = jsontool.format_json(text, indent=args.indent, sort_keys=args.sort_keys,
                               compact=args.compact)
    if args.compact:
        out += "\n"
    if args.in_place:
        if args.file == "-":
            return _fail("--in-place cannot be used with stdin")
        return _write_or_print(out, args.file, force=True)
    return _write_or_print(out, args.output, args.force)


# ---- env ----------------------------------------------------------------

def cmd_env_check(args) -> int:
    example = args.example
    if example is None and not args.no_example:
        here = os.path.abspath(args.file)
        for candidate in (args.file + ".example",
                          os.path.join(os.path.dirname(args.file), ".env.example")):
            if os.path.exists(candidate) and os.path.abspath(candidate) != here:
                example = candidate
                break
    report = envtool.check_env(args.file, example, args.allow_empty, args.allow_extra)
    return _emit(report, args)


def cmd_env_example(args) -> int:
    return _write_or_print(envtool.generate_example(args.file), args.output, args.force)


# ---- md -----------------------------------------------------------------

def cmd_md_check(args) -> int:
    report = mdcheck.check_markdown(args.paths, root=args.root, exclude=args.exclude)
    return _emit(report, args)


# ---- parser -------------------------------------------------------------

def _common(p: argparse.ArgumentParser, strict: bool = True) -> None:
    p.add_argument("--format", choices=("text", "json"), default="text",
                   help="output format (default: text)")
    if strict:
        p.add_argument("--strict", action="store_true",
                       help="exit 1 on warnings and info as well as errors")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="odtk",
        description="Open Developer Toolkit: offline checks for CSV, JSON, .env and Markdown.",
    )
    parser.add_argument("--version", action="version", version=f"odtk {__version__}")
    tools = parser.add_subparsers(dest="tool", metavar="TOOL")
    tools.required = True

    # csv
    csv_p = tools.add_parser("csv", help="validate and clean CSV files")
    csv_sub = csv_p.add_subparsers(dest="command", metavar="COMMAND")
    csv_sub.required = True
    p = csv_sub.add_parser("check", help="report structural problems")
    p.add_argument("file")
    p.add_argument("-d", "--delimiter", help="field delimiter (default: auto-detect)")
    p.add_argument("--encoding", default="utf-8-sig")
    _common(p)
    p.set_defaults(func=cmd_csv_check)

    p = csv_sub.add_parser("clean", help="write a cleaned copy of a CSV file")
    p.add_argument("file")
    p.add_argument("-o", "--output", required=True, help="destination file")
    p.add_argument("-d", "--delimiter", help="input delimiter (default: auto-detect)")
    p.add_argument("--output-delimiter", help="output delimiter (default: same as input)")
    p.add_argument("--encoding", default="utf-8-sig")
    p.add_argument("--no-trim", action="store_true", help="keep surrounding whitespace")
    p.add_argument("--keep-blank", action="store_true", help="keep blank rows")
    p.add_argument("--dedupe", action="store_true", help="remove exact duplicate rows")
    p.add_argument("--normalize-headers", action="store_true",
                   help="convert headers to lower_snake_case")
    p.add_argument("--drop-malformed", action="store_true",
                   help="drop rows whose field count differs from the header")
    p.add_argument("--force", action="store_true", help="overwrite output if it exists")
    _common(p, strict=False)
    p.set_defaults(func=cmd_csv_clean)

    # json
    json_p = tools.add_parser("json", help="validate and format JSON")
    json_sub = json_p.add_subparsers(dest="command", metavar="COMMAND")
    json_sub.required = True
    p = json_sub.add_parser("check", help="validate and locate syntax errors")
    p.add_argument("files", nargs="+")
    _common(p)
    p.set_defaults(func=cmd_json_check)

    p = json_sub.add_parser("format", help="pretty-print or minify JSON")
    p.add_argument("file", help="input file, or - for stdin")
    p.add_argument("-o", "--output")
    p.add_argument("--indent", type=int, default=2)
    p.add_argument("--sort-keys", action="store_true")
    p.add_argument("--compact", action="store_true", help="minify output")
    p.add_argument("-i", "--in-place", action="store_true", help="rewrite the input file")
    p.add_argument("--force", action="store_true", help="overwrite output if it exists")
    p.set_defaults(func=cmd_json_format)

    # env
    env_p = tools.add_parser("env", help="validate .env files (values are never printed)")
    env_sub = env_p.add_subparsers(dest="command", metavar="COMMAND")
    env_sub.required = True
    p = env_sub.add_parser("check", help="check syntax, duplicates and missing keys")
    p.add_argument("file", nargs="?", default=".env")
    p.add_argument("-e", "--example",
                   help="template to compare against (default: FILE.example, then .env.example next to FILE)")
    p.add_argument("--no-example", action="store_true", help="do not look for .env.example")
    p.add_argument("--allow-empty", action="store_true", help="do not warn on empty values")
    p.add_argument("--allow-extra", action="store_true",
                   help="do not warn on keys missing from the template")
    _common(p)
    p.set_defaults(func=cmd_env_check)

    p = env_sub.add_parser("example", help="generate a .env.example with values removed")
    p.add_argument("file", nargs="?", default=".env")
    p.add_argument("-o", "--output")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_env_example)

    # md
    md_p = tools.add_parser("md", help="check Markdown for broken local links")
    md_sub = md_p.add_subparsers(dest="command", metavar="COMMAND")
    md_sub.required = True
    p = md_sub.add_parser("check", help="find broken local links and anchors")
    p.add_argument("paths", nargs="*", default=["."], help="files or directories")
    p.add_argument("--root", help="directory that /absolute links resolve against")
    p.add_argument("--exclude", action="append", default=[],
                   help="directory name to skip (repeatable)")
    _common(p)
    p.set_defaults(func=cmd_md_check)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        return _fail(f"file not found: {exc.filename}")
    except IsADirectoryError as exc:
        return _fail(f"expected a file but got a directory: {exc.filename}")
    except PermissionError as exc:
        return _fail(f"permission denied: {exc.filename}")
    except UnicodeDecodeError as exc:
        return _fail(f"could not decode input as text: {exc.reason}")
    except BrokenPipeError:
        return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
