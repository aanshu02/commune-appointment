"""Watch afspraken.mechelen.be for open slots in one month and optionally book one.

Env: ACTIVITY (exact or partial button text from step 1, e.g. "Aanvraag reispaspoort")
     LAST_NAME EMAIL DOB PHONE (required), FIRST_NAME, NATIONAL_NUMBER, MOBILE (optional)
     BOOK=1 to really book (default: dry run, stops before the final confirm)
     TARGET_MONTH=Januari..December (default December), TARGET_YEAR (default 2026)
     TIME_FROM / TIME_TO as HH:MM to limit slot times (default: any)
Output: out/ holds a PDF, a text dump and a PNG of every screen, plus details.json.
Exit codes: 0 no slot, 10 slot found (dry run), 11 booked, 12 booking unclear/failed, 1 error.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://afspraken.mechelen.be/"
ACTIVITY = os.environ.get("ACTIVITY", "")
MONTH = (os.environ.get("TARGET_MONTH") or "December")
YEAR = (os.environ.get("TARGET_YEAR") or "2026")
BOOK = os.environ.get("BOOK") == "1"
TIME_FROM = (os.environ.get("TIME_FROM") or "00:00")
TIME_TO = (os.environ.get("TIME_TO") or "23:59")
OUT = Path("out")
ERROR_RE = re.compile(r"fout opgetreden|er is iets misgegaan|helaas", re.I)
OK_RE = re.compile(r"afspraak is gemaakt|afspraak is bevestigd", re.I)

steps_log = []


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def summary(msg):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(msg + "\n")


def env(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"missing env {name}")
    return value


def capture(page, name):
    """Save PDF, PNG and visible text of the current screen. Returns the text."""
    OUT.mkdir(exist_ok=True)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    text = page.inner_text("body")
    extra = page.evaluate(
        "() => [...document.querySelectorAll('input,select,textarea')]"
        ".filter(e => e.type !== 'hidden' && (e.type !== 'radio' || e.checked))"
        ".map(e => (e.labels?.[0]?.innerText || e.name || e.id) + ': ' + "
        "(e.tagName === 'SELECT' ? e.options[e.selectedIndex]?.text : e.value)).join('\\n')"
    )
    (OUT / f"{name}.txt").write_text(
        f"{stamp}\n{page.url}\n\n--- visible text ---\n{text}\n\n--- field values ---\n{extra}\n",
        encoding="utf-8",
    )
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
    try:
        page.pdf(path=str(OUT / f"{name}.pdf"), format="A4", print_background=True)
    except Exception as e:  # pdf only works in headless chromium
        log(f"pdf failed for {name}: {e}")
    steps_log.append({"step": name, "time": stamp, "url": page.url})
    return text


def open_calendar(page):
    """Open the date picker. The date input is sometimes not visible, so try three ways."""
    cal = page.locator("#date-select")
    cal.wait_for(state="attached")
    attempts = (
        lambda: cal.click(force=True, timeout=8000),
        lambda: page.get_by_role("button", name=re.compile("kalender te openen")).click(force=True, timeout=8000),
        lambda: cal.evaluate("el => el.click()"),
    )
    for attempt in attempts:
        try:
            attempt()
            page.get_by_role("dialog").wait_for(state="visible", timeout=5000)
            return
        except Exception as e:
            log(f"open calendar retry: {str(e).splitlines()[0]}")
    raise RuntimeError("could not open the calendar")


def save_details(**kw):
    OUT.mkdir(exist_ok=True)
    (OUT / "details.json").write_text(
        json.dumps({**kw, "steps": steps_log}, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def main():
    if not ACTIVITY:
        sys.exit("missing env ACTIVITY (the activity button text from step 1)")
    person = {k: env(k) for k in ("LAST_NAME", "EMAIL", "DOB", "PHONE")}
    for k in ("FIRST_NAME", "NATIONAL_NUMBER", "MOBILE"):
        person[k] = os.environ.get(k, "")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(locale="nl-BE", timezone_id="Europe/Brussels", viewport={"width": 1280, "height": 900})
        for attempt in range(1, 4):  # the site is sometimes slow; "networkidle" never settles
            try:
                page.goto(URL, wait_until="domcontentloaded", timeout=60000)
                activity = page.get_by_role("button", name=re.compile(re.escape(ACTIVITY), re.I)).first
                activity.wait_for(state="visible", timeout=60000)
                break
            except Exception as e:
                log(f"load attempt {attempt} failed: {str(e).splitlines()[0]}")
                if attempt == 3:
                    raise
                page.wait_for_timeout(5000)
        activity.click()
        capture(page, "01_activity")
        for _ in range(2):
            page.get_by_role("button", name=re.compile("Ga verder naar stap")).click()
            page.wait_for_timeout(1500)
        open_calendar(page)
        dialog = page.get_by_role("dialog")
        dialog.get_by_role("combobox", name="Jaar").select_option(label=YEAR)
        dialog.get_by_role("combobox", name="Maand").select_option(label=MONTH)
        page.wait_for_timeout(1500)

        day_re = re.compile(r"Datum is beschikbaar")
        days = dialog.locator("td button", has_text=day_re)
        count = days.count()
        log(f"{MONTH} {YEAR}: {count} open day(s)")
        if count == 0:
            summary(f"No open days in {MONTH} {YEAR}.")
            browser.close()
            return 0
        capture(page, "02_calendar_open_days")

        slot = None
        for i in range(count):
            label = days.nth(i).inner_text().replace("\n", " ").strip()
            days.nth(i).click()
            page.wait_for_timeout(1200)
            times = [
                o.strip() for o in page.get_by_label("Tijd").locator("option").all_text_contents()
                if re.fullmatch(r"\d{1,2}:\d{2}", o.strip())
                and TIME_FROM <= o.strip().zfill(5) <= TIME_TO
            ]
            if times:
                slot = {"day": label, "time": times[0], "all_times": times}
                log(f"slot found: {slot}")
                break
            open_calendar(page)
            dialog = page.get_by_role("dialog")
            days = dialog.locator("td button", has_text=day_re)
        if not slot:
            summary("Open days found, but no time inside the wanted window.")
            browser.close()
            return 0

        page.get_by_label("Tijd").select_option(slot["time"])
        capture(page, "03_slot_selected")
        page.get_by_role("button", name=re.compile("Ga verder naar stap")).click()
        page.wait_for_timeout(1500)

        for label, key in (("Voornaam", "FIRST_NAME"), ("Achternaam", "LAST_NAME"), ("E-mailadres", "EMAIL"),
                           ("Geboortedatum", "DOB"), ("Rijksregisternummer", "NATIONAL_NUMBER"),
                           ("Telefoonnummer", "PHONE"), ("Mobiel nummer", "MOBILE")):
            field = page.get_by_label(label)
            if person[key] and field.count():
                field.first.fill(person[key])
            elif not field.count():
                log(f"form has no field '{label}', skipped")
        capture(page, "04_details_filled")
        info = {"activity": ACTIVITY,
                "slot": slot, "person": person, "booked": False}

        if not BOOK:
            save_details(**info, result="dry run, slot open, not booked")
            summary(f"SLOT OPEN (dry run, not booked): {slot['day']} at {slot['time']}")
            browser.close()
            return 10

        # Click through remaining screens one at a time. Never click after a final verdict.
        verdict = "unclear"
        for n in range(5, 9):
            btn = page.get_by_role(
                "button", name=re.compile("Ga verder naar stap|Bevestig|Afspraak (maken|bevestigen)")
            ).last
            if btn.count() == 0:
                break
            btn.click()
            page.wait_for_timeout(4000)  # error toasts appear late
            text = capture(page, f"{n:02d}_after_click")
            if ERROR_RE.search(text):
                verdict = "error"
                break
            if OK_RE.search(text):
                verdict = "ok"
                break

        info["booked"] = verdict == "ok"
        save_details(**info, result=verdict)
        if verdict == "ok":
            summary(f"BOOKED: {slot['day']} at {slot['time']}. PDFs in artifact 'out'.")
            browser.close()
            return 11
        summary(f"Booking {verdict} for {slot['day']} at {slot['time']}. Check e-mail and the PDFs in artifact 'out'.")
        browser.close()
        return 12


if __name__ == "__main__":
    # one retry: a transient page glitch must not cost a cancelled slot
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as e:
        log(f"first attempt failed: {e}")
        steps_log.clear()
        sys.exit(main())
