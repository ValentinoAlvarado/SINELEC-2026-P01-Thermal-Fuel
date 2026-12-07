# Criterios de inclusión y exclusión

## Inclusión
- Unidad termoeléctrica, planta térmica, turbina de gas/vapor, motor diésel/HFO estacionario o tecnología comparable.
- Objetivo relacionado con fuel consumption/flow, fuel input, specific fuel consumption, heat rate o desempeño térmico físicamente vinculable.
- Potencia/carga, variables operativas, combustible o información temporal pertinente; o método de curva/baseline útil.
- Datos medidos, DCS/SCADA/historian, ensayo, curvas documentadas o datos sintéticos claramente identificados.
- Procedencia, tecnología, combustible, unidad física, periodo y condición experimental suficientemente descritos.
- Método evaluable y alguna validación o análisis de error.
- Incluir métodos físicos, estadísticos, convencionales, interpolación, ML e híbridos; no exigir AutoGluon.
- Revisiones para rastreo de referencias, separadas de evidencia experimental primaria.

## Exclusión
- Motores móviles sin transferencia razonada a equipos estacionarios.
- Predicción de demanda, precio o generación sin variable de combustible/heat rate.
- Emisiones sin vínculo cuantitativo con consumo o desempeño térmico.
- Optimización de despacho que solo usa una curva como input sin describirla, salvo utilidad de referencia.
- Estudios sin procedencia, variables o método evaluable.
- Duplicados, versiones preliminares reemplazadas, retractados o registros corregidos que invaliden resultados.

Los estudios con leakage, particiones opacas o métricas sin unidad no se borran silenciosamente: se clasifican como evidencia de riesgo y no como respaldo principal.

## Cribado
Dos etapas: título/resumen y texto completo. Registrar incluir/excluir/duda, razón codificada y decisión de cada revisor. Resolver desacuerdos por discusión. Si hay un único revisor, declararlo como limitación. No presentar como PRISMA si no se sigue y documenta el protocolo PRISMA.

Códigos: E1 equipo no comparable; E2 target no relacionado; E3 datos/procedencia insuficientes; E4 método no evaluable; E5 duplicado/versión; E6 retractación/integridad; E7 transferencia no justificable.
