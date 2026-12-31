![TGK Mechanical Tools — TGK Studios Open Source Division](assets/logo.svg)

[Español mexicano](README.es.md) · [Installation](docs/installation.md) · [User manual](docs/manual.md) · [Examples](examples/README.md) · [Testing](docs/testing.md)

# TGK Mechanical Tools

Review an assembly before you animate it, then find the frames where parts meet. This free Blender extension checks evaluated mesh surfaces, inspects topology and hierarchy, measures approximate gaps and exports a local report. It runs on the CPU without a service, account, telemetry or additional Python packages.

**Version 1.0.0** · Tested with **Blender 5.3.1** on Windows · [GPL-3.0-or-later](LICENSE)

## Try a known collision

1. Download the [installable extension ZIP](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/tgk_mechanical_tools-1.0.0.zip) and [checksum](https://github.com/TGK550/TGK-Mechanical-Tools/releases/download/v1.0.0/tgk_mechanical_tools-1.0.0.zip.sha256). Keep the ZIP compressed.
2. Open **Edit → Preferences → Add-ons → menu → Install from Disk**. Select the ZIP and enable the extension.
3. Open the [example generator](examples/generate.py) in Blender's Text Editor. Review it and run it with the default `collision` case. It creates a separate scene.
4. In the 3D Viewport press **N**. Open **TGK Mechanical Tools → Animation**, enter **1–21** with a step of **1**, and choose **Validate motion**.
5. The first intersection is at **frame 9**. Choose **Go to result** to select the slider and stop. Export the five affected frames from **Reports**.

![Plan of the synthetic slider at frame 9 with a strip showing all sampled frames](examples/collision.svg)

## Pick an inspection

| If you want to… | Open | What you get |
| --- | --- | --- |
| Check a pair or collection | Interference | Separate findings for bounds candidates, contacts and surface intersections |
| Review an animation | Animation | First problem, sampled frames, invalid transforms and configurable jumps |
| Check a model before assembly | Geometry | Base topology, winding, duplicates, transforms and evaluated dimensions |
| Trace a mechanism | Assembly | Component counts, hierarchy, origins, constraints and missing references |
| Compare spacing against an allowance | Clearance | Estimated surface gaps in mm, smallest first |
| Share a review locally | Reports | JSON, CSV or standalone HTML for the most recent completed inspection |

**Interpretation matters.** Two meshes can share a bounding box without touching. A fully enclosed part can evade a surface test. A zero gap may be intentional. Sampling can miss motion between frames. Verify critical fits with appropriate engineering methods. See the [known limitations](docs/limitations.md).

## Project resources

- [Surface algorithms and numerical limits](docs/surfaces.md) · [Geometry and assembly reference](docs/inspectors.md)
- [Architecture and report data](docs/technical.md) · [Development](docs/development.md) · [Test results](docs/testing.md)
- [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md)
- [Changes](CHANGELOG.md) · [Roadmap](ROADMAP.md)

Copyright © 2026 TGK Studios. You may redistribute and modify this software under version 3 of the GNU General Public License or any later version. Provided without warranty.
