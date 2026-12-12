"""
Daily Report Bot (macOS + Google Chrome + Apple Numbers or Microsoft Excel)

1. Opens Chrome, loads a weather page and copies the weather text.
2. Builds a fun comment from the live weather (rain, clouds, sun, heat...).
3. Opens today's report in the spreadsheet app (or a new sheet), adds the
   header row if it is missing, and appends a row:
       Date & Time | Fetched Data | Comment
4. Takes a screenshot of the final sheet: daily-report-bot/daily_report_YYYY-MM-DD.png
5. Saves it as daily-report-bot/daily_report_YYYY-MM-DD.xlsx.

Safety: slam the mouse into any screen corner to abort (PyAutoGUI FAILSAFE).
"""

import os
import random
import re
import subprocess
import time
from datetime import datetime

import pyautogui
import pyperclip

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3

# Which spreadsheet app to drive: "numbers" or "excel"
SPREADSHEET_APP = "excel"

# Save the .xlsx and the screenshot into the "daily-report-bot" folder next to this script
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "daily-report-bot")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Apps are opened by bundle id, so the app's file name doesn't matter
# (e.g. Numbers is installed as "Numbers Creator Studio.app").
CHROME = "com.google.Chrome"
NUMBERS = "com.apple.Numbers"
EXCEL = "com.microsoft.Excel"


# ---------------------------------------------------------------- helpers

def mac_hotkey(*keys):
    """Cmd-shortcut helper: hold modifiers, press the last key, release."""
    for key in keys[:-1]:
        pyautogui.keyDown(key)
        time.sleep(0.08)
    pyautogui.press(keys[-1])
    time.sleep(0.08)
    for key in reversed(keys[:-1]):
        pyautogui.keyUp(key)


def frontmost_bundle_id():
    """Bundle id of the app currently in front (macOS lsappinfo, no permissions needed)."""
    front = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()
    info = subprocess.run(["lsappinfo", "info", "-only", "bundleid", front],
                          capture_output=True, text=True).stdout
    # Output looks like: "CFBundleIdentifier"="com.apple.Numbers"
    return info.split("=")[-1].strip().strip('"')


def bring_to_front(bundle_id, timeout=20):
    """Launch/activate an app and WAIT until it is really the front window."""
    subprocess.run(["open", "-b", bundle_id], check=True)
    start = time.time()
    while time.time() - start < timeout:
        if frontmost_bundle_id() == bundle_id:
            time.sleep(1.5)  # let the window finish drawing
            return
        time.sleep(0.5)
    raise RuntimeError(f"{bundle_id} did not come to the front within {timeout}s "
                       f"(front app is '{frontmost_bundle_id()}')")


def wait_for_clipboard_change(old_value, timeout=10):
    """Wait until the clipboard holds something new (i.e. the copy worked)."""
    start = time.time()
    while time.time() - start < timeout:
        value = pyperclip.paste()
        if value and value != old_value:
            return value
        time.sleep(0.3)
    raise RuntimeError("Copy from the web page failed: clipboard did not change.")


def wait_for_file(path, timeout=20):
    start = time.time()
    while time.time() - start < timeout:
        if os.path.exists(path):
            return True
        time.sleep(0.5)
    return False


def set_clipboard(value, timeout=3):
    """Copy text and wait until the clipboard really holds it, so Cmd+V
    never pastes the previous value."""
    pyperclip.copy(value)
    start = time.time()
    while pyperclip.paste() != value and time.time() - start < timeout:
        time.sleep(0.1)
    time.sleep(0.2)


def paste_cell(value):
    """Paste a value into the active cell, then Tab to the next cell.
    Pasting (instead of typing) handles symbols like ° and emoji."""
    set_clipboard(value)
    mac_hotkey("command", "v")
    time.sleep(0.4)
    pyautogui.press("tab")


def type_cell(value):
    """Enter a value into the active Numbers cell, then Tab.
    Typing whole strings with pyautogui.write() on macOS can leave Shift "stuck"
    (e.g. '23:43' became '23:$#'), so instead: type one plain letter to start
    editing the cell, select it, and paste the real value over it."""
    pyautogui.press("x")             # starts editing the cell
    time.sleep(0.2)
    mac_hotkey("command", "a")       # select the text inside the cell
    set_clipboard(value)
    mac_hotkey("command", "v")       # replace it with the value (handles ° and emoji)
    time.sleep(0.3)
    pyautogui.press("tab")
    time.sleep(0.2)


