import os
import sqlite3
from datetime import datetime, timezone


# ============================================================
# AIRGUARD AI DATABASE
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

DATA_DIR = os.path.join(
    BASE_DIR,
    "data"
)

DATABASE_PATH = os.path.join(
    DATA_DIR,
    "airguard.db"
)


# ============================================================
# DATABASE CONNECTION
# ============================================================

def get_connection():
    os.makedirs(
        DATA_DIR,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 30000"
    )

    return connection


# ============================================================
# CURRENT TIMESTAMP
# ============================================================

def current_timestamp():
    return datetime.now(
        timezone.utc
    ).isoformat()


# ============================================================
# INITIALIZE DATABASE
# ============================================================

def initialize_database():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # ----------------------------------------------------
        # SENSOR READINGS
        # ----------------------------------------------------

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sensor_readings (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                timestamp TEXT NOT NULL,

                location TEXT,

                latitude REAL,

                longitude REAL,

                pm25 REAL,

                pm10 REAL,

                co REAL,

                co2 REAL,

                no2 REAL,

                o3 REAL,

                so2 REAL,

                temperature REAL,

                humidity REAL,

                exposure_score REAL,

                exposure_status TEXT,

                data_source TEXT DEFAULT 'software',

                source_type TEXT DEFAULT 'software',

                device_id TEXT,

                hardware_connected INTEGER DEFAULT 0,

                location_accuracy REAL,

                data_reliability REAL,

                reliability_status TEXT

            )
            """
        )

        # ----------------------------------------------------
        # POLLUTION EVENTS
        # ----------------------------------------------------

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS pollution_events (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                timestamp TEXT NOT NULL,

                event_type TEXT,

                severity TEXT,

                description TEXT,

                exposure_score REAL,

                pm25 REAL,

                pm10 REAL,

                co REAL,

                co2 REAL,

                no2 REAL,

                o3 REAL,

                so2 REAL,

                source_indicator TEXT,

                data_source TEXT DEFAULT 'software',

                device_id TEXT

            )
            """
        )

        # ----------------------------------------------------
        # HARDWARE DEVICES
        # ----------------------------------------------------

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS hardware_devices (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                device_id TEXT UNIQUE NOT NULL,

                device_name TEXT,

                last_seen TEXT,

                latitude REAL,

                longitude REAL,

                status TEXT DEFAULT 'offline',

                firmware_version TEXT,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL

            )
            """
        )

        connection.commit()

    finally:

        connection.close()

    # IMPORTANT:
    # Existing databases are migrated AFTER the tables exist
    # and BEFORE indexes are created.

    migrate_database()

    create_indexes()


# ============================================================
# DATABASE MIGRATION
# ============================================================

def migrate_database():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # ----------------------------------------------------
        # SENSOR READINGS
        # ----------------------------------------------------

        cursor.execute(
            """
            PRAGMA table_info(sensor_readings)
            """
        )

        sensor_columns = {
            row["name"]
            for row in cursor.fetchall()
        }

        sensor_migrations = {

            "timestamp":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN timestamp TEXT",

            "location":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN location TEXT",

            "latitude":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN latitude REAL",

            "longitude":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN longitude REAL",

            "pm25":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN pm25 REAL",

            "pm10":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN pm10 REAL",

            "co":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN co REAL",

            "co2":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN co2 REAL",

            "no2":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN no2 REAL",

            "o3":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN o3 REAL",

            "so2":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN so2 REAL",

            "temperature":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN temperature REAL",

            "humidity":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN humidity REAL",

            "exposure_score":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN exposure_score REAL",

            "exposure_status":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN exposure_status TEXT",

            "data_source":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN data_source TEXT DEFAULT 'software'",

            "source_type":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN source_type TEXT DEFAULT 'software'",

            "device_id":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN device_id TEXT",

            "hardware_connected":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN hardware_connected INTEGER DEFAULT 0",

            "location_accuracy":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN location_accuracy REAL",

            "data_reliability":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN data_reliability REAL",

            "reliability_status":
                "ALTER TABLE sensor_readings "
                "ADD COLUMN reliability_status TEXT",
        }

        for column, statement in sensor_migrations.items():

            if column not in sensor_columns:

                cursor.execute(
                    statement
                )

        # ----------------------------------------------------
        # POLLUTION EVENTS
        # ----------------------------------------------------

        cursor.execute(
            """
            PRAGMA table_info(pollution_events)
            """
        )

        pollution_columns = {
            row["name"]
            for row in cursor.fetchall()
        }

        pollution_migrations = {

            "timestamp":
                "ALTER TABLE pollution_events "
                "ADD COLUMN timestamp TEXT",

            "event_type":
                "ALTER TABLE pollution_events "
                "ADD COLUMN event_type TEXT",

            "severity":
                "ALTER TABLE pollution_events "
                "ADD COLUMN severity TEXT",

            "description":
                "ALTER TABLE pollution_events "
                "ADD COLUMN description TEXT",

            "exposure_score":
                "ALTER TABLE pollution_events "
                "ADD COLUMN exposure_score REAL",

            "pm25":
                "ALTER TABLE pollution_events "
                "ADD COLUMN pm25 REAL",

            "pm10":
                "ALTER TABLE pollution_events "
                "ADD COLUMN pm10 REAL",

            "co":
                "ALTER TABLE pollution_events "
                "ADD COLUMN co REAL",

            "co2":
                "ALTER TABLE pollution_events "
                "ADD COLUMN co2 REAL",

            "no2":
                "ALTER TABLE pollution_events "
                "ADD COLUMN no2 REAL",

            "o3":
                "ALTER TABLE pollution_events "
                "ADD COLUMN o3 REAL",

            "so2":
                "ALTER TABLE pollution_events "
                "ADD COLUMN so2 REAL",

            "source_indicator":
                "ALTER TABLE pollution_events "
                "ADD COLUMN source_indicator TEXT",

            "data_source":
                "ALTER TABLE pollution_events "
                "ADD COLUMN data_source TEXT DEFAULT 'software'",

            "device_id":
                "ALTER TABLE pollution_events "
                "ADD COLUMN device_id TEXT",
        }

        for column, statement in pollution_migrations.items():

            if column not in pollution_columns:

                cursor.execute(
                    statement
                )

        # ----------------------------------------------------
        # HARDWARE DEVICES
        # ----------------------------------------------------

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS hardware_devices (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                device_id TEXT UNIQUE NOT NULL,

                device_name TEXT,

                last_seen TEXT,

                latitude REAL,

                longitude REAL,

                status TEXT DEFAULT 'offline',

                firmware_version TEXT,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL

            )
            """
        )

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


