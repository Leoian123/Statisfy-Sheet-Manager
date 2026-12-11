"""Le concessioni di una fonte e i rami (`/api/fonti`, D515)."""
from __future__ import annotations

from typing import Literal

from .. import fonti_mondo
from .base import Forma, campo
from .titoli import Concedibili, Concessione, ValeSe

# I tipi di fonte che si scrivono da qui (`fonti_mondo.TIPI` sul server).
type TipoFonte = Literal[*fonti_mondo.TIPI]


class ConcessioniFonteFonte(Forma):
    tipo: TipoFonte
    id: int
    nome: str
    tipo_nome: str


class ConcessioniFonteStati(Forma):
    vale_se: ValeSe
    nome: str


class ConcessioniFonte(Forma):
    fonte: ConcessioniFonteFonte
    stati: list[ConcessioniFonteStati] = campo("gli stati in cui la fonte si detiene (un luogo: «vive», "
                                               "«si_trova»); vuoto per le altre")
    vincolata_proposta: bool = campo("come nasce una concessione nuova (risposta 1: un rango e un'attività "
                                     "vincolano, il resto consegna)")
    concessioni: list[Concessione]
    concedibili: Concedibili
    note: list[str]


class FonteDelRamo(Forma):
    tipo: TipoFonte
    id: int


class ContenutoRamoConcessione(Forma):
    vincolata: bool | None
    grado: float | None
    vale_se: ValeSe | None
    limite_consegne: float | None


class BozzaRamo(Forma):
    nome: str
    descrizione: str
    deriva_da_id: int
    categoria_id: int | None
    fonte: FonteDelRamo
    concessione: ContenutoRamoConcessione


class VocabolarioRamiSkill(Forma):
    deriva_da_id: int
    nome: str
    categoria_id: int | None
    x: int
    rami: list[str]


class VocabolarioRamiCategorie(Forma):
    categoria_id: int
    nome: str


class VocabolarioRamiTipiFonte(Forma):
    tipo: TipoFonte
    nome: str
    stati: list[ConcessioniFonteStati]
    vincolata_proposta: bool


class VocabolarioRamiFonti(Forma):
    tipo: TipoFonte
    id: int
    nome: str
    concede: list[str]


class VocabolarioRami(Forma):
    """`GET /fonti/rami/vocabolario`: le skill madri, le categorie, i tipi di fonte (stati, proposta) e le fonti, per
    id."""
    skill: list[VocabolarioRamiSkill]
    categorie: list[VocabolarioRamiCategorie]
    tipi_fonte: list[VocabolarioRamiTipiFonte]
    fonti: list[VocabolarioRamiFonti]
    regole: list[str]


class RichiestaRamo(Forma):
    ticket_id: int | None
    titolo: str
    testo: str
    contenuto: BozzaRamo
