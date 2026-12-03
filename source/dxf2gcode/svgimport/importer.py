"""Import SVG outlines in millimeters (96 CSS pixels per inch).

Curves are approximated with line segments at the configured fitting tolerance.
SVG Y coordinates are flipped about the document's lower edge for CAM coordinates.
"""
import math
import re
from types import SimpleNamespace
import xml.etree.ElementTree as ET

from svgelements import SVG, Group, Shape, Path, Move, Close, Line

import dxf2gcode.globals.globals as g
from dxf2gcode.core.point import Point
from dxf2gcode.core.linegeo import LineGeo
from dxf2gcode.dxfimport.classes import ContourClass
from dxf2gcode.dxfimport.importer import LayerClass, EntitiesClass, BlocksClass

MM_PER_PX = 25.4 / 96
INKSCAPE = '{http://www.inkscape.org/namespaces/inkscape}'


def validate_stylesheet(text):
    """Accept only simple paint rules that cannot change imported outlines.

    This is deliberately a restricted CSS subset, not a general CSS parser.
    Reject unknown syntax instead of silently losing geometry or visibility.
    """
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    selector = r'(?:[.#]?[A-Za-z_][\w-]*)(?:\s*,\s*[.#]?[A-Za-z_][\w-]*)*'
    rule = re.compile(r'\s*' + selector + r'\s*\{([^{}]*)\}')
    paint = {'fill', 'stroke', 'stroke-width', 'stroke-miterlimit',
             'stroke-linecap', 'stroke-linejoin', 'stroke-dasharray',
             'stroke-dashoffset', 'fill-rule'}
    while text.strip():
        match = rule.match(text)
        if not match:
            raise ValueError('SVG stylesheet syntax is not supported; use simple paint-only rules')
        for declaration in match[1].split(';'):
            if not declaration.strip():
                continue
            key, separator, value = declaration.partition(':')
            if (not separator or key.strip().lower() not in paint
                    or not re.fullmatch(r'[\w\s#.,%+\-]+', value.strip())):
                raise ValueError('SVG stylesheet supports only plain fill/stroke appearance; '
                                 'convert geometry, visibility, and effects styles to paths first')
        text = text[match.end():]


def flatten(segment, tolerance, scale_x=1, scale_y=1):
    """Adaptively subdivide curved segments in final millimeter coordinates."""
    def xy(t):
        p = segment.point(t)
        point = (float(p.x) * MM_PER_PX * scale_x, float(p.y) * MM_PER_PX * scale_y)
        if not all(math.isfinite(v) for v in point):
            raise ValueError('SVG contains non-finite coordinates')
        return point

    def split(a, b, pa, pb, depth):
        # Compare several curve samples with the corresponding chord positions.
        error = max(math.dist(xy(a + (b-a)*f),
                              (pa[0]+(pb[0]-pa[0])*f, pa[1]+(pb[1]-pa[1])*f))
                    for f in (0.25, 0.5, 0.75))
        if error <= tolerance:
            return [pb]
        if depth >= 20:
            raise ValueError('SVG curve exceeds subdivision limit; increase fitting tolerance')
        mid = (a+b)/2
        pm = xy(mid)
        return split(a, mid, pa, pm, depth+1) + split(mid, b, pm, pb, depth+1)

    start, end = xy(0), xy(1)
    if isinstance(segment, (Line, Close)):
        return [start, end]
    return [start] + split(0, 1, start, end, 0)


class ReadSVG:
    def __init__(self, filename, size_mm=None):
        try:
            root = ET.parse(filename).getroot()
        except ET.ParseError as error:
            raise ValueError(f'Invalid SVG XML: {error}') from error
        if root.tag.split('}')[-1] != 'svg':
            raise ValueError('Expected an SVG document')
        unsupported = {'text', 'image', 'foreignObject', 'clipPath', 'mask',
                       'filter', 'use', 'symbol'}
        for node in root.iter():
            tag = node.tag.split('}')[-1]
            if tag == 'style':
                validate_stylesheet(''.join(node.itertext()))
            if tag in unsupported:
                raise ValueError(f'SVG {tag} is not supported; convert to plain vector paths first')
            if any(k in node.attrib or k + ':' in node.attrib.get('style', '').replace(' ', '')
                   for k in ('clip-path', 'mask', 'filter')):
                raise ValueError('SVG clipping, masks, and filters must be converted to paths first')
        drawing = SVG.parse(filename, reify=True, ppi=96, on_error='raise')
        self.layers = []
        self.blocks = BlocksClass(Entities=[])
        self.entities = EntitiesClass(Name='Entities', geo=[], cont=[])
        tolerance = max(float(g.config.fitting_tolerance), 0.000001)
        height = float(drawing.height) * MM_PER_PX
        self.page_size_mm = (float(drawing.width) * MM_PER_PX, height)
        self.source_dimensions = (root.get('width', 'unspecified'), root.get('height', 'unspecified'))
        layer_numbers = {}
        paths = []

        def visit(element, layer='0'):
            attrs = element.values.get('attributes', {})
            if isinstance(element, Group):
                layer = attrs.get(INKSCAPE+'label') or attrs.get('id') or layer
                for child in element:
                    visit(child, layer)
            elif isinstance(element, Shape):
                if element.values.get('visibility') in ('hidden', 'collapse'):
                    return
                path = Path(element)
                path.reify()
                if path.bbox() is not None:
                    paths.append((layer, path))
        visit(drawing)
        if not paths:
            raise ValueError('SVG contains no supported visible vector geometry')
        bounds = [path.bbox() for _, path in paths]
        self.artwork_size_mm = (
            (max(b[2] for b in bounds)-min(b[0] for b in bounds))*MM_PER_PX,
            (max(b[3] for b in bounds)-min(b[1] for b in bounds))*MM_PER_PX)
        scale_x = scale_y = 1
        if size_mm is not None:
            if (len(size_mm) != 2 or any(not math.isfinite(v) or v < 0 for v in size_mm)
                    or any((v == 0) != (original == 0)
                           for v, original in zip(size_mm, self.artwork_size_mm))):
                raise ValueError('SVG artwork dimensions must be positive; zero-size axes must remain zero')
            scale_x, scale_y = [v/original if original else 1
                               for v, original in zip(size_mm, self.artwork_size_mm)]
            self.artwork_size_mm = tuple(size_mm)
        height *= scale_y
        for layer, path in paths:
            for subpath in path.as_subpaths():
                geos = []
                closed = False
                for segment in subpath:
                    if isinstance(segment, Move):
                        continue
                    closed = closed or isinstance(segment, Close)
                    points = flatten(segment, tolerance, scale_x, scale_y)
                    for a, b in zip(points, points[1:]):
                        if math.dist(a, b) > 1e-12:
                            geos.append(LineGeo(Point(a[0], height-a[1]),
                                                Point(b[0], height-b[1])))
                if not geos:
                    continue
                if layer not in layer_numbers:
                    layer_numbers[layer] = len(self.layers)
                    self.layers.append(LayerClass(len(self.layers), layer))
                nr = len(self.entities.geo)
                self.entities.geo.append(SimpleNamespace(
                    Typ='SVG', Layer_Nr=layer_numbers[layer], geo=geos))
                self.entities.cont.append(ContourClass(
                    cont_nr=nr, closed=int(closed), order=[[nr, 0]],
                    length=sum(geo.length for geo in geos)))
        if not self.entities.geo:
            raise ValueError('SVG contains no supported visible vector geometry')
        g.config.metric = 1
        g.config.update_tool_values()
