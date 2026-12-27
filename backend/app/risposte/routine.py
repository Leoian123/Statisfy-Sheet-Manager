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
    copia_id: int | None = campo("D714: quale copia del PG studia; vuota = una non sua, o quella che studiava non c'è più")
    copia_persa: str | None = campo("D714: perché la copia scelta non c'è più; la routine si ferma")
    progetto_id: int | None = campo("D716: la ricetta con cui raccoglie")
    progetto: str | None
    possedimento_id: int | None = campo("D716: dove raccoglie; vuoto = il luogo non c'è più, e la routine si ferma")
    luogo: str | None
    durata_s: int | None
    pet: list[Breve] = campo("D711: i pet che porta a caccia, nell'ordine in cui li chiama")
    testo: str
    finito: str | None = campo("D699: perché l'oggetto non gli insegna più niente; la routine si ferma")
    capito: int | None = forse("D702: quanta parte capisce dell'oggetto che studia, in %; vuoto se l'oggetto non lo dice")


class StopRoutine(Forma):
    risorsa_id: int
    sotto_pct: int


type StatoRoutine = Literal["proposta", "approvata", "rifiutata"]


type RispostaCompagno = Literal["invitato", "accettato", "rifiutato"]


class CompagnoRoutine(Forma):
    """D711: chi caccia con il PG; un PNG c'è e basta, per un PG risponde il suo giocatore"""
    portatore_id: int
    nome: str
    png: bool
    risposta: RispostaCompagno


class Routine(Forma):
    id: int
    pg_id: int
    nome: str
    stato: StatoRoutine
    priorita: int
    contesto: Breve
    passi: list[PassoRoutine]
    stop: list[StopRoutine]
    pet_giu: int | None = campo("D711: si ferma quando ne sono andati giù tanti; vuoto = mai")
    pet_sotto_pct: int | None = campo("D711: si ferma quando la vita di un pet scende sotto; vuoto = mai")
    compagni: list[CompagnoRoutine]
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


class PetPortabile(Breve):
    livello: int


class CompagnoPossibile(Forma):
    portatore_id: int
    nome: str
    png: bool


class RaccoltaPossibile(Forma):
    """D716: una ricetta del PG in cui non entra niente, e i luoghi che conosce dove si trova ciò che cerca"""
    id: int
    nome: str
    luoghi: list[Breve]


class RoutineConChiEsito(Forma):
    """D711: chi il PG può portare a caccia"""
    pet: list[PetPortabile]
    in_campo: int = campo("quanti pet tiene in campo insieme (D375); gli altri entrano quando uno va giù")
    compagni: list[CompagnoPossibile]


class InvitoRoutine(Forma):
    """D711: la routine di un altro PG in cui questo è un compagno"""
    routine_id: int
    nome: str
    di: Breve
    stato: StatoRoutine
    passi: list[str]
    quando: Innesco | None
    risposta: RispostaCompagno
    abilita_id: int | None = campo("con che cosa combatte; vuoto = l'attacco base")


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
