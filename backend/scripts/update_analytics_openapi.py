"""Regenera el contrato analítico a partir del OpenAPI real de FastAPI."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.main import create_app


def main():
    target = Path(__file__).resolve().parents[2] / 'contracts' / 'analytics.openapi.json'
    existing = json.loads(target.read_text(encoding='utf-8'))
    runtime = create_app().openapi()
    existing['paths'] = {key: value for key, value in runtime['paths'].items()
                         if key.startswith('/api/v1/analytics')}
    existing['components'] = runtime['components']
    target.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
