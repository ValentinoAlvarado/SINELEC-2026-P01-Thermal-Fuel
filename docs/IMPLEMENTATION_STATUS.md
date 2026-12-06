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
