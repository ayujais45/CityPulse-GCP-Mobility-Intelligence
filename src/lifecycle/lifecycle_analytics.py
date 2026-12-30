
from pathlib import Path
import duckdb


ROOT_DIR = Path(__file__).resolve().parents[2]
DB_PATH = ROOT_DIR / "data" / "CityPulse_Warehouse.duckdb"


def main():
    print("=" * 65)
    print("CITYPULSE LIFECYCLE ANALYTICS AND VALIDATION")
    print("=" * 65)

    con = duckdb.connect(str(DB_PATH))

    try:
        # --------------------------------------------------
        # 1. Compare source and lifecycle record counts
        # --------------------------------------------------
        source_count = con.execute("""
            SELECT COUNT(DISTINCT trip_id)
            FROM raw.trips
        """).fetchone()[0]

        lifecycle_count = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
        """).fetchone()[0]

        print("\nRECORD COUNT VERIFICATION")
        print(f"Source trips:     {source_count:,}")
        print(f"Lifecycle trips:  {lifecycle_count:,}")

        # --------------------------------------------------
        # 2. Validate completed trips
        # --------------------------------------------------
        completed_invalid = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
            WHERE current_status = 'COMPLETED'
              AND (
                    trip_duration_minutes IS NULL
                    OR pickup_wait_minutes IS NULL
                    OR cancellation_stage IS NOT NULL
                  )
        """).fetchone()[0]

        # --------------------------------------------------
        # 3. Validate cancelled trips
        # --------------------------------------------------
        cancelled_invalid = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
            WHERE current_status = 'CANCELLED'
              AND (
                    cancellation_stage IS NULL
                    OR trip_duration_minutes IS NOT NULL
                    OR pickup_wait_minutes IS NOT NULL
                  )
        """).fetchone()[0]

        # --------------------------------------------------
        # 4. Check invalid lifecycle records
        # --------------------------------------------------
        invalid_records = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
            WHERE lifecycle_valid = FALSE
        """).fetchone()[0]

        # --------------------------------------------------
        # 5. Check missing trip identifiers
        # --------------------------------------------------
        missing_ids = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
            WHERE trip_id IS NULL
        """).fetchone()[0]

        print("\nLIFECYCLE DATA QUALITY CHECKS")
        print(f"Completed-trip inconsistencies: {completed_invalid}")
        print(f"Cancelled-trip inconsistencies: {cancelled_invalid}")
        print(f"Invalid lifecycle records:      {invalid_records}")
        print(f"Missing trip identifiers:       {missing_ids}")

        # --------------------------------------------------
        # 6. Lifecycle status analytics
        # --------------------------------------------------
        print("\nTRIP STATUS ANALYTICS")

        status_rows = con.execute("""
            SELECT
                current_status,
                COUNT(*) AS total_trips,
                ROUND(
                    COUNT(*) * 100.0 /
                    NULLIF(SUM(COUNT(*)) OVER (), 0),
                    2
                ) AS percentage
            FROM mart.trip_lifecycle
            GROUP BY current_status
            ORDER BY current_status
        """).fetchall()

        for status, total, percentage in status_rows:
            print(
                f"{status}: {total:,} trips "
                f"({percentage}%)"
            )

        # --------------------------------------------------
        # 7. Cancellation-stage analytics
        # --------------------------------------------------
        print("\nCANCELLATION STAGE ANALYTICS")

        cancellation_rows = con.execute("""
            SELECT
                cancellation_stage,
                COUNT(*) AS total_trips
            FROM mart.trip_lifecycle
            WHERE current_status = 'CANCELLED'
            GROUP BY cancellation_stage
            ORDER BY cancellation_stage
        """).fetchall()

        for stage, total in cancellation_rows:
            print(f"{stage}: {total:,}")

        # --------------------------------------------------
        # 8. Completed-trip performance metrics
        # --------------------------------------------------
        metrics = con.execute("""
            SELECT
                ROUND(AVG(trip_duration_minutes), 2),
                ROUND(MIN(trip_duration_minutes), 2),
                ROUND(MAX(trip_duration_minutes), 2),
                ROUND(AVG(pickup_wait_minutes), 2)
            FROM mart.trip_lifecycle
            WHERE current_status = 'COMPLETED'
        """).fetchone()

        avg_duration, min_duration, max_duration, avg_wait = metrics

        print("\nTRIP PERFORMANCE METRICS")
        print(f"Average trip duration: {avg_duration} minutes")
        print(f"Minimum trip duration: {min_duration} minutes")
        print(f"Maximum trip duration: {max_duration} minutes")
        print(f"Average pickup wait:   {avg_wait} minutes")

        # --------------------------------------------------
        # 9. Save analytics results
        # --------------------------------------------------
        con.execute("""
            CREATE TABLE IF NOT EXISTS mart.lifecycle_analytics (
                metric_name VARCHAR,
                metric_value DOUBLE,
                metric_unit VARCHAR,
                generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        con.execute("DELETE FROM mart.lifecycle_analytics")

        analytics_records = [
            ("source_trip_count", float(source_count), "trips"),
            ("lifecycle_trip_count", float(lifecycle_count), "trips"),
            ("completed_trip_inconsistencies", float(completed_invalid), "records"),
            ("cancelled_trip_inconsistencies", float(cancelled_invalid), "records"),
            ("invalid_lifecycle_records", float(invalid_records), "records"),
            ("missing_trip_identifiers", float(missing_ids), "records"),
            ("average_trip_duration", float(avg_duration or 0), "minutes"),
            ("minimum_trip_duration", float(min_duration or 0), "minutes"),
            ("maximum_trip_duration", float(max_duration or 0), "minutes"),
            ("average_pickup_wait", float(avg_wait or 0), "minutes")
        ]

        con.executemany("""
            INSERT INTO mart.lifecycle_analytics (
                metric_name,
                metric_value,
                metric_unit
            )
            VALUES (?, ?, ?)
        """, analytics_records)

        # --------------------------------------------------
        # 10. Final validation result
        # --------------------------------------------------
        checks_passed = (
            source_count == lifecycle_count
            and completed_invalid == 0
            and cancelled_invalid == 0
            and invalid_records == 0
            and missing_ids == 0
        )

        print("\nSAVED ANALYTICS")
        saved_count = con.execute("""
            SELECT COUNT(*)
            FROM mart.lifecycle_analytics
        """).fetchone()[0]

        print(f"Analytics records saved: {saved_count}")
        print("Destination: mart.lifecycle_analytics")

        print("\n" + "=" * 65)

        if checks_passed:
            print("ALL LIFECYCLE VALIDATION CHECKS PASSED!")
        else:
            print("LIFECYCLE VALIDATION NEEDS INVESTIGATION.")

        print("=" * 65)

    finally:
        con.close()


if __name__ == "__main__":
    main()
