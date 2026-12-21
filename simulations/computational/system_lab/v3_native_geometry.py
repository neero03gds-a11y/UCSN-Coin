"""Adaptive S05 block geometry over the canonical committed graph."""
from network_sim import neighbors
from v3_parent_policy import Parent, distance
from v3_cost_policy import select_cost


def lattice_point(value):
    if (not isinstance(value, (tuple, list)) or len(value) != 3
            or any(type(axis) is not int or not -(2**63) <= axis < 2**63 for axis in value)
            or sum(value) % 2):
        raise ValueError("expected an FCC lattice point with three signed 64-bit axes")
    return tuple(value)


class FreeBuilder:
    def __init__(self, genesis):
        self.parents = []
        self.by_hash = {}
        for block in genesis:
            self.append(block, 0)

    def append(self, block, time_ms):
        ancestors = set()
        for index in block.parents:
            parent = self.parents[index]
            ancestors.add(parent.hash)
            ancestors.update(parent.ancestors)
        key = block.h.hex()
        self.by_hash[key] = block.id
        self.parents.append(Parent(key, block.coord, time_ms, frozenset(ancestors)))

    def select(self, blocks, now_ms, instruction, coord=None, mode=None):
        # A reproducible FCC step permits revisiting a coordinate. Peers use
        # only committed data, independent of packet arrival and local clocks.
        if coord is None:
            adjacent = sorted(p for p in neighbors(blocks[-1].coord)
                              if all(-(2**63) <= axis < 2**63 for axis in p))
            coord = adjacent[int(instruction, 16) % len(adjacent)]
        coord = lattice_point(coord)
        # No agreed network delay samples exist in S05. Neutral delay makes
        # the established cost policy rank coverage, then mode complexity.
        delays = dict.fromkeys(self.by_hash, 0)
        chosen = select_cost(coord, now_ms, self.parents, delays, required_mode=mode)
        if chosen is None:
            raise ValueError("no causal v3 parent pair at the selected coordinate and mode")
        mode, *hashes = chosen
        parents = tuple(self.by_hash[key] for key in hashes)
        temporal = tuple(i for i in parents if mode == "4d" and distance(coord, blocks[i].coord) > 3)
        spatial = tuple(i for i in parents if mode != "free" and i not in temporal)
        return coord, parents, spatial, temporal, mode