def write_rows(rows, cell_writer):
    """Write rows starting at the selected cell.
    Tab..Tab..Return jumps back to the first column of the next row
    (both Numbers and Excel behave this way)."""
    for row in rows:
        for value in row:
            cell_writer(value)
        pyautogui.press("enter")
        time.sleep(0.3)


def numbers_cell_value(cell):
    """Read a cell of the front Numbers document back (used to verify the typing worked)."""
    script = (f'tell application id "{NUMBERS}" to get value of cell "{cell}" '
              f'of {TABLE}')
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=30)
    value = result.stdout.strip()
    return "" if value == "missing value" else value


# ---------------------------------------------------------------- step 1: browser

def fetch_weather_from_chrome(url):
    bring_to_front(CHROME)

    # New tab -> focus the address bar -> paste the URL -> load.
    # (Pasting avoids dropped/auto-completed keystrokes turning it into a Google search.)
    mac_hotkey("command", "t")
    time.sleep(1)
    mac_hotkey("command", "l")
    time.sleep(0.3)
    pyperclip.copy(url)
    mac_hotkey("command", "v")
    time.sleep(0.5)
    pyautogui.press("enter")
    time.sleep(5)  # page load

    # Click in the middle of the page so Cmd+A selects page text, not the address bar
    width, height = pyautogui.size()
    pyautogui.click(width // 2, height // 2)
    time.sleep(0.3)

    # Copy all text on the page
    pyperclip.copy("")  # clear, so we can detect the new copy
    mac_hotkey("command", "a")
    time.sleep(0.3)
    mac_hotkey("command", "c")
    text = wait_for_clipboard_change("")
    mac_hotkey("command", "w")  # close the weather tab so tabs don't pile up

    # Keep the first non-empty line only (e.g. "Chennai: ☁️ +24°C")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    weather = next((line for line in lines if "°" in line), "")
    if not weather:
        raise RuntimeError(f"Weather text not found on the page. Copied text began with: {text[:80]!r}")
    return " ".join(weather.split())


# ---------------------------------------------------------------- dynamic comment

# Keyword(s) found in the condition text -> pool of comments (one is picked at random)
CONDITION_COMMENTS = [
    (("thunder", "storm"), [
        "Thunderstorm alert! Stay indoors, even Thor is working from home today.",
        "Lightning outside - perfect day to charge your phone, not yourself.",
    ]),
    (("rain", "drizzle", "shower"), [
        "It's going to rain - umbrella is mandatory, excuses are optional.",
        "Rainy day: chai + bajji is the official meal plan.",
        "Rain expected. Cricket is cancelled, Netflix is confirmed.",
    ]),
    (("snow", "sleet", "ice"), [
        "Snow?! Build a snowman, then call the news channel.",
    ]),
    (("fog", "mist", "haze", "smoke"), [
        "Foggy out there - drive slow, the road is playing hide and seek.",
        "Hazy skies: great for mysterious selfies, bad for spotting autos.",
    ]),
    (("overcast", "cloud"), [
        "Cloudy and calm - perfect weather for sports without getting roasted.",
        "Clouds are on duty today, the sun took a sick leave.",
        "Overcast: ideal for an evening walk, the sky has its AC on.",
    ]),
    (("sun", "clear"), [
        "Clear skies - perfect weather for sports and outdoor plans!",
        "Sunny day: sunglasses on, sunscreen on, excuses off.",
    ]),
]


def weather_comment(weather_text):
    """Build a fun comment from the fetched text, e.g. 'Chennai: Light rain +24°C'."""
    text = weather_text.lower()

    pool = ["Weather is doing its own thing today - stay flexible!"]
    for keywords, comments in CONDITION_COMMENTS:
        if any(word in text for word in keywords):
            pool = comments
            break
    comment = random.choice(pool)

    # Add a temperature remark
    match = re.search(r"([+-]?\d+)\s*°", weather_text)
    if match:
        temp = int(match.group(1))
        if temp >= 35:
            comment += f" ({temp}°C - you can fry an omelette on the bike seat.)"
        elif temp >= 30:
            comment += f" ({temp}°C - hydrate like it's your job.)"
        elif temp <= 15:
            comment += f" ({temp}°C - hoodie season activated.)"
    return comment


# ---------------------------------------------------------------- step 2-4: Numbers

# Set to the report document by name once it is open (see open_numbers_document),
# so alerts or other windows coming to the front can't redirect the commands.
DOC = 'front document'
TABLE = f'table 1 of sheet 1 of {DOC}'


def numbers(script_body, timeout=60):
    """Run an AppleScript command inside Numbers and return its text output."""
    script = f'tell application id "{NUMBERS}"\n{script_body}\nend tell'
    result = subprocess.run(["osascript", "-e", script],
                            capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        raise RuntimeError(f"Numbers script failed: {result.stderr.strip()}")
    return result.stdout.removesuffix("\n")


def dismiss_alerts():
    """Press Esc to close pop-ups (e.g. the App Store "Rate Numbers" prompt).
    Esc chooses "Not Now"/"Cancel" and does nothing harmful in the sheet."""
    pyautogui.press("esc")
    time.sleep(0.5)


def numbers_document_count():
    return int(numbers("count of documents") or 0)


def numbers_column_a():
    """Text of every cell in column A (empty string for blank cells), top to bottom."""
    out = numbers(f'''
        set out to ""
        tell {TABLE}
            repeat with r from 1 to row count
                set v to value of cell 1 of row r
                if v is missing value then set v to ""
                if r > 1 then set out to out & "|~|"
                set out to out & (v as text)
            end repeat
        end tell
        return out''')
    return out.split("|~|")


def numbers_select_cell(cell):
    """Put the cell cursor on a cell (e.g. "A5") so PyAutoGUI can type into it."""
    numbers(f'set selection range of {TABLE} to range "{cell}" of {TABLE}')
    time.sleep(0.5)


def type_row(values):
    for value in values:
        type_cell(value)


def open_numbers_document(xlsx_path):
    """Open today's report if it exists, otherwise a new blank sheet.
    Waits until the new document is really open."""
    bring_to_front(NUMBERS, timeout=40)
    before = numbers_document_count()

    if os.path.exists(xlsx_path):
        print(f"Today's report exists, adding a row to it: {xlsx_path}")
        subprocess.run(["open", "-b", NUMBERS, xlsx_path], check=True)
    else:
        print("No report for today yet, creating a new sheet.")
        mac_hotkey("command", "n")  # template chooser opens with "Blank" selected
        time.sleep(3)
        pyautogui.press("enter")

    start = time.time()
    while numbers_document_count() <= before:
        if time.time() - start > 40:
            raise RuntimeError("Numbers did not open the document within 40s.")
        time.sleep(0.5)
    bring_to_front(NUMBERS)
    time.sleep(2)

    global DOC, TABLE
    name = numbers("get name of front document")
    DOC = f'document "{name}"'
    TABLE = f'table 1 of sheet 1 of {DOC}'
    print(f"Working in Numbers document: {name}")


def create_numbers_report(header, data_row, xlsx_path, screenshot_path):
    open_numbers_document(xlsx_path)

    dismiss_alerts()

    # ---- 1. Make sure the header row exists
    col_a = numbers_column_a()
    ignore = {"", "Table 1"}  # "Table 1" is the table title Numbers exports as a row
    if header[0] in col_a:
        header_row = col_a.index(header[0]) + 1
        print(f"Header found in row {header_row}.")
    else:
        data_rows = [i for i, v in enumerate(col_a, start=1) if v not in ignore]
        if data_rows:
            # Old rows without a header: insert an empty row above them for the header
            header_row = data_rows[0]
            numbers(f'tell {TABLE} to add row above row {header_row}')
        else:
            header_row = next(i for i, v in enumerate(col_a, start=1) if v == "")
        numbers_select_cell(f"A{header_row}")
        type_row(header)
        print(f"Header was missing - added it in row {header_row}.")

    # ---- 2. Next empty row after the last filled row -> today's data
    col_a = numbers_column_a()
    last_filled = max(i for i, v in enumerate(col_a, start=1) if v not in ignore)
    target_row = last_filled + 1
    if target_row > len(col_a):
        numbers(f'tell {TABLE} to add row below last row')
    # Keep the timestamp as plain text, exactly as generated (Numbers would
    # otherwise convert it into a date value)
    numbers(f'set format of cell "A{target_row}" of {TABLE} to text')
    numbers_select_cell(f"A{target_row}")
    type_row(data_row)
    pyautogui.press("enter")
    time.sleep(1)

    # ---- 3. Verify the data really landed in the sheet before exporting
    for column, expected in zip("ABC", data_row):
        cell = f"{column}{target_row}"
        actual = numbers_cell_value(cell)
        if actual != expected:
            print(f"WARNING: {cell} came out as {actual!r} - correcting it to {expected!r}")
            safe = expected.replace("\\", "\\\\").replace('"', '\\"')
            numbers(f'set value of cell "{cell}" of {TABLE} to "{safe}"')
    saved = [numbers_cell_value(f"{c}{target_row}") for c in "ABC"]
    print(f"Verified row {target_row}: {' | '.join(saved)}")

    # ---- 4. Screenshot of the final sheet
    pyautogui.screenshot().save(screenshot_path)
    print(f"Screenshot saved: {screenshot_path}")

    # ---- 5. Export to .xlsx (Numbers' own "export ... as Microsoft Excel").
    # Export to a temp name first, then replace the old file in one step.
    tmp_path = xlsx_path.replace(".xlsx", "_tmp.xlsx")
    if os.path.exists(tmp_path):
        os.remove(tmp_path)
    dismiss_alerts()
    numbers(f'export {DOC} to POSIX file "{tmp_path}" as Microsoft Excel')
    if not wait_for_file(tmp_path):
        raise RuntimeError("Export to Excel failed: no file was written.")
    os.replace(tmp_path, xlsx_path)
    print(f"Excel file saved: {xlsx_path}")

    # Close the working copy without saving a .numbers file (the .xlsx is the report)
    numbers(f"close {DOC} saving no")
    print("Closed the Numbers working copy.")


# ---------------------------------------------------------------- step 2-4: Excel

# Set to the report workbook by name once it is open (see open_excel_workbook)
WB = "active workbook"
WS = f"worksheet 1 of {WB}"


def excel(script_body, timeout=60):
    """Run an AppleScript command inside Excel and return its text output."""
    script = f'tell application id "{EXCEL}"\n{script_body}\nend tell'
    result = subprocess.run(["osascript", "-e", script],
                            capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        raise RuntimeError(f"Excel script failed: {result.stderr.strip()}")
    return result.stdout.removesuffix("\n")


def excel_workbook_count():
    return int(excel("count of workbooks") or 0)


def excel_cell(cell):
    """Text shown in a cell ("" if empty)."""
    return excel(f'get string value of range "{cell}" of {WS}')


def excel_column_a():
    """Text of column A, top to bottom, up to the last used row."""
    out = excel(f"""
        set ur to used range of {WS}
        set lastRow to (first row index of ur) + (count of rows of ur) - 1
        set out to ""
        repeat with r from 1 to lastRow
            if r > 1 then set out to out & "|~|"
            set out to out & (string value of range ("A" & r) of {WS})
        end repeat
        return out""")
    return out.split("|~|")


def excel_select_cell(cell):
    """Put the cell cursor on a cell (e.g. "A5") so PyAutoGUI can type into it."""
    excel(f'select range "{cell}" of {WS}')
    time.sleep(0.5)


def open_excel_workbook(xlsx_path):
    """Open today's report if it exists, otherwise a new blank workbook."""
    global WB, WS
    bring_to_front(EXCEL, timeout=40)  # Excel can be slow to start
    before = excel_workbook_count()

    if os.path.exists(xlsx_path):
        print(f"Today's report exists, adding a row to it: {xlsx_path}")
        subprocess.run(["open", "-b", EXCEL, xlsx_path], check=True)
    else:
        print("No report for today yet, creating a new workbook.")
        mac_hotkey("command", "n")  # new blank workbook (also works from the start gallery)

    start = time.time()
    while excel_workbook_count() <= before:
        if time.time() - start > 40:
            raise RuntimeError("Excel did not open the workbook within 40s.")
        time.sleep(0.5)
    bring_to_front(EXCEL)
    time.sleep(2)
    dismiss_alerts()

    name = excel("get name of active workbook")
    WB = f'workbook "{name}"'
    WS = f"worksheet 1 of {WB}"
    print(f"Working in Excel workbook: {name}")


def create_excel_report(header, data_row, xlsx_path, screenshot_path):
    global WB, WS
    open_excel_workbook(xlsx_path)
    existing_file = os.path.exists(xlsx_path)

    # ---- 1. Make sure the header row exists
    col_a = excel_column_a()
    ignore = {"", "Table 1"}  # "Table 1" = title row left by old Numbers exports
    if header[0] in col_a:
        header_row = col_a.index(header[0]) + 1
        print(f"Header found in row {header_row}.")
    else:
        data_rows = [i for i, v in enumerate(col_a, start=1) if v not in ignore]
        if data_rows:
            # Old rows without a header: insert an empty row above them for the header
            header_row = data_rows[0]
            excel(f'insert into range (entire row of range "A{header_row}" of {WS}) shift shift down')
        else:
            header_row = 1
        excel_select_cell(f"A{header_row}")
        for value in header:
            paste_cell(value)
        pyautogui.press("enter")
        print(f"Header was missing - added it in row {header_row}.")

    # ---- 2. Next empty row after the last filled row -> today's data
    col_a = excel_column_a()
    filled = [i for i, v in enumerate(col_a, start=1) if v not in ignore]
    target_row = max(filled) + 1
    # Keep the timestamp as plain text, exactly as generated
    excel(f'set number format of range "A{target_row}" of {WS} to "@"')
    excel_select_cell(f"A{target_row}")
    for value in data_row:
        paste_cell(value)
    pyautogui.press("enter")
    time.sleep(1)

    # ---- 3. Verify every cell of the new row; fix anything that came out wrong
    for column, expected in zip("ABC", data_row):
        cell = f"{column}{target_row}"
        actual = excel_cell(cell)
        if actual != expected:
            print(f"WARNING: {cell} came out as {actual!r} - correcting it to {expected!r}")
            safe = expected.replace("\\", "\\\\").replace('"', '\\"')
            excel(f'set value of range "{cell}" of {WS} to "{safe}"')
    saved = [excel_cell(f"{c}{target_row}") for c in "ABC"]
    print(f"Verified row {target_row}: {' | '.join(saved)}")

    # Bold header + readable column widths for the screenshot
    excel(f'set bold of font object of range "A{header_row}:C{header_row}" of {WS} to true')
    excel(f'autofit columns of range "A:C" of {WS}')
    excel_select_cell(f"A{target_row + 1}")
    time.sleep(1)

    # ---- 4. Screenshot of the final sheet
    dismiss_alerts()
    bring_to_front(EXCEL)
    pyautogui.screenshot().save(screenshot_path)
    print(f"Screenshot saved: {screenshot_path}")

    # ---- 5. Save as .xlsx, then close the workbook
    before = os.path.getmtime(xlsx_path) if existing_file else 0
    if existing_file:
        excel(f"save {WB}")
    else:
        excel(f'save workbook as {WB} filename "{xlsx_path}" file format Excel XML file format')
        WB = f'workbook "{os.path.basename(xlsx_path)}"'  # Save As renames the workbook

    start = time.time()
    while not (os.path.exists(xlsx_path) and os.path.getmtime(xlsx_path) > before):
        if time.time() - start > 20:
            raise RuntimeError("Saving the Excel file failed: the file was not updated.")
        time.sleep(0.5)
    print(f"Excel file saved: {xlsx_path}")

    excel(f"close {WB} saving no")
    print("Closed the workbook.")


# ---------------------------------------------------------------- main

def main():
    today = datetime.now().strftime("%Y-%m-%d")
    # Custom wttr.in format -> one line like "Chennai: Light rain +24°C"
    url = "https://wttr.in/Chennai?format=%l:+%C+%t"
    xlsx_path = os.path.join(OUTPUT_DIR, f"daily_report_{today}.xlsx")
    screenshot_path = os.path.join(OUTPUT_DIR, f"daily_report_{today}.png")

    print("Starting in 3 seconds... do not touch the mouse or keyboard.")
    print("(Abort any time by moving the mouse into a screen corner.)")
    time.sleep(3)

    fetched = fetch_weather_from_chrome(url)
    print(f"Fetched data: {fetched}")

    comment = weather_comment(fetched)  # generated from the live weather
    print(f"Comment: {comment}")

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # generated at run time
    header = ["Date & Time", "Fetched Data", "Comment"]
    data_row = [timestamp, fetched, comment]

    if SPREADSHEET_APP == "numbers":
        create_numbers_report(header, data_row, xlsx_path, screenshot_path)
    else:
        create_excel_report(header, data_row, xlsx_path, screenshot_path)
    print("Done! Daily report complete.")


if __name__ == "__main__":
    main()
