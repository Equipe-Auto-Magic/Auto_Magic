import math

import pygame

from src.entity import Entity


class MagicOrbEffect:
    """Cosmetic orb flight and area-impact effect; it does not affect combat."""

    IMPACT_SECONDS = 0.45

    def __init__(
        self,
        source_entity: Entity,
        target_entity: Entity,
        impact_radius: float,
        flight_seconds: float,
    ):
        self.source_entity = source_entity
        self.target_entity = target_entity
        self.start = (
            source_entity.rect.centerx,
            source_entity.rect.top + source_entity.rect.height * 0.32,
        )
        self.target = target_entity.rect.center
        self.impact_radius = max(1.0, impact_radius)
        self.flight_seconds = max(0.001, flight_seconds)
        self.flight_elapsed = 0.0
        self.impact_elapsed: float | None = None
        self.cancelled = False

    @property
    def finished(self) -> bool:
        return self.cancelled or (
            self.impact_elapsed is not None
            and self.impact_elapsed >= self.IMPACT_SECONDS
        )

    @property
    def awaiting_impact(self) -> bool:
        return not self.cancelled and self.impact_elapsed is None

    def update(self, dt: float) -> None:
        if self.cancelled:
            return
        if self.impact_elapsed is None:
            self.flight_elapsed = min(
                self.flight_seconds,
                self.flight_elapsed + dt,
            )
        else:
            self.impact_elapsed += dt

    def trigger_impact(self) -> None:
        if not self.awaiting_impact:
            return
        self.target = self.target_entity.rect.center
        self.impact_elapsed = 0.0

    def cancel(self) -> None:
        self.cancelled = True

    def draw(self, surface: pygame.Surface) -> None:
        if self.cancelled:
            return
        if self.impact_elapsed is None:
            progress = self.flight_elapsed / self.flight_seconds
            for trail_progress in (progress - 0.16, progress - 0.08):
                if trail_progress > 0:
                    self._draw_orb(surface, self._flight_position(trail_progress), 0.55)
            self._draw_orb(surface, self._flight_position(progress), 1.0)
            return

        impact_progress = min(
            1.0,
            self.impact_elapsed / self.IMPACT_SECONDS,
        )
        self._draw_impact(surface, impact_progress)

    def _flight_position(self, progress: float) -> tuple[float, float]:
        progress = min(1.0, max(0.0, progress))
        arc_height = min(48.0, abs(self.target[0] - self.start[0]) * 0.12)
        return (
            self.start[0] + (self.target[0] - self.start[0]) * progress,
            self.start[1]
            + (self.target[1] - self.start[1]) * progress
            - math.sin(math.pi * progress) * arc_height,
        )

    @staticmethod
    def _draw_orb(
        surface: pygame.Surface,
        position: tuple[float, float],
        brightness: float,
    ) -> None:
        radius = 18
        glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        center = (radius, radius)
        pygame.draw.circle(glow, (116, 74, 255, int(70 * brightness)), center, 17)
        pygame.draw.circle(glow, (83, 219, 255, int(120 * brightness)), center, 10)
        pygame.draw.circle(glow, (255, 255, 255, int(235 * brightness)), center, 4)
        surface.blit(glow, (round(position[0] - radius), round(position[1] - radius)))

    def _draw_impact(self, surface: pygame.Surface, progress: float) -> None:
        radius_x = math.ceil(self.impact_radius)
        radius_y = max(24, round(radius_x * 0.38))
        width = radius_x * 2 + 8
        height = radius_y * 2 + 8
        impact = pygame.Surface((width, height), pygame.SRCALPHA)
        center = (width // 2, height // 2)
        fade = max(0, int(255 * (1.0 - progress)))
        ring_x = max(8, round(8 + (radius_x - 8) * progress))
        ring_y = max(5, round(ring_x * 0.38))

        pygame.draw.ellipse(
            impact,
            (127, 91, 255, fade),
            pygame.Rect(
                center[0] - ring_x,
                center[1] - ring_y,
                ring_x * 2,
                ring_y * 2,
            ),
            width=4,
        )
        pygame.draw.ellipse(
            impact,
            (190, 245, 255, fade),
            pygame.Rect(
                center[0] - ring_x,
                center[1] - ring_y,
                ring_x * 2,
                ring_y * 2,
            ),
            width=1,
        )

        bolt_radius = ring_x * 0.78
        for index in range(8):
            angle = math.tau * index / 8
            mid_angle = angle + (0.13 if index % 2 else -0.13)
            start = (
                round(center[0] + math.cos(angle) * 7),
                round(center[1] + math.sin(angle) * 5),
            )
            bend = (
                round(center[0] + math.cos(mid_angle) * bolt_radius * 0.56),
                round(center[1] + math.sin(mid_angle) * bolt_radius * 0.30),
            )
            end = (
                round(center[0] + math.cos(angle) * bolt_radius),
                round(center[1] + math.sin(angle) * bolt_radius * 0.38),
            )
            pygame.draw.lines(
                impact,
                (127, 224, 255, fade),
                False,
                (start, bend, end),
                width=2,
            )

        flash_radius = max(1, round(13 * (1.0 - progress)))
        pygame.draw.circle(impact, (240, 252, 255, fade), center, flash_radius)
        surface.blit(
            impact,
            (
                round(self.target[0] - center[0]),
                round(self.target[1] - center[1]),
            ),
        )


class ArrowProjectileEffect:
    """Curved arrow flight with an impact flash; combat resolution stays external."""

    MIN_FLIGHT_SECONDS = 0.12
    IMPACT_SECONDS = 0.16

    def __init__(
        self,
        image: pygame.Surface,
        tip: tuple[int, int],
        attacker: Entity,
        target: Entity,
        start: tuple[float, float],
        speed_px_per_second: float,
        *,
        destination: tuple[float, float] | None = None,
        piercing: bool = False,
    ):
        self.attacker = attacker
        self.target = target
        self.start = start
        self.end = destination or target.rect.center
        self.tip = tip
        self.speed_px_per_second = speed_px_per_second
        self.piercing = piercing
        self.follow_target = not piercing
        self.image = image.copy()
        if piercing:
            self.image.fill(
                (150, 235, 255, 255),
                special_flags=pygame.BLEND_RGBA_MULT,
            )

        distance = math.dist(self.start, self.end)
        self.flight_seconds = max(
            self.MIN_FLIGHT_SECONDS,
            distance / self.speed_px_per_second,
        )
        self.arc_height = min(80.0, max(16.0, distance * 0.14))
        self.flight_elapsed = 0.0
        self.impact_elapsed: float | None = None
        self.cancelled = False

    @property
    def impact_pending(self) -> bool:
        return (
            not self.cancelled
            and self.impact_elapsed is None
            and self.flight_elapsed >= self.flight_seconds
        )

    @property
    def finished(self) -> bool:
        return self.cancelled or (
            self.impact_elapsed is not None
            and self.impact_elapsed >= self.IMPACT_SECONDS
        )

    def update(self, dt: float) -> None:
        if self.cancelled:
            return
        if self.impact_elapsed is not None:
            self.impact_elapsed += dt
            return
        if self.follow_target:
            if not self.target.is_alive():
                self.cancelled = True
                return
            self.end = self.target.rect.center
        self.flight_elapsed = min(
            self.flight_seconds,
            self.flight_elapsed + dt,
        )
        if self.piercing and self.impact_pending:
            self.register_impact()

    def register_impact(self) -> None:
        if self.impact_pending:
            self.impact_elapsed = 0.0

    def cancel(self) -> None:
        self.cancelled = True

    def draw(self, surface: pygame.Surface) -> None:
        if self.cancelled:
            return
        if self.impact_elapsed is not None:
            self._draw_impact(surface)
            return

        progress = min(1.0, self.flight_elapsed / self.flight_seconds)
        position = self._position(progress)
        trail_position = self._position(max(0.0, progress - 0.10))
        trail_color = (116, 225, 255) if self.piercing else (255, 234, 162)
        pygame.draw.line(
            surface,
            trail_color,
            tuple(round(value) for value in trail_position),
            tuple(round(value) for value in position),
            2 if self.piercing else 1,
        )

        tangent = self._tangent(progress)
        angle = math.atan2(tangent[1], tangent[0])
        rotated = pygame.transform.rotate(self.image, -math.degrees(angle))
        tip_dx = self.tip[0] - self.image.get_width() / 2
        tip_dy = self.tip[1] - self.image.get_height() / 2
        offset_x = tip_dx * math.cos(angle) - tip_dy * math.sin(angle)
        offset_y = tip_dx * math.sin(angle) + tip_dy * math.cos(angle)
        center = (
            round(position[0] - offset_x),
            round(position[1] - offset_y),
        )
        surface.blit(rotated, rotated.get_rect(center=center))

    def _position(self, progress: float) -> tuple[float, float]:
        progress = min(1.0, max(0.0, progress))
        return (
            self.start[0] + (self.end[0] - self.start[0]) * progress,
            self.start[1]
            + (self.end[1] - self.start[1]) * progress
            - 4 * self.arc_height * progress * (1 - progress),
        )

    def _tangent(self, progress: float) -> tuple[float, float]:
        return (
            self.end[0] - self.start[0],
            self.end[1]
            - self.start[1]
            - 4 * self.arc_height * (1 - 2 * progress),
        )

    def _draw_impact(self, surface: pygame.Surface) -> None:
        progress = min(1.0, self.impact_elapsed / self.IMPACT_SECONDS)
        alpha = max(0, int(230 * (1.0 - progress)))
        radius = max(2, round(11 * (1.0 - progress)))
        flash = pygame.Surface((32, 32), pygame.SRCALPHA)
        center = (16, 16)
        color = (155, 238, 255) if self.piercing else (255, 246, 202)
        pygame.draw.circle(flash, (*color, alpha // 3), center, radius + 7)
        pygame.draw.circle(flash, (*color, alpha), center, radius, width=2)
        surface.blit(
            flash,
            (round(self.end[0] - center[0]), round(self.end[1] - center[1])),
        )
