"""L'offerta fra due parti (D500)."""
from __future__ import annotations

from typing import Literal

from .. import pg_abilita
from .base import Forma, campo, forse
from .comuni import Breve

type TipoParte = Literal[*pg_abilita.TIPI]


class OffertaDa(Forma):
    tipo: TipoParte
    id: int
    nome: str


class OffertaA(Forma):
    tipo: TipoParte
    id: int
    nome: str


type Lato = Literal["dai", "chiedi"]


class VoceOfferta(Forma):
    id: int = forse()
    lato: Lato
    oggetto_id: int
    nome: str = forse()
    quantita: int
    dal_catalogo: bool = forse()
    valore: float | None = forse()


class OffertaMissioneBreve(Forma):
    id: int
    titolo: str


type StatoOfferta = Literal["aperta", "accettata", "rifiutata", "ritirata"]


class OffertaPuoi(Forma):
    decidere: bool
    ritirare: bool


class Offerta(Forma):
    id: int
    da: OffertaDa
    a: OffertaA
    voci: list[VoceOfferta]
    missione: OffertaMissioneBreve | None
    nota: str
    stato: StatoOfferta
    creata_at: str
    decisa_at: str | None
    partecipazione_id: int | None
    puoi: OffertaPuoi = campo("ciò che chi legge può fare adesso: accettare o rifiutare (per il destinatario), "
                              "ritirare (per chi offre)")


class DestinatariOffertaValute(Forma):
    id: int
    nome: str
    valore: float | None


class DestinatariOfferta(Forma):
    pg: list[Breve]
    npc: list[Breve]
    valute: list[DestinatariOffertaValute]
