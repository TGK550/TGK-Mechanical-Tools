# Development guide

Use Blender 5.3.1 and Python 3.11 or newer for the build driver. Blender supplies `bpy`, `bmesh` and `mathutils` at runtime. Development and testing require no pip packages. Use a fresh checkout and run commands from the repository root.

| Location | Responsibility |
| --- | --- |
| `blender_manifest.toml` and `__init__.py` | Package metadata and registration |
| `core/` | Analysis iterator, mesh snapshots, geometric predicates, topology and component records |
| `operators/` | Modal and background entry points, selection, export and cleanup |
| `panels/` and `properties/` | Viewport sidebar, list, session state and preferences |
| `utils/` | Report serialization and translations |
| `examples/` and `tests/` | Procedural fixtures and isolated tests |
| `scripts/` | Build checks and repeatable measurements |
| `assets/` and `docs/` | Vector identity, examples and reference material |

## Local workflow

```sh
python scripts/check.py --blender blender --benchmark
```

If Blender is outside PATH, pass the quoted executable path. The driver creates an isolated environment, validates the manifest, builds into `dist/`, validates the archive, compares every runtime file against source, installs, tests and removes the extension. It writes a checksum only after a successful run. See [testing](testing.md).

For a build-only iteration with an existing `dist/` directory, run

```sh
blender --background --factory-startup --disable-autoexec --offline-mode --command extension validate
blender --background --factory-startup --disable-autoexec --offline-mode --command extension build --output-dir dist
blender --background --factory-startup --disable-autoexec --offline-mode --command extension validate dist/tgk_mechanical_tools-1.0.0.zip
```

Keep Blender data access on the main thread. A new diagnostic should emit a plain dictionary with severity, code, objects, message and JSON-compatible details. Yield periodically on large loops. Free temporary meshes and BMesh objects in `finally` blocks. Avoid keeping evaluated RNA references across graph updates. Do not evaluate text blocks, drivers or arbitrary file contents.

Add one positive fixture and one control. Add a cancellation test when introducing a long-lived resource. Keep codes stable, add labels to `utils/translations.py` and update the relevant manual and limitation notes. See [contribution guidelines](../CONTRIBUTING.md).

## Release checks

Keep the extension version in the manifest and `core/__init__.py` synchronized. Review the changelog, release filenames, links and benchmark conditions. Inspect staged files and the exact archive for private content and unwanted dependencies. Check both activation and removal in a clean profile. Verify the published assets with a fresh download and a local digest comparison.
