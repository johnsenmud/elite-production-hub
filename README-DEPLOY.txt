ELITE PRODUCTION HUB - RENDER DEPLOYMENT

1. Upload only these files to the PRIVATE GitHub repository:
   index.html, app.js, style.css, server.py, render.yaml, .gitignore
   DO NOT UPLOAD elite.db, backups, password files, or this user's data.

2. Render Dashboard > New > Blueprint > connect private repository.
   Confirm the Blueprint shows a STARTER paid web service and 1GB persistent disk.
   This is NOT free. Review the charges before approving.
   If Blueprint is unavailable, create Web Service manually:
   runtime Python; start command python server.py; instance Starter;
   persistent disk mount /var/data, 1 GB; environment ELITE_DB=/var/data/elite.db.

3. Deploy, then immediately create a strong administrator account using the
   HTTPS URL shown in Render. Do not invite staff yet.

4. IMPORTANT MIGRATION: The new online database initially starts EMPTY.
   Your original office data is NOT included in this package. Do NOT enter
   production orders in the online tracker yet. Preserve original elite.db.
   Migration of existing users/orders must happen before switching over.
   A separate controlled migration step is required; do not upload the
   original database to GitHub.

5. Once migrated, test existing orders, staff accounts, order updates and
   backups, then invite staff and switch to the public link.

SECURITY / LIMITATIONS
- This is a simple starter. For broad public use, add login rate limiting,
  password recovery, database backup automation, and a security review.
- A persistent disk prevents loss on routine deploys but is not a backup.
  Download and securely store periodic backups.
- Do not use the free web service tier for SQLite persistence.
- Keep the office server and original database as rollback until verified.
