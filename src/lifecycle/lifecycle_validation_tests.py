
from pathlib import Path
import duckdb
import sys


ROOT_DIR = Path(__file__).resolve().parents[2]
DB_PATH = ROOT_DIR / "data" / "CityPulse_Warehouse.duckdb"


def run_test(name, condition, details=""):
    if condition:
        print(f"PASS: {name}")
        return True

    print(f"FAIL: {name}")
    if details:
        print(f"      Details: {details}")
    return False


def main():
    print("=" * 65)
    print("CITYPULSE AUTOMATED LIFECYCLE VALIDATION TESTS")
    print("=" * 65)

    if not DB_PATH.exists():
        print(f"Database not found: {DB_PATH}")
        sys.exit(1)

    con = duckdb.connect(str(DB_PATH), read_only=True)

    results = []

    try:
        # --------------------------------------------------
        # Test 1: Source and lifecycle record counts
        # --------------------------------------------------
        source_count = con.execute("""
            SELECT COUNT(DISTINCT trip_id)
            FROM raw.trips
        """).fetchone()[0]

        lifecycle_count = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
        """).fetchone()[0]

        results.append(run_test(
            "Source and lifecycle counts match",
            source_count == lifecycle_count,
            f"Source={source_count}, Lifecycle={lifecycle_count}"
        ))

        # --------------------------------------------------
        # Test 2: No duplicate trip identifiers
        # --------------------------------------------------
        duplicate_count = con.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT trip_id
                FROM mart.trip_lifecycle
                GROUP BY trip_id
                HAVING COUNT(*) > 1
            ) duplicates
        """).fetchone()[0]

        results.append(run_test(
            "No duplicate lifecycle trip identifiers",
            duplicate_count == 0,
            f"Duplicate trip IDs={duplicate_count}"
        ))

        # --------------------------------------------------
        # Test 3: No missing trip identifiers
        # --------------------------------------------------
        missing_count = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
            WHERE trip_id IS NULL
        """).fetchone()[0]

        results.append(run_test(
            "No missing trip identifiers",
            missing_count == 0,
            f"Missing IDs={missing_count}"
        ))

        # --------------------------------------------------
        # Test 4: Only supported final statuses
        # --------------------------------------------------
        invalid_status_count = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
            WHERE current_status NOT IN (
                'COMPLETED',
                'CANCELLED'
            )
            OR current_status IS NULL
        """).fetchone()[0]

        results.append(run_test(
            "All trips have supported final statuses",
            invalid_status_count == 0,
            f"Unsupported statuses={invalid_status_count}"
        ))

        # --------------------------------------------------
        # Test 5: Completed trips have valid metrics
        # --------------------------------------------------
        invalid_completed = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
            WHERE current_status = 'COMPLETED'
              AND (
                    trip_duration_minutes IS NULL
                    OR pickup_wait_minutes IS NULL
                    OR trip_duration_minutes <= 0
                    OR pickup_wait_minutes < 0
                    OR cancellation_stage IS NOT NULL
                  )
        """).fetchone()[0]

        results.append(run_test(
            "Completed trips have valid performance metrics",
            invalid_completed == 0,
            f"Invalid completed trips={invalid_completed}"
        ))

        # --------------------------------------------------
        # Test 6: Cancelled trips have valid cancellation data
        # --------------------------------------------------
        invalid_cancelled = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
            WHERE current_status = 'CANCELLED'
              AND (
                    cancellation_stage IS NULL
                    OR cancellation_stage NOT IN (
                        'AFTER_BOOKED',
                        'AFTER_DRIVER_ASSIGNED',
                        'AFTER_ARRIVED'
                    )
                    OR trip_duration_minutes IS NOT NULL
                    OR pickup_wait_minutes IS NOT NULL
                  )
        """).fetchone()[0]

        results.append(run_test(
            "Cancelled trips have valid cancellation stages",
            invalid_cancelled == 0,
            f"Invalid cancelled trips={invalid_cancelled}"
        ))

        # --------------------------------------------------
        # Test 7: Lifecycle validity flags
        # --------------------------------------------------
        invalid_lifecycle = con.execute("""
            SELECT COUNT(*)
            FROM mart.trip_lifecycle
            WHERE lifecycle_valid IS NOT TRUE
        """).fetchone()[0]

        results.append(run_test(
            "All lifecycle records are valid",
            invalid_lifecycle == 0,
            f"Invalid lifecycle records={invalid_lifecycle}"
        ))

        # --------------------------------------------------
        # Test 8: Lifecycle analytics table exists and is populated
        # --------------------------------------------------
        analytics_exists = con.execute("""
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = 'mart'
              AND table_name = 'lifecycle_analytics'
        """).fetchone()[0] == 1

        analytics_count = 0

        if analytics_exists:
            analytics_count = con.execute("""
                SELECT COUNT(*)
                FROM mart.lifecycle_analytics
            """).fetchone()[0]

        results.append(run_test(
            "Lifecycle analytics table is populated",
            analytics_exists and analytics_count > 0,
            f"Table exists={analytics_exists}, rows={analytics_count}"
        ))

        # --------------------------------------------------
        # Test 9: Completed and cancelled counts reconcile
        # --------------------------------------------------
        status_counts = con.execute("""
            SELECT
                COUNT(*) FILTER (
                    WHERE current_status = 'COMPLETED'
                ),
                COUNT(*) FILTER (
                    WHERE current_status = 'CANCELLED'
                )
            FROM mart.trip_lifecycle
        """).fetchone()

        completed_count, cancelled_count = status_counts

        results.append(run_test(
            "Completed and cancelled totals reconcile",
            completed_count + cancelled_count == lifecycle_count,
            (
                f"Completed={completed_count}, "
                f"Cancelled={cancelled_count}, "
                f"Total={lifecycle_count}"
            )
        ))

        # --------------------------------------------------
        # Final test summary
        # --------------------------------------------------
        passed = sum(results)
        failed = len(results) - passed

        print("\n" + "=" * 65)
        print("AUTOMATED TEST SUMMARY")
        print("=" * 65)

        print(f"Total tests:  {len(results)}")
        print(f"Passed:       {passed}")
        print(f"Failed:       {failed}")

        if failed == 0:
            print("\nALL AUTOMATED LIFECYCLE TESTS PASSED!")
        else:
            print("\nSOME LIFECYCLE TESTS FAILED.")

        print("=" * 65)

        if failed:
            sys.exit(1)

    finally:
        con.close()


if __name__ == "__main__":
    main()
