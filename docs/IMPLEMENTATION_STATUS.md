# Informe de implementación — fase 1

**Fecha:** 2026-12-05  
**Alcance:** bootstrap del paquete, configuración, adquisición genérica, auditoría de esquema, candidatos de modelos, manifiesto y pruebas unitarias.

## Estado de partida

El árbol inicial de Git contenía únicamente los dos documentos de auditoría y estándar. No existían código, datos, scripts ni notebooks.

## Archivos incorporados

- `pyproject.toml`, `.gitignore`, `README.md`.
- `configs/project.yaml`, `configs/sources.yaml`.
- `src/sinelec/`: configuración, adquisición HTTPS, validación de datos, métricas, candidatos de modelos, orquestación y CLI.
- `docs/DATA_SOURCE_REGISTER.md`: registro de fuentes verificadas y bloqueos de adquisición.
- `tests/test_acquisition.py`: pruebas de descarga simulada, hash, preservación de raw y manifiesto bloqueado.
- `scripts/run_pipeline.py`.
- `tests/test_core.py`, `tests/test_acquisition.py` y `tests/test_cli.py`.
- `src/sinelec/runtime.py`: detección opcional de CUDA con fallback explícito a CPU.
- `notebooks/01_experimentation.ipynb`.
- Estructura `data/raw`, `data/interim`, `data/processed`, `data/external`, `outputs`.
- `.github/workflows/tests.yml`.

## Funcionalidad implementada

1. Carga y validación de YAML.
2. Descarga HTTPS de fuentes explícitas, reintentos, validación de redirección HTTPS, SHA-256, escritura atómica, sidecar de procedencia y reutilización incremental verificada. Los archivos raw existentes no se sobrescriben.
3. Autenticación Bearer opcional mediante el nombre de una variable de entorno, nunca mediante el valor del secreto en configuración.
4. Validación CSV: esquema, valores finitos, tipos de evidencia, duplicados y consistencia de unidades de flujo por unidad, modo, combustible y base.
5. Métricas MAE, RMSE, R² y MAPE; MAPE queda indefinido cuando el objetivo contiene ceros.
6. Fábrica de baselines lineal, polinómico cuadrático, Random Forest y Extra Trees. Los estimadores se construyen, pero no se entrenan.
7. Manifiesto JSON por ejecución con commit, configuración, versiones, hash del dataset, entorno, estado, advertencias y limitaciones.
8. Bloqueo explícito ante ausencia de datos; no se producen métricas empíricas ni resultados ficticios.

## Límites deliberados

- El registro de fuentes está vacío hasta verificar URL, versión, licencia, fecha y unidades.
- Validar el CSV no demuestra comparabilidad física: se requiere revisar combustible, modo, base de medición, condiciones y localizador documental.
- No se ejecuta entrenamiento hasta aprobar protocolo por unidad/modo, tamaño muestral, partición y control de leakage.
- El código aún no ha sido instalado ni ejecutado en el entorno local del usuario. El estado de pytest y del notebook queda pendiente de ejecución real.
- No se añaden PyTorch, CUDA ni torchvision sin necesidad demostrada.

