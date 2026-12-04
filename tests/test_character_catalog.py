import unittest
from types import SimpleNamespace

from src.characters import CHARACTER_PROFILES, create_character
from src.entity import (
    AnimationState,
    AnimationStateComponent,
    AreaAttackComponent,
    CombatComponent,
    Entity,
    HealthComponent,
    MovementComponent,
    SpriteComponent,
    TargetingComponent,
    TransformComponent,
)
from src.effects import MagicOrbEffect
from src.events import EventBus
from src.scenes.battle_scene import BattleScene, CriticalOpportunity
from src.stage_manager import StageState


def make_enemy(name, x, y=100, hp=100, event_bus=None):
    enemy = Entity(name=name, team="inimigo", event_bus=event_bus)
    enemy.add_component(TransformComponent(x=x, y=y))
    enemy.add_component(HealthComponent(max_hp=hp))
    enemy.add_component(TargetingComponent())
    return enemy


def make_test_scene():
    scene = BattleScene.__new__(BattleScene)
    scene.event_bus = EventBus()
    scene.stage_manager = SimpleNamespace(state=StageState.COMBATE)
    scene.rally_opportunities = []
    scene.critical_opportunities = []
    scene.critical_cooldown_timer = 0.0
    scene.floating_texts = []
    scene.magic_effects = []
    scene.projectiles = []
    scene.event_bus.inscrever("dano_recebido", scene)
    return scene


class CharacterCatalogTests(unittest.TestCase):
    def test_profiles_create_allies_with_approved_stats_and_assets(self):
        expected = {
            "duelist": (240, 18, 1.5, 120, 45),
            "hunter": (120, 9, 1.0, 110, 300),
            "mage": (80, 12, 2.0, 90, 350),
        }
        attack_durations = {
            "duelist": 0.58,
            "hunter": 0.62,
            "mage": 0.58,
        }

        for identifier, stats in expected.items():
            with self.subTest(identifier=identifier):
                character = create_character(identifier, x=100, y=200)
                combat = character.get_component(CombatComponent)
                movement = character.get_component(MovementComponent)
                sprite = character.get_component(SpriteComponent)
                animation_state = character.get_component(AnimationStateComponent)

                self.assertEqual(character.max_hp, stats[0])
                self.assertEqual(character.attack_damage, stats[1])
                self.assertEqual(combat.cooldown, stats[2])
                self.assertEqual(movement.speed, stats[3])
                self.assertEqual(combat.attack_range, stats[4])
                self.assertIn("idle", sprite.animations)
                self.assertIsNotNone(animation_state)
                self.assertEqual(
                    set(sprite.animations),
                    {"move", "attack", "idle", "dead"},
                )
                self.assertEqual(animation_state.display_scale, 2.0)
                self.assertAlmostEqual(
                    animation_state.animation_data.clips["attack"].duration,
                    attack_durations[identifier],
                )
                self.assertGreaterEqual(
                    combat.cooldown,
                    animation_state.animation_data.clips["attack"].duration,
                )
                self.assertEqual(character.name, CHARACTER_PROFILES[identifier].display_name)
                self.assertEqual(CHARACTER_PROFILES[identifier].identifier, identifier)
                self.assertTrue(CHARACTER_PROFILES[identifier].role)

    def test_only_mage_has_area_attack_component(self):
        duelist = create_character("duelist", x=0, y=0)
        hunter = create_character("hunter", x=0, y=0)
        mage = create_character("mage", x=0, y=0)

        self.assertIsNone(duelist.get_component(AreaAttackComponent))
        self.assertIsNone(hunter.get_component(AreaAttackComponent))
        area_attack = mage.get_component(AreaAttackComponent)
        self.assertEqual(area_attack.radius, 135)
        self.assertEqual(area_attack.secondary_damage_ratio, 0.5)

    def test_unknown_profile_fails_explicitly(self):
        with self.assertRaisesRegex(ValueError, "Perfil de personagem desconhecido"):
            create_character("unknown", x=0, y=0)


