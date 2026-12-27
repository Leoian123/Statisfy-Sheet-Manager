"""Le routine (D381, D390)."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .comuni import Breve
from .inneschi import Innesco
from .tempo import Contesto


class PassoRoutine(Forma):
    ordine: int
    abilita_id: int | None
    abilita: str | None
    terreno_id: int | None = campo("D707: il terreno di caccia in cui cerca la preda")
    terreno: str | None
    specie_id: int | None = campo("la preda")
    specie: str | None
    cerca_s: int | None = campo("quanto ci vuole a trovarne una; vuoto se lì non nasce più")
    oggetto_id: int | None = campo("la fonte: un oggetto del catalogo, per esempio un manuale")
    oggetto: str | None
    durata_s: int | None
    testo: str
    finito: str | None = campo("D699: perché l'oggetto non gli insegna più niente; la routine si ferma")
    capito: int | None = forse("D702: quanta parte capisce dell'oggetto che studia, in %; vuoto se l'oggetto non lo dice")


class StopRoutine(Forma):
    risorsa_id: int
    sotto_pct: int


type StatoRoutine = Literal["proposta", "approvata", "rifiutata"]


class Routine(Forma):
    id: int
    pg_id: int
    nome: str
    stato: StatoRoutine
    priorita: int
    contesto: Breve
    passi: list[PassoRoutine]
    stop: list[StopRoutine]
    quando: Innesco | None = campo("quando si fa; null = non è in programma")
    richiesta_id: int | None = campo("l'ultima richiesta di approvazione; null = l'ha scritta il Master")


class AbilitaDiRoutine(Forma):
    id: int
    nome: str
    descrizione: str
    nemico: bool = campo("va su un nemico: senza una preda non si usa")
    preda: bool = campo("si usa in combattimento, contro una preda (D706)")


class RoutineAbilitaEsito(Forma):
    abilita: list[AbilitaDiRoutine] = campo("ciò che un passo può usare, anche senza meccanica (D693)")


class RoutineContestiEsito(Forma):
    contesti: list[Contesto]


class BloccoRoutine(Forma):
    routine_id: int
    nome: str
    inizio: int
    fine: int
    stato: StatoRoutine
    superata_da: Breve | None = campo("la routine che prevale in questo blocco (D390)")


class AgendaRoutine(Forma):
    adesso: int = campo("il presente del PG (D472)")
    da: int
    a: int
    blocchi: list[BloccoRoutine]
