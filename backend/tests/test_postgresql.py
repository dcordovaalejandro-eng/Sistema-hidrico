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
    assert "('007','Probabilidad de alertas no disponible sin calibración.')" in schema
    assert 'probabilidad DOUBLE PRECISION NOT NULL,' in schema
    assert 'ALTER TABLE alertas_predictivas ALTER COLUMN probabilidad DROP NOT NULL;' in schema
    assert "('009','Retroalimentación de eventos sin sobrescribir predicciones.')" in schema
    assert 'CREATE TABLE retroalimentacion_alertas' in schema
    assert 'ALTER TABLE sensores ADD COLUMN monitoreo_habilitado BOOLEAN NOT NULL DEFAULT TRUE;' in schema
    assert ('ALTER TABLE mediciones ADD COLUMN monitoreo_habilitado_en_captura '
            'BOOLEAN NOT NULL DEFAULT TRUE;') in schema
    assert 'ENABLE ROW LEVEL SECURITY' in schema


def test_existing_schema_migration_removes_uncalibrated_alert_probabilities():
    migration = (Path(__file__).parents[2] / 'database' / 'supabase'
                 / '002_alertas_sin_probabilidad_heuristica.sql').read_text('utf-8')
    assert "MAX(version) FROM esquema_versiones) <> '006'" in migration
    assert 'ALTER COLUMN probabilidad DROP NOT NULL' in migration
    assert "detalle_json->>'probabilidad_metodo' IS DISTINCT FROM 'calibrada'" in migration
    assert "VALUES ('007'" in migration
    assert migration.rstrip().endswith('COMMIT;')


def test_sensor_monitoring_upgrade_is_transactional_and_requires_version_007():
    migration = (Path(__file__).parents[2] / 'database' / 'supabase'
                 / '003_monitoreo_sensores.sql').read_text('utf-8')
    assert "MAX(version) FROM esquema_versiones) <> '007'" in migration
    assert 'ALTER TABLE sensores ADD COLUMN monitoreo_habilitado BOOLEAN NOT NULL DEFAULT TRUE;' in migration
    assert ('ALTER TABLE mediciones ADD COLUMN monitoreo_habilitado_en_captura '
            'BOOLEAN NOT NULL DEFAULT TRUE;') in migration
    assert "VALUES ('008'" in migration
    assert migration.rstrip().endswith('COMMIT;')


def test_incident_feedback_upgrade_is_append_only_and_requires_version_008():
    migration = (Path(__file__).parents[2] / 'database' / 'supabase'
                 / '004_feedback_alertas.sql').read_text('utf-8')
    assert "MAX(version) FROM esquema_versiones) <> '008'" in migration
    assert 'CREATE TABLE retroalimentacion_alertas' in migration
    assert "VALUES ('009'" in migration
    assert migration.rstrip().endswith('COMMIT;')
