"""
Garvis — Supabase migration runner.

Run this once to set up the database schema.

Usage:
    cd backend
    .\.venv\Scripts\Activate.ps1
    pip install psycopg2-binary   # if not already installed

    # Find your DATABASE_URL in Supabase dashboard:
    #   Project Settings → Database → Connection string → URI
    # It looks like: postgresql://postgres.xxxxx:PASSWORD@aws-0-REGION.pooler.supabase.com:6543/postgres

    $env:DATABASE_URL="postgresql://postgres.xxxxx:PASSWORD@aws-0-REGION.pooler.supabase.com:6543/postgres"
    python run_migration.py
"""

import os
import sys
from pathlib import Path


def main() -> None:
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("ERROR: DATABASE_URL environment variable is not set.")
        print()
        print("Find it in Supabase dashboard:")
        print("  Project Settings → Database → Connection string → URI")
        print()
        print('  $env:DATABASE_URL="postgresql://postgres.xxxxx:PASSWORD@..."')
        print("  python run_migration.py")
        sys.exit(1)

    migrations_dir = Path(__file__).parent / "supabase" / "migrations"
    migration_files = sorted(migrations_dir.glob("*.sql"))

    if not migration_files:
        print("No migration files found in supabase/migrations/")
        sys.exit(1)

    try:
        import psycopg2
    except ImportError:
        print("ERROR: psycopg2-binary is not installed.")
        print("  pip install psycopg2-binary")
        sys.exit(1)

    try:
        conn = psycopg2.connect(db_url)
        conn.autocommit = True
    except Exception as exc:
        print(f"ERROR: Could not connect to database — {exc}")
        sys.exit(1)

    print(f"Connected to database. Applying {len(migration_files)} migration(s)...\n")

    with conn.cursor() as cur:
        for migration_file in migration_files:
            print(f"  Applying {migration_file.name} ...", end=" ")
            try:
                sql = migration_file.read_text(encoding="utf-8")
                cur.execute(sql)
                print("OK")
            except Exception as exc:
                print(f"FAILED\n  Error: {exc}")
                print("\nMigration stopped. Fix the error and re-run.")
                conn.close()
                sys.exit(1)

    conn.close()
    print("\nAll migrations applied successfully.")


if __name__ == "__main__":
    main()
