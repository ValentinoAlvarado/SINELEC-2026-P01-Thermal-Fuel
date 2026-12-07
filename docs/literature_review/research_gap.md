# Brecha y oportunidad de investigación

La literatura pública confirma que el consumo de combustible en generadores termoeléctricos diésel/HFO se ha modelado con AR/ARIMA, redes neuronales y XGBoost (Siqueira-Filho et al., 2023; DOI 10.3390/en16072942). También existen predictores ANN de heat rate en CCPP con datos DCS reales (Arferiandi et al., 2021; DOI 10.3390/s21041022) y turbinas de gas (Manatura et al., 2025; DOI 10.1016/j.tsep.2025.103301). Por tanto, no puede afirmarse que ML aplicado al consumo termoeléctrico sea novedoso en general.

## Brecha provisional
Debe investigarse si existe evidencia suficiente sobre actualización reproducible de curvas de consumo para unidades identificadas, con trazabilidad de base física, estratificación por modo/rango de carga y validación sin leakage por unidad o periodo de adquisición. La aplicación al SEIN es contexto específico, no novedad automática.

## Verificaciones obligatorias
1. Determinar si P01 contiene series operativas, puntos de curvas documentadas, estimaciones o mezcla.
2. Fijar target y unidad: flujo másico/volumétrico, consumo energético o heat rate.
3. Confirmar combustible, LHV/HHV, condiciones de referencia, potencia neta/bruta.
4. Establecer número de unidades, modos, adquisiciones y timestamps.
5. Comparar resultados WoS A y F y rastrear citas de los estudios más próximos.

## Contribución prudente
Protocolo reproducible de actualización y comparación de curvas de consumo para unidades termoeléctricas seleccionadas del SEIN, con equivalencia física, baselines convencionales y ML, validación coherente con el objetivo de generalización y errores por rango de carga. Solo se confirma tras disponer de datos verificables y corpus WoS cribado.
