/* =====================================================
   GLOBAL STATE
===================================================== */

let exposureChartInstance = null;
let predictionChartInstance = null;

let latestReadingCache = null;
let timelineCache = [];
let calendarCache = [];


/* =====================================================
   REAL-TIME LOCATION + AIR-QUALITY DATA
===================================================== */

let currentLocationState = null;
let currentLocationPromise = null;


function getCurrentBrowserLocation() {

    return new Promise((resolve, reject) => {

        if (!navigator.geolocation) {
            reject(
                new Error(
                    "Geolocation is not supported by this browser."
                )
            );
            return;
        }

        navigator.geolocation.getCurrentPosition(
            position => resolve(position),

            error => {

                if (error.code === 1) {
                    reject(
                        new Error(
                            "Location permission was denied."
                        )
                    );

                } else if (error.code === 2) {
                    reject(
                        new Error(
                            "Current location is unavailable."
                        )
                    );

                } else if (error.code === 3) {
                    reject(
                        new Error(
                            "Location request timed out."
                        )
                    );

                } else {
                    reject(
                        new Error(
                            "Unable to determine the current location."
                        )
                    );
                }
            },

            {
                enableHighAccuracy: true,
                timeout: 15000,
                maximumAge: 60000
            }
        );
    });
}


function updateCurrentLocationUI(latitude, longitude) {

    const coordinateText =
        `${latitude.toFixed(5)}, ${longitude.toFixed(5)}`;

    setText(
        "locationText",
        "Current GPS location"
    );

    setText(
        "environmentLocation",
        coordinateText
    );
}


function setLocationUnavailableUI(message) {

    setText(
        "locationText",
        "Location unavailable"
    );

    setText(
        "environmentLocation",
        "Location unavailable"
    );

    setText(
        "environmentStatus",
        message
    );

    setText(
        "exposureStatus",
        "Waiting for location"
    );

    setText(
        "exposureMessage",
        message
    );
}


async function fetchRealAirQuality(latitude, longitude) {

    const airUrl =
        "https://air-quality-api.open-meteo.com/v1/air-quality" +
        `?latitude=${encodeURIComponent(latitude)}` +
        `&longitude=${encodeURIComponent(longitude)}` +
        "&current=pm10,pm2_5,carbon_monoxide,carbon_dioxide," +
        "nitrogen_dioxide,ozone,sulphur_dioxide" +
        "&timezone=auto";

    const weatherUrl =
        "https://api.open-meteo.com/v1/forecast" +
        `?latitude=${encodeURIComponent(latitude)}` +
        `&longitude=${encodeURIComponent(longitude)}` +
        "&current=temperature_2m,relative_humidity_2m" +
        "&timezone=auto";

    const [
        airResponse,
        weatherResponse
    ] = await Promise.all([
        fetch(
            airUrl,
            {
                cache: "no-store"
            }
        ),

        fetch(
            weatherUrl,
            {
                cache: "no-store"
            }
        )
    ]);

    if (!airResponse.ok) {
        throw new Error(
            "The live air-quality service is unavailable."
        );
    }

    if (!weatherResponse.ok) {
        throw new Error(
            "The live weather service is unavailable."
        );
    }

    const airData =
        await airResponse.json();

    const weatherData =
        await weatherResponse.json();

    if (!airData.current) {
        throw new Error(
            "No current air-quality reading was returned for this location."
        );
    }

    if (!weatherData.current) {
        throw new Error(
            "No current temperature or humidity reading was returned for this location."
        );
    }

    const air =
        airData.current;

    const weather =
        weatherData.current;

    return {

        timestamp:
            new Date().toISOString(),

        location:
            `GPS (${latitude.toFixed(5)}, ${longitude.toFixed(5)})`,

        latitude:
            latitude,

        longitude:
            longitude,

        pm25:
            air.pm2_5 ?? null,

        pm10:
            air.pm10 ?? null,

        co:
            air.carbon_monoxide ?? null,

        co2:
            air.carbon_dioxide ?? null,

        no2:
            air.nitrogen_dioxide ?? null,

        o3:
            air.ozone ?? null,

        so2:
            air.sulphur_dioxide ?? null,

        temperature:
            weather.temperature_2m ?? null,

        humidity:
            weather.relative_humidity_2m ?? null,

        data_source:
            "software",

        source_type:
            "software",

        hardware_connected:
            false,

        location_accuracy:
            currentLocationState?.accuracy ?? null
    };
}


async function saveLiveReading(reading) {

    const response =
        await fetch(
            "/api/sensor-data",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                        "application/json"
                },

                body:
                    JSON.stringify(reading)
            }
        );

    if (!response.ok) {
        throw new Error(
            "AirGuard AI could not store the live reading."
        );
    }

    const data =
        await response.json();

    if (!data.success) {
        throw new Error(
            data.message ||
            "AirGuard AI rejected the live environmental reading."
        );
    }

    return data;
}


