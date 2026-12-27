"""Titoli, concessioni e statistiche di una fonte."""
from __future__ import annotations

from typing import Literal

from .. import concessioni
from .base import Forma, campo, forse
from .comuni import RaritaDef, TipoPossessore
from .modificatori import Modificatore

# D164: quando vale ciò che dà una fonte che ha stati (un oggetto); null per le altre fonti. D515: un luogo
# (possedimento o tipo di possedimento) vale per chi ci vive o per chi ci si trova.
type ValeSe = Literal[*concessioni.NOMI_STATO]


class StatisticaFonte(Forma):
    """D113 §3: una riga delle statistiche che una fonte dà (titolo, classe, razza, talento), come la rilegge il
    server. Sulla scheda di un personaggio una classe dice anche se viene da una madre (`ereditata`) e se vale
    adesso (`vale`)."""
    id: int
    statistica_id: int
    nome: str
    codice: str
    valore: float
    vincolata: bool
    testo: str
    ereditata: bool = forse()
    vale: bool = forse()
    vale_se: ValeSe | None = forse()


class ParametriConcessione(Forma):
    """`grado` per un'abilità; `stack`, `valore` e (solo se non è vincolata) `durata_s` per uno status."""
    grado: int = forse()
    stack: int = forse()
    valore: float = forse()
    durata_s: int = forse()
    quantita: int = forse()
    quantita_max: int = forse()
    probabilita: float = forse()


class Concessione(Forma):
    """Una concessione con i nomi letti dal catalogo. `testo` = la riga da leggere. `modificatori` = ciò che la passiva
    concessa cambia ai numeri (vuoto per tutto il resto): è lì che si legge un bonus della fonte. Sulla scheda di un
    personaggio una classe dice anche se la concessione viene da una classe madre (`ereditata`) e se vale adesso
    (`vale`)."""
    id: int
    fonte_id: int | None
    oggetto_id: int
    oggetto: str | None
    oggetto_tipo: Literal[*concessioni.OGGETTI] | None
    oggetto_sottotipo: str | None
    archiviato: bool
    vale_se: ValeSe | None = forse("D164: quando vale (per una fonte che è un oggetto)")
    vincolata: bool
    parametri: ParametriConcessione | None
    modificatori: list[Modificatore]
    testo: str
    ereditata: bool = forse()
    vale: bool = forse()
    limite_consegne: int | None = forse("D90: quante volte al massimo uno stesso personaggio la riceve (vuoto = "
                                        "senza limite); `avviso` = ciò che il server segnala a chi scrive la fonte "
                                        "(uno status che consegna un'abilità senza limite)")
    avviso: str | None = forse()
    se_abilita_id: int | None = forse("D703: vale solo per chi in quell'abilità ha il grado chiesto")
    se_abilita: str | None = forse()
    se_grado_da: int | None = forse()
    se_grado_sotto: int | None = forse()


class TitoloDefPossessori(Forma):
    id: int
    nome: str
    tipo: TipoPossessore = forse()


class TitoloDef(Forma):
    id: int
    nome: str
    descrizione: str
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    unico: bool
    alias: list[str]
    stato: str
    archiviata: bool
    statistiche: list[StatisticaFonte] = campo("D282: anche un PNG (`tipo` «png»); un titolo unico resta unico fra "
                                               "PG e PNG")
    concessioni: list[Concessione]
    possessori: list[TitoloDefPossessori]


class ConcedibiliAbilita(Forma):
    id: int
    nome: str
    tipo: str
    x: int
    archiviata: bool


class ConcedibiliStatus(Forma):
    id: int
    nome: str
    archiviata: bool


class Concedibili(Forma):
    abilita: list[ConcedibiliAbilita]
    status: list[ConcedibiliStatus]
    oggetti: list[ConcedibiliStatus] = forse("D170: gli oggetti del catalogo, che si consegnano una volta con la "
                                             "quantità")


class StatisticaScelta(Forma):
    """Una statistica del catalogo fra cui l'editor di una fonte sceglie."""
    id: int
    codice: str
    nome: str
    archiviata: bool


class SezTitoli(Forma):
    id: int = forse()
    note: list[str] = forse("ciò che una modifica ha fatto a chi possiede il titolo (ciò che è stato consegnato, "
                            "ciò che non si è potuto dare)")
    titoli: list[TitoloDef]
    rarita: list[RaritaDef]
    concedibili: Concedibili
    statistiche_catalogo: list[StatisticaScelta]


class TitoloPosseduto(Forma):
    """Un titolo che il personaggio possiede, come lo mostra la scheda (`Character.titoli`)."""
    id: int
    titolo_id: int
    nome: str
    descrizione: str
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    unico: bool
    archiviato: bool
    acquisito_at: str
    statistiche: list[StatisticaFonte] = forse()
    concessioni: list[Concessione]
