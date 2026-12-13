"""The command line of ``tools/listing.py``: choosing what to rebuild and running it."""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

from .config import RERUN_MARKER, SCREENED, TYPE_NOTES, YFINANCE_REQUIREMENT
from .curated import CURATED
from .markets import AREAS

if TYPE_CHECKING:
    import argparse

    from .rows import Row


class ListingCli:
    """Parse the arguments, make sure ``yfinance`` is there, and rebuild the chosen listings."""

    def __init__(self) -> None:
        self._regions = ["global", "us", *AREAS]
        self._types = [*SCREENED, *CURATED]

    @staticmethod
    def ensure_yfinance() -> None:
        """Make ``yfinance`` importable, running this script again under uv with it added if not."""
        import importlib.util
        import shutil
        import subprocess

        if importlib.util.find_spec("yfinance") is not None:
            return
        if os.environ.get(RERUN_MARKER):
            raise SystemExit("yfinance could not be installed; install it and run this again")
        if shutil.which("uv") is None:
            raise SystemExit("yfinance is not installed; install it (pip install yfinance) or uv")
        print("yfinance is not installed; running again under uv with it added", file=sys.stderr)
        command = ["uv", "run", "--with", YFINANCE_REQUIREMENT, "python", *sys.argv]
        env = {**os.environ, RERUN_MARKER: "1"}
        result = subprocess.run(command, env=env, check=False)  # noqa: S603 - this script, under uv
        raise SystemExit(result.returncode)

    @staticmethod
    def choices(values: list[str], allowed: list[str], what: str) -> list[str]:
        """Return the values, lower case, with ``all`` standing for every allowed one."""
        wanted = [value.lower() for value in values]
        unknown = sorted(set(wanted) - {"all", *allowed})
        if unknown:
            allowed_list = ", ".join(allowed)
            raise SystemExit(f"unknown {what}: {', '.join(unknown)}; use all or {allowed_list}")
        return allowed if "all" in wanted else [value for value in allowed if value in wanted]

    def usage_notes(self) -> str:
        """Return the help text that lists every region (with its countries) and every type."""
        lines = [
            "regions (--region, one or more):",
            "  all".ljust(24) + "every region below (default)",
        ]
        for region in self._regions:
            if region == "global":
                note = "currencies and cryptocurrencies (no single country)"
            elif region == "us":
                note = "United States"
            else:
                note = "United Kingdom (gb)" if region == "uk" else ", ".join(AREAS[region][1])
            lines.append(f"  {region}".ljust(24) + note)
        lines += [
            "",
            "types (--type, one or more):",
            "  all".ljust(24) + "every type below (default)",
        ]
        lines += [f"  {kind}".ljust(24) + note for kind, note in TYPE_NOTES.items()]
        lines += ["", "Only the files for the chosen regions and types are rewritten."]
        return "\n".join(lines)

    def parse(self, argv: list[str] | None = None) -> argparse.Namespace:
        """Return the parsed command line."""
        import argparse

        parser = argparse.ArgumentParser(
            description="Rebuild the shipped listings.",
            epilog=self.usage_notes(),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )
        parser.add_argument(
            "--region",
            nargs="+",
            default=["all"],
            metavar="REGION",
            help="one or more of: all, " + ", ".join(self._regions) + " (default: all)",
        )
        parser.add_argument(
            "--type",
            nargs="+",
            default=["all"],
            metavar="TYPE",
            help="one or more of: all, " + ", ".join(self._types).lower() + " (default: all)",
        )
        parser.add_argument(
            "--index-pages",
            type=int,
            default=0,
            metavar="N",
            help="also scrape the first N pages (100 each) of Yahoo's US index screener into us",
        )
        return parser.parse_args(argv)

    def run(self, argv: list[str] | None = None) -> None:
        """Rebuild the listings the command line asks for."""
        args = self.parse(argv)
        regions = self.choices(args.region, self._regions, "region")
        types = [kind.lower() for kind in self._types]
        kinds = {kind.upper() for kind in self.choices(args.type, types, "type")}
        screened = any(kind in SCREENED for kind in kinds)
        if screened and any(region != "global" for region in regions):
            self.ensure_yfinance()

        from .builders import CuratedBuilder, ScreenedBuilder
        from .indexes import IndexScraper
        from .writer import ListingWriter
        from .yahoo import YahooScreener

        writer = ListingWriter()
        scraped: dict[str, list[Row]] = {}
        if args.index_pages and "INDEX" in kinds and "us" in regions:
            self.ensure_yfinance()
            indexes = IndexScraper()
            scraped["us"] = indexes.rows(indexes.symbols(args.index_pages), "us")
        CuratedBuilder(writer).build(set(regions), kinds, scraped)
        builder = ScreenedBuilder(writer, YahooScreener())
        for region in regions:
            if region == "us":
                builder.build_us(kinds)
            elif region != "global":
                builder.build_area(region, kinds)


def main() -> None:
    """Run the command line."""
    ListingCli().run()
