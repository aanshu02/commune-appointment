# Commune appointment watcher

Checks https://afspraken.mechelen.be/ for an open slot in one month and books the first one it finds.
Runs free on GitHub Actions. Your details stay in your own repo's secrets.

Tested only for the activity "Migratie - NIET-EU nationaliteit inschrijving".
Other activities may have a different step 3 page and can fail. Test with BOOK=0 first.

## Setup (10 minutes)

1. Make a **private** copy of this repo in your own GitHub account.
2. Repo Settings, Secrets and variables, Actions, **Secrets**:
   - `LAST_NAME`, `EMAIL`, `DOB` (dd/mm/yyyy), `PHONE` are required
   - `FIRST_NAME`, `NATIONAL_NUMBER`, `MOBILE` are optional
   - `MAIL_USER`, `MAIL_PASSWORD`, `MAIL_TO` for result mails (see "Get e-mails" below)
3. Same page, **Variables**:
   - `ACTIVITY` is the button text from step 1 of the site, for example `Migratie - NIET-EU`
   - `TARGET_MONTH` is the Dutch month name, for example `December` or `Februari`
   - `TARGET_YEAR`, for example `2026`
   - `TIME_FROM`, `TIME_TO` as HH:MM, optional
   - `BOOK` is `0` to only check, `1` to really book. Start with `0`.
   - `NOTIFY_ALL` is `1` to get a mail after every run, `0` for mails only on a booking, an unclear result or an error
4. Actions tab, run the workflow once by hand. A green run with "No open days" means it works.
5. GitHub's own schedule is unreliable. Use a free trigger at https://cron-job.org:
   - Token: github.com/settings/personal-access-tokens, only your repo, permission Actions read and write, 30 days
   - POST `https://api.github.com/repos/<you>/<repo>/actions/workflows/watch.yml/dispatches`
   - Headers `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `User-Agent: watcher`
   - Body `{"ref":"main"}`, timezone Europe/Brussels
   - Expect an HTTP 204 on the test run

## Get e-mails

The workflow sends the result by mail through Gmail. You need a Gmail account and an **app password**.
A normal Gmail password does not work.

1. Turn on 2-step verification: https://myaccount.google.com/security
2. Open https://myaccount.google.com/apppasswords and create an app password. Name it anything, for example `watcher`.
3. Google shows 16 letters. Copy them and remove the spaces.
4. Add three repo **Secrets**:
   - `MAIL_USER` is your full Gmail address, for example `name@gmail.com`
   - `MAIL_PASSWORD` is the 16-letter app password
   - `MAIL_TO` is the address that should receive the results. It can be the same Gmail address or any other.
5. Set the variable `NOTIFY_ALL` to `1`, run the workflow once by hand and check that a mail arrives. Check spam too.
6. Set `NOTIFY_ALL` back to `0` when it works, so you only get mail that matters.

What the subject line tells you:

| Subject | Meaning |
|---|---|
| no open slot | Nothing open (only sent when `NOTIFY_ALL` is 1) |
| BOOKED | A booking went through. PDFs are attached. |
| booking unclear, check mail | The page showed an error or no clear confirmation. Check the PDFs and the city mail. |
| slot open, not booked | A slot exists but `BOOK` is not 1 |
| script error | The script crashed. Open the run for the log. |

Other mail providers: change `server_address` and `server_port` in `.github/workflows/watch.yml` to the SMTP settings
of your provider, and use that provider's app password.
If the mail step fails, the run still works. The PDFs are also in the run's artifact `booking-pdfs`.
The city also sends its own confirmation to the e-mail address you give as `EMAIL`.

## Good to know

- After a booking, set `BOOK` to `0`, or it keeps booking more.
- Every run saves a PDF and a screenshot of each screen as the artifact `booking-pdfs`.
- Free private repos get 2,000 Actions minutes a month. A run costs 1 to 2. Do not run every minute all day.
- Booking bots can load the city system. Use one watcher per person and keep the interval sensible.
- Never paste your tokens or passwords into a chat or an issue.
