# ============================================================
# AIRGUARD AI
# app/logic.py
#
# MASTER INTELLIGENCE ENGINE
#
# Flow:
# Real Sensor / Real API
#        ↓
# Validation
#        ↓
# Reliability + Sensor Health
#        ↓
# Environment Intelligence
#        ↓
# Personal Exposure Intelligence
#        ↓
# Pollution Intelligence
#        ↓
# Prediction
#        ↓
# Simulation
#        ↓
# Location / Route / Travel Intelligence
#        ↓
# Smart Decision
#        ↓
# Personalized Action
# ============================================================

from __future__ import annotations

from datetime import datetime, timedelta
from math import sqrt
from statistics import mean, median
from typing import Any, Dict, List, Optional


# ============================================================
# CONFIGURATION
# ============================================================

THRESHOLDS = {
    "pm25": 15.0,
    "pm10": 45.0,
    "co": 2.0,
    "co2": 1000.0,
    "no2": 40.0,
    "o3": 100.0,
    "so2": 40.0,
}

SENSOR_RANGES = {
    "pm25": (0.0, 1000.0),
    "pm10": (0.0, 2000.0),
    "co": (0.0, 100.0),
    "co2": (250.0, 10000.0),
    "no2": (0.0, 1000.0),
    "o3": (0.0, 1000.0),
    "so2": (0.0, 1000.0),
    "temperature": (-30.0, 70.0),
    "humidity": (0.0, 100.0),
}

# This is a TARGET, not a measured accuracy.
MODEL_TARGET_ACCURACY = 98.0

DEFAULT_EXPOSURE_BUDGET = 100.0


# ============================================================
# BASIC HELPERS
# ============================================================

def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return float(default)

        if isinstance(value, bool):
            return float(default)

        result = float(value)

        if result != result:
            return float(default)

        return result

    except (TypeError, ValueError):
        return float(default)


def safe_optional_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None

        if isinstance(value, bool):
            return None

        result = float(value)

        if result != result:
            return None

        return result

    except (TypeError, ValueError):
        return None


def clamp(
    value: float,
    minimum: float = 0.0,
    maximum: float = 100.0,
) -> float:
    return max(
        minimum,
        min(maximum, safe_float(value)),
    )


def get_numeric_value(
    reading: Dict[str, Any],
    key: str,
    default: float = 0.0,
) -> float:
    if not isinstance(reading, dict):
        return default

    return safe_float(
        reading.get(key),
        default,
    )


def normalize_reading(
    reading: Optional[Dict[str, Any]],
) -> Dict[str, Any]:

    if not isinstance(reading, dict):
        return {}

    normalized = dict(reading)

    numeric_fields = [
        "pm25",
        "pm10",
        "co",
        "co2",
        "no2",
        "o3",
        "so2",
        "temperature",
        "humidity",
        "latitude",
        "longitude",
        "exposure_score",
        "location_accuracy",
    ]

    for field in numeric_fields:

        if field in normalized:
            value = safe_optional_float(
                normalized.get(field)
            )

            normalized[field] = value

    return normalized


# ============================================================
# VALIDATION
# ============================================================

def validate_reading(
    reading: Dict[str, Any],
) -> Dict[str, Any]:

    reading = normalize_reading(reading)

    issues: List[str] = []
    valid_fields = 0
    total_fields = 0

    required_fields = [
        "pm25",
        "pm10",
        "co",
        "co2",
        "temperature",
        "humidity",
    ]

    for field in required_fields:

        total_fields += 1

        value = reading.get(field)

        if value is None:
            issues.append(
                f"{field} is missing"
            )
            continue

        low, high = SENSOR_RANGES[field]

        if value < low or value > high:

            issues.append(
                f"{field} is outside valid range"
            )

            continue

        valid_fields += 1

    valid = len(issues) == 0

    return {
        "valid": valid,
        "issues": issues,
        "valid_fields": valid_fields,
        "total_fields": total_fields,
        "data_completeness": (
            round(
                valid_fields / total_fields * 100,
                2,
            )
            if total_fields
            else 0.0
        ),
    }


# ============================================================
# DATA RELIABILITY
# ============================================================

def calculate_data_reliability(
    reading: Dict[str, Any],
) -> Dict[str, Any]:

    validation = validate_reading(reading)

    completeness = safe_float(
        validation.get(
            "data_completeness",
            0,
        )
    )

    score = completeness

    if validation.get("valid"):
        status = "EXCELLENT"
    elif score >= 80:
        status = "GOOD"
    elif score >= 60:
        status = "MODERATE"
    else:
        status = "POOR"

    return {
        "reliability": round(score, 2),
        "reliability_score": round(score, 2),
        "data_reliability": round(score, 2),
        "data_completeness": round(
            completeness,
            2,
        ),
        "reliability_status": status,
        "status": status,
        "score": round(score, 2),
        "issues": validation.get(
            "issues",
            [],
        ),
        "valid_fields": validation.get(
            "valid_fields",
            0,
        ),
        "total_fields": validation.get(
            "total_fields",
            0,
        ),
    }


# ============================================================
# SENSOR HEALTH
# ============================================================

def calculate_sensor_health(
    reading: Dict[str, Any],
) -> Dict[str, Any]:

    reliability = calculate_data_reliability(
        reading
    )

    score = safe_float(
        reliability.get(
            "reliability_score",
            0,
        )
    )

    issues = list(
        reliability.get(
            "issues",
            [],
        )
    )

    hardware_connected = reading.get(
        "hardware_connected"
    )

    if hardware_connected is False:

        # Software/API data can still be valid.
        # Do not mark the complete system unhealthy.
        if reading.get("data_source") == "software":
            pass
        else:
            issues.append(
                "Hardware sensor is not connected"
            )

    if score >= 90:
        status = "HEALTHY"
    elif score >= 70:
        status = "GOOD"
    elif score >= 50:
        status = "CHECK REQUIRED"
    else:
        status = "ATTENTION REQUIRED"

    return {
        "health_score": round(score, 2),
        "score": round(score, 2),
        "sensor_health": {
            "health_score": round(score, 2),
            "score": round(score, 2),
            "status": status,
            "reliability": round(score, 2),
            "reliability_score": round(score, 2),
            "data_reliability": round(score, 2),
            "data_completeness": reliability.get(
                "data_completeness",
                0,
            ),
            "issues": issues,
            "issue_count": len(issues),
            "valid_fields": reliability.get(
                "valid_fields",
                0,
            ),
            "total_fields": reliability.get(
                "total_fields",
                0,
            ),
        },
        "reliability": reliability,
        "data_reliability": reliability,
        "status": status,
        "issues": issues,
        "issue_count": len(issues),
    }