async function ensureCurrentLocationData() {

    if (currentLocationPromise) {
        return currentLocationPromise;
    }

    currentLocationPromise =
        (async function () {

            try {

                const position =
                    await getCurrentBrowserLocation();

                currentLocationState = {

                    latitude:
                        position.coords.latitude,

                    longitude:
                        position.coords.longitude,

                    accuracy:
                        position.coords.accuracy
                };

                updateCurrentLocationUI(
                    currentLocationState.latitude,
                    currentLocationState.longitude
                );

                const reading =
                    await fetchRealAirQuality(
                        currentLocationState.latitude,
                        currentLocationState.longitude
                    );

                await saveLiveReading(reading);

                return reading;

            } catch (error) {

                console.error(
                    "Real location / air-quality error:",
                    error
                );

                setLocationUnavailableUI(
                    error.message ||
                    "Live location or air-quality data is unavailable."
                );

                throw error;
            }

        })();

    try {
        return await currentLocationPromise;

    } finally {
        currentLocationPromise = null;
    }
}


/* =====================================================
   SECTION NAVIGATION
===================================================== */

function showSection(sectionId, button) {

    const sections =
        document.querySelectorAll(
            ".dashboard-section"
        );

    sections.forEach(section => {
        section.classList.remove("active");
    });

    const selectedSection =
        document.getElementById(sectionId);

    if (selectedSection) {
        selectedSection.classList.add("active");
    }

    const buttons =
        document.querySelectorAll(
            ".nav-button"
        );

    buttons.forEach(navButton => {
        navButton.classList.remove("active");
    });

    if (button) {
        button.classList.add("active");
    }

    updatePageHeading(sectionId);

    loadSectionData(sectionId);
}


/* =====================================================
   PAGE HEADING
===================================================== */

function updatePageHeading(sectionId) {

    const title =
        document.getElementById("pageTitle");

    const subtitle =
        document.getElementById("pageSubtitle");

    const headings = {

        environment: [
            "Your Air, Understood.",
            "Monitor the environment around you in real time."
        ],

        exposure: [
            "Understand Your Exposure.",
            "Turn environmental readings into a personal exposure story."
        ],

        pollution: [
            "Detect Pollution Patterns.",
            "Identify unusual environmental events and possible source patterns."
        ],

        prediction: [
            "Look Ahead.",
            "Explore possible future exposure and what-if scenarios."
        ],

        decisions: [
            "Make Smarter Decisions.",
            "Turn environmental intelligence into practical actions."
        ],

        indoor: [
            "Understand Indoor Air.",
            "Use environmental signals to reason about indoor conditions."
        ],

        "history-section": [
            "Your Environmental Journey.",
            "Review how your exposure has changed over time."
        ]
    };

    const heading =
        headings[sectionId];

    if (heading) {

        if (title) {
            title.textContent = heading[0];
        }

        if (subtitle) {
            subtitle.textContent = heading[1];
        }
    }
}


/* =====================================================
   SECTION DATA LOADER
===================================================== */

function loadSectionData(sectionId) {

    if (sectionId === "environment") {

        loadLatestReading();
        loadSensorHealth();
    }

    if (sectionId === "exposure") {

        loadLatestReading();
        loadMonitoringDuration();
        loadAccumulation();
        loadFingerprint();
    }

    if (sectionId === "pollution") {

        loadPollutionScore();
        loadPollutionEvents();
        loadSensorHealth();
    }

    if (sectionId === "prediction") {
        loadPrediction();
    }

    if (sectionId === "decisions") {
        loadDecisionSummary();
    }

    if (sectionId === "indoor") {
        loadIndoorIntelligence();
    }

    if (sectionId === "history-section") {
        loadExposureCalendar();
    }
}


/* =====================================================
   REFRESH
===================================================== */

async function refreshDashboard() {

    const activeSection =
        document.querySelector(
            ".dashboard-section.active"
        );

    if (!activeSection) {
        return;
    }

    await loadSectionData(
        activeSection.id
    );
}


/* =====================================================
   LATEST READING
===================================================== */

async function loadLatestReading() {

    try {

        await ensureCurrentLocationData();

        const response =
            await fetch(
                "/api/latest-reading",
                {
                    cache: "no-store"
                }
            );

        const data =
            await response.json();

        if (
            !data.success ||
            !data.reading
        ) {
            return;
        }

        const reading =
            data.reading;

        latestReadingCache =
            reading;

        setText(
            "pm25Value",
            formatNumber(reading.pm25)
        );

        setText(
            "pm10Value",
            formatNumber(reading.pm10)
        );

        setText(
            "coValue",
            formatNumber(reading.co)
        );

        setText(
            "co2Value",
            formatNumber(reading.co2)
        );

        setText(
            "temperatureValue",
            formatNumber(reading.temperature)
        );

        setText(
            "humidityValue",
            formatNumber(reading.humidity)
        );

        const scoreValue = Number(reading.exposure_score);
        const scoreIsValid = Number.isFinite(scoreValue);

        setText(
            "exposureScore",
            scoreIsValid ? scoreValue.toFixed(0) : "--"
        );

        setText(
            "exposureScore2",
            scoreIsValid ? scoreValue.toFixed(0) : "--"
        );

        setText(
            "exposureMetric",
            formatNumber(reading.exposure_score)
        );

        setText(
            "exposureStatus",
            reading.exposure_status ||
            "Unknown"
        );

        setText(
            "environmentStatus",
            reading.exposure_status ||
            "Data available"
        );

        setText(
            "exposureMessage",
            scoreIsValid ? createExposureMessage(scoreValue) : "Exposure score unavailable"
        );

        if (scoreIsValid) {
            updateScoreBar(scoreValue);
        }

        updateIndoorFromReading(reading);

        populateSimulationInputs(reading);

        const relevance =
            await fetch(
                "/api/health-relevance",
                {
                    cache: "no-store"
                }
            );

        if (relevance.ok) {

            const relevanceData =
                await relevance.json();

            updateHealthRelevance(
                relevanceData
            );
        }

    } catch (error) {

        console.error(
            "Latest reading error:",
            error
        );
    }
}


