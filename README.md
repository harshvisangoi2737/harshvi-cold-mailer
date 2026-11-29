# harshvi-cold-mailer

Research-outreach mailer. Built on [darkhound667/cold-mailer](https://github.com/darkhound667/cold-mailer) and
[Accayo14/Cold-mail-outreach-automation](https://github.com/Accayo14/Cold-mail-outreach-automation) (MIT, see `LICENSE`).

1. `scripts/import_professors.py`: professor list to `data/professors.json` (git-ignored)
2. `src/generate/drafts.py`: one draft per professor in `review/` (git-ignored)
3. `scripts/dry_run_queue.py --to <sender address>`: test mails to the sender only
4. `src/schedule/queue_emails.py queue --dry-run`, then `queue --push` after approval
5. `.github/workflows/tick.yml` sends at 08:30 professor-local time, one per minute

Secrets: `SENDER_EMAIL`, `SMTP_USER`, `SENDER_APP_TOKEN`, `DATA_KEY`, `DASHBOARD_PASSPHRASE`.
Tests: `python -m unittest discover -s tests`
