
import duckdb
import pandas as pd
import json
import random
from pathlib import Path
from datetime import datetime, timedelta

# ==============================================
# CITYPULSE - SYNTHETIC DATA GENERATION & LOADING
# Mission C: Raw Warehouse Population
# ==============================================

random.seed(42)

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "CityPulse_Warehouse.duckdb"

DATA_DIR.mkdir(parents=True, exist_ok=True)

BATCH_ID = "CITYPULSE_BATCH_001"

print("=" * 65)
print("CITYPULSE SYNTHETIC DATA GENERATION")
print("=" * 65)

# ==============================================
# 1. CONFIGURATION
# ==============================================

TRIP_COUNT = 25000
GPS_COUNT = 50000
VEHICLE_COUNT = 500
DRIVER_COUNT = 1000
INCIDENT_COUNT = 1000

zones = [
    "Central", "North", "South", "East",
    "West", "Airport", "Electronic_City",
    "Whitefield", "Indiranagar", "Koramangala"
]

coordinates = {
    "Central": (12.9716, 77.5946),
    "North": (13.0358, 77.5970),
    "South": (12.9081, 77.5833),
    "East": (12.9850, 77.6500),
    "West": (12.9750, 77.5500),
    "Airport": (13.1986, 77.7066),
    "Electronic_City": (12.8452, 77.6602),
    "Whitefield": (12.9698, 77.7500),
    "Indiranagar": (12.9784, 77.6408),
    "Koramangala": (12.9352, 77.6245)
}

base_time = datetime(2026, 1, 1, 0, 0, 0)

def random_time():
    return base_time + timedelta(
        minutes=random.randint(0, 365 * 24 * 60)
    )

# ==============================================
# 2. GENERATE VEHICLES
# ==============================================

vehicles = []

for i in range(1, VEHICLE_COUNT + 1):
    vehicles.append({
        "vehicle_id": f"VEH{i:05d}",
        "vehicle_type": random.choice(
            ["Sedan", "SUV", "Hatchback", "Electric"]
        ),
        "capacity": random.choice([2, 4, 5, 6, 7]),
        "service_zone": random.choice(zones),
        "active_flag": random.choice([True, True, True, False])
    })

vehicles_df = pd.DataFrame(vehicles)

# ==============================================
# 3. GENERATE DRIVERS
# ==============================================

drivers = []

for i in range(1, DRIVER_COUNT + 1):
    drivers.append({
        "driver_id": f"DRV{i:05d}",
        "driver_type": random.choice(
            ["Full-Time", "Part-Time", "Contract"]
        ),
        "home_zone": random.choice(zones),
        "active_flag": random.choice([True, True, True, False])
    })

drivers_df = pd.DataFrame(drivers)

# ==============================================
# 4. GENERATE TRIPS
# ==============================================

trips = []
trip_events = []

for i in range(1, TRIP_COUNT + 1):

    trip_id = f"TRP{i:07d}"
    booking_time = random_time()

    pickup_zone = random.choice(zones)
    drop_zone = random.choice(zones)

    driver_id = random.choice(drivers)["driver_id"]
    vehicle_id = random.choice(vehicles)["vehicle_id"]

    # Most trips complete; some are cancelled.
    cancelled = random.random() < 0.12

    booking_channel = random.choice(
        ["Mobile", "Web", "Partner"]
    )

    rider_id = f"RDR{random.randint(1, 15000):05d}"

    booking_id = f"BKG{i:07d}"

    assigned_time = booking_time + timedelta(
        minutes=random.randint(1, 8)
    )

    arrived_time = assigned_time + timedelta(
        minutes=random.randint(2, 12)
    )

    start_time = arrived_time + timedelta(
        minutes=random.randint(1, 5)
    )

    end_time = start_time + timedelta(
        minutes=random.randint(10, 60)
    )

    if cancelled:
        stage = random.choice(["BOOKED", "DRIVER_ASSIGNED", "ARRIVED"])

        if stage == "BOOKED":
            final_status = "CANCELLED"
            end_time = None
            trip_start = None
            trip_events.append(
                (trip_id, "BOOKED", booking_time)
            )
            trip_events.append(
                (trip_id, "CANCELLED", booking_time + timedelta(minutes=2))
            )

        elif stage == "DRIVER_ASSIGNED":
            final_status = "CANCELLED"
            end_time = None
            trip_start = None
            trip_events.extend([
                (trip_id, "BOOKED", booking_time),
                (trip_id, "DRIVER_ASSIGNED", assigned_time),
                (trip_id, "CANCELLED", assigned_time + timedelta(minutes=3))
            ])

        else:
            final_status = "CANCELLED"
            end_time = None
            trip_start = None
            trip_events.extend([
                (trip_id, "BOOKED", booking_time),
                (trip_id, "DRIVER_ASSIGNED", assigned_time),
                (trip_id, "ARRIVED", arrived_time),
                (trip_id, "CANCELLED", arrived_time + timedelta(minutes=3))
            ])

    else:
        final_status = "COMPLETED"
        trip_start = start_time

        trip_events.extend([
            (trip_id, "BOOKED", booking_time),
            (trip_id, "DRIVER_ASSIGNED", assigned_time),
            (trip_id, "ARRIVED", arrived_time),
            (trip_id, "STARTED", start_time),
            (trip_id, "COMPLETED", end_time)
        ])

    trips.append({
        "trip_id": trip_id,
        "booking_id": booking_id,
        "rider_id": rider_id,
        "driver_id": driver_id,
        "vehicle_id": vehicle_id,
        "pickup_zone": pickup_zone,
        "drop_zone": drop_zone,
        "booking_time": booking_time,
        "trip_start_time": trip_start,
        "trip_end_time": end_time,
        "trip_status": final_status,
        "booking_channel": booking_channel
    })