# ============================================================
# POLLUTANT RISK
# ============================================================

def pollutant_risk(
    value: float,
    threshold: float,
) -> float:

    value = max(
        0.0,
        safe_float(value),
    )

    threshold = max(
        0.0001,
        safe_float(threshold),
    )

    ratio = value / threshold

    if ratio <= 1:
        return clamp(
            ratio * 50
        )

    if ratio <= 2:
        return clamp(
            50 + (ratio - 1) * 30
        )

    return clamp(
        80 + (ratio - 2) * 20
    )


def calculate_pollutant_risks(
    reading: Dict[str, Any],
) -> Dict[str, float]:

    return {
        "pm25": pollutant_risk(
            get_numeric_value(reading, "pm25"),
            THRESHOLDS["pm25"],
        ),
        "pm10": pollutant_risk(
            get_numeric_value(reading, "pm10"),
            THRESHOLDS["pm10"],
        ),
        "co": pollutant_risk(
            get_numeric_value(reading, "co"),
            THRESHOLDS["co"],
        ),
        "co2": pollutant_risk(
            get_numeric_value(reading, "co2"),
            THRESHOLDS["co2"],
        ),
        "no2": pollutant_risk(
            get_numeric_value(reading, "no2"),
            THRESHOLDS["no2"],
        ),
        "o3": pollutant_risk(
            get_numeric_value(reading, "o3"),
            THRESHOLDS["o3"],
        ),
        "so2": pollutant_risk(
            get_numeric_value(reading, "so2"),
            THRESHOLDS["so2"],
        ),
    }


# ============================================================
# PERSONAL EXPOSURE SCORE
# ============================================================

def calculate_exposure_score(
    reading: Dict[str, Any],
) -> float:

    risks = calculate_pollutant_risks(
        reading
    )

    weighted_values = [
        risks["pm25"] * 0.35,
        risks["pm10"] * 0.20,
        risks["co"] * 0.15,
        risks["co2"] * 0.10,
        risks["no2"] * 0.08,
        risks["o3"] * 0.07,
        risks["so2"] * 0.05,
    ]

    score = sum(
        weighted_values
    )

    return round(
        clamp(score),
        2,
    )


# ============================================================
# EXPOSURE STATUS
# ============================================================

def get_exposure_status(
    score: float,
) -> str:

    score = safe_float(score)

    if score >= 75:
        return "HIGH EXPOSURE"

    if score >= 50:
        return "MODERATE EXPOSURE"

    if score >= 25:
        return "ELEVATED EXPOSURE"

    return "LOW EXPOSURE"


# ============================================================
# EXPOSURE ACCUMULATION
# ============================================================

def calculate_exposure_accumulation(
    history: List[Dict[str, Any]],
) -> Dict[str, Any]:

    if not history:
        return {
            "total_exposure": 0.0,
            "average_exposure": 0.0,
            "peak_exposure": 0.0,
            "exposure_budget": DEFAULT_EXPOSURE_BUDGET,
            "budget_used": 0.0,
            "budget_remaining": DEFAULT_EXPOSURE_BUDGET,
            "status": "NO DATA",
        }

    scores = []
    for item in history:
        if not isinstance(item, dict):
            continue
        calculated = calculate_exposure_score(item)
        stored = safe_optional_float(item.get("exposure_score"))
        if stored is None or (stored == 0 and calculated > 0):
            stored = calculated
        scores.append(clamp(stored))

    if not scores:
        return {
            "total_exposure": 0.0,
            "average_exposure": 0.0,
            "peak_exposure": 0.0,
            "exposure_budget": DEFAULT_EXPOSURE_BUDGET,
            "budget_used": 0.0,
            "budget_remaining": DEFAULT_EXPOSURE_BUDGET,
            "status": "NO DATA",
        }

    total = sum(scores)
    average = mean(scores)
    peak = max(scores)

    # Normalized daily budget model.
    # This is an environmental decision-support index,
    # not a medical dose limit.
    budget_used = clamp(
        total / max(
            1,
            len(scores),
        ) * 100
        / DEFAULT_EXPOSURE_BUDGET
    )

    remaining = clamp(
        100 - budget_used
    )

    if budget_used >= 80:
        status = "HIGH ACCUMULATION"
    elif budget_used >= 50:
        status = "MODERATE ACCUMULATION"
    else:
        status = "LOW ACCUMULATION"

    return {
        "total_exposure": round(
            total,
            2,
        ),
        "average_exposure": round(
            average,
            2,
        ),
        "peak_exposure": round(
            peak,
            2,
        ),
        "exposure_budget": DEFAULT_EXPOSURE_BUDGET,
        "budget_used": round(
            budget_used,
            2,
        ),
        "budget_remaining": round(
            remaining,
            2,
        ),
        "status": status,
        "reading_count": len(scores),
    }


# ============================================================
# PERSONAL EXPOSURE FINGERPRINT
# ============================================================

