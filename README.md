# rs-FSHESI Sumatra Monitor

Web dashboard for the **remotely sensed Food Security, Human Resource and Environmental Sustainability Index (rs-FSHESI)** for the ten provinces of Sumatra, Indonesia, 2020–2024.

Pages: composite index, food security, satellite-based environment (MODIS NDVI, CHIRPS rainfall, Sentinel-5P emission index), human resources, and temporal analysis.

## Run locally

```bash
pip install -r requirements.txt
streamlit run main.py
```

## Data

- `data/rs_fshesi_panel.csv`: 14 indicators, 7 dimension scores and the composite score per province and year.
- `data/sumatra_provinces.geojson`: simplified province boundaries.

To add a year, append rows with the same columns and redeploy.

## Deployment

Deployed on Railway using `railway.json` (start command binds Streamlit to `$PORT`).
