# OggyMax: Hosted 20-Student Pilot

This bundle includes the OggyMax nebula-theme website **plus a central Flask feedback system** to support 20 students. Author: Shankar. Co-author names remain printed in the footer.

## What works
- Public student homepage at `/`, with all existing tools.
- Optional feedback form, bug reports and feature votes submitted to a central database.
- Aggregate-only tool-open counting, no name or identity transmitted for analytics.
- Password-protected Shankar dashboard at `/admin` and CSV exports.
- One vote per browser token per feature. This is a convenience limit, not abuse-proof identity verification.

## Test locally
1. Install Python 3.11+ and run `pip install -r requirements.txt`.
2. Set `ADMIN_PASSWORD` to a long secret and `SECRET_KEY` to a stable random string (never put secrets in Git).
3. Run `python app.py` and visit `http://localhost:5000`.
4. Visit `http://localhost:5000/admin` and sign in.
SQLite is used *only for local development*, in `pilot.db`.

## Publish one student link with Render
1. Extract this ZIP to a new GitHub repository (private if preferred).
2. Create a **persistent PostgreSQL** database accessible to your Render web service. Copy its connection URL. Do not publish it.
3. Connect the repository in [Render](https://render.com) using New > Web Service, or its `render.yaml` blueprint. Use Python, `pip install -r requirements.txt`, and `gunicorn app:app`.
4. Set these environment variables on the hosting service:
   - `DATABASE_URL`: PostgreSQL connection URL with credentials, supplied by your database host.
   - `ADMIN_PASSWORD`: a strong private password **only Shankar should know**.
   - `SECRET_KEY`: a long random secret (at least 32 bytes). Keep it stable across redeploys.
5. Deploy. Open `/health` to confirm server readiness. Render will assign the service an HTTPS `*.onrender.com` URL. **That becomes the single website link for 20 students.**
6. Privately open `https://YOUR-SERVICE.onrender.com/admin` to review responses. Never share the admin password.

Important: Hosting and database services may charge fees. A free instance with **ephemeral storage** must not be used for student feedback unless your database is persistent. This project intentionally refuses to start in Render production without a Postgres URL and secrets.

## Trial procedure
- Use non-identifying optional codes such as S01–S20 rather than real names.
- Ask each student to open at least three tools, file a bug if appropriate, submit feedback, and vote for most needed features.
- In `/admin`, compare tool opens, average ratings using downloaded feedback CSV, bug patterns, and top-voted requests.
- Pilot is best treated as supervised; do not enter sensitive student information into free-text fields.

## Limitations and privacy
- Tracking counts tool opens, not unique individuals, time-on-task, or student identities.
- Voter token is a random browser-local ID stored on device and only its HMAC hash is kept server-side. Students can bypass voting limits by clearing storage; voting isn't an election-grade system.
- Password-only admin login is suitable for a small supervised trial, not an organizational identity system. Before larger public rollout add school SSO, abuse prevention, request throttling, CSRF protection and backups.
- This package **does not automatically deploy itself**. You must connect a hosting account and database before any real public link exists.
- Advanced converters, live prices and strict chess/Ludo game rules remain prototype limitations from the earlier OggyMax version.
