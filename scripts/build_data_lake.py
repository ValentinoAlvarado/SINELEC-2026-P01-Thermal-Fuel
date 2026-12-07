from pathlib import Path
import hashlib,json
import pandas as pd
R=Path(__file__).resolve().parents[1]; B=R/'data/bronze'; S=R/'data/silver'; G=R/'data/gold'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
def main():
 S.mkdir(parents=True,exist_ok=True); G.mkdir(parents=True,exist_ok=True); p=B/'epeyr_public_points.csv'; d=pd.read_csv(p).sort_values(['curve_id','power_mw']); req=['curve_id','power_mw','fuel_flow_m3_h','fuel_type','source_id']; assert d[req].notna().all().all(); d.to_csv(S/'epeyr_curve_points.csv',index=False)
 raw=[]; parts=[]; selected=('CHILCA1TG','CHILCA2','KALLPA','FENIX','VENT','SROSA','MALACAS','AGUAYTIA','OLLERO')
 for name in ['2021-2022.csv','2023-2024.csv','2025-2026.csv']:
  f=B/'raw'/name
  if not f.exists(): continue
  raw.append({'file':name,'sha256':digest(f),'bytes':f.stat().st_size})
  for ch in pd.read_csv(f,chunksize=20000,low_memory=False):
   ch.columns=[str(c).strip() for c in ch.columns]; t=next((c for c in ch.columns if c.lower().replace(' ','')=='fechahora'),None)
   if t is None: raise ValueError(f'{name}: missing fechahora column')
   ts=pd.to_datetime(ch.pop(t),errors='coerce',dayfirst=True); cols=[c for c in ch.columns if any(k in c.upper() for k in selected)]
   if cols:
    v=ch[cols].apply(pd.to_numeric,errors='coerce'); v.insert(0,'timestamp',ts); z=v.melt(id_vars='timestamp',var_name='unit_source_label',value_name='active_power_mw').dropna(); z['source_file']=name; parts.append(z)
 coes_status='raw registered; no COES files supplied'
 if parts:
  c=pd.concat(parts,ignore_index=True).drop_duplicates(['timestamp','unit_source_label','source_file']).sort_values(['timestamp','unit_source_label']); c.to_csv(S/'coes_selected_units_power.csv',index=False); coes_status=f'normalized {len(c)} power observations across {c.unit_source_label.nunique()} source columns; MW only, not fuel flow'
 manifest={'bronze':{'epeyr_sha256':digest(p),'coes_raw':raw},'silver':{'epeyr_rows':len(d),'epeyr_curves':int(d.curve_id.nunique()),'coes_status':coes_status},'gold':{'target':'fuel_flow_m3_h','predictor':'power_mw','source':'EPEyR discrete test points','rule':'COES MW is not a fuel-flow label'}}; (G/'lakehouse_manifest.json').write_text(json.dumps(manifest,indent=2)); print(json.dumps(manifest,indent=2))
if __name__=='__main__': main()