# ============================================================
# CREATE INDEXES
# ============================================================

def create_indexes():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_sensor_timestamp
            ON sensor_readings(timestamp)
            """
        )

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_sensor_location
            ON sensor_readings(latitude, longitude)
            """
        )

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_sensor_source
            ON sensor_readings(source_type)
            """
        )

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_pollution_timestamp
            ON pollution_events(timestamp)
            """
        )

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_hardware_last_seen
            ON hardware_devices(last_seen)
            """
        )

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


# ============================================================
# ENSURE DATABASE SCHEMA
# ============================================================

def ensure_database_ready():

    """
    Makes sure the current database contains all columns
    required by the AirGuard AI application.
    """

    initialize_database()


# ============================================================
# SAVE SENSOR READING
# ============================================================

def save_sensor_reading(reading):

    if not isinstance(
        reading,
        dict
    ):
        raise ValueError(
            "Sensor reading must be a dictionary."
        )

    # --------------------------------------------------------
    # TIMESTAMP
    # --------------------------------------------------------

    timestamp = (
        reading.get("timestamp")
        or current_timestamp()
    )

    # --------------------------------------------------------
    # SOURCE
    # --------------------------------------------------------

    data_source = (
        reading.get("data_source")
        or reading.get("source_type")
        or "software"
    )

    source_type = (
        reading.get("source_type")
        or data_source
        or "software"
    )

    # --------------------------------------------------------
    # HARDWARE STATE
    # --------------------------------------------------------

    hardware_connected = reading.get(
        "hardware_connected"
    )

    if hardware_connected is None:

        hardware_connected = (
            source_type.lower()
            == "hardware"
        )

    hardware_connected = bool(
        hardware_connected
    )

    # --------------------------------------------------------
    # LOCATION
    # --------------------------------------------------------

    location = reading.get(
        "location"
    )

    latitude = reading.get(
        "latitude"
    )

    longitude = reading.get(
        "longitude"
    )

    location_accuracy = reading.get(
        "location_accuracy"
    )

    # --------------------------------------------------------
    # ENVIRONMENTAL DATA
    # --------------------------------------------------------

    pm25 = reading.get("pm25")
    pm10 = reading.get("pm10")

    co = reading.get("co")
    co2 = reading.get("co2")

    no2 = reading.get("no2")
    o3 = reading.get("o3")
    so2 = reading.get("so2")

    temperature = reading.get(
        "temperature"
    )

    humidity = reading.get(
        "humidity"
    )

    # --------------------------------------------------------
    # INTELLIGENCE DATA
    # --------------------------------------------------------

    exposure_score = reading.get(
        "exposure_score"
    )

    exposure_status = reading.get(
        "exposure_status"
    )

    data_reliability = reading.get(
        "data_reliability"
    )

    reliability_status = reading.get(
        "reliability_status"
    )

    device_id = reading.get(
        "device_id"
    )

    # --------------------------------------------------------
    # DATABASE
    # --------------------------------------------------------

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO sensor_readings (

                timestamp,

                location,

                latitude,
                longitude,

                pm25,
                pm10,

                co,
                co2,

                no2,
                o3,
                so2,

                temperature,
                humidity,

                exposure_score,
                exposure_status,

                data_source,
                source_type,

                device_id,
                hardware_connected,

                location_accuracy,

                data_reliability,
                reliability_status

            )

            VALUES (

                ?,

                ?,

                ?,
                ?,

                ?,
                ?,

                ?,
                ?,

                ?,
                ?,
                ?,

                ?,
                ?,

                ?,
                ?,

                ?,
                ?,

                ?,
                ?,

                ?,

                ?,
                ?

            )
            """,
            (

                timestamp,

                location,

                latitude,
                longitude,

                pm25,
                pm10,

                co,
                co2,

                no2,
                o3,
                so2,

                temperature,
                humidity,

                exposure_score,
                exposure_status,

                data_source,
                source_type,

                device_id,
                int(hardware_connected),

                location_accuracy,

                data_reliability,
                reliability_status

            )
        )

        connection.commit()

        reading_id = cursor.lastrowid

        return {
            "id": reading_id,
            "timestamp": timestamp,
            "latitude": latitude,
            "longitude": longitude,
            "location_accuracy": location_accuracy,
            "data_source": data_source,
            "source_type": source_type,
            "hardware_connected": hardware_connected,
        }

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


