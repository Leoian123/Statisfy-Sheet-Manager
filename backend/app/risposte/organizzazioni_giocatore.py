"""Le organizzazioni di un PG, per il suo giocatore."""
from __future__ import annotations

from typing import Literal

from .. import status_istanze
from .base import Forma, forse
from .comuni import Breve


class TipoOrganizzazione(Breve):
    """Il tipo dell'organizzazione con i suoi flag (D329): «viaggiano_insieme» è il party, «cittadinanza» il regno."""
    flag: list[str]


class MembroOrganizzazione(Forma):
    """Un membro come lo vede il giocatore (scelta 4280): PG, PNG o esemplare, con il suo rango (`null` se non ne ha)."""
    tipo: Literal[*status_istanze.TIPI]
    id: int
    nome: str
    rango: Breve | None
    entrato_at: str


class OrganizzazionePgRegno(Breve):
    nascosto: bool = forse()


class OrganizzazionePgGuidaMembri(Forma):
    tipo: Literal[*status_istanze.TIPI]
    id: int
    nome: str


class OrganizzazionePgGuida(Forma):
    id: int
    nome: str
    membri: list[OrganizzazionePgGuidaMembri]


class OrganizzazionePg(Forma):
    """Un'organizzazione di cui il PG è membro (D330): il rango è suo, `null` se non ne ha. Scelta 4280: la
    descrizione, il capo (chi tiene il rango di capo, `null` se nessuno) e gli altri membri dal rango più alto;
    `membri` è `null` per i tipi con la cittadinanza (i regni hanno la loro pagina). Facoltativi: una risposta di
    prima non li ha."""
    id: int
    nome: str
    tipo: TipoOrganizzazione
    archiviata: bool
    rango: Breve | None
    descrizione: str = forse()
    capo: MembroOrganizzazione | None = forse()
    membri: list[MembroOrganizzazione] | None = forse()
    sede: Breve | None = forse("D508: la sede, il regno a cui appartiene, i ranghi che la guidano con chi li tiene")
    regno: OrganizzazionePgRegno | None = forse()
    guida: list[OrganizzazionePgGuida] = forse()
