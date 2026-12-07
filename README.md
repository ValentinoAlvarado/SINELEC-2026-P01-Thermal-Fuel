# SINELEC 2026 P01 — Curvas de consumo de combustible

Paquete Python para auditar, procesar y evaluar curvas de consumo de combustible de unidades termoeléctricas seleccionadas del SEIN.

## Estado científico

El repositorio está en fase de implementación de infraestructura. No se han incorporado curvas ni observaciones operativas verificadas. El registro inicial de fuentes está deliberadamente vacío: no se inventan endpoints, licencias, datos ni resultados. Sin datos validados, el pipeline registra `blocked_no_data` y no entrena modelos ni produce métricas empíricas.

## Instalación (Windows PowerShell)

Requiere Python 3.13.2 como objetivo, sujeto a compatibilidad real.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m pytest -q
```

No se instala PyTorch ni torchvision: no hay justificación actual para redes neuronales. CUDA no es requisito de la ruta crítica.

## Configuración

- `configs/project.yaml`: rutas, semilla, ejecución y experimento.
- `configs/sources.yaml`: catálogo de fuentes verificadas. No añadir URLs inferidas.

Datos originales en `data/raw/`; derivados en `data/interim/` y `data/processed/`. Nunca editar los originales.

## Comandos desde la raíz

```powershell
python scripts/run_pipeline.py acquire --config configs/project.yaml
python scripts/run_pipeline.py audit --config configs/project.yaml
python scripts/run_pipeline.py run --config configs/project.yaml
```

La adquisición procesa solo las fuentes registradas en `configs/sources.yaml`. Cada entrada requiere `id`, `url`, `filename`, `license`, `version`, `units` y `source_date`; SHA-256 es opcional pero recomendado. Se aceptan solo URLs HTTPS. Para autenticación Bearer, una entrada puede declarar `bearer_token_env: NOMBRE_VARIABLE`; el descargador lee el token desde esa variable de entorno. Nunca guardar el valor secreto en YAML o Git.

## Esquema CSV experimental

El CSV de `data/processed/fuel_curves.csv` debe incluir:

- `unit_id`: identificador estable de unidad.
- `operating_mode`: modo de operación documentado.
- `fuel_type`: combustible documentado.
- `power_mw`: potencia activa en MW.
- `fuel_flow`: flujo de combustible.
- `fuel_unit`: unidad explícita (p. ej. m3/h o kg/h, según fuente).
- `fuel_basis`: base/condición del flujo, o `not_documented` cuando la fuente no la especifique.
- `source_id`: identificador de la fuente.
- `source_locator`: página, tabla, figura o localizador preciso.
- `evidence_type`: `measured`, `documented_reference` o `estimated`.

No mezclar combustibles, unidades físicas, condiciones de referencia ni modos operativos sin conversión justificada y trazable. Valores estimados no son mediciones. No calcular heat rate sin poder calorífico y condiciones de referencia documentados.

## Notebook único

Abrir `notebooks/01_experimentation.ipynb`. Es una interfaz de orquestación; la lógica vive en `src/sinelec/`.

## Calidad

```powershell
python -m pytest -q
```

Documentación: `docs/INITIAL_AUDIT.md`, `docs/SOFTWARE_ENGINEERING_STANDARD.md`, `docs/DATA_SOURCE_REGISTER.md`, `docs/IMPLEMENTATION_STATUS.md`.

## AutoGluon Tabular (opcional)

La integración se instala por separado para no añadir su árbol de dependencias al entorno base:

```powershell
python -m pip install -e ".[autogluon,dev]"
python -m pip check
python -m pytest -q
python scripts/train_autogluon.py --config configs/autogluon.yaml
```

Configuración: `configs/autogluon.yaml`. Implementación: `src/sinelec/autogluon_trainer.py`.

**El entrenamiento está bloqueado por diseño hasta que exista un protocolo de partición aprobado.** Deben existir tres CSV independientes (`train.csv`, `validation.csv`, `test.csv`) y `partition_manifest.json` bajo `data/processed/splits/`. El manifiesto debe contener `protocol_status: approved`, `protocol_id`, `approved_by`, `approved_at`, `strategy`, `group_columns` y SHA-256 de los tres archivos en `files_sha256`. Los hashes se verifican antes de entrenar.

La separación por defecto agrupa `unit_id` y `operating_mode`, y además exige que los conjuntos de `unit_id` sean completamente disjuntos entre train, validation y test. Una misma unidad no puede aparecer en otra partición aunque figure bajo otro modo operativo. Se requiere base de combustible documentada y una unidad de flujo homogénea. Los predictores están en una lista permitida explícita; por defecto solo `power_mw`. Se excluyen IDs, localizadores, target y metadatos físicos. No se habilitan bagging ni stacking por filas (`num_bag_folds=0`, `num_stack_levels=0`) porque AutoGluon no recibe aquí folds agrupados personalizados; habilitarlos podría reintroducir leakage. La partición validation se entrega explícitamente a AutoGluon para selección interna. El test científico se utiliza una sola vez para la evaluación final, nunca para construir el leaderboard interno.

El pipeline genera modelo persistido, leaderboard de validación interna, predicciones, métricas y manifiesto. Los baselines lineal, polinómico, Random Forest y Extra Trees se ajustan sobre el mismo train y se comparan sobre el mismo test. PCHIP queda marcado como no aplicable a la evaluación por grupos no vistos: la interpolación dentro de la curva no puede validarse en una unidad/modo que se mantiene fuera del entrenamiento.

El smoke test con AutoGluon real se ejecuta si el extra está instalado; sin ese extra, las pruebas unitarias usan un predictor controlado para comprobar el flujo y los artefactos. El predictor real no se declara validado hasta ejecutar dicho smoke test en el entorno objetivo Windows/Python 3.13.2.

## Revisión bibliográfica

La estrategia reproducible de búsqueda WoS, bitácora de ejecución, criterios de selección, plantilla de extracción, síntesis, brecha y delimitación científica se encuentran en [docs/literature_review/](docs/literature_review/search_strategy.md). La búsqueda WoS no se ha ejecutado desde este entorno; los conteos institucionales permanecen como NOT_RUN. El notebook principal consulta las matrices procesadas en modo de solo lectura.


## P01 Bronze / Silver / Gold + dashboard

The research benchmark now includes a reproducible EPEyR baseline and a Streamlit dashboard inspired by the information architecture of COES SEIN monitoring/BI and Osinergmin DASSEM.

**Scientific contract:** predictor = `power_mw` (MW); target = `fuel_flow_m3_h` (m³/h). The 22 public EPEyR test points form four separate curves. COES historical CSVs contain generation power, not paired fuel-flow labels; they must not be treated as the target or merged into EPEyR curves without a verified unit/time mapping.

### Six-minute validation path (Windows PowerShell)

```powershell
python -m pip install -r requirements.txt -r requirements-app.txt
python scripts/build_data_lake.py --coes-dir data/bronze/raw
python scripts/run_public_benchmark.py
python -m pytest -q
streamlit run app.py
```

The benchmark uses leave-one-interior-point-out validation (endpoints retained) and generates Gold predictions, metrics, and curve/model comparison plots. This tests interpolation on public EPEyR points; it does not establish operational generalization or unseen-unit performance. Original COES CSV extracts are intentionally excluded from Git due to size; place them in `data/bronze/raw/` locally. See `docs/architecture/BRONZE_SILVER_GOLD.md` and `docs/architecture/DASHBOARD_DESIGN.md`.
