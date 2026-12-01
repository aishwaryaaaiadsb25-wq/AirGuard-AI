# AirGuard AI

Flask-based environmental exposure dashboard.

## Run on Windows

1. Open Command Prompt in this project folder.
2. Create and activate a virtual environment:

   ```bat
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. Install dependencies:

   ```bat
   python -m pip install -r requirements.txt
   ```
4. Start the dashboard:

   ```bat
   python app.py
   ```
5. Open `http://127.0.0.1:5000`.

## Data and score notes

- `data/airguard.db` is the project's SQLite data store and is included to preserve the submitted readings.
- The displayed Exposure/Pollution Score is AirGuard's project-defined score on a 0–100 scale. It is **not an official AQI and is not a medical measurement**.
- Sensor readings are stored with their source metadata. A software/API reading does not prove that a physical sensor is connected.
- Indoor purifier and ventilation guidance uses project thresholds and is advisory, not a guarantee of indoor safety.

## Dashboard updates in this revision

- Removed the requested Exposure Trend, Exposure Anomaly, WHY This Exposure, Source Intelligence and Event Memory panels.
- Pollution Intelligence now focuses on Pollution Score, Pollution Events and Sensors, with recent event records.
- Prediction & Simulation and Environment sections were retained.
- Smart Decisions wording and card styling were refined.
- Indoor Air, ventilation/fan guidance and Air Purifier Optimization are retained and now populate from the latest reading.
- Personal Exposure History was reduced to a navigable Exposure Calendar.
- Fixed exposure score fallback, accumulation/budget mapping, fingerprint average fields, monitoring-duration display, and calendar API field mapping.

## Known source gap

The submitted project did not contain a Parking Model page, route or implementation. This revision does not invent a parking feature or replace existing functionality with a placeholder.

## Included data snapshot

The database included in the uploaded ZIP contains saved readings through **23 October 2026**. These are historical records, not a guarantee of today's conditions. The browser's live refresh needs location permission and a successful Open-Meteo request; if live refresh fails, the dashboard can fall back to the last stored record. The latest saved record is marked as software/API data and does not indicate a connected physical sensor.

The project can accept a physical sensor reading through `POST /api/sensor-data`; the sensor firmware/device must be configured to send calibrated values and source/device metadata.
