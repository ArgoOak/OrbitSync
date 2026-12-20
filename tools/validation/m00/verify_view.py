"""Check OrbitSync M00 probe logs, frame resource counts and layout round trips."""

import argparse
import json
import re
from pathlib import Path


def verify(folder: Path, cycles: int, require_cross_dpi: bool):
    assert cycles > 0
    layout = (folder / "layout.json").read_bytes()
    assert layout == (folder / "restored.json").read_bytes(), "layout changed"
    assert json.loads(layout) == {
        "floating": ["viewport"],
        "root": {"panel": "catalog"},
        "camera": 1.1,
    }
    assert json.loads((folder / "split.json").read_bytes()) == {
        "floating": [],
        "root": {
            "split": "horizontal",
            "ratio": 0.25,
            "children": ["catalog", "viewport"],
        },
        "camera": 1.1,
    }
    for mode in ("fresh", "restore"):
        log = (folder / f"{mode}.log").read_text(encoding="utf-8-sig")
        screens = dict(re.findall(r'^screen "(.+)" ([\d.]+)$', log, re.MULTILINE))
        assert screens and "FAILED" not in log and "CoreProfile" in log
        assert (
            "drag cancelled=1 committed=1" if mode == "fresh" else "restored QJsonObject"
        ) in log
        records = re.findall(
            r"^cycle (\d+) ms \d+ live 1 created (\d+) released (\d+) faults 0$",
            log,
            re.MULTILINE,
        )
        assert len(records) == cycles, (mode, len(records))
        for i, (index, created, released) in enumerate(records, 1):
            assert int(index) == i and int(created) == int(released) + 1 and int(released) >= 2 * i
        result = re.findall(
            r"^teardown made (\d+) released (\d+) live 0 peakObserved \d+ frames (\d+) faults 0 crossDpi (true|false)$",
            log,
            re.MULTILINE,
        )
        assert len(result) == 1, mode
        made, freed, frames, cross = result[0]
        assert made == freed == records[-1][1] and int(frames) >= 2 * cycles
        distinct = len(set(map(float, screens.values()))) >= 2
        assert distinct == (cross == "true")
        if require_cross_dpi and not distinct:
            raise ValueError("Two screens with different DPR values are required")
        print(
            folder.name,
            mode,
            list(screens.values()),
            cycles,
            "cycles",
            made,
            "released, crossDpi",
            cross,
        )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--cycles", type=int, default=12)
    parser.add_argument("--cross-dpi", action="store_true")
    args = parser.parse_args()
    for directory in args.folders:
        verify(directory, args.cycles, args.cross_dpi)
