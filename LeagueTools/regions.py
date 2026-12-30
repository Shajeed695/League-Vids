"""Interpret independent HUD anchor evidence alongside legacy samples."""

from detectors import HUD


def supported(evidence):
    anchors = ("health", "level", "gold")
    return sum(evidence.get(key) is True for key in anchors) >= HUD.min_region_anchors


def in_game(sample):
    """Accept the raw KDA flag or corroborated bottom-HUD anchors."""
    return bool(sample[2]) or (len(sample) > 3 and supported(sample[3]))
