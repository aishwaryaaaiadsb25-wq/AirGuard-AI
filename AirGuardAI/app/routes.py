# ============================================================
# AIRGUARD AI
# app/routes.py
#
# MASTER BACKEND API
#
# Existing frontend endpoints are preserved.
# New intelligence functions from logic.py are integrated here.
#
# REAL API / REAL HARDWARE
#        ↓
# Flask Backend
#        ↓
# SQLite Database
#        ↓
# AirGuard Intelligence Engine
#        ↓
# Environment / Exposure / Pollution / Prediction /
# Travel / Route / Indoor / History / Decisions
# ============================================================

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List

from flask import (
    Blueprint,
    jsonify,
    render_template,
    request,
)

from app.logic import (
    calculate_exposure_score,
    get_exposure_status,
    calculate_data_reliability,
    calculate_exposure_accumulation,
    calculate_exposure_fingerprint,
    detect_exposure_anomaly,
    detect_likely_pollution_source,
    calculate_sensor_health,
    calculate_pollutant_contributions,
    calculate_exposure_forecast,
    calculate_better_time_window,
    simulate_exposure,
    calculate_health_relevance,
    generate_decision_summary,
    calculate_exposure_trend,
    calculate_journey_exposure,
    compare_locations,
    compare_routes,
    find_safe_travel_time,
    analyze_traffic_pollution,
    generate_travel_recommendation,
    calculate_indoor_intelligence,
    compare_rooms,
    run_airguard_intelligence,
)

from app.database import (
    initialize_database,
    save_sensor_reading,
    save_pollution_event,
)


# ============================================================
# BLUEPRINT
# ============================================================

api = Blueprint(
    "api",
    __name__,
)


# ============================================================
# DATABASE LOCATION
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

DATABASE_PATH = os.path.join(
    BASE_DIR,
    "data",
    "airguard.db",
)


# ============================================================
# INITIALIZE DATABASE
# ============================================================

initialize_database()


# ============================================================
# COMMON HELPERS
# ============================================================

def now_iso() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


def safe_float(
    value: Any,
    default: float = 0.0,
) -> float:

    try:

        if value is None:
            return float(default)

        if isinstance(value, bool):
            return float(default)

        value = float(value)

        if value != value:
            return float(default)

        return value

    except (
        TypeError,
        ValueError,
    ):
        return float(default)


def optional_float(
    value: Any,
):
    try:

        if value is None:
            return None

        if isinstance(value, bool):
            return None

        result = float(value)

        if result != result:
            return None

        return result

    except (
        TypeError,
        ValueError,
    ):
        return None


def json_value(
    value: Any,
    default: Any = None,
):
    return (
        default
        if value is None
        else value
    )


def get_json_body() -> Dict[str, Any]:

    data = request.get_json(
        silent=True
    )

    if isinstance(data, dict):
        return data

    return {}


def get_db():
    os.makedirs(
        os.path.dirname(
            DATABASE_PATH
        ),
        exist_ok=True,
    )

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30,
    )

    connection.row_factory = (
        sqlite3.Row
    )

    connection.execute(
        "PRAGMA busy_timeout = 30000"
    )

    return connection


def rows_to_dict(
    rows,
) -> List[Dict[str, Any]]:

    return [
        dict(row)
        for row in rows
    ]


def read_history(
    limit: int = 200,
) -> List[Dict[str, Any]]:

    limit = max(
        1,
        min(
            int(
                safe_float(
                    limit,
                    200,
                )
            ),
            5000,
        ),
    )

    connection = get_db()

    try:

        cursor = connection.execute(
            """
            SELECT *
            FROM sensor_readings
            ORDER BY id ASC
            LIMIT ?
            """,
            (limit,),
        )

        return rows_to_dict(
            cursor.fetchall()
        )

    finally:
        connection.close()


