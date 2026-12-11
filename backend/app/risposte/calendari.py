"""I calendari del catalogo e le lune (D380)."""
from __future__ import annotations

from .base import Forma, campo, forse
from .comuni import Breve


class CalendarioRapporto(Forma):
    num: int
    den: int


class CalendarioInizio(Forma):
    anno: int
    giorno: int
    secondi: int


class CalendarioMesi(Forma):
    id: int
    nome: str
    giorni: int


class CalendarioEre(Forma):
    id: int
    nome: str
    dall_anno: int
    all_anno: int | None


class Calendario(Forma):
    id: int
    nome: str
    rapporto: CalendarioRapporto = campo("secondi del calendario per secondo di gioco (Aethermoor 1/1, il mondo "
                                         "reale 1/3)")
    inizio: CalendarioInizio = campo("la data all'apertura dell'MMO: l'anno, il giorno dell'anno (da 0), i secondi "
                                     "del giorno")
    settimana_scarto: int
    mesi: list[CalendarioMesi]
    settimana: list[Breve]
    ere: list[CalendarioEre] = campo("`all_anno` escluso: l'anno in cui comincia l'era dopo (null = ancora aperta)")
    principale: bool = forse()


class DataCalendarioMese(Forma):
    id: int
    nome: str
    ordine: int


class DataCalendario(Forma):
    calendario_id: int
    anno: int
    mese: DataCalendarioMese
    giorno: int
    giorno_anno: int
    settimana: Breve | None
    era: Breve | None
    ora: int
    minuto: int
    secondo: int
    testo: str


class Luna(Forma):
    nome: str
    ciclo_giorni: float
    fase_zero: float
    id: int
    fasi: list[str] | None


class CalendarioApi(Calendario):
    descrizione: str | None
    archiviato: bool
    principale: bool
    apertura: DataCalendario
    lune: list[Luna] = forse()


class LunaAllOraFase(Forma):
    indice: int
    nome: str
    frazione: float


class LunaAllOra(Forma):
    """D510: una luna a un'ora dell'orologio, con l'ora della prossima nuova e della prossima piena."""
    calendario_id: int
    calendario: str
    luna_id: int
    nome: str
    ciclo_giorni: float
    fasi: list[str]
    fase: LunaAllOraFase
    prossima_nuova: int
    prossima_piena: int
