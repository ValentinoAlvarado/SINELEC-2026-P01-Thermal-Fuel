from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def test_epeyr_gold_target_contract():
 d=pd.read_csv(ROOT/'data/bronze/epeyr_public_points.csv')
 assert {'curve_id','power_mw','fuel_flow_m3_h','fuel_type','source_id'} <= set(d.columns)
 assert d[['power_mw','fuel_flow_m3_h']].notna().all().all()
 assert (d[['power_mw','fuel_flow_m3_h']]>=0).all().all()
def test_metrics_baseline_exists():
 d=pd.read_csv(ROOT/'data/gold/model_metrics.csv')
 assert {'method','macro_MAPE_pct','macro_RMSE_m3_h'} <= set(d.columns)
 assert d.method.eq('PCHIP').any()
