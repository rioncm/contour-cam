import unittest
from types import SimpleNamespace as NS
from dxf2gcode.postpro.ordering import order_paths


def shape(x, y=0):
    return NS(BB=NS(Ps=NS(x=x-1,y=y-1),Pe=NS(x=x+1,y=y+1)), calc_bounding_box=lambda: None)


def layer(name, order, breaks=False):
    return NS(name=name, exp_order=list(order), isBreakLayer=lambda: breaks)


class OrderingTest(unittest.TestCase):
    def test_radial_order_and_stable_ties(self):
        shapes = [shape(-10), shape(0), shape(10), shape(4)]
        layers = [layer('0', [0, 1, 2, 3])]
        order_paths(layers, shapes, 'center_out')
        self.assertEqual(layers[0].exp_order, [1, 3, 0, 2])
        order_paths(layers, shapes, 'edge_in')
        self.assertEqual(layers[0].exp_order, [0, 2, 3, 1])

    def test_center_is_global_not_per_layer(self):
        layers = [layer('A', [0, 1]), layer('B', [2])]
        order_paths(layers, [shape(0),shape(10),shape(100)], 'center_out')
        self.assertEqual(layers[0].exp_order, [1, 0])

    def test_number_order_and_unnumbered_stability(self):
        layers = [layer(n, []) for n in ['Layer 10', 'plain', 'Layer 2', 'other', 'Layer 1']]
        order_paths(layers, [], 'layer_number')
        self.assertEqual([l.name for l in layers], ['Layer 1','Layer 2','Layer 10','plain','other'])

    def test_first_layer_and_break_position(self):
        layers = [layer('A',[0]),layer('BREAKS',[1],True),layer('B',[2,3])]
        order_paths(layers, [shape(0),shape(1000),shape(10),shape(5)], 'layer_first_center_out', 'B')
        self.assertEqual([l.name for l in layers], ['B','BREAKS','A'])
        self.assertEqual(layers[0].exp_order, [3,2])

    def test_missing_first_layer_does_not_mutate(self):
        layers = [layer('A',[0])]
        with self.assertRaises(ValueError):
            order_paths(layers,[shape(0)],'layer_first_edge_in','missing')
        self.assertEqual(layers[0].exp_order,[0])
