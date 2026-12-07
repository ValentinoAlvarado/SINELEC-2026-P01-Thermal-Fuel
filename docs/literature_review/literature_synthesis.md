# Síntesis crítica preliminar
Estado: fuentes públicas verificadas, no resultados de WoS. Fecha de corte: 2026-12-06.

| Estudio | Sistema/datos y target | Método/resultados reportados | Relevancia y límite |
|---|---|---|---|
| Siqueira-Filho et al. (2023), Energies 16(7), 2942. DOI https://doi.org/10.3390/en16072942 | Generador accionado por motor diésel/HFO en central termoeléctrica de Pernambuco, Brasil; consumo de combustible. | AR, ARIMA-PSO, NAR/MLP y XGBoost. MAE reducido 42.37% (NAR) y 30.30% (XGBoost) frente al mejor lineal; XGBoost 8.7 veces más rápido que NAR. | Antecedente directo para consumo diésel/HFO. Es pronóstico univariado temporal, no necesariamente curva estática consumo-potencia; el desempeño difiere en plena carga y transitorios. |
| Arferiandi, Caesarendra & Nugraha (2021), Sensors 21(4), 1022. DOI https://doi.org/10.3390/s21041022 | CCPP; ~4322 registros DCS reales de un año; target heat rate. | ANN con fuel-gas heat input, porcentaje CO2 y potencia; R2 hasta 0.995. | Evidencia de modelado de heat rate con operación real. No equivale a fuel_flow; revisar circularidad si se usa heat input como predictor del heat rate. |
| Manatura et al. (2025), Thermal Science and Engineering Progress 59, 103301. DOI https://doi.org/10.1016/j.tsep.2025.103301 | Turbina de gas CCPP; target heat rate. | ANN/Levenberg–Marquardt; variables térmicas y de compresor; modelo de 8 entradas R2=0.986, MSE=518 frente a MSE=1053 para 7 entradas. | Justifica variables termodinámicas si existen medidas trazables; no demuestra transferencia a unidades SEIN ni target fuel_flow. |
| Siqueira-Filho et al. (2024), Expert Systems with Applications, 124219. DOI https://doi.org/10.1016/j.eswa.2024.124219 | Modelos multivariados/híbridos para consumo de combustible termoeléctrico. | Detalle de datos, métricas y split pendiente de texto completo. | Registro prioritario; no atribuir resultados sin inspección editorial completa. |
| Applying analytics in the energy industry (2014), Energy 75, 463–473. DOI https://doi.org/10.1016/j.energy.2014.08.002 | Central a carbón; heat rate y opacidad; variables operativas y propiedades del combustible. | Analítica predictiva; algoritmos y métricas por extraer del texto completo. | Apoya consideración de parámetros operativos/calidad combustible; opacidad no es proxy automático de fuel flow. |

## Síntesis
La predicción de consumo de combustible termoeléctrico mediante métodos estadísticos y ML ya está estudiada; no es defendible declarar novedad general. Deben distinguirse tres tareas: pronóstico temporal del consumo, curva multivariable fuel_flow-potencia y predicción de heat rate. No son targets intercambiables.

La potencia es variable central, pero puede ser insuficiente para rampas, arranques, paradas y cambios de régimen. Variables ambientales, poder calorífico, composición, temperaturas/presiones de proceso, VGV y variables auxiliares solo se incorporarán si existen medidas alineadas y trazables. La literatura no justifica crear variables inexistentes.

Baselines pertinentes: lineal/polinómico para curva; AR/ARIMA para serie temporal; RF/Extra Trees/boosting para no linealidad; PCHIP para interpolación dentro del dominio de una curva, no como equivalente de transferencia a unidad no vista.

MAE/RMSE en unidades físicas deben ser primarias; R2 secundaria; MAPE solo con target positivo y lejos de cero. Reportar sesgo y errores por bandas de carga. No comparar métricas publicadas si difieren target, unidades, escala y split.

## Limitaciones
Los artículos de heat rate no predicen necesariamente flujo de combustible. Estudios de una unidad no demuestran transferencia entre unidades. Un split aleatorio puede inflar métricas por autocorrelación. No se ha comprobado indexación WoS de cada referencia: comprobar por DOI/UT desde la suscripción. Actualizar esta síntesis tras exportar y cribar A-F.
