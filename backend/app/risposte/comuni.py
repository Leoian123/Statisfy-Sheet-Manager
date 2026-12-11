"""Le forme che più domini usano."""
from __future__ import annotations

from typing import Literal

from .. import portatore, regni, status
from .base import Forma, forse


class FonteTrattoFonteEsterna(Forma):
    tipo: str
    id: int


class FonteTratto(Forma):
    """Da dove viene un'abilità o uno status concesso da una fonte. `vincolata` (D80): lo ha solo finché ha la fonte.
    La fonte può essere uno status (D81); se il giocatore non lo vede (D53) `nascosta` è vero, `fonte_id` è vuoto e
    `fonte` è un testo generico."""
    concessione_id: int | None
    fonte_id: int | None
    fonte: str
    fonte_tipo: str
    vincolata: bool = forse()
    nascosta: bool = forse()
    particolarita_id: int = forse()
    nodo_abilita_id: int = forse()
    nodo_istanza_id: int = forse()
    ciclo: int = forse()
    fonte_esterna: FonteTrattoFonteEsterna = forse()


class RaritaDef(Forma):
    """Un livello della scala chiusa delle rarità (passo 9, D18): chiave stabile, nome mostrato, posizione."""
    chiave: str
    nome: str
    grado: int


class Opzione(Forma):
    v: str
    nome: str


# D522: chi può avere abilità, status, oggetti… e come lo dicono gli elenchi di chi possiede una fonte
type TipoPortatore = Literal[*portatore.TIPI]
type TipoPossessore = Literal[*portatore.NEGLI_ELENCHI.values()]

type TipoTitolare = Literal[*regni.TITOLARI]

type TipoChi = Literal["seggio"] | TipoTitolare


class EntitaRegno(Forma):
    """Un titolare, un amministratore, un occupante, un vassallo o un signore, come lo rende il server."""
    tipo: TipoChi
    id: int
    nome: str


class Breve(Forma):
    id: int
    nome: str


class EntitaNome(Forma):
    """Un'entità qualsiasi, indicata per tipo e id, con il suo nome."""
    tipo: str
    id: int | None
    nome: str


# La chiave di uno slot: le chiavi e i nomi li manda il server (`RulesConfig.slots`, D524).
type SlotKey = str

# ---------------------------------------------------------------- status D466: neutro = né beneficio né danno (il
# predefinito)
type Polarita = Literal[*status.POLARITA]