# ============================================================
# SAVE POLLUTION EVENT
# ============================================================

def save_pollution_event(event):

    if not isinstance(
        event,
        dict
    ):
        raise ValueError(
            "Pollution event must be a dictionary."
        )

    timestamp = (
        event.get("timestamp")
        or current_timestamp()
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO pollution_events (

                timestamp,

                event_type,
                severity,
                description,

                exposure_score,

                pm25,
                pm10,
                co,
                co2,
                no2,
                o3,
                so2,

                source_indicator,

                data_source,
                device_id

            )

            VALUES (

                ?,

                ?,
                ?,
                ?,

                ?,

                ?,
                ?,
                ?,
                ?,
                ?,
                ?,
                ?,

                ?,

                ?,
                ?

            )
            """,
            (

                timestamp,

                event.get("event_type"),

                event.get("severity"),

                event.get("description"),

                event.get("exposure_score"),

                event.get("pm25"),

                event.get("pm10"),

                event.get("co"),

                event.get("co2"),

                event.get("no2"),

                event.get("o3"),

                event.get("so2"),

                event.get(
                    "source_indicator"
                )
                or event.get(
                    "source"
                ),

                event.get(
                    "data_source",
                    "software"
                ),

                event.get("device_id"),

            )
        )

        connection.commit()

        event_id = cursor.lastrowid

        return event_id

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


# ============================================================
# LATEST READING
# ============================================================

def get_latest_reading():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT *
            FROM sensor_readings
            ORDER BY id DESC
            LIMIT 1
            """
        )

        row = cursor.fetchone()

    finally:

        connection.close()

    if row is None:
        return None

    return dict(row)


# ============================================================
# RECENT READINGS
# ============================================================

def get_recent_readings(
    limit=50
):

    try:

        limit = max(
            1,
            min(
                int(limit),
                1000
            )
        )

    except (
        TypeError,
        ValueError
    ):

        limit = 50

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT *
            FROM sensor_readings
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# EXPOSURE HISTORY
# ============================================================

