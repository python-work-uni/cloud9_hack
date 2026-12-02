"""Pydantic schema for the shared GRID-world map geometry files.

One JSON document per map lives in ``shared/maps/<map_id>.json``. Both the Python
point-in-polygon assignment and the React schematic renderer consume the same file, so
the schema is deliberately small and strict:

``{schema_version, map_id, display_name, calibration_status, zones: [...]}``

Zone polygons are authored in GRID world coordinates. Phase 1 ships ``synthetic_v0``
geometry; Phase 2 recalibrates it against the real 857-series dataset.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ZoneKind = str
"""Free-form zone kind. The ``site`` kind is the one the plant-site QA gate relies on."""

OTHER_ZONE_ID = "other"
"""Reserved fallback bucket. Never a declared zone (see acceptance AC-14b)."""


class Zone(BaseModel):
    """One tactical callout polygon."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    kind: ZoneKind = "callout"
    priority: int = 10
    polygon: tuple[tuple[float, float], ...]

    @field_validator("id")
    @classmethod
    def _id_is_not_reserved(cls, value: str) -> str:
        if value == OTHER_ZONE_ID:
            raise ValueError(f"`{OTHER_ZONE_ID}` is a reserved zone id")
        return value

    @field_validator("polygon")
    @classmethod
    def _polygon_has_finite_vertices(
        cls, value: tuple[tuple[float, float], ...]
    ) -> tuple[tuple[float, float], ...]:
        if len(value) < 3:
            raise ValueError("a polygon needs at least 3 vertices")
        for x, y in value:
            if not (math.isfinite(x) and math.isfinite(y)):
                raise ValueError("polygon vertex coordinates must be finite")
        return value


class MapGeometry(BaseModel):
    """A complete map: metadata plus its ordered list of zones."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: int = 1
    map_id: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    calibration_status: str = Field(min_length=1)
    zones: tuple[Zone, ...]

    @model_validator(mode="after")
    def _zones_are_unique(self) -> MapGeometry:
        if not self.zones:
            raise ValueError("a map needs at least one zone")
        ids = [zone.id for zone in self.zones]
        if len(ids) != len(set(ids)):
            raise ValueError("zone ids must be unique")
        names = [zone.name for zone in self.zones]
        if len(names) != len(set(names)):
            raise ValueError("zone names must be unique")
        return self


def load_map_geometry(path: str | Path) -> MapGeometry:
    """Load and validate one ``shared/maps/<map_id>.json`` file."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return MapGeometry.model_validate(payload)


def save_map_geometry(geometry: MapGeometry, path: str | Path) -> None:
    """Write a geometry file in the canonical deterministic shape (used by tooling)."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = geometry.model_dump(mode="json")
    target.write_text(
        json.dumps(payload, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
