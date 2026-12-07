# P01 — Bronze / Silver / Gold

## Target contract
- Predictor: `power_mw` (MW).
- Target: `fuel_flow_m3_h` (m³/h).
- Grain: `curve_id × operating test point`.
- Fuel flow is not heat rate, specific fuel consumption, efficiency, or electrical generation.

## Bronze
`data/bronze/epeyr_public_points.csv` stores the 22 public EPEyR reference points used by the baseline. Place the three original COES extracts in `data/bronze/raw/`; they are excluded from Git due to their combined size (~100 MB). Never edit originals.

## Silver
`data/silver/epeyr_curve_points.csv` is typed, sorted and quality checked. Optional COES long-form output stores timestamp, source unit label and active power (MW) only.

## Gold
`data/gold/model_metrics.csv` and `data/gold/analysis_summary.json` are the interpolation benchmark outputs. Gold training labels remain EPEyR points. Do not join COES power to fuel flow without a verified unit/time crosswalk and synchronized fuel measurement.

## Rebuild
```powershell
python scripts/build_data_lake.py --coes-dir data/bronze/raw
python scripts/run_public_benchmark.py
python -m pytest -q
streamlit run app.py
```
