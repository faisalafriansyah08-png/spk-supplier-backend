import os
import psycopg2
import psycopg2.extras

def get_db():
    """Buat dan kembalikan koneksi baru ke PostgreSQL."""
    database_url = os.getenv("DATABASE_URL")

    if database_url:
        database_url = database_url.replace("postgres://", "postgresql://", 1)
        return psycopg2.connect(database_url)
    else:
        return psycopg2.connect(
            host     = os.getenv("DB_HOST",     "localhost"),
            port     = os.getenv("DB_PORT",     "5432"),
            dbname   = os.getenv("DB_NAME",     "spk_supplier"),
            user     = os.getenv("DB_USER",     "postgres"),
            password = os.getenv("DB_PASSWORD", "faisal123"),
        )