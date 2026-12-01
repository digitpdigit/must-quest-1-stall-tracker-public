"""Build the stall workbook. Operator picks files in the current folder. No flags."""

from __future__ import annotations

import csv
import json
import sys
import time
from datetime import date, datetime
from pathlib import Path
from typing import Any

from pick import Option, pick

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Protection
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.table import Table, TableStyleInfo

BOARD_FIELDS = [
    "candidate_id",
    "candidate_name",
    "role",
    "stage",
    "last_move_date",
    "owner",
]
# shortcut: 500 formula rows / Raw A:Z / 50 stage rows / 13 map rows; extend if operator pastes past that
MAX_ROW = 501
RAW_LAST_COL = "Z"
STAGES_LAST = 50
MAP_RANGE = "$A$8:$B$20"
RANK_RULE = (
    "Exclude include=no. Then urgency (1 first). "
    "Then days stalled (more first). Then candidate_id."
)
FIELD_HELP = {
    "candidate_id": "unique id of one candidate-role",
    "candidate_name": "person name",
    "role": "job or role name",
    "stage": "hiring stage name",
    "last_move_date": "date the stage last changed",
    "owner": "person named on the row",
}
URGENCY_LABELS = {
    1: "Very urgent",
    2: "Urgent",
    3: "Normal",
    4: "Not Urgent",
}
CREATE_NEW = "CREATE_NEW"
CANCEL = "CANCEL"
EXIT = "EXIT"

HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(color="FFFFFF", bold=True)
NOTE_FONT = Font(italic=True, color="666666")
ERR_FILL = PatternFill("solid", fgColor="FCE4D6")
MAP_CHECK = (
    f'=IF(OR(IFERROR(VLOOKUP("last_move_date",Config!{MAP_RANGE},2,FALSE),"")="",'
    f'IFERROR(VLOOKUP("stage",Config!{MAP_RANGE},2,FALSE),"")=""),'
    '"ERROR: last-move or stage map is empty. Do not guess a date column.",'
    '"")'
)


class ConfigError(Exception):
    pass


def stop() -> None:
    print()
    print("Stopped. The program did not write a file.")
    raise SystemExit(0)


def read_line(prompt: str = "> ") -> str:
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        stop()
    return ""


def choose(title: str, options: list[Option]) -> Any:
    """Arrow-key list. Enter selects. Cancel and Exit are last rows."""
    try:
        selected, _idx = pick(options, title, indicator=">")
    except KeyboardInterrupt:
        stop()
    if selected is None:
        stop()
    return selected.value


def opt(label: str, value: Any, *, enabled: bool = True) -> Option:
    return Option(label, value=value, enabled=enabled)


def parse_choice(raw: str) -> str:
    return (raw or "").strip().lower()


def is_exit(token: str) -> bool:
    return token in {"x", "exit"}


def is_cancel(token: str) -> bool:
    return token in {"c", "cancel"}


def parse_moved(raw: str):
    raw = (raw or "").strip()
    if not raw or raw.lower() == "n/a":
        return raw if raw else None
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        return raw


def load_csv(path: Path) -> tuple[list[str], list[dict]]:
    if not path.is_file():
        raise ConfigError(f"The export file was not found: {path.name}")
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        if not headers:
            raise ConfigError("The export has no header row.")
        return headers, list(reader)


def parse_as_of(raw) -> date:
    if isinstance(raw, date) and not isinstance(raw, datetime):
        return raw
    text = str(raw).strip()
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ConfigError(
            f"The as-of date is not a date (YYYY-MM-DD): {raw!r}"
        ) from exc


def config_from_obj(obj: dict) -> dict:
    if not isinstance(obj, dict):
        raise ConfigError("The saved config cannot be read (not an object).")
    for key in ("stall_days_n", "as_of_date", "rank_rule", "column_map", "stages"):
        if key not in obj:
            raise ConfigError(f"The saved config cannot be read (missing {key}).")
    cmap = obj["column_map"]
    if not isinstance(cmap, dict):
        raise ConfigError("The saved config cannot be read (column_map).")
    for field in BOARD_FIELDS:
        if field not in cmap:
            raise ConfigError(
                f"The saved config cannot be read (missing column_map.{field})."
            )
    stages = obj["stages"]
    if not isinstance(stages, list):
        raise ConfigError("The saved config cannot be read (stages).")
    try:
        n = int(obj["stall_days_n"])
    except (TypeError, ValueError) as exc:
        raise ConfigError("The saved config cannot be read (stall_days_n).") from exc
    return {
        "stall_days_n": n,
        "as_of_date": parse_as_of(obj["as_of_date"]),
        "rank_rule": str(obj["rank_rule"]),
        "column_map": {k: "" if cmap[k] is None else str(cmap[k]).strip() for k in BOARD_FIELDS},
        "stages": stages,
    }


