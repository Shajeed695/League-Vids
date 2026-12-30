"""Geometry shared by the standard HUD proxy and exact-frame readers.

All rectangles use half-open pixel bounds. Source coordinates refer to the
normalized full-size frame, proxy coordinates to the stacked HUD, and slot
coordinates to the cropped inventory itself.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    width: int
    height: int

    def __post_init__(self):
        if (
            any(type(n) is not int for n in (self.x, self.y, self.width, self.height))
            or self.x < 0
            or self.y < 0
            or self.width <= 0
            or self.height <= 0
        ):
            raise ValueError(f"Invalid rectangle {self}")

    @property
    def right(self):
        return self.x + self.width

    @property
    def bottom(self):
        return self.y + self.height

    def fits(self, width, height):
        return self.right <= width and self.bottom <= height

    def contains(self, other):
        return (
            self.x <= other.x < other.right <= self.right
            and self.y <= other.y < other.bottom <= self.bottom
        )

    def translated(self, dx, dy):
        return Rect(self.x + dx, self.y + dy, self.width, self.height)

    def crop(self, frame):
        if not self.fits(frame.shape[1], frame.shape[0]):
            raise ValueError(f"Rectangle {self} outside frame {frame.shape[:2]}")
        return frame[self.y : self.bottom, self.x : self.right]

    @property
    def ffmpeg(self):
        return f"crop={self.width}:{self.height}:{self.x}:{self.y}"


@dataclass(frozen=True)
class HudProfile:
    """The existing 1920x1080 normalized layout and fixed-size proxy readers."""

    source_size: tuple[int, int] = (1920, 1080)
    field_size: tuple[int, int] = (960, 540)
    overview_size: tuple[int, int] = (320, 180)
    sample_rate: int = 2
    stack: tuple[Rect, ...] = (
        Rect(1280, 0, 640, 32),
        Rect(640, 780, 640, 300),
        Rect(640, 50, 640, 112),
    )

    # Rectangles in the stacked HUD.
    kda: Rect = Rect(380, 5, 86, 20)
    kda_ocr: Rect = Rect(383, 3, 81, 23)
    health: Rect = Rect(120, 297, 298, 7)
    # Relative to the health strip. A single zero precedes the slash here.
    health_text: Rect = Rect(100, 0, 100, 7)
    zero_start: tuple[int, int] = (27, 34)
    regen_columns: tuple[int, int] = (262, 296)
    recall: Rect = Rect(120, 48, 408, 7)
    recall_border: Rect = Rect(122, 55, 398, 2)
    banner: Rect = Rect(80, 385, 480, 22)
    banner_ocr: Rect = Rect(44, 374, 552, 41)
    clock: Rect = Rect(556, 0, 84, 30)
    cs: Rect = Rect(500, 9, 39, 12)
    gold: Rect = Rect(473, 310, 57, 13)
    level: Rect = Rect(76, 307, 14, 8)
    spell_centres: tuple[tuple[str, int], ...] = (
        ("Q", 176),
        ("W", 224),
        ("E", 272),
        ("R", 319),
        ("D", 367),
        ("F", 403),
    )
    ability_count: tuple[int, int, int] = (254, 11, 16)
    summoner_count: tuple[int, int, int] = (249, 8, 13)
    spell_icon_top: int = 241
    spell_icon_tail: int = 3

    # The normalized source inventory is the single definition for both paths.
    inventory: Rect = Rect(1081, 983, 136, 65)
    item_slots: tuple[Rect, ...] = tuple(
        Rect(x, y, 28, 28) for y in (2, 36) for x in (2, 36, 71)
    )
    trinket: Rect = Rect(106, 5, 26, 26)

    # Rectangles in the half-size battlefield proxy.
    battlefield: Rect = Rect(0, 24, 900, 441)
    feed_tile: Rect = Rect(934, 120, 24, 31)
    feed_background: Rect = Rect(919, 124, 4, 22)
    # Portrait border and texture probes relative to feed_tile.
    feed_top: Rect = Rect(3, 4, 17, 1)
    feed_bottom: Rect = Rect(3, 23, 17, 1)
    feed_left: Rect = Rect(2, 6, 1, 16)
    feed_right: Rect = Rect(21, 6, 1, 16)
    feed_texture: Rect = Rect(3, 5, 18, 18)
    feed_portrait: Rect = Rect(4, 5, 17, 19)
    overview_motion: Rect = Rect(35, 15, 245, 135)
    calibration_view: Rect = Rect(0, 200, 640, 132)

    def __post_init__(self):
        for size in (self.source_size, self.field_size, self.overview_size):
            if (
                len(size) != 2
                or any(type(n) is not int or n <= 0 or n % 2 for n in size)
                or size[0] * 9 != size[1] * 16
            ):
                raise ValueError("HUD proxy sizes must have even 16:9 dimensions")
        if self.sample_rate != 2:
            raise ValueError("Only half-second HUD sampling is supported")
        if len(self.stack) != 3 or len({r.width for r in self.stack}) != 1:
            raise ValueError("HUD proxy needs three equal-width crops")
        if any(not r.fits(*self.source_size) for r in self.stack):
            raise ValueError("HUD crop outside normalized source")
        if any(n % 2 for r in self.stack for n in (r.x, r.y, r.width, r.height)):
            raise ValueError("HUD stack crops require even pixel coordinates and sizes")
        for index, a in enumerate(self.stack):
            for b in self.stack[index + 1 :]:
                if (
                    a.x < b.right
                    and b.x < a.right
                    and a.y < b.bottom
                    and b.y < a.bottom
                ):
                    raise ValueError("Overlapping HUD stack crops")
        for region in (
            self.kda,
            self.kda_ocr,
            self.health,
            self.recall,
            self.recall_border,
            self.banner,
            self.banner_ocr,
            self.clock,
            self.cs,
            self.gold,
            self.level,
            *(self.spell_count(key) for key, _ in self.spell_centres),
            *(self.spell_icon(key) for key, _ in self.spell_centres),
        ):
            self.to_source(region)
        start, stop = self.regen_columns
        if not 0 <= start < stop <= self.health.width:
            raise ValueError("Regen text columns outside health strip")
        lo, hi = self.zero_start
        if (
            not self.health_text.fits(self.health.width, self.health.height)
            or self.health_text.height != 7
            or not 0 <= lo <= hi <= self.health_text.width - 15
        ):
            raise ValueError("Health text probe outside health strip")
        self.to_proxy(self.inventory)
        if any(
            not r.fits(self.inventory.width, self.inventory.height)
            for r in (*self.item_slots, self.trinket)
        ):
            raise ValueError("Item slot outside inventory")
        if any(
            not r.fits(*self.field_size)
            for r in (self.battlefield, self.feed_tile, self.feed_background)
        ):
            raise ValueError("Battlefield region outside field proxy")
        if not self.overview_motion.fits(*self.overview_size):
            raise ValueError("Motion region outside overview proxy")
        for probe in (
            self.feed_top,
            self.feed_bottom,
            self.feed_left,
            self.feed_right,
            self.feed_texture,
            self.feed_portrait,
        ):
            if not probe.fits(self.feed_tile.width, self.feed_tile.height):
                raise ValueError("Feed probe outside portrait tile")
        if not self.calibration_view.fits(*self.proxy_size):
            raise ValueError("Calibration region outside HUD proxy")

    @property
    def proxy_size(self):
        return self.stack[0].width, sum(r.height for r in self.stack)

    def to_proxy(self, source):
        """Map a normalized source rectangle wholly inside one stack crop."""
        y = 0
        for region in self.stack:
            if region.contains(source):
                return source.translated(-region.x, y - region.y)
            y += region.height
        raise ValueError(f"Rectangle {source} is outside a single HUD source crop")

    def to_source(self, proxy):
        """Map a proxy rectangle, rejecting regions spanning a stack seam."""
        y = 0
        for region in self.stack:
            if Rect(0, y, region.width, region.height).contains(proxy):
                return proxy.translated(region.x, region.y - y)
            y += region.height
        raise ValueError(f"Rectangle {proxy} is outside a single HUD proxy crop")

    @property
    def inventory_proxy(self):
        return self.to_proxy(self.inventory)

    def spell_count(self, key):
        x = dict(self.spell_centres)[key]
        y, h, w = self.summoner_count if key in "DF" else self.ability_count
        return Rect(x - w, y, 2 * w, h)

    def spell_icon(self, key):
        count = self.spell_count(key)
        return Rect(
            count.x,
            self.spell_icon_top,
            count.width,
            count.bottom + self.spell_icon_tail - self.spell_icon_top,
        )

    @property
    def calibration_inventory(self):
        """Inventory bounds relative to the calibration view."""
        region = self.inventory_proxy
        return region.translated(-self.calibration_region.x, -self.calibration_region.y)

    @property
    def calibration_region(self):
        view, inventory = self.calibration_view, self.inventory_proxy
        x, y = min(view.x, inventory.x), min(view.y, inventory.y)
        return Rect(
            x,
            y,
            max(view.right, inventory.right) - x,
            max(view.bottom, inventory.bottom) - y,
        )

    @property
    def filter(self):
        width, height = self.source_size
        crops = ";".join(
            f"[{label}]{region.ffmpeg}[{output}]"
            for label, region, output in zip("abc", self.stack, "xyz")
        )
        return (
            f"[0:v]fps={self.sample_rate},scale={width}:{height},split=3[a][b][c];"
            f"{crops};[x][y][z]vstack=3"
        )


STANDARD = HudProfile()