class CharacterAttackTests(unittest.TestCase):
    def test_battle_resolves_attacks_at_the_visual_hit(self):
        for identifier, expected_damage in (
            ("duelist", 18),
            ("hunter", 9),
            ("mage", 12),
        ):
            with self.subTest(identifier=identifier):
                event_bus = EventBus()
                attacker = create_character(
                    identifier,
                    x=100,
                    y=100,
                    event_bus=event_bus,
                )
                primary = make_enemy(
                    "Primary",
                    x=500 if identifier == "hunter" else 245,
                    event_bus=event_bus,
                )
                attacker.set_opponent_team([primary])
                attacker.get_component(TargetingComponent).state = "PREPARANDO"
                combat = attacker.get_component(CombatComponent)
                combat.cooldown_timer = combat.cooldown

                scene = BattleScene.__new__(BattleScene)
                scene.event_bus = event_bus
                scene.stage_manager = SimpleNamespace(
                    state=StageState.COMBATE,
                    update=lambda dt: None,
                )
                scene.time_aliados = [attacker]
                scene.time_inimigos = [primary]
                scene.rally_opportunities = []
                scene.critical_opportunities = []
                scene.critical_cooldown_timer = 0.0
                scene.floating_texts = []
                scene.magic_effects = []
                scene.projectiles = []
                scene.is_paused = False

                event_bus.inscrever("dano_recebido", scene)
                try:
                    scene.update(0.0)
                    self.assertEqual(primary.current_hp, 100)
                    self.assertEqual(
                        len(scene.magic_effects),
                        1 if identifier == "mage" else 0,
                    )

                    scene.update(0.199)
                    self.assertEqual(primary.current_hp, 100)

                    scene.update(0.002)
                    if identifier == "hunter":
                        self.assertEqual(primary.current_hp, 100)
                        self.assertEqual(scene.critical_opportunities, [])
                        self.assertEqual(len(scene.projectiles), 1)
                        projectile = scene.projectiles[0]
                        self.assertGreater(
                            projectile.start[0],
                            attacker.rect.centerx,
                        )
                        self.assertGreaterEqual(projectile.flight_seconds, 0.12)
                        self.assertLess(projectile.flight_seconds, 0.35)
                        scene.update(projectile.flight_seconds)
                        self.assertEqual(primary.current_hp, 100 - expected_damage)
                        self.assertIsNotNone(projectile.impact_elapsed)
                        self.assertEqual(len(scene.critical_opportunities), 1)
                    else:
                        self.assertEqual(primary.current_hp, 100 - expected_damage)

                    self.assertEqual(
                        len(scene.magic_effects),
                        1 if identifier == "mage" else 0,
                    )
                    if identifier == "mage":
                        self.assertIsInstance(
                            scene.magic_effects[0],
                            MagicOrbEffect,
                        )
                        self.assertFalse(scene.magic_effects[0].awaiting_impact)
                finally:
                    event_bus.desinscrever("dano_recebido", scene)

    def test_duelist_attack_damages_only_its_primary_target(self):
        scene = make_test_scene()
        duelist = create_character("duelist", x=0, y=100)
        primary = make_enemy("Primary", x=250)
        other = make_enemy("Other", x=300)
        duelist.get_component(TargetingComponent).set_opponent_team([primary, other])

        scene._resolve_attack(duelist, primary)

        self.assertEqual(primary.current_hp, 82)
        self.assertEqual(other.current_hp, 100)

    def test_magic_orb_continues_when_mage_receives_damage(self):
        event_bus = EventBus()
        mage = create_character("mage", x=100, y=100, event_bus=event_bus)
        primary = make_enemy("Primary", x=245, event_bus=event_bus)
        mage.set_opponent_team([primary])
        mage.get_component(TargetingComponent).state = "PREPARANDO"
        combat = mage.get_component(CombatComponent)
        combat.cooldown_timer = combat.cooldown

        scene = BattleScene.__new__(BattleScene)
        scene.event_bus = event_bus
        scene.stage_manager = SimpleNamespace(
            state=StageState.COMBATE,
            update=lambda dt: None,
        )
        scene.time_aliados = [mage]
        scene.time_inimigos = [primary]
        scene.rally_opportunities = []
        scene.critical_opportunities = []
        scene.critical_cooldown_timer = 0.0
        scene.floating_texts = []
        scene.magic_effects = []
        scene.projectiles = []
        scene.is_paused = False

        scene.update(0.0)
        effect = scene.magic_effects[0]
        mage.take_damage(5, attacker=primary)
        scene.update(0.01)

        self.assertFalse(effect.cancelled)
        self.assertEqual(
            mage.get_component(AnimationStateComponent).state,
            AnimationState.ATTACK,
        )
        self.assertEqual(primary.current_hp, primary.max_hp)

    def test_mage_area_hits_nearby_enemies_without_splash_criticals(self):
        scene = make_test_scene()
        mage = create_character("mage", x=0, y=100, event_bus=scene.event_bus)
        primary = make_enemy("Primary", x=250, event_bus=scene.event_bus)
        nearby = make_enemy("Nearby", x=370, event_bus=scene.event_bus)
        outside_radius = make_enemy("Outside", x=420, event_bus=scene.event_bus)
        ally = Entity(
            name="Ally",
            team="aliado",
            event_bus=scene.event_bus,
        )
        ally.add_component(TransformComponent(x=370, y=100))
        ally.add_component(HealthComponent(max_hp=100))
        enemies = [primary, nearby, outside_radius]
        mage.get_component(TargetingComponent).set_opponent_team(enemies)
        scene.time_aliados = [mage, ally]
        scene.time_inimigos = enemies

        scene._resolve_attack(mage, primary)

        self.assertEqual(primary.current_hp, 88)
        self.assertEqual(nearby.current_hp, 94)
        self.assertEqual(outside_radius.current_hp, 100)
        self.assertEqual(scene.magic_effects, [])
        self.assertEqual(ally.current_hp, 100)
        self.assertEqual(len(scene.critical_opportunities), 1)
        self.assertIs(scene.critical_opportunities[0].enemy, primary)

        scene._try_critical(nearby)
        self.assertEqual(nearby.current_hp, 94)
        scene._try_critical(primary)
        self.assertEqual(primary.current_hp, 85)

    def test_hunter_damage_resolver_hits_only_its_primary_target(self):
        scene = make_test_scene()
        hunter = create_character("hunter", x=0, y=100)
        primary = make_enemy("Primary", x=250)
        other = make_enemy("Other", x=300)
        hunter.get_component(TargetingComponent).set_opponent_team([primary, other])

        scene._resolve_attack(hunter, primary)

        self.assertEqual(primary.current_hp, 91)
        self.assertEqual(other.current_hp, 100)

    def test_hunter_critical_adds_a_piercing_arrow_effect(self):
        scene = make_test_scene()
        hunter = create_character("hunter", x=0, y=100)
        enemy = make_enemy("Primary", x=250)
        scene.critical_opportunities.append(
            CriticalOpportunity(hunter, enemy, 9, 1.0)
        )

        scene._try_critical(enemy)

        self.assertEqual(enemy.current_hp, 98)
        self.assertEqual(len(scene.projectiles), 1)
        self.assertTrue(scene.projectiles[0].piercing)


if __name__ == "__main__":
    unittest.main()
