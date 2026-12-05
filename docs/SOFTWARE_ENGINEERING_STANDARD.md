# Estándar de ingeniería de software — SINELEC 2026 P01

**Estado:** obligatorio  
**Aplicación:** todas las fases de organización, implementación, experimentación y entrega del proyecto  
**Proyecto:** Actualización mediante aprendizaje automático de curvas de consumo de combustible de unidades termoeléctricas seleccionadas del SEIN

Este documento registra el estándar de ingeniería establecido por el responsable del proyecto. Tiene prioridad sobre decisiones de implementación incompatibles. No describe funcionalidades ya implementadas: define criterios de aceptación.

## A. Principio arquitectónico

El repositorio será un paquete Python independiente con separación de responsabilidades:

- `src/`: lógica científica, de dominio y computacional reutilizable.
- `scripts/`: puntos de entrada ejecutables desde terminal.
- `configs/`: configuración externa, preferentemente YAML.
- `notebooks/`: experimentación y orquestación.
- `tests/`: pruebas automatizadas.
- `data/`: datos y metadatos, respetando licencias y restricciones.
- `outputs/`: resultados generados.

No se implementarán algoritmos sustantivos dentro de notebooks cuando correspondan a módulos reutilizables.

## B. Notebook principal único

El repositorio tendrá un único notebook principal de experimentación. No se crearán notebooks adicionales para dividir etapas. El notebook invocará funciones y servicios del paquete, mostrará resultados y documentará la secuencia experimental; no contendrá implementaciones extensas. Cada celda corresponderá a una acción lógica.

## C. Entorno Python y dependencias

- Versión objetivo: Python 3.13.2, condicionada a compatibilidad comprobada.
- Entorno virtual independiente por repositorio.
- PyTorch de referencia, solo si existe una necesidad científica concreta:

```bash
python -m pip install "torch==2.9.0" --index-url https://download.pytorch.org/whl/cu128
```

No instalar `torchvision` sin dependencia concreta. Antes de fijar dependencias se comprobarán compatibilidad con Python, disponibilidad de wheels, instalación en el entorno del repositorio e importaciones. Se documentarán las versiones efectivamente instaladas. No se reinstalarán paquetes rutinariamente. CUDA será opcional, con detección explícita y fallback a CPU.

## D. Configuración y ejecución

No se hardcodearán rutas locales, fechas, unidades, identificadores de centrales, umbrales ni hiperparámetros. Los parámetros de ejecución residirán en configuración externa YAML. La configuración efectiva se copiará al directorio de cada ejecución.

La configuración incluirá, como mínimo, identificación del proyecto y semilla; dispositivo y determinismo; rutas de datos; nombre e identificador de experimento; y opciones de exportación.

## E. Calidad de código

- Type hints en funciones públicas.
- Docstrings en módulos y funciones importantes.
- Manejo explícito de errores y validación de entradas/salidas.
- Logging en lugar de impresiones dispersas.
- Funciones pequeñas, con responsabilidades claras.
- Evitar duplicación y abstracciones innecesarias.
- Rutas relativas al proyecto.
- Dependencias declaradas y reproducibles.

## F. Pruebas

Cada módulo importante dispondrá de pruebas. La suite se organizará, cuando aplique, en pruebas unitarias, de integración, de datos y del pipeline. La comprobación mínima será:

```bash
python -m pytest -q
```

Un script que termina sin excepción no constituye por sí solo evidencia de validación. Los informes deben identificar qué pruebas se ejecutaron, qué verificaron y sus resultados.

## G. Datos y versionamiento

- No modificar ni sobrescribir datos fuente.
- Mantener datos originales separados de datos derivados.
- Documentar procedencia, licencia, restricciones, unidades y transformaciones.
- No incorporar datasets grandes a Git sin justificación.
- Usar `.gitignore` correctamente y considerar Git LFS o DVC cuando corresponda.
- Las transformaciones producirán artefactos derivados en ubicaciones separadas y reproducibles.

## H. Experimentos reproducibles

Cada ejecución tendrá un identificador único y conservará configuración efectiva, semillas, versiones, commit, procedencia de datos, particiones, métricas, resultados y advertencias. No se sobrescribirán ejecuciones anteriores. No se repetirán experimentos válidos sin justificación científica o técnica.

## I. Control de calidad de fase

Antes de declarar una fase terminada se deberá:

1. Ejecutar los scripts afectados.
2. Ejecutar las pruebas pertinentes.
3. Verificar los resultados exportados.
4. Revisar rutas y configuración.
5. Comprobar el notebook principal.
6. Comprobar el pipeline desde terminal.
7. Documentar limitaciones, fallos y tareas pendientes.

No se afirmará que el notebook o pipeline funciona si no se ejecutó efectivamente en el entorno correspondiente.

## J. Informe obligatorio de trabajo

Cada fase documentará:

- Archivos creados y modificados.
- Funcionalidades implementadas.
- Pruebas ejecutadas y resultados.
- Resultados científicos verificables.
- Problemas encontrados.
- Decisiones técnicas y sus justificaciones.
- Limitaciones y próximos pasos.

No se declarará creado, ejecutado, generado o publicado ningún artefacto si la acción no ocurrió y no existe evidencia verificable.

## Regla de preservación

El trabajo será incremental. Queda prohibido borrar, reiniciar, limpiar o sobrescribir el repositorio para simplificar el desarrollo. Antes de modificar un recurso existente se inspeccionará su contenido y se preservará su historial.

## Criterio de cumplimiento

Una fase solo podrá declararse conforme cuando exista evidencia verificable de que se respetaron los apartados aplicables. Las excepciones deberán registrarse con motivo, impacto y medida compensatoria. Este estándar complementa el prompt científico maestro y rige todas las decisiones de ingeniería de software del P01.
