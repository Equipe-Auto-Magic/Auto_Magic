import unittest

import pygame

from src.characters import create_character
from src.entity import (
    Entity,
    EntityState,
    HealthComponent,
    SpriteComponent,
    TransformComponent,
)


class DuelistAnimationTests(unittest.TestCase):
    def make_duelist_sprite(self):
        entity = create_character("duelist", x=100, y=100)
        sprite = entity.get_component(SpriteComponent)
        return entity, sprite

    def test_loads_duelist_grid_frames_and_per_clip_settings(self):
        _, sprite = self.make_duelist_sprite()

        self.assertEqual(sprite.animation_name, "idle")
        self.assertEqual(len(sprite.animations["idle"]), 2)
        self.assertEqual(sprite.animations["idle"][0].get_size(), (81, 59))
        self.assertEqual(len(sprite.animations["move"]), 3)
        self.assertEqual(len(sprite.animations["attack"]), 3)
        self.assertEqual(len(sprite.animations["hurt"]), 1)
        self.assertEqual(len(sprite.animations["dead"]), 1)
        self.assertEqual(sprite.animation_settings["move"], (8.0, True))
        self.assertEqual(sprite.animation_settings["attack"], (10.0, False))
        self.assertEqual(sprite.animation_settings["idle"], (3.0, True))
        self.assertEqual(sprite.animation_settings["hurt"], (1.0, False))
        self.assertEqual(sprite.animation_settings["dead"], (1.0, False))
        self.assertEqual(sprite.frame_anchor, (43, 57))
        self.assertEqual(sprite.animations["idle"][0].get_at((0, 0)).a, 0)

    def test_duelist_faces_toward_its_target(self):
        entity, sprite = self.make_duelist_sprite()
        target = Entity(name="Inimigo", team="inimigo")
        target.add_component(TransformComponent(x=500, y=100))
        target.add_component(HealthComponent(max_hp=100))
        entity.target = target

        self.assertFalse(sprite._should_flip_horizontally())

        target.x = 0

        self.assertTrue(sprite._should_flip_horizontally())

    def test_feet_anchor_stays_fixed_when_sprite_is_flipped(self):
        entity, sprite = self.make_duelist_sprite()
        frame = sprite.animations["idle"][0]
        display_size = (frame.get_width() * 5 // 2, frame.get_height() * 5 // 2)
        target = Entity(name="Inimigo", team="inimigo")
        target.add_component(TransformComponent(x=500, y=100))
        target.add_component(HealthComponent(max_hp=100))
        entity.target = target

        right_facing_position = sprite._character_draw_position(
            frame, 100, 100, display_size
        )
        right_anchor_x = right_facing_position[0] + round(
            sprite.frame_anchor[0] * display_size[0] / frame.get_width()
        )
        right_anchor_y = right_facing_position[1] + round(
            sprite.frame_anchor[1] * display_size[1] / frame.get_height()
        )

        target.x = 0
        left_facing_position = sprite._character_draw_position(
            frame, 100, 100, display_size
        )
        left_anchor_x = left_facing_position[0] + display_size[0] - round(
            sprite.frame_anchor[0] * display_size[0] / frame.get_width()
        )
        left_anchor_y = left_facing_position[1] + round(
            sprite.frame_anchor[1] * display_size[1] / frame.get_height()
        )

        self.assertEqual(right_anchor_x, left_anchor_x)
        self.assertEqual(right_anchor_y, left_anchor_y)
        self.assertEqual((right_anchor_x, right_anchor_y), (150, 240))

    def test_selects_walk_and_idle_from_entity_state(self):
        entity, sprite = self.make_duelist_sprite()
        entity.state = EntityState.ANDANDO
        sprite.update(0.0)
        self.assertEqual(sprite.animation_name, "move")

        entity.state = EntityState.PREPARANDO
        sprite.update(0.0)
        self.assertEqual(sprite.animation_name, "idle")

    def test_attack_animation_plays_once_then_returns_to_idle(self):
        entity, sprite = self.make_duelist_sprite()
        entity.state = EntityState.PREPARANDO
        sprite.trigger_attack_feedback()
        self.assertEqual(sprite.animation_name, "attack")

        sprite.update(0.3)

        self.assertTrue(sprite.animation_finished)
        sprite.update(0.0)
        self.assertEqual(sprite.animation_name, "idle")

    def test_clip_fps_controls_frame_advancement(self):
        entity, sprite = self.make_duelist_sprite()

        entity.state = EntityState.ANDANDO
        sprite.update(0.0)
        sprite.update(0.13)
        self.assertEqual(sprite.animation_frame, 1)

        entity.state = EntityState.PREPARANDO
        sprite.update(0.0)
        sprite.update(0.34)
        self.assertEqual(sprite.animation_frame, 1)

    def test_looping_clip_repeats_without_finishing(self):
        _, sprite = self.make_duelist_sprite()

        sprite.set_animation("move", restart=True)
        sprite._advance_animation(0.375)

        self.assertEqual(sprite.animation_frame, 0)
        self.assertFalse(sprite.animation_finished)

    def test_dead_duelist_plays_death_frames_before_hiding(self):
        entity, sprite = self.make_duelist_sprite()
        entity.take_damage(entity.max_hp)
        sprite.update(0.0)

        self.assertEqual(sprite.animation_name, "dead")
        self.assertFalse(sprite.animation_finished)

        sprite.update(1.0)

        self.assertTrue(sprite.animation_finished)

        surface = pygame.Surface((300, 300))
        background_color = (20, 30, 40)
        surface.fill(background_color)
        sprite.draw(surface, None, None)
        self.assertEqual(surface.get_at((150, 150))[:3], background_color)

    def test_death_animation_interrupts_an_active_attack_clip(self):
        entity, sprite = self.make_duelist_sprite()
        sprite.trigger_attack_feedback()

        entity.take_damage(entity.max_hp)
        sprite.update(0.0)

        self.assertEqual(sprite.animation_name, "dead")
        self.assertFalse(sprite.animation_finished)


if __name__ == "__main__":
    unittest.main()
