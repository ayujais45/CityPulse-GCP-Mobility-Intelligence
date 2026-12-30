
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta

BASE_DIR = Path(__file__).parent
TOPICS_DIR = BASE_DIR / "topics"
OUTPUT_DIR = BASE_DIR / "output"
DLQ_DIR = BASE_DIR / "dead_letter"

OUTPUT_DIR.mkdir(exist_ok=True)
DLQ_DIR.mkdir(exist_ok=True)

WINDOW_MINUTES = 5
ALLOWED_LATENESS_MINUTES = 2
MAX_RETRIES = 3

processed_event_ids = set()
acknowledged_events = []
processed_events = []
dead_letter_events = []
window_counts = {}
max_event_times = {}

retry_counts = {}


def current_time():
    return datetime.now(timezone.utc).isoformat()


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def validate_event(event):
    if not event.get("event_id"):
        raise ValueError("MISSING_EVENT_ID")

    if not event.get("event_time"):
        raise ValueError("MISSING_EVENT_TIME")

    if event.get("event_type") == "PAYMENT":
        if event.get("amount", 0) <= 0:
            raise ValueError("INVALID_PAYMENT_AMOUNT")


def send_to_dlq(event, topic, reason):
    dead_letter_events.append({
        "event": event,
        "topic": topic,
        "reason": reason,
        "dead_letter_timestamp": current_time()
    })

    print(f"{event['event_id']} DEAD_LETTERED {reason}")


def process_event(event, topic):
    event_id = event.get("event_id", "UNKNOWN")

    # Duplicate events are safely acknowledged without reprocessing.
    if event_id in processed_event_ids:
        acknowledged_events.append(event_id)
        print(f"{event_id} DUPLICATE_SKIPPED ACKNOWLEDGED")
        return

    # Preserve the three timestamps separately.
    event["publish_time"] = current_time()
    event["processing_time"] = current_time()

    try:
        validate_event(event)

        # Simulate one transient failure for PAY-002.
        if event_id == "PAY-002" and retry_counts.get(event_id, 0) == 0:
            retry_counts[event_id] = 1
            raise RuntimeError("SIMULATED_TRANSIENT_FAILURE")

        event_time = parse_time(event["event_time"])

        if topic == "gps":
            window_start = event_time.replace(
                minute=(event_time.minute // WINDOW_MINUTES)
                * WINDOW_MINUTES,
                second=0,
                microsecond=0
            )

            window_end = window_start + timedelta(minutes=WINDOW_MINUTES)

            # Track maximum event time observed (local watermark simulation).
            max_event_times[topic] = max(
                max_event_times.get(topic, event_time),
                event_time
            )

            watermark = max_event_times[topic]

            # A window is late when its end plus allowed lateness
            # is earlier than the observed watermark.
            allowed_late_end = window_end + timedelta(
                minutes=ALLOWED_LATENESS_MINUTES
            )

            if watermark > allowed_late_end:
                send_to_dlq(
                    event,
                    topic,
                    "BEYOND_ALLOWED_LATENESS"
                )

                # Acknowledge after the event is safely placed in DLQ.
                acknowledged_events.append(event_id)
                return

            window_key = (
                f"{window_start.isoformat()} - "
                f"{window_end.isoformat()}"
            )

            window_counts[window_key] = (
                window_counts.get(window_key, 0) + 1
            )

            print(f"{event_id} WINDOW [{window_key}] ACCEPTED")

        processed_event_ids.add(event_id)
        processed_events.append(event)
        acknowledged_events.append(event_id)

        print(f"{event_id} PROCESSED ACKNOWLEDGED")

    except RuntimeError as error:
        attempts = retry_counts.get(event_id, 0)

        if attempts < MAX_RETRIES:
            retry_counts[event_id] = attempts + 1
            print(f"{event_id} RETRY {retry_counts[event_id]}")

            process_event(event, topic)
        else:
            send_to_dlq(event, topic, str(error))

    except ValueError as error:
        send_to_dlq(event, topic, str(error))
        acknowledged_events.append(event_id)


# Consume all three simulated Pub/Sub topics.
for topic_file in [
    "trip_status.json",
    "gps.json",
    "payment.json"
]:
    topic = topic_file.replace(".json", "")

    with open(TOPICS_DIR / topic_file, "r", encoding="utf-8") as file:
        events = json.load(file)

    print(f"\nCONSUMING TOPIC: {topic}")

    for event in events:
        process_event(event, topic)


# Demonstrate a permanent invalid payment and dead-letter handling.
invalid_event = {
    "event_id": "PAY-DLQ-DEMO",
    "event_type": "PAYMENT",
    "trip_id": "T-1003",
    "amount": -50,
    "payment_status": "FAILED",
    "event_time": "2026-12-30T10:05:00Z"
}

process_event(invalid_event, "payment")


# Save processing evidence.
with open(
    OUTPUT_DIR / "processed_events.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(processed_events, file, indent=2)

with open(
    OUTPUT_DIR / "window_counts.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(window_counts, file, indent=2)

with open(
    OUTPUT_DIR / "acknowledged_events.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(acknowledged_events, file, indent=2)

with open(
    DLQ_DIR / "dead_letter_events.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(dead_letter_events, file, indent=2)


print("\nMISSION B STREAMING PROCESSING COMPLETED")
print("Acknowledged events:", len(acknowledged_events))
print("Dead-letter events:", len(dead_letter_events))
print("Five-minute GPS windows:", len(window_counts))
