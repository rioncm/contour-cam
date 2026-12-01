"""Deterministic layer and radial ordering, independent of the TSP solver."""
import re

STRATEGIES = ('tsp', 'center_out', 'edge_in', 'layer_first_center_out',
              'layer_first_edge_in', 'layer_number')


def layer_number_key(layer):
    """Use the first integer in the name; unnumbered layers follow stably."""
    match = re.search(r'\d+', layer.name)
    return (0, int(match.group())) if match else (1, 0)


def order_paths(layers, shapes, strategy, first_layer=''):
    if strategy not in STRATEGIES or strategy == 'tsp':
        raise ValueError('Expected a deterministic ordering strategy')
    active = [layer for layer in layers if not layer.isBreakLayer()]
    if strategy.startswith('layer_first_'):
        matches = [layer for layer in active if layer.name == first_layer]
        if len(matches) != 1:
            raise ValueError('First layer must exactly match one non-break layer name')
        selected = matches[0]
        active = [selected] + [layer for layer in active if layer is not selected]
    elif strategy == 'layer_number':
        active.sort(key=layer_number_key)
    # Preserve break-layer positions: these supply tabs, not machining routes.
    ordered = iter(active)
    layers[:] = [layer if layer.isBreakLayer() else next(ordered) for layer in layers]
    if strategy == 'layer_number':
        return
    enabled = [shapes[nr] for layer in active for nr in layer.exp_order]
    if not enabled:
        return
    for shape in enabled:
        shape.calc_bounding_box()
    cx = (min(s.BB.Ps.x for s in enabled) + max(s.BB.Pe.x for s in enabled))/2
    cy = (min(s.BB.Ps.y for s in enabled) + max(s.BB.Pe.y for s in enabled))/2
    direction = -1 if strategy.endswith('edge_in') else 1

    def radial(nr):
        bb = shapes[nr].BB
        x, y = (bb.Ps.x+bb.Pe.x)/2, (bb.Ps.y+bb.Pe.y)/2
        return direction*((x-cx)**2+(y-cy)**2)

    for layer in active:
        layer.exp_order.sort(key=radial)
