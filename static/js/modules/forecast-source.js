/**
 * Which nightly forecast the price chart shows (ADR-010).
 * Chronos-Bolt when its file is complete and as recent as the profile rule's,
 * otherwise the profile rule. Both files share one schema and one t0 a night.
 * @module forecast-source
 */

export const FORECAST_HOURS = 72;

const COMPARE = 'Where the real prices are already published, both lines are shown, so you can see how well it did.';

const CHRONOS = {
    path: '/data/augur_forecast_fm.json',
    displayName: 'Chronos-Bolt model',
    note: `Forecast made each night by Chronos-Bolt, a general forecasting model, from the prices of the last 8 weeks. It does not see the weather. ${COMPARE} The band is meant to hold 80% of the prices.`,
};
const PROFILE = {
    path: '/data/augur_forecast_profile.json',
    note: `Forecast made each night: average of the last 5 similar days (same hour, same kind of day). ${COMPARE} The band holds 80% of its misses over the last 4 weeks.`,
};

/** t0 in ms, or NaN when the file has no readable one. */
function originOf(forecast) {
    return Date.parse(forecast?.metadata?.t0);
}

function isComplete(forecast) {
    const prices = Object.values(forecast?.forecast ?? {});
    return prices.length === FORECAST_HOURS
        && prices.every(Number.isFinite)
        && !Number.isNaN(originOf(forecast));
}

/**
 * @param {Object|null} chronos - augur_forecast_fm.json
 * @param {Object|null} profile - augur_forecast_profile.json
 * @returns {{forecast: Object|null, note: string|null}}
 */
export function pickForecast(chronos, profile) {
    const profileOrigin = originOf(profile);
    const upToDate = Number.isNaN(profileOrigin) || originOf(chronos) >= profileOrigin;
    if (isComplete(chronos) && upToDate) {
        const metadata = { ...chronos.metadata, display_name: CHRONOS.displayName };
        return { forecast: { ...chronos, metadata }, note: CHRONOS.note };
    }
    return profile?.forecast
        ? { forecast: profile, note: PROFILE.note }
        : { forecast: null, note: null };
}

async function fetchJson(path) {
    try {
        const resp = await fetch(path);
        return resp.ok ? await resp.json() : null;
    } catch {
        return null; // missing or unreadable: the other forecast can still show
    }
}

export async function loadForecast() {
    const [chronos, profile] = await Promise.all([fetchJson(CHRONOS.path), fetchJson(PROFILE.path)]);
    return pickForecast(chronos, profile);
}