def calculate_exposure_fingerprint(
    history: List[Dict[str, Any]],
) -> Dict[str, Any]:

    if not history:
        return {
            "dominant_pollutant": "Unknown",
            "exposure_pattern": "Insufficient data.",
            "pm25_contribution": 0.0,
            "pm10_contribution": 0.0,
            "co_contribution": 0.0,
            "co2_contribution": 0.0,
            "no2_contribution": 0.0,
            "o3_contribution": 0.0,
            "so2_contribution": 0.0,
        }

    totals = {
        "PM2.5": 0.0,
        "PM10": 0.0,
        "CO": 0.0,
        "CO2": 0.0,
        "NO2": 0.0,
        "O3": 0.0,
        "SO2": 0.0,
    }

    for item in history:

        if not isinstance(item, dict):
            continue

        totals["PM2.5"] += pollutant_risk(
            get_numeric_value(item, "pm25"),
            THRESHOLDS["pm25"],
        )

        totals["PM10"] += pollutant_risk(
            get_numeric_value(item, "pm10"),
            THRESHOLDS["pm10"],
        )

        totals["CO"] += pollutant_risk(
            get_numeric_value(item, "co"),
            THRESHOLDS["co"],
        )

        totals["CO2"] += pollutant_risk(
            get_numeric_value(item, "co2"),
            THRESHOLDS["co2"],
        )

        totals["NO2"] += pollutant_risk(
            get_numeric_value(item, "no2"),
            THRESHOLDS["no2"],
        )

        totals["O3"] += pollutant_risk(
            get_numeric_value(item, "o3"),
            THRESHOLDS["o3"],
        )

        totals["SO2"] += pollutant_risk(
            get_numeric_value(item, "so2"),
            THRESHOLDS["so2"],
        )

    total = sum(
        totals.values()
    )

    if total <= 0:
        percentages = {
            key: 0.0
            for key in totals
        }
    else:
        percentages = {
            key: round(
                value / total * 100,
                2,
            )
            for key, value in totals.items()
        }

    dominant = max(
        totals,
        key=totals.get,
    )

    if percentages[dominant] >= 50:
        pattern = (
            f"{dominant} is the dominant contributor "
            "to the observed exposure pattern."
        )
    elif percentages[dominant] >= 30:
        pattern = (
            f"{dominant} is a major contributor "
            "to the observed exposure pattern."
        )
    else:
        pattern = (
            "Exposure is distributed across multiple pollutants."
        )

    average_fields = {
        "average_pm25": "pm25",
        "average_pm10": "pm10",
        "average_co": "co",
        "average_co2": "co2",
    }
    averages = {}
    for output_key, input_key in average_fields.items():
        measured = [
            safe_optional_float(item.get(input_key))
            for item in history
            if isinstance(item, dict)
        ]
        measured = [value for value in measured if value is not None]
        averages[output_key] = (
            round(sum(measured) / len(measured), 2)
            if measured else None
        )

    return {
        "dominant_pollutant": dominant,
        "exposure_pattern": pattern,
        **averages,
        "pm25_contribution": percentages["PM2.5"],
        "pm10_contribution": percentages["PM10"],
        "co_contribution": percentages["CO"],
        "co2_contribution": percentages["CO2"],
        "no2_contribution": percentages["NO2"],
        "o3_contribution": percentages["O3"],
        "so2_contribution": percentages["SO2"],
        "contributions": percentages,
        "sample_count": len(history),
    }


# ============================================================
# EXPOSURE ANOMALY DETECTION
# ============================================================

def detect_exposure_anomaly(
    current: Dict[str, Any],
    history: List[Dict[str, Any]],
) -> Dict[str, Any]:

    current_score = calculate_exposure_score(
        current
    )

    previous_scores = []

    for item in history:

        if not isinstance(item, dict):
            continue

        calculated = calculate_exposure_score(item)
        score = safe_optional_float(item.get("exposure_score"))

        if score is None or (score == 0 and calculated > 0):
            score = calculated

        previous_scores.append(
            score
        )

    if not previous_scores:

        return {
            "is_anomaly": False,
            "status": "NORMAL",
            "severity": "LOW",
            "current_score": round(
                current_score,
                2,
            ),
            "baseline": round(
                current_score,
                2,
            ),
            "deviation": 0.0,
            "message": "Not enough history for anomaly detection.",
        }

    baseline = mean(
        previous_scores
    )

    deviation = (
        current_score - baseline
    )

    relative_change = (
        abs(deviation)
        / max(
            baseline,
            1.0,
        )
        * 100
    )

    is_anomaly = (
        relative_change >= 30
        and abs(deviation) >= 10
    )

    if is_anomaly and deviation > 0:

        severity = (
            "HIGH"
            if relative_change >= 60
            else "MODERATE"
        )

        status = "ANOMALY"

        message = (
            "Exposure is significantly higher "
            "than the recent baseline."
        )

    elif is_anomaly:

        severity = "MODERATE"
        status = "ANOMALY"

        message = (
            "Exposure is significantly different "
            "from the recent baseline."
        )

    else:

        severity = "LOW"
        status = "NORMAL"

        message = (
            "Current exposure is within the recent pattern."
        )

    return {
        "is_anomaly": is_anomaly,
        "status": status,
        "severity": severity,
        "current_score": round(
            current_score,
            2,
        ),
        "baseline": round(
            baseline,
            2,
        ),
        "deviation": round(
            deviation,
            2,
        ),
        "relative_change": round(
            relative_change,
            2,
        ),
        "message": message,
    }


# ============================================================
# POLLUTION SOURCE INFERENCE
# ============================================================

def detect_likely_pollution_source(
    reading: Dict[str, Any],
) -> Dict[str, Any]:

    pm25 = get_numeric_value(
        reading,
        "pm25",
    )

    pm10 = get_numeric_value(
        reading,
        "pm10",
    )

    co = get_numeric_value(
        reading,
        "co",
    )

    co2 = get_numeric_value(
        reading,
        "co2",
    )

    no2 = get_numeric_value(
        reading,
        "no2",
    )

    particulate_ratio = (
        pm25 / max(
            pm10,
            1.0,
        )
    )

    candidates = []

    if (
        pm25 > THRESHOLDS["pm25"] * 2
        and particulate_ratio > 0.45
    ):
        candidates.append(
            (
                "Fine particulate pollution",
                0.85,
            )
        )

    if (
        co > THRESHOLDS["co"]
        and no2 > THRESHOLDS["no2"]
    ):
        candidates.append(
            (
                "Traffic / combustion-related pollution",
                0.85,
            )
        )

    if (
        pm10 > THRESHOLDS["pm10"] * 2
        and pm25 > THRESHOLDS["pm25"]
    ):
        candidates.append(
            (
                "Dust / road / construction-related pollution",
                0.80,
            )
        )

    if co2 > THRESHOLDS["co2"] * 1.5:
        candidates.append(
            (
                "Poor ventilation / indoor accumulation",
                0.90,
            )
        )

    if not candidates:

        return {
            "likely_source": "No dominant source identified",
            "source_indicator": "Mixed / low signal",
            "confidence": 0.40,
            "explanation": (
                "Current pollutant pattern does not strongly "
                "indicate one dominant source."
            ),
            "is_confirmed": False,
        }

    candidates.sort(
        key=lambda item: item[1],
        reverse=True,
    )

    source, confidence = candidates[0]

    return {
        "likely_source": source,
        "source_indicator": source,
        "confidence": round(
            confidence * 100,
            2,
        ),
        "explanation": (
            "Source is inferred from the combination "
            "of pollutant signals."
        ),
        "is_confirmed": False,
        "candidates": [
            {
                "source": item[0],
                "confidence": round(
                    item[1] * 100,
                    2,
                ),
            }
            for item in candidates
        ],
    }


