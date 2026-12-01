"""Empty last-move map must raise ConfigError. No workbook write."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_stall_workbook import ConfigError, config_from_obj, validate_map_and_headers

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "sample" / "config.json"


def main() -> None:
    src = json.loads(CONFIG.read_text(encoding="utf-8"))
    src["column_map"]["last_move_date"] = ""
    cfg = config_from_obj(src)
    headers = ["CandidateID", "FullName", "JobTitle", "Status", "StatusChanged", "Recruiter"]
    try:
        validate_map_and_headers(cfg, headers)
    except ConfigError as exc:
        text = str(exc).lower()
        if "last-move" not in text and "unmapped" not in text:
            raise SystemExit(f"message must name unmapped last-move: {exc}") from exc
        if "guess" not in text:
            raise SystemExit(f"message must say it will not guess: {exc}") from exc
        print("fail-closed ok")
        return
    raise SystemExit("expected ConfigError for empty last-move map")


if __name__ == "__main__":
    main()
