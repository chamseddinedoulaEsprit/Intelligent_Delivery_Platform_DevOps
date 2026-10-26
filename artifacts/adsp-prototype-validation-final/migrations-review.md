# Isolated demonstration migration

The only new migration in this laboratory is
`demo/devops_portal/prototype_lab/migrations/0001_initial.py`. It creates the
owner-scoped `PrototypeRun` table and the fixed-fixture permission. It has been
applied only to the copied demonstration SQLite database. The main portal has
no `prototype_lab` migration and was not modified.

The migration has no RunPython operation, no destructive operation and no
foreign-key alteration to historical workflow tables. The copied database was
backed up to `evidence/demo-before-lab.sqlite3`; its SHA256 and source are in
`evidence/start.json`. The launch script checks that its resolved database path
is not the main portal database.