def get_exposure_history(
    limit=100
):

    try:

        limit = max(
            1,
            min(
                int(limit),
                1000
            )
        )

    except (
        TypeError,
        ValueError
    ):

        limit = 100

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT

                id,
                timestamp,
                location,

                latitude,
                longitude,

                exposure_score,
                exposure_status,

                data_source,
                source_type,

                hardware_connected

            FROM sensor_readings

            WHERE exposure_score IS NOT NULL

            ORDER BY id DESC

            LIMIT ?
            """,
            (limit,)
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# EXPOSURE TIMELINE
# ============================================================

def get_exposure_timeline(
    limit=200
):

    try:

        limit = max(
            1,
            min(
                int(limit),
                2000
            )
        )

    except (
        TypeError,
        ValueError
    ):

        limit = 200

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT

                timestamp,

                exposure_score,

                exposure_status

            FROM sensor_readings

            WHERE exposure_score IS NOT NULL

            ORDER BY timestamp ASC

            LIMIT ?
            """,
            (limit,)
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# MONITORING DURATION
# ============================================================

def get_exposure_monitoring_duration():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT

                MIN(timestamp)
                    AS first_timestamp,

                MAX(timestamp)
                    AS last_timestamp,

                COUNT(*)
                    AS reading_count

            FROM sensor_readings
            """
        )

        row = cursor.fetchone()

    finally:

        connection.close()

    if row is None:

        return {
            "first_timestamp": None,
            "last_timestamp": None,
            "reading_count": 0,
            "duration_minutes": 0
        }

    first_timestamp = row[
        "first_timestamp"
    ]

    last_timestamp = row[
        "last_timestamp"
    ]

    duration_minutes = 0

    if first_timestamp and last_timestamp:

        try:

            first = datetime.fromisoformat(
                first_timestamp.replace(
                    "Z",
                    "+00:00"
                )
            )

            last = datetime.fromisoformat(
                last_timestamp.replace(
                    "Z",
                    "+00:00"
                )
            )

            duration_minutes = max(
                0,
                int(
                    (
                        last - first
                    ).total_seconds()
                    / 60
                )
            )

        except (
            ValueError,
            TypeError
        ):

            duration_minutes = 0

    return {

        "first_timestamp":
            first_timestamp,

        "last_timestamp":
            last_timestamp,

        "reading_count":
            row["reading_count"],

        "duration_minutes":
            duration_minutes

    }


# ============================================================
# EXPOSURE CALENDAR
# ============================================================

def get_exposure_calendar():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT

                DATE(timestamp)
                    AS date,

                COUNT(*)
                    AS reading_count,

                AVG(exposure_score)
                    AS average_exposure_score,

                MAX(exposure_score)
                    AS maximum_exposure_score

            FROM sensor_readings

            WHERE exposure_score IS NOT NULL

            GROUP BY DATE(timestamp)

            ORDER BY DATE(timestamp) ASC
            """
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# EXPOSURE ACCUMULATION DATA
# ============================================================

def get_exposure_accumulation_data(
    limit=1000
):

    try:

        limit = max(
            1,
            min(
                int(limit),
                5000
            )
        )

    except (
        TypeError,
        ValueError
    ):

        limit = 1000

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT

                timestamp,

                exposure_score

            FROM sensor_readings

            WHERE exposure_score IS NOT NULL

            ORDER BY timestamp ASC

            LIMIT ?
            """,
            (limit,)
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# POLLUTION EVENT HISTORY
# ============================================================

def get_pollution_event_history(
    limit=100
):

    try:

        limit = max(
            1,
            min(
                int(limit),
                1000
            )
        )

    except (
        TypeError,
        ValueError
    ):

        limit = 100

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT *
            FROM pollution_events
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# READINGS BETWEEN TWO TIMESTAMPS
# ============================================================

def get_readings_between(
    start_time,
    end_time
):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT *
            FROM sensor_readings

            WHERE timestamp >= ?
              AND timestamp <= ?

            ORDER BY timestamp ASC
            """,
            (
                start_time,
                end_time
            )
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# READINGS FOR DATE
# ============================================================

