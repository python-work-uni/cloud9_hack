"""Strict point-in-polygon assignment for shared GRID-world map geometry.

Rules (matching the Phase 1 acceptance criteria):

* A point on a vertex or edge belongs to the polygon (boundary inclusive).
* Where polygons overlap, the higher ``priority`` wins.
* Equal priorities resolve to the zone listed first in the map file.
* A point outside every polygon falls back to the reserved ``other`` bucket.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

from c9_scout.models import OTHER_ZONE_ID, MapGeometry, Zone

Point = tuple[float, float]

_BOUNDARY_EPSILON = 1e-9


def _point_on_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> bool:
    """Return True when ``(px, py)`` lies on the closed segment ``a``-``b``."""
    dx = bx - ax
    dy = by - ay
    length = math.hypot(dx, dy)
    if length == 0.0:
        return math.hypot(px - ax, py - ay) <= _BOUNDARY_EPSILON
    tolerance = _BOUNDARY_EPSILON * length
    cross = dx * (py - ay) - dy * (px - ax)
    if abs(cross) > tolerance:
        return False
    dot = (px - ax) * dx + (py - ay) * dy
    return -tolerance <= dot <= length * length + tolerance


def _point_in_polygon(px: float, py: float, polygon: Sequence[Point]) -> bool:
    """Ray-casting containment test with inclusive boundaries."""
    inside = False
    count = len(polygon)
    for index in range(count):
        ax, ay = polygon[index]
        bx, by = polygon[(index + 1) % count]
        if _point_on_segment(px, py, ax, ay, bx, by):
            return True
        if (ay > py) != (by > py):
            intersection_x = (bx - ax) * (py - ay) / (by - ay) + ax
            if px < intersection_x:
                inside = not inside
    return inside


def ordered_zones(geometry: MapGeometry) -> list[Zone]:
    """Zones in assignment order: priority descending, then file order."""
    indexed = list(enumerate(geometry.zones))
    indexed.sort(key=lambda item: (-item[1].priority, item[0]))
    return [zone for _index, zone in indexed]


def assign_zone(geometry: MapGeometry, x: float, y: float) -> str:
    """Return the zone id containing ``(x, y)``, or ``other`` outside every polygon."""
    for zone in ordered_zones(geometry):
        if _point_in_polygon(x, y, zone.polygon):
            return zone.id
    return OTHER_ZONE_ID


def zone_coverage(geometry: MapGeometry, points: Iterable[Point]) -> float:
    """Share of points assigned to a named zone (1.0 for an empty point cloud)."""
    materialised = list(points)
    if not materialised:
        return 1.0
    named = sum(1 for x, y in materialised if assign_zone(geometry, x, y) != OTHER_ZONE_ID)
    return named / len(materialised)
