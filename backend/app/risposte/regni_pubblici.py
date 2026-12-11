"""I regni come li vede chi gioca."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .comuni import Breve, EntitaNome, TipoPortatore
from .regni import Posizione
from .scheda import RegnoBreve


class Quota(Forma):
    nome: str
    quota: int


class RegnoPubblicoCulti(Quota):
    dio_id: int


class RegnoPubblicoPopoli(Quota):
    razza_id: int


class ChiPubblico(Forma):
    """Chi siede, chi tiene, chi amministra: di un PNG solo il nome (il server non manda l'id)."""
    tipo: TipoPortatore | Literal["regno", "seggio"]
    id: int | None = forse()
    nome: str
    nascosto: bool = forse()


class RegnoPubblicoSeggi(Forma):
    id: int
    nome: str
    occupante: ChiPubblico | None


class RelazionePubblica(Forma):
    id: int
    regno: RegnoBreve | None
    altro: RegnoBreve | None
    tipo: Breve | None
    dall_ora: int
    all_ora: float | None
    in_corso: bool


class RegnoPubblico(Forma):
    """Ciò che un giocatore sa di un regno (D308): identità, governo, culti, moneta, popoli, chi siede, relazioni
    pubbliche. D489: un regno nascosto che il PG non conosce è un posto «????» in fondo all'elenco (`id` null,
    `nascosto`, tutto vuoto); dove un altro regno lo nomina, `{id: null, nome: "????", nascosto: true}`."""
    id: int | None
    nome: str
    nascosto: bool = forse()
    descrizione: str
    opportunita: str
    forma_governo: Breve | None
    culto: Breve | None
    culti: list[RegnoPubblicoCulti]
    moneta: Breve | None = campo("D311, D323: la moneta, il baratto o (non definita) la moneta di conto della "
                                 "campagna")
    baratto: bool
    moneta_definita: bool
    popoli: list[RegnoPubblicoPopoli]
    seggi: list[RegnoPubblicoSeggi]
    relazioni: list[RelazionePubblica]


class MisuraRegno(Forma):
    misura_id: int
    nome: str
    valore: float


class PossedimentoPg(Forma):
    id: int
    nome: str
    descrizione: str
    tipo: Breve | None
    contenitore: Breve | None
    amministratore: ChiPubblico | None
    capitale: bool
    portata: float | None
    misure: list[MisuraRegno]
    posizione: Posizione | None
    portata_propria: int | None
    titolare: EntitaNome
    terra_di_nessuno: bool
    partenza: bool


class DominioPgStatistiche(Forma):
    misura_id: int
    nome: str
    base: float
    valore: float


class DominioPgProvinceConNome(Forma):
    id: int
    nome: str
    tipo: str


class DominioPgProvinceEmerse(Forma):
    tipo_id: int
    tipo: str
    quante: float
    da_tipo: str
    conta: float
    soglia: float


class DominioPgProvince(Forma):
    con_nome: list[DominioPgProvinceConNome]
    emerse: list[DominioPgProvinceEmerse]


class VassalloPg(Forma):
    vassallaggio_id: int
    titolare: ChiPubblico | None
    possedimenti: int
    vassalli: list[VassalloPg]


class DominioPg(Forma):
    statistiche: list[DominioPgStatistiche]
    province: DominioPgProvince
    vassalli: list[VassalloPg]


class MissioneRegno(Forma):
    """D310: una missione del regno del PG che il PG conosce."""
    id: int
    titolo: str
    rarita: str | None
    rarita_nome: str | None
    livello_consigliato: float | None
    descrizione: str | None
    in_corso: bool


class PgRegni(Forma):
    pg: Breve
    cittadinanza: RegnoBreve | None
    regno_di_partenza: RegnoBreve | None
    luogo_di_partenza: Breve | None
    possedimenti: list[PossedimentoPg]
    dominio: DominioPg
    signore: ChiPubblico | None = campo("il signore, se il PG è vassallo di qualcuno")
    missioni: list[MissioneRegno]
