"""Gli incantesimi improvvisati e i grimori (D401-D405)."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .comuni import Breve
from .mech import Mech
from .pg_abilita import UsoAbilita


class Definizione(Forma):
    """Un incantesimo dato al momento (D401): le sfere per id, il livello richiesto lo conferma il Master."""
    nome: str
    descrizione: str = forse()
    sfere: list[int]
    livello_lancio: int
    mech: Mech
    fonti: list[float] = forse("Gli incantesimi fusi (D402) e i visti imitati (D403), per id.")
    visti: list[float] = forse()


class UsoImprovvisato(UsoAbilita):
    definizione: Definizione


class GrimorioScritti(Forma):
    abilita_id: int
    nome: str
    uso_id: int | None
    scritto_at: str


class Grimorio(Forma):
    oggetto_istanza_id: int
    oggetto_id: int
    nome: str
    slot: int
    liberi: int
    in_attesa: int = forse("D447: le richieste del grimorio in attesa (ognuna tiene il suo slot)")
    scritti: list[GrimorioScritti]


class ImprovvisatiPgSfere(Forma):
    id: int
    codice: str
    nome: str
    studiata: bool


class ImprovvisatiPgIncantesimi(Forma):
    id: int
    nome: str
    livello_lancio: int | None


class ImprovvisatiPg(Forma):
    usi: list[UsoImprovvisato]
    grimori: list[Grimorio]
    sfere: list[ImprovvisatiPgSfere] = campo("`studiata` = il PG ne conosce la conoscenza; le altre valgono grado 0 "
                                             "(D403).")
    incantesimi: list[ImprovvisatiPgIncantesimi]


class VistoChi(Forma):
    tipo: str = forse()
    id: int = forse()
    nome: str


class Visto(Forma):
    id: int
    at: str
    pg_id: int
    scontro_id: int | None
    uso_id: int | None
    abilita_id: int | None
    chi: VistoChi
    nome: str
    descrizione: str
    sfere: list[Breve]


class BozzaImprovvisataSorgenti(Forma):
    indice: int
    tipo: Literal["fonte", "visto"]
    id: int
    nome: str
    livello: int | None


# D446: una parte componibile della fusione, con le sue opzioni (solo valori delle fonti). `valore` è l'indice
# della fonte, oppure «tutte» dove la parte si unisce (sfere, effetti dello stesso tipo, etichette, aggiunte).
type ValoreParte = Literal["tutte"] | int


class ParteFusioneOpzioni(Forma):
    valore: ValoreParte
    testo: str


class ParteFusione(Forma):
    chiave: str
    nome: str
    opzioni: list[ParteFusioneOpzioni]
    default: ValoreParte
    scelta: ValoreParte


class BozzaImprovvisata(Forma):
    nome: str
    descrizione: str = forse()
    sfere: list[int]
    mech: Mech
    fonti: list[int] = forse("Gli incantesimi fusi (D402) e i visti imitati (D403), per id.")
    visti: list[int] = forse()
    livello_lancio: int | None
    livello_da_confermare: bool
    mech_testo: str = forse()
    mech_nomi: Mech = forse("La meccanica nella forma dell'editor (ogni voce per riferimento, D368).")
    sorgenti: list[BozzaImprovvisataSorgenti] = forse("D446: le fonti (in ordine), le parti con le opzioni, le "
                                                      "scelte che valgono, quante fonti si fondono al massimo.")
    parti: list[ParteFusione] = forse()
    scelte: dict[str, ValoreParte] = forse()
    fonti_massime: int = forse()
    avviso: str = forse()
