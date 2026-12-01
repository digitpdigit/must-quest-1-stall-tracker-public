# Stall alerter

The daily tool is the Excel workbook. `python main.py` builds one from a CSV and a saved config. It does not send mail or chat.

## Installation

1. `python -m venv venv`
2. `./venv/scripts/activate`
3. `pip install -r requirements.txt`

## Sample run (to prove evidence)

1. `python main.py`
2. Pick `hiring_board.csv`, then `config.json`

That writes `YYYY_MM_DD_hiring_board_{epoch}.xlsx` in the folder where you started the command. Open it in Excel. Follow-up should match `sample/planted_answers.md` when `config.json` has as-of date 2026-12-01.

## Real run

1. Put the CSV you want to process in the project folder.
2. `python main.py`
3. Follow the prompts. Pick that CSV, then a saved config, or create a new one.

## Windows user
Or if you are on windows you can just run
`stall_alerter.exe`
