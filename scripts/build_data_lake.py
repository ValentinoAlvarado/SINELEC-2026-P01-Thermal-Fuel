from pathlib import Path
import hashlib,json
import pandas as pd
R=Path(__file__).resolve().parents[1]; B=R/'data/bronze'; S=R/'data/silver'; G=R/'data/gold'
def digest(p):
 h=hashlib.sha256(); h.update(p.read_bytes()); return h.hexdigest()
def main():
 S.mkdir(parents=True,exist_ok=True); G.mkdir(parents=True,exist_ok=True); p=B/'epeyr_public_points.csv'; d=pd.read_csv(p).sort_values(['curve_id','power_mw']); req=['curve_id','power_mw','fuel_flow_m3_h','fuel_type','source_id']; assert d[req].notna().all().all(); d.to_csv(S/'epeyr_curve_points.csv',index=False)
 raw=[]
 for name in ['2021-2022.csv','2023-2024.csv','2025-2026.csv']:
  f=B/'raw'/name
  if f.exists(): raw.append({'file':name,'sha256':digest(f),'bytes':f.stat().st_size})
 manifest={'bronze':{'epeyr_sha256':digest(p),'coes_raw':raw},'silver':{'epeyr_rows':len(d),'epeyr_curves':int(d.curve_id.nunique()),'coes_status':'raw registered; no fuel-flow target'},'gold':{'target':'fuel_flow_m3_h','predictor':'power_mw','source':'EPEyR discrete test points','rule':'COES MW is not a fuel-flow label'}}; (G/'lakehouse_manifest.json').write_text(json.dumps(manifest,indent=2)); print(json.dumps(manifest,indent=2))
if __name__=='__main__': main()
