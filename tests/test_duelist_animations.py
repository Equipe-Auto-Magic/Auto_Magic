import unittest

import pygame

from src.characters import create_character
from src.entity import (
    AnimationState,
    AnimationStateComponent,
    Entity,
    EntityState,
    HealthComponent,
    SpriteComponent,
    TargetingComponent,
    TransformComponent,
)


class DuelistAnimationTests(unittest.TestCase):
    def make_duelist(self):
        entity = create_character("duelist", x=100, y=100)
        sprite = entity.get_component(SpriteComponent)
        animation_state = entity.get_component(AnimationStateComponent)
        return entity, sprite, animation_state

    def make_target(self):
        target = Entity(name="Inimigo", team="inimigo")
        target.add_component(TransformComponent(x=500, y=100))
        target.add_component(HealthComponent(max_hp=100))
        target.add_component(TargetingComponent())
        return target

    def test_loads_grid_clips_frame_durations_and_event_metadata(self):
        _, sprite, animation_state = self.make_duelist()

        self.assertEqual(len(sprite.animations["idle"]), 2)
        self.assertEqual(sprite.animations["idle"][0].get_size(), (77, 58))
        self.assertEqual(len(sprite.animations["move"]), 3)
        self.assertEqual(len(sprite.animations["attack"]), 3)
        self.assertEqual(len(sprite.animations["hurt"]), 1)
        self.assertEqual(len(sprite.animations["dead"]), 1)
        self.assertAlmostEqual(
            animation_state.animation_data.clips["attack"].frames[0].duration,
            0.15,
        )
        self.assertEqual(
            animation_state.animation_data.clips["attack"].frames[1].event,
            "impacto",
        )
        self.assertEqual(animation_state.animation_data.feet_anchor, (37, 56))
        self.assertEqual(sprite.animations["idle"][0].get_at((0, 0)).a, 0)

    def test_move_and_idle_are_selected_from_targeting_state(self):
        entity, sprite, animation_state = self.make_duelist()
        targeting = entity.get_component(TargetingComponent)

        targeting.state = EntityState.ANDANDO
        animation_state.update(0.0)
        self.assertEqual(sprite.animation_name, "move")

        targeting.state = EntityState.PREPARANDO
        animation_state.update(0.0)
        self.assertEqual(sprite.animation_name, "idle")

    def test_attack_emits_its_configured_event_once_at_frame_boundary(self):
        entity, _, animation_state = self.make_duelist()
        target = self.make_target()
        entity.target = target
        entity.get_component(TargetingComponent).state = EntityState.PREPARANDO

        self.assertTrue(animation_state.start_attack(target))
        animation_state.update(0.15)
        events = animation_state.drain_events()

        self.assertEqual(animation_state.state, AnimationState.ATTACK)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].event_type, "impacto")
        self.assertIs(events[0].target, target)
        self.assertEqual(target.current_hp, target.max_hp)

        animation_state.update(0.28)
        self.assertEqual(animation_state.state, AnimationState.IDLE)
        self.assertEqual(animation_state.drain_events(), [])

    def test_damage_before_attack_event_interrupts_attack(self):
        entity, _, animation_state = self.make_duelist()
        target = self.make_target()
        entity.target = target
        entity.get_component(TargetingComponent).state = EntityState.PREPARANDO
        animation_state.start_attack(target)
        animation_state.update(0.1)

        entity.take_damage(5, attacker=target)

        self.assertEqual(animation_state.state, AnimationState.HURT)
        self.assertEqual(animation_state.drain_events(), [])
        animation_state.update(0.3)
        self.assertEqual(animation_state.state, AnimationState.IDLE)

    def test_damage_after_attack_event_does_not_interrupt_attack(self):
        entity, _, animation_state = self.make_duelist()
        target = self.make_target()
        entity.target = target
        entity.get_component(TargetingComponent).state = EntityState.PREPARANDO
        animation_state.start_attack(target)
        animation_state.update(0.15)
        animation_state.drain_events()

        entity.take_damage(5, attacker=target)

        self.assertEqual(animation_state.state, AnimationState.ATTACK)
        animation_state.update(0.28)
        self.assertEqual(animation_state.state, AnimationState.IDLE)

    def test_hurt_does_not_restart_on_repeated_damage(self):
        entity, _, animation_state = self.make_duelist()
        target = self.make_target()

        entity.take_damage(5, attacker=target)
        animation_state.update(0.1)
        elapsed = animation_state.frame_elapsed
        entity.take_damage(5, attacker=target)

        self.assertEqual(animation_state.state, AnimationState.HURT)
        self.assertEqual(animation_state.frame_elapsed, elapsed)

    def test_feet_anchor_stays_fixed_when_sprite_is_flipped(self):
        entity, sprite, _ = self.make_duelist()
        frame = sprite.animations["idle"][0]
        display_size = (round(frame.get_width() * 2), round(frame.get_height() * 2))
        target = self.make_target()
        entity.target = target

        right_position = sprite._character_draw_position(
            frame, 100, 100, display_size
        )
        anchor_x = round(37 * display_size[0] / frame.get_width())
        anchor_y = round(56 * display_size[1] / frame.get_height())
        right_world_anchor = (
            right_position[0] + anchor_x,
            right_position[1] + anchor_y,
        )

        target.x = 0
        left_position = sprite._character_draw_position(
            frame, 100, 100, display_size
        )
        left_world_anchor = (
            left_position[0] + display_size[0] - anchor_x,
            left_position[1] + anchor_y,
        )

        self.assertEqual(right_world_anchor, left_world_anchor)
        self.assertEqual(right_world_anchor, (150, 240))

    def test_dead_body_fades_after_hold_period(self):
        entity, sprite, animation_state = self.make_duelist()
        entity.take_damage(entity.max_hp)
        animation_state.update(1.0)

        self.assertEqual(sprite.animation_name, "dead")
        self.assertEqual(animation_state.alpha, 255)
        self.assertFalse(sprite.animation_finished)

        animation_state.update(0.5)

        self.assertEqual(animation_state.alpha, 0)
        self.assertTrue(sprite.animation_finished)

    def test_death_interrupts_an_active_attack(self):
        entity, sprite, animation_state = self.make_duelist()
        entity.target = self.make_target()
        animation_state.start_attack(entity.target)

        entity.take_damage(entity.max_hp)
        self.assertEqual(animation_state.state, AnimationState.DEAD)
        animation_state.update(0.0)

        self.assertEqual(sprite.animation_name, "dead")
        self.assertFalse(sprite.animation_finished)


if __name__ == "__main__":
    unittest.main()
