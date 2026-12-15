# Hollow Reliquaries

Three original, editable Blender display sculpts inspired by the BleachSMP bestiary. They are separate from the Java plugin and do not replace the Minecraft resource pack.

- **Gillian · The Bell Mourner.** A deep, tattered shroud, radial bone ruff and pierced ceramic mask.
- **Adjuchas · The Dune Strider.** A six-limbed predator with exposed ribs and an articulated tail.
- **Vasto Lorde · The Broken Crown.** A horned humanoid with a divided mask, a Hollow aperture and bladed arms.

## The edition

Download **Hollow-Reliquaries** from a successful **Hollow reliquaries | Blender studio** Actions run. Open `contact-sheet.jpg` to preview all three. Each `specimen-*` folder includes:

| File | Contents |
|---|---|
| `*.blend` | Editable creature parts, procedural shaders, display plinth, camera and studio lights |
| `*.glb` | Standalone, creature-only meshes and PBR materials; no floor, cameras or lamps |
| `*.png`, `*-detail.png` | Full-length Cycles photograph and a detail portrait |
| `*-orbit.mp4` | Silent four-second, 360° rotating study |
| `model.json` | Object and vertex counts, bounds, Blender version and CI run ID |

The GLBs preserve the geometry and base materials, but not the Cycles-specific procedural surface grain. These sculpts are posed, not rigged or engineered for 3D printing.

## Rebuild on CI

The dedicated workflow renders on GitHub-hosted Ubuntu CPU runners. Each subject is built in its own job; the catalogue job verifies the files, assembles the contact sheet and generates SHA-256 checksums. The workflow is push-triggered on `art/hollow-reliquaries` for changes under this directory or to the workflow itself. No render step is required on the client machine.
