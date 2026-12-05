ELITE PRODUCTION HUB - FREE RENDER + SUPABASE

1. Keep your existing office Shared folder and elite.db safe. DO NOT upload elite.db to GitHub.
2. Upload these application files to your PRIVATE GitHub repository, replacing old server.py and render.yaml:
   index.html, app.js, style.css, server.py, requirements.txt, render.yaml, .gitignore
   Do NOT upload migrate_existing.py if you do not need it in GitHub.
3. In Supabase: Connect -> Connection string -> URI, choose Session pooler if direct IPv6 cannot connect.
   The DB connection string is SECRET and includes your password. Do not share or paste it in chat.
4. In Render: New -> Blueprint from your GitHub repo. Free web plan, no disk.
   Enter DATABASE_URL as a SECRET environment variable in Render. Deploy.
5. BEFORE CREATING NEW ACCOUNTS on the live site, migrate the old records:
   On your own computer install Python and run: pip install "psycopg[binary]>=3.2,<4"
   Download migrate_existing.py locally, run python migrate_existing.py and supply the path to
   your backup elite.db and the private Supabase database connection string.
   Migration only runs if the cloud users/orders/history tables are EMPTY.
   Do NOT use Supabase Project URL as DATABASE_URL: it must be the PostgreSQL connection URI.
6. Open your Render HTTPS URL. Sign in with existing accounts (sessions are not copied).
   Verify existing order, history, employee accounts. Test a status change on two devices.
7. For a manual backup, admin can open https://YOUR-RENDER-URL/api/backup in the browser
   while signed in and save the JSON response as a private file. This contains PASSWORD HASHES
   and personal data: store securely, NEVER upload to GitHub. The app has no automatic backup
   scheduler or one-click restore. Keep regular independent backups.

WARNING: Render free services may sleep; Supabase free databases can pause with inactivity.
This setup is not a guaranteed 24/7 business service. Consider paid hosting/managed backups
for production-critical use. Never put your Supabase password in frontend JavaScript.
