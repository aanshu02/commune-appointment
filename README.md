# Mechelen appointment watcher

Checks https://afspraken.mechelen.be/ for an open slot in one month and books the first one it finds.
Runs free on GitHub Actions. Your details stay in your own repo's secrets.

Tested only for the activity "Migratie - NIET-EU nationaliteit inschrijving".
Other activities may have a different step 3 page and can fail. Test with BOOK=0 first.

## Setup (10 minutes)

1. Make a **private** copy of this repo in your own GitHub account.
2. Repo Settings, Secrets and variables, Actions, **Secrets**:
   - `LAST_NAME`, `EMAIL`, `DOB` (dd/mm/yyyy), `PHONE` are required
   - `FIRST_NAME`, `NATIONAL_NUMBER`, `MOBILE` are optional
   - `MAIL_USER` (your Gmail address), `MAIL_PASSWORD` (a Gmail app password), `MAIL_TO` (where results go)
3. Same page, **Variables**:
   - `ACTIVITY` is the button text from step 1 of the site, for example `Migratie - NIET-EU`
   - `TARGET_MONTH` is the Dutch month name, for example `December` or `Februari`
   - `TARGET_YEAR`, for example `2026`
   - `TIME_FROM`, `TIME_TO` as HH:MM, optional
   - `BOOK` is `0` to only check, `1` to really book. Start with `0`.
   - `NOTIFY_ALL` is `1` to get a mail after every run
4. Actions tab, run the workflow once by hand. A green run with "No open days" means it works.
5. GitHub's own schedule is unreliable. Use a free trigger at https://cron-job.org:
   - Token: github.com/settings/personal-access-tokens, only your repo, permission Actions read and write, 30 days
   - POST `https://api.github.com/repos/<you>/<repo>/actions/workflows/watch.yml/dispatches`
   - Headers `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `User-Agent: watcher`
   - Body `{"ref":"main"}`, timezone Europe/Brussels
   - Expect an HTTP 204 on the test run

## Good to know

- After a booking, set `BOOK` to `0`, or it keeps booking more.
- Every run saves a PDF and a screenshot of each screen as the artifact `booking-pdfs`.
- Free private repos get 2,000 Actions minutes a month. A run costs 1 to 2. Do not run every minute all day.
- Booking bots can load the city's system. Use one watcher per person and keep the interval sensible.
- Never paste your tokens or passwords into a chat or an issue.
