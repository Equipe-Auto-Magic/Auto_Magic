"""
Módulo de Eventos e Padrão de Projeto Observer para o Auto-Battler.
Contém a infraestrutura do EventBus, a classe base Observador e as Habilidades Passivas.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence

if TYPE_CHECKING:
    from src.entity import Entity


@dataclass(frozen=True)
class DamageEvent:
    """Registra o dano efetivamente aplicado sem expor a lógica de vida."""

    target: "Entity"
    attacker: Optional["Entity"]
    amount: int
    critical_eligible: bool = True


@dataclass(frozen=True)
class FuryStackApplied:
    """Resultado da regra de Fúria, sem dependência da interface."""

    ally: "Entity"
    stack_count: int
    base_damage: int
    attack_damage: int


class Observador(ABC):
    """Interface/Classe Base para todos os Observadores do jogo."""

    @abstractmethod
    def ao_notificar(self, evento: str, dados: Any) -> None:
        """Método executado quando um evento no qual este observador está inscrito é disparado."""
        pass


class EventBus:
    """
    Barramento de eventos de escopo explícito (Subject/Publisher).

    A instância pertence a uma campanha ou contexto; não é um singleton global.
    """

    def __init__(self):
        self._observadores: Dict[str, List[Observador]] = {}

    def inscrever(self, evento: str, observador: Observador) -> None:
        """Inscreve um observador em um determinado canal de evento."""
        if evento not in self._observadores:
            self._observadores[evento] = []
        if observador not in self._observadores[evento]:
            self._observadores[evento].append(observador)

    def desinscrever(self, evento: str, observador: Observador) -> None:
        """Remove a inscrição de um observador de um determinado canal de evento."""
        if evento in self._observadores and observador in self._observadores[evento]:
            self._observadores[evento].remove(observador)

    def notificar(self, evento: str, dados: Any) -> None:
        """Notifica todos os observadores inscritos no evento fornecido."""
        if evento in self._observadores:
            for obs in list(self._observadores[evento]):
                obs.ao_notificar(evento, dados)


class BuffDeFuria(Observador):
    """
    Cada aliado derrotado concede uma pilha multiplicativa de 25% aos aliados
    vivos. O dano é recalculado a partir do valor-base para evitar deriva.
    """

    DAMAGE_MULTIPLIER = 1.25

    def __init__(self, time_aliados: Sequence["Entity"], event_bus: EventBus):
        self.time_aliados = time_aliados
        self.event_bus = event_bus
        self._base_attack_damage = {
            aliado: aliado.attack_damage for aliado in time_aliados
        }
        self._stacks_by_ally = {aliado: 0 for aliado in time_aliados}
        self._processed_deaths = set()
        self.event_bus.inscrever("entidade_morta", self)

    def cleanup(self) -> None:
        self.event_bus.desinscrever("entidade_morta", self)

    def ao_notificar(self, evento: str, dados: Any) -> None:
        if (
            evento != "entidade_morta"
            or dados not in self.time_aliados
            or dados in self._processed_deaths
            or dados.is_alive()
        ):
            return

        self._processed_deaths.add(dados)
        sobreviventes = [
            aliado
            for aliado in self.time_aliados
            if aliado is not dados and aliado.is_alive()
        ]
        if not sobreviventes:
            return

        print("Aliado caiu! Fúria ativada: Dano aumentado!")
        for aliado in sobreviventes:
            base_damage = self._base_attack_damage.setdefault(
                aliado,
                aliado.attack_damage,
            )
            stack_count = self._stacks_by_ally.get(aliado, 0) + 1
            self._stacks_by_ally[aliado] = stack_count
            previous_damage = aliado.attack_damage
            ally_damage = int(
                base_damage * self.DAMAGE_MULTIPLIER ** stack_count
            )
            aliado.attack_damage = ally_damage
            print(
                f"[BUFF DE FURIA] {aliado.name}: ATK {previous_damage} -> "
                f"{ally_damage} (pilha {stack_count})."
            )

            self.event_bus.notificar(
                "furia_aplicada",
                FuryStackApplied(
                    ally=aliado,
                    stack_count=stack_count,
                    base_damage=base_damage,
                    attack_damage=ally_damage,
                )
            )
