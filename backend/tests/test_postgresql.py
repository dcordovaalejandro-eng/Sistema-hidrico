from pathlib import Path

import pytest

from app.core.config import Settings


def test_supabase_url_uses_psycopg_and_hides_password():
    settings = Settings(
        _env_file=None,
        database_dsn='postgresql://postgres.ref:a%40b@pooler.example:5432/postgres?sslmode=require',
    )
    url = settings.database_url()
    assert url.drivername == 'postgresql+psycopg'
    assert url.password == 'a@b'
    assert 'a@b' not in str(url)


def test_pilot_requires_tls_and_rejects_mysql():
    with pytest.raises(ValueError, match='obligatoria'):
        Settings(_env_file=None, app_env='pilot').database_url()
    with pytest.raises(ValueError, match='TLS'):
        Settings(_env_file=None, app_env='pilot',
                 database_dsn='postgresql://postgres:secret@db.example/postgres').database_url()
    with pytest.raises(ValueError, match='PostgreSQL'):
        Settings(_env_file=None,
                 database_dsn='mysql+pymysql://root:secret@localhost/hidrico').database_url()


def test_generated_supabase_schema_has_no_mysql_dialect():
    schema = (Path(__file__).parents[2] / 'database' / 'supabase' / '001_schema.sql').read_text('utf-8')
    forbidden = ('AUTO_INCREMENT', 'ENGINE=InnoDB', 'UNSIGNED', 'ENUM(', 'DATETIME(',
                 'ON DUPLICATE KEY', 'LAST_INSERT_ID', 'GET_LOCK(', 'JSON_OBJECT(')
    assert not any(token in schema for token in forbidden)
    assert "('006','Catálogo de modelos físicos.')" in schema
    assert 'ENABLE ROW LEVEL SECURITY' in schema
