# Estrategia de búsqueda bibliográfica P01
Versión 1.0 — 2026-12-06. Estado: diseñada; ejecución WoS pendiente.

## Alcance
Proyecto: actualización mediante aprendizaje automático de curvas de consumo de combustible de unidades termoeléctricas seleccionadas del SEIN. Pregunta guía: ¿qué modelos físicos, estadísticos y ML representan la relación potencia-consumo y qué validación mide su generalización entre unidades, modos y periodos?

## Matriz de bloques
| Bloque | Términos y variantes en inglés | Observación |
|---|---|---|
| Problema | "fuel consumption", "fuel flow", "fuel rate", "specific fuel consumption", "fuel consumption curve", "heat rate", "fuel input" | consum*, consumption, fuel-use; heat rate no equivale a caudal másico/volumétrico. |
| Equipo | "thermal power plant", "thermoelectric power plant", "combined cycle power plant", "gas turbine", "steam power plant", "diesel engine", "engine-driven generator", "coal-fired power plant" | TPP, CCPP, GT, ST, ICE, genset, generating unit. |
| Variables/fenómenos | "power output", load, "load factor", "part load", "ambient temperature", "relative humidity", "fuel quality", "heating value", LHV, HHV, ramp, start-up, shutdown | Separar potencia neta/bruta y condiciones estacionarias/transitorias. |
| Métodos | regression, "curve fitting", interpolation, spline, PCHIP, polynomial, "least squares", "time series", "system identification" | Distinguir curva estática de pronóstico temporal. |
| ML | "machine learning", "artificial intelligence", "artificial neural network", "random forest", "extra trees", "gradient boosting", XGBoost, "support vector regression", AutoML | ML, AI, ANN, MLP, RF, SVR, GBDT. No exigir algoritmo específico. |
| Validación | "cross validation", "temporal validation", "time series split", holdout, "out-of-sample", "grouped validation", "external validation", "leave-one-unit-out" | Validar por unidad/adquisición/tiempo según estimando. |
| Métricas | "mean absolute error", "root mean squared error", "coefficient of determination", "mean absolute percentage error", MAE, RMSE, R2, MAPE, bias | Reportar unidad física y dispersión. |
| Contexto | dispatch, "economic dispatch", "unit commitment", "power system operation", "generation scheduling", DCS, SCADA, historian, SEIN | No exigir Peru/SEIN en búsqueda principal. |

## Consultas listas para WoS Advanced Search
Ejecutar en Web of Science Core Collection → Advanced Search. TS busca título, resumen, Author Keywords y Keywords Plus.

### A. Problema principal amplia
~~~text
TS=(("fuel consumption" OR "fuel consum*" OR "fuel flow" OR "fuel rate" OR "specific fuel consumption" OR "fuel consumption curve" OR "heat rate" OR "thermal efficiency") AND ("thermal power plant*" OR "thermoelectric power plant*" OR "combined cycle power plant*" OR "gas turbine*" OR "steam power plant*" OR "diesel engine*" OR "engine-driven generator*" OR "coal-fired power plant*" OR "generating unit*"))
~~~

### B. Aprendizaje automático
~~~text
TS=(("fuel consumption" OR "fuel flow" OR "heat rate" OR "specific fuel consumption") AND ("thermal power plant*" OR "thermoelectric power plant*" OR "combined cycle" OR "gas turbine*" OR "diesel engine*" OR "generating unit*") AND ("machine learning" OR "artificial intelligence" OR "artificial neural network*" OR "random forest*" OR "extra trees" OR "gradient boosting" OR XGBoost OR "support vector regression" OR "regression tree*" OR AutoML OR "ensemble learning"))
~~~

### C. Variables físicas y operación
~~~text
TS=(("fuel consumption" OR "fuel flow" OR "heat rate" OR "specific fuel consumption") AND ("thermal power plant*" OR "combined cycle power plant*" OR "gas turbine*" OR "diesel engine*" OR "steam power plant*") AND (("power output" OR "electric power" OR "load factor" OR "part load" OR "operating point" OR "load following" OR dispatch OR "ambient temperature" OR "fuel quality" OR "heating value") NEAR/5 (operation* OR predict* OR model* OR performance OR consumption OR efficiency)))
~~~

### D. Validación y métricas
~~~text
TS=(("fuel consumption" OR "fuel flow" OR "heat rate" OR "specific fuel consumption") AND ("thermal power plant*" OR "combined cycle" OR "gas turbine*" OR "diesel engine*" OR "generating unit*") AND ("cross validation" OR "temporal validation" OR "time series split" OR "out-of-sample" OR "independent test" OR "grouped validation" OR MAE OR RMSE OR MAPE OR "mean absolute error" OR "root mean squared error" OR "coefficient of determination"))
~~~

### E. Consulta restringida comparativa
~~~text
TS=(("fuel consumption" OR "fuel flow" OR "specific fuel consumption") AND ("thermoelectric power plant*" OR "thermal power plant*" OR "combined cycle power plant*" OR "diesel engine-driven generator*") AND (regression OR "curve fitting" OR "machine learning" OR "time series forecasting"))
~~~

### F. Curvas y baselines convencionales
~~~text
TS=(("fuel consumption curve*" OR "fuel rate curve*" OR "heat rate curve*" OR "input-output curve*" OR "performance curve*") AND ("thermal power plant*" OR "generating unit*" OR "gas turbine*" OR "steam turbine*" OR "diesel generator*") AND (regression OR polynomial OR interpolation OR spline OR "least squares" OR "curve fitting"))
~~~

## Sintaxis
AND/OR/NOT combinan conceptos; NEAR/x expresa proximidad; comillas buscan frases; * trunca cero o más caracteres; $ cero o uno; ? un carácter. El guion no es truncamiento. WoS documenta TS como búsqueda en título, resumen, palabras clave de autor y Keywords Plus. Evitar truncamientos con menos de tres caracteres previos. Registrar si Exact Search está activo, porque WoS aplica stemming/lemmatization cuando está desactivado.

## Procedimiento reproducible
1. Ingresar con cuenta institucional y seleccionar Core Collection; registrar índices habilitados, timespan y Exact Search.
2. Ejecutar A-F por separado, registrar query literal, fecha/hora/zona, conteo y exportación Full Record.
3. Deduplicar por UT, DOI normalizado y título; mantener IDs de origen.
4. Cribar títulos/resúmenes y textos completos; registrar razón de exclusión y falsos positivos.
5. Rastrear referencias citadas y citas posteriores de estudios directamente pertinentes.
6. Mantener exportaciones originales inmutables; resultados externos separados de WoS.
7. No automatizar descarga/modificación de la biblioteca personal desde el notebook.

## Amplia vs restringida
A favorece sensibilidad e incorpora heat rate, eficiencia, múltiples tecnologías y motores; exige cribar artículos que no predicen consumo. E reduce ruido pero puede perder estudios que emplean fuel input, boiler performance, unit-specific consumption o terminología distinta. B excluye baselines convencionales si se usa sola; D puede recuperar evaluación sin curva física. Mantener A como búsqueda sensible y B-F como complementarias. No inferir vacío por falta de resultados en E.

## Estado
No se ejecutó WoS: sin conteos, solapamientos, falsos positivos ni diagrama de selección. Consultas y términos preparados; completar desde la cuenta institucional.
