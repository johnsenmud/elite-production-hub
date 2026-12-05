"""Run locally only. Never commit your elite.db or database URL."""
import sqlite3, psycopg, os, getpass
from pathlib import Path
source=Path(input('Path to your backed-up elite.db: ').strip().strip('"'))
if not source.is_file():raise SystemExit('File not found')
url=os.getenv('DATABASE_URL') or getpass.getpass('Paste Supabase PostgreSQL connection string (hidden): ')
with sqlite3.connect(f'file:{source.as_posix()}?mode=ro',uri=True) as db:
 db.row_factory=sqlite3.Row
 tables={t:[dict(r) for r in db.execute('SELECT * FROM '+t)] for t in ('users','orders','history')}
print('Local records:', {k:len(v) for k,v in tables.items()})
if input('Migrate to the EMPTY cloud database? Type MIGRATE: ')!='MIGRATE':raise SystemExit('Cancelled')
with psycopg.connect(url) as c:
 with c.cursor() as cur:
  for table in ('users','orders','history'):
   cur.execute('SELECT count(*) FROM '+table)
   if cur.fetchone()[0]:raise SystemExit('Cloud '+table+' is not empty. Aborting to prevent duplicates.')
  for table in ('users','orders','history'):
   for row in tables[table]:
    keys=list(row)
    cur.execute('INSERT INTO '+table+' ('+','.join(keys)+') VALUES ('+','.join(['%s']*len(keys))+')',[row[k] for k in keys])
   cur.execute("SELECT setval(pg_get_serial_sequence(%s, 'id'), COALESCE((SELECT MAX(id) FROM "+table+"),1), (SELECT COUNT(*)>0 FROM "+table+"))",(table,))
print('Migration complete. Sessions deliberately not migrated. Everyone signs in again.')
