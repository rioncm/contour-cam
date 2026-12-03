import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import dxf2gcode.globals.globals as g
from dxf2gcode.svgimport.importer import ReadSVG


class SVGImportTest(unittest.TestCase):
    def setUp(self):
        self.old_config = g.config
        g.config = SimpleNamespace(fitting_tolerance=0.01, metric=0,
                                   update_tool_values=lambda: None)
        self.temp = tempfile.TemporaryDirectory()

    def tearDown(self):
        g.config = self.old_config
        self.temp.cleanup()

    def read(self, body, attrs='width="96" height="96"', size_mm=None):
        path = Path(self.temp.name)/'test.svg'
        path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" {attrs}>{body}</svg>')
        return ReadSVG(str(path), size_mm)

    def test_artwork_dimensions_exclude_page_margins(self):
        result = self.read('<rect x="10" y="20" width="60" height="50"/>',
                           size_mm=(77*25.4, 81*25.4))
        self.assertEqual(result.page_size_mm, (25.4, 25.4))
        points = [p for geo in result.entities.geo[0].geo for p in (geo.Ps, geo.Pe)]
        self.assertAlmostEqual(max(p.x for p in points)-min(p.x for p in points), 1955.8)
        self.assertAlmostEqual(max(p.y for p in points)-min(p.y for p in points), 2057.4)

    def test_resized_curves_are_flattened_at_final_size(self):
        body = '<path d="M0 0 Q48 96 96 0"/>'
        small = self.read(body)
        large = self.read(body, size_mm=(1955.8, 2057.4))
        self.assertFalse(large.entities.cont[0].closed)
        self.assertGreater(len(large.entities.geo[0].geo), len(small.entities.geo[0].geo))

    def test_invalid_dimensions_rejected_and_zero_axis_preserved(self):
        for size in ((0, 10), (-1, 10), (float('inf'), 10), (float('nan'), 10)):
            with self.subTest(size=size), self.assertRaises(ValueError):
                self.read('<rect width="10" height="10"/>', size_mm=size)
        result = self.read('<path d="M0 0 L96 0"/>', size_mm=(1955.8, 0))
        self.assertAlmostEqual(result.entities.geo[0].geo[0].length, 1955.8)

    def test_units_viewbox_transform_and_layer(self):
        result = self.read('<g id="Layer 2" transform="translate(10,0)"><rect width="20" height="10"/></g>',
                           'width="100mm" height="50mm" viewBox="0 0 100 50"')
        geo = result.entities.geo[0].geo
        self.assertAlmostEqual(geo[0].Ps.x, 10, places=4)
        self.assertAlmostEqual(geo[0].Ps.y, 50, places=4)
        self.assertAlmostEqual(geo[0].Pe.x, 30, places=4)
        self.assertEqual(result.layers[0].name, 'Layer 2')
        self.assertTrue(result.entities.cont[0].closed)
        self.assertEqual(g.config.metric, 1)

    def test_separate_open_and_closed_subpaths(self):
        result = self.read('<path d="M0 0 L10 0 M20 0 L30 0 L30 10 Z"/>')
        self.assertEqual([c.closed for c in result.entities.cont], [0, 1])
        self.assertEqual(len(result.entities.geo[0].geo), 1)

    def test_curves_circle_ellipse_and_polygon(self):
        result = self.read('<path d="M0 0 C0 20 20 20 20 0 Q30 20 40 0 A10 10 0 0 1 60 0"/>'
                           '<circle cx="20" cy="20" r="5"/><ellipse cx="40" cy="40" rx="5" ry="10"/>'
                           '<polygon points="0,0 10,0 10,10"/>')
        self.assertEqual(len(result.entities.cont), 4)
        self.assertGreater(len(result.entities.geo[0].geo), 10)
        self.assertEqual([c.closed for c in result.entities.cont], [0, 1, 1, 1])

    def test_hidden_geometry_is_excluded(self):
        result = self.read('<g display="none"><rect width="50" height="50"/></g><line x2="10" y2="10"/>')
        self.assertEqual(len(result.entities.geo), 1)

    def test_pixels_convert_to_mm(self):
        result = self.read('<line x2="96"/>')
        self.assertAlmostEqual(result.entities.geo[0].geo[0].length, 25.4)

    def test_paint_stylesheet_preserves_open_paths_and_dimensions(self):
        result = self.read('<defs><style>/* exported appearance */ '
                           '.cls-1{fill:none;stroke:#000000;stroke-miterlimit:10}'
                           '</style></defs><g id="Layer_1">'
                           '<path class="cls-1" d="M0 0 L96 0"/></g>')
        self.assertEqual(len(result.entities.cont), 1)
        self.assertFalse(result.entities.cont[0].closed)
        self.assertAlmostEqual(result.entities.geo[0].geo[0].length, 25.4)
        self.assertEqual(result.layers[0].name, 'Layer_1')

    def test_geometry_visibility_and_complex_css_are_rejected(self):
        for css in ('.a{display:none}', '.a{visibility:hidden}',
                    '.a{clip-path:url(#clip)}', '.a{transform:scale(2)}',
                    '@import "external.css";', '@media print {.a{stroke:black}}',
                    '.a{fill:url(#pattern)}', '.a{opacity:0}'):
            with self.subTest(css=css), self.assertRaisesRegex(ValueError, 'stylesheet'):
                self.read(f'<style>{css}</style><path class="a" d="M0 0 L10 0"/>')

    def test_unsupported_content_is_rejected(self):
        for body in ('<text>Hi</text>', '<image href="file.png"/>', '<clipPath/>', '<use href="#a"/>'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.read(body)

    def test_empty_svg_is_rejected(self):
        with self.assertRaises(ValueError):
            self.read('')
