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
