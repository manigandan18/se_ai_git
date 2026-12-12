# Daily Report Bot (PyAutoGUI)

A PyAutoGUI bot that prepares a daily status report by controlling the browser and a spreadsheet app, the way a person would.

Built for **Gen AI Architect Program, Assignment 1: PyAutoGUI Automation**.

## What it does

1. **Fetches the weather in Chrome.** Opens a new tab, loads [wttr.in](https://wttr.in) for Chennai, copies the page text, then closes the tab.
2. **Writes a comment that matches the weather**, for example:
   - *Rain:* "It's going to rain - umbrella is mandatory, excuses are optional."
   - *Clear:* "Clear skies - perfect weather for sports and outdoor plans!"
   - *35°C or hotter:* adds "you can fry an omelette on the bike seat."
3. **Opens Microsoft Excel.** It opens today's report if it already exists, otherwise a new workbook.
4. **Adds the header row if it's missing:** `Date & Time | Fetched Data | Comment`.
5. **Appends a new row** with the date and time generated at run time, the fetched weather, and the comment.
6. **Checks the row.** It reads every cell back and corrects any that came out wrong.
7. **Saves the outputs** to `daily-report-bot/`:
   - `daily_report_YYYY-MM-DD.png`: a screenshot of the final sheet
   - `daily_report_YYYY-MM-DD.xlsx`: the report

If you run it again on the same day, it adds another row under the same header.

## Sample output

| Date & Time | Fetched Data | Comment |
|---|---|---|
| 2026-12-12 23:55:48 | Chennai: Overcast +24°C | Overcast: ideal for an evening walk, the sky has its AC on. |

See [`daily-report-bot/`](daily-report-bot/) for a sample `.xlsx` and screenshot.

## Requirements

- macOS with **Google Chrome** and **Microsoft Excel**. Apple Numbers also works; set `SPREADSHEET_APP = "numbers"`.
- Python 3.10+
- `pyautogui`, the core automation library
- `pyperclip`, a helper for clipboard copy and paste

## Setup

```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install the libraries
pip install pyautogui pyperclip
```

### macOS permissions (one time)

In **System Settings → Privacy & Security**, allow the app you run the script from (Terminal or VS Code) under:

| Setting | Why |
|---|---|
| **Accessibility** | To control the mouse and keyboard |
| **Screen Recording** | To take the screenshot |
| **Automation → Microsoft Excel** | To open, check and save the workbook. macOS asks the first time the bot runs. |

## Run

```bash
python daily_report_bot.py
```

The bot starts after 3 seconds. **Don't touch the mouse or keyboard while it runs.**

**To stop the bot at any time, move the mouse into a corner of the screen** (PyAutoGUI's fail-safe).

Example terminal output:

```
Fetched data: Chennai: Overcast +24°C
Comment: Overcast: ideal for an evening walk, the sky has its AC on.
No report for today yet, creating a new workbook.
Working in Excel workbook: Book1
Header was missing - added it in row 1.
Verified row 2: 2026-12-12 23:55:48 | Chennai: Overcast +24°C | Overcast: ideal for an evening walk, the sky has its AC on.
Screenshot saved: .../daily-report-bot/daily_report_2026-12-12.png
Excel file saved: .../daily-report-bot/daily_report_2026-12-12.xlsx
Closed the workbook.
```

## Configuration

Edit these in `daily_report_bot.py`:

| What | Where |
|---|---|
| City / website | `url` in `main()` (e.g. `https://wttr.in/Mumbai?format=%l:+%C+%t`) |
| Spreadsheet app | `SPREADSHEET_APP = "excel"` or `"numbers"` |
| Funny comments | `CONDITION_COMMENTS` list |
| Output folder | `OUTPUT_DIR` |

## How it handles timing and focus

PyAutoGUI sends keystrokes to whatever window is in front, so the bot never assumes that a fixed wait was long enough:

- **Opening apps:** apps are opened by bundle ID, and the bot waits until the app is really in front before typing. If it doesn't come forward in time, the bot stops with a clear error instead of typing into the wrong window.
- **Copying the page:** the bot waits until the clipboard actually changes, and checks that the copied text contains a temperature (`°`).
- **Pasting values:** values are pasted rather than typed, because fast typing on macOS can leave Shift "stuck" (for example `23:43` became `23:$#`). Before each paste, the bot waits until the clipboard really holds the new value.
- **Pop-ups:** the bot presses **Esc** to dismiss pop-ups such as an App Store "Rate this app" prompt.
- **Workbook targeting:** the bot addresses its workbook by name, so another window coming to the front can't redirect the save or close.
- **Saving:** the bot confirms the `.xlsx` on disk was actually updated before it reports success.

## Project structure

```
W1_D3/
├── daily_report_bot.py      # the bot (single file)
├── README.md
└── daily-report-bot/        # output: report .xlsx + screenshot .png
```