/* =====================================================
   GENERIC API HELPERS
===================================================== */

async function getJSON(url) {

    const response =
        await fetch(
            url,
            {
                cache: "no-store"
            }
        );

    if (!response.ok) {

        throw new Error(
            `Request failed: ${response.status}`
        );
    }

    return await response.json();
}


function number(value, fallback = 0) {

    const parsed =
        Number(value);

    return Number.isFinite(parsed)
        ? parsed
        : fallback;
}


function text(value, fallback = "") {

    if (
        value === null ||
        value === undefined ||
        value === ""
    ) {
        return fallback;
    }

    return String(value);
}


function set(id, value) {

    const element =
        document.getElementById(id);

    if (!element) {
        return;
    }

    element.textContent =
        value;
}


function setText(id, value) {

    set(id, value);
}


function setWidth(id, value) {

    const element =
        document.getElementById(id);

    if (!element) {
        return;
    }

    const safeValue =
        Math.max(
            0,
            Math.min(
                100,
                number(value)
            )
        );

    element.style.width =
        `${safeValue}%`;
}


/* =====================================================
   SENSOR HEALTH + DATA RELIABILITY
===================================================== */

async function loadSensorHealth() {

    try {

        const data =
            await getJSON(
                "/api/sensor-health"
            );

        if (!data.success) {
            return;
        }

        /*
         * Backend structure:
         *
         * data.health_score
         * data.reliability
         * data.data_reliability
         * data.reliability_score
         * data.sensor_health.*
         */

        const sensorHealth =
            data.sensor_health || {};

        const reliabilityObject =
            data.data_reliability &&
            typeof data.data_reliability === "object"
                ? data.data_reliability
                : {};

        const reliabilityNested =
            data.reliability &&
            typeof data.reliability === "object"
                ? data.reliability
                : {};

        const health =
            number(
                data.health_score ??
                data.score ??
                sensorHealth.health_score ??
                sensorHealth.score ??
                0
            );

        const reliability =
            number(
                reliabilityObject.data_reliability ??
                reliabilityObject.reliability_score ??
                reliabilityObject.reliability ??
                reliabilityObject.data_completeness ??
                data.reliability_score ??
                (
                    typeof data.data_reliability === "number"
                        ? data.data_reliability
                        : null
                ) ??
                reliabilityNested.data_reliability ??
                reliabilityNested.reliability_score ??
                reliabilityNested.reliability ??
                (
                    typeof data.reliability === "number"
                        ? data.reliability
                        : null
                ) ??
                sensorHealth.data_reliability ??
                sensorHealth.reliability_score ??
                sensorHealth.reliability ??
                sensorHealth.data_completeness ??
                0
            );

        const healthStatus =
            text(
                sensorHealth.status ??
                data.status ??
                data.health_status,
                health >= 80
                    ? "HEALTHY"
                    : health >= 60
                        ? "CHECK REQUIRED"
                        : "ATTENTION REQUIRED"
            );

        const reliabilityStatus =
            text(
                reliabilityObject.reliability_status ??
                reliabilityObject.status ??
                reliabilityNested.reliability_status ??
                reliabilityNested.status ??
                sensorHealth.reliability_status ??
                "UNKNOWN"
            );

        set(
            "sensorHealth",
            Math.round(health)
        );

        set(
            "sensorHealth2",
            Math.round(health)
        );

        set(
            "sensorHealthText",
            healthStatus
        );

        set(
            "sensorHealthText2",
            `Data quality: ${healthStatus}`
        );

        /*
         * IMPORTANT:
         * Reliability is independent from sensor health.
         *
         * Backend currently returns 100%.
         * Therefore the dashboard must also show 100%.
         */

        setWidth(
            "reliabilityBar",
            reliability
        );

        set(
            "reliability",
            `${Math.round(reliability)}%`
        );

        /*
         * If your HTML has an additional reliability
         * status element, update it when available.
         */

        set(
            "reliabilityStatus",
            reliabilityStatus
        );

        set(
            "dataReliability",
            `${Math.round(reliability)}%`
        );

        set(
            "dataReliabilityValue",
            Math.round(reliability)
        );

    } catch (error) {

        console.error(
            "Sensor health error:",
            error
        );
    }
}


