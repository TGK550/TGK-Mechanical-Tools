# Mechanical examples · Ejemplos mecánicos

![Frame 9 of the slider fixture with crossing frames 9 through 13 highlighted](collision.svg)

## English

Start with the `collision` fixture. In Blender's **Scripting** workspace, open [generate.py](generate.py) in the Text Editor, review it and press **Run Script**. The script activates a new metric scene and selects its components. The previous scene remains available in the scene selector. Use **Home** over the 3D Viewport to frame everything. Choose **Material** as the solid shading color source to see the part colors. To try another case, change `DEFAULT_CASE` near the top of the script and run it again.

Open the **TGK Mechanical Tools** sidebar in Object Mode. Set **Scope** to **Selected**. In **Animation**, set **Start** to 1, **End** to 21 and **Step** to 1. Keep jump thresholds at zero and use a contact tolerance of 0.00001 m. The first intersection should involve **Slider** and **Stop** at frame 9. Select that result to inspect the crossing. Exclude this pair and repeat to see the difference.

The slider center advances by 0.4 m per frame from −4 m to 4 m. The two half-widths sum to 1.05 m. Their X ranges overlap whenever `abs(0.4 * (frame - 11)) < 1.05`. The diagram shows the projected footprints at frame 9 and the complete sample window below.

| Case | Parts | Frames | What to inspect |
| --- | ---: | ---: | --- |
| `piston` | 7 | 1–49 | The wrist moves between 2 m and 4 m along Y. The rod follows it through a full crank turn. |
| `gears` | 4 | 1–49 | Two 12-tooth profiles rotate in opposite directions. The overlapping bounds can yield candidates. |
| `bearing` | 12 | 1 | Pick one ball and the outer race to measure the small radial gap. |
| `arm` | 5 | 1–49 | Trace Fork → Elbow → Shoulder → Turntable in Assembly. |
| `fasteners` | 8 | 1 | Check the two bolts through both plates. Inspect the physical holes from above. |
| `collision` | 4 | 1–21 | Expect five sampled crossings at frames 9–13. |
| `defects` | 7 | 1 | Check for flipped winding, open edges, an isolated duplicate, a collapsed face, mirrored scale, a blank mesh and an Empty. |
| `clean` | 2 | 1 | Expect no interference. Clearance should estimate 250 mm. Try a minimum gap of 300 mm and then 200 mm. |

Each unit represents one meter. These deliberately enlarged models illustrate inspection behavior. The gear teeth use straight flanks, the joints have visible gaps and the keyed motion follows integer samples. These examples do not model loads or manufacturing fits. A bounding-box candidate by itself does not establish a crossing.

### Command line

From the source root, replace `clean` with a case from the table and choose an unused filename for each run.

```sh
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python examples/generate.py -- clean --output clean.blend
```

The optional output is a compressed Blender library containing only the scene and its dependencies. In Blender use **File → Append → clean.blend → Scene**, choose the scene and activate it in the scene selector. Select the components before inspecting. Opening a library directly can produce a library warning. Running without `--output` creates the scene in memory only. In Python, `build("clean")` returns the new scene. Blender can append numeric suffixes when names are already in use.

## Español mexicano

En el espacio de trabajo **Scripting** de Blender, abre [generate.py](generate.py) en el editor de texto, revisa el código y presiona **Run Script**. El ejemplo inicial es `collision`. Se activa una escena nueva en unidades métricas con las piezas seleccionadas. La escena anterior sigue disponible en el selector. Presiona **Inicio** sobre la vista 3D para encuadrar el conjunto. En el sombreado sólido elige **Material** como fuente del color. Para probar otro ejemplo, cambia `DEFAULT_CASE` al principio del archivo y vuelve a ejecutarlo.

En modo Objeto, abre **TGK Mechanical Tools** en el panel lateral. Usa las piezas seleccionadas. En **Animation**, indica fotogramas de 1 a 21 con paso 1. Deja en cero los umbrales de cambios bruscos y usa una tolerancia de contacto de 0.00001 m. La primera intersección entre **Slider** y **Stop** debe aparecer en el fotograma 9. Selecciona el resultado para revisarlo. Excluye ese par y repite el análisis.

El centro de la corredera se desplaza 0.4 m por fotograma desde −4 m hasta 4 m. La suma de los semianchos es 1.05 m. El traslape en X ocurre cuando `abs(0.4 * (fotograma - 11)) < 1.05`. El diagrama muestra la vista superior del fotograma 9 y señala abajo los cinco fotogramas con cruce.

| Caso | Qué revisar |
| --- | --- |
| `piston` | La biela sigue al perno del pistón entre 2 m y 4 m en Y durante una vuelta. |
| `gears` | Los dos engranes de 12 dientes giran en sentidos opuestos. Sus cajas envolventes pueden generar candidatos. |
| `bearing` | Selecciona una bola y el aro exterior para medir la separación radial. |
| `arm` | Sigue la cadena Fork → Elbow → Shoulder → Turntable en el inspector de ensambles. |
| `fasteners` | Observa desde arriba los dos tornillos que pasan por los barrenos de ambas placas. |
| `collision` | Debe haber cruces del fotograma 9 al 13, ambos incluidos. |
| `defects` | Busca una cara invertida, bordes abiertos, un vértice duplicado y aislado, una cara colapsada, escala negativa, una malla vacía y un objeto vacío. |
| `clean` | Se espera una separación de 250 mm sin interferencia. Prueba un mínimo de 300 mm y después uno de 200 mm. |

Cada unidad equivale a un metro. Son modelos ampliados para practicar. Los dientes tienen flancos rectos, las juntas tienen holguras visibles y el movimiento se define en fotogramas enteros. Los modelos omiten las cargas y los ajustes de fabricación. Un candidato por proximidad de cajas envolventes requiere revisión.

Para usar la línea de comandos, ejecuta el comando de arriba desde la raíz del proyecto. Cambia `clean` por el caso deseado y elige un archivo nuevo. La opción `--output` guarda una biblioteca comprimida de Blender con la escena y sus dependencias. Usa **Archivo → Anexar → clean.blend → Scene**, elige la escena y actívala en el selector. Selecciona los componentes antes del análisis. Abrir la biblioteca directamente puede mostrar una advertencia. Si omites `--output`, la escena se crea solo en memoria. Desde Python, `build("clean")` devuelve la nueva escena. Blender puede agregar sufijos numéricos si ya existen nombres iguales.
