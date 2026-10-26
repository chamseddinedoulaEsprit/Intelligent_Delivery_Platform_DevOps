"""Read-only SQLite integrity and historical artifact count check."""
import sqlite3
import sys
from pathlib import Path

for argument in sys.argv[1:]:
    path = Path(argument).resolve()
    connection = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
    try:
        integrity = connection.execute('PRAGMA integrity_check').fetchone()[0]
        artifacts = connection.execute('SELECT COUNT(*) FROM delivery_artifact').fetchone()[0]
        print(f'{path}: integrity={integrity}, artifacts={artifacts}')
    finally:
        connection.close()
