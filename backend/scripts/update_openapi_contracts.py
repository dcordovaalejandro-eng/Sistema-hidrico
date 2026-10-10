"""Regenerate the public REST contracts from the current FastAPI routes/models."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

# app.main exposes an ASGI `app` at import time; isolate that construction from
# any local .env and keep this generation process disconnected from a database.
os.environ["APP_ENV"] = "test"
os.environ["EXPECTED_SCHEMA_VERSION"] = "009"
os.environ["JWT_SECRET"] = "openapi-generation-only-never-use-in-production-123456"

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


def main():
    contracts = ROOT / "contracts"
    runtime = create_app(Settings(_env_file=None, app_env="test", expected_schema_version="009",
        jwt_secret="openapi-generation-only-never-use-in-production-123456")).openapi()
    # The shared IoT JSON Schema expresses custom Pydantic validation (UTC Z,
    # conditional quality fields) that OpenAPI introspection cannot infer.
    iot_schema = json.loads((contracts / "iot-v1.schema.json").read_text(encoding="utf-8"))
    iot_schema.pop("$schema", None)
    runtime["components"]["schemas"]["IoTMessage"] = iot_schema
    full_path = contracts / "openapi.json"
    full_path.write_text(json.dumps(runtime, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    analytics_path = contracts / "analytics.openapi.json"
    analytics = json.loads(analytics_path.read_text(encoding="utf-8"))
    analytics["paths"] = {key: value for key, value in runtime["paths"].items()
                           if key.startswith("/api/v1/analytics")}
    analytics["components"] = runtime["components"]
    analytics_path.write_text(json.dumps(analytics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    operations = sum(sum(method.lower() in {"get", "post", "put", "patch", "delete", "options", "head"}
                         for method in path) for path in runtime["paths"].values())
    print(f"OpenAPI regenerated from FastAPI: {operations} operations, "
          f"{len(runtime['components']['schemas'])} schemas; no database connection used.")


if __name__ == "__main__":
    main()
