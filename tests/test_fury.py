import unittest

from src.entity import (
    CombatComponent,
    Entity,
    HealthComponent,
    TransformComponent,
)
from src.events import BuffDeFuria, EventBus, FuryStackApplied


def make_ally(name, damage, event_bus):
    ally = Entity(name=name, team="aliado", event_bus=event_bus)
    ally.add_component(TransformComponent(x=0, y=0))
    ally.add_component(HealthComponent(max_hp=10))
    ally.add_component(CombatComponent(dano=damage, alcance=45))
    return ally


class FuryTests(unittest.TestCase):
    def notify_death(self, ally):
        ally.take_damage(ally.current_hp)

    def test_each_allied_death_grants_one_multiplicative_stack_to_survivors(self):
        event_bus = EventBus()
        first = make_ally("First", 18, event_bus)
        second = make_ally("Second", 9, event_bus)
        survivor = make_ally("Survivor", 9, event_bus)
        allies = [first, second, survivor]
        applied_stacks = []

        class FuryObserver:
            def ao_notificar(self, evento, dados):
                applied_stacks.append(dados)

        observer = FuryObserver()
        event_bus.inscrever("furia_aplicada", observer)
        buff = BuffDeFuria(allies, event_bus)

        try:
            self.notify_death(first)
            self.assertEqual(second.attack_damage, 11)
            self.assertEqual(survivor.attack_damage, 11)

            self.notify_death(second)
            self.assertEqual(second.attack_damage, 11)
            self.assertEqual(survivor.attack_damage, 14)
            self.assertEqual(
                applied_stacks[-1],
                FuryStackApplied(
                    ally=survivor,
                    stack_count=2,
                    base_damage=9,
                    attack_damage=14,
                ),
            )
        finally:
            buff.cleanup()
            event_bus.desinscrever("furia_aplicada", observer)

    def test_repeated_death_notification_does_not_add_an_extra_stack(self):
        event_bus = EventBus()
        fallen = make_ally("Fallen", 18, event_bus)
        survivor = make_ally("Survivor", 9, event_bus)
        applied_stacks = []

        class FuryObserver:
            def ao_notificar(self, evento, dados):
                applied_stacks.append(dados)

        observer = FuryObserver()
        event_bus.inscrever("furia_aplicada", observer)
        buff = BuffDeFuria([fallen, survivor], event_bus)

        try:
            fallen.take_damage(fallen.current_hp)
            self.assertEqual(survivor.attack_damage, 11)

            event_bus.notificar("entidade_morta", fallen)

            self.assertEqual(survivor.attack_damage, 11)
            self.assertEqual(len(applied_stacks), 1)
        finally:
            buff.cleanup()
            event_bus.desinscrever("furia_aplicada", observer)

    def test_enemy_death_does_not_trigger_fury(self):
        event_bus = EventBus()
        ally = make_ally("Ally", 9, event_bus)
        enemy = Entity(name="Enemy", team="inimigo", event_bus=event_bus)
        enemy.add_component(HealthComponent(max_hp=10))
        buff = BuffDeFuria([ally], event_bus)

        try:
            enemy.take_damage(enemy.current_hp)

            self.assertEqual(ally.attack_damage, 9)
        finally:
            buff.cleanup()


if __name__ == "__main__":
    unittest.main()
