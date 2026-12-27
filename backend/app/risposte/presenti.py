"""I presenti dei PG (D468-D474)."""
from __future__ import annotations

from typing import Literal

from .. import presenti
from .base import Forma, campo, forse
from .comuni import Breve, TipoPortatore


class QuadroPresentiOrologio(Forma):
    ora: int
    calendario: str


class PresentePgEsclusoDa(Forma):
    id: int
    testo: str


class PresentePg(Forma):
    id: int
    nome: str
    ora: int = campo("il presente del PG, in secondi dell'orologio, e la sua data")
    calendario: str
    scarto: int | None = campo("quanto è avanti alla frontiera (null senza frontiera)")
    in_conta: bool = campo("il Master lo conta per la frontiera (D470); `conta` = conta davvero (un evento può "
                           "escluderlo, D474)")
    conta: bool
    fermo: bool = campo("porta «Fermo nel tempo» (D471)")
    escluso_da: PresentePgEsclusoDa | None
    gruppo: Breve | None


class QuadroPresentiGruppi(Forma):
    id: int
    nome: str
    ora: int | None
    membri: list[int]


class QuadroPresentiEventi(Forma):
    id: int
    testo: str
    inizio: int
    durata_s: int | None
    partecipanti: list[int]


class AvvisoEventoAvanti(Forma):
    id: int
    nome: str
    ora: int
    fermo: bool


class AvvisoEvento(Forma):
    evento: PresentePgEsclusoDa
    inizio: int
    avanti: list[AvvisoEventoAvanti]
    indietro: list[AvvisoEventoAvanti]
    testo: str


class ContattoEntita(Forma):
    tipo: TipoPortatore | Literal["oggetto", "regno", "luogo"] | None
    id: int | None
    nome: str


class ContattoCalendario(Forma):
    presente: str
    presente_altro: str


class Contatto(Forma):
    id: int
    pg: Breve
    presente: int
    altro: Breve
    presente_altro: int
    scarto: int
    entita: ContattoEntita
    modo: Literal["tocco", "lettura"] = forse("D481: «lettura» se chi è indietro ha solo guardato")
    sessione: int | None
    at: str
    scelta: Literal[*presenti.SCELTE] | None
    fascia: str | None
    status_istanza_id: int | None
    nota: str
    decisa_at: str | None
    calendario: ContattoCalendario


class QuadroPresenti(Forma):
    orologio: QuadroPresentiOrologio
    frontiera: QuadroPresentiOrologio | None
    scarto_massimo_s: int
    presenti: list[PresentePg]
    gruppi: list[QuadroPresentiGruppi]
    eventi: list[QuadroPresentiEventi]
    avvisi_eventi: list[AvvisoEvento]
    contatti: list[Contatto]


class RecuperoUso(Forma):
    istanza_id: int
    volte: int


class RecuperoBlocco(Forma):
    routine_id: int
    nome: str
    inizio: int
    fine: int
    giri: int = campo("i giri interi del ciclo dei passi")
    vissuto: int = campo("i secondi vissuti dai passi; il resto del blocco è routine senza passi o, dopo uno stop, "
                         "riposo")
    usi: list[RecuperoUso]
    fermata: str | None = campo("la condizione di stop che ha fermato la routine")
    avvisi: list[str]


class RecuperoScontro(Forma):
    """D706: lo scontro di una routine che è passato al tavolo"""
    id: int
    nome: str
    attivo: bool = campo("aperto adesso; no = aspetta che finisca quello al tavolo")


class RecuperoEsito(Forma):
    pg_id: int
    da: int
    a: int = campo("dove è arrivato il presente del PG")
    caduta: str | None = campo("se è caduto durante una routine: il salto si è fermato lì (D703)")
    scontro: RecuperoScontro | None = campo("se uno scontro è passato al tavolo: il salto si è fermato lì (D706)")
    routine: list[RecuperoBlocco]
    riposo_s: int
    tolti: list[str] = campo("gli status tolti dal riposo (non i nascosti)")
    avvisi: list[str]
    richiesta_progresso_id: int | None = campo("la richiesta di progresso per il Master, se le routine hanno usato "
                                               "abilità")


class RecuperoRisposta(Forma):
    """D541: il giocatore apre una richiesta (`richiesta_id`); il Master salta subito (`esito`)."""
    richiesta_id: int | None
    esito: RecuperoEsito | None


class RecuperoMeta(Forma):
    nome: str
    ora: int
    calendario: str


class RecuperoMete(Forma):
    """D541: dove è il PG e fin dove può chiedere di saltare."""
    presente: QuadroPresentiOrologio
    mete: list[RecuperoMeta]
    in_attesa: int | None = campo("la richiesta di recupero ancora aperta")

