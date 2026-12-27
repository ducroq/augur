# Augur

Energy price forecasting platform for the Netherlands. Combines data from 18+ APIs to forecast day-ahead electricity prices 72 hours ahead, judged on price error.

**Live dashboard**: https://energy.jeroenveen.nl/

```
energyDataHub (18+ APIs)          Augur ML Pipeline              Dashboard
┌──────────────────────┐    ┌─────────────────────────┐    ┌──────────────────┐
│ ENTSO-E, EnergyZero  │    │ EDH → training parquet   │    │ Hugo + Plotly.js │
│ EPEX, TenneT, NED    │───>│ Chronos-Bolt forecast    │───>│ 4-tab dashboard  │
│ Weather, Grid, Gas   │    │ + profile rule, LightGBM │    │ Netlify CDN      │
└──────────────────────┘    └─────────────────────────┘    └──────────────────┘
```

## Features

- **72-hour price forecast** (Chronos-Bolt, ADR-010; a day-type profile rule as fallback) with an 80% band, updated daily
- **Wholesale + consumer pricing**: auto-derived surcharge from EZ/ENTSO-E overlap
- **Live data**: Energy Zero real-time prices refresh every 10 minutes
- **Shadow model**: LightGBM-Quantile + CQR runs nightly; River ARF left the job 2026-12-12
- **4 dashboard tabs**: Prices, Weather, Grid, Market
- **Secure pipeline**: AES-CBC-256 encryption with HMAC-SHA256 verification

## Quick Start

```bash
git clone https://github.com/ducroq/augur.git
cd augur
scripts/bootstrap_venv.sh --dev   # ./.venv from requirements.lock
source .venv/bin/activate
npm install

# Set encryption keys
export ENCRYPTION_KEY_B64="your_key"
export HMAC_KEY_B64="your_key"

# Fetch and decrypt data
python decrypt_data_cached.py --force

# Run tests
python -m pytest tests/ -v

# Start dashboard
hugo server -D
# Visit http://localhost:1313
```

## Project Structure

```
augur/
├── ml/                          # ML forecasting pipeline
│   ├── shadow/                  # Production: profile rule, LightGBM, FM, eval, regret
│   ├── data/consolidate.py      # energyDataHub → training parquet
│   ├── data/asof.py             # Research (R1): covariates as known at each forecast time
│   └── models/                  # Model state
├── layouts/                     # Hugo templates
├── static/
│   ├── js/modules/              # Modular ES6 dashboard
│   ├── css/style.css            # Dark theme
│   └── data/                    # Decrypted data + forecast JSON
├── tests/                       # pytest suite
├── utils/                       # Encryption, helpers
├── docs/                        # Runbook + ADRs
├── memory/                      # Gotcha log + topic files
├── scripts/                     # Build, systemd job and experiment scripts
├── decrypt_data_cached.py       # Production decryption
├── netlify.toml                 # Build pipeline
└── CLAUDE.md                    # Agent context
```

## Related Projects

- **[energyDataHub](https://github.com/ducroq/energydatahub)** — Data collection backend (18+ API collectors)

## License

MIT