## Comandos

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q
python scripts/run_pipeline.py acquire --config configs/project.yaml
python scripts/run_pipeline.py audit --config configs/project.yaml
python scripts/run_pipeline.py run --config configs/project.yaml
```

## Validación verificable de esta fase

- El árbol Git se inspeccionó después de los commits y contiene la estructura declarada.
- El archivo `notebooks/01_experimentation.ipynb` se recuperó desde GitHub y se pudo parsear como JSON Notebook v4; contiene 27 celdas, 13 de código y las 13 secciones previstas. Esto no equivale a ejecutar el notebook.
- GitHub Actions generó el run #38 para el commit `ff0892127bde102e4bc245e8036cde216ac38d62`, pero terminó en `failure` con el job sin pasos reportados y sin logs recuperables. No hay evidencia de que pytest llegara a ejecutarse; por tanto, no se reporta un resultado de pruebas aprobado ni un fallo de tests.
- No se ejecutó `python -m pytest -q` en el entorno local del usuario. La validación local en Python 3.13.2 sigue pendiente.

Run de GitHub Actions: https://github.com/ValentinoAlvarado/SINELEC-2026-P01-Thermal-Fuel/actions/runs/47589352330

## Criterio para fase 2

Incorporar curvas originales con procedencia comprobable; definir catálogo de unidades y modos; revisar conversiones y condiciones de referencia; aprobar particiones y baselines; entonces implementar entrenamiento, validación y comparación.

---

# Informe de implementación — fase 2: AutoGluon Tabular

**Fecha:** 2026-12-05  
**Alcance:** integración opcional de AutoGluon, CLI, configuración YAML, notebook, comparación con baselines y controles de partición.

## Auditoría previa

- `pyproject.toml`: proyecto requiere Python >=3.13; AutoGluon no formaba parte de dependencias.
- `src/sinelec/models.py`: ya contenía fábrica de regresión lineal, polinómica, Random Forest y Extra Trees.
- `src/sinelec/data.py`: validaba esquema y coherencia básica de unidades, pero no creaba particiones.
- `src/sinelec/experiments.py`: bloqueaba entrenamiento y documentaba protocolo pendiente.
- `src/sinelec/metrics.py`: implementaba MAE, RMSE, R² y MAPE.
- `configs/project.yaml`: dataset y parámetros de modelos; no existían archivos train/validation/test.
- `notebooks/01_experimentation.ipynb`: notebook único de orquestación sin entrenamiento científico.
- Tests preexistentes: fueron inspeccionados en GitHub. No se ejecutaron en un entorno Python local durante esta modificación.

## Decisión arquitectónica

No se creó `src/sinelec/models/` porque ya existe `src/sinelec/models.py`; crear un directorio con el mismo nombre produciría conflicto de importación. Se implementó `src/sinelec/autogluon_trainer.py`, reutilizando la fábrica de modelos y las métricas existentes.

## Archivos creados

- `src/sinelec/autogluon_trainer.py`: carga y validación de particiones, protección contra leakage, entrenamiento, predicciones, leaderboard, importancia de variables, métricas, comparación de baselines, análisis por rango de carga y manifiesto.
- `scripts/train_autogluon.py`: comando de terminal.
- `configs/autogluon.yaml`: problema, métrica, preset, tiempo, semilla, rutas, predictores permitidos y configuración de partición.
- `tests/test_autogluon.py`: pruebas de validación física, leakage, separación de grupos, bloqueo, artefactos y smoke test real opcional.

## Archivos modificados

- `pyproject.toml`: extra opcional `autogluon` basado en `autogluon.tabular[lightgbm,catboost]`; no se añade AutoGluon a las dependencias base.
- `notebooks/01_experimentation.ipynb`: nueva sección 9, invocando el módulo de entrenamiento; el notebook ahora tiene 29 celdas y 14 secciones.
- `README.md`: instalación, comando, estructura de particiones, controles científicos y limitaciones.

## Controles de integridad

- Target fijo: `fuel_flow`.
- Problema y métrica AutoGluon explícitos: regresión y RMSE.
- Lista permitida de predictores; por defecto, únicamente `power_mw`.
- Se rechazan `unit_id`, `source_id`, `source_locator`, `fuel_flow`, `fuel_unit`, `fuel_basis`, `fuel_type`, `evidence_type`, IDs de adquisición/ventana/fila y timestamps como predictores.
- Se exige base física verificada y una única unidad de flujo, combustible y base para las tres particiones.
- Se exigen train, validation y test independientes, manifiesto aprobado y coincidencia de SHA-256.
- Se rechaza cualquier combinación `unit_id/operating_mode` compartida entre particiones.
- La partición validation se usa para la selección interna de AutoGluon. El leaderboard no se calcula sobre el test.
- Bagging y stacking se fijan a cero: la validación cruzada por filas de AutoGluon no equivale a folds agrupados por unidad/modo y podría filtrar información entre adquisiciones.
- Los baselines existentes se ajustan con train y se evalúan en el mismo test. PCHIP queda explícitamente no aplicable a holdout de grupos no vistos, porque la interpolación dentro de una curva no generaliza a una unidad/modo excluida.

## Estado de ejecución

- Se consultó la documentación actual de AutoGluon: declara soporte para Python 3.10–3.13 y Windows; la instalación modular permite instalar solo `autogluon.tabular` con extras elegidos. La documentación también advierte que Windows puede requerir atención específica de instalación. No se instaló AutoGluon en esta sesión.
- No se ejecutaron `pip install -e ".[autogluon,dev]"`, `pip check` ni `pytest` en el entorno Windows/Python 3.13.2 del proyecto.
- Se añadió un smoke test que ejecuta AutoGluon real cuando el extra está instalado; queda omitido en entornos sin la dependencia. Las pruebas unitarias del flujo usan un predictor controlado y no equivalen a validar el motor AutoGluon real.
- No hay particiones aprobadas en el repositorio. Por ello, el comando debe devolver `BLOCKED`, sin métricas científicas. No se ha entrenado ningún modelo ni se han generado resultados experimentales.
- No se declara validada la persistencia real de AutoGluon hasta ejecutar el smoke test con la dependencia instalada.

## Comandos requeridos

```powershell
python -m pip install -e ".[autogluon,dev]"
python -m pip check
python -m pytest -q
python scripts/train_autogluon.py --config configs/autogluon.yaml
```

## Limitaciones abiertas

1. No existe todavía un constructor aprobado de particiones científicas; deben generarse y documentarse train/validation/test agrupados.
2. El esquema original no contiene una columna explícita `acquisition_id`; el agrupamiento por `unit_id + operating_mode` es conservador, pero el protocolo debe confirmar que esa granularidad es suficiente para no separar ventanas de una adquisición.
3. No se ha verificado la disponibilidad de wheels ni la instalación efectiva de AutoGluon 1.6.x en el entorno Windows del proyecto.
4. No se han ejecutado tests, entrenamiento, comparación ni exportación real en esta sesión.
5. PCHIP requiere una evaluación específica de interpolación dentro de curvas, que no es equivalente a la generalización por grupos no vistos.

**Conclusión:** integración de código y controles publicada; integración del motor en el entorno y validación científica pendientes. No se reportan métricas ni superioridad de modelos.

### Actualización de verificación remota

- Diff revisado mediante comparación Git entre `40fc1678359284a62b04970cc6395704362ab4a0` y `be8c9955a32c5670e17acc7fc2844f3731aa947a`: 9 archivos afectados, 23 commits incrementales, sin eliminaciones.
- Último commit de esta integración: `be8c9955a32c5670e17acc7fc2844f3731aa947a`.
- GitHub Actions run #62: `failure`; el job aparece sin pasos y sin logs accesibles. No se puede atribuir el fallo a pytest ni afirmar que las pruebas se hayan ejecutado.
- La instalación, `pip check`, suite pytest y entrenamiento real siguen pendientes en el entorno Windows/Python 3.13.2.
- El smoke test con AutoGluon real está condicionado a que el extra `autogluon` esté instalado; el test de flujo con predictor controlado no sustituye esa ejecución real.

Run #62: https://github.com/ValentinoAlvarado/SINELEC-2026-P01-Thermal-Fuel/actions/runs/47591141853

### Ajuste del protocolo de separación

La validación ahora exige disjunción total de `unit_id` entre train, validation y test, además de comprobar los grupos `unit_id + operating_mode`. Esto evita que una misma central/unidad aparezca en train bajo un modo y en test bajo otro. Es un criterio más estricto que separar solo combinaciones unidad-modo; puede dejar pocos grupos disponibles y bloquear el experimento si el corpus no contiene suficientes unidades independientes. Se añadió una prueba específica para este caso.

### Últimos ajustes del módulo

- El esquema de cada partición exige también `source_id`, `source_locator` y `evidence_type`; los tres conjuntos deben declarar el mismo tipo de evidencia.
- Se exige que `unit_id` sea completamente disjunto entre train, validation y test, incluso si una unidad aparece bajo modos operativos distintos.
- AutoGluon y los baselines reportan MAE, RMSE y R². MAPE se desactiva deliberadamente en esta comparación hasta definir un umbral físico de estabilidad del denominador para `fuel_flow`.
- El manifiesto conserva fuente(s), tipo de evidencia, hashes de particiones, configuración, versiones, commit, hardware, métricas y limitaciones.
- Se restringieron los presets iniciales a `medium_quality` y `good_quality`, con límite de tiempo positivo y ejecución CPU explícita.
- Commit de código más reciente al cierre de este informe: `570d7a4f552f72f9a999b7416dfb4465971070f1`; la actualización documental final se publica en un commit posterior.