/* =====================================================
   EXPOSURE TIMELINE
===================================================== */

async function loadExposureTimeline() {

    try {

        const data =
            await getJSON(
                "/api/exposure-timeline"
            );

        if (!data.success) {
            return;
        }

        timelineCache =
            data.timeline ||
            data.history ||
            [];

        renderExposureChart(
            timelineCache
        );

        renderTimeline(
            "historyTimeline",
            timelineCache
        );

    } catch (error) {

        console.error(
            "Exposure timeline error:",
            error
        );
    }
}


/* =====================================================
   EXPOSURE CHART
===================================================== */

function renderExposureChart(timeline) {

    const canvas =
        document.getElementById(
            "exposureChart"
        );

    const empty =
        document.getElementById(
            "exposureChartEmpty"
        );

    if (
        !canvas ||
        typeof Chart === "undefined"
    ) {
        return;
    }

    if (exposureChartInstance) {

        exposureChartInstance.destroy();

        exposureChartInstance = null;
    }

    const rows =
        Array.isArray(timeline)
            ? timeline.filter(
                item =>
                    Number.isFinite(
                        Number(
                            item.exposure_score
                        )
                    )
            )
            : [];

    if (!rows.length) {

        canvas.style.display =
            "none";

        if (empty) {
            empty.style.display =
                "flex";
        }

        return;
    }

    canvas.style.display =
        "block";

    if (empty) {
        empty.style.display =
            "none";
    }

    const labels =
        rows.map(
            (item, index) => {

                if (!item.timestamp) {
                    return `Reading ${index + 1}`;
                }

                const d =
                    new Date(
                        item.timestamp
                    );

                if (
                    Number.isNaN(
                        d.getTime()
                    )
                ) {
                    return `Reading ${index + 1}`;
                }

                return d.toLocaleTimeString(
                    [],
                    {
                        hour: "2-digit",
                        minute: "2-digit"
                    }
                );
            }
        );

    const scores =
        rows.map(
            item =>
                Math.max(
                    0,
                    Math.min(
                        100,
                        number(
                            item.exposure_score
                        )
                    )
                )
        );

    exposureChartInstance =
        new Chart(
            canvas,
            {
                type: "line",

                data: {

                    labels,

                    datasets: [{

                        label:
                            "Exposure Score",

                        data:
                            scores,

                        borderWidth:
                            3,

                        tension:
                            0.35,

                        fill:
                            true,

                        pointRadius:
                            scores.length > 20
                                ? 2
                                : 4,

                        pointHoverRadius:
                            7
                    }]
                },

                options: {

                    responsive:
                        true,

                    maintainAspectRatio:
                        false,

                    interaction: {

                        intersect:
                            false,

                        mode:
                            "index"
                    },

                    scales: {

                        y: {

                            min:
                                0,

                            max:
                                100
                        }
                    }
                }
            }
        );
}


/* =====================================================
   MONITORING DURATION
===================================================== */

async function loadMonitoringDuration() {
    try {
        const data = await getJSON("/api/exposure-monitoring-duration");
        if (!data.success) return;

        const hours = data.duration_hours;
        const count = Number(data.reading_count || 0);
        const display = count < 2 || hours === null || !Number.isFinite(Number(hours))
            ? "Awaiting readings"
            : `${Number(hours).toFixed(1)} hrs`;

        set("monitoringDuration", display);
    } catch (error) {
        console.error("Monitoring duration error:", error);
        set("monitoringDuration", "--");
    }
}

/* =====================================================
   EXPOSURE ACCUMULATION
===================================================== */

async function loadAccumulation() {
    try {
        const data = await getJSON("/api/exposure-accumulation");
        if (!data.success) return;

        const result = data.accumulation || {};
        const used = Number(result.budget_used);
        const remaining = Number(result.budget_remaining);

        if (!Number.isFinite(used) || !Number.isFinite(remaining) ||
            Number(result.reading_count || 0) < 2) {
            set("accumulation", "--");
            set("budget", "--");
            setWidth("accumulationBar", 0);
            return;
        }

        set("accumulation", `${Math.round(used)}`);
        set("budget", `${Math.round(remaining)}`);
        setWidth("accumulationBar", used);
    } catch (error) {
        console.error("Exposure accumulation error:", error);
        set("accumulation", "--");
        set("budget", "--");
    }
}

/* =====================================================
   EXPOSURE FINGERPRINT
===================================================== */

async function loadFingerprint() {
    try {
        const data = await getJSON("/api/exposure-fingerprint");
        if (!data.success) return;

        const fp = data.fingerprint || {};
        const formatMeasured = (value, digits) => {
            if (value === null || value === undefined || !Number.isFinite(Number(value))) return "N/A";
            return Number(value).toFixed(digits);
        };

        set("dominantPollutant", text(fp.dominant_pollutant, "N/A"));
        set("avgPm25", formatMeasured(fp.average_pm25, 1));
        set("avgPm10", formatMeasured(fp.average_pm10, 1));
        set("avgCo", formatMeasured(fp.average_co, 2));
        set("avgCo2", formatMeasured(fp.average_co2, 0));
        set("fingerprintPattern", text(fp.exposure_pattern, "Not enough readings to establish a pattern."));
    } catch (error) {
        console.error("Fingerprint error:", error);
    }
}

/* =====================================================
   ANOMALY
===================================================== */

async function loadAnomaly() {

    try {

        const data =
            await getJSON(
                "/api/exposure-anomaly"
            );

        if (!data.success) {
            return;
        }

        const anomaly =
            data.anomaly || {};

        const message =
            anomaly.description ||
            anomaly.message ||
            (
                anomaly.is_anomaly
                    ? "Unusual exposure pattern detected."
                    : "No unusual exposure pattern detected."
            );

        set(
            "anomalyText",
            message
        );

    } catch (error) {

        console.error(
            "Anomaly error:",
            error
        );
    }
}


/* =====================================================
   WHY EXPOSURE
===================================================== */

async function loadWhyExposure() {

    try {

        const data =
            await getJSON(
                "/api/pollutant-contributions"
            );

        if (!data.success) {
            return;
        }

        const contributions =
            data.contributions || {};

        const container =
            document.getElementById(
                "whyExposure"
            );

        if (!container) {
            return;
        }

        const entries =
            Object.entries(
                contributions
            );

        if (!entries.length) {

            container.textContent =
                "No pollutant contribution data available.";

            return;
        }

        entries.sort(
            (a, b) =>
                number(b[1]) -
                number(a[1])
        );

        const top =
            entries[0];

        container.textContent =
            `${top[0]} is currently the largest contributor to your exposure score.`;

    } catch (error) {

        console.error(
            "Why exposure error:",
            error
        );
    }
}


/* =====================================================
   POLLUTION SOURCE
===================================================== */

async function loadPollutionSource() {

    try {

        const data =
            await getJSON(
                "/api/pollution-source"
            );

        if (!data.success) {
            return;
        }

        const source =
            data.source || {};

        set(
            "pollutionSource",
            source.source ||
            source.likely_source ||
            source.name ||
            "Unknown"
        );

    } catch (error) {

        console.error(
            "Pollution source error:",
            error
        );
    }
}


/* =====================================================
   POLLUTION EVENTS
===================================================== */

async function loadPollutionScore() {
    try {
        const data = await getJSON("/api/latest-reading");
        if (!data.success || !data.reading) {
            set("pollutionScore", "--");
            set("pollutionScoreStatus", "Waiting for valid readings");
            return;
        }
        const reading = data.reading;
        const score = Number(reading.exposure_score);
        if (!Number.isFinite(score)) {
            set("pollutionScore", "--");
            set("pollutionScoreStatus", "Score unavailable");
            return;
        }
        set("pollutionScore", Math.round(score));
        set("pollutionScoreStatus", text(reading.exposure_status, "Project score / 100"));
    } catch (error) {
        console.error("Pollution score error:", error);
        set("pollutionScore", "--");
        set("pollutionScoreStatus", "Data unavailable");
    }
}

async function loadPollutionEvents() {

    try {

        const data =
            await getJSON(
                "/api/pollution-event-history"
            );

        if (!data.success) {
            return;
        }

        const events =
            data.events || data.history || [];

        set("pollutionEventCount", events.length);

        const container =
            document.getElementById(
                "pollutionEvents"
            );

        if (!container) {
            return;
        }

        container.innerHTML = "";

        if (!events.length) {

            container.textContent =
                "No pollution events detected.";

            return;
        }

        events.forEach(event => {

            const item =
                document.createElement(
                    "div"
                );

            item.className =
                "event-item";

            item.textContent =
                `${event.event_type || "Pollution Event"} — ${event.description || "Event detected."}`;

            container.appendChild(
                item
            );
        });

    } catch (error) {

        console.error(
            "Pollution events error:",
            error
        );
    }
}


/* =====================================================
   PREDICTION
===================================================== */

async function loadPrediction() {

    try {

        const [
            forecastData,
            windowData
        ] =
            await Promise.all([

                getJSON(
                    "/api/exposure-forecast"
                ),

                getJSON(
                    "/api/better-time-window"
                )
            ]);

        if (forecastData.success) {

            renderPrediction(
                forecastData.forecast
            );
        }

        if (windowData.success) {

            const betterWindow =
                windowData.better_window ||
                {};

            set(
                "betterTimeWindow",
                betterWindow.recommendation ||
                betterWindow.message ||
                "No better window identified yet."
            );
        }

    } catch (error) {

        console.error(
            "Prediction error:",
            error
        );
    }
}


/* =====================================================
   PREDICTION CHART
===================================================== */

function renderPrediction(forecast) {

    const canvas =
        document.getElementById(
            "predictionChart"
        );

    if (
        !canvas ||
        typeof Chart === "undefined"
    ) {
        return;
    }

    if (predictionChartInstance) {

        predictionChartInstance.destroy();

        predictionChartInstance = null;
    }

    const rows =
        Array.isArray(forecast)
            ? forecast
            : (
                forecast?.points ||
                forecast?.forecast ||
                []
            );

    if (!rows.length) {
        return;
    }

    const labels =
        rows.map(
            (item, index) =>
                item.time ||
                item.timestamp ||
                `+${index + 1}`
        );

    const values =
        rows.map(
            item =>
                number(
                    item.exposure_score ??
                    item.score ??
                    item.predicted_score ??
                    0
                )
        );

    predictionChartInstance =
        new Chart(
            canvas,
            {
                type: "line",

                data: {

                    labels,

                    datasets: [{

                        label:
                            "Predicted Exposure",

                        data:
                            values,

                        borderWidth:
                            3,

                        tension:
                            0.35,

                        fill:
                            true
                    }]
                },

                options: {

                    responsive:
                        true,

                    maintainAspectRatio:
                        false
                }
            }
        );
}


/* =====================================================
   DECISION SUMMARY
===================================================== */

async function loadDecisionSummary() {
    try {
        if (!latestReadingCache) await loadLatestReading();

        const data = await getJSON("/api/decision-summary");
        const decision = data && data.success ? (data.decision || data.data || {}) : {};
        const scoreValue = Number(latestReadingCache?.exposure_score);
        const validScore = Number.isFinite(scoreValue);
        const score = validScore ? scoreValue : null;

        let level = "Awaiting data";
        let description = "A valid environmental reading is needed before generating a recommendation.";
        let actionTitle = "Monitoring";
        let actionDescription = "Continue collecting valid readings; recommendations will update from the available data.";

        if (score !== null) {
            if (score >= 75) {
                level = "High signal";
                description = "The project exposure score is elevated.";
                actionTitle = "Reduce exposure where practical";
                actionDescription = "Consider a lower-pollution time or location and keep monitoring.";
            } else if (score >= 50) {
                level = "Moderate signal";
                description = "The project exposure score is in its moderate range.";
                actionTitle = "Choose a better window";
                actionDescription = "Compare current conditions with a later or nearby lower-score option.";
            } else {
                level = "Lower signal";
                description = "The current project exposure score is relatively low.";
                actionTitle = "Keep monitoring";
                actionDescription = "Continue monitoring and compare changes over time.";
            }
        }

        set("decisionLevel", text(decision.level || decision.status, level));
        set("decisionText", text(decision.summary || decision.message, description));
        set("actionTitle", actionTitle);
        set("actionDescription", actionDescription);
        set("decisionTime", score === null ? "Awaiting data" : (score >= 50 ? "Compare next window" : "Current window"));
        set("decisionLocation", "Compare nearby locations");

        if (typeof loadHealthRelevance === "function") loadHealthRelevance();
    } catch (error) {
        console.error("Decision summary error:", error);
        set("decisionLevel", "Unavailable");
        set("decisionText", "Decision guidance could not be loaded.");
    }
}

/* =====================================================
   INDOOR INTELLIGENCE
===================================================== */

async function loadIndoorIntelligence() {

    try {

        if (latestReadingCache) {

            updateIndoorFromReading(
                latestReadingCache
            );

            return;
        }

        const data =
            await getJSON(
                "/api/latest-reading"
            );

        if (
            data.success &&
            data.reading
        ) {

            updateIndoorFromReading(
                data.reading
            );
        }

    } catch (error) {

        console.error(
            "Indoor intelligence error:",
            error
        );
    }
}


function updateIndoorFromReading(reading) {
    if (!reading) return;

    const measured = value => value === null || value === undefined || value === "" ||
        !Number.isFinite(Number(value)) ? null : Number(value);
    const co2 = measured(reading.co2);
    const pm25 = measured(reading.pm25);
    const humidity = measured(reading.humidity);
    const temperature = measured(reading.temperature);

    set("indoorCo2", co2 === null ? "N/A" : `${co2.toFixed(0)} ppm`);
    set("indoorHumidity", humidity === null ? "N/A" : `${humidity.toFixed(1)} %`);
    set("indoorTemperature", temperature === null ? "N/A" : `${temperature.toFixed(1)} °C`);

    if (co2 === null && pm25 === null) {
        set("indoorStatus", "Awaiting readings");
        set("ventilationStatus", "N/A");
        set("fanRecommendation", "Awaiting data");
        set("purifierTitle", "Awaiting particulate data");
        set("purifierRecommendation", "A valid indoor PM2.5 reading is needed before suggesting purifier operation.");
        return;
    }

    // Project guidance thresholds only; these are not official indoor-health limits.
    let indoorStatus = "Within project range";
    let ventilation = "Monitor";
    let fan = "Normal airflow";

    if (co2 !== null && co2 >= 1500) {
        indoorStatus = "Ventilation signal elevated";
        ventilation = "Increase fresh-air check";
        fan = "Review airflow";
    } else if (co2 !== null && co2 >= 1000) {
        indoorStatus = "Ventilation may need review";
        ventilation = "Check ventilation";
        fan = "Consider airflow";
    } else if (pm25 !== null && pm25 >= 15) {
        indoorStatus = "Particulate signal elevated";
        ventilation = "Check indoor/outdoor conditions";
        fan = "Monitor before increasing airflow";
    }

    set("indoorStatus", indoorStatus);
    set("ventilationStatus", ventilation);
    set("fanRecommendation", fan);

    if (pm25 !== null && pm25 >= 15) {
        set("purifierTitle", "Particulate reduction may help");
        set("purifierRecommendation", `PM2.5 is ${pm25.toFixed(1)} µg/m³. If an air purifier is available, check its filter and use its recommended setting; reassess with a fresh reading.`);
    } else if (pm25 !== null) {
        set("purifierTitle", "No elevated PM2.5 signal");
        set("purifierRecommendation", `PM2.5 is ${pm25.toFixed(1)} µg/m³ in the latest data. Keep the purifier in its normal mode if you use one, and continue monitoring.`);
    } else {
        set("purifierTitle", "PM2.5 reading unavailable");
        set("purifierRecommendation", "Purifier optimization needs a valid particulate reading.");
    }
}

/* =====================================================
   HISTORY
===================================================== */

async function loadHistory() {

    try {

        const data =
            await getJSON(
                "/api/exposure-history?limit=1000"
            );

        if (!data.success) {
            return;
        }

        const history =
            data.history || [];

        renderHistory(history);

        loadExposureCalendar();

    } catch (error) {

        console.error(
            "History error:",
            error
        );
    }
}


/* =====================================================
   EXPOSURE CALENDAR
===================================================== */

async function loadExposureCalendar() {

    try {

        const data =
            await getJSON(
                "/api/exposure-calendar"
            );

        if (!data.success) {
            return;
        }

        calendarCache =
            data.calendar || [];

        renderCalendar(
            calendarCache
        );

    } catch (error) {

        console.error(
            "Calendar error:",
            error
        );
    }
}


/* =====================================================
   HISTORY RENDER
===================================================== */

function renderHistory(history) {

    const container =
        document.getElementById(
            "historyTimeline"
        );

    if (!container) {
        return;
    }

    container.innerHTML = "";

    if (!history.length) {

        container.textContent =
            "No exposure history available.";

        return;
    }

    history.forEach(item => {

        const row =
            document.createElement(
                "div"
            );

        row.className =
            "history-item";

        const score =
            number(
                item.exposure_score
            );

        row.textContent =
            `${item.timestamp || "Unknown time"} — Exposure ${Math.round(score)}`;

        container.appendChild(
            row
        );
    });
}


/* =====================================================
   CALENDAR RENDER
===================================================== */

function renderCalendar(calendar) {
    const container = document.getElementById("exposureCalendar");
    if (!container) return;

    const rows = Array.isArray(calendar) ? calendar : [];
    const byDate = new Map();
    for (const row of rows) {
        if (!row || !row.date) continue;
        byDate.set(String(row.date), row);
    }

    const current = new Date();
    const hasCurrentMonth = rows.some(row => {
        const date = new Date(`${row.date}T12:00:00`);
        return date.getFullYear() === current.getFullYear() &&
            date.getMonth() === current.getMonth();
    });

    if (!calendarViewDate) {
        const latestDate = rows.map(row => new Date(`${row.date}T12:00:00`))
            .filter(date => !Number.isNaN(date.getTime()))
            .sort((a,b) => a-b)
            .pop();
        calendarViewDate = hasCurrentMonth || !latestDate
            ? new Date(current.getFullYear(), current.getMonth(), 1)
            : new Date(latestDate.getFullYear(), latestDate.getMonth(), 1);
    }

    const year = calendarViewDate.getFullYear();
    const month = calendarViewDate.getMonth();
    const monthLabel = document.getElementById("calendarMonth");
    if (monthLabel) {
        monthLabel.textContent = calendarViewDate.toLocaleDateString([], {
            month: "long", year: "numeric"
        });
    }

    const firstWeekday = new Date(year, month, 1).getDay();
    const totalDays = new Date(year, month + 1, 0).getDate();
    let markup = "";

    for (let blank = 0; blank < firstWeekday; blank++) {
        markup += '<div class="calendar-day calendar-day-empty" aria-hidden="true"></div>';
    }

    for (let day = 1; day <= totalDays; day++) {
        const dateKey = `${year}-${String(month + 1).padStart(2,"0")}-${String(day).padStart(2,"0")}`;
        const row = byDate.get(dateKey);
        const active = Boolean(row);
        const readings = Number(row?.reading_count);
        const avg = Number(row?.average_exposure);
        const detail = active
            ? `${readings} saved reading(s); average project score ${Number.isFinite(avg) ? avg.toFixed(1) : "N/A"}`
            : "No saved readings";
        markup += `<div class="calendar-day ${active ? "active" : ""}" title="${detail}">${day}</div>`;
    }

    container.innerHTML = markup;
}

let calendarViewDate = null;

function shiftExposureCalendar(months) {
    if (!calendarViewDate) calendarViewDate = new Date();
    calendarViewDate = new Date(
        calendarViewDate.getFullYear(),
        calendarViewDate.getMonth() + months,
        1
    );
    renderCalendar(calendarCache);
}

