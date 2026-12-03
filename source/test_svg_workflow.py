"""Offscreen integration check in an isolated process and configuration directory."""
import os
import subprocess
import sys
import unittest


class SVGWorkflowTest(unittest.TestCase):
    def test_import_order_tree_and_export(self):
        result = subprocess.run(
            [sys.executable, __file__, '--worker'],
            capture_output=True, text=True, timeout=30,
            env=dict(os.environ, QT_QPA_PLATFORM='offscreen'),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


def worker():
    import os,tempfile
    from pathlib import Path
    os.environ['QT_QPA_PLATFORM']='offscreen'
    tmp=tempfile.TemporaryDirectory()
    os.environ['CONTOURCAM_CONFIG_DIR']=tmp.name
    import dxf2gcode.__main__ as main
    import dxf2gcode.globals.globals as g
    from dxf2gcode.globals.config import MyConfig
    from PyQt5.QtWidgets import QApplication
    g.config=MyConfig();g.config.mode3d=False;g.quiet=True
    from dxf2gcode_ui5 import Ui_MainWindow
    from dxf2gcode.gui.canvas2d import MyGraphicsScene,ShapeGUI
    from dxf2gcode.core.customgcode import CustomGCode
    from dxf2gcode.postpro.ordering import STRATEGIES
    main.Ui_MainWindow=Ui_MainWindow
    main.MyGraphicsScene=MyGraphicsScene
    main.Shape=ShapeGUI
    g.config=MyConfig();g.config.mode3d=False;g.quiet=True
    app=QApplication([])
    window=main.MainWindow(app);g.window=window
    path=Path(tmp.name)/'drawing.svg'
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="50mm" viewBox="0 0 100 50"><g id="Layer 10"><rect x="0" y="0" width="5" height="5"/><circle cx="50" cy="25" r="3"/><rect x="80" width="5" height="5"/></g><g id="Layer 2"><path d="M10 10 Q20 30 30 10"/></g></svg>')
    window.filename=str(path)
    assert window.load()
    assert len(window.shapes)==4
    layer=window.layerContents[0]
    custom=CustomGCode('marker',100,'(MARKER)\n',layer)
    layer.shapes.insert(1,custom)
    window.shapes[2].setDisable(True)
    window.TreeHandler.buildLayerTree(window.layerContents)
    for strategy in STRATEGIES[1:]:
     g.config.vars.Route_Optimisation['strategy']=strategy
     g.config.vars.Route_Optimisation['first_layer']='Layer 2'
     assert window.optimizeTSP() is not False
     window.TreeHandler.updateExportOrder()
     assert sum(len(l.exp_order) for l in window.layerContents)==3
     a=next(l for l in window.layerContents if l.name=='Layer 10')
     assert a.shapes[a.exp_order_complete[1]] is custom
     out=Path(tmp.name)/(strategy+'.ngc')
     window.exportShapes(None,str(out))
     assert out.exists() and out.stat().st_size>0,strategy
     assert '(MARKER)' in out.read_text()
     print(strategy,[(l.name,l.exp_order) for l in window.layerContents],out.stat().st_size)
    print('Full SVG import, tree ordering, disabled/custom-code preservation, and exports passed.')

    # Exercise the actual dimension dialog through GUI loading, then project reload.
    from PyQt5.QtCore import QTimer
    from dxf2gcode.gui.svgsize import SVGSizeDialog
    dialogs = []
    def accept_size(drawing, parent):
        dialog = SVGSizeDialog(drawing, parent)
        dialog.width.setValue(77)
        dialog.length.setValue(81)
        dialog.units.setCurrentIndex(1)
        assert abs(dialog.width.value()-1955.8) < 1e-5
        dialog.units.setCurrentIndex(0)
        dialogs.append(dialog)
        QTimer.singleShot(0, dialog.accept)
        return dialog
    main.SVGSizeDialog = accept_size
    g.quiet = False
    assert window.load()
    assert len(dialogs) == 1
    assert '77.000 × 81.000 in' in window.artwork_dimensions.text()
    saved = window.d2g.export()
    window.svg_size_mm = None
    window.d2g.load(saved)
    assert len(dialogs) == 1, 'Project reload must not prompt again'
    assert window.svg_size_mm == (1955.8, 2057.4)
    assert '77.000 × 81.000 in' in window.artwork_dimensions.text()
    old_shapes = window.shapes
    def cancel_size(drawing, parent):
        dialog = SVGSizeDialog(drawing, parent)
        QTimer.singleShot(0, dialog.reject)
        return dialog
    main.SVGSizeDialog = cancel_size
    assert window.load() is False
    assert window.shapes is old_shapes
    print('Dimension confirmation, unit switching, project persistence, and cancellation passed.')


if __name__ == '__main__':
    if '--worker' in sys.argv:
        worker()
    else:
        unittest.main()
