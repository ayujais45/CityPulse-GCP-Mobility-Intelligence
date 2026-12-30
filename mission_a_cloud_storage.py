
import json
import hashlib
import shutil
import re
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).parent

BATCH_ID = "BATCH-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
INGESTION_DATE = datetime.now(timezone.utc).strftime("%Y-%m-%d")
INGESTION_TIME = datetime.now(timezone.utc).isoformat()

GPS_CONTRACT = json.loads(
    (BASE_DIR / "contracts" / "gps_contract.json").read_text(encoding="utf-8")
)

TRIP_CONTRACT = json.loads(
    (BASE_DIR / "contracts" / "trip_contract.json").read_text(encoding="utf-8")
)


def validate_identifier(event, field, reasons):
    value = event.get(field)

    if not isinstance(value, str) or not value.strip():
        reasons.append(f"INVALID_{field.upper()}")


def validate_timestamp(event, field, reasons):
    value = event.get(field)

    if not isinstance(value, str) or not value.strip():
        reasons.append(f"INVALID_{field.upper()}")
        return

    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))

        if timestamp.tzinfo is None:
            reasons.append(f"MISSING_TIMEZONE_{field.upper()}")

    except ValueError:
        reasons.append(f"INVALID_{field.upper()}")


def validate_number(event, field, minimum, maximum, reasons):
    value = event.get(field)

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        reasons.append(f"INVALID_{field.upper()}_TYPE")
        return

    if not minimum <= value <= maximum:
        reasons.append(f"INVALID_{field.upper()}")


def validate_common(event, contract, expected_event_type):
    reasons = []

    required_fields = contract.get("required_fields", [])

    for field in required_fields:
        if field not in event:
            reasons.append(f"MISSING_{field.upper()}")

    # Event type validation
    if event.get("event_type") != expected_event_type:
        reasons.append("UNSUPPORTED_EVENT_TYPE")

    # Schema version validation
    if event.get("schema_version") != contract.get("schema_version", "1.0"):
        reasons.append("INVALID_SCHEMA_VERSION")

    # Validate identifiers only if declared in the contract
    identifier_fields = [
        field for field in required_fields
        if field.endswith("_id")
    ]

    for field in identifier_fields:
        validate_identifier(event, field, reasons)

    # Timestamp validation
    if "event_time" in required_fields:
        validate_timestamp(event, "event_time", reasons)

    return reasons


def validate_gps(event):
    reasons = validate_common(event, GPS_CONTRACT, "GPS")

    # GPS data uses vehicle_id and speed in the provided dataset
    validate_identifier(event, "vehicle_id", reasons)

    validate_number(event, "latitude", -90, 90, reasons)
    validate_number(event, "longitude", -180, 180, reasons)
    validate_number(event, "speed", 0, 200, reasons)
    validate_number(event, "heading", 0, 360, reasons)

    return list(dict.fromkeys(reasons))


def validate_trip(event):
    reasons = validate_common(event, TRIP_CONTRACT, "TRIP")

    accepted_status = TRIP_CONTRACT.get(
        "accepted_values", {}
    ).get("trip_status", [])

    if not isinstance(event.get("trip_status"), str):
        reasons.append("INVALID_TRIP_STATUS_TYPE")
    elif event.get("trip_status") not in accepted_status:
        reasons.append("INVALID_TRIP_STATUS")

    return list(dict.fromkeys(reasons))


def process_file(source_file, source_name, validator):
    source_path = BASE_DIR / "data" / source_file

    events = json.loads(source_path.read_text(encoding="utf-8"))

    if not isinstance(events, list):
        raise ValueError(f"{source_file} must contain a JSON array")

    manifest_path = BASE_DIR / "metadata" / "ingestion_manifest.jsonl"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    for index, event in enumerate(events, start=1):

        if not isinstance(event, dict):
            print(f"REJECTED RECORD {index}: INVALID_JSON_OBJECT")
            continue

        raw_path = (
            BASE_DIR / "storage" / "raw" / source_name /
            f"ingestion_date={INGESTION_DATE}" /
            f"batch_id={BATCH_ID}"
        )

        raw_path.mkdir(parents=True, exist_ok=True)

        event_id = event.get("event_id", f"UNKNOWN-{index}")
        safe_event_id = re.sub(
            r"[^A-Za-z0-9_.-]", "_", str(event_id)
        )

        object_name = f"{index:05d}_{safe_event_id}.json"
        raw_file = raw_path / object_name

        # Preserve raw arrival
        raw_content = json.dumps(
            event,
            indent=2,
            ensure_ascii=False
        )

        raw_file.write_text(raw_content, encoding="utf-8")

        # SHA-256 checksum
        checksum = hashlib.sha256(
            raw_file.read_bytes()
        ).hexdigest()

        reasons = validator(event)

        if reasons:
            destination = (
                BASE_DIR / "storage" / "quarantine" /
                source_name /
                f"ingestion_date={INGESTION_DATE}" /
                f"batch_id={BATCH_ID}"
            )

            destination.mkdir(parents=True, exist_ok=True)

            quarantine_file = destination / object_name

            quarantine_file.write_text(
                json.dumps({
                    "event": event,
                    "reason_codes": reasons,
                    "quarantined_timestamp": datetime.now(
                        timezone.utc
                    ).isoformat()
                }, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )

            state = "QUARANTINED"

        else:
            destination = (
                BASE_DIR / "storage" / "curated" /
                source_name /
                f"ingestion_date={INGESTION_DATE}" /
                f"batch_id={BATCH_ID}"
            )

            destination.mkdir(parents=True, exist_ok=True)

            curated_file = destination / object_name
            shutil.copy2(raw_file, curated_file)

            state = "CURATED"

        manifest = {
            "object_identity": str(raw_file.relative_to(BASE_DIR)),
            "source": source_name,
            "event_id": event.get("event_id"),
            "batch_id": BATCH_ID,
            "ingestion_date": INGESTION_DATE,
            "checksum_sha256": checksum,
            "ingestion_timestamp": INGESTION_TIME,
            "processing_state": state,
            "reason_codes": reasons
        }

        with manifest_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(manifest) + "\n")

        print(event.get("event_id"), state, reasons)


print("MISSION A - CLOUD STORAGE LANDING")
print("Batch ID:", BATCH_ID)

process_file("gps_events.json", "gps", validate_gps)
process_file("trip_events.json", "trips", validate_trip)

print("MISSION A PROCESSING COMPLETED")
