
import duckdb
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DB_PATH = ROOT_DIR / "data" / "CityPulse_Warehouse.duckdb"

con = duckdb.connect(str(DB_PATH), read_only=True)

try:
    print("=" * 65)
    print("CITYPULSE MISSION D - FINAL WAREHOUSE VERIFICATION")
    print("=" * 65)

    # Warehouse tables
    tables = con.execute("""
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_schema IN ('mart', 'audit')
        ORDER BY table_schema, table_name
    """).fetchall()

    print("\nWAREHOUSE TABLES")
    for schema, table in tables:
        print(f"{schema}.{table}")

    # Record counts
    print("\nLIFECYCLE RECORD COUNTS")

    lifecycle_count = con.execute("""
        SELECT COUNT(*) FROM mart.trip_lifecycle
    """).fetchone()[0]

    analytics_count = con.execute("""
        SELECT COUNT(*) FROM mart.lifecycle_analytics
    """).fetchone()[0]

    rejected_count = con.execute("""
        SELECT COUNT(*)
        FROM audit.rejected_events
    """).fetchone()[0]

    print(f"trip_lifecycle: {lifecycle_count:,}")
    print(f"lifecycle_analytics: {analytics_count:,}")
    print(f"rejected_events: {rejected_count:,}")

    # Status distribution
    print("\nLIFECYCLE STATUS")

    statuses = con.execute("""
        SELECT current_status, COUNT(*)
        FROM mart.trip_lifecycle
        GROUP BY current_status
        ORDER BY current_status
    """).fetchall()

    for status, count in statuses:
        print(f"{status}: {count:,}")

    # Invalid records
    invalid_count = con.execute("""
        SELECT COUNT(*)
        FROM mart.trip_lifecycle
        WHERE lifecycle_valid IS NOT TRUE
    """).fetchone()[0]

    print("\nFINAL VALIDITY")
    print(f"Invalid lifecycle records: {invalid_count}")

    # Final result
    passed = (
        lifecycle_count == 25000
        and analytics_count == 10
        and invalid_count == 0
    )

    print("\n" + "=" * 65)

    if passed:
        print("MISSION D WAREHOUSE VERIFICATION PASSED!")
    else:
        print("MISSION D WAREHOUSE VERIFICATION NEEDS REVIEW.")

    print("=" * 65)

finally:
    con.close()
