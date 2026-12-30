
import duckdb
from pathlib import Path
from datetime import datetime, timezone

# ==========================================
# CITYPULSE - WAREHOUSE DATABASE SETUP
# Mission C: BigQuery Warehouse Design
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATABASE_PATH = PROJECT_ROOT / "data" / "CityPulse_Warehouse.duckdb"

# Create database directory
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("CITYPULSE WAREHOUSE INITIALIZATION")
print("=" * 60)

# Connect to DuckDB
con = duckdb.connect(str(DATABASE_PATH))

# ==========================================
# 1. CREATE WAREHOUSE SCHEMAS
# ==========================================

schemas = ["raw", "refined", "mart", "audit"]

for schema in schemas:
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    print(f"Created schema: {schema}")

# ==========================================
# 2. RAW LAYER TABLES
# ==========================================

con.execute("""
CREATE TABLE IF NOT EXISTS raw.trips (
    trip_id VARCHAR,
    booking_id VARCHAR,
    rider_id VARCHAR,
    driver_id VARCHAR,
    vehicle_id VARCHAR,
    pickup_zone VARCHAR,
    drop_zone VARCHAR,
    booking_time TIMESTAMP,
    trip_start_time TIMESTAMP,
    trip_end_time TIMESTAMP,
    trip_status VARCHAR,
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    batch_id VARCHAR
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS raw.gps_events (
    event_id VARCHAR,
    trip_id VARCHAR,
    vehicle_id VARCHAR,
    event_time TIMESTAMP,
    latitude DOUBLE,
    longitude DOUBLE,
    speed_kmph DOUBLE,
    heading DOUBLE,
    device_id VARCHAR,
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    batch_id VARCHAR
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS raw.payments (
    payment_id VARCHAR,
    trip_id VARCHAR,
    payment_time TIMESTAMP,
    amount DOUBLE,
    payment_status VARCHAR,
    payment_method VARCHAR,
    transaction_reference VARCHAR,
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    batch_id VARCHAR
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS raw.vehicles (
    vehicle_id VARCHAR,
    vehicle_type VARCHAR,
    capacity INTEGER,
    service_zone VARCHAR,
    active_flag BOOLEAN,
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    batch_id VARCHAR
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS raw.drivers (
    driver_id VARCHAR,
    driver_type VARCHAR,
    home_zone VARCHAR,
    active_flag BOOLEAN,
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    batch_id VARCHAR
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS raw.service_incidents (
    incident_id VARCHAR,
    trip_id VARCHAR,
    incident_time TIMESTAMP,
    incident_type VARCHAR,
    severity VARCHAR,
    resolution_status VARCHAR,
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    batch_id VARCHAR
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS raw.stream_events (
    event_id VARCHAR,
    event_type VARCHAR,
    event_time TIMESTAMP,
    publish_time TIMESTAMP,
    schema_version VARCHAR,
    payload JSON,
    ingestion_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    batch_id VARCHAR
)
""")

print("\nRaw layer tables created.")

# ==========================================
# 3. REFINED LAYER TABLES
# ==========================================

con.execute("""
CREATE TABLE IF NOT EXISTS refined.trips (
    trip_id VARCHAR PRIMARY KEY,
    booking_id VARCHAR,
    rider_id VARCHAR,
    driver_id VARCHAR,
    vehicle_id VARCHAR,
    pickup_zone VARCHAR,
    drop_zone VARCHAR,
    booking_time TIMESTAMP,
    trip_start_time TIMESTAMP,
    trip_end_time TIMESTAMP,
    trip_status VARCHAR,
    trip_duration_minutes DOUBLE,
    pickup_wait_minutes DOUBLE,
    processing_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS refined.trip_events (
    event_id VARCHAR PRIMARY KEY,
    trip_id VARCHAR,
    event_type VARCHAR,
    event_time TIMESTAMP,
    source_sequence BIGINT,
    processing_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS refined.gps_events (
    event_id VARCHAR PRIMARY KEY,
    trip_id VARCHAR,
    vehicle_id VARCHAR,
    event_time TIMESTAMP,
    latitude DOUBLE,
    longitude DOUBLE,
    speed_kmph DOUBLE,
    heading DOUBLE,
    device_id VARCHAR,
    processing_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS refined.payments (
    payment_id VARCHAR PRIMARY KEY,
    trip_id VARCHAR,
    payment_time TIMESTAMP,
    amount DOUBLE,
    payment_status VARCHAR,
    payment_method VARCHAR,
    transaction_reference VARCHAR,
    processing_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

print("Refined layer tables created.")

# ==========================================
# 4. MART LAYER TABLES
# ==========================================

con.execute("""
CREATE TABLE IF NOT EXISTS mart.trip_lifecycle (
    trip_id VARCHAR PRIMARY KEY,
    current_status VARCHAR,
    first_event_time TIMESTAMP,
    last_event_time TIMESTAMP,
    trip_duration_minutes DOUBLE,
    pickup_wait_minutes DOUBLE,
    cancellation_stage VARCHAR,
    lifecycle_valid BOOLEAN
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS mart.zone_demand (
    service_zone VARCHAR,
    window_start TIMESTAMP,
    window_end TIMESTAMP,
    booking_count BIGINT,
    completed_trips BIGINT,
    cancelled_trips BIGINT,
    PRIMARY KEY (service_zone, window_start)
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS mart.vehicle_utilisation (
    vehicle_id VARCHAR,
    vehicle_type VARCHAR,
    service_zone VARCHAR,
    completed_trips BIGINT,
    total_trip_minutes DOUBLE
)
""")

print("Mart layer tables created.")

# ==========================================
# 5. AUDIT TABLES
# ==========================================

con.execute("""
CREATE TABLE IF NOT EXISTS audit.rejected_events (
    rejection_id VARCHAR PRIMARY KEY,
    source_name VARCHAR,
    event_id VARCHAR,
    rejection_reason VARCHAR,
    rejected_record JSON,
    rejection_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    batch_id VARCHAR
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS audit.processing_runs (
    run_id VARCHAR PRIMARY KEY,
    pipeline_name VARCHAR,
    batch_id VARCHAR,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    records_processed BIGINT DEFAULT 0,
    records_rejected BIGINT DEFAULT 0,
    run_status VARCHAR,
    error_message VARCHAR
)
""")

print("Audit tables created.")

# ==========================================
# 6. VERIFY DATABASE STRUCTURE
# ==========================================

print("\n" + "=" * 60)
print("WAREHOUSE TABLE VERIFICATION")
print("=" * 60)

tables = con.execute("""
SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_schema IN ('raw', 'refined', 'mart', 'audit')
AND table_type = 'BASE TABLE'
ORDER BY table_schema, table_name
""").fetchall()

for schema, table in tables:
    print(f"{schema}.{table}")

print("\nTotal tables created:", len(tables))

# ==========================================
# 7. SAVE INITIALIZATION AUDIT
# ==========================================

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
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
""", [
    "INIT_001",
    "Warehouse Initialization",
    "BATCH_001",
    datetime.now(timezone.utc).replace(tzinfo=None),
    datetime.now(timezone.utc).replace(tzinfo=None),
    0,
    0,
    "SUCCESS",
    None
])

con.close()

print("\n" + "=" * 60)
print("CITYPULSE WAREHOUSE INITIALIZED SUCCESSFULLY")
print("=" * 60)
print("Database:", DATABASE_PATH)
print("Schemas: RAW | REFINED | MART | AUDIT")
print("Total tables:", len(tables))
print("Initialization audit: SUCCESS")
