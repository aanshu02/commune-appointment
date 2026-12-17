# Commune appointment watcher

Checks https://afspraken.mechelen.be/ for an open slot in one month and books the first one it finds.
Runs free on GitHub Actions. Your details stay in your own repo's secrets.

Tested only for the activity "Migratie - NIET-EU nationaliteit inschrijving".
Other activities may have a different step 3 page and can fail. Test with BOOK=0 first.

## Disclaimer: read this first

**This is an unofficial hobby tool. It is not made, approved or supported by Stad Mechelen.**
It is shared as is, with no warranty (see LICENSE). **You run it at your own risk and on your own account.**

- **You are responsible for your use.** The author does not run, host, monitor or see anyone else's copy.
  Each copy runs in your own GitHub account with your own details.
  The author is not responsible or liable for anything that happens through your copy. That includes wrong, missed or duplicate bookings,
  a blocked IP address or account, a complaint, claim or fine from Stad Mechelen or anyone else, and any loss or damage.
  If the city or any other party contacts you about your use, that is between you and them.
- **What the city's terms say.** I read the Privacy and terms page of Stad Mechelen (https://www.mechelen.be/privacy-gebruiksvoorwaarden) on 16 December 2026.
  It does not mention automated use, and it does not allow it either. It says the city can change or stop its site and tools at any time,
  that the city accepts no liability for damage from using them, and that Belgian law applies, with only the courts of the Mechelen district competent.
  The terms can change, so read them yourself. If the city says automated use is not allowed, stop using this tool.
- **Belgian and EU rules.** This is not legal advice, and I have not checked it with a lawyer. Rules you should know about:
  the EU data protection rules (GDPR) and the Belgian law that applies them, and Belgian criminal law on unauthorised access to
  and disruption of computer systems. Check what applies to you.
- **Use it fairly.**
  - Use only your own details, or those of a person who clearly asked you to book for them. Do not collect other people's data.
  - Book only appointments you need. Cancel the ones you no longer need, so other residents can use the slot.
  - Do not run it more often than every 5 to 10 minutes. Do not run several copies for the same person. One watcher per person.
  - Do not try to get around limits, captchas or blocks. If the site blocks you or asks you to stop, stop.
  - Never share your secrets, tokens or app passwords with anyone, and never post them in an issue or a chat.
- **No guarantee it works.** The city can change its site at any time and the tool can then fail or book the wrong thing.
  Always check the PDFs and your e-mail, and keep checking the official site for your appointment.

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

- One booking only (v2): after a BOOKED or "booking unclear" result, the workflow disables itself, so it cannot book a second appointment. The mail for that run still goes out. To search again, open the Actions tab, pick the workflow and click Enable workflow.
- The cron-job.org job keeps calling a disabled workflow and gets an error. Pause that job too, or ignore it.
- Every run saves a PDF and a screenshot of each screen as the artifact `booking-pdfs`.
- Free private repos get 2,000 Actions minutes a month. A run costs 1 to 2. Do not run every minute all day.
- Booking bots can load the city system. Use one watcher per person and keep the interval sensible.
- Never paste your tokens or passwords into a chat or an issue.