# ============================================================
# POLLUTANT CONTRIBUTIONS
# ============================================================

def calculate_pollutant_contributions(
    reading: Dict[str, Any],
) -> Dict[str, Any]:

    risks = calculate_pollutant_risks(
        reading
    )

    total = sum(
        risks.values()
    )

    if total <= 0:

        contributions = {
            key: 0.0
            for key in risks
        }

    else:

        contributions = {
            key: round(
                value / total * 100,
                2,
            )
            for key, value in risks.items()
        }

    dominant = max(
        contributions,
        key=contributions.get,
    )

    return {
        "risks": risks,
        "contributions": contributions,
        "dominant_pollutant": dominant,
        "dominant_contribution": contributions[
            dominant
        ],
    }


# ============================================================
# FORECAST
# ============================================================

def calculate_exposure_forecast(
    history: List[Dict[str, Any]],
    horizon: int = 6,
) -> Dict[str, Any]:

    horizon = max(
        1,
        min(
            safe_float(horizon, 6),
            48,
        ),
    )

    if not history:

        return {
            "forecast": [],
            "trend": "UNKNOWN",
            "confidence": 0.0,
            "method": "insufficient_history",
        }

    scores = []

    for item in history:

        if not isinstance(item, dict):
            continue

        value = safe_optional_float(
            item.get("exposure_score")
        )

        if value is None:
            value = calculate_exposure_score(
                item
            )

        scores.append(
            clamp(value)
        )

    if not scores:

        return {
            "forecast": [],
            "trend": "UNKNOWN",
            "confidence": 0.0,
            "method": "insufficient_history",
        }

    recent = scores[-12:]

    if len(recent) >= 2:

        first = mean(
            recent[
                :max(1, len(recent) // 2)
            ]
        )

        second = mean(
            recent[
                max(1, len(recent) // 2):
            ]
        )

        trend_delta = second - first

    else:

        trend_delta = 0.0

    if trend_delta > 5:
        trend = "RISING"
    elif trend_delta < -5:
        trend = "FALLING"
    else:
        trend = "STABLE"

    last = recent[-1]

    forecast = []

    for step in range(
        1,
        int(horizon) + 1,
    ):

        projected = clamp(
            last
            + trend_delta * (
                step / max(
                    1,
                    len(recent),
                )
            )
        )

        forecast.append(
            {
                "step": step,
                "hours_ahead": step,
                "predicted_exposure": round(
                    projected,
                    2,
                ),
            }
        )

    confidence = clamp(
        100
        - abs(trend_delta) * 2
        + min(
            len(recent) * 2,
            20,
        )
    )

    return {
        "forecast": forecast,
        "trend": trend,
        "trend_delta": round(
            trend_delta,
            2,
        ),
        "confidence": round(
            confidence,
            2,
        ),
        "method": "recent-trend-projection",
        "sample_count": len(scores),
    }


# ============================================================
# BETTER TIME WINDOW
# ============================================================

def calculate_better_time_window(
    history: List[Dict[str, Any]],
) -> Dict[str, Any]:

    if not history:

        return {
            "recommended_window": "Insufficient data",
            "best_score": None,
            "confidence": 0.0,
            "reason": "More environmental history is required.",
        }

    time_buckets: Dict[int, List[float]] = {}

    for item in history:

        if not isinstance(item, dict):
            continue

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

            hour = dt.hour

        except Exception:
            continue

        score = safe_optional_float(
            item.get("exposure_score")
        )

        if score is None:
            score = calculate_exposure_score(
                item
            )

        time_buckets.setdefault(
            hour,
            [],
        ).append(
            score
        )

    if not time_buckets:

        return {
            "recommended_window": "Insufficient timestamp data",
            "best_score": None,
            "confidence": 0.0,
            "reason": "Timestamped readings are required.",
        }

    averages = {
        hour: mean(values)
        for hour, values in time_buckets.items()
    }

    best_hour = min(
        averages,
        key=averages.get,
    )

    best_score = averages[
        best_hour
    ]

    end_hour = (
        best_hour + 1
    ) % 24

    confidence = clamp(
        len(
            time_buckets[best_hour]
        ) * 10
    )

    return {
        "recommended_window": (
            f"{best_hour:02d}:00 - "
            f"{end_hour:02d}:00"
        ),
        "best_hour": best_hour,
        "best_score": round(
            best_score,
            2,
        ),
        "confidence": round(
            confidence,
            2,
        ),
        "reason": (
            "Historical readings indicate this "
            "time window has comparatively lower exposure."
        ),
        "hourly_scores": {
            str(hour): round(
                score,
                2,
            )
            for hour, score in averages.items()
        },
    }


# ============================================================
# WHAT-IF SIMULATION
# ============================================================

def simulate_exposure(
    current: Dict[str, Any],
    duration_minutes: float,
    exposure_multiplier: float = 1.0,
) -> Dict[str, Any]:

    duration_minutes = max(
        1.0,
        safe_float(
            duration_minutes,
            30,
        ),
    )

    multiplier = max(
        0.0,
        safe_float(
            exposure_multiplier,
            1.0,
        ),
    )

    current_score = calculate_exposure_score(
        current
    )

    projected = clamp(
        current_score
        * multiplier
        * (
            duration_minutes
            / 60.0
        )
    )

    return {
        "duration_minutes": round(
            duration_minutes,
            2,
        ),
        "exposure_multiplier": round(
            multiplier,
            2,
        ),
        "current_score": round(
            current_score,
            2,
        ),
        "projected_exposure": round(
            projected,
            2,
        ),
        "status": get_exposure_status(
            projected
        ),
        "interpretation": (
            "Projected environmental exposure index "
            "for the selected scenario."
        ),
    }


# ============================================================
# HEALTH RELEVANCE
# ============================================================

def calculate_health_relevance(
    reading: Dict[str, Any],
) -> Dict[str, Any]:

    score = calculate_exposure_score(
        reading
    )

    if score >= 75:

        level = "HIGH"
        message = (
            "Environmental exposure is currently high. "
            "Consider reducing unnecessary exposure."
        )

    elif score >= 50:

        level = "MODERATE"
        message = (
            "Environmental exposure is moderate. "
            "Consider lower-exposure alternatives when practical."
        )

    elif score >= 25:

        level = "ELEVATED"
        message = (
            "Some environmental signals are elevated. "
            "Monitor conditions and exposure duration."
        )

    else:

        level = "LOW"
        message = (
            "Current environmental exposure signals are relatively low."
        )

    return {
        "level": level,
        "score": round(
            score,
            2,
        ),
        "message": message,
        "medical_diagnosis": False,
    }


# ============================================================
# ENVIRONMENT ANALYSIS
# ============================================================

def analyze_environment(
    reading: Dict[str, Any],
) -> Dict[str, Any]:

    reading = normalize_reading(
        reading
    )

    reliability = calculate_data_reliability(
        reading
    )

    health = calculate_sensor_health(
        reading
    )

    exposure_score = calculate_exposure_score(
        reading
    )

    source = detect_likely_pollution_source(
        reading
    )

    contributions = calculate_pollutant_contributions(
        reading
    )

    return {
        "reading": reading,
        "exposure_score": exposure_score,
        "exposure_status": get_exposure_status(
            exposure_score
        ),
        "reliability": reliability,
        "sensor_health": health,
        "pollution_source": source,
        "pollutant_contributions": contributions,
        "health_relevance": calculate_health_relevance(
            reading
        ),
    }


# ============================================================
# LOCATION DISTANCE
# ============================================================

def calculate_distance_km(
    latitude1: float,
    longitude1: float,
    latitude2: float,
    longitude2: float,
) -> float:

    lat1 = safe_float(latitude1)
    lon1 = safe_float(longitude1)
    lat2 = safe_float(latitude2)
    lon2 = safe_float(longitude2)

    # Haversine formula.
    earth_radius = 6371.0

    from math import radians, sin, cos, atan2

    dlat = radians(
        lat2 - lat1
    )

    dlon = radians(
        lon2 - lon1
    )

    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(dlon / 2) ** 2
    )

    c = 2 * atan2(
        sqrt(a),
        sqrt(max(0.0, 1 - a)),
    )

    return round(
        earth_radius * c,
        3,
    )


# ============================================================
# LOCATION SAFETY SCORE
# ============================================================

def calculate_location_safety(
    reading: Dict[str, Any],
) -> Dict[str, Any]:

    exposure = calculate_exposure_score(
        reading
    )

    reliability = calculate_data_reliability(
        reading
    ).get(
        "reliability_score",
        0,
    )

    safety = clamp(
        100
        - exposure
    )

    confidence = clamp(
        reliability
    )

    if safety >= 75:
        category = "SAFER"
    elif safety >= 50:
        category = "MODERATE"
    else:
        category = "HIGH EXPOSURE"

    return {
        "safety_score": round(
            safety,
            2,
        ),
        "exposure_score": round(
            exposure,
            2,
        ),
        "category": category,
        "confidence": round(
            confidence,
            2,
        ),
    }


# ============================================================
# LOCATION COMPARISON
# ============================================================

def compare_locations(
    locations: List[Dict[str, Any]],
) -> Dict[str, Any]:

    results = []

    for index, location in enumerate(
        locations or [],
        start=1,
    ):

        if not isinstance(location, dict):
            continue

        score = calculate_exposure_score(
            location
        )

        safety = calculate_location_safety(
            location
        )

        results.append(
            {
                "index": index,
                "name": location.get(
                    "name",
                    f"Location {index}",
                ),
                "latitude": location.get(
                    "latitude"
                ),
                "longitude": location.get(
                    "longitude"
                ),
                "exposure_score": round(
                    score,
                    2,
                ),
                "safety_score": safety[
                    "safety_score"
                ],
                "category": safety[
                    "category"
                ],
                "confidence": safety[
                    "confidence"
                ],
            }
        )

    results.sort(
        key=lambda item: (
            item["exposure_score"],
            -item["safety_score"],
        )
    )

    recommended = (
        results[0]
        if results
        else None
    )

    return {
        "locations": results,
        "recommended_location": recommended,
        "success": bool(results),
    }


# ============================================================
# TRAVEL EXPOSURE
# ============================================================

def calculate_travel_exposure(
    reading: Dict[str, Any],
    duration_minutes: float,
    traffic_factor: float = 1.0,
    weather_factor: float = 1.0,
) -> Dict[str, Any]:

    duration_minutes = max(
        1.0,
        safe_float(
            duration_minutes,
            30,
        ),
    )

    traffic_factor = max(
        0.1,
        safe_float(
            traffic_factor,
            1.0,
        ),
    )

    weather_factor = max(
        0.1,
        safe_float(
            weather_factor,
            1.0,
        ),
    )

    base_score = calculate_exposure_score(
        reading
    )

    combined_factor = (
        traffic_factor
        * weather_factor
    )

    projected = clamp(
        base_score
        * (
            duration_minutes
            / 60.0
        )
        * combined_factor
    )

    return {
        "base_exposure": round(
            base_score,
            2,
        ),
        "duration_minutes": round(
            duration_minutes,
            2,
        ),
        "traffic_factor": round(
            traffic_factor,
            2,
        ),
        "weather_factor": round(
            weather_factor,
            2,
        ),
        "travel_exposure": round(
            projected,
            2,
        ),
        "status": get_exposure_status(
            projected
        ),
    }


# ============================================================
# ROUTE COMPARISON
# ============================================================

def compare_routes(
    routes: List[Dict[str, Any]],
) -> Dict[str, Any]:

    evaluated = []

    for index, route in enumerate(
        routes or [],
        start=1,
    ):

        if not isinstance(route, dict):
            continue

        readings = route.get(
            "readings"
        )

        if isinstance(
            readings,
            list,
        ) and readings:

            scores = [
                calculate_exposure_score(
                    item
                )
                for item in readings
                if isinstance(item, dict)
            ]

            route_score = (
                mean(scores)
                if scores
                else calculate_exposure_score(
                    route
                )
            )

        else:

            route_score = calculate_exposure_score(
                route
            )

        distance = safe_float(
            route.get(
                "distance_km",
                0,
            )
        )

        duration = safe_float(
            route.get(
                "duration_minutes",
                30,
            ),
            30,
        )

        traffic_factor = safe_float(
            route.get(
                "traffic_factor",
                1.0,
            ),
            1.0,
        )

        weather_factor = safe_float(
            route.get(
                "weather_factor",
                1.0,
            ),
            1.0,
        )

        travel = calculate_travel_exposure(
            route,
            duration,
            traffic_factor,
            weather_factor,
        )

        evaluated.append(
            {
                "route_id": route.get(
                    "route_id",
                    f"route_{index}",
                ),
                "name": route.get(
                    "name",
                    f"Route {index}",
                ),
                "distance_km": round(
                    distance,
                    2,
                ),
                "duration_minutes": round(
                    duration,
                    2,
                ),
                "exposure_score": round(
                    route_score,
                    2,
                ),
                "travel_exposure": travel[
                    "travel_exposure"
                ],
                "traffic_factor": round(
                    traffic_factor,
                    2,
                ),
                "weather_factor": round(
                    weather_factor,
                    2,
                ),
            }
        )

    evaluated.sort(
        key=lambda item: (
            item["travel_exposure"],
            item["exposure_score"],
        )
    )

    for position, item in enumerate(
        evaluated,
        start=1,
    ):
        item["rank"] = position

        if position == 1:
            item["recommendation"] = (
                "LOWEST EXPOSURE ROUTE"
            )
        else:
            item["recommendation"] = (
                "ALTERNATIVE ROUTE"
            )

    return {
        "routes": evaluated,
        "recommended_route": (
            evaluated[0]
            if evaluated
            else None
        ),
        "success": bool(evaluated),
    }


# ============================================================
# SAFE TRAVEL TIME
# ============================================================

def find_safe_travel_time(
    time_options: List[Dict[str, Any]],
) -> Dict[str, Any]:

    evaluated = []

    for index, option in enumerate(
        time_options or [],
        start=1,
    ):

        if not isinstance(option, dict):
            continue

        score = calculate_exposure_score(
            option
        )

        evaluated.append(
            {
                "option_id": option.get(
                    "option_id",
                    f"time_{index}",
                ),
                "time": option.get(
                    "time",
                    f"Option {index}",
                ),
                "exposure_score": round(
                    score,
                    2,
                ),
                "safety_score": round(
                    clamp(
                        100 - score
                    ),
                    2,
                ),
            }
        )

    evaluated.sort(
        key=lambda item: item[
            "exposure_score"
        ]
    )

    return {
        "time_options": evaluated,
        "recommended_time": (
            evaluated[0]
            if evaluated
            else None
        ),
        "success": bool(evaluated),
    }


# ============================================================
# TRAFFIC-POLLUTION ANALYSIS
# ============================================================

def analyze_traffic_pollution(
    readings: List[Dict[str, Any]],
) -> Dict[str, Any]:

    if not readings:

        return {
            "relationship": "INSUFFICIENT DATA",
            "traffic_effect": 0.0,
            "sample_count": 0,
        }

    traffic_values = []
    pollution_values = []

    for item in readings:

        if not isinstance(item, dict):
            continue

        traffic = safe_optional_float(
            item.get(
                "traffic_factor"
            )
        )

        if traffic is None:
            continue

        pollution = calculate_exposure_score(
            item
        )

        traffic_values.append(
            traffic
        )

        pollution_values.append(
            pollution
        )

    if len(traffic_values) < 2:

        return {
            "relationship": "INSUFFICIENT DATA",
            "traffic_effect": 0.0,
            "sample_count": len(
                traffic_values
            ),
        }

    avg_traffic = mean(
        traffic_values
    )

    avg_pollution = mean(
        pollution_values
    )

    covariance = mean(
        (
            traffic - avg_traffic
        )
        * (
            pollution - avg_pollution
        )
        for traffic, pollution
        in zip(
            traffic_values,
            pollution_values,
        )
    )

    traffic_variance = mean(
        (
            value - avg_traffic
        ) ** 2
        for value in traffic_values
    )

    effect = (
        covariance
        / max(
            traffic_variance,
            0.0001,
        )
    )

    if effect > 10:
        relationship = "POSITIVE"
    elif effect < -10:
        relationship = "NEGATIVE"
    else:
        relationship = "WEAK / MIXED"

    return {
        "relationship": relationship,
        "traffic_effect": round(
            effect,
            3,
        ),
        "average_traffic_factor": round(
            avg_traffic,
            3,
        ),
        "average_exposure": round(
            avg_pollution,
            2,
        ),
        "sample_count": len(
            traffic_values
        ),
    }


# ============================================================
# PERSONALIZED TRAVEL DECISION
# ============================================================

def generate_travel_recommendation(
    current: Dict[str, Any],
    routes: Optional[List[Dict[str, Any]]] = None,
    time_options: Optional[List[Dict[str, Any]]] = None,
    destination: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:

    current_score = calculate_exposure_score(
        current
    )

    route_result = compare_routes(
        routes or []
    )

    time_result = find_safe_travel_time(
        time_options or []
    )

    best_route = route_result.get(
        "recommended_route"
    )

    best_time = time_result.get(
        "recommended_time"
    )

    actions = []

    if best_route:

        actions.append(
            "Prefer the route with the lower predicted exposure."
        )

    if best_time:

        actions.append(
            "Prefer the time window with comparatively lower predicted exposure."
        )

    if current_score >= 75:

        actions.append(
            "Current exposure is high; reduce unnecessary outdoor travel when practical."
        )

    elif current_score >= 50:

        actions.append(
            "Consider lower-exposure travel alternatives."
        )

    else:

        actions.append(
            "Current environmental conditions are comparatively favorable."
        )

    if destination:

        destination_score = calculate_exposure_score(
            destination
        )

        if destination_score < current_score:

            actions.append(
                "The destination currently shows a lower environmental exposure index."
            )

        elif destination_score > current_score:

            actions.append(
                "The destination currently shows a higher environmental exposure index."
            )

    return {
        "current_exposure": round(
            current_score,
            2,
        ),
        "recommended_route": best_route,
        "recommended_time": best_time,
        "destination_available": bool(
            destination
        ),
        "actions": actions,
        "decision": (
            "TRAVEL WITH LOWER-EXPOSURE OPTION"
            if best_route or best_time
            else "MONITOR CONDITIONS"
        ),
        "medical_advice": False,
    }


# ============================================================
# INDOOR INTELLIGENCE
# ============================================================

def calculate_indoor_intelligence(
    reading: Dict[str, Any],
) -> Dict[str, Any]:

    co2 = get_numeric_value(
        reading,
        "co2",
    )

    humidity = get_numeric_value(
        reading,
        "humidity",
    )

    pm25 = get_numeric_value(
        reading,
        "pm25",
    )

    if co2 >= 1500:
        ventilation = "POOR"
        ventilation_action = (
            "Increase ventilation and reassess indoor conditions."
        )

    elif co2 >= 1000:
        ventilation = "MODERATE"
        ventilation_action = (
            "Ventilation may be improved."
        )

    else:
        ventilation = "GOOD"
        ventilation_action = (
            "Current CO₂ signal indicates comparatively better ventilation."
        )

    if humidity < 30:
        comfort = "LOW HUMIDITY"
    elif humidity > 70:
        comfort = "HIGH HUMIDITY"
    else:
        comfort = "MODERATE / COMFORTABLE RANGE"

    if pm25 >= THRESHOLDS["pm25"] * 2:

        purifier = "HIGH"
        purifier_action = (
            "Consider stronger air-cleaning operation."
        )

    elif pm25 >= THRESHOLDS["pm25"]:

        purifier = "MODERATE"
        purifier_action = (
            "Air cleaning may be useful depending on indoor conditions."
        )

    else:

        purifier = "LOW"
        purifier_action = (
            "No strong purifier demand is indicated by PM2.5 alone."
        )

    return {
        "co2": round(
            co2,
            2,
        ),
        "humidity": round(
            humidity,
            2,
        ),
        "pm25": round(
            pm25,
            2,
        ),
        "ventilation_status": ventilation,
        "ventilation_recommendation": ventilation_action,
        "humidity_status": comfort,
        "purifier_demand": purifier,
        "purifier_recommendation": purifier_action,
        "room_exposure_score": round(
            calculate_exposure_score(
                reading
            ),
            2,
        ),
    }


# ============================================================
# ROOM COMPARISON
# ============================================================

def compare_rooms(
    rooms: List[Dict[str, Any]],
) -> Dict[str, Any]:

    evaluated = []

    for index, room in enumerate(
        rooms or [],
        start=1,
    ):

        if not isinstance(room, dict):
            continue

        score = calculate_exposure_score(
            room
        )

        indoor = calculate_indoor_intelligence(
            room
        )

        evaluated.append(
            {
                "name": room.get(
                    "name",
                    f"Room {index}",
                ),
                "exposure_score": round(
                    score,
                    2,
                ),
                "safety_score": round(
                    100 - score,
                    2,
                ),
                "ventilation_status": indoor[
                    "ventilation_status"
                ],
                "purifier_demand": indoor[
                    "purifier_demand"
                ],
            }
        )

    evaluated.sort(
        key=lambda item: item[
            "exposure_score"
        ]
    )

    return {
        "rooms": evaluated,
        "recommended_room": (
            evaluated[0]
            if evaluated
            else None
        ),
        "success": bool(evaluated),
    }


# ============================================================
# EXPOSURE TREND
# ============================================================

def calculate_exposure_trend(
    history: List[Dict[str, Any]],
) -> Dict[str, Any]:

    scores = []

    for item in history or []:

        if not isinstance(item, dict):
            continue

        score = safe_optional_float(
            item.get("exposure_score")
        )

        if score is None:
            score = calculate_exposure_score(
                item
            )

        scores.append(
            score
        )

    if len(scores) < 2:

        return {
            "trend": "INSUFFICIENT DATA",
            "change": 0.0,
            "average": round(
                mean(scores),
                2,
            ) if scores else 0.0,
        }

    first = scores[0]
    latest = scores[-1]

    change = latest - first

    if change > 5:
        trend = "INCREASING"
    elif change < -5:
        trend = "DECREASING"
    else:
        trend = "STABLE"

    return {
        "trend": trend,
        "change": round(
            change,
            2,
        ),
        "average": round(
            mean(scores),
            2,
        ),
        "minimum": round(
            min(scores),
            2,
        ),
        "maximum": round(
            max(scores),
            2,
        ),
        "latest": round(
            latest,
            2,
        ),
    }


# ============================================================
# JOURNEY EXPOSURE
# ============================================================

def calculate_journey_exposure(
    journey: List[Dict[str, Any]],
) -> Dict[str, Any]:

    if not journey:

        return {
            "total_exposure": 0.0,
            "average_exposure": 0.0,
            "peak_exposure": 0.0,
            "segments": [],
        }

    segments = []
    values = []

    for index, segment in enumerate(
        journey,
        start=1,
    ):

        if not isinstance(segment, dict):
            continue

        score = calculate_exposure_score(
            segment
        )

        duration = safe_float(
            segment.get(
                "duration_minutes",
                0,
            )
        )

        travel = calculate_travel_exposure(
            segment,
            duration or 30,
        )

        values.append(
            travel[
                "travel_exposure"
            ]
        )

        segments.append(
            {
                "segment": segment.get(
                    "name",
                    f"Segment {index}",
                ),
                "exposure": travel[
                    "travel_exposure"
                ],
                "status": travel[
                    "status"
                ],
                "duration_minutes": duration,
            }
        )

    return {
        "total_exposure": round(
            sum(values),
            2,
        ),
        "average_exposure": round(
            mean(values),
            2,
        ) if values else 0.0,
        "peak_exposure": round(
            max(values),
            2,
        ) if values else 0.0,
        "segments": segments,
    }


# ============================================================
# SMART DECISION SUMMARY
# ============================================================

def generate_decision_summary(
    current: Dict[str, Any],
    reliability: Dict[str, Any],
    anomaly: Dict[str, Any],
    source: Dict[str, Any],
    forecast: Dict[str, Any],
    better_window: Dict[str, Any],
) -> Dict[str, Any]:

    score = calculate_exposure_score(
        current
    )

    actions = []
    reasons = []

    reliability_score = safe_float(
        reliability.get(
            "reliability_score",
            reliability.get(
                "reliability",
                0,
            ),
        )
    )

    if score >= 75:

        actions.append(
            "Reduce unnecessary outdoor exposure when practical."
        )

        reasons.append(
            "Current exposure index is high."
        )

    elif score >= 50:

        actions.append(
            "Consider a lower-exposure location or time."
        )

        reasons.append(
            "Current exposure index is moderate."
        )

    else:

        actions.append(
            "Current conditions are comparatively favorable."
        )

    if anomaly.get(
        "is_anomaly",
        False,
    ):

        actions.append(
            "Monitor the pollution event and reassess conditions."
        )

        reasons.append(
            anomaly.get(
                "message",
                "Anomalous exposure detected.",
            )
        )

    trend = forecast.get(
        "trend"
    )

    if trend == "RISING":

        actions.append(
            "Consider travelling before the predicted exposure increase."
        )

        reasons.append(
            "Forecast indicates a rising exposure trend."
        )

    elif trend == "FALLING":

        actions.append(
            "A later travel window may provide lower exposure."
        )

        reasons.append(
            "Forecast indicates a falling exposure trend."
        )

    if better_window.get(
        "recommended_window"
    ):

        actions.append(
            "Use the lower-exposure time window when practical."
        )

    if source.get(
        "likely_source"
    ):

        reasons.append(
            "Likely source: "
            + str(
                source.get(
                    "likely_source"
                )
            )
        )

    if reliability_score < 70:

        actions.append(
            "Treat recommendations cautiously because data reliability is limited."
        )

        reasons.append(
            "Sensor/data reliability is below the preferred level."
        )

    confidence_values = [
        safe_float(
            reliability_score
        ),
        safe_float(
            forecast.get(
                "confidence",
                0,
            )
        ),
    ]

    confidence = mean(
        confidence_values
    )

    return {
        "decision": (
            "TAKE LOWER-EXPOSURE OPTION"
            if score >= 50
            else "CURRENT CONDITIONS ACCEPTABLE"
        ),
        "current_exposure": round(
            score,
            2,
        ),
        "actions": actions,
        "reasons": reasons,
        "forecast_trend": trend,
        "better_time_window": better_window.get(
            "recommended_window"
        ),
        "likely_pollution_source": source.get(
            "likely_source"
        ),
        "confidence": round(
            clamp(confidence),
            2,
        ),
        "medical_diagnosis": False,
    }


# ============================================================
# MODEL ACCURACY
# ============================================================

def calculate_model_accuracy(
    predictions: List[float],
    actuals: List[float],
) -> Dict[str, Any]:

    if not predictions or not actuals:

        return {
            "accuracy": None,
            "mae": None,
            "rmse": None,
            "target_accuracy": MODEL_TARGET_ACCURACY,
            "status": "NOT EVALUATED",
        }

    pairs = list(
        zip(
            predictions,
            actuals,
        )
    )

    if not pairs:

        return {
            "accuracy": None,
            "mae": None,
            "rmse": None,
            "target_accuracy": MODEL_TARGET_ACCURACY,
            "status": "NOT EVALUATED",
        }

    errors = [
        safe_float(pred) - safe_float(actual)
        for pred, actual in pairs
    ]

    absolute_errors = [
        abs(error)
        for error in errors
    ]

    squared_errors = [
        error ** 2
        for error in errors
    ]

    mae = mean(
        absolute_errors
    )

    rmse = sqrt(
        mean(
            squared_errors
        )
    )

    actual_mean = mean(
        abs(
            safe_float(actual)
        )
        for _, actual in pairs
    )

    if actual_mean > 0:

        accuracy = clamp(
            100
            - (
                mae
                / actual_mean
                * 100
            )
        )

    else:

        accuracy = 100.0 if mae == 0 else 0.0

    return {
        "accuracy": round(
            accuracy,
            2,
        ),
        "mae": round(
            mae,
            4,
        ),
        "rmse": round(
            rmse,
            4,
        ),
        "target_accuracy": MODEL_TARGET_ACCURACY,
        "status": (
            "TARGET REACHED"
            if accuracy >= MODEL_TARGET_ACCURACY
            else "TARGET NOT YET REACHED"
        ),
        "sample_count": len(
            pairs
        ),
    }


# ============================================================
# COMPLETE INTELLIGENCE PIPELINE
# ============================================================

def run_airguard_intelligence(
    current: Dict[str, Any],
    history: Optional[List[Dict[str, Any]]] = None,
    routes: Optional[List[Dict[str, Any]]] = None,
    time_options: Optional[List[Dict[str, Any]]] = None,
    destination: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:

    history = history or []

    current = normalize_reading(
        current
    )

    environment = analyze_environment(
        current
    )

    accumulation = calculate_exposure_accumulation(
        history
    )

    fingerprint = calculate_exposure_fingerprint(
        history
    )

    anomaly = detect_exposure_anomaly(
        current,
        history,
    )

    source = detect_likely_pollution_source(
        current
    )

    contributions = calculate_pollutant_contributions(
        current
    )

    forecast = calculate_exposure_forecast(
        history + [current],
        6,
    )

    better_window = calculate_better_time_window(
        history
    )

    indoor = calculate_indoor_intelligence(
        current
    )

    travel = generate_travel_recommendation(
        current=current,
        routes=routes,
        time_options=time_options,
        destination=destination,
    )

    decision = generate_decision_summary(
        current=current,
        reliability=environment[
            "reliability"
        ],
        anomaly=anomaly,
        source=source,
        forecast=forecast,
        better_window=better_window,
    )

    return {
        "success": True,

        "environment": environment,

        "exposure": {
            "score": environment[
                "exposure_score"
            ],
            "status": environment[
                "exposure_status"
            ],
            "accumulation": accumulation,
            "fingerprint": fingerprint,
            "trend": calculate_exposure_trend(
                history + [current]
            ),
        },

        "pollution": {
            "source": source,
            "contributions": contributions,
            "anomaly": anomaly,
        },

        "prediction": {
            "forecast": forecast,
            "better_time_window": better_window,
        },

        "travel": travel,

        "indoor": indoor,

        "decision": decision,

        "system_flow": [
            "SENSE",
            "VALIDATE",
            "UNDERSTAND",
            "DETECT",
            "PREDICT",
            "SIMULATE",
            "COMPARE",
            "DECIDE",
            "ACT",
        ],
    }