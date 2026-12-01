/*
    AirGuard AI
    Real-Time Environmental Data Engine

    Flow:
    Browser GPS
        ↓
    Open-Meteo Air Quality API
        ↓
    Real PM2.5 / PM10 / CO / CO2 / NO2 / O3 / SO2 / AQI
        ↓
    Flask /api/sensor-data
        ↓
    AirGuard AI database + intelligence engine
        ↓
    Dashboard
*/

"use strict";

(function () {

    // =========================================================
    // CONFIGURATION
    // =========================================================

    const AIR_API =
        "https://air-quality-api.open-meteo.com/v1/air-quality";

    const WEATHER_API =
        "https://api.open-meteo.com/v1/forecast";

    const BACKEND_API =
        "/api/sensor-data";

    const LOCATION_TIMEOUT = 20000;

    const LOCATION_MAX_AGE = 0;


    // =========================================================
    // HELPERS
    // =========================================================

    function safeNumber(value, fallback = 0) {

        const number = Number(value);

        if (!Number.isFinite(number)) {
            return fallback;
        }

        return number;
    }


    function round(value, digits = 2) {

        const number = safeNumber(value, 0);

        return Number(number.toFixed(digits));
    }


    function setElement(id, value) {

        const element = document.getElementById(id);

        if (!element) {
            return;
        }

        element.textContent = value;
    }


    function setStatus(message) {

        console.log("[AirGuard AI]", message);

        const possibleIds = [
            "dataStatus",
            "liveStatus",
            "apiStatus",
            "locationStatus",
            "dataSource"
        ];

        for (const id of possibleIds) {

            const element = document.getElementById(id);

            if (element) {
                element.textContent = message;
                break;
            }
        }
    }


    function formatCoordinate(value) {

        return safeNumber(value).toFixed(5);
    }


    // =========================================================
    // BROWSER LOCATION
    // =========================================================

    function getBrowserLocation() {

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

                function (position) {

                    const latitude =
                        position.coords.latitude;

                    const longitude =
                        position.coords.longitude;

                    const accuracy =
                        position.coords.accuracy;


                    if (
                        !Number.isFinite(latitude) ||
                        !Number.isFinite(longitude)
                    ) {

                        reject(
                            new Error(
                                "Browser returned invalid coordinates."
                            )
                        );

                        return;
                    }


                    resolve({

                        latitude: latitude,

                        longitude: longitude,

                        accuracy: Number.isFinite(accuracy)
                            ? accuracy
                            : null

                    });

                },

                function (error) {

                    let message =
                        "Unable to get your location.";

                    if (error.code === 1) {

                        message =
                            "Location permission was denied.";

                    } else if (error.code === 2) {

                        message =
                            "Your location is currently unavailable.";

                    } else if (error.code === 3) {

                        message =
                            "Location request timed out.";
                    }


                    reject(
                        new Error(message)
                    );

                },

                {

                    enableHighAccuracy: true,

                    timeout: LOCATION_TIMEOUT,

                    maximumAge: LOCATION_MAX_AGE

                }

            );

        });

    }


    // =========================================================
    // OPEN-METEO AIR QUALITY
    // =========================================================

    async function getAirQuality(latitude, longitude) {

        const parameters = new URLSearchParams({

            latitude: latitude.toString(),

            longitude: longitude.toString(),

            current: [
                "pm10",
                "pm2_5",
                "carbon_monoxide",
                "carbon_dioxide",
                "nitrogen_dioxide",
                "ozone",
                "sulphur_dioxide",
                "european_aqi",
                "us_aqi"
            ].join(","),

            timezone: "auto"

        });


        const url =
            `${AIR_API}?${parameters.toString()}`;


        const response =
            await fetch(
                url,
                {
                    method: "GET",

                    cache: "no-store",

                    headers: {
                        "Accept": "application/json"
                    }
                }
            );


        if (!response.ok) {

            throw new Error(
                `Air-quality API failed: HTTP ${response.status}`
            );
        }


        const data =
            await response.json();


        if (!data.current) {

            throw new Error(
                "Air-quality API returned no current data."
            );
        }


        return data;
    }


    // =========================================================
    // OPEN-METEO WEATHER
    // =========================================================

    async function getWeather(latitude, longitude) {

        const parameters = new URLSearchParams({

            latitude: latitude.toString(),

            longitude: longitude.toString(),

            current: [
                "temperature_2m",
                "relative_humidity_2m"
            ].join(","),

            timezone: "auto"

        });


        const url =
            `${WEATHER_API}?${parameters.toString()}`;


        const response =
            await fetch(
                url,
                {
                    method: "GET",

                    cache: "no-store",

                    headers: {
                        "Accept": "application/json"
                    }
                }
            );


        if (!response.ok) {

            throw new Error(
                `Weather API failed: HTTP ${response.status}`
            );
        }


        const data =
            await response.json();


        if (!data.current) {

            throw new Error(
                "Weather API returned no current data."
            );
        }


        return data;
    }


    // =========================================================
    // BUILD REAL READING
    // =========================================================

    function buildReading(
        location,
        airData,
        weatherData
    ) {

        const air =
            airData.current || {};

        const weather =
            weatherData.current || {};


        const reading = {

            timestamp:
                air.time ||
                weather.time ||
                new Date().toISOString(),


            location:
                `${formatCoordinate(location.latitude)}, ${formatCoordinate(location.longitude)}`,


            latitude:
                location.latitude,


            longitude:
                location.longitude,


            location_accuracy:
                location.accuracy,


            // -----------------------------
            // Air pollutants
            // -----------------------------

            pm25:
                safeNumber(air.pm2_5),


            pm10:
                safeNumber(air.pm10),


            /*
                Open-Meteo provides CO in μg/m³.

                Approximate conversion:
                CO ppm ≈ μg/m³ / 1145
            */

            co:
                round(
                    safeNumber(
                        air.carbon_monoxide
                    ) / 1145,
                    3
                ),


            /*
                CO2 is returned directly when available.
            */

            co2:
                safeNumber(
                    air.carbon_dioxide
                ),


            no2:
                safeNumber(
                    air.nitrogen_dioxide
                ),


            o3:
                safeNumber(
                    air.ozone
                ),


            so2:
                safeNumber(
                    air.sulphur_dioxide
                ),


            // -----------------------------
            // Weather
            // -----------------------------

            temperature:
                safeNumber(
                    weather.temperature_2m
                ),


            humidity:
                safeNumber(
                    weather.relative_humidity_2m
                ),


            // -----------------------------
            // AQI from Open-Meteo
            // -----------------------------

            european_aqi:
                safeNumber(
                    air.european_aqi
                ),


            us_aqi:
                safeNumber(
                    air.us_aqi
                ),


            // -----------------------------
            // Source metadata
            // -----------------------------

            data_source:
                "open_meteo_cams",


            source_type:
                "software",


            source_label:
                "Open-Meteo / CAMS model data",


            hardware_connected:
                false,


            device_id:
                null

        };


        return reading;
    }


    // =========================================================
    // UPDATE DASHBOARD DIRECTLY
    // =========================================================

    function updateDashboard(reading) {

        // Location

        setElement(
            "locationText",
            `${formatCoordinate(reading.latitude)}, ${formatCoordinate(reading.longitude)}`
        );


        // PM2.5

        setElement(
            "pm25",
            round(reading.pm25, 1).toFixed(1)
        );


        // PM10

        setElement(
            "pm10",
            round(reading.pm10, 1).toFixed(1)
        );


        // CO

        setElement(
            "co",
            round(reading.co, 3).toFixed(2)
        );


        // CO2

        setElement(
            "co2",
            Math.round(reading.co2)
        );


        // Temperature

        setElement(
            "temperature",
            round(reading.temperature, 1).toFixed(1)
        );


        // Humidity

        setElement(
            "humidity",
            round(reading.humidity, 1).toFixed(1)
        );


        // Optional AQI elements

        setElement(
            "europeanAqi",
            Math.round(reading.european_aqi)
        );


        setElement(
            "usAqi",
            Math.round(reading.us_aqi)
        );


        // Optional source element

        setElement(
            "dataSource",
            "Open-Meteo / CAMS"
        );


        // Optional coordinate accuracy

        if (
            reading.location_accuracy !== null
        ) {

            setElement(
                "locationAccuracy",
                `${Math.round(reading.location_accuracy)} m`
            );
        }


        // Browser console for verification

        console.log(
            "REAL AIRGUARD READING",
            reading
        );
    }


    // =========================================================
    // SEND REAL DATA TO FLASK
    // =========================================================

    async function sendToBackend(reading) {

        const response =
            await fetch(
                BACKEND_API,
                {

                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json",

                        "Accept":
                            "application/json"
                    },

                    body:
                        JSON.stringify(reading)

                }
            );


        if (!response.ok) {

            throw new Error(
                `AirGuard backend failed: HTTP ${response.status}`
            );
        }


        const result =
            await response.json();


        if (!result.success) {

            throw new Error(
                result.error ||
                "Backend rejected the reading."
            );
        }


        return result;
    }


    // =========================================================
    // COMPLETE LIVE DATA PIPELINE
    // =========================================================

    async function loadRealAirQuality() {

        try {

            setStatus(
                "Getting your current GPS location..."
            );


            // ---------------------------------------------
            // STEP 1
            // Browser GPS
            // ---------------------------------------------

            const location =
                await getBrowserLocation();


            console.log(
                "Browser GPS:",
                location
            );


            setElement(
                "locationText",
                `${formatCoordinate(location.latitude)}, ${formatCoordinate(location.longitude)}`
            );


            setStatus(
                "Getting live environmental data..."
            );


            // ---------------------------------------------
            // STEP 2
            // Real APIs
            // ---------------------------------------------

            const results =
                await Promise.all([

                    getAirQuality(
                        location.latitude,
                        location.longitude
                    ),

                    getWeather(
                        location.latitude,
                        location.longitude
                    )

                ]);


            const airData =
                results[0];

            const weatherData =
                results[1];


            // ---------------------------------------------
            // STEP 3
            // Build unified reading
            // ---------------------------------------------

            const reading =
                buildReading(
                    location,
                    airData,
                    weatherData
                );


            // ---------------------------------------------
            // STEP 4
            // Update UI
            // ---------------------------------------------

            updateDashboard(
                reading
            );


            setStatus(
                "Live environmental data received."
            );


            // ---------------------------------------------
            // STEP 5
            // Send same data to Flask
            // ---------------------------------------------

            const backendResult =
                await sendToBackend(
                    reading
                );


            console.log(
                "AirGuard backend response:",
                backendResult
            );


            setStatus(
                "Live data connected to AirGuard AI."
            );


            // ---------------------------------------------
            // STEP 6
            // Reload dashboard data
            // ---------------------------------------------

            if (
                typeof window.loadLatestReading ===
                "function"
            ) {

                try {

                    await window.loadLatestReading();

                } catch (error) {

                    console.warn(
                        "Existing loadLatestReading failed:",
                        error
                    );
                }
            }


            if (
                typeof window.loadSensorHealth ===
                "function"
            ) {

                try {

                    await window.loadSensorHealth();

                } catch (error) {

                    console.warn(
                        "Existing loadSensorHealth failed:",
                        error
                    );
                }
            }


            return {
                success: true,

                reading: reading,

                backend: backendResult
            };

        } catch (error) {

            console.error(
                "AirGuard live-data error:",
                error
            );


            setStatus(
                error.message
            );


            /*
                IMPORTANT:
                We do NOT create fake values when
                the real API fails.
            */

            return {
                success: false,

                error:
                    error.message
            };
        }
    }


    // =========================================================
    // PUBLIC API
    // =========================================================

    window.AirGuardLive = {

        start:
            loadRealAirQuality,

        getLocation:
            getBrowserLocation,

        getAirQuality:
            getAirQuality,

        getWeather:
            getWeather

    };


    // =========================================================
    // START AUTOMATICALLY
    // =========================================================

    function start() {

        loadRealAirQuality();

    }


    if (
        document.readyState ===
        "loading"
    ) {

        document.addEventListener(
            "DOMContentLoaded",
            start
        );

    } else {

        start();

    }

})();