"""Il tempo che passa."""
from __future__ import annotations

from typing import Literal

from .. import status_istanze
from .base import Forma, campo, forse
from .comuni import Breve
from .scheda import Resources


class ContestoRigenerazioni(Forma):
    risorsa: str
    ogni_secondi: int
    formula: str


class Contesto(Forma):
    """Cosa fanno i personaggi mentre il tempo passa (combattimento, fuori combattimento, meditazione…): voce del
    catalogo."""
    id: int
    nome: str
    turno_scontro: bool = campo("è il contesto che il motore usa a fine turno di scontro")
    riposo: bool = forse("è il contesto usato dal «Riposo del gruppo» (D56)")
    rigenerazioni: list[ContestoRigenerazioni] = campo("le regole di rigenerazione che valgono in questo contesto "
                                                       "(solo da leggere)")


# D15, D29, D125: il tempo passa per ogni portatore, come lo indicano le rotte dei gruppi.
type TipoPortatore = Literal[*status_istanze.TIPI]


class PortatoreTempo(Forma):
    tipo: TipoPortatore
    id: int
    nome: str


class TempoEsitoPersonaggiScatti(Forma):
    nome: str
    scatti: int
    hp: float
    nascosto: bool


class TempoEsitoPersonaggi(Forma):
    tipo: TipoPortatore = forse("il tipo di portatore (D15, D29: PG, PNG ed esemplari di creature)")
    id: int
    name: str
    recuperato: dict[str, float]
    resources: Resources
    maxes: dict[str, int]
    scaduti: list[str]
    pronte: list[str] = forse()
    scatti: list[TempoEsitoPersonaggiScatti] = forse()
    a_terra: bool = forse()
    registro: list[str] = forse()


class TempoEsitoInneschi(Forma):
    id: int
    azione: str
    scatti: int
    avviso: str


class TempoEsito(Forma):
    secondi: int
    contesto: Breve
    personaggi: list[TempoEsitoPersonaggi] = campo("`recuperato` = quanto ha rigenerato ogni risorsa (valore "
                                                   "esatto, anche negativo); `scaduti` = i nomi degli status "
                                                   "terminati mentre il tempo passava; `pronte` = le abilità la cui "
                                                   "ricarica è finita; `scatti` = i danni e le cure a turno che "
                                                   "hanno agito in quel tempo (quante volte, e di quanto hanno "
                                                   "cambiato gli HP in tutto); `a_terra` = gli HP sono arrivati a "
                                                   "zero; `registro` = le righe che gli inneschi delle passive "
                                                   "hanno scritto mentre il tempo passava (D214: «quando vieni "
                                                   "colpito», la soglia di vita…), per il Master")
    inneschi: list[TempoEsitoInneschi] = forse("D358: gli inneschi (uno solo per tutti i sistemi) scattati in "
                                               "questo passo, che aspettano il Master")
