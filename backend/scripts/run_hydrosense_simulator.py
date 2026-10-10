"""Run the local HidroSense HTTP simulator; never publishes as a real device."""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.iot_simulator import TelemetrySpool, run  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default=os.getenv("HIDRICO_IOT_ENDPOINT",
                        "http://127.0.0.1:8000/api/v1/iot/mensajes"))
    parser.add_argument("--uid", required=True, help="UID of an explicitly simulated inventory device")
    parser.add_argument("--spool", required=True, help="SQLite path for durable queued messages")
    parser.add_argument("--credential-env", default="HIDRICO_DEVICE_CREDENTIAL",
                        help="environment variable containing the device credential")
    parser.add_argument("--count", type=int, default=1, help="messages to generate (0 only flushes existing queue)")
    parser.add_argument("--interval", type=float, default=10)
    parser.add_argument("--max-messages", type=int, default=60_480,
                        help="durable queue limit (60,480 is seven days at ten-second cadence)")
    parser.add_argument("--flush-only", action="store_true")
    args = parser.parse_args()
    credential = os.getenv(args.credential_env, "")
    if not credential:
        parser.error(f"set the device credential in environment variable {args.credential_env}")
    spool = TelemetrySpool(args.spool, args.uid, max_messages=args.max_messages)
    try:
        delivered = run(spool, args.endpoint, credential, count=args.count,
                        interval_seconds=args.interval, flush_only=args.flush_only)
        print(f"simulated messages acknowledged: {delivered}; pending: {len(spool.pending(1000000))}")
    finally:
        spool.close()


if __name__ == "__main__":
    main()
