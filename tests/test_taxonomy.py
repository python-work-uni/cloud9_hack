"""T1.3 — ability taxonomy, 4-bucket phase classifier and 3-tier confidence."""

from __future__ import annotations

import pytest

from tests.helpers import require_symbol

ALLOWED_CLASSES = {"placeable", "recon", "smoke", "stall", "flash", "other"}

# Ability ids observed in the recon pass (docs/recon/cat1-data-recon.md, F1).
RECON_ABILITY_IDS = (
    "trapwire",
    "cyber-cage",
    "spycam",
    "razorvine",
    "arc-rose",
    "shear",
    "nanoswarm",
    "turret",
    "alarmbot",
)


def test_ability_map_covers_recon_abilities_and_uses_known_classes() -> None:
    """AC-16: every recon ability id maps to one of the six tactical classes."""
    ability_map = require_symbol("c9_scout.taxonomy", "ABILITY_MAP")

    assert set(ability_map).issuperset(RECON_ABILITY_IDS), (
        f"unmapped recon abilities: {sorted(set(RECON_ABILITY_IDS) - set(ability_map))}"
    )
    unknown_classes = set(ability_map.values()) - ALLOWED_CLASSES
    assert not unknown_classes, f"unknown tactical classes: {sorted(unknown_classes)}"
    for required in ("placeable", "recon", "smoke", "stall", "flash"):
        assert required in set(ability_map.values()), f"no ability is classed `{required}`"


def test_unknown_ability_classifies_as_other() -> None:
    """AC-17: an id outside the table falls back to `other` instead of raising."""
    classify_ability = require_symbol("c9_scout.taxonomy", "classify_ability")

    assert classify_ability("no-such-ability") == "other"
    assert classify_ability("razorvine") in ALLOWED_CLASSES


def test_unmapped_abilities_are_reported_with_counts() -> None:
    """AC-18: unknown ids are counted for the QA report, known ids are not."""
    unmapped_ability_ids = require_symbol("c9_scout.taxonomy", "unmapped_ability_ids")

    report = unmapped_ability_ids(["razorvine", "no-such-ability", "no-such-ability", "mystery"])

    assert report == {"no-such-ability": 2, "mystery": 1}


def test_placeable_is_the_default_ability_class() -> None:
    """AC-19: `placeable` is the default filter class."""
    assert require_symbol("c9_scout.taxonomy", "DEFAULT_ABILITY_CLASS") == "placeable"


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (-30.0, "pre"),
        (-0.001, "pre"),
        (0.0, "early"),
        (19.999, "early"),
        (20.0, "mid"),
        (44.999, "mid"),
        (45.0, "late"),
        (120.0, "late"),
    ],
)
def test_phase_bucket_boundaries(seconds: float, expected: str) -> None:
    """AC-20: phase buckets are `<0` pre, `0–20` early, `20–45` mid, `>=45` late."""
    classify_phase = require_symbol("c9_scout.taxonomy", "classify_phase")

    assert classify_phase(seconds) == expected


@pytest.mark.parametrize(
    ("n_rounds", "expected"),
    [
        (0, "suppressed"),
        (9, "suppressed"),
        (10, "low_sample"),
        (19, "low_sample"),
        (20, "normal"),
        (150, "normal"),
    ],
)
def test_confidence_tiers(n_rounds: int, expected: str) -> None:
    """AC-21: tiers are `<10` suppressed, `10–19` low_sample, `>=20` normal."""
    confidence_tier = require_symbol("c9_scout.taxonomy", "confidence_tier")

    assert confidence_tier(n_rounds) == expected


def test_negative_round_count_is_rejected() -> None:
    """AC-22: a negative round count raises ValueError rather than tiering silently."""
    confidence_tier = require_symbol("c9_scout.taxonomy", "confidence_tier")

    with pytest.raises(ValueError):
        confidence_tier(-1)