def load_saved_config(path: Path) -> dict:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError("The saved config cannot be read.") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError("The saved config cannot be read.") from exc
    return config_from_obj(obj)


def validate_map_and_headers(cfg: dict, headers: list[str]) -> None:
    cmap = cfg["column_map"]
    for field in ("last_move_date", "stage"):
        if not cmap.get(field):
            label = "last-move date" if field == "last_move_date" else "stage"
            raise ConfigError(
                f"{label} is unmapped. The program will not guess a date column. "
                "This run will not write a file."
            )
    for field in BOARD_FIELDS:
        header = cmap[field]
        if not header:
            raise ConfigError(
                f"{field} is unmapped. The program will not guess a date column. "
                "This run will not write a file."
            )
        if header not in headers:
            raise ConfigError(
                f"The mapped header {header!r} is not in the export. "
                "The program will not guess another column. This run will not write a file."
            )


def dump_saved_config(path: Path, cfg: dict) -> None:
    stages_out = []
    for row in cfg["stages"]:
        if isinstance(row, dict):
            stages_out.append(
                {
                    "stage": row.get("stage"),
                    "include": row.get("include"),
                    "urgency": row.get("urgency"),
                    "action": row.get("action"),
                }
            )
        else:
            stage, include, urg, action = row
            stages_out.append(
                {"stage": stage, "include": include, "urgency": urg, "action": action}
            )
    payload = {
        "stall_days_n": cfg["stall_days_n"],
        "as_of_date": cfg["as_of_date"].isoformat(),
        "rank_rule": cfg["rank_rule"],
        "column_map": dict(cfg["column_map"]),
        "stages": stages_out,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def nav_opts(items: list[Option]) -> list[Option]:
    return items + [
        opt("Cancel (go back)", CANCEL),
        opt("Exit (stop, write no file)", EXIT),
    ]


def map_lines(cmap: dict) -> str:
    lines = []
    for field in BOARD_FIELDS:
        src = cmap.get(field)
        if src:
            lines.append(f"{src} -> {field}")
        else:
            lines.append(f"(not set) -> {field}")
    return "\n".join(lines)


def pick_csv(cwd: Path) -> Path | None:
    files = sorted(p for p in cwd.glob("*.csv") if p.is_file())
    title = (
        "Select the CSV export to process.\n"
        "The program looks in the folder where you started the command.\n"
        "Use the arrow keys. Press Enter to select."
    )
    if not files:
        val = choose(
            "There is no CSV file in this folder.\n"
            "Put a .csv file in this folder, then run the program again.",
            [opt("Exit (stop, write no file)", EXIT)],
        )
        if val == EXIT:
            stop()
        stop()
    val = choose(title, nav_opts([opt(p.name, p) for p in files]))
    if val == EXIT or val == CANCEL:
        stop()
    return val


def pick_config(cwd: Path) -> Path | str | None:
    files = sorted(p for p in cwd.glob("*.json") if p.is_file())
    title = (
        "Select a saved config, or create a new saved config.\n"
        "A saved config holds the column map, stall limit, as-of date, and stages.\n"
        "Use the arrow keys. Press Enter to select."
    )
    options = [opt(p.name, p) for p in files]
    options.append(opt("Create new saved config", CREATE_NEW))
    val = choose(title, nav_opts(options))
    if val == EXIT:
        stop()
    return val


def pick_header(headers: list[str], field: str, cmap: dict) -> str | None:
    used = {src: f for f, src in cmap.items() if src}
    options = []
    for h in headers:
        mapped = used.get(h)
        if mapped:
            options.append(opt(f"{h} -> {mapped}", h, enabled=False))
        else:
            options.append(opt(h, h))
    title = (
        f"Select the export header for {field} ({FIELD_HELP[field]}).\n"
        "Example: CandidateID -> candidate_id\n"
        "Use the arrow keys. Press Enter to select.\n"
        "\n"
        "Current map:\n"
        f"{map_lines(cmap)}"
    )
    val = choose(title, nav_opts(options))
    if val == EXIT:
        stop()
    if val == CANCEL:
        return None
    return val


def pick_include(stage: str, count: int) -> str | None:
    val = choose(
        f"Stage: {stage} ({count} rows)\n"
        "Include this stage in follow-up?\n"
        "Use the arrow keys. Press Enter to select.",
        nav_opts([opt("yes", "yes"), opt("no", "no")]),
    )
    if val == EXIT:
        stop()
    if val == CANCEL:
        return None
    return val


def pick_urgency(stage: str, count: int) -> int | None:
    options = [opt(label, n) for n, label in URGENCY_LABELS.items()]
    val = choose(
        f"Stage: {stage} ({count} rows)\n"
        "Select urgency. Very urgent is first in the follow-up list.\n"
        "Use the arrow keys. Press Enter to select.",
        nav_opts(options),
    )
    if val == EXIT:
        stop()
    if val == CANCEL:
        return None
    return val


def ask_action(stage: str, count: int, label: str) -> str | None:
    print()
    print(f"Stage: {stage} ({count} rows)")
    print("Type one action sentence for this stage.")
    print(f"Press Enter to skip. If you skip, the action is: {label}")
    print("Example: Ask if the candidate is still interested.")
    print("Type Cancel to go back. Type Exit to stop.")
    raw = read_line()
    token = parse_choice(raw)
    if is_exit(token):
        stop()
    if is_cancel(token):
        return None
    text = raw.strip()
    return text if text else label


def ask_stall_days() -> int | None:
    print()
    print("Type the stall limit N in days.")
    print("A stall is a candidate-role with no stage change for N days or more.")
    print("Example: 7")
    print("Type Cancel to go back. Type Exit to stop.")
    raw = parse_choice(read_line())
    if is_exit(raw):
        stop()
    if is_cancel(raw):
        return None
    if raw.isdigit() and int(raw) >= 0:
        return int(raw)
    print("N must be a whole number. Example: 7")
    return ask_stall_days()


def dated_stem(csv_path: Path, epoch: int) -> str:
    day = date.today().strftime("%Y_%m_%d")
    return f"{day}_{csv_path.stem}_{epoch}"


def ask_config_filename(cwd: Path, default_name: str) -> Path | None:
    print()
    print("Name the new saved config file.")
    print(f"Press Enter to use the default name: {default_name}")
    print("Or type a name. Example: my_rules")
    print("Type Cancel to go back. Type Exit to stop.")
    raw = read_line().strip()
    token = parse_choice(raw)
    if is_exit(token):
        stop()
    if is_cancel(token):
        return None
    if not raw:
        name = default_name
    else:
        name = raw if raw.lower().endswith(".json") else f"{raw}.json"
    return cwd / name


def new_config(headers: list[str], rows: list[dict]) -> dict | None:
    cmap: dict[str, str] = {}
    for field in BOARD_FIELDS:
        header = pick_header(headers, field, cmap)
        if header is None:
            return None
        cmap[field] = header
    print()
    print("Current map:")
    print(map_lines(cmap))
    n = ask_stall_days()
    if n is None:
        return None
    as_of = date.today()
    print(f"As-of date is today: {as_of.isoformat()} (not asked).")
    stage_col = cmap["stage"]
    counts: dict[str, int] = {}
    for rec in rows:
        st = (rec.get(stage_col) or "").strip()
        if st:
            counts[st] = counts.get(st, 0) + 1
    stages = []
    print()
    print("Set include, urgency, and action for each stage in the export.")
    for stage, count in sorted(counts.items(), key=lambda x: x[0]):
        include = pick_include(stage, count)
        if include is None:
            return None
        urg = None
        action = None
        if include == "yes":
            urg = pick_urgency(stage, count)
            if urg is None:
                return None
            label = URGENCY_LABELS[urg]
            action = ask_action(stage, count, label)
            if action is None:
                return None
        stages.append(
            {"stage": stage, "include": include, "urgency": urg, "action": action}
        )
    cfg = {
        "stall_days_n": n,
        "as_of_date": as_of,
        "rank_rule": RANK_RULE,
        "column_map": cmap,
        "stages": stages,
    }
    validate_map_and_headers(cfg, headers)
    return cfg


def error_menu() -> str:
    val = choose(
        "The saved config was not applied. No file was written.\n"
        "Use the arrow keys. Press Enter to select.",
        nav_opts(
            [
                opt("Exit", EXIT),
                opt("Create new saved config", CREATE_NEW),
            ]
        ),
    )
    if val == EXIT:
        stop()
    return val


def style_header(ws, row: int, cols: int) -> None:
    for c in range(1, cols + 1):
        cell = ws.cell(row, c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT


def autosize(ws, widths: dict[int, int]) -> None:
    for col, width in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = width


def add_table(ws, name: str, ref: str) -> None:
    table = Table(displayName=name, ref=ref)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2", showRowStripes=True, showColumnStripes=False
    )
    ws.add_table(table)


def board_map_formula(col: int, row: int) -> str:
    hdr = f"{get_column_letter(col)}$1"
    return (
        f'=IF(Raw!A{row}="","",'
        f"INDEX(Raw!$A$1:${RAW_LAST_COL}${MAX_ROW},{row},"
        f"MATCH(VLOOKUP({hdr},Config!{MAP_RANGE},2,FALSE),Raw!$1:$1,0)))"
    )


def stage_rows(cfg: dict) -> list[tuple]:
    out = []
    for row in cfg["stages"]:
        if isinstance(row, dict):
            out.append(
                (
                    row.get("stage"),
                    row.get("include"),
                    row.get("urgency"),
                    row.get("action"),
                )
            )
        else:
            out.append(tuple(row))
    return out


def build(headers: list[str], rows: list[dict], cfg: dict, out_path: Path) -> Path:
    date_header = cfg["column_map"]["last_move_date"]
    n = cfg["stall_days_n"]
    as_of = cfg["as_of_date"]
    rank_rule = cfg["rank_rule"]
    map_rows = [(k, cfg["column_map"][k]) for k in BOARD_FIELDS]
    stages = stage_rows(cfg)

    wb = Workbook()
    ws_fu = wb.active
    ws_fu.title = "Follow-up"
    ws_board = wb.create_sheet("Board")
    ws_cfg = wb.create_sheet("Config")
    ws_st = wb.create_sheet("Stages")
    ws_raw = wb.create_sheet("Raw")

    ncol = max(len(headers), 1)
    ws_raw.append(headers)
    for rec in rows:
        out = []
        for h in headers:
            val = rec.get(h)
            if h == date_header:
                parsed = parse_moved(val or "")
                out.append(parsed if parsed != val else val)
            else:
                out.append(val)
        ws_raw.append(out)
    style_header(ws_raw, 1, ncol)
    last_col = get_column_letter(ncol)
    add_table(ws_raw, "tblRaw", f"A1:{last_col}{len(rows) + 1}")
    autosize(ws_raw, {1: 18, 2: 18, 3: 20, 4: 14, 5: 16, 6: 14})
    ws_raw.freeze_panes = "A2"
    ws_raw.sheet_properties.tabColor = "548235"

    ws_st.append(["stage", "include", "urgency", "action"])
    for stage, include, urg, action in stages:
        ws_st.append([stage, include, urg if urg is not None else "", action or ""])
    style_header(ws_st, 1, 4)
    add_table(ws_st, "tblStages", f"A1:D{1 + len(stages)}")
    autosize(ws_st, {1: 14, 2: 10, 3: 10, 4: 52})
    ws_st.freeze_panes = "A2"

    ws_cfg["A1"] = "Settings"
    ws_cfg["A1"].font = Font(bold=True, size=14)
    ws_cfg["A2"] = "stall_days_n"
    ws_cfg["B2"] = n
    ws_cfg["A3"] = "as_of_date"
    ws_cfg["B3"] = as_of
    ws_cfg["B3"].number_format = "YYYY-MM-DD"
    ws_cfg["A4"] = "rank_rule"
    ws_cfg["B4"] = rank_rule
    ws_cfg["B4"].alignment = Alignment(wrap_text=True)
    ws_cfg.row_dimensions[4].height = 48
    ws_cfg["A5"] = "Daily copy: put =TODAY() in B3."
    ws_cfg["A5"].font = NOTE_FONT
    ws_cfg["A7"] = "our_column"
    ws_cfg["B7"] = "raw_header"
    for i, (our, raw_h) in enumerate(map_rows, start=8):
        ws_cfg.cell(i, 1, our)
        ws_cfg.cell(i, 2, raw_h)
    style_header(ws_cfg, 7, 2)
    ws_cfg["A22"] = MAP_CHECK
    ws_cfg["A22"].font = Font(color="C00000", bold=True)
    ws_cfg["A24"] = "Data errors (not Follow-up work)"
    ws_cfg["A24"].font = Font(bold=True)
    ws_cfg["A25"] = "candidate_id"
    ws_cfg["B25"] = "reason"
    style_header(ws_cfg, 25, 2)
    ws_cfg["A25"].fill = ERR_FILL
    ws_cfg["B25"].fill = ERR_FILL
    err_k = "ROW()-25"
    for r in range(26, 26 + 40):
        ws_cfg[f"A{r}"] = (
            f"=IFERROR(INDEX(Board!$A$2:$A${MAX_ROW},"
            f"MATCH({err_k},Board!$N$2:$N${MAX_ROW},0)),\"\")"
        )
        ws_cfg[f"B{r}"] = (
            f"=IFERROR(INDEX(Board!$L$2:$L${MAX_ROW},"
            f"MATCH({err_k},Board!$N$2:$N${MAX_ROW},0)),\"\")"
        )
    autosize(ws_cfg, {1: 22, 2: 52})
    wb.defined_names.add(DefinedName(name="stall_days_n", attr_text="Config!$B$2"))
    wb.defined_names.add(DefinedName(name="as_of_date", attr_text="Config!$B$3"))

    helpers = [
        "days_stalled",
        "include",
        "urgency",
        "action",
        "is_stall",
        "err",
        "sort_key",
        "err_key",
    ]
    ws_board.append(
        [
            "candidate_id",
            "candidate_name",
            "role",
            "stage",
            "last_move_date",
            "owner",
            *helpers,
        ]
    )
    style_header(ws_board, 1, 14)
    for r in range(2, MAX_ROW + 1):
        for col in range(1, 7):
            ws_board.cell(r, col, board_map_formula(col, r))
        ws_board[f"G{r}"] = (
            f'=IF(OR(E{r}="",E{r}=0,NOT(ISNUMBER(E{r}))),"",as_of_date-E{r})'
        )
        ws_board[f"H{r}"] = (
            f'=IF(D{r}="","",IFERROR(VLOOKUP(D{r},Stages!$A$2:$B${STAGES_LAST},2,FALSE),""))'
        )
        ws_board[f"I{r}"] = (
            f'=IFERROR(VLOOKUP(D{r},Stages!$A$2:$C${STAGES_LAST},3,FALSE),9999)'
        )
        ws_board[f"J{r}"] = (
            f'=IFERROR(VLOOKUP(D{r},Stages!$A$2:$D${STAGES_LAST},4,FALSE),"")'
        )
        ws_board[f"L{r}"] = (
            f'=IF(A{r}="","",IF(OR(E{r}="",E{r}=0,NOT(ISNUMBER(E{r}))),'
            f'"last-move date missing or not a date",IF(H{r}="","unknown stage","")))'
        )
        ws_board[f"K{r}"] = (
            f'=AND(A{r}<>"",H{r}="yes",L{r}="",ISNUMBER(E{r}),E{r}>0,G{r}>=stall_days_n)'
        )
        ws_board[f"M{r}"] = (
            f"=IF(NOT(K{r}),NA(),"
            f'COUNTIFS($K$2:$K${MAX_ROW},TRUE,$I$2:$I${MAX_ROW},"<"&I{r})+'
            f'COUNTIFS($K$2:$K${MAX_ROW},TRUE,$I$2:$I${MAX_ROW},I{r},$G$2:$G${MAX_ROW},">"&G{r})+'
            f'COUNTIFS($K$2:$K${MAX_ROW},TRUE,$I$2:$I${MAX_ROW},I{r},$G$2:$G${MAX_ROW},G{r},$A$2:$A${MAX_ROW},"<"&A{r})+1)'
        )
        ws_board[f"N{r}"] = (
            f'=IF(L{r}="","",'
            f'COUNTIFS($L$2:$L${MAX_ROW},"?*",$A$2:$A${MAX_ROW},"<"&A{r})+1)'
        )
    for col in range(7, 15):
        ws_board.column_dimensions[get_column_letter(col)].hidden = True
    autosize(ws_board, {1: 18, 2: 18, 3: 20, 4: 14, 5: 16, 6: 14})
    ws_board.freeze_panes = "A2"
    ws_board.protection.sheet = True
    ws_board.protection.enable()

    fu_headers = [
        "rank",
        "candidate_id",
        "candidate_name",
        "role",
        "stage",
        "days_stalled",
        "owner",
        "recommended_action",
        "send_check",
    ]
    ws_fu.append(fu_headers)
    style_header(ws_fu, 1, 9)
    pull = (
        "IFERROR(INDEX(Board!{col}$2:{col}$"
        + str(MAX_ROW)
        + ",MATCH(ROW()-1,Board!$M$2:$M$"
        + str(MAX_ROW)
        + ",0)),\"\")"
    )
    for r in range(2, 82):
        ws_fu[f"A{r}"] = f'=IF(B{r}="","",ROW()-1)'
        ws_fu[f"B{r}"] = "=" + pull.format(col="A")
        ws_fu[f"C{r}"] = "=" + pull.format(col="B")
        ws_fu[f"D{r}"] = "=" + pull.format(col="C")
        ws_fu[f"E{r}"] = "=" + pull.format(col="D")
        ws_fu[f"F{r}"] = "=" + pull.format(col="G")
        ws_fu[f"G{r}"] = "=" + pull.format(col="F")
        ws_fu[f"H{r}"] = "=" + pull.format(col="J")
        # I send_check: leave empty (no formula)
    ws_fu["K1"] = (
        "Do not send from this file. Fill send_check after you check. "
        "Paste exports on Raw. Do not edit Board."
    )
    ws_fu["K1"].font = NOTE_FONT
    autosize(
        ws_fu,
        {1: 8, 2: 16, 3: 18, 4: 18, 5: 12, 6: 14, 7: 14, 8: 48, 9: 12, 11: 40},
    )
    ws_fu.freeze_panes = "A2"
    ws_fu.sheet_properties.tabColor = "C00000"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        wb.save(out_path)
        written = out_path
    except PermissionError:
        written = out_path.with_name(out_path.stem + "_fixed" + out_path.suffix)
        wb.save(written)
    print(f"Wrote {written} (formula rows 2-{MAX_ROW})")
    return written


def write_success(
    cwd: Path,
    stem: str,
    headers: list[str],
    rows: list[dict],
    cfg: dict,
    save_config: bool,
    config_path: Path | None,
) -> None:
    xlsx_path = cwd / f"{stem}.xlsx"
    if save_config:
        assert config_path is not None
        dump_saved_config(config_path, cfg)
        print(f"Wrote saved config: {config_path.name}")
    build(headers, rows, cfg, xlsx_path)


def main() -> None:
    cwd = Path.cwd()
    print("Stall alerter")
    print("This program writes a workbook from a CSV export.")
    print("It does not send messages.")
    while True:
        csv_path = pick_csv(cwd)
        if csv_path is None:
            stop()
        try:
            headers, rows = load_csv(csv_path)
        except ConfigError as exc:
            print()
            print(str(exc))
            continue
        while True:
            choice = pick_config(cwd)
            if choice == CANCEL:
                break
            if choice == CREATE_NEW:
                cfg = new_config(headers, rows)
                if cfg is None:
                    continue
                stem = dated_stem(csv_path, int(time.time()))
                config_path = ask_config_filename(cwd, f"{stem}.json")
                if config_path is None:
                    continue
                write_success(cwd, stem, headers, rows, cfg, True, config_path)
                return
            path = choice
            try:
                cfg = load_saved_config(path)
                validate_map_and_headers(cfg, headers)
            except ConfigError as exc:
                print()
                print(str(exc))
                nxt = error_menu()
                if nxt == CANCEL:
                    continue
                if nxt == CREATE_NEW:
                    cfg = new_config(headers, rows)
                    if cfg is None:
                        continue
                    stem = dated_stem(csv_path, int(time.time()))
                    config_path = ask_config_filename(cwd, f"{stem}.json")
                    if config_path is None:
                        continue
                    write_success(
                        cwd, stem, headers, rows, cfg, True, config_path
                    )
                    return
                continue
            stem = dated_stem(csv_path, int(time.time()))
            write_success(cwd, stem, headers, rows, cfg, False, None)
            return


if __name__ == "__main__":
    main()
