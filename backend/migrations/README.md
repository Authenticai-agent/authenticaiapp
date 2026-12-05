# Database migrations

Supabase (Postgres) schema changes live here and are applied by hand in the
Supabase SQL editor, in numeric order. There is no migration runner yet.

| File | What it does |
| --- | --- |
| 0001-0005 | Base schema, missing tables, analytics, pollution defense, calendar |
| 0006_enable_rls_and_cleanup.sql | Enables RLS on 15 open tables, drops a duplicate index, pins function search_path |

Unnumbered files (`add_new_features.sql`, `create_briefing_usage_table.sql`,
`create_saved_locations_table.sql`, and `../sql/*.sql`) were applied ad hoc
before this numbering existed. Treat them as already applied.

Rules for new changes:
- Add the next number: `0007_short_name.sql`. Never edit a file that has run.
- Make it idempotent (`IF NOT EXISTS`, `IF EXISTS`) and wrap it in a transaction.
- Every new table in `public` gets `ENABLE ROW LEVEL SECURITY` in the same file.
- After applying, check Supabase > Advisors for new warnings.

When the schema settles, moving to the Supabase CLI (`supabase db diff`,
`supabase migration up`) would give real version tracking.