trips_df = pd.DataFrame(trips)

# ==============================================
# 5. GENERATE PAYMENTS
# ==============================================

payments = []

for i, trip in enumerate(trips, start=1):

    amount = round(random.uniform(100, 1500), 2)

    payments.append({
        "payment_id": f"PAY{i:07d}",
        "trip_id": trip["trip_id"],
        "payment_time": random_time(),
        "amount": amount,
        "payment_status": random.choice(
            ["SUCCESS", "SUCCESS", "SUCCESS", "FAILED", "PENDING"]
        ),
        "payment_method": random.choice(
            ["UPI", "Card", "Cash", "Wallet"]
        ),
        "transaction_reference": f"TXN{i:07d}"
    })

payments_df = pd.DataFrame(payments)

# ==============================================
# 6. GENERATE GPS EVENTS
# ==============================================

gps_events = []

for i in range(1, GPS_COUNT + 1):

    trip = random.choice(trips)
    zone = trip["pickup_zone"]

    latitude, longitude = coordinates[zone]

    gps_events.append({
        "event_id": f"GPS{i:08d}",
        "trip_id": trip["trip_id"],
        "vehicle_id": trip["vehicle_id"],
        "event_time": random_time(),
        "latitude": round(latitude + random.uniform(-0.015, 0.015), 6),
        "longitude": round(longitude + random.uniform(-0.015, 0.015), 6),
        "speed_kmph": round(random.uniform(0, 100), 2),
        "heading": round(random.uniform(0, 359), 2),
        "device_id": f"DEV{random.randint(1, 600):05d}"
    })

gps_df = pd.DataFrame(gps_events)

# ==============================================
# 7. GENERATE SERVICE INCIDENTS
# ==============================================

incidents = []

for i in range(1, INCIDENT_COUNT + 1):

    trip = random.choice(trips)

    incidents.append({
        "incident_id": f"INC{i:06d}",
        "trip_id": trip["trip_id"],
        "incident_time": random_time(),
        "incident_type": random.choice(
            ["Traffic", "Vehicle Breakdown", "Safety", "Delay"]
        ),
        "severity": random.choice(
            ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        ),
        "resolution_status": random.choice(
            ["OPEN", "IN_PROGRESS", "RESOLVED"]
        )
    })

incidents_df = pd.DataFrame(incidents)

# ==============================================
# 8. GENERATE STREAM EVENTS
# ==============================================

stream_events = []

for i, (trip_id, event_type, event_time) in enumerate(
    trip_events, start=1
):

    stream_events.append({
        "event_id": f"EVT{i:08d}",
        "event_type": event_type,
        "event_time": event_time,
        "publish_time": event_time + timedelta(
            seconds=random.randint(1, 60)
        ),
        "schema_version": "1.0",
        "payload": json.dumps({
            "trip_id": trip_id,
            "status": event_type,
            "source_sequence": i
        })
    })

stream_df = pd.DataFrame(stream_events)

