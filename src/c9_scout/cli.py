"""``c9-scout`` command line: ingest, export, qa and the end-to-end build."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from c9_scout.export import ExportReport, export_bundle
from c9_scout.ingest import IngestReport, ingest_dataset
from c9_scout.qa import QAReport, run_qa

SCHEMA_VERSION = 1


def _repo_maps_dir() -> Path:
    candidate = Path(__file__).resolve().parents[2] / "shared" / "maps"
    if candidate.is_dir():
        return candidate
    return Path.cwd() / "shared" / "maps"


@dataclass(frozen=True)
class BuildReport:
    """One end-to-end run: ingest, export, QA and the on-disk QA report."""

    ingest: IngestReport
    export: ExportReport
    qa: QAReport
    qa_report_path: str


def _print_json(payload: Any) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def _write_qa_report(out_dir: Path, report: QAReport) -> Path:
    path = out_dir / "qa_report.json"
    text = json.dumps(asdict(report), indent=2, sort_keys=True) + "\n"
    path.write_text(text, encoding="utf-8")
    return path


def _run_ingest(args: argparse.Namespace) -> int:
    report = ingest_dataset(dataset_root=args.dataset, db_path=args.db, maps_dir=args.maps)
    _print_json(asdict(report))
    return 0


def _run_export(args: argparse.Namespace) -> int:
    report = export_bundle(db_path=args.db, out_dir=args.out, maps_dir=args.maps)
    _print_json(asdict(report))
    return 0


def _run_qa(args: argparse.Namespace) -> int:
    report = run_qa(bundle_dir=args.bundle, db_path=args.db, maps_dir=args.maps)
    _print_json(asdict(report))
    return 0 if report.passed else 1


def _run_build(args: argparse.Namespace) -> int:
    ingest_report = ingest_dataset(dataset_root=args.dataset, db_path=args.db, maps_dir=args.maps)
    export_report = export_bundle(db_path=args.db, out_dir=args.out, maps_dir=args.maps)
    qa_report = run_qa(bundle_dir=args.out, db_path=args.db, maps_dir=args.maps)
    qa_report_path = _write_qa_report(Path(args.out), qa_report)
    _print_json(
        asdict(
            BuildReport(
                ingest=ingest_report,
                export=export_report,
                qa=qa_report,
                qa_report_path=str(qa_report_path),
            )
        )
    )
    return 0 if qa_report.passed else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="c9-scout",
        description="Offline GRID ingest -> DuckDB -> compact static JSON for Cloud9 scouting.",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="command")

    ingest_parser = subparsers.add_parser(
        "ingest", help="Stream a GRID dataset tree into a local DuckDB store."
    )
    ingest_parser.add_argument("--dataset", type=Path, required=True, help="Dataset root")
    ingest_parser.add_argument("--db", type=Path, required=True, help="DuckDB file to write")
    ingest_parser.add_argument(
        "--maps", type=Path, default=None, help="Shared map geometry directory"
    )
    ingest_parser.set_defaults(handler=_run_ingest)

    export_parser = subparsers.add_parser(
        "export", help="Aggregate DuckDB into index.json plus per-map bundles."
    )
    export_parser.add_argument("--db", type=Path, required=True, help="DuckDB file to read")
    export_parser.add_argument("--out", type=Path, required=True, help="Bundle output directory")
    export_parser.add_argument(
        "--maps", type=Path, default=None, help="Shared map geometry directory"
    )
    export_parser.set_defaults(handler=_run_export)

    qa_parser = subparsers.add_parser("qa", help="Run the QA gate over an exported bundle.")
    qa_parser.add_argument("--bundle", type=Path, required=True, help="Bundle directory")
    qa_parser.add_argument("--db", type=Path, default=None, help="DuckDB file for coverage checks")
    qa_parser.add_argument("--maps", type=Path, default=None, help="Shared map geometry directory")
    qa_parser.set_defaults(handler=_run_qa)

    build_parser = subparsers.add_parser("build", help="Run ingest, export and QA end-to-end.")
    build_parser.add_argument("--dataset", type=Path, required=True, help="Dataset root")
    build_parser.add_argument("--db", type=Path, required=True, help="DuckDB file to write")
    build_parser.add_argument("--out", type=Path, required=True, help="Bundle output directory")
    build_parser.add_argument(
        "--maps", type=Path, default=None, help="Shared map geometry directory"
    )
    build_parser.set_defaults(handler=_run_build)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Console-script entry point. A bare invocation prints help and exits 0."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if getattr(args, "command", None) is None:
        parser.print_help()
        return 0
    if getattr(args, "maps", None) is None:
        args.maps = _repo_maps_dir()
    handler = args.handler
    result: int = handler(args)
    return result


if __name__ == "__main__":  # pragma: no cover - console-script fallback
    raise SystemExit(main())
