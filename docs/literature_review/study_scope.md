# Delimitación científica y protocolo experimental

Estado: propuesta condicionada por auditoría de datos y búsqueda WoS; no aprobada.

## Objeto y estimando
Estimar/actualizar la relación potencia-consumo de unidades termoeléctricas seleccionadas del SEIN. Definir explícitamente si el objetivo es (i) curva por unidad/modo, (ii) pronóstico temporal o (iii) transferencia entre unidades. No mezclar tareas.

## Target
Target preferente: fuel_flow con unidad explícita, combustible, base y condiciones homogéneas. Si los datos solo contienen heat rate/consumo específico, redefinir la pregunta. No derivar fuel_flow sin poder calorífico y convenciones documentadas. No mezclar kg/h con m3/h ni combustibles distintos sin conversión trazable.

## Predictores
| Variable | Decisión |
|---|---|
| power_mw | Núcleo; documentar neta/bruta. |
| operating_mode | Estratificador o categórico solo con definiciones estables. |
| temperatura ambiente/humedad | Condicional a medición alineada y pertinencia tecnológica. |
| heating value/composición/calidad | Condicional a fuente, unidad y base LHV/HHV. |
| temperaturas/presiones de proceso, VGV, variables de compresor/caldera | Solo si existen y se justifica mecanismo. |
| unit_id, source_id, source_locator, timestamp, acquisition ID | No predictores por defecto; conservar para trazabilidad/agrupamiento/split. |
| variables derivadas del target o posteriores al proceso | Excluir por riesgo de circularidad/leakage. |

## Métodos y baselines
1. Regresión lineal: referencia e interpretabilidad.
2. Polinómica de bajo grado: curvatura global; selección solo train/validation.
3. Random Forest y Extra Trees: no linealidad/interacciones.
4. Gradient boosting/XGBoost/AutoGluon: candidato según tamaño, diversidad y compatibilidad.
5. PCHIP/spline: interpolación dentro de una curva y su dominio; no predicción de unidad no vista.
6. AR/ARIMA: solo si hay timestamp y el objetivo es forecast.
7. Modelo físico/heat-rate: solo con balance energético, poder calorífico y unidades consistentes.

## Validación
- Actualización de curva en unidad conocida: split temporal por unidad, adquisiciones completas en un único split.
- Transferencia a unidades no vistas: group holdout/leave-one-unit-out; requiere varias unidades independientes.
- Generalización a modos no vistos: holdout por modo solo si hay suficientes modos.
- Curvas tabuladas: separar curvas/unidades completas, no puntos aleatorios de una misma curva si se afirma transferencia.
Validation sirve para selección; test independiente una sola vez. La exigencia actual de disjunción total de unit_id en AutoGluon solo es apropiada si el estimando es transferencia a unidades no vistas; puede ser incorrecta para actualizar curvas de las mismas unidades. Resolver antes de entrenar.

## Métricas
Primarias MAE y RMSE en unidad física. Secundarias R2, sesgo medio y error por bandas de carga/modo. MAPE solo si target positivo y alejado de cero, con umbral epsilon fijado a priori. Intervalos de confianza mediante bootstrap agrupado por unidad si el número de grupos lo permite.

## Protocolo experimental
1. Congelar raw; registrar fuente, fecha, versión, licencia, hash y localizador.
2. Auditar target, combustible, unidad, base LHV/HHV, MW neta/bruta, estado y modo.
3. Revisar duplicados, resolución, gaps, plausibilidad, sensores y consistencia física.
4. Definir estimando, población de unidades y objetivo de generalización.
5. Pre-registrar grupos y splits; no separar ventanas/adquisiciones correlacionadas.
6. Fijar predictores permitidos; ajustar transformaciones solo con train.
7. Entrenar baselines y candidatos sobre los mismos datos.
8. Hiperparámetros solo con train/validation; test una vez.
9. Evaluar MAE, RMSE, R2, sesgo y errores por carga/modo.
10. Analizar residuos, heterocedasticidad, extrapolación y desempeño por unidad.
11. Guardar hashes, config, commit, versiones, seed, splits, parámetros, métricas y limitaciones.
12. Repetir con nueva adquisición si “actualización” implica cambio temporal.

## Pregunta de investigación
¿En qué medida modelos convencionales y de aprendizaje automático mejoran la estimación de curvas de consumo de combustible de unidades termoeléctricas seleccionadas del SEIN frente a baselines lineales y polinómicos, bajo particiones independientes coherentes con la unidad de generalización y control de la base física?

## Objetivo general
Desarrollar y evaluar un procedimiento reproducible para actualizar curvas de consumo de combustible de unidades termoeléctricas seleccionadas del SEIN, comparando modelos convencionales y ML con validación sin fuga de información.

## Objetivos específicos
1. Caracterizar fuentes, unidades, combustibles, bases, modos y rangos de carga.
2. Construir curvas de referencia y baselines sobre datos homogéneos.
3. Implementar modelos no lineales adecuados al tamaño/estructura.
4. Definir particiones por unidad, periodo o adquisición.
5. Comparar errores globales y por carga/unidad/modo y documentar limitaciones.

## Hipótesis
No fijar superioridad ML antes de inspeccionar datos. Hipótesis condicional: si existe no linealidad suficiente, modelos no lineales reducen MAE/RMSE frente al lineal en el dominio observado sin deterioro material en subgrupos. Definir margen práctico a priori.

## Bloqueos
No hay curvas operativas verificadas ni splits aprobados en el repo. Sin unidad/base/combustible comparables no existe target homogéneo; sin timestamps no se afirma forecast temporal; sin varias unidades no se afirma transferencia; sin poder calorífico no calcular heat rate desde flujo.
