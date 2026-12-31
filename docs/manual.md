# User manual · Manual de uso

[English](#english) · [Español mexicano](#español-mexicano) · [Examples](../examples/README.md)

## English

### Start a review

Use Object Mode with playback stopped. In **3D Viewport → N → TGK Mechanical Tools → Overview**, select the scope. **Selected** uses the current selection. **Collection** includes nested collections present in the active view layer. **View layer** also includes hidden objects belonging to that layer. An excluded collection is outside the layer. Check your scope before interpreting a clean scan.

Each inspection produces a separate report. Expand **Overview** to follow progress. Stop with **Esc** or **Cancel scan**. The last complete report stays available during cancellation or failure. Keep the scene unchanged until completion. Pick a row, then **Go to result**. This deliberately changes selection and, for animation, visits the reported frame. Hidden or renamed objects may be unavailable. Export before starting the next inspection or loading a different file.

### Check interference

1. Select two or more mesh objects. Check that viewport modifiers show the intended geometry.
2. Set **Contact tolerance** to the largest gap to treat as contact. Length fields use Blender's scene unit display. The initial tolerance is 0.00001 Blender units.
3. Keep **Show candidates** enabled to see uncertain pairs. Click **Check surfaces**.
4. Review `INTERSECTION` first. A `CONTACT` can be a bearing seat or a deliberate sliding fit. A `CANDIDATE` means only that the bounds passed the first test. Inspect a section for containment.
5. To ignore a deliberate pair, select exactly two components and click **Settings → Exclude selected pair**. Restore the original scope before rerunning. The × button removes the exclusion. Exclusions apply to interference, motion surface tests and clearance.

### Validate motion

Set **Start**, **End** and **Step**. The last sample is the largest start-plus-multiple-of-step within the range. A step of 2 from 1 through 6 examines 1, 3 and 5. Use step 1 near fast movements. Motion uses the same contact tolerance and candidate switch as Interference.

Each jump control compares consecutive sampled world transforms. Zero disables that control. Translation uses displacement, rotation uses the shortest orientation angle, and scale uses the largest absolute change of an axis. For a slider moving 0.4 m per sample, a 0.3 m translation limit warns after the first sample. A singular or non-finite transform is an error. **First issue** is the earliest error or warning. Informational candidates do not set it.

The original frame and subframe are restored on completion, cancellation or error. The scan leaves selection and the active object alone. Blender still evaluates frame-change handlers during a scan. Use a copy for simulations with stateful caches.

### Check geometry and assembly

- **Geometry** checks original topology and evaluated dimensions. Use **Duplicate radius** for coincident or nearby vertices. Positive minimum and maximum sizes apply to each dimension. Zero disables a bound. Inspect topology warnings before merging or reversing anything.
- **Assembly** inventories objects grouped by collection membership. Choose a component to see its parent, origin and constraint summary. JSON and HTML include children, targets and evaluated counts. A remote hinge origin or an open boundary can be intentional. See [finding definitions](inspectors.md).

### Compare gaps

Verify **Scene Properties → Units → Unit Scale**. Select the mating parts, set **Minimum gap**, then use **Measure gaps**. A gap below the threshold produces `LOW_CLEARANCE`. Rows are sorted by estimated separation, with a bar comparing the selected gap to the threshold. At a unit scale of 1, the `clean` example gives 250 mm. A 300 mm threshold warns, a 200 mm threshold passes. The bar fills at the threshold. Zero distance gives no penetration depth.

### Keep a report

Choose **Reports → Format → Export report**. Use the suggested file extension. JSON preserves structured data, CSV starts with a summary before one row per finding, and HTML can be opened or printed locally. Object and collection names can reveal proprietary information. Inspect before sharing. **Settings** adjusts visible rows and approximate milliseconds per processing tick. Shorter ticks can improve responsiveness.

## Español mexicano

### Inicia la revisión

En modo Objeto, detén la reproducción. Abre **Vista 3D → N → TGK Mechanical Tools → Resumen**. Elige la selección, una colección con sus subcolecciones o la capa de vista. Una colección excluida de esa capa queda fuera del análisis. La capa puede incluir objetos ocultos.

Consulta el avance en **Resumen**. Detén la revisión con **Esc** o **Cancelar análisis**. Si cancelas o se produce un error, se conserva el último informe completo. Evita editar la escena durante la revisión. Elige una fila y presiona **Ir al resultado** para seleccionar las piezas y visitar el fotograma indicado. La selección puede omitir objetos ocultos o renombrados.

### Interferencias y animación

1. Selecciona las piezas y revisa los modificadores visibles. Configura la **Tolerancia de contacto** y activa **Mostrar candidatos**. Presiona **Revisar superficies**.
2. Revisa primero `INTERSECTION`. `CONTACT` incluye separaciones dentro de la tolerancia. `CANDIDATE` indica cajas próximas sin evidencia suficiente de contacto. Verifica en corte las piezas contenidas.
3. Para omitir un par intencional, selecciona solo esas dos piezas y abre **Configuración → Excluir par seleccionado**. Recupera la selección inicial antes de repetir. La × retira la exclusión. También se aplica a la revisión de movimiento y a las holguras.
4. En **Animación** define inicio, fin e intervalo. Del 1 al 6 con intervalo 2 se revisan los fotogramas 1, 3 y 5. Usa intervalo 1 en movimientos rápidos. Se conservan los ajustes de interferencias.
5. Los límites de salto comparan muestras consecutivas según distancia, ángulo mínimo de giro y cambio máximo de escala por eje. El cero desactiva cada límite. La primera incidencia corresponde al primer error o advertencia. Al terminar se recuperan el fotograma y subfotograma originales, incluso al cancelar o ante un error.

### Geometría, ensamblaje y holguras

**Geometría** revisa la topología original y las dimensiones evaluadas. Elige un radio para los duplicados. Los límites de tamaño se aplican a cada eje y se desactivan con cero. **Ensamblaje** organiza las piezas por colección y permite revisar origen, relaciones, restricciones y referencias ausentes. Confirma si un pivote exterior o una malla abierta son intencionales.

Revisa la escala de unidades de la escena. En **Holgura** configura el mínimo y presiona **Medir holguras**. Los pares se ordenan de menor a mayor separación. La barra compara la estimación con el mínimo. En `clean` la holgura estimada es de 250 mm. Con un mínimo de 300 mm aparece una advertencia y con 200 mm desaparece.

### Guarda el análisis

Elige **Informes → Formato → Exportar informe**. Usa JSON para datos completos, CSV para tablas o HTML para consultar e imprimir sin conexión. Cada análisis terminado sustituye al anterior. Guarda el informe antes de iniciar otro o cambiar de archivo. Revisa los nombres de objetos y colecciones antes de compartirlo. En **Configuración** puedes ajustar el número de filas visibles y el tiempo de trabajo por ciclo.
