/**
 * Application constants and configuration
 * @module constants
 */

// Constants for unit conversions, intervals, and thresholds
export const CONSTANTS = {
    // Unit conversions
    EUR_KWH_TO_MWH_MULTIPLIER: 1000,

    // Refresh intervals
    LIVE_DATA_REFRESH_INTERVAL_MS: 10 * 60 * 1000, // 10 minutes

    // Data noise for educational purposes
    NOISE_PERCENTAGE: 0.1, // ±10%

    // Chart height
    CHART_HEIGHT: 600,

    // Default settings
    DEFAULT_PRICE_THRESHOLD: 0,
    MAX_HISTORICAL_DAYS: 30,
    DEFAULT_CHEAP_PRICE_THRESHOLD: 50, // EUR/MWh

    // Time periods in milliseconds
    ONE_HOUR_MS: 60 * 60 * 1000,
    ONE_DAY_MS: 24 * 60 * 60 * 1000
};

// Data source configuration
export const DATA_SOURCES = {
    // Historical data sources from energy_price_forecast.json (wholesale only)
    // Note: energy_zero in that file is excluded — it's ALL_IN consumer pricing (incl. energy tax,
    // ODE, transport) which is ~100 EUR/MWh above wholesale. Still used for ML surcharge derivation.
    // The LIVE Energy Zero line (api-client.js, inclBtw=false) is plain wholesale: equal to
    // ENTSO-E in all 24 hours of 2026-12-28 (augur#18, augur#23).
    // Note: epex is excluded — it is the AUSTRIAN day-ahead price (aWATTar AT, augur#51).
    forecast: [
        {
            key: 'entsoe',
            name: 'ENTSO-E',
            color: '#60a5fa',
            description: 'European Network of Transmission System Operators for Electricity'
        },
        {
            key: 'elspot',
            name: 'Elspot',
            color: '#ef4444',
            description: 'Nord Pool day-ahead market'
        }
    ],

    // Tab configuration: which data files to load per tab
    tabs: {
        prices: {
            files: ['energy_price_forecast.json'],
        },
        forecast: {
            files: ['wind_forecast.json', 'solar_forecast.json', 'weather_forecast_multi_location.json'],
        },
        grid: {
            files: ['grid_imbalance.json', 'cross_border_flows.json', 'load_forecast.json', 'ned_production.json', 'generation_forecast.json'],
        },
        market: {
            files: ['market_proxies.json', 'gas_storage.json', 'gas_flows.json'],
        },
    },

    // Live Energy Zero data configuration
    energyZero: {
        name: {
            live: 'EnergyZero (Live)',
            historical: 'EnergyZero (Historical)'
        },
        color: '#0e4531ff',  // Dark green
        colorAlt: '#10b981',  // Alternative lighter green
        line: {
            width: 4,
            dash: 'solid'
        },
        marker: {
            size: 6,
            symbol: {
                live: 'diamond',
                historical: 'circle'
            },
            outline: {
                color: '#ffffff',
                width: 1
            }
        }
    }
};
