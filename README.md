# SINELEC 2026 P01 — Curvas de consumo de combustible

Paquete reproducible para auditar y evaluar curvas de consumo de combustible de unidades termoeléctricas seleccionadas del SEIN.

## Estado científico y datos

Se incorporó una línea base pública con **22 puntos EPEyR de cuatro curvas**. La variable independiente es potencia activa (`power_mw`, MW) y el target es flujo horario de combustible (`fuel_flow_m3_h`, m³/h). Las curvas se modelan por unidad/modo, sin mezclar tecnologías ni combustibles.

Los puntos son resultados discretos de ensayos EPEyR, no telemetría continua. El benchmark valida interpolación entre puntos interiores; no demuestra extrapolación, generalización a unidades no vistas ni actualización operacional.

Los tres CSV históricos de COES suministrados contienen potencia de generación por unidad, no flujo de combustible. Por ello se conservan como fuente separada de contexto operativo y no se usan como target ni se emparejan artificialmente con EPEyR.

## Bronze / Silver / Gold

- Bronze: `data/bronze/epeyr_public_points.csv`; originales COES locales en `data/bronze/raw/`.
- Silver: `data/silver/epeyr_curve_points.csv`; el script puede normalizar columnas COES seleccionadas a `data/silver/coes_selected_units_power.csv` (MW).
- Gold: `data/gold/model_metrics.csv`, `cv_predictions.csv`, `analysis_summary.json` y figuras generadas.

Los tres CSV COES no se versionan en Git por su tamaño combinado (~100 MB). Colócalos localmente en `data/bronze/raw/`; el manifiesto registra sus hashes SHA-256. No editar originales.

## Instalación

Python 3.13.2+ recomendado. Instalar las dependencias del proyecto y del dashboard:

```powershell
python -m pip install -e ".[dev]"
python -m pip install -r requirements-app.txt
```

## Validación rápida (objetivo: menos de 6 minutos)

Desde la raíz del repositorio:

```powershell
python scripts/build_data_lake.py --coes-dir data/bronze/raw
python scripts/run_public_benchmark.py
python -m pytest -q
streamlit run app.py
```

El benchmark evalúa regresión lineal, polinómica, Random Forest, Extra Trees, Gradient Boosting y PCHIP con leave-one-interior-point-out por curva (extremos conservados en entrenamiento). Genera predicciones, métricas y gráficas de curvas y comparación de modelos.

## Dashboard

Aplicación Streamlit con cuatro vistas: Overview, Curve explorer, Validation y Data lineage. La arquitectura visual toma referencias de COES (monitoreo SEIN/Indicadores BI) y Osinergmin DASSEM: indicadores operativos, filtros, navegación lateral y trazabilidad. Es un prototipo independiente, sin afiliación institucional.

## Notebook y arquitectura principal

Abrir `notebooks/01_experimentation.ipynb`. La lógica de la arquitectura modular vive en `src/sinelec/`; el benchmark EPEyR reproducible se encuentra en `scripts/run_public_benchmark.py`.

## AutoGluon

La integración opcional está en `src/sinelec/autogluon_trainer.py`. Instalar con `python -m pip install -e ".[autogluon,dev]"`. El entrenamiento de AutoGluon continúa condicionado a particiones aprobadas y datos homogéneos documentados; no se debe aplicar el split de unidades no vistas al benchmark de interpolación EPEyR.

## Revisión bibliográfica

La estrategia WoS, bitácora, criterios, extracción, síntesis y brecha están en `docs/literature_review/`. Los conteos WoS siguen como NOT_RUN hasta ejecutar la búsqueda en la suscripción institucional.

## Documentación

- `docs/architecture/BRONZE_SILVER_GOLD.md`
- `docs/architecture/DASHBOARD_DESIGN.md`
- `docs/INITIAL_AUDIT.md`
- `docs/IMPLEMENTATION_STATUS.md`
