# ContourCAM

ContourCAM converts drawings and patterns into machine toolpaths and G-code.
Its format-neutral name reflects the project's direction beyond DXF-only inputs.
The application supports direct DXF and SVG import, plus external-tool-based
PDF/PostScript import.

## Original project

ContourCAM is an independent derivative of
[DXF2GCODE](https://github.com/dxf2gcode/dxf2gcode), whose
[SourceForge project](https://sourceforge.net/projects/dxf2gcode/) preserves
historical releases and project information. Thanks to the DXF2GCODE authors and
contributors for the original geometry, GUI, and postprocessor implementation.

This repository retains that foundation and local customizations, including
Elektroteks support, machine profiles, drawings, and patterns. It is managed with
uv and does not require the original local source checkout at runtime.
Original copyright notices are preserved, and the project remains licensed under
GPL-3.0-or-later; see [license](license) and the retained
[upstream README](source/README.txt).

## Run

```sh
cd /Users/rion/VSCode/personal/dxf-to-gcode
uv sync --locked
uv run contourcam
```

Python 3.12 is selected by `.python-version`. uv installs the Python dependencies
in `.venv`. The checked-in generated Qt UI and resource modules allow launching
without a separate Qt compilation step.

```sh
uv run contourcam dxf/1.dxf
uv run contourcam --quiet input.dxf --export /tmp/output.ngc
uv run python -m unittest discover -s source -p 'test_*.py' -v
uv build
```

Quiet conversion still uses Qt; on a machine without a display, set
`QT_QPA_PLATFORM=offscreen` and use a configuration with `mode3d = False`.

## Configuration

ContourCAM retains `~/.config/dxf-to-gcode` and the existing Qt settings
namespace so the rename preserves saved settings and machine profiles. Override
its configuration directory with `CONTOURCAM_CONFIG_DIR`; the legacy
`DXF2GCODE_CONFIG_DIR` is also supported, with `CONTOURCAM_CONFIG_DIR` taking precedence.
The app creates a fresh default configuration on first launch. Machine profile
examples are preserved under `configs/`; copy the desired postprocessor files
into the new configuration directory's `postpro_config/` folder to use them.
The legacy `configs/config.cfg` contains old Windows paths and should not be
installed wholesale. Existing machine settings are not automatically activated.

PDF/PostScript import also requires the external `pdftops` and `pstoedit`
programs configured in the application. DXF import does not need these programs.

## Source and packaging

`pyproject.toml` and `uv.lock` are the supported dependency and build workflow.
Retired installers and desktop-packaging files are preserved in
[`archive/legacy-packaging/source/`](archive/legacy-packaging/source/); the
[archive index](archive/README.md) explains each move and links to checksums.
Qt UI/resource and translation maintenance tools remain in `source/` because uv
does not replace them. See `source/README.txt` for upstream background and
`license` for GPLv3.

## Build a standalone binary

`uv build` produces a Python wheel and source distribution, not a standalone
executable. To bundle the application with Python and its dependencies, use
[PyInstaller](https://pyinstaller.org/en/stable/usage.html). Install uv first,
then run these commands from the repository root on the target operating system
and CPU architecture. Build Windows executables on Windows, macOS binaries on
macOS, and Linux binaries on Linux.

### Library build

```sh
uv sync --locked
uv run --locked --with pyinstaller python -m PyInstaller --noconfirm --clean --onedir --name contourcam --paths source --collect-all dxf2gcode --collect-all OpenGL --specpath build source/dxf2gcode.py
```

The command works in macOS/Linux shells and Windows PowerShell. PyInstaller is
added for this invocation without changing `pyproject.toml` or `uv.lock`; its
version is not pinned by the project lockfile. The collection options include
the dynamically loaded application modules, translations, and OpenGL modules.
Build intermediates and the generated spec file go in `build/`.

## Mac App Build

For a macOS `.app`, add `--windowed` to the `--onedir` command. This also produces
`dist/contourcam.app`, which can be launched with `open dist/contourcam.app`.
Signing, notarization, and installer creation are separate release steps.

``` sh
uv sync --locked
uv run --locked --with pyinstaller python -m PyInstaller --noconfirm --clean --onedir --windowed --name contourcam --paths source --collect-all dxf2gcode --collect-all OpenGL --specpath build source/dxf2gcode.py
```
Move the `.app` file into your applications folder.

Launch the result:

```sh
# macOS or Linux
./dist/contourcam/contourcam
```

```powershell
# Windows PowerShell
.\dist\contourcam\contourcam.exe
```

Distribute the entire `dist/contourcam/` directory, including its supporting
files. The receiving computer does not need Python or uv installed. For a single
executable instead, replace `--onedir` with `--onefile` and use a different name,
such as `--name contourcam-single`; the result is `dist/contourcam-single`
(or `dist/contourcam-single.exe` on Windows).


These are manual build instructions, not a platform-tested release pipeline.
Before distributing a build, launch it on the target system, open a DXF and an
SVG, and export G-code. The configuration and machine-profile setup above still
applies. PDF/PostScript conversion still requires separately installed
`pdftops` and `pstoedit`; they are not bundled by this command.

## Naming compatibility

The package and primary command are `contourcam`. The `dxf2gcode` command remains
available as a compatibility alias. Internal Python modules, `.d2g` project-file
headers, and historical build scripts retain their upstream names for compatibility.
The local checkout directory is still `dxf-to-gcode`, as shown in the run commands.

## SVG import

Open `.svg` files from the file picker or pass them to `uv run contourcam`.
The GUI asks you to confirm **artwork width (X)** and **length (Y)** on import,
in inches or millimeters. The dialog shows the SVG's declared dimensions,
interpreted page size, and artwork bounds separately. Enter `77` and `81` with
**inches** selected for a 77 × 81 inch pattern. These dimensions exclude page
margins; width and length scale independently, so changing their ratio stretches
the pattern. Cancel leaves the current drawing intact.

The status bar shows the loaded artwork's bounding width and length in both
inches and millimeters. These are artwork bounds, not machine travel limits or
compensated toolpath extents. Saved `.d2g` projects retain the chosen SVG size.
Quiet imports do not prompt and use the SVG's interpreted dimensions unless
you provide an explicit size:

```sh
uv run contourcam --quiet svg/tessalated_topper.svg --svg-width 77 --svg-length 81 --svg-units in --strategy center_out --export /tmp/topper-77x81.ngc
```

[svgelements](https://github.com/meerk40t/svgelements) handles SVG path parsing,
transforms, and viewport scaling. Supported geometry includes paths, lines,
polylines, polygons, rectangles (including rounded corners), circles, and ellipses.
Each path subpath becomes a separate open or closed contour.

Physical dimensions and `viewBox` scaling are converted to millimeters, with
unitless/pixel dimensions interpreted at 96 pixels per inch. Y is flipped about
the document's lower edge to produce CAM coordinates. Curves are adaptively
approximated with line segments using the configured import fitting tolerance
(in millimeters for SVG); stroke width is not expanded into an outline.

Groups become layers using their Inkscape label or group ID, with ungrouped
geometry on layer `0`. Nested named groups select their own layer. Hidden
geometry is excluded. Simple stylesheets containing only fill/stroke appearance
rules are accepted; CSS that controls geometry, visibility, or effects and complex
CSS syntax are rejected. Text, raster images, clones (`use`), symbols,
clipping, masks, and filters are rejected explicitly; convert them to plain
vector paths before importing. This is an outline importer, not a rendered-image
tracer or fill/hatch generator.

## Ordering strategies

In **Options → Configuration → Output settings**, select the ordering strategy,
then use **Optimize paths** or **Optimize and export**. The existing `tsp`
strategy remains the default.

| Strategy | Behavior |
| --- | --- |
| `center_out` | Within each layer, follow an outward Archimedean spiral through enabled shape centers. |
| `edge_in` | Follow the same spiral in reverse, from the edge inward, within each layer. |
| `layer_first_center_out` | Complete the named layer first, using center-out within it and each remaining layer. |
| `layer_first_edge_in` | Complete the named layer first, using edge-in within it and each remaining layer. |
| `layer_number` | Sort layers by the first integer in their names (2 before 10), retaining shape order. |

The drawing center is the center of the combined bounding box of enabled shapes
on non-break layers. Each shape's bounding-box center is assigned to the nearest
spiral winding at its polar angle, then ordered along the spiral. The outward
guide starts on the positive X axis and winds counterclockwise; edge-in traverses
it backward. This permits small inward moves instead of jumping across the
drawing merely to maintain strictly increasing radius. Identical spiral positions
and projection errors retain their previous order.

**Spiral spacing per revolution** sets the radial distance between turns in
drawing units. Set it to `0` for automatic spacing (the median nonzero diagonal
of enabled contour bounding boxes). Smaller values create more closely spaced
turns; larger values create fewer turns. The spiral guides contour order only:
it adds no cutting geometry and does not reverse contours or relocate their
start points. Gaps in a layer and transitions between layers can still require
long travel moves.

Layer-first strategies
require the exact layer name in **First layer**; other layers retain their current
order. Unnumbered layers follow numbered layers, preserving their relative order.

These explicit ordering strategies apply to all enabled shapes, independently of
the TSP checkboxes. Custom G-code rows and disabled shapes retain their tree slots;
break layers retain their positions and continue to provide tabs. Layer boundaries
are preserved. Center-out/edge-in do not imply inner-contour/outer-contour nesting
or shortest travel distance.

For command-line conversion, `--strategy` explicitly optimizes before export:

```sh
uv run contourcam --quiet drawing.svg --strategy center_out --export output.ngc
uv run contourcam --quiet drawing.svg --strategy layer_first_edge_in --first-layer "Layer 2" --export output.ngc
uv run contourcam --quiet drawing.dxf --strategy layer_number --export output.ngc
```

The same offscreen/2D configuration requirement described above applies to quiet
conversion. Without `--strategy`, command-line export retains the current order.
