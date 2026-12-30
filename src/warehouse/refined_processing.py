
import duckdb
from pathlib import Path

# ============================================================
# CITYPULSE - REFINED LAYER PROCESSING
# Mission C: Deduplication, validation and transformation
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "CityPulse_Warehouse.duckdb"

BATCH_ID = "CITYPULSE_BATCH_001"


def main():
    print("=" * 65)
    print("CITYPULSE REFINED LAYER PROCESSING")
    print("=" * 65)

    if not DB_PATH.exists():
        raise FileNotFoundError(f"Warehouse database not found: {DB_PATH}")

    con = duckdb.connect(str(DB_PATH))

    try:
        # ----------------------------------------------------
        # 1. Read and verify RAW record counts
        # ----------------------------------------------------

        raw_counts = {}

        for table in [
            "trips",
            "gps_events",
            "payments",
            "stream_events"
        ]:
            raw_counts[table] = con.execute(
                f"SELECT COUNT(*) FROM raw.{table}"
            ).fetchone()[0]

        print("\nRAW SOURCE RECORDS")
        for table, count in raw_counts.items():
            print(f"raw.{table}: {count:,}")

        # ----------------------------------------------------
        # 2. Reset refined output for repeatable processing
        # ----------------------------------------------------

        con.execute("DELETE FROM refined.trips")
        con.execute("DELETE FROM refined.trip_events")
        con.execute("DELETE FROM refined.gps_events")
        con.execute("DELETE FROM refined.payments")

        con.execute("""
            DELETE FROM audit.rejected_events
            WHERE source_name = 'raw.trips'
        """)

        print("\nPrevious refined output cleared.")

        # ----------------------------------------------------
        # 3. Identify invalid trip records
        # ----------------------------------------------------

        invalid_count = con.execute("""
            SELECT COUNT(*)
            FROM raw.trips
            WHERE trip_id IS NULL
               OR booking_time IS NULL
               OR pickup_zone IS NULL
               OR drop_zone IS NULL
               OR (
                    trip_start_time IS NOT NULL
                    AND trip_end_time IS NOT NULL
                    AND trip_end_time < trip_start_time
               )
        """).fetchone()[0]

        # Store rejected records in audit table.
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
                'TRIP_REJECT_' ||
                    CAST(ROW_NUMBER() OVER () AS VARCHAR),
                'raw.trips',
                trip_id,
                CASE
                    WHEN trip_id IS NULL
                        THEN 'MISSING_TRIP_ID'
                    WHEN booking_time IS NULL
                        THEN 'MISSING_BOOKING_TIME'
                    WHEN pickup_zone IS NULL
                        THEN 'MISSING_PICKUP_ZONE'
                    WHEN drop_zone IS NULL
                        THEN 'MISSING_DROP_ZONE'
                    WHEN trip_end_time < trip_start_time
                        THEN 'END_BEFORE_START'
                    ELSE 'INVALID_TRIP_RECORD'
                END,
                to_json(raw.trips),
                ?
            FROM raw.trips
            WHERE trip_id IS NULL
               OR booking_time IS NULL
               OR pickup_zone IS NULL
               OR drop_zone IS NULL
               OR (
                    trip_start_time IS NOT NULL
                    AND trip_end_time IS NOT NULL
                    AND trip_end_time < trip_start_time
               )
        """, [BATCH_ID])

        # ----------------------------------------------------
        # 4. Deduplicate and transform trips
        # ----------------------------------------------------

        con.execute("""
            INSERT INTO refined.trips (
                trip_id,
                booking_id,
                rider_id,
                driver_id,
                vehicle_id,
                pickup_zone,
                drop_zone,
                booking_time,
                trip_start_time,
                trip_end_time,
                trip_status,
                trip_duration_minutes,
                pickup_wait_minutes
            )
            SELECT
                trip_id,
                booking_id,
                rider_id,
                driver_id,
                vehicle_id,
                pickup_zone,
                drop_zone,
                booking_time,
                trip_start_time,
                trip_end_time,
                trip_status,

                CASE
                    WHEN trip_start_time IS NOT NULL
                     AND trip_end_time IS NOT NULL
                     AND trip_end_time >= trip_start_time
                    THEN DATE_DIFF(
                        'second',
                        trip_start_time,
                        trip_end_time
                    ) / 60.0
                    ELSE NULL
                END,

                CASE
                    WHEN trip_start_time IS NOT NULL
                     AND booking_time IS NOT NULL
                     AND trip_start_time >= booking_time
                    THEN DATE_DIFF(
                        'second',
                        booking_time,
                        trip_start_time
                    ) / 60.0
                    ELSE NULL
                END

            FROM raw.trips
            WHERE trip_id IS NOT NULL
              AND booking_time IS NOT NULL
              AND pickup_zone IS NOT NULL
              AND drop_zone IS NOT NULL
              AND NOT (
                    trip_start_time IS NOT NULL
                    AND trip_end_time IS NOT NULL
                    AND trip_end_time < trip_start_time
              )

            QUALIFY ROW_NUMBER() OVER (
                PARTITION BY trip_id
                ORDER BY ingestion_timestamp DESC
            ) = 1
        """)

        refined_trips = con.execute("""
            SELECT COUNT(*) FROM refined.trips
        """).fetchone()[0]

        # ----------------------------------------------------
        # 5. Deduplicate stream events
        # ----------------------------------------------------

        con.execute("""
            INSERT INTO refined.trip_events (
                event_id,
                trip_id,
                event_type,
                event_time,
                source_sequence
            )
            SELECT
                event_id,
                JSON_EXTRACT_STRING(payload, '$.trip_id'),
                event_type,
                event_time,
                TRY_CAST(
                    JSON_EXTRACT_STRING(
                        payload,
                        '$.source_sequence'
                    ) AS BIGINT
                )
            FROM raw.stream_events
            WHERE event_id IS NOT NULL
              AND JSON_EXTRACT_STRING(
                    payload,
                    '$.trip_id'
                  ) IS NOT NULL
              AND event_type IS NOT NULL
              AND event_time IS NOT NULL

            QUALIFY ROW_NUMBER() OVER (
                PARTITION BY event_id
                ORDER BY ingestion_timestamp DESC
            ) = 1
        """)

        refined_events = con.execute("""
            SELECT COUNT(*) FROM refined.trip_events
        """).fetchone()[0]

        # ----------------------------------------------------
        # 6. Deduplicate GPS events
        # ----------------------------------------------------

        con.execute("""
            INSERT INTO refined.gps_events (
                event_id,
                trip_id,
                vehicle_id,
                event_time,
                latitude,
                longitude,
                speed_kmph,
                heading,
                device_id
            )
            SELECT
                event_id,
                trip_id,
                vehicle_id,
                event_time,
                latitude,
                longitude,
                speed_kmph,
                heading,
                device_id
            FROM raw.gps_events
            WHERE event_id IS NOT NULL
              AND trip_id IS NOT NULL
              AND event_time IS NOT NULL

            QUALIFY ROW_NUMBER() OVER (
                PARTITION BY event_id
                ORDER BY ingestion_timestamp DESC
            ) = 1
        """)

        refined_gps = con.execute("""
            SELECT COUNT(*) FROM refined.gps_events
        """).fetchone()[0]

        # ----------------------------------------------------
        # 7. Deduplicate payment records
        # ----------------------------------------------------

        con.execute("""
            INSERT INTO refined.payments (
                payment_id,
                trip_id,
                payment_time,
                amount,
                payment_status,
                payment_method,
                transaction_reference
            )
            SELECT
                payment_id,
                trip_id,
                payment_time,
                amount,
                payment_status,
                payment_method,
                transaction_reference
            FROM raw.payments
            WHERE payment_id IS NOT NULL
              AND trip_id IS NOT NULL
              AND payment_time IS NOT NULL

            QUALIFY ROW_NUMBER() OVER (
                PARTITION BY payment_id
                ORDER BY ingestion_timestamp DESC
            ) = 1
        """)

        refined_payments = con.execute("""
            SELECT COUNT(*) FROM refined.payments
        """).fetchone()[0]

        # ----------------------------------------------------
        # 8. Record processing run
        # ----------------------------------------------------

        rejected_count = con.execute("""
            SELECT COUNT(*)
            FROM audit.rejected_events
            WHERE source_name = 'raw.trips'
        """).fetchone()[0]

        run_id = "MISSION_C_REFINED_001"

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
                'Refined Layer Processing',
                ?,
                CURRENT_TIMESTAMP,
                CURRENT_TIMESTAMP,
                ?,
                ?,
                'SUCCESS',
                NULL
            )
            ON CONFLICT (run_id) DO NOTHING
        """, [
            run_id,
            BATCH_ID,
            refined_trips + refined_events
                + refined_gps + refined_payments,
            rejected_count
        ])

        # ----------------------------------------------------
        # 9. Display final verification
        # ----------------------------------------------------

        print("\n" + "=" * 65)
        print("REFINED WAREHOUSE VERIFICATION")
        print("=" * 65)

        print(f"refined.trips:       {refined_trips:,}")
        print(f"refined.trip_events: {refined_events:,}")
        print(f"refined.gps_events:  {refined_gps:,}")
        print(f"refined.payments:    {refined_payments:,}")

        print("-" * 65)
        print(f"Rejected trip records: {rejected_count:,}")

        print("\nTRIP STATUS DISTRIBUTION")

        status_rows = con.execute("""
            SELECT trip_status, COUNT(*) AS total
            FROM refined.trips
            GROUP BY trip_status
            ORDER BY trip_status
        """).fetchall()

        for status, total in status_rows:
            print(f"{status}: {total:,}")

        print("\nTRIP METRICS")

        metrics = con.execute("""
            SELECT
                ROUND(AVG(trip_duration_minutes), 2),
                ROUND(AVG(pickup_wait_minutes), 2),
                MIN(trip_duration_minutes),
                MAX(trip_duration_minutes)
            FROM refined.trips
        """).fetchone()

        print(f"Average trip duration: {metrics[0]} minutes")
        print(f"Average booking-to-start wait: {metrics[1]} minutes")
        print(f"Minimum trip duration: {metrics[2]} minutes")
        print(f"Maximum trip duration: {metrics[3]} minutes")

        print("\nPROCESSING AUDIT")

        audit_row = con.execute("""
            SELECT run_status, records_processed, records_rejected
            FROM audit.processing_runs
            WHERE run_id = ?
        """, [run_id]).fetchone()

        print(f"Run status: {audit_row[0]}")
        print(f"Records processed: {audit_row[1]:,}")
        print(f"Records rejected: {audit_row[2]:,}")

        print("\nREFINED LAYER PROCESSING COMPLETED SUCCESSFULLY!")

    finally:
        con.close()


if __name__ == "__main__":
    main()
