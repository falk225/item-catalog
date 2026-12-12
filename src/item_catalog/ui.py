"""Presentation helpers exposed to templates: an icon and a color per category."""

from __future__ import annotations

# First keyword found in the lowercased name wins; Bootstrap Icons names.
CATEGORY_ICONS: list[tuple[tuple[str, ...], str]] = [
    (("baseball", "softball", "soccer", "football", "basketball", "tennis", "ball"), "dribbble"),
    (("boxing", "martial", "fight", "karate"), "lightning-charge-fill"),
    (("camp", "hik", "outdoor", "tent", "forest"), "tree-fill"),
    (("paint", "drawing", "sketch", "artist"), "palette-fill"),
    (("road", "trip", "travel", "car", "drive"), "car-front-fill"),
    (("music", "song", "guitar", "piano"), "music-note-beamed"),
    (("book", "read", "library"), "book-fill"),
    (("cook", "food", "kitchen", "bak", "recipe"), "egg-fried"),
    (("game", "gaming"), "controller"),
    (("photo", "camera"), "camera-fill"),
    (("coffee", "tea"), "cup-hot-fill"),
    (("bike", "cycl"), "bicycle"),
    (("garden", "plant", "flower"), "flower1"),
    (("fish", "swim", "surf", "beach"), "water"),
    (("trophy", "award", "sport"), "trophy-fill"),
    (("grill", "bbq", "fire"), "fire"),
    (("shop", "grocer", "market"), "basket-fill"),
]
DEFAULT_ICON = "collection-fill"
TONES = 6


def category_icon(name: str) -> str:
    lowered = name.lower()
    for keywords, icon in CATEGORY_ICONS:
        if any(k in lowered for k in keywords):
            return icon
    return DEFAULT_ICON


def category_tone(category_id: int) -> int:
    """A stable color slot (``tone-0`` .. ``tone-5`` in style.css) for a category."""
    return category_id % TONES
