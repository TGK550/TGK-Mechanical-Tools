# Surface queries

Interference answers “which pair should I inspect?” Clearance estimates the closest
distance between **surfaces**. A gap of zero can mean a sliding fit, a tangency,
a crossing or overlapping faces. It gives no penetration depth.

## Interpreting the findings

| Result | Evidence | What to check |
| --- | --- | --- |
| `INTERSECTION` | A transverse triangle crossing or a shared same-side patch on consistently wound closed shells | Section the pair. Check the intended swept path and any deliberate overlaps. |
| `CONTACT` | A zero or positive estimated gap within the inclusive contact tolerance, without strong crossing evidence | Check the fit, scale, polygon count and tolerance. |
| `CANDIDATE` | Bounds are close enough, with no contact or crossing detected. Optional. | Check for containment or a gap between concave parts. |
| `LOW_CLEARANCE` | Surface gap strictly below the specified clearance | Compare with the design allowance. |
| `CLEARANCE` | Surface gap at or above the requested clearance | Check whether the scene's scale matches the drawing. |

For a reproducible check, use two default cubes with side length 2 and zero rotation.
Place their centers at (0, 0, 0) and (2.125, 0, 0). At a unit scale of 1 m per
Blender unit, the estimated separation is **125 mm**. Set the contact tolerance
to 0.125 Blender units to include this pair. A clearance threshold of 0.25 Blender
units should flag it. Change the second X coordinate to 2 for contact and 1.5
for interference. Excluding the pair suppresses both types of query.

## Implementation

```mermaid
flowchart TD
    A[Evaluated meshes at the sampled frame] --> B[World-space loop triangles]
    B --> C[Sort object bounds along X]
    C --> D{Clearance?}
    D -->|Yes| E[All non-excluded pairs]
    D -->|No| F[Filter by box distance and tolerance]
    F --> G[Nearest-surface upper bound]
    E --> G
    G --> H[Traverse triangle bounds]
    H --> I[Crossings and closest features]
    I --> J[Classify and report]
```

1. The [dependency graph](https://docs.blender.org/api/5.3/bpy.types.Depsgraph.html)
   supplies the evaluated object. A temporary mesh includes viewport modifiers.
   The engine transforms referenced vertices to world space, skips zero-area
   triangles and releases the temporary mesh in a `finally` block.
2. Interference uses a sweep along X and Euclidean distance between world-axis
   aligned bounding boxes (AABBs). Clearance visits every non-excluded pair.
3. Sampled vertex queries against Blender's [BVHTree](https://docs.blender.org/api/5.3/mathutils.bvhtree.html)
   give a starting upper bound. A separate lazy binary hierarchy splits triangle
   boxes at the median along the widest axis. Traversal visits closer boxes first
   and prunes pairs whose lower bound exceeds the current best distance or query
   limit. This checks edge interiors as well as vertices. No dense distance matrix
   or complete triangle-pair list is built.
4. For nonparallel planes, the engine clips each triangle to the other plane and
   compares the two intervals along the common line. Strict straddling and positive
   overlap give crossing evidence. For nearly parallel planes, a positive-area
   coplanar patch can indicate shared material if both outward normals point to
   the same side. This test uses edge adjacency, matching winding and signed
   volume per shell. The engine skips this inference when closure or winding is
   ambiguous. Opposite outward normals on abutting faces indicate contact.
5. Otherwise, the closest features are estimated from vertex-to-triangle distances
   and interior closest points on edge pairs. Nearly parallel edges use endpoint
   tests. Measurements are unsigned. The report converts the Blender-unit gap
   using `millimeters = gap × scene.unit_settings.scale_length × 1000`.

## Precision and limits

- A fully enclosed part can have positive clearance on all sides. Enable candidates
  to review this case. There is no general solid containment test or self-collision
  test within a single object.
- Open meshes can show transverse crossings but have no reliable inside. Coplanar
  faces, coincident edges and crossings exactly on triangulation boundaries can
  appear as contact. Nested shells, self-intersections, inverted patches and
  non-manifold meshes invalidate assumptions about solids.
- Blender mesh coordinates use finite precision. Crossing evidence uses a length
  guard of `3 × 10⁻⁷` times the larger object extent and a near-parallel threshold
  around `10⁻⁶` for unit-normal cross products. The guard affects classification.
  The user tolerance controls the search and contact threshold. Tiny features,
  nearly parallel edges, skinny triangles and large world offsets can change
  results near a boundary. Keep parts near the origin and use sensible scales.
- Results follow the triangulated viewport mesh at discrete sampled frames. Curved
  surfaces are faceted. Geometry between samples can be missed. Only mesh objects
  in scope participate. Realize instances and convert other geometry on a copy
  when necessary.
- Clearance produces one row per usable non-excluded pair. With *n* pieces there
  can be *n(n − 1)/2* rows. Limit the scope to mating parts. Traversal yields
  periodically for cancellation. One mesh evaluation or hierarchy build can
  still take time.

Use these results for model review. Confirm engineering tolerances against the
source design with an appropriate measurement method.

## Resumen en español

**Interferencia** identifica cruces de superficies o zonas compartidas entre
piezas cerradas. **Contacto** incluye la tolerancia configurada. Un **candidato**
solo indica que las cajas envolventes están lo bastante cerca para revisarlas.
La **holgura** estima la separación mínima entre superficies en milímetros.
Una pieza dentro de otra puede mostrar una separación positiva aunque ambas
ocupen el mismo volumen. Activa los candidatos y revisa un corte del ensamble.
Para piezas que se mueven rápido, reduce el intervalo entre fotogramas. Verifica
las tolerancias de fabricación con el diseño original.
