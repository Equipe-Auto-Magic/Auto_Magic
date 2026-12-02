import unittest
from types import SimpleNamespace

from src.entity import (
    CombatComponent,
    Entity,
    HealthComponent,
    TransformComponent,
)
from src.events import BuffDeFuria, gerenciador_eventos


def make_ally(name, damage):
    ally = Entity(name=name, team="aliado")
    ally.add_component(TransformComponent(x=0, y=0))
    ally.add_component(HealthComponent(max_hp=10))
    ally.add_component(CombatComponent(dano=damage, alcance=45))
    return ally


class FuryTests(unittest.TestCase):
    def notify_death(self, ally):
        ally.take_damage(ally.current_hp)

    def test_each_allied_death_grants_one_multiplicative_stack_to_survivors(self):
        first = make_ally("First", 18)
        second = make_ally("Second", 9)
        survivor = make_ally("Survivor", 9)
        allies = [first, second, survivor]
        battle_scene = SimpleNamespace(floating_texts=[])
        buff = BuffDeFuria(allies, battle_scene)
        gerenciador_eventos.inscrever("entidade_morta", buff)

        try:
            self.notify_death(first)
            self.assertEqual(second.attack_damage, 11)
            self.assertEqual(survivor.attack_damage, 11)

            self.notify_death(second)
            self.assertEqual(second.attack_damage, 11)
            self.assertEqual(survivor.attack_damage, 14)
            self.assertEqual(
                battle_scene.floating_texts[-1].text,
                "FÚRIA x2: ATK 9 -> 14",
            )
        finally:
            gerenciador_eventos.desinscrever("entidade_morta", buff)

    def test_repeated_death_notification_does_not_add_an_extra_stack(self):
        fallen = make_ally("Fallen", 18)
        survivor = make_ally("Survivor", 9)
        battle_scene = SimpleNamespace(floating_texts=[])
        buff = BuffDeFuria([fallen, survivor], battle_scene)
        gerenciador_eventos.inscrever("entidade_morta", buff)

        try:
            fallen.take_damage(fallen.current_hp)
            self.assertEqual(survivor.attack_damage, 11)

            gerenciador_eventos.notificar("entidade_morta", fallen)

            self.assertEqual(survivor.attack_damage, 11)
            self.assertEqual(len(battle_scene.floating_texts), 1)
        finally:
            gerenciador_eventos.desinscrever("entidade_morta", buff)

    def test_enemy_death_does_not_trigger_fury(self):
        ally = make_ally("Ally", 9)
        enemy = Entity(name="Enemy", team="inimigo")
        enemy.add_component(HealthComponent(max_hp=10))
        buff = BuffDeFuria([ally])
        gerenciador_eventos.inscrever("entidade_morta", buff)

        try:
            enemy.take_damage(enemy.current_hp)

            self.assertEqual(ally.attack_damage, 9)
        finally:
            gerenciador_eventos.desinscrever("entidade_morta", buff)


if __name__ == "__main__":
    unittest.main()
