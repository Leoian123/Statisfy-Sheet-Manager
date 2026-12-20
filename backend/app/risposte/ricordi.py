"""I ricordi di un PG o di un PNG (D587), i racconti (D591) e gli archivi delle organizzazioni (D593)."""
from __future__ import annotations

from typing import Literal

from .. import portatore, ricordi
from .base import Forma, forse
from .base import campo as spiega
from .comuni import TipoPortatore


class RicordoSu(Forma):
    tipo: Literal[*portatore.TIPI, *ricordi.DATI]
    id: int


class RicordoCatena(Forma):
    """Il ricordo da cui viene un racconto (D591), dal più vicino."""
    id: int
    chi: str
    nome: str
    testo: str
    ora: int
    come: str


class Ricordo(Forma):
    """Ciò che si è visto, com'era: non si aggiorna da solo (D587, D588)."""
    id: int
    su: RicordoSu | None = spiega("di che cosa è; null se non c'è più (il ricordo resta) o se lo si sa da altri: "
                                     "si ha il nome che è stato detto, non di chi si parlava")
    nome: str = spiega("il nome sotto cui la si conosceva allora («????» compreso)")
    campo: str = spiega("il campo della visione; vuoto = chi è, o il dato in sé")
    campo_nome: str
    testo: str = spiega("ciò che si è visto, a quel grado")
    ora: int = spiega("quando era vero, in secondi dell'orologio di gioco")
    vista_fino: int = spiega("l'ultima ora a cui l'ha rivista uguale")
    saputo: int | None = spiega("quando l'ha saputo da altri; `ora` è allora il giorno che dichiara chi racconta")
    fonte: Literal[*ricordi.COME]
    come: str
    scontro: str | None
    da: str | None = spiega("chi gliel'ha detto, con il nome che conosce")
    archivio: str | None = spiega("l'organizzazione nel cui archivio l'ha letto (D593)")
    si_racconta: bool = spiega("falso per le missioni, che si condividono (D267)")
    catena: list[RicordoCatena] = forse("solo per il Master: da quale ricordo viene, e quello da quale")


class Esistenza(Forma):
    """D596: una cosa di cui sa solo che c'è, non che cosa."""
    id: str
    testo: str


class Ascoltatore(Forma):
    tipo: Literal[TipoPortatore, "organizzazione"]
    id: int
    nome: str


class VoceArchivio(Forma):
    """Una voce dell'archivio di un'organizzazione: il testo c'è dopo averla letta (per il Master sempre)."""
    id: int
    nome: str
    campo_nome: str
    ora: int = spiega("il giorno della notizia, secondo chi l'ha depositata")
    saputo: int = spiega("quando è stata depositata")
    da: str | None
    letta: bool
    testo: str | None
    catena: list[RicordoCatena] = forse("solo per il Master")


class ArchivioOrganizzazione(Forma):
    organizzazione: Ascoltatore
    voci: list[VoceArchivio]
