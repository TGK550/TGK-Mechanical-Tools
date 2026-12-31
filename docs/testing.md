# Verification and performance

## Reproduce

From the source root use Python 3.11+ and Blender 5.3.1. Set `--blender` to the executable path if necessary.

```sh
python scripts/check.py --blender blender --benchmark
```

The script launches separate CPU background processes with factory defaults, offline mode, auto-execution disabled, a two-thread setting and temporary Blender resource directories under `.local/`. It runs the official `extension validate`, `build`, `install-file` and `remove` commands. It verifies the user repository location before installation and checks for removal in another Blender process. A ZIP member check compares paths and bytes with the runtime tree. Examples and tests remain in the source distribution.

## Recorded run

Windows, Blender **5.3.1** (build `6dba84d904e6`), 2026-12-31. **68 test methods passed, 0 failed**. Subtests, benchmark repetitions and packaging operations are excluded from this count.

| Suite | Passed | Selected checks |
| --- | ---: | --- |
| [Surface](../tests/test_surface.py) | 14 | Rotated and mirrored parts, 180 seeded pose cases within one method, tangencies, edge distances, containment, modifiers and exclusions |
| [Inspectors](../tests/test_inspectors.py) | 20 | Topology, winding, scales, threshold dimensions, references, origins and cleanup |
| [Examples](../tests/test_examples.py) | 12 | Eight independent fixtures, nominal motion, defect codes, crossings at frames 9–13 and reference gap |
| [Installed ZIP](../tests/test_installed.py) | 22 | Registration cycle, scopes, navigation, animation, modal steps, cancellation and errors, panel API, unit conversion, all report formats and stale results |

The test log intentionally includes diagnostic messages for a missing bone, invalid input, an injected runtime error, a result limit and a renamed part. Suite success requires the expected behavior in these cases. The archive passed source and ZIP validation, comparison against 13 runtime files, isolated installation, activation, deactivation, reactivation and removal.

### CPU measurements

Three calls of the installed operator per row. Values are wall-clock milliseconds including job creation and result list updates. Setup, process startup, export and viewport drawing are excluded. Static fixtures share a default cube mesh, with centers spaced 3 Blender units along X. This favors bounding-box rejection. The animation fixture is `collision` sampled every frame from 1 to 21.

| Inspection | Objects | Findings | Three runs (ms) | Median (ms) |
| --- | ---: | ---: | --- | ---: |
| Interference | 10 | 0 | 2.272, 1.137, 1.111 | 1.137 |
| Interference | 50 | 0 | 5.297, 4.969, 5.221 | 5.221 |
| Interference | 150 | 0 | 19.318, 14.403, 14.693 | 14.693 |
| Geometry | 10 | 0 | 1.522, 1.261, 1.251 | 1.261 |
| Geometry | 50 | 0 | 5.622, 6.136, 5.562 | 5.622 |
| Geometry | 150 | 0 | 17.312, 16.954, 16.704 | 16.954 |
| Clearance | 10 | 45 | 2.471, 1.927, 1.990 | 1.990 |
| Clearance | 50 | 1,225 | 26.136, 35.859, 31.286 | 31.286 |
| Animation | 4 | 5 | 17.580, 17.189, 13.478 | 17.189 |

These are small synthetic workloads. Intersecting, dense, concave or heavily modified objects can take much longer. The UI yields between work units, so interactive elapsed time differs from the background measurements.

### Interactive checks for maintainers

The automated run exercises registration and panel draw calls with a test layout validated against Blender RNA. Modal tests inject timer and Escape events. Physical input, monitor scaling, visible layout, the file chooser and localization on a live desktop remain manual checks.

1. Install the ZIP, then inspect [collision](../examples/README.md). Verify five selectable rows, first frame 9 and frame recovery.
2. Set a long frame range and cancel by button and Esc. Check the cursor, progress display, original frame and previous report.
3. On `clean` check the gap bar at 200 and 300 mm. Try a narrow and a wide sidebar.
4. Export to each format, view escaped labels, then disable and remove the extension. Confirm the tab disappears.

## Resumen en español

Se aprobaron los 68 métodos de prueba en Blender 5.3.1 para Windows. Los tiempos son medianas de tres ejecuciones en segundo plano. Los cubos separados favorecen el descarte rápido. Las escenas complejas pueden tardar más. El panel se probó contra la API y con eventos simulados. La presentación visual, el selector de archivos y los controles físicos requieren una comprobación interactiva.
