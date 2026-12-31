# Geometry and assembly reference

Use **Geometry** for a part's base mesh, then **Assembly** for the components as
Blender evaluates them at the current frame. Both scans work in Object Mode.
Neither applies modifiers, changes origins, merges vertices nor fixes winding.

## Geometry

| Finding | Interpretation and next check |
| --- | --- |
| `DUPLICATE_VERTICES` | Count of vertices with at least one other vertex within the configured distance. Three coincident vertices count as three affected vertices. Review intentional seams before merging. |
| `ISOLATED_VERTICES`, `NO_FACES`, `EMPTY_MESH` | Points without edges, meshes without polygons or meshes without vertices. A modifier may use an empty mesh as procedural input. |
| `NON_MANIFOLD` | Counts separate wire edges, one-face boundaries, edges with more than two faces and junctions of disconnected closed fans. Open panels and wires alone are informational. |
| `INCONSISTENT_NORMALS` | Two faces traverse a shared two-face edge in the same direction. Check winding with Blender's Face Orientation overlay. A completely inverted shell can still have consistent winding. |
| `DEGENERATE_FACES` | A face has invalid area or area at most 10⁻⁹ times its longest edge length squared. This relative test also flags exceptionally thin slivers. |
| `NEGATIVE_SCALE`, `UNAPPLIED_TRANSFORM` | A local scale channel is negative, the world basis is mirrored, or the local rotation/scale matrix differs from identity beyond 10⁻⁶. Inspect rigging and parent transforms before changing them. Translation by itself is ordinary placement. |
| `INVALID_VERTEX`, `INVALID_TRANSFORM` | Non-finite coordinates, a non-finite matrix or an invalid or zero world determinant prevent reliable inspection. Resolve these first. |
| `EMPTY_OBJECT` | A leaf empty without data, animation, instancing or constraints. It may still serve as a rig target or alignment marker. |
| `DIMENSIONS` | At least one evaluated dimension is outside the configured range or is invalid. A zero bound disables that side of the range. A positive minimum includes zero-thickness panels. |

Topology uses a temporary BMesh of the **original** mesh. The world linear
transform includes parent scale and shear. Translation drops out of distances
and areas, so a large scene offset does not reduce precision in these tests.
A balanced KD-tree supplies two nearest neighbors per vertex. A zero tolerance
accepts coincident coordinates at Blender's working precision. Dimensions use
Blender's evaluated `Object.dimensions`, including modifiers, along the object
axes. Lengths in the core API and diagnostic details use Blender units (BU).

Example: on a default cube, set an Array modifier to three copies at a relative
X offset of 1. An upper dimension limit of 5 BU flags the 6 BU extent. Assembly
counts 24 evaluated vertices and 36 triangles. Geometry still checks the eight
base vertices for duplicates. A clean base mesh does not rule out defects
introduced by modifiers, shape keys or generated geometry.

## Assembly

Each `COMPONENT` row identifies one object. The structured details include its
direct collection memberships, parent and parent type, child names, object and
pose-bone constraints, world origin and evaluated mesh counts. Children and
constraint targets may lie outside the scan scope. Objects in multiple
collections can occur in several collection groups. Count each component once
for a scene total. Separate objects sharing a mesh each count toward that total.
Non-mesh objects have zero mesh counts. Collection instances are not expanded.

- **Pivot review**. The origin is the evaluated world translation. The
  `center_offset` vector points from it to the evaluated bounding-box center in
  world coordinates. `OFFSET_ORIGIN` identifies a local origin outside the local
  box, with a relative margin of 10⁻⁶ per axis. A hinge may deliberately rotate
  around an external point. This check does not locate the center of mass or
  inspect the current viewport pivot mode.
- **References**. `MISSING_REFERENCE` checks missing object data, image empties,
  collection instances, parent bones and mesh parent vertex indices. It checks
  common constraint targets, armature bones, vertex groups, custom spaces,
  actions, assigned clip mode and transform cache slots. Modifier checks cover
  Armature, Curve, Lattice, Mesh Deform, Hook, Boolean object operands,
  Shrinkwrap and Surface Deform. Optional pivot targets can remain empty.
- **Constraint state**. `INVALID_CONSTRAINT` reports unmuted constraints Blender
  marks invalid at the current evaluation. The inventory includes muted
  constraints, influence and target names. A missing slot in an inactive
  constraint can be intentional.

The scan never follows filesystem paths. It cannot establish whether external
files exist, infer deleted links that Blender has already cleared, verify every
node or driver input, or prove a mechanism is physically sound.

## Implementation and testing

Both generators yield dictionaries for findings and `None` at checkpoints.
Closing the geometry generator releases the BMesh in a `finally` block.
Conversion, KD-tree balancing and Blender dependency evaluation are synchronous
operations. Large meshes can take time before the next checkpoint.

From the repository root, in a dedicated factory session, run

```sh
blender --background --factory-startup --disable-autoexec --offline-mode --python-exit-code 1 --python tests/test_inspectors.py
```

The missing-parent-bone fixture intentionally causes a Blender dependency graph
warning about `MissingBone`. The test asserts that the inspector identifies the
missing reference.
