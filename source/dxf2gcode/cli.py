"""Installed command entry point."""
import runpy


def main():
    runpy.run_module("dxf2gcode", run_name="__main__")
