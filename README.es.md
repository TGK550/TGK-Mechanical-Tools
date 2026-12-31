![TGK Mechanical Tools — TGK Studios Open Source Division](assets/logo.svg)

[English](README.md) · [Instalación](docs/installation.md) · [Manual](docs/manual.md) · [Ejemplos](examples/README.md) · [Pruebas](docs/testing.md)

# TGK Mechanical Tools

Revisa cómo encajan las piezas de un ensamble y localiza los fotogramas en los que se cruzan. La extensión inspecciona mallas, jerarquías y movimiento, estima holguras y genera informes locales. Funciona en CPU, sin cuentas, telemetría, servicios de red ni paquetes adicionales de Python.

**Versión 1.0.0** · Probada en **Blender 5.3.1** para Windows · [GPL-3.0-or-later](LICENSE)

## Comprueba una interferencia conocida

1. Descarga el [ZIP instalable](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/tgk_mechanical_tools-1.0.0.zip) y su [suma SHA-256](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/tgk_mechanical_tools-1.0.0.zip.sha256). Conserva el ZIP comprimido.
2. En Blender abre **Editar → Preferencias → Complementos → menú → Instalar desde disco**. Elige el ZIP y activa la extensión.
3. Abre el [generador de ejemplos](examples/generate.py) en el editor de texto de Blender. Revisa el código y ejecútalo con el ejemplo predeterminado `collision`. Se crea una escena independiente.
4. En la vista 3D presiona **N**. Abre **TGK Mechanical Tools → Animación** y elige del **1 al 21** con intervalo de **1**. Presiona **Validar movimiento**.
5. La primera intersección aparece en el **fotograma 9**. Usa **Ir al resultado** para seleccionar la corredera y el tope. En **Informes** puedes exportar los cinco fotogramas afectados.

![Vista superior de la corredera en el fotograma 9 y los cinco fotogramas con cruce](examples/collision.svg)

## Herramientas

| Sección | Para qué sirve |
| --- | --- |
| Interferencias | Distingue candidatos por cercanía de cajas, contactos y cruces de superficies. |
| Animación | Identifica el primer problema, los fotogramas afectados y los cambios de transformación. |
| Geometría | Revisa topología, orientación de caras, duplicados, escalas y dimensiones. |
| Ensamblaje | Muestra jerarquía, conteos, orígenes, restricciones y referencias faltantes. |
| Holgura | Ordena las estimaciones de separación en milímetros y resalta las menores al límite. |
| Informes | Guarda el último análisis completo en JSON, CSV o HTML. |

La interfaz incluye traducciones al español. Los códigos, los mensajes técnicos y los informes conservan el inglés para facilitar su comparación. Una pieza contenida dentro de otra puede pasar inadvertida. Un contacto puede ser intencional y el muestreo puede omitir cruces entre fotogramas. Confirma las tolerancias críticas con métodos de ingeniería adecuados.

Consulta los [límites](docs/limitations.md), el [método de cálculo](docs/surfaces.md), la [guía técnica](docs/technical.md), las [instrucciones para contribuir](CONTRIBUTING.md) y la [política de seguridad](SECURITY.md).