def get_readings_for_date(
    date_string
):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT *
            FROM sensor_readings

            WHERE DATE(timestamp) = ?

            ORDER BY timestamp ASC
            """,
            (date_string,)
        )

        rows = cursor.fetchall()

    finally:

        connection.close()

    return [
        dict(row)
        for row in rows
    ]


# ============================================================
# AVERAGE READINGS
# ============================================================

def get_average_readings(
    limit=100
):

    try:

        limit = max(
            1,
            min(
                int(limit),
                1000
            )
        )

    except (
        TypeError,
        ValueError
    ):

        limit = 100

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT

                COUNT(*) AS reading_count,

                AVG(pm25) AS pm25,

                AVG(pm10) AS pm10,

                AVG(co) AS co,

                AVG(co2) AS co2,

                AVG(no2) AS no2,

                AVG(o3) AS o3,

                AVG(so2) AS so2,

                AVG(temperature)
                    AS temperature,

                AVG(humidity)
                    AS humidity,

                AVG(exposure_score)
                    AS exposure_score

            FROM (

                SELECT *

                FROM sensor_readings

                ORDER BY id DESC

                LIMIT ?

            )
            """,
            (limit,)
        )

        row = cursor.fetchone()

    finally:

        connection.close()

    if row is None:

        return {
            "reading_count": 0
        }

    return dict(row)


# ============================================================
# PREVIOUS READING
# ============================================================

def get_previous_reading():

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT *
            FROM sensor_readings

            ORDER BY id DESC

            LIMIT 1 OFFSET 1
            """
        )

        row = cursor.fetchone()

    finally:

        connection.close()

    if row is None:
        return None

    return dict(row)


# ============================================================
# HARDWARE STATUS
# ============================================================

def get_hardware_status(
    device_id=None
):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        if device_id:

            cursor.execute(
                """
                SELECT *
                FROM hardware_devices

                WHERE device_id = ?

                LIMIT 1
                """,
                (device_id,)
            )

        else:

            cursor.execute(
                """
                SELECT *
                FROM hardware_devices

                ORDER BY last_seen DESC

                LIMIT 1
                """
            )

        row = cursor.fetchone()

    finally:

        connection.close()

    if row is None:

        return {

            "connected": False,

            "status": "offline",

            "device_id": None,

            "last_seen": None

        }

    result = dict(row)

    result["connected"] = (
        str(
            result.get(
                "status",
                ""
            )
        ).lower()
        == "online"
    )

    return result


# ============================================================
# SYSTEM STATUS
# ============================================================

def get_system_status():

    latest = get_latest_reading()

    hardware = get_hardware_status()

    if latest is None:

        return {

            "software_data_available": False,

            "hardware_connected":
                hardware.get(
                    "connected",
                    False
                ),

            "last_data_timestamp": None,

            "data_source": None,

            "source_type": None

        }

    return {

        "software_data_available": True,

        "hardware_connected":
            hardware.get(
                "connected",
                False
            ),

        "last_data_timestamp":
            latest.get(
                "timestamp"
            ),

        "data_source":
            latest.get(
                "data_source"
            ),

        "source_type":
            latest.get(
                "source_type"
            )

    }


# ============================================================
# HARDWARE HEARTBEAT
# ============================================================

def save_hardware_heartbeat(
    device_id,
    device_name=None,
    latitude=None,
    longitude=None,
    firmware_version=None
):

    if not device_id:

        raise ValueError(
            "device_id is required."
        )

    now = current_timestamp()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO hardware_devices (

                device_id,

                device_name,

                last_seen,

                latitude,
                longitude,

                status,

                firmware_version,

                created_at,
                updated_at

            )

            VALUES (

                ?,
                ?,
                ?,

                ?,
                ?,

                'online',

                ?,

                ?,
                ?

            )

            ON CONFLICT(device_id)

            DO UPDATE SET

                device_name =
                    excluded.device_name,

                last_seen =
                    excluded.last_seen,

                latitude =
                    excluded.latitude,

                longitude =
                    excluded.longitude,

                status =
                    'online',

                firmware_version =
                    excluded.firmware_version,

                updated_at =
                    excluded.updated_at
            """,
            (

                device_id,

                device_name,

                now,

                latitude,

                longitude,

                firmware_version,

                now,

                now

            )
        )

        connection.commit()

        return True

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


# ============================================================
# MARK HARDWARE OFFLINE
# ============================================================

def mark_hardware_offline(
    device_id
):

    if not device_id:
        return False

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE hardware_devices

            SET

                status = 'offline',

                updated_at = ?

            WHERE device_id = ?
            """,
            (
                current_timestamp(),
                device_id
            )
        )

        connection.commit()

        return (
            cursor.rowcount > 0
        )

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


# ============================================================
# START DATABASE
# ============================================================

initialize_database()