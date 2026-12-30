import pandas as pd
import duckdb
import json
from pathlib import Path
from collections import defaultdict

# ============================================================
# CITYPULSE - TRIP LIFECYCLE PROCESSOR
# Mission D: Event ordering and lifecycle reconstruction
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "CityPulse_Warehouse.duckdb"

BATCH_ID = "CITYPULSE_BATCH_001"
RUN_ID = "MISSION_D_LIFECYCLE_001"

EVENT_ORDER = [
    "BOOKED",
    "DRIVER_ASSIGNED",
    "ARRIVED",
    "STARTED",
    "COMPLETED"
]


def minutes_between(start, end):
    if start is None or end is None:
        return None

    return round((end - start).total_seconds() / 60, 2)


def reconstruct_trip(trip_id, events):
    # Sort by event time first.
    # Source sequence and event ID provide deterministic tie-breakers.
    events.sort(
        key=lambda event: (
            event["event_time"],
            event["source_sequence"]
            if event["source_sequence"] is not None else -1,
            event["event_id"]
        )
    )

    current_status = None
    first_event_time = events[0]["event_time"]
    last_event_time = events[-1]["event_time"]

    booked_time = None
    started_time = None
    completed_time = None
    cancellation_stage = None

    expected_index = 0
    lifecycle_valid = True
    rejection_records = []

    for event in events:
        event_type = event["event_type"]
        valid_event = True
        reason = None

        if current_status in ("COMPLETED", "CANCELLED"):
            valid_event = False
            reason = "EVENT_AFTER_TERMINAL_STATE"

        elif event_type == "CANCELLED":
            if current_status is None:
                valid_event = False
                reason = "CANCELLED_BEFORE_BOOKING"
            else:
                cancellation_stage = "AFTER_" + current_status
                current_status = "CANCELLED"

        elif event_type not in EVENT_ORDER:
            valid_event = False
            reason = "UNKNOWN_EVENT_TYPE"

        else:
            expected_event = (
                EVENT_ORDER[expected_index]
                if expected_index < len(EVENT_ORDER)
                else None
            )

            if event_type != expected_event:
                valid_event = False
                reason = (
                    "INVALID_EVENT_SEQUENCE"
                    f"_EXPECTED_{expected_event}"
                    f"_GOT_{event_type}"
                )
            else:
                current_status = event_type
                expected_index += 1

                if event_type == "BOOKED":
                    booked_time = event["event_time"]

                elif event_type == "STARTED":
                    started_time = event["event_time"]

                elif event_type == "COMPLETED":
                    completed_time = event["event_time"]

        if not valid_event:
            lifecycle_valid = False

            rejection_records.append({
                "event_id": event["event_id"],
                "reason": reason,
                "event_type": event_type,
                "event_time": str(event["event_time"])
            })

    duration = minutes_between(started_time, completed_time)
    wait_time = minutes_between(booked_time, started_time)

    # A trip must have at least one valid booking event.
    if booked_time is None:
        lifecycle_valid = False

    return {
        "trip_id": trip_id,
        "current_status": current_status or "UNKNOWN",
        "first_event_time": first_event_time,
        "last_event_time": last_event_time,
        "trip_duration_minutes": duration,
        "pickup_wait_minutes": wait_time,
        "cancellation_stage": cancellation_stage,
        "lifecycle_valid": lifecycle_valid,
        "rejections": rejection_records
    }


