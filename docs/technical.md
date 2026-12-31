# Architecture and data model

```mermaid
flowchart LR
    UI[Viewport sidebar] --> OP[Operator session]
    OP --> S[Snapshot settings and scope]
    S --> F[Sample dependency graph]
    F --> G[Geometry and assembly]
    F --> Q[World surface queries]
    F --> T[Transform changes]
    G --> R[Findings]
    Q --> R
    T --> R
    R --> C{Completed?}
    C -- yes --> V[Result list and report]
    C -- no --> P[Keep previous report]
    V --> E[JSON / CSV / HTML]
```

## Lifecycle

`properties` stores session settings on the WindowManager. The two display and scheduling preferences belong to the extension. `operators.Session` drives a single `core.analysis.Analysis` instance. An interactive operator uses a Blender event timer with a nominal 35 ms interval. A cooperative iterator returns control after its processing budget. The timer interval and budget are scheduling hints. Large synchronous API calls may overrun them. The background operator runs the same iterator to exhaustion.

The job resolves selected objects, nested collection members or the active view layer. Pair exclusions become unordered sets of names. Ambiguous duplicate names in scope abort inspection. For animation, a fresh dependency graph is requested after each `Scene.frame_set`. Transform checks precede surface extraction. The job keeps world translation, quaternion and scale from the last valid sample of each object. It does not interpolate a swept volume.

Exhausting or closing the iterator executes its restoration block. Complete results are published together, with per-object session IDs retained separately to avoid selecting a replacement by name. The file-load handler discards the previous report. Registration and unregistration manage panels, operators, preferences, translation tables and handlers. No worker thread calls Blender.

See [surface queries](surfaces.md) for the bounding-volume hierarchy and narrow phase, and [inspectors](inspectors.md) for topology and relationships.

## Report structure

| Key | Meaning |
| --- | --- |
| `timestamp_utc` | ISO 8601 start time in UTC |
| `blender`, `extension` | Version strings |
| `mode` | INTERFERENCE, ANIMATION, GEOMETRY, ASSEMBLY or CLEARANCE |
| `elapsed_seconds` | Monotonic elapsed time over the analysis iterator, including interactive waits and frame restoration |
| `settings` | Scope, collection, excluded pairs, sample range, thresholds, original frame, subframe and meters per unit |
| `statistics` | Objects in scope, mesh count, samples, surface evaluations, totals by severity and code, affected frames and first problem |
| `results` | Rows with frame, severity, stable code, object names, message and optional distance or details |

Assembly adds mesh totals and a collection-to-components map. A component in several collections appears in each group and counts once in the object total. Distances use Blender units, `distance_mm` uses millimeters, angles use radians, and scale deltas are dimensionless. Affected frames include warnings and errors. Findings count observations, so a persistent collision can generate one error per sample.

Example of one clearance observation from the two-block fixture with a 300 mm minimum

```json
{
  "frame": 1,
  "severity": "WARNING",
  "code": "LOW_CLEARANCE",
  "objects": ["Left block", "Right block"],
  "distance": 0.25,
  "distance_mm": 250.0,
  "message": "Below threshold · 250 mm"
}
```

The serializer emits UTF-8. CSV uses a summary record even for zero findings and encodes arrays and dictionaries as JSON cells. Formula-like text fields are prefixed with an apostrophe. HTML escapes scene strings and uses inline styles with no remote resources. Local export writes a temporary sibling and replaces the requested destination after successful serialization. The serializer omits system paths and user details by design and masks common path and credential patterns in labels. Arbitrary labels still require human review.

## Blender references

- [Evaluated dependency graph and temporary meshes](https://docs.blender.org/api/5.3/bpy.types.Depsgraph.html)
- [BVHTree](https://docs.blender.org/api/5.3/mathutils.bvhtree.html) and [BMesh](https://docs.blender.org/api/5.3/bmesh.html)
- [Operators](https://docs.blender.org/api/5.3/bpy.types.Operator.html) and [WindowManager](https://docs.blender.org/api/5.3/bpy.types.WindowManager.html)
- [Translation API](https://docs.blender.org/api/5.3/bpy.app.translations.html)
