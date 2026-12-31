<p align="center">
  <img src="assets/logo.svg" width="560" alt="TGK Mechanical Tools — TGK Studios Open Source Division">
</p>

**TGK Mechanical Tools** is a free, open-source Blender extension. Find the first sampled frame where two parts intersect, estimate the gap between their surfaces, and save the results for an assembly review.

**[Download extension 1.0.0 (ZIP)](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/tgk_mechanical_tools-1.0.0.zip)** · [SHA-256](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/tgk_mechanical_tools-1.0.0.zip.sha256) · **[Full demo (MP4, 60 s)](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/TGK_Mechanical_Tools_Official_Demo_1.0.mp4)** · [Español](README.es.md)

Tested on **Blender 5.3.1 for Windows** · Local CPU processing · [GPL-3.0-or-later](LICENSE)

<p align="center">
  <a href="https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/TGK_Mechanical_Tools_Official_Demo_1.0.mp4">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/TGK550/TGK-Mechanical-Tools/main/assets/demo-thumbnail.jpg">
      <img src="assets/demo.webp" width="896" alt="The slider intersects the stop at frame 9. Open the full MP4 demonstration.">
    </picture>
  </a>
</p>

[1080p MP4 · 58.6 MB](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/TGK_Mechanical_Tools_Official_Demo_1.0.mp4) · [Still image](assets/demo-thumbnail.jpg) · [User manual](docs/manual.md) · [All eight examples](examples/README.md)

The video combines Blender panel captures with studio renders of the example scenes. Hatching added in the edit highlights the overlap. The extension reports the affected objects and sampled frames.

## Reproduce the first intersection

1. **Install.** [Verify the checksum](docs/installation.md), then choose **Edit → Preferences → Add-ons → menu → Install from Disk**. Select the extension ZIP without extracting it and enable **TGK Mechanical Tools**.
2. **Create the scene.** Download [`examples/generate.py`](examples/generate.py) separately. Open it in Blender’s Text Editor, review it and run the default `collision` case. The script creates a new scene and selects all four parts.
3. **Scan.** In Object Mode, stop playback and press **N** in the 3D Viewport. Open **TGK Mechanical Tools → Overview** and set **Scope** to **Selected**. Under **Interference**, keep **Contact tolerance** at `0.00001 m`.
4. **Inspect.** In **Animation**, set **Start** to 1, **End** to 21, **Step** to 1 and all jump limits to 0. Choose **Validate motion**. Select the first row and choose **Go to result**.

Blender should select `Slider` and `Stop` at **frame 9**. The same two parts intersect in **five consecutive frames (9–13)**. Use **Reports → Export report** before running another inspection.

![Top view of the crossing at frame 9 with the five affected samples marked on the timeline](examples/collision.svg)

## Choose an inspection

To try another example, change `DEFAULT_CASE` near the top of `generate.py` and run the script again. Each run creates a separate scene.

| Example | What to try |
| --- | --- |
| `gears`<br>`fasteners` | **Interference** · Distinguish overlapping bounds, contact and intersecting mesh surfaces. |
| `collision`<br>`piston` | **Animation** · Find affected frames, invalid transforms and jumps in position, rotation or scale. |
| `bearing`<br>`clean` | **Clearance** · Compare estimated gaps in millimetres with a minimum you set. |
| `arm` | **Assembly** · Trace parents, origins, constraints and missing references. |
| `defects` | **Geometry** · Inspect duplicate vertices, open edges, degenerate faces, winding and scale. |
| Any | **Reports** · Save the last completed inspection as JSON, CSV or standalone HTML. |

**Change one requirement.** In `clean`, the estimated gap is **250 mm**. Set **Minimum gap** to 300 mm and choose **Measure gaps**. The scan flags `LOW_CLEARANCE`. Repeat at 200 mm and the warning clears without moving either part.

**Trace a joint.** In `arm`, select all components and run **Inspect assembly**. Follow the parent of each component from `Fork` to `Elbow`, `Shoulder` and `Turntable`.

## Accuracy and privacy

- A bounding-box candidate alone does not establish a collision. A fully enclosed part can escape a surface test, and motion between sampled frames can go undetected.
- Clearance is an unsigned surface estimate. Check the scene scale and verify critical fits independently. A zero gap gives no penetration depth.
- Inspections run locally without an account, telemetry or additional Python packages. Reports can include object and collection names. Review them before sharing.

[Known limitations](docs/limitations.md) · [Surface algorithms](docs/surfaces.md) · [Geometry and assembly checks](docs/inspectors.md)

## Verification and contributions

**68 tests passed, 0 failed** on Blender 5.3.1 for Windows. The [test record](docs/testing.md) covers 14 surface tests, 20 inspector tests, 12 example tests and 22 tests of the installed ZIP. Run the suite from the source root with Python 3.11 or newer and Blender on your PATH.

```sh
python scripts/check.py --blender blender
```

To [report a bug](.github/ISSUE_TEMPLATE/bug_report.md), include a minimal example, both version numbers, the scene scale and the expected and observed results. For a fix, branch from `main`, add a regression test and describe how you verified it. Contributions in English and Spanish are welcome.

[Contributing](CONTRIBUTING.md) · [Development](docs/development.md) · [Architecture and reports](docs/technical.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md)

Copyright © 2026 TGK Studios. Distributed under [GPL-3.0-or-later](LICENSE) without warranty.
