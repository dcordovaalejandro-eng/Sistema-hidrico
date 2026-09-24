"""Registra un manifiesto técnico JSON de modelo físico en el catálogo privado."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import Settings
from app.models.prototype import PrototypeModel
from app.provision import register_model
from app.repositories.auth import AuthRepository
from app.repositories.database import create_database_engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    args = parser.parse_args()
    manifest = PrototypeModel.model_validate(json.loads(args.manifest.read_text(encoding='utf-8')))
    engine = create_database_engine(Settings())
    try:
        code = register_model(AuthRepository(engine), manifest)
        print('Modelo registrado:', code)
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
