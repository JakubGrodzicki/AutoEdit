from __future__ import annotations

import argparse
from pathlib import Path

from . import pipeline
from .i18n import tr


def main() -> None:
    ap = argparse.ArgumentParser(prog="autoedit", description=tr("cli.description"))
    ap.add_argument("audio", type=Path, help=tr("cli.audio"))
    ap.add_argument("tables", type=Path, nargs="+", help=tr("cli.tables"))
    ap.add_argument("-o", "--out", type=Path, default=Path("output"))
    ap.add_argument("--cache", type=Path, default=Path("cache"))
    ap.add_argument("--hint", action="store_true", help=tr("cli.hint"))
    ap.add_argument("--no-align", action="store_true", help=tr("cli.no_align"))
    ap.add_argument("--no-export", action="store_true", help=tr("cli.no_export"))
    ap.add_argument("--pad", type=float, default=0.15, help=tr("cli.pad"))
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--who", choices=("npc", "main"),
                    help=tr("cli.who"))
    a = ap.parse_args()
    pipeline.run(a.audio, a.tables, a.out, a.cache, use_hint=a.hint, do_align=not a.no_align,
                 do_export=not a.no_export, pad=a.pad, overwrite=a.overwrite, who=a.who)


if __name__ == "__main__":
    main()
