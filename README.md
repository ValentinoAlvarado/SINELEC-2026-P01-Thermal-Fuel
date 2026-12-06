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
