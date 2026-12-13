"""
cricbuzz_score.py
Social Eagle - Week 1, Day 3, Task 1: capture a live cricket score with Playwright

1. Opens cricbuzz.com and waits for the list of matches.
2. Picks a match that is in progress (falls back to the latest match).
3. Opens that match, waits until its score block has a score, prints it,
   and saves score.png.

Run headed (watch it):   python cricbuzz_score.py
Run headless:            python cricbuzz_score.py --headless
"""

import re
import sys

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

HOME = "https://www.cricbuzz.com/"

# --- Selectors (found by inspecting the real pages) --------------------------
# Home page: every match is a link to /live-cricket-scores/<id>/... whose
# title ends with its status, e.g.
#   title="India vs Sri Lanka, 1st ODI - Complete"
#   title="Bangladesh vs South Africa, 3rd T20I - Break"
# The home page shows no scores - only these links.
MATCH_LINK = 'a[href*="/live-cricket-scores/"][title]'

# Match page: the score sits in a block with a fixed id, e.g.
#   finished match -> id="sticky-mcomplete"
# [id^="sticky-m"] = "id starts with sticky-m", so a live match's block
# (whose id is likely to differ only in the ending) is matched too.
SCORE_BLOCK = '[id^="sticky-m"]'

# A real score: "345/4 (42.1)" or "340 (49.5)"
HAS_SCORE = re.compile(r"\d+\s*(/\s*\d+)?\s*\(\s*\d+(\.\d)?\s*\)")

# Statuses that mean the match is NOT in progress
FINISHED = ("complete", "won", "draw", "abandon", "no result", "tied")
NOT_STARTED = ("preview", "upcoming", "toss")

WAIT_MS = 20_000          # longest time to wait for anything (20 seconds)
SCREENSHOT = "score.png"


# --- Helpers ------------------------------------------------------------------
def one_line(text):
    """'IND\\n340(49.5)' -> 'IND 340 (49.5)'"""
    text = " ".join(text.split())                         # one line, single spaces
    text = re.sub(r"\s*\(\s*(.*?)\s*\)", r" (\1)", text)  # 'x( 49.5 )' -> 'x (49.5)'
    return re.sub(r"\s*/\s*", "/", text)                  # '345 / 4' -> '345/4'


def status_of(title):
    """'India vs Sri Lanka, 1st ODI - Complete' -> 'Complete'"""
    return title.rsplit(" - ", 1)[-1].strip() if " - " in title else ""


def is_in_progress(title):
    status = status_of(title).lower()
    return bool(status) and not any(w in status for w in FINISHED + NOT_STARTED)


def pick_matches(page):
    """Return up to two (title, href) pairs to try, best first:
    the first match in progress, then the latest match as a fallback."""
    links = page.locator(MATCH_LINK)
    matches = []
    for i in range(links.count()):
        link = links.nth(i)
        title, href = link.get_attribute("title"), link.get_attribute("href")
        if title and href and (title, href) not in matches:
            matches.append((title.strip(), href))

    live = [m for m in matches if is_in_progress(m[0])]
    order = live[:1] + matches[:1]          # in-progress first, then latest
    return list(dict.fromkeys(order))       # drop duplicates, keep order


def read_score(block):
    """Turn the score block into tidy lines: one per team, then the status."""
    rows = [one_line(t) for t in block.locator("div.flex-row").all_inner_texts()]
    rows = [r for r in rows if r]

    status = block.locator(".text-cbTextLink")
    status_text = one_line(status.first.inner_text()) if status.count() else ""

    if not rows:  # layout changed: fall back to the whole block's text
        return one_line(block.inner_text())
    return "\n".join(rows + ([status_text] if status_text else []))


# --- Main ---------------------------------------------------------------------
def main():
    headless = "--headless" in sys.argv

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        # A normal desktop window and browser name, so headless gets the same page
        page = browser.new_page(
            viewport={"width": 1366, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        page.set_default_timeout(WAIT_MS)

        try:
            # 1. Home page: wait for the match links (not a fixed sleep)
            print(f"Opening {HOME} ({'headless' if headless else 'headed'})")
            page.goto(HOME, wait_until="domcontentloaded")
            try:
                page.locator(MATCH_LINK).first.wait_for(state="attached")
            except PlaywrightTimeout:
                print("No matches listed on Cricbuzz right now.")
                page.screenshot(path=SCREENSHOT)
                print(f"saved {SCREENSHOT} (page as it looked)")
                return

            # 2. Try the best match first; if it has no score, try the next
            for title, href in pick_matches(page):
                print(f"Match: {title}")
                page.goto(HOME.rstrip("/") + href, wait_until="domcontentloaded")

                block = page.locator(SCORE_BLOCK).filter(has_text=HAS_SCORE).first
                try:
                    block.wait_for(state="visible")
                except PlaywrightTimeout:
                    print("  no score on this match yet - trying the next one")
                    continue

                # 3. Print and screenshot
                print(read_score(block))
                page.screenshot(path=SCREENSHOT)
                print(f"saved {SCREENSHOT}")
                return

            print("No match has a score right now.")
            page.screenshot(path=SCREENSHOT)
            print(f"saved {SCREENSHOT} (page as it looked)")

        finally:
            browser.close()


if __name__ == "__main__":
    main()