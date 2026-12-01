# ContourCAM

ContourCAM converts drawings and patterns into machine toolpaths and G-code.
Its format-neutral name reflects the project's direction beyond DXF-only inputs.
The current application supports DXF and external-tool-based PDF/PostScript import.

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
Native app bundle creation is not part of this migration. Qt UI/resource and
translation maintenance tools remain in `source/` because uv does not replace
them. See `source/README.txt` for upstream background and `license` for GPLv3.

## Naming compatibility

The package and primary command are `contourcam`. The `dxf2gcode` command remains
available as a compatibility alias. Internal Python modules, `.d2g` project-file
headers, and historical build scripts retain their upstream names for compatibility.
The local checkout directory is still `dxf-to-gcode`, as shown in the run commands.
