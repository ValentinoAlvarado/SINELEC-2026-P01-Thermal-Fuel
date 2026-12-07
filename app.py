from pathlib import Path
import json
import pandas as pd
import plotly.express as px
import streamlit as st
R=Path(__file__).resolve().parent; G=R/'data/gold'; B=R/'data/bronze'
st.set_page_config(page_title='SINELEC P01 | Fuel curves',page_icon='⚡',layout='wide')
st.markdown('''<style>@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;600;700&family=Space+Grotesk:wght@500;700&display=swap');.stApp{background:radial-gradient(ellipse at 10% 0%,#173451,#091522 60%,#07101b);color:#e8eef7;font-family:'DM Sans',sans-serif}.block-container{max-width:1450px;padding-top:1.4rem}[data-testid=stSidebar]{background:#0b1727;border-right:1px solid #29405c}[data-testid=stMetric]{background:#12243a;border:1px solid #29415f;padding:14px;border-radius:14px}h1,h2,h3{font-family:'Space Grotesk',sans-serif}.tag{color:#67e2d1;background:#12383b;padding:5px 10px;border-radius:20px;font-size:12px;font-weight:700}</style>''',unsafe_allow_html=True)
if not (G/'cv_predictions.csv').exists(): st.error('Run python scripts/run_public_benchmark.py first.'); st.stop()
d=pd.read_csv(B/'epeyr_public_points.csv'); m=pd.read_csv(G/'model_metrics.csv'); p=pd.read_csv(G/'cv_predictions.csv'); s=json.loads((G/'analysis_summary.json').read_text())
with st.sidebar:
 st.markdown('## ⚡ SINELEC / P01'); page=st.radio('Workspace',['Overview','Curve explorer','Validation','Data lineage']); st.caption('SEIN · Research build 2026')
st.markdown('<span class="tag">THERMAL FUEL CURVE INTELLIGENCE</span>',unsafe_allow_html=True); st.title('Fuel Curve Intelligence'); st.caption('Curvas de consumo de combustible · Unidades termoeléctricas seleccionadas del SEIN')
if page=='Overview':
 a,b,c,e=st.columns(4); a.metric('Reference points',len(d)); b.metric('Curves',d.curve_id.nunique()); c.metric('Best method',s['best_method']); e.metric('Macro MAPE',f"{s['best_macro_MAPE_pct']:.3f}%")
 fig=px.line(d.sort_values('power_mw'),x='power_mw',y='fuel_flow_m3_h',color='curve_id',markers=True,hover_data=['plant','point']); fig.update_layout(template='plotly_dark',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',xaxis_title='Power (MW)',yaxis_title='Fuel flow (m³/h)',height=470); st.plotly_chart(fig,use_container_width=True)
 st.warning('Benchmark on 22 discrete EPEyR points. This is interpolation validation, not real-time plant validation or generalization to unseen units.')
elif page=='Curve explorer':
 cid=st.selectbox('Curve',sorted(d.curve_id.unique())); z=d[d.curve_id==cid].sort_values('power_mw'); st.dataframe(z,use_container_width=True,hide_index=True); fig=px.scatter(z,x='power_mw',y='fuel_flow_m3_h',text='point'); fig.update_layout(template='plotly_dark',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',xaxis_title='Power (MW)',yaxis_title='Fuel flow (m³/h)'); st.plotly_chart(fig,use_container_width=True)
elif page=='Validation':
 fig=px.bar(m.sort_values('macro_MAPE_pct'),x='method',y='macro_MAPE_pct',color='macro_MAPE_pct',color_continuous_scale=['#37d6c4','#2d8cff','#f0a44b']); fig.update_layout(template='plotly_dark',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',coloraxis_showscale=False,yaxis_title='Macro MAPE (%)'); st.plotly_chart(fig,use_container_width=True); st.dataframe(m,use_container_width=True,hide_index=True)
 method=st.selectbox('Residuals',sorted(p.method.unique())); z=p[p.method==method]; fig=px.scatter(z,x='y_true_m3_h',y='error_m3_h',color='curve_id',hover_data=['held_out_point']); fig.add_hline(y=0,line_dash='dash'); fig.update_layout(template='plotly_dark',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',xaxis_title='Observed fuel flow (m³/h)',yaxis_title='Prediction error (m³/h)'); st.plotly_chart(fig,use_container_width=True)
else:
 st.subheader('Bronze → Silver → Gold'); st.markdown('Bronze · public EPEyR points; original COES CSVs locally in data/bronze/raw/.\n\nSilver · normalized, quality-checked curve points and optional COES MW telemetry.\n\nGold · CV predictions, model metrics and analysis summary.'); st.warning('COES extracts contain active power (MW), not fuel-flow labels. Do not merge with EPEyR fuel flow without a verified unit/time mapping and synchronized fuel measurements.'); st.markdown('[COES monitoring / BI](https://appserver.coes.org.pe/) · [Osinergmin DASSEM](https://www.gob.pe/9565-consultar-informacion-de-los-sistemas-energeticos)')
st.divider(); st.caption('Independent research prototype · Not a dispatch/control application')
