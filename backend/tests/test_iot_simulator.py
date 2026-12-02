import json
import urllib.error

import pytest

from app.services.iot_simulator import TelemetrySpool


class Response:
    status = 201

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, size=-1):
        return self.payload if size < 0 else self.payload[:size]


def test_spool_persists_fifo_across_restart_and_uses_new_boot(tmp_path):
    path = tmp_path / "device.sqlite"
    spool = TelemetrySpool(path, "SIM-HS-1")
    original = spool.enqueue()
    assert original["origen"] == "simulado"
    assert [row["magnitud"] for row in original["lecturas"]] == [
        "caudal_lmin", "nivel_cm", "presion_kpa", "ph", "turbidez_ntu"]
    spool.close()

    restarted = TelemetrySpool(path, "SIM-HS-1")
    queued = restarted.pending()
    assert queued[0][1] == original
    next_message = restarted.enqueue()
    assert next_message["boot_id"] != original["boot_id"]
    assert next_message["secuencia"] == "0"
    assert restarted.pending()[0][1] == original
    restarted.close()


def test_only_correlated_application_ack_removes_record(tmp_path):
    spool = TelemetrySpool(tmp_path / "spool.sqlite", "SIM-HS-2")
    first = spool.enqueue()
    spool.enqueue()
    sent = []

    def sender(request, *, timeout, context):
        message = json.loads(request.data)
        sent.append(message)
        assert request.get_header("Authorization") == "Bearer private-test-secret"
        assert context.check_hostname
        return Response({"uid": message["uid"], "boot_id": message["boot_id"],
                         "secuencia": message["secuencia"], "estado": "persistido",
                         "mensaje_id": "db-" + message["secuencia"]})

    assert spool.acknowledge(1, {"uid": "other", "boot_id": first["boot_id"],
                                  "secuencia": "0", "estado": "persistido", "mensaje_id": "x"}) is False
    assert spool.flush("https://api.example.test/api/v1/iot/mensajes", "private-test-secret",
                       opener=sender) == 2
    assert [message["secuencia"] for message in sent] == ["0", "1"]
    assert spool.pending() == []
    spool.close()


def test_outage_and_bad_ack_leave_message_queued(tmp_path):
    spool = TelemetrySpool(tmp_path / "spool.sqlite", "SIM-HS-3")
    message = spool.enqueue()

    def outage(*_args, **_kwargs):
        raise urllib.error.URLError("offline")

    assert spool.flush("http://localhost:8000/iot", "secret", opener=outage) == 0
    assert spool.pending()[0][1] == message

    def bad_ack(request, **_kwargs):
        sent = json.loads(request.data)
        return Response({"uid": sent["uid"], "boot_id": sent["boot_id"],
                         "secuencia": sent["secuencia"], "estado": "persistido"})

    assert spool.flush("http://127.0.0.1:8000/iot", "secret", opener=bad_ack) == 0
    assert spool.pending()[0][1] == message
    spool.close()


def test_external_plain_http_and_queue_overflow_are_rejected(tmp_path):
    spool = TelemetrySpool(tmp_path / "spool.sqlite", "SIM-HS-4", max_messages=1)
    spool.enqueue()
    with pytest.raises(ValueError, match="HTTPS"):
        spool.flush("http://example.com/iot", "secret")
    with pytest.raises(ValueError, match="userinfo"):
        spool.flush("https://user:password@example.com/iot", "secret")
    with pytest.raises(OverflowError, match="spool is full"):
        spool.enqueue()
    assert len(spool.pending()) == 1
    spool.close()


def test_default_sender_accepts_tls_context_keyword(monkeypatch):
    # flush() llama al sender con context=...; OpenerDirector.open no lo acepta.
    import ssl
    import urllib.request
    from app.services import iot_simulator
    calls = []
    monkeypatch.setattr(urllib.request.OpenerDirector, "open",
                        lambda self, request, timeout: calls.append(timeout) or "ok")
    send = iot_simulator._safe_urlopen()
    assert send(object(), timeout=5, context=ssl.create_default_context()) == "ok"
    assert calls == [5]
