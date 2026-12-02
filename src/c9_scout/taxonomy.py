"""Ability taxonomy, 4-bucket phase classifier and 3-tier confidence guardrail.

The taxonomy is deliberately data, not logic: GRID ability ids map to the six tactical
classes the product exposes, and any id the table does not know falls back to ``other``
so QA can report it instead of silently dropping casts.
"""

from __future__ import annotations

from collections.abc import Iterable

PLACEABLE = "placeable"
RECON = "recon"
SMOKE = "smoke"
STALL = "stall"
FLASH = "flash"
OTHER = "other"

ABILITY_CLASSES: tuple[str, ...] = (PLACEABLE, RECON, SMOKE, STALL, FLASH, OTHER)

DEFAULT_ABILITY_CLASS = PLACEABLE
"""The product's default filter class (acceptance AC-19)."""

PHASE_PRE = "pre"
PHASE_EARLY = "early"
PHASE_MID = "mid"
PHASE_LATE = "late"

PHASES: tuple[str, ...] = (PHASE_PRE, PHASE_EARLY, PHASE_MID, PHASE_LATE)

EARLY_PHASE_START_SECONDS = 0.0
MID_PHASE_START_SECONDS = 20.0
LATE_PHASE_START_SECONDS = 45.0

CONFIDENCE_SUPPRESSED = "suppressed"
CONFIDENCE_LOW_SAMPLE = "low_sample"
CONFIDENCE_NORMAL = "normal"

LOW_SAMPLE_MIN_ROUNDS = 10
NORMAL_MIN_ROUNDS = 20

# The nine ids the recon observed in the real feed (docs/recon/cat1-data-recon.md, F1)
# must all be present; the rest are common VALORANT ability ids mapped for Phase 2
# reconciliation. Unlisted ids land in `other` and are reported by QA.
ABILITY_MAP: dict[str, str] = {
    # Sentinel setups — placed hardware and walls.
    "trapwire": PLACEABLE,
    "razorvine": PLACEABLE,
    "shear": PLACEABLE,
    "turret": PLACEABLE,
    "alarmbot": PLACEABLE,
    "barrier-orb": PLACEABLE,
    "slow-orb": PLACEABLE,
    "healing-orb": PLACEABLE,
    "resurrection": PLACEABLE,
    "rendezvous": PLACEABLE,
    "trademark": PLACEABLE,
    # Information gathering.
    "spycam": RECON,
    "recon-bolt": RECON,
    "haunt": RECON,
    "owl-drone": RECON,
    # Vision denial.
    "cloudburst": SMOKE,
    "dark-cover": SMOKE,
    "toxic-screen": SMOKE,
    # Area denial / delay.
    "cyber-cage": STALL,
    "nanoswarm": STALL,
    "snake-bite": STALL,
    "incendiary": STALL,
    "molly": STALL,
    "gravnet": STALL,
    "lockdown": STALL,
    # Blinds.
    "arc-rose": FLASH,
    "flashpoint": FLASH,
    "guiding-light": FLASH,
    "blindside": FLASH,
    "dizzy": FLASH,
}


def classify_ability(ability_id: str) -> str:
    """Map a GRID ``target.id`` to a tactical class, falling back to ``other``."""
    return ABILITY_MAP.get(ability_id, OTHER)


def unmapped_ability_ids(ability_ids: Iterable[str]) -> dict[str, int]:
    """Count ability ids that are not covered by :data:`ABILITY_MAP`."""
    counts: dict[str, int] = {}
    for ability_id in ability_ids:
        if ability_id in ABILITY_MAP:
            continue
        counts[ability_id] = counts.get(ability_id, 0) + 1
    return dict(sorted(counts.items()))


def classify_phase(seconds_into_round: float) -> str:
    """Bucket seconds since freezetime ended: ``<0`` pre, ``0-20`` early, ``20-45`` mid, ``>=45`` late."""
    if seconds_into_round < EARLY_PHASE_START_SECONDS:
        return PHASE_PRE
    if seconds_into_round < MID_PHASE_START_SECONDS:
        return PHASE_EARLY
    if seconds_into_round < LATE_PHASE_START_SECONDS:
        return PHASE_MID
    return PHASE_LATE


def confidence_tier(n_rounds: int) -> str:
    """Return the 3-tier sample-size guardrail for a distinct round count."""
    if n_rounds < 0:
        raise ValueError("n_rounds must be zero or greater")
    if n_rounds < LOW_SAMPLE_MIN_ROUNDS:
        return CONFIDENCE_SUPPRESSED
    if n_rounds < NORMAL_MIN_ROUNDS:
        return CONFIDENCE_LOW_SAMPLE
    return CONFIDENCE_NORMAL