def read_latest() -> Dict[str, Any] | None:

    connection = get_db()

    try:

        cursor = connection.execute(
            """
            SELECT *
            FROM sensor_readings
            ORDER BY id DESC
            LIMIT 1
            """
        )

        row = cursor.fetchone()

        return (
            dict(row)
            if row
            else None
        )

    finally:
        connection.close()


def read_events(
    limit: int = 100,
) -> List[Dict[str, Any]]:

    limit = max(
        1,
        min(
            int(
                safe_float(
                    limit,
                    100,
                )
            ),
            1000,
        ),
    )

    connection = get_db()

    try:

        cursor = connection.execute(
            """
            SELECT *
            FROM pollution_events
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )

        return rows_to_dict(
            cursor.fetchall()
        )

    finally:
        connection.close()


def register_hardware_device(
    device_id: str,
    device_name: str = "AirGuard Hardware",
    latitude=None,
    longitude=None,
    firmware_version=None,
):

    connection = get_db()

    try:

        timestamp = now_iso()

        connection.execute(
            """
            INSERT INTO hardware_devices
            (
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
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(device_id)
            DO UPDATE SET
                device_name = excluded.device_name,
                last_seen = excluded.last_seen,
                latitude = excluded.latitude,
                longitude = excluded.longitude,
                status = excluded.status,
                firmware_version = excluded.firmware_version,
                updated_at = excluded.updated_at
            """,
            (
                device_id,
                device_name,
                timestamp,
                optional_float(latitude),
                optional_float(longitude),
                "ONLINE",
                firmware_version,
                timestamp,
                timestamp,
            ),
        )

        connection.commit()

    finally:
        connection.close()


def hardware_devices():

    connection = get_db()

    try:

        cursor = connection.execute(
            """
            SELECT *
            FROM hardware_devices
            ORDER BY updated_at DESC
            """
        )

        return rows_to_dict(
            cursor.fetchall()
        )

    finally:
        connection.close()


# ============================================================
# ROOT PAGE
# ============================================================

@api.get("/")
def index():

    return render_template(
        "index.html"
    )


# ============================================================
# HEALTH
# ============================================================

@api.get("/api/health")
def health():

    return jsonify(
        {
            "success": True,
            "status": "online",
            "service": "AirGuard AI",
            "timestamp": now_iso(),
        }
    )


# ============================================================
# SENSOR DATA
# ============================================================

@api.post("/api/sensor-data")
def sensor_data():

    try:

        data = get_json_body()

        if not data:

            return jsonify(
                {
                    "success": False,
                    "error": "JSON body is required.",
                }
            ), 400

        timestamp = (
            data.get("timestamp")
            or now_iso()
        )

        reading = {
            "timestamp": timestamp,

            "location": data.get(
                "location",
                "Unknown",
            ),

            "latitude": optional_float(
                data.get("latitude")
            ),

            "longitude": optional_float(
                data.get("longitude")
            ),

            "pm25": optional_float(
                data.get("pm25")
            ),

            "pm10": optional_float(
                data.get("pm10")
            ),

            "co": optional_float(
                data.get("co")
            ),

            "co2": optional_float(
                data.get("co2")
            ),

            "no2": optional_float(
                data.get("no2")
            ),

            "o3": optional_float(
                data.get("o3")
            ),

            "so2": optional_float(
                data.get("so2")
            ),

            "temperature": optional_float(
                data.get("temperature")
            ),

            "humidity": optional_float(
                data.get("humidity")
            ),

            "data_source": data.get(
                "data_source",
                "software",
            ),

            "source_type": data.get(
                "source_type",
                data.get(
                    "data_source",
                    "software",
                ),
            ),

            "device_id": data.get(
                "device_id"
            ),

            "hardware_connected": bool(
                data.get(
                    "hardware_connected",
                    False,
                )
            ),

            "location_accuracy": optional_float(
                data.get(
                    "location_accuracy"
                )
            ),
        }

        # ----------------------------------------------------
        # REAL ENVIRONMENT INTELLIGENCE
        # ----------------------------------------------------

        exposure_score = (
            calculate_exposure_score(
                reading
            )
        )

        exposure_status = (
            get_exposure_status(
                exposure_score
            )
        )

        reliability = (
            calculate_data_reliability(
                reading
            )
        )

        reading[
            "exposure_score"
        ] = exposure_score

        reading[
            "exposure_status"
        ] = exposure_status

        reading[
            "data_reliability"
        ] = reliability[
            "reliability_score"
        ]

        reading[
            "reliability_status"
        ] = reliability[
            "reliability_status"
        ]

        # ----------------------------------------------------
        # SAVE REAL READING
        # ----------------------------------------------------

        saved = save_sensor_reading(
            reading
        )

        # ----------------------------------------------------
        # HARDWARE HEARTBEAT
        # ----------------------------------------------------

        device_id = reading.get(
            "device_id"
        )

        if (
            device_id
            and reading.get(
                "hardware_connected"
            )
        ):

            register_hardware_device(
                device_id=device_id,
                latitude=reading.get(
                    "latitude"
                ),
                longitude=reading.get(
                    "longitude"
                ),
            )

        # ----------------------------------------------------
        # POLLUTION EVENT DETECTION
        # ----------------------------------------------------

        history = read_history(
            200
        )

        anomaly = (
            detect_exposure_anomaly(
                reading,
                history[:-1]
                if history
                else [],
            )
        )

        source = (
            detect_likely_pollution_source(
                reading
            )
        )

        if (
            anomaly.get(
                "is_anomaly",
                False,
            )
            or exposure_score >= 75
        ):

            event_type = (
                "EXPOSURE_ANOMALY"
                if anomaly.get(
                    "is_anomaly",
                    False,
                )
                else "HIGH_EXPOSURE"
            )

            save_pollution_event(
                {
                    "timestamp": timestamp,
                    "event_type": event_type,
                    "severity": anomaly.get(
                        "severity",
                        "HIGH",
                    ),
                    "description": anomaly.get(
                        "message",
                        "High environmental exposure detected.",
                    ),
                    "exposure_score": exposure_score,
                    "pm25": reading.get(
                        "pm25"
                    ),
                    "pm10": reading.get(
                        "pm10"
                    ),
                    "co": reading.get(
                        "co"
                    ),
                    "co2": reading.get(
                        "co2"
                    ),
                    "no2": reading.get(
                        "no2"
                    ),
                    "o3": reading.get(
                        "o3"
                    ),
                    "so2": reading.get(
                        "so2"
                    ),
                    "source_indicator": source.get(
                        "likely_source"
                    ),
                    "data_source": reading.get(
                        "data_source"
                    ),
                    "device_id": reading.get(
                        "device_id"
                    ),
                }
            )

        return jsonify(
            {
                "success": True,
                "message": "Sensor reading stored successfully.",
                "reading": saved
                if isinstance(
                    saved,
                    dict,
                )
                else reading,
                "intelligence": {
                    "exposure_score": exposure_score,
                    "exposure_status": exposure_status,
                    "reliability": reliability,
                    "sensor_health": calculate_sensor_health(
                        reading
                    ),
                    "pollution_source": source,
                    "anomaly": anomaly,
                    "pollutant_contributions": (
                        calculate_pollutant_contributions(
                            reading
                        )
                    ),
                    "health_relevance": (
                        calculate_health_relevance(
                            reading
                        )
                    ),
                },
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# LATEST READING
# ============================================================

@api.get("/api/latest-reading")
def latest_reading():

    try:

        reading = read_latest()

        if not reading:

            return jsonify(
                {
                    "success": False,
                    "message": "No sensor readings available.",
                }
            )

        calculated_score = calculate_exposure_score(reading)
        stored_score = optional_float(reading.get("exposure_score"))

        # Older rows may contain NULL or a stale 0 despite non-zero
        # pollutant measurements. Recalculate those rows for display.
        if stored_score is None or (
            stored_score == 0 and calculated_score > 0
        ):
            score = calculated_score
        else:
            score = stored_score

        reading["exposure_score"] = round(score, 2)
        reading["exposure_status"] = get_exposure_status(score)

        return jsonify(
            {
                "success": True,
                "reading": reading,
                "data": reading,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# EXPOSURE HISTORY
# ============================================================

@api.get("/api/exposure-history")
def exposure_history():

    try:

        history = read_history(
            request.args.get(
                "limit",
                200,
            )
        )

        for item in history:

            calculated_score = calculate_exposure_score(item)
            stored_score = optional_float(item.get("exposure_score"))

            if stored_score is None or (
                stored_score == 0 and calculated_score > 0
            ):
                item["exposure_score"] = calculated_score
            else:
                item["exposure_score"] = stored_score

            item[
                "exposure_status"
            ] = get_exposure_status(
                item[
                    "exposure_score"
                ]
            )

        return jsonify(
            {
                "success": True,
                "history": history,
                "data": history,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# EXPOSURE TIMELINE
# ============================================================

@api.get("/api/exposure-timeline")
def exposure_timeline():

    try:

        history = read_history(
            request.args.get(
                "limit",
                500,
            )
        )

        timeline = []

        for item in history:

            score = safe_float(
                item.get(
                    "exposure_score"
                )
            )

            if score == 0:

                score = calculate_exposure_score(
                    item
                )

            timeline.append(
                {
                    "id": item.get(
                        "id"
                    ),
                    "timestamp": item.get(
                        "timestamp"
                    ),
                    "location": item.get(
                        "location"
                    ),
                    "latitude": item.get(
                        "latitude"
                    ),
                    "longitude": item.get(
                        "longitude"
                    ),
                    "exposure_score": round(
                        score,
                        2,
                    ),
                    "exposure_status": (
                        get_exposure_status(
                            score
                        )
                    ),
                }
            )

        return jsonify(
            {
                "success": True,
                "timeline": timeline,
                "data": timeline,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# MONITORING DURATION
# ============================================================

@api.get("/api/exposure-monitoring-duration")
def exposure_monitoring_duration():

    try:

        history = read_history(
            5000
        )

        if not history:

            return jsonify(
                {
                    "success": True,
                    "duration_minutes": 0,
                    "duration_hours": 0,
                    "reading_count": 0,
                }
            )

        timestamps = []

        for item in history:

            timestamp = item.get(
                "timestamp"
            )

            if not timestamp:
                continue

            try:

                dt = datetime.fromisoformat(
                    str(timestamp).replace("Z", "+00:00")
                )

                # Normalize legacy naive timestamps and ISO timestamps with
                # offsets to UTC before comparing them.
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                else:
                    dt = dt.astimezone(timezone.utc)

                timestamps.append(dt)

            except Exception:
                continue

        if len(timestamps) < 2:

            return jsonify(
                {
                    "success": True,
                    "duration_minutes": None,
                    "duration_hours": None,
                    "reading_count": len(timestamps),
                    "message": "At least two timestamped readings are needed to calculate elapsed monitoring time.",
                }
            )

        timestamps.sort()

        seconds = (
            timestamps[-1]
            - timestamps[0]
        ).total_seconds()

        minutes = max(
            0,
            seconds / 60,
        )

        return jsonify(
            {
                "success": True,
                "duration_minutes": round(
                    minutes,
                    2,
                ),
                "duration_hours": round(
                    minutes / 60,
                    2,
                ),
                "reading_count": len(
                    timestamps
                ),
                "start": timestamps[
                    0
                ].isoformat(),
                "end": timestamps[
                    -1
                ].isoformat(),
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# EXPOSURE CALENDAR
# ============================================================

@api.get("/api/exposure-calendar")
def exposure_calendar():

    try:

        history = read_history(
            5000
        )

        calendar_data = {}

        for item in history:

            timestamp = item.get(
                "timestamp"
            )

            if not timestamp:
                continue

            try:

                dt = datetime.fromisoformat(
                    str(timestamp).replace(
                        "Z",
                        "+00:00",
                    )
                )

            except Exception:
                continue

            date_key = (
                dt.date().isoformat()
            )

            score = safe_float(
                item.get(
                    "exposure_score"
                )
            )

            if score == 0:
                score = calculate_exposure_score(
                    item
                )

            calendar_data.setdefault(
                date_key,
                [],
            ).append(
                score
            )

        result = []

        for date_key, values in sorted(
            calendar_data.items()
        ):

            average = mean_safe(
                values
            )

            result.append(
                {
                    "date": date_key,
                    "average_exposure": round(
                        average,
                        2,
                    ),
                    "peak_exposure": round(
                        max(values),
                        2,
                    ),
                    "reading_count": len(
                        values
                    ),
                    "status": get_exposure_status(
                        average
                    ),
                    "active": True,
                }
            )

        return jsonify(
            {
                "success": True,
                "calendar": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


def mean_safe(
    values: List[float],
) -> float:

    if not values:
        return 0.0

    return sum(
        values
    ) / len(values)


# ============================================================
# EXPOSURE ACCUMULATION
# ============================================================

@api.get("/api/exposure-accumulation")
def exposure_accumulation():

    try:

        history = read_history(
            5000
        )

        result = (
            calculate_exposure_accumulation(
                history
            )
        )

        return jsonify(
            {
                "success": True,
                "accumulation": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# EXPOSURE FINGERPRINT
# ============================================================

@api.get("/api/exposure-fingerprint")
def exposure_fingerprint():

    try:

        history = read_history(
            5000
        )

        result = (
            calculate_exposure_fingerprint(
                history
            )
        )

        return jsonify(
            {
                "success": True,
                "fingerprint": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# EXPOSURE TREND
# ============================================================

@api.get("/api/exposure-trend")
def exposure_trend():

    try:

        history = read_history(
            5000
        )

        result = (
            calculate_exposure_trend(
                history
            )
        )

        return jsonify(
            {
                "success": True,
                "trend": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# ANOMALY
# ============================================================

@api.get("/api/exposure-anomaly")
def exposure_anomaly():

    try:

        current = read_latest()

        if not current:

            return jsonify(
                {
                    "success": True,
                    "anomaly": {
                        "is_anomaly": False,
                        "status": "NO DATA",
                        "message": (
                            "No current reading available."
                        ),
                    },
                }
            )

        history = read_history(
            500
        )

        result = (
            detect_exposure_anomaly(
                current,
                history[:-1]
                if history
                else [],
            )
        )

        return jsonify(
            {
                "success": True,
                "anomaly": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# POLLUTION SOURCE
# ============================================================

@api.get("/api/pollution-source")
def pollution_source():

    try:

        current = read_latest()

        if not current:

            return jsonify(
                {
                    "success": True,
                    "source": {
                        "likely_source": (
                            "Insufficient data"
                        ),
                        "confidence": 0,
                    },
                }
            )

        result = (
            detect_likely_pollution_source(
                current
            )
        )

        return jsonify(
            {
                "success": True,
                "source": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# POLLUTANT CONTRIBUTIONS
# ============================================================

@api.get("/api/pollutant-contributions")
def pollutant_contributions():

    try:

        current = read_latest()

        if not current:

            return jsonify(
                {
                    "success": True,
                    "contributions": {},
                    "data": {},
                }
            )

        result = (
            calculate_pollutant_contributions(
                current
            )
        )

        return jsonify(
            {
                "success": True,
                "contributions": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# SENSOR HEALTH
# ============================================================

@api.get("/api/sensor-health")
def sensor_health():

    try:

        current = read_latest()

        if not current:

            result = {
                "health_score": 0,
                "score": 0,
                "status": "NO DATA",
                "reliability": 0,
                "reliability_score": 0,
                "data_reliability": 0,
                "issues": [
                    "No sensor readings available."
                ],
            }

            return jsonify(
                {
                    "success": True,
                    **result,
                    "sensor_health": result,
                    "reliability": result,
                    "data_reliability": result,
                }
            )

        result = calculate_sensor_health(
            current
        )

        return jsonify(
            {
                "success": True,
                **result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# FORECAST
# ============================================================

@api.get("/api/exposure-forecast")
def exposure_forecast():

    try:

        horizon = int(
            safe_float(
                request.args.get(
                    "horizon",
                    6,
                ),
                6,
            )
        )

        history = read_history(
            500
        )

        result = (
            calculate_exposure_forecast(
                history,
                horizon,
            )
        )

        return jsonify(
            {
                "success": True,
                "forecast": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# BETTER TIME
# ============================================================

@api.get("/api/better-time-window")
def better_time_window():

    try:

        history = read_history(
            5000
        )

        result = (
            calculate_better_time_window(
                history
            )
        )

        return jsonify(
            {
                "success": True,
                "better_window": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# WHAT-IF SIMULATION
# ============================================================

@api.route(
    "/api/what-if",
    methods=["GET", "POST"],
)
def what_if():

    try:

        current = read_latest()

        if not current:

            return jsonify(
                {
                    "success": False,
                    "error": "No current environmental reading available.",
                }
            ), 400

        if request.method == "POST":
            data = get_json_body()
        else:
            data = request.args.to_dict()

        duration = safe_float(
            data.get(
                "duration_minutes",
                30,
            ),
            30,
        )

        multiplier = safe_float(
            data.get(
                "exposure_multiplier",
                1.0,
            ),
            1.0,
        )

        result = simulate_exposure(
            current,
            duration,
            multiplier,
        )

        return jsonify(
            {
                "success": True,
                "simulation": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# HEALTH RELEVANCE
# ============================================================

@api.get("/api/health-relevance")
def health_relevance():

    try:

        current = read_latest()

        if not current:

            return jsonify(
                {
                    "success": True,
                    "health_relevance": {
                        "level": "UNKNOWN",
                        "message": (
                            "No current environmental reading."
                        ),
                    },
                }
            )

        result = calculate_health_relevance(
            current
        )

        return jsonify(
            {
                "success": True,
                "health_relevance": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# DECISION SUMMARY
# ============================================================

@api.get("/api/decision-summary")
def decision_summary():

    try:

        current = read_latest()

        if not current:

            return jsonify(
                {
                    "success": False,
                    "error": "No current environmental reading.",
                }
            ), 400

        history = read_history(
            500
        )

        reliability = (
            calculate_data_reliability(
                current
            )
        )

        anomaly = (
            detect_exposure_anomaly(
                current,
                history[:-1]
                if history
                else [],
            )
        )

        source = (
            detect_likely_pollution_source(
                current
            )
        )

        forecast = (
            calculate_exposure_forecast(
                history,
                6,
            )
        )

        better_window = (
            calculate_better_time_window(
                history
            )
        )

        result = generate_decision_summary(
            current=current,
            reliability=reliability,
            anomaly=anomaly,
            source=source,
            forecast=forecast,
            better_window=better_window,
        )

        return jsonify(
            {
                "success": True,
                "decision": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# COMPLETE AIRGUARD INTELLIGENCE
# ============================================================

@api.get("/api/intelligence")
def complete_intelligence():

    try:

        current = read_latest()

        if not current:

            return jsonify(
                {
                    "success": False,
                    "error": (
                        "No current environmental reading available."
                    ),
                }
            ), 400

        history = read_history(
            500
        )

        result = run_airguard_intelligence(
            current=current,
            history=history[:-1]
            if history
            else [],
        )

        return jsonify(
            result
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# LOCATION COMPARISON
# ============================================================

@api.post("/api/location-comparison")
def location_comparison():

    try:

        data = get_json_body()

        locations = data.get(
            "locations",
            [],
        )

        if not isinstance(
            locations,
            list,
        ):

            return jsonify(
                {
                    "success": False,
                    "error": (
                        "locations must be a list."
                    ),
                }
            ), 400

        result = compare_locations(
            locations
        )

        return jsonify(
            {
                "success": True,
                **result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# SAFE LOCATION
# ============================================================

@api.post("/api/safe-location")
def safe_location():

    try:

        data = get_json_body()

        locations = data.get(
            "locations",
            [],
        )

        if not locations:

            return jsonify(
                {
                    "success": False,
                    "error": (
                        "At least one location is required."
                    ),
                }
            ), 400

        result = compare_locations(
            locations
        )

        return jsonify(
            {
                "success": True,
                "safe_location": result.get(
                    "recommended_location"
                ),
                "locations": result.get(
                    "locations",
                    [],
                ),
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# ROUTE COMPARISON
# ============================================================

@api.post("/api/route-comparison")
def route_comparison():

    try:

        data = get_json_body()

        routes = data.get(
            "routes",
            [],
        )

        if not isinstance(
            routes,
            list,
        ):

            return jsonify(
                {
                    "success": False,
                    "error": (
                        "routes must be a list."
                    ),
                }
            ), 400

        result = compare_routes(
            routes
        )

        return jsonify(
            {
                "success": True,
                **result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# SAFE TRAVEL TIME
# ============================================================

@api.post("/api/safe-travel-time")
def safe_travel_time():

    try:

        data = get_json_body()

        options = data.get(
            "time_options",
            data.get(
                "times",
                [],
            ),
        )

        if not isinstance(
            options,
            list,
        ):

            return jsonify(
                {
                    "success": False,
                    "error": (
                        "time_options must be a list."
                    ),
                }
            ), 400

        result = find_safe_travel_time(
            options
        )

        return jsonify(
            {
                "success": True,
                **result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# TRAVEL PLANNER
# ============================================================

@api.post("/api/travel-planner")
def travel_planner():

    try:

        data = get_json_body()

        current = data.get(
            "current"
        )

        if not isinstance(
            current,
            dict,
        ):

            current = (
                read_latest()
                or {}
            )

        routes = data.get(
            "routes",
            [],
        )

        time_options = data.get(
            "time_options",
            [],
        )

        destination = data.get(
            "destination"
        )

        result = (
            generate_travel_recommendation(
                current=current,
                routes=routes,
                time_options=time_options,
                destination=destination,
            )
        )

        return jsonify(
            {
                "success": True,
                "travel": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# TRAFFIC + POLLUTION
# ============================================================

@api.post("/api/traffic-pollution")
def traffic_pollution():

    try:

        data = get_json_body()

        readings = data.get(
            "readings",
            [],
        )

        result = (
            analyze_traffic_pollution(
                readings
            )
        )

        return jsonify(
            {
                "success": True,
                "analysis": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# JOURNEY EXPOSURE
# ============================================================

@api.post("/api/journey-exposure")
def journey_exposure():

    try:

        data = get_json_body()

        journey = data.get(
            "journey",
            data.get(
                "segments",
                [],
            ),
        )

        result = calculate_journey_exposure(
            journey
        )

        return jsonify(
            {
                "success": True,
                "journey": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# INDOOR INTELLIGENCE
# ============================================================

@api.get("/api/indoor-intelligence")
def indoor_intelligence():

    try:

        current = read_latest()

        if not current:

            return jsonify(
                {
                    "success": False,
                    "error": (
                        "No current indoor/environmental reading."
                    ),
                }
            ), 400

        result = (
            calculate_indoor_intelligence(
                current
            )
        )

        return jsonify(
            {
                "success": True,
                "indoor": result,
                "data": result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# ROOM COMPARISON
# ============================================================

@api.post("/api/room-comparison")
def room_comparison():

    try:

        data = get_json_body()

        rooms = data.get(
            "rooms",
            [],
        )

        result = compare_rooms(
            rooms
        )

        return jsonify(
            {
                "success": True,
                **result,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# POLLUTION EVENT HISTORY
# ============================================================

@api.get("/api/pollution-event-history")
def pollution_event_history():

    try:

        events = read_events(
            request.args.get(
                "limit",
                100,
            )
        )

        return jsonify(
            {
                "success": True,
                "events": events,
                "history": events,
                "data": events,
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# HARDWARE HEARTBEAT
# ============================================================

@api.post("/api/hardware/heartbeat")
def hardware_heartbeat():

    try:

        data = get_json_body()

        device_id = data.get(
            "device_id"
        )

        if not device_id:

            return jsonify(
                {
                    "success": False,
                    "error": (
                        "device_id is required."
                    ),
                }
            ), 400

        register_hardware_device(
            device_id=device_id,
            device_name=data.get(
                "device_name",
                "AirGuard Hardware",
            ),
            latitude=data.get(
                "latitude"
            ),
            longitude=data.get(
                "longitude"
            ),
            firmware_version=data.get(
                "firmware_version"
            ),
        )

        return jsonify(
            {
                "success": True,
                "device_id": device_id,
                "status": "ONLINE",
                "last_seen": now_iso(),
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# HARDWARE DEVICES
# ============================================================

@api.get("/api/hardware/devices")
def hardware_devices_api():

    try:

        devices = hardware_devices()

        return jsonify(
            {
                "success": True,
                "devices": devices,
                "count": len(
                    devices
                ),
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# HARDWARE STATUS
# ============================================================

@api.get("/api/hardware/status")
def hardware_status():

    try:

        devices = hardware_devices()

        now = datetime.now(
            timezone.utc
        )

        result = []

        for device in devices:

            last_seen = device.get(
                "last_seen"
            )

            online = False

            if last_seen:

                try:

                    dt = datetime.fromisoformat(
                        str(
                            last_seen
                        ).replace(
                            "Z",
                            "+00:00",
                        )
                    )

                    seconds = (
                        now - dt
                    ).total_seconds()

                    online = (
                        seconds <= 120
                    )

                except Exception:
                    online = False

            result.append(
                {
                    **device,
                    "online": online,
                    "status": (
                        "ONLINE"
                        if online
                        else "OFFLINE"
                    ),
                }
            )

        return jsonify(
            {
                "success": True,
                "devices": result,
                "hardware_connected": any(
                    item["online"]
                    for item in result
                ),
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500


# ============================================================
# COMPLETE ENVIRONMENT ANALYSIS
# ============================================================

@api.get("/api/environment-analysis")
def environment_analysis():

    try:

        current = read_latest()

        if not current:

            return jsonify(
                {
                    "success": False,
                    "error": (
                        "No current environmental reading."
                    ),
                }
            ), 400

        result = run_airguard_intelligence(
            current=current,
            history=read_history(
                500
            ),
        )

        return jsonify(
            {
                "success": True,
                "environment": result.get(
                    "environment"
                ),
                "exposure": result.get(
                    "exposure"
                ),
                "pollution": result.get(
                    "pollution"
                ),
                "prediction": result.get(
                    "prediction"
                ),
                "travel": result.get(
                    "travel"
                ),
                "indoor": result.get(
                    "indoor"
                ),
                "decision": result.get(
                    "decision"
                ),
            }
        )

    except Exception as error:

        return jsonify(
            {
                "success": False,
                "error": str(error),
            }
        ), 500