"""Command-line entry point for the GME research tools."""
import argparse
from pathlib import Path
import runpy

from src.embedding import convert_row

ROOT = Path(__file__).resolve().parent


def main(argv=None):
    parser = argparse.ArgumentParser(description="GME research tools · offline CPU only")
    parser.add_argument("--version", action="version", version="GME " + (ROOT / "VERSION").read_text().strip())
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("embedding", help="Recompute the embedding study")
    commands.add_parser("helix", help="Recompute the cache and prediction pilot")
    commands.add_parser("all", help="Run both studies (default)")
    convert = commands.add_parser("convert-row", help="Convert a single raw IQ4_NL row to Q2_K")
    convert.add_argument("source", type=Path, help="144-byte binary input, no header")
    convert.add_argument("target", type=Path, help="new 84-byte output file")
    args = parser.parse_args(argv)
    if args.command == "convert-row":
        try:
            with args.source.open("rb") as f:
                result = convert_row(f.read(145))
            with args.target.open("xb") as f:
                f.write(result)
        except (OSError, ValueError, OverflowError) as exc:
            parser.error(str(exc))
        print("IQ4_NL -> Q2_K | 144 -> 84 bytes")
        return
    if args.command in (None, "embedding", "all"):
        runpy.run_path(str(ROOT / "benchmarks/embedding.py"), run_name="__main__")
    if args.command in (None, "helix", "all"):
        runpy.run_path(str(ROOT / "benchmarks/helix_pilot.py"), run_name="__main__")


if __name__ == "__main__":
    main()