document.addEventListener("DOMContentLoaded", () => {
    const prev = document.getElementById("calendarPrev");
    const next = document.getElementById("calendarNext");
    if (prev) prev.addEventListener("click", () => shiftExposureCalendar(-1));
    if (next) next.addEventListener("click", () => shiftExposureCalendar(1));
});

/* =====================================================
   TIMELINE RENDER
===================================================== */

function renderTimeline(id, timeline) {

    const container =
        document.getElementById(id);

    if (!container) {
        return;
    }

    container.innerHTML = "";

    if (!timeline.length) {

        container.textContent =
            "No timeline data available.";

        return;
    }

    timeline.forEach(item => {

        const row =
            document.createElement(
                "div"
            );

        row.className =
            "timeline-item";

        row.textContent =
            `${item.timestamp || "Unknown"} — ${Math.round(number(item.exposure_score ?? item.score))}`;

        container.appendChild(
            row
        );
    });
}


/* =====================================================
   HEALTH RELEVANCE
===================================================== */

function updateHealthRelevance(data) {

    if (
        !data ||
        !data.success
    ) {
        return;
    }

    const result =
        data.health_relevance ||
        {};

    set(
        "healthRelevance",
        result.summary ||
        result.message ||
        "Environmental health relevance information is available."
    );
}


/* =====================================================
   EXPOSURE SCORE BAR
===================================================== */

function updateScoreBar(score) {

    const element =
        document.getElementById(
            "exposureScoreBar"
        );

    if (!element) {
        return;
    }

    const safeScore =
        Math.max(
            0,
            Math.min(
                100,
                number(score)
            )
        );

    element.style.width =
        `${safeScore}%`;
}


/* =====================================================
   EXPOSURE MESSAGE
===================================================== */

function createExposureMessage(score) {

    if (score >= 75) {

        return "Your current environmental exposure is high. Consider reducing exposure where practical.";
    }

    if (score >= 50) {

        return "Your current environmental exposure is moderate. Consider lower-exposure conditions when possible.";
    }

    return "Your current environmental exposure is relatively low.";
}


/* =====================================================
   SIMULATION
===================================================== */

function populateSimulationInputs(reading) {

    if (!reading) {
        return;
    }

    const duration =
        document.getElementById(
            "simulationDuration"
        );

    const multiplier =
        document.getElementById(
            "simulationMultiplier"
        );

    if (duration && !duration.value) {
        duration.value = "60";
    }

    if (multiplier && !multiplier.value) {
        multiplier.value = "1";
    }
}


async function calculateWhatIf(score) {

    const output =
        document.getElementById(
            "whatIfResult"
        );

    if (!output) {
        return;
    }

    output.textContent =
        `Current exposure score: ${Math.round(number(score))}`;
}


async function runWhatIf() {

    try {

        const duration =
            number(
                document.getElementById(
                    "simulationDuration"
                )?.value,
                60
            );

        const multiplier =
            number(
                document.getElementById(
                    "simulationMultiplier"
                )?.value,
                1
            );

        const data =
            await getJSON(
                `/api/what-if?duration_minutes=${encodeURIComponent(duration)}&exposure_multiplier=${encodeURIComponent(multiplier)}`
            );

        if (!data.success) {
            return;
        }

        const simulation =
            data.simulation || {};

        const output =
            document.getElementById(
                "whatIfResult"
            );

        if (output) {

            output.textContent =
                simulation.summary ||
                simulation.message ||
                `Projected exposure: ${number(
                    simulation.projected_score ??
                    simulation.score
                ).toFixed(1)}`;
        }

    } catch (error) {

        console.error(
            "What-if simulation error:",
            error
        );
    }
}


/* =====================================================
   FORMATTING
===================================================== */

function formatNumber(value) {

    const n =
        Number(value);

    if (!Number.isFinite(n)) {
        return "0";
    }

    return Number.isInteger(n)
        ? String(n)
        : n.toFixed(1);
}


/* =====================================================
   REFRESH TIMER
===================================================== */

let dashboardRefreshTimer = null;


function startDashboardRefresh() {

    if (dashboardRefreshTimer) {

        clearInterval(
            dashboardRefreshTimer
        );
    }

    dashboardRefreshTimer =
        setInterval(
            async () => {

                try {

                    await ensureCurrentLocationData();

                    await loadLatestReading();

                    await loadSensorHealth();

                } catch (error) {

                    console.error(
                        "Automatic dashboard refresh error:",
                        error
                    );
                }

            },
            300000
        );
}


/* =====================================================
   DOM CONTENT LOADED
===================================================== */

document.addEventListener(
    "DOMContentLoaded",
    async function () {

        try {

            await ensureCurrentLocationData();

        } catch (error) {

            console.error(
                "Initial location error:",
                error
            );
        }

        try {

            await loadLatestReading();

        } catch (error) {

            console.error(
                "Initial reading error:",
                error
            );
        }

        try {

            await loadSensorHealth();

        } catch (error) {

            console.error(
                "Initial sensor health error:",
                error
            );
        }

        startDashboardRefresh();
    }
);