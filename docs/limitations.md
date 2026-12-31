# Known limitations · Límites conocidos

| Area | Boundary | Practical check |
| --- | --- | --- |
| Interference | Triangle surfaces cannot establish arbitrary solid containment or self-collision. Coplanar patches and edge-aligned crossings may be ambiguous. | Keep candidates visible and review sections. Separate parts into distinct objects. |
| Mesh evaluation | Only evaluated mesh objects in the active view layer participate in surface checks. Unrealized instances, curves and render-only modifiers may differ. | Inspect a converted copy with the relevant viewport modifiers enabled. |
| Clearance | Unsigned surface estimate in scene units. Faceting, nearly parallel edges, large offsets and finite precision affect results. | Check scale, move a copy near the origin and compare multiple mesh resolutions. |
| Animation | Discrete integer sampling can miss fast motion or full rotations between samples. Scale decomposition under shear or reflection can jump. | Use smaller steps and inspect suspect frames manually. |
| Scene state | Blender evaluates existing scene handlers and simulations on frame changes. Third-party side effects cannot be undone by a frame reset. | Inspect a copy with trusted data. Avoid editing, undo, file loads or scene changes during scans. |
| Topology | Base mesh tests omit generated topology. Consistent winding does not establish outward normals. | Inspect generated geometry separately. Use Face Orientation. |
| Inventory | A subset of dependency slots is checked. Duplicate names across linked libraries can prevent unambiguous navigation. | Review complex node networks and resolve name conflicts. |
| Runtime | Clearance visits every eligible pair. The report limit is 100,000 rows. Mesh evaluation, hierarchy builds, committing the result list and export are synchronous. | Check smaller groups. Cancel between work units. Prefer selecting mating parts. |
| Reports | Only the most recent completed scan is held in memory. Labels can contain sensitive project information. | Export immediately and review all fields before sharing. |
| Interface | Spanish covers primary controls. Dynamic findings and reports use English. Background tests do not exercise physical input or final panel layout. | Follow the manual smoke checks in [Testing](testing.md). |

For precision details see [Surface queries](surfaces.md). Results support visual model review. Verify safety-critical dimensions, tolerances and load behavior with appropriate engineering processes.

## Español mexicano

La revisión trabaja sobre superficies trianguladas y muestras enteras de tiempo. Puede omitir piezas contenidas, cruces entre muestras, instancias sin convertir o modificadores visibles únicamente al renderizar. La holgura es una estimación sin signo. No informa la profundidad de penetración ni certifica un ajuste.

Revisa por grupos pequeños. El cálculo de holgura considera cada par y el informe admite hasta 100,000 filas. La cancelación ocurre entre bloques de trabajo. Las simulaciones y manejadores de terceros pueden tener efectos que persisten al restaurar el fotograma. Usa una copia para escenas complejas. Conserva el último informe antes de iniciar otro análisis.
