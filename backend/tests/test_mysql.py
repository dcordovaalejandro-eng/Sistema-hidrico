import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings
from app.main import create_app
from app.repositories.database import create_database_engine


@pytest.mark.integration
@pytest.mark.skipif(os.environ.get('HIDRICO_TEST_MYSQL') != '1', reason='MySQL aislado no habilitado')
def test_real_mysql_readiness_and_utc():
    config = Settings(_env_file=None, app_env='test', db_host='127.0.0.1',
                      db_port=int(os.environ['HIDRICO_TEST_PORT']),
                      db_name=os.environ['HIDRICO_TEST_DATABASE'], db_user='root',
                      db_password='', diagnostics_token='test-mysql-token')
    assert config.db_name.startswith('hidrico_') and config.db_port != 3306
    engine = create_database_engine(config)
    try:
        with engine.connect() as connection:
            assert connection.execute(text('SELECT @@session.time_zone')).scalar_one() == '+00:00'
    finally:
        engine.dispose()
    with TestClient(create_app(config)) as client:
        response = client.get('/health/ready', headers={'X-Diagnostics-Token': 'test-mysql-token'})
    assert response.status_code == 200
    assert response.json()['estado'] == 'listo'
