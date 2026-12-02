import unittest

import pygame

from src.effects import ArrowProjectileEffect, MagicOrbEffect
from src.characters import create_character
from src.entity import (
    AnimationStateComponent,
    Entity,
    HealthComponent,
    TransformComponent,
)


class MagicOrbEffectTests(unittest.TestCase):
    def test_draws_orb_and_impact_then_finishes(self):
        source = Entity(name="Mage")
        source.add_component(TransformComponent(x=0, y=0))
        source.add_component(HealthComponent(max_hp=10))
        target = Entity(name="Target")
        target.add_component(TransformComponent(x=200, y=50))
        target.add_component(HealthComponent(max_hp=10))
        effect = MagicOrbEffect(
            source_entity=source,
            target_entity=target,
            impact_radius=80,
            flight_seconds=0.15,
        )
        surface = pygame.Surface((300, 220))
        surface.fill((0, 0, 0))

        effect.draw(surface)
        orb_center = (round(effect.start[0]), round(effect.start[1]))
        self.assertNotEqual(surface.get_at(orb_center)[:3], (0, 0, 0))
        self.assertFalse(effect.finished)

        effect.update(effect.flight_seconds)
        self.assertTrue(effect.awaiting_impact)
        self.assertFalse(effect.finished)
        effect.trigger_impact()
        surface.fill((0, 0, 0))
        effect.draw(surface)
        self.assertNotEqual(surface.get_at(target.rect.center)[:3], (0, 0, 0))

        effect.update(effect.IMPACT_SECONDS)
        self.assertTrue(effect.finished)

    def test_arrow_follows_an_arc_and_has_a_separate_hit_flash(self):
        hunter = create_character("hunter", x=0, y=100)
        target = Entity(name="Target", team="inimigo")
        target.add_component(TransformComponent(x=400, y=100))
        target.add_component(HealthComponent(max_hp=20))
        animation_state = hunter.get_component(AnimationStateComponent)
        projectile_data = animation_state.animation_data.projectile
        arrow = ArrowProjectileEffect(
            image=animation_state.projectile_surface,
            tip=(90, 12),
            attacker=hunter,
            target=target,
            start=(100, 120),
            speed_px_per_second=projectile_data.speed_px_per_second,
        )

        linear_midpoint_y = (arrow.start[1] + arrow.end[1]) / 2
        self.assertLess(arrow._position(0.5)[1], linear_midpoint_y)
        arrow.update(arrow.flight_seconds)
        self.assertTrue(arrow.impact_pending)
        arrow.register_impact()
        arrow.update(arrow.IMPACT_SECONDS)
        self.assertTrue(arrow.finished)

    def test_arrow_cancels_if_its_target_dies_before_impact(self):
        hunter = create_character("hunter", x=0, y=100)
        target = Entity(name="Target", team="inimigo")
        target.add_component(TransformComponent(x=400, y=100))
        target.add_component(HealthComponent(max_hp=10))
        animation_state = hunter.get_component(AnimationStateComponent)
        arrow = ArrowProjectileEffect(
            image=animation_state.projectile_surface,
            tip=(90, 12),
            attacker=hunter,
            target=target,
            start=(100, 120),
            speed_px_per_second=1400,
        )

        target.take_damage(target.max_hp)
        arrow.update(0.1)

        self.assertTrue(arrow.cancelled)
        self.assertFalse(arrow.impact_pending)


if __name__ == "__main__":
    unittest.main()
