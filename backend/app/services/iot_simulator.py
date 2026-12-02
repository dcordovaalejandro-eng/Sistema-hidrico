"""Persistent, explicitly simulated HidroSense sender for local/test environments."""
from __future__ import annotations

import json
import sqlite3
import ssl
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


DEFAULT_READINGS = (
    ("caudal", "caudal_lmin", 8.25),
    ("nivel", "nivel_cm", 74.0),
    ("presion", "presion_kpa", 210.0),
    ("ph", "ph", 7.1),
    ("turbidez", "turbidez_ntu", 1.8),
)


class TelemetrySpool:
    """SQLite-backed FIFO; only a matching application ACK removes a message."""

    def __init__(self, path: str | Path, uid: str, *, max_messages: int = 60_480):
        if max_messages < 1:
            raise ValueError("max_messages must be positive")
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.uid = uid
        self.max_messages = max_messages
        self.db = sqlite3.connect(self.path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS simulator_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS telemetry_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_json TEXT NOT NULL,
                queued_at TEXT NOT NULL
            );
        """)
        # Every simulator process is a distinct device boot; queued records keep
        # their original boot_id while new records restart the sequence at zero.
        with self.db:
            self.db.execute("INSERT INTO simulator_meta(key,value) VALUES('boot_id',?) "
                            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(uuid.uuid4()),))
            self.db.execute("INSERT INTO simulator_meta(key,value) VALUES('sequence','0') "
                            "ON CONFLICT(key) DO UPDATE SET value=excluded.value")

    def close(self):
        self.db.close()

    def enqueue(self, *, captured_at: datetime | None = None,
                readings=DEFAULT_READINGS) -> dict:
        count = self.db.execute("SELECT COUNT(*) FROM telemetry_queue").fetchone()[0]
        if count >= self.max_messages:
            raise OverflowError("simulator spool is full; queued telemetry was not discarded")
        boot = self.db.execute("SELECT value FROM simulator_meta WHERE key='boot_id'").fetchone()
        if boot is None:
            boot_id = str(uuid.uuid4())
            self.db.execute("INSERT INTO simulator_meta(key,value) VALUES('boot_id',?)", (boot_id,))
        else:
            boot_id = boot[0]
        sequence = self.db.execute("SELECT value FROM simulator_meta WHERE key='sequence'").fetchone()
        seq = int(sequence[0]) if sequence else 0
        captured_at = captured_at or datetime.now(timezone.utc)
        captured = captured_at.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        message = {
            "schema_version": 1,
            "uid": self.uid,
            "boot_id": boot_id,
            "secuencia": str(seq),
            "tipo": "telemetria",
            "capturado_en": captured,
            "reloj_valido": True,
            "origen": "simulado",
            "lecturas": [
                {"canal": channel, "magnitud": magnitude, "valor": value,
                 "calidad": "valida", "error_codigo": None, "contador_epoch": None}
                for channel, magnitude, value in readings
            ],
        }
        encoded = json.dumps(message, sort_keys=True, separators=(",", ":"), allow_nan=False)
        with self.db:
            self.db.execute("INSERT INTO telemetry_queue(message_json,queued_at) VALUES(?,?)",
                            (encoded, datetime.now(timezone.utc).isoformat()))
            self.db.execute("INSERT INTO simulator_meta(key,value) VALUES('sequence',?) "
                            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(seq + 1),))
        return message

    def pending(self, limit: int = 100):
        return [(row_id, json.loads(body)) for row_id, body in self.db.execute(
            "SELECT id,message_json FROM telemetry_queue ORDER BY id LIMIT ?", (limit,)).fetchall()]

    def acknowledge(self, row_id: int, response: dict) -> bool:
        row = self.db.execute("SELECT message_json FROM telemetry_queue WHERE id=?", (row_id,)).fetchone()
        if row is None:
            return False
        message = json.loads(row[0])
        if any(response.get(key) != message[key] for key in ("uid", "boot_id", "secuencia")):
            return False
        if response.get("estado") not in ("persistido", "duplicado") or not response.get("mensaje_id"):
            return False
        with self.db:
            self.db.execute("DELETE FROM telemetry_queue WHERE id=?", (row_id,))
        return True

    def flush(self, endpoint: str, credential: str, *, timeout: float = 5,
              opener: Callable | None = None) -> int:
        from urllib.parse import urlparse
        parsed = urlparse(endpoint)
        if not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
            raise ValueError("endpoint must not include userinfo or a fragment")
        if parsed.scheme != "https" and not _is_loopback_http(endpoint):
            raise ValueError("HTTP is allowed only for loopback development; use HTTPS otherwise")
        if not credential:
            raise ValueError("device credential is required")
        send = opener or _safe_urlopen()
        delivered = 0
        for row_id, message in self.pending():
            request = urllib.request.Request(endpoint, data=json.dumps(message).encode("utf-8"),
                headers={"Authorization": "Bearer " + credential, "Content-Type": "application/json"},
                method="POST")
            try:
                with send(request, timeout=timeout, context=ssl.create_default_context()) as response:
                    if response.status not in (200, 201):
                        break
                    raw_ack = response.read(16_385)
                    if len(raw_ack) > 16_384:
                        break
                    acknowledgement = json.loads(raw_ack)
            except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, TypeError, ValueError):
                break
            if not isinstance(acknowledgement, dict):
                break
            if not self.acknowledge(row_id, acknowledgement):
                break
            delivered += 1
        return delivered


def _is_loopback_http(endpoint: str) -> bool:
    from urllib.parse import urlparse
    import ipaddress

    parsed = urlparse(endpoint)
    if parsed.scheme != "http" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
        return False
    try:
        return ipaddress.ip_address(parsed.hostname).is_loopback
    except ValueError:
        return parsed.hostname.lower() == "localhost"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _safe_urlopen():
    context = ssl.create_default_context()
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=context), _NoRedirect())

    # OpenerDirector.open no acepta `context`: el TLS ya va en HTTPSHandler.
    def send(request, *, timeout, context=None):
        return opener.open(request, timeout=timeout)
    return send


def run(spool: TelemetrySpool, endpoint: str, credential: str, *, count: int,
        interval_seconds: float = 10, flush_only: bool = False,
        sleep: Callable[[float], None] = time.sleep) -> int:
    if count < 0 or interval_seconds < 0:
        raise ValueError("count and interval must be non-negative")
    delivered = 0
    if flush_only or count == 0:
        return spool.flush(endpoint, credential)
    for index in range(count):
        spool.enqueue()
        delivered += spool.flush(endpoint, credential)
        if index + 1 < count and interval_seconds:
            sleep(interval_seconds)
    return delivered
