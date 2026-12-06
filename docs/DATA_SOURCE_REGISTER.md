# Registro de fuentes y bloqueos de adquisición

**Corte de revisión:** 2026-12-05

Este registro distingue fuentes normativas, fuentes de datos y referencias secundarias. La inclusión aquí no implica que un documento haya sido descargado, que sus datos hayan sido extraídos ni que exista autorización para redistribuirlo.

## 1. Fuente normativa verificada

| Campo | Registro |
|---|---|
| Institución | OSINERGMIN / COES |
| Documento | Resolución OSINERGMIN N.° 004-2025-OS/CD; Procedimiento Técnico COES PR-17 |
| Título | Determinación de la Potencia Efectiva y Rendimiento de las Unidades de Generación Termoeléctrica |
| Fecha de resolución | 14-01-2025 |
| URL oficial PDF | https://www.osinergmin.gob.pe/Resoluciones/pdf/2025/Osinergmin-004-2025-OS-CD-EP.pdf |
| Uso en el proyecto | Marco metodológico y definición de condiciones de ensayos EPEyR; no es por sí mismo un dataset de curvas descargables |
| Licencia de redistribución | No determinada en esta revisión |
| Estado de adquisición automatizada | No registrado en `configs/sources.yaml` hasta revisar condiciones de reutilización y conservar el documento oficial |

La página oficial de OSINERGMIN identifica la Resolución 004-2025-OS-CD y su PDF. El texto del procedimiento relaciona potencia efectiva, rendimiento y consumo de combustible con condiciones de ensayo y modos de operación. Por ello, una curva no debe tratarse como una relación universal potencia-consumo sin documentar modo, base y condiciones de ensayo.

## 2. Nota técnica COES D-478-2026

Se localizó una copia secundaria en Scribd titulada “D-478-2026 22.06.2026 - Anexo”, que reproduce fragmentos atribuidos a la nota técnica COES/D/DO/SPR-IT-010-2026 sobre curvas de consumo de centrales térmicas.

**No se registra como fuente primaria ni se descarga automáticamente.** La copia secundaria no sustituye la verificación del documento original en un dominio oficial del COES. Los valores transcritos de esa copia no se incorporan como observaciones del dataset de este repositorio.

Acción pendiente: obtener el PDF original desde COES o una copia institucional verificable; comparar integridad, tablas, unidades, notas, versión y metadatos antes de extraer datos.

## 3. Datos EPEyR y curvas por unidad

No se ha verificado todavía un endpoint público estable ni una licencia para descargar automáticamente los informes EPEyR de las unidades seleccionadas. Por tanto:

- `configs/sources.yaml` permanece con `sources: []`.
- No se inventan rutas API ni URLs directas.
- No se registran licencias supuestas.
- No se generan observaciones sustitutas.
- Los informes entregados por el usuario u obtenidos de fuentes institucionales se incorporarán como archivos originales inmutables, con hash y localizador documental.

## 4. Requisitos para habilitar una fuente en el descargador

Cada registro deberá contener `id`, `url` HTTPS, `filename` versionado, `license`, `version`, `units` y `source_date`. Se recomienda declarar `sha256` cuando se conozca de antemano. Para endpoints que exijan token Bearer, se puede declarar `bearer_token_env` con el nombre de una variable de entorno; el valor secreto nunca se almacena en YAML ni Git.

El descargador calcula SHA-256, registra procedencia y no sobrescribe archivos raw existentes. Para una nueva versión se debe usar un nombre de archivo nuevo y preservar la versión anterior.

## 5. Bloqueos y acciones

| Prioridad | Bloqueo | Acción requerida |
|---|---|---|
| P0 | Falta el PDF primario COES/D/DO/SPR-IT-010-2026 | Obtener y verificar el original |
| P0 | Falta el conjunto de informes EPEyR de las unidades objetivo | Incorporar documentos originales y localizadores |
| P0 | Licencias/condiciones de redistribución no verificadas | Registrar los términos aplicables antes de automatizar descarga |
| P1 | Esquema final de puntos por unidad/modo aún no revisado contra los informes | Ajustar el esquema después de inspeccionar los documentos |
| P1 | No existe partición experimental aprobada | Definir validación por unidad, modo y régimen de operación sin leakage |

## Referencias consultadas

- OSINERGMIN, Resolución de Consejo Directivo N.° 004-2025-OS/CD, página institucional: https://www.gob.pe/institucion/osinergmin/normas-legales/6408517-004-2025-os-cd
- OSINERGMIN, PDF oficial: https://www.osinergmin.gob.pe/Resoluciones/pdf/2025/Osinergmin-004-2025-OS-CD-EP.pdf
- Copia secundaria de la nota COES D-478-2026 en Scribd, utilizada únicamente para localizar el documento, no como evidencia primaria: https://es.scribd.com/document/1067901461/D-478-2026-22-06-2026-Anexo
