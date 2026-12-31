<p align="center">
  <img src="assets/logo.svg" width="560" alt="TGK Mechanical Tools — TGK Studios Open Source Division">
</p>

**TGK Mechanical Tools** es una extensión libre y gratuita para Blender. Localiza el primer fotograma analizado en el que se cruzan dos piezas, estima la holgura entre sus superficies y guarda los resultados para revisar el ensamble.

**[Descargar la extensión 1.0.0 (ZIP)](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/tgk_mechanical_tools-1.0.0.zip)** · [SHA-256](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/tgk_mechanical_tools-1.0.0.zip.sha256) · **[Demostración completa (MP4, 60 s)](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/TGK_Mechanical_Tools_Official_Demo_1.0.mp4)** · [English](README.md)

Probada en **Blender 5.3.1 para Windows** · Procesamiento local en CPU · [GPL-3.0-or-later](LICENSE)

<p align="center">
  <a href="https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/TGK_Mechanical_Tools_Official_Demo_1.0.mp4">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/TGK550/TGK-Mechanical-Tools/main/assets/demo-thumbnail.jpg">
      <img src="assets/demo.webp" width="896" alt="La corredera y el tope se cruzan en el fotograma 9. Abrir la demostración completa en MP4.">
    </picture>
  </a>
</p>

[MP4 en 1080p · 58,6 MB](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/TGK_Mechanical_Tools_Official_Demo_1.0.mp4) · [Imagen fija](assets/demo-thumbnail.jpg) · [Manual de uso](docs/manual.md) · [Los ocho ejemplos](examples/README.md)

El video combina capturas del panel de Blender con tomas de estudio de las escenas de ejemplo. El rayado que destaca el cruce se añadió durante la edición. La extensión indica qué piezas se cruzan y en qué fotogramas del análisis.

## Reproduce la primera intersección

1. **Instala la extensión.** [Comprueba la suma SHA-256](docs/installation.md). En **Editar → Preferencias → Complementos → menú → Instalar desde disco**, elige el ZIP sin descomprimirlo y activa **TGK Mechanical Tools**.
2. **Crea la escena.** Descarga [`examples/generate.py`](examples/generate.py) por separado. Ábrelo en el editor de texto de Blender, revísalo y ejecuta el caso predeterminado `collision`. El script crea una escena y selecciona sus cuatro piezas.
3. **Prepara el análisis.** En modo Objeto, detén la reproducción y presiona **N** en la Vista 3D. En **TGK Mechanical Tools → Resumen**, elige **Selección** en **Alcance**. En **Interferencias**, conserva la **Tolerancia de contacto** de `0.00001 m`.
4. **Revisa el cruce.** En **Animación**, fija **Inicio** en 1, **Fin** en 21, **Intervalo** en 1 y todos los límites de salto en 0. Pulsa **Validar movimiento**. Selecciona la primera fila y pulsa **Ir al resultado**.

Blender debe seleccionar `Slider` y `Stop` en el **fotograma 9**. Las dos piezas se cruzan durante **cinco fotogramas consecutivos (del 9 al 13)**. Usa **Informes → Exportar informe** antes de iniciar otra inspección.

![Vista superior del cruce en el fotograma 9 y línea de tiempo con los cinco fotogramas afectados](examples/collision.svg)

## Elige una inspección

Para probar otro ejemplo, cambia `DEFAULT_CASE` al principio de `generate.py` y vuelve a ejecutar el script. Cada ejecución crea una escena independiente.

| Ejemplo | Qué puedes probar |
| --- | --- |
| `gears`<br>`fasteners` | **Interferencias** · Distingue el traslape de cajas envolventes, el contacto y el cruce de superficies. |
| `collision`<br>`piston` | **Animación** · Localiza fotogramas afectados, transformaciones inválidas y saltos de posición, rotación o escala. |
| `bearing`<br>`clean` | **Holgura** · Compara separaciones estimadas en milímetros con el mínimo que definas. |
| `arm` | **Ensamblaje** · Revisa jerarquías, orígenes, restricciones y referencias faltantes. |
| `defects` | **Geometría** · Detecta vértices duplicados, bordes abiertos, caras degeneradas, orientación inconsistente y problemas de escala. |
| Cualquiera | **Informes** · Guarda la última inspección completa en JSON, CSV o HTML autónomo. |

**Cambia un requisito.** En `clean`, la separación estimada es de **250 mm**. Fija la **Holgura mínima** en 300 mm y pulsa **Medir holguras**. Aparece la advertencia `LOW_CLEARANCE`. Repite la prueba con 200 mm y la advertencia desaparece sin mover las piezas.

**Sigue una articulación.** En `arm`, selecciona todos los componentes y pulsa **Revisar ensamblaje**. Consulta el objeto padre de cada pieza desde `Fork` hasta `Elbow`, `Shoulder` y `Turntable`.

## Precisión y privacidad

- El traslape de dos cajas envolventes por sí solo no demuestra una colisión. Una pieza contenida por completo en otra puede pasar inadvertida, al igual que un cruce entre fotogramas analizados.
- La holgura es una estimación sin signo entre superficies. Comprueba la escala de la escena y verifica por separado los ajustes críticos. Una distancia de cero no indica profundidad de penetración.
- El análisis funciona localmente sin cuentas, telemetría ni paquetes adicionales de Python. Los informes pueden contener nombres de objetos y colecciones. Revísalos antes de compartirlos.

Los controles principales están traducidos al español. Los códigos, los mensajes técnicos y los informes se conservan en inglés.

[Límites conocidos](docs/limitations.md) · [Algoritmos de superficies](docs/surfaces.md) · [Geometría y ensamblaje](docs/inspectors.md)

## Pruebas y contribuciones

**68 pruebas aprobadas y 0 fallidas** en Blender 5.3.1 para Windows. El [registro de pruebas](docs/testing.md) incluye 14 de superficies, 20 de inspectores, 12 de ejemplos y 22 del ZIP instalado. Ejecuta las pruebas desde la raíz del código fuente con Python 3.11 o posterior y Blender en el PATH.

```sh
python scripts/check.py --blender blender
```

Para [informar de un error](.github/ISSUE_TEMPLATE/bug_report.md), incluye un ejemplo mínimo, las versiones de Blender y de la extensión, la escala de la escena y los resultados esperados y observados. Si propones una corrección, crea una rama a partir de `main`, agrega una prueba de regresión y explica cómo la verificaste. Puedes participar en español o inglés.

[Cómo contribuir](CONTRIBUTING.md) · [Desarrollo](docs/development.md) · [Arquitectura e informes](docs/technical.md) · [Código de conducta](CODE_OF_CONDUCT.md) · [Seguridad](SECURITY.md) · [Cambios](CHANGELOG.md) · [Hoja de ruta](ROADMAP.md)

Copyright © 2026 TGK Studios. Se distribuye bajo la licencia [GPL-3.0-or-later](LICENSE), sin garantía.