# ==============================================
# 9. SAVE SOURCE DATASETS
# ==============================================

csv_datasets = {
    "trips.csv": trips_df,
    "vehicles.csv": vehicles_df,
    "drivers.csv": drivers_df,
    "payments.csv": payments_df,
    "service_incidents.csv": incidents_df
}

for filename, dataframe in csv_datasets.items():
    dataframe.to_csv(DATA_DIR / filename, index=False)

gps_df.to_json(
    DATA_DIR / "gps_events.json",
    orient="records",
    lines=True,
    date_format="iso"
)

stream_df.to_json(
    DATA_DIR / "stream_events.json",
    orient="records",
    lines=True,
    date_format="iso"
)

print("\nSynthetic datasets generated:")
for filename, dataframe in csv_datasets.items():
    print(f"{filename}: {len(dataframe)} records")

print(f"gps_events.json: {len(gps_df)} records")
print(f"stream_events.json: {len(stream_df)} records")

# ==============================================
# 10. LOAD INTO RAW WAREHOUSE
# ==============================================

print("\nLoading datasets into RAW warehouse...")

con = duckdb.connect(str(DB_PATH))

def load_dataframe(table_name, dataframe, columns):
    temp_name = "temp_" + table_name.replace(".", "_")
    con.register(temp_name, dataframe)

    column_list = ", ".join(columns)

    con.execute(f"""
        INSERT INTO {table_name} ({column_list}, batch_id)
        SELECT {column_list}, '{BATCH_ID}'
        FROM {temp_name}
    """)

    con.unregister(temp_name)

# Trips
load_dataframe(
    "raw.trips",
    trips_df,
    [
        "trip_id", "booking_id", "rider_id", "driver_id",
        "vehicle_id", "pickup_zone", "drop_zone",
        "booking_time", "trip_start_time", "trip_end_time",
        "trip_status"
    ]
)

# Vehicles
load_dataframe(
    "raw.vehicles",
    vehicles_df,
    [
        "vehicle_id", "vehicle_type", "capacity",
        "service_zone", "active_flag"
    ]
)

# Drivers
load_dataframe(
    "raw.drivers",
    drivers_df,
    [
        "driver_id", "driver_type", "home_zone", "active_flag"
    ]
)

# Payments
load_dataframe(
    "raw.payments",
    payments_df,
    [
        "payment_id", "trip_id", "payment_time", "amount",
        "payment_status", "payment_method", "transaction_reference"
    ]
)

# GPS
load_dataframe(
    "raw.gps_events",
    gps_df,
    [
        "event_id", "trip_id", "vehicle_id", "event_time",
        "latitude", "longitude", "speed_kmph", "heading", "device_id"
    ]
)

# Incidents
load_dataframe(
    "raw.service_incidents",
    incidents_df,
    [
        "incident_id", "trip_id", "incident_time",
        "incident_type", "severity", "resolution_status"
    ]
)

# Stream events - JSON payload conversion
stream_df["payload"] = stream_df["payload"].astype(str)

temp_name = "temp_stream_events"
con.register(temp_name, stream_df)

con.execute(f"""
    INSERT INTO raw.stream_events (
        event_id, event_type, event_time, publish_time,
        schema_version, payload, batch_id
    )
    SELECT
        event_id,
        event_type,
        event_time,
        publish_time,
        schema_version,
        CAST(payload AS JSON),
        '{BATCH_ID}'
    FROM {temp_name}
""")

con.unregister(temp_name)

# ==============================================
# 11. WAREHOUSE RECORD VERIFICATION
# ==============================================

print("\n" + "=" * 65)
print("RAW WAREHOUSE LOAD VERIFICATION")
print("=" * 65)

raw_tables = [
    "trips",
    "gps_events",
    "payments",
    "vehicles",
    "drivers",
    "service_incidents",
    "stream_events"
]

total_records = 0

for table in raw_tables:

    count = con.execute(
        f"SELECT COUNT(*) FROM raw.{table}"
    ).fetchone()[0]

    total_records += count

    print(f"raw.{table}: {count:,} records")

print("-" * 65)
print(f"TOTAL RAW RECORDS: {total_records:,}")

con.close()

print("\nCITYPULSE RAW WAREHOUSE LOAD COMPLETED SUCCESSFULLY!")
print("Batch ID:", BATCH_ID)
print("Database:", DB_PATH)