def main():
    print("=" * 65)
    print("CITYPULSE TRIP LIFECYCLE PROCESSING")
    print("=" * 65)

    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    con = duckdb.connect(str(DB_PATH))

    try:
        # ----------------------------------------------------
        # 1. Read refined events
        # ----------------------------------------------------

        rows = con.execute("""
            SELECT
                event_id,
                trip_id,
                event_type,
                event_time,
                source_sequence
            FROM refined.trip_events
            WHERE trip_id IS NOT NULL
            ORDER BY trip_id, event_time
        """).fetchall()

        grouped_events = defaultdict(list)

        for row in rows:
            event_id, trip_id, event_type, event_time, sequence = row

            grouped_events[trip_id].append({
                "event_id": event_id,
                "event_type": event_type,
                "event_time": event_time,
                "source_sequence": sequence
            })

        print(f"\nEvents loaded: {len(rows):,}")
        print(f"Unique trips found: {len(grouped_events):,}")

        # ----------------------------------------------------
        # 2. Clear previous Mission D output
        # ----------------------------------------------------

        con.execute("DELETE FROM mart.trip_lifecycle")

        con.execute("""
            DELETE FROM audit.rejected_events
            WHERE source_name = 'mission_d.lifecycle'
        """)

        con.execute("""
            DELETE FROM audit.processing_runs
            WHERE run_id = ?
        """, [RUN_ID])

        # ----------------------------------------------------
        # 3. Reconstruct every trip
        # ----------------------------------------------------

        lifecycle_records = []
        rejection_records = []

        for trip_id, events in grouped_events.items():

            result = reconstruct_trip(trip_id, events)

            lifecycle_records.append((
                result["trip_id"],
                result["current_status"],
                result["first_event_time"],
                result["last_event_time"],
                result["trip_duration_minutes"],
                result["pickup_wait_minutes"],
                result["cancellation_stage"],
                result["lifecycle_valid"]
            ))

            for rejected in result["rejections"]:
                rejection_records.append((
                    f"D_REJECT_{len(rejection_records) + 1:07d}",
                    "mission_d.lifecycle",
                    rejected["event_id"],
                    rejected["reason"],
                    json.dumps(rejected),
                    BATCH_ID
                ))

        # ----------------------------------------------------
        # 4. Load lifecycle mart
        # ----------------------------------------------------

        
        # ----------------------------------------------------
        # 4. Bulk load lifecycle records
        # ----------------------------------------------------

        lifecycle_columns = [
            "trip_id",
            "current_status",
            "first_event_time",
            "last_event_time",
            "trip_duration_minutes",
            "pickup_wait_minutes",
            "cancellation_stage",
            "lifecycle_valid"
        ]

        lifecycle_df = pd.DataFrame(
            lifecycle_records,
            columns=lifecycle_columns
        )

        con.register("lifecycle_dataframe", lifecycle_df)

        con.execute("""
            INSERT INTO mart.trip_lifecycle (
                trip_id,
                current_status,
                first_event_time,
                last_event_time,
                trip_duration_minutes,
                pickup_wait_minutes,
                cancellation_stage,
                lifecycle_valid
            )
            SELECT
                trip_id,
                current_status,
                first_event_time,
                last_event_time,
                trip_duration_minutes,
                pickup_wait_minutes,
                cancellation_stage,
                lifecycle_valid
            FROM lifecycle_dataframe
        """)

        con.unregister("lifecycle_dataframe")

        print("Lifecycle records bulk-loaded successfully.")


        # ----------------------------------------------------
        # 5. Store rejected events
        # ----------------------------------------------------

        
        # ----------------------------------------------------
        # 5. Bulk store rejected events
        # ----------------------------------------------------

        if rejection_records:

            rejection_columns = [
                "rejection_id",
                "source_name",
                "event_id",
                "rejection_reason",
                "rejected_record",
                "batch_id"
            ]

            rejection_df = pd.DataFrame(
                rejection_records,
                columns=rejection_columns
            )

            con.register("rejection_dataframe", rejection_df)

            con.execute("""
                INSERT INTO audit.rejected_events (
                    rejection_id,
                    source_name,
                    event_id,
                    rejection_reason,
                    rejected_record,
                    batch_id
                )
                SELECT
                    rejection_id,
                    source_name,
                    event_id,
                    rejection_reason,
                    rejected_record,
                    batch_id
                FROM rejection_dataframe
            """)

            con.unregister("rejection_dataframe")

        print("Rejected-event audit completed.")


        # ----------------------------------------------------
        # 6. Processing audit
        # ----------------------------------------------------

        valid_count = sum(
            1 for record in lifecycle_records
            if record[7]
        )

        invalid_count = len(lifecycle_records) - valid_count

        con.execute("""
            INSERT INTO audit.processing_runs (
                run_id,
                pipeline_name,
                batch_id,
                start_time,
                end_time,
                records_processed,
                records_rejected,
                run_status,
                error_message
            )
            VALUES (
                ?,
                'Trip Lifecycle Processing',
                ?,
                CURRENT_TIMESTAMP,
                CURRENT_TIMESTAMP,
                ?,
                ?,
                'SUCCESS',
                NULL
            )
        """, [
            RUN_ID,
            BATCH_ID,
            len(lifecycle_records),
            len(rejection_records)
        ])

        # ----------------------------------------------------
        # 7. Display verification
        # ----------------------------------------------------

        print("\n" + "=" * 65)
        print("TRIP LIFECYCLE VERIFICATION")
        print("=" * 65)

        print(f"Total lifecycle records: {len(lifecycle_records):,}")
        print(f"Valid trips: {valid_count:,}")
        print(f"Invalid trips: {invalid_count:,}")
        print(f"Rejected events: {len(rejection_records):,}")

        print("\nCURRENT LIFECYCLE STATUS")

        statuses = con.execute("""
            SELECT current_status, COUNT(*)
            FROM mart.trip_lifecycle
            GROUP BY current_status
            ORDER BY current_status
        """).fetchall()

        for status, count in statuses:
            print(f"{status}: {count:,}")

        print("\nCANCELLATION STAGES")

        cancellations = con.execute("""
            SELECT cancellation_stage, COUNT(*)
            FROM mart.trip_lifecycle
            WHERE current_status = 'CANCELLED'
            GROUP BY cancellation_stage
            ORDER BY cancellation_stage
        """).fetchall()

        for stage, count in cancellations:
            print(f"{stage}: {count:,}")

        print("\nAVERAGE LIFECYCLE METRICS")

        metrics = con.execute("""
            SELECT
                ROUND(AVG(trip_duration_minutes), 2),
                ROUND(AVG(pickup_wait_minutes), 2)
            FROM mart.trip_lifecycle
            WHERE lifecycle_valid = TRUE
        """).fetchone()

        print(f"Average trip duration: {metrics[0]} minutes")
        print(f"Average pickup wait: {metrics[1]} minutes")

        print("\nSAMPLE LIFECYCLE RECORDS")

        samples = con.execute("""
            SELECT
                trip_id,
                current_status,
                trip_duration_minutes,
                pickup_wait_minutes,
                cancellation_stage,
                lifecycle_valid
            FROM mart.trip_lifecycle
            ORDER BY trip_id
            LIMIT 10
        """).fetchall()

        for sample in samples:
            print(sample)

        print("\nLIFECYCLE PROCESSING COMPLETED SUCCESSFULLY!")

    finally:
        con.close()


if __name__ == "__main__":
    main()
