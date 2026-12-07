from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.interpolate import PchipInterpolator
from sklearn.ensemble import ExtraTreesRegressor,RandomForestRegressor,GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures
from sklearn.metrics import mean_absolute_error,mean_squared_error
R=Path(__file__).resolve().parents[1]; D=pd.read_csv(R/'data/bronze/epeyr_public_points.csv'); O=R/'data/gold'; F=R/'figures'; O.mkdir(exist_ok=True); F.mkdir(exist_ok=True)
MODELS={'Linear':lambda:LinearRegression(),'Quadratic':lambda:make_pipeline(PolynomialFeatures(2),LinearRegression()),'ExtraTrees':lambda:ExtraTreesRegressor(n_estimators=250,random_state=42),'RandomForest':lambda:RandomForestRegressor(n_estimators=250,random_state=42),'GradientBoosting':lambda:GradientBoostingRegressor(n_estimators=80,max_depth=2,learning_rate=.05,loss='huber',random_state=42)}
def main():
 rows=[]; curves=[]
 for cid,g in D.groupby('curve_id'):
  g=g.sort_values('power_mw'); x=g.power_mw.to_numpy(); y=g.fuel_flow_m3_h.to_numpy(); curves.append((cid,x,y))
  for i in range(1,len(x)-1):
   mask=np.arange(len(x))!=i
   for name,make in MODELS.items():
    m=make().fit(x[mask,None],y[mask]); yp=float(m.predict(x[i:i+1,None])[0]); rows.append([cid,name,g.iloc[i].point,x[i],y[i],yp,yp-y[i]])
   yp=float(PchipInterpolator(x[mask],y[mask])(x[i])); rows.append([cid,'PCHIP',g.iloc[i].point,x[i],y[i],yp,yp-y[i]])
 p=pd.DataFrame(rows,columns=['curve_id','method','held_out_point','power_mw','y_true_m3_h','y_pred_m3_h','error_m3_h']); p.to_csv(O/'cv_predictions.csv',index=False)
 out=[]
 for name,g in p.groupby('method'):
  per=[]
  for _,z in g.groupby('curve_id'): per.append((mean_absolute_error(z.y_true_m3_h,z.y_pred_m3_h),mean_squared_error(z.y_true_m3_h,z.y_pred_m3_h)**.5,np.mean(np.abs(z.error_m3_h/z.y_true_m3_h))*100))
  a=np.asarray(per); out.append([name,len(per),len(g),*a.mean(axis=0),a[:,2].max()])
 m=pd.DataFrame(out,columns=['method','curves_evaluated','folds','macro_MAE_m3_h','macro_RMSE_m3_h','macro_MAPE_pct','worst_curve_MAPE_pct']).sort_values('macro_MAPE_pct'); m.to_csv(O/'model_metrics.csv',index=False)
 fig,ax=plt.subplots(figsize=(10,5))
 for cid,x,y in curves:
  xx=np.linspace(x.min(),x.max(),150); ax.scatter(x,y,label=cid+' reference'); ax.plot(xx,PchipInterpolator(x,y)(xx),lw=2,label=cid+' PCHIP')
 ax.set(xlabel='Active power (MW)',ylabel='Fuel flow (m³/h)',title='EPEyR public reference curves'); ax.grid(alpha=.25); ax.legend(fontsize=8,ncol=2); fig.tight_layout(); fig.savefig(F/'curves_reference_and_models.png',dpi=160); plt.close(fig)
 fig,ax=plt.subplots(figsize=(9,4)); ax.bar(m.method,m.macro_MAPE_pct); ax.set(ylabel='Macro MAPE (%)',title='Leave-one-interior-point-out validation'); ax.tick_params(axis='x',rotation=25); ax.grid(axis='y',alpha=.25); fig.tight_layout(); fig.savefig(F/'cv_model_comparison.png',dpi=160); plt.close(fig)
 s={'target':'fuel_flow_m3_h','predictor':'power_mw','rows':len(D),'curves':int(D.curve_id.nunique()),'folds_per_method':14,'validation':'leave-one-interior-point-out; endpoints retained; interpolation only','best_method':str(m.iloc[0].method),'best_macro_MAPE_pct':float(m.iloc[0].macro_MAPE_pct),'warning':'EPEyR points are discrete reference tests, not continuous operating telemetry. COES power data has no paired fuel-flow target.'}; (O/'analysis_summary.json').write_text(json.dumps(s,indent=2)); print(m.to_string(index=False)); print(json.dumps(s,indent=2))
if __name__=='__main__': main()
