import math
import unittest
from types import SimpleNamespace as NS
from dxf2gcode.postpro.ordering import order_paths, spiral_position


def shape(x, y=0):
    return NS(BB=NS(Ps=NS(x=x-1,y=y-1),Pe=NS(x=x+1,y=y+1)), calc_bounding_box=lambda: None)


def layer(name, order, breaks=False):
    return NS(name=name, exp_order=list(order), isBreakLayer=lambda: breaks)


class OrderingTest(unittest.TestCase):
    def test_spiral_order_and_reverse(self):
        shapes = [shape(-10), shape(0), shape(10), shape(4)]
        layers = [layer('0', [0, 1, 2, 3])]
        order_paths(layers, shapes, 'center_out')
        self.assertEqual(layers[0].exp_order, [1, 3, 0, 2])
        order_paths(layers, shapes, 'edge_in')
        self.assertEqual(layers[0].exp_order, [2, 0, 3, 1])

    def test_points_on_archimedean_spiral_follow_unwrapped_angle(self):
        pitch = 12
        for theta in (0, .3, 2, 5, 7, 12, 19):
            radius = pitch * theta / math.tau
            position, error = spiral_position(radius*math.cos(theta),
                                              radius*math.sin(theta), pitch)
            self.assertAlmostEqual(position, theta)
            self.assertAlmostEqual(error, 0)

    def test_spiral_sweeps_around_center_instead_of_alternating_sides(self):
        shapes = [shape(10, 0), shape(0, 10), shape(-10, 0), shape(0, -10)]
        layers = [layer('0', [0, 2, 1, 3])]
        order_paths(layers, shapes, 'center_out', spiral_pitch=12)
        self.assertEqual(layers[0].exp_order, [2, 3, 0, 1])
        order_paths(layers, shapes, 'edge_in', spiral_pitch=12)
        self.assertEqual(layers[0].exp_order, [1, 0, 3, 2])

    def test_coincident_centers_are_stable_and_repeated_runs_are_identical(self):
        shapes = [shape(0), shape(0), shape(10), shape(-10)]
        layers = [layer('0', [1, 0, 2, 3])]
        order_paths(layers, shapes, 'center_out')
        expected = layers[0].exp_order[:]
        self.assertEqual(expected[:2], [1, 0])
        order_paths(layers, shapes, 'center_out')
        self.assertEqual(layers[0].exp_order, expected)

    def test_invalid_pitch_does_not_mutate_layers(self):
        for pitch in (-1, float('nan'), float('inf')):
            layers = [layer('A', [0]), layer('B', [1])]
            with self.assertRaises(ValueError):
                order_paths(layers, [shape(0), shape(1)],
                            'layer_first_center_out', 'B', spiral_pitch=pitch)
            self.assertEqual([l.name for l in layers], ['A', 'B'])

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
