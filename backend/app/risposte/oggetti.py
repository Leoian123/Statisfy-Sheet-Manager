"""Il catalogo degli oggetti e le copie dei portatori."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .comuni import SlotKey
from .scheda import Character, IstanzaOggetto, OperaDi, SlotDef, UsoOggetto
from .tempo import TipoPortatore
from .titoli import Concedibili, Concessione, StatisticaFonte, StatisticaScelta, ValeSe


class CategoriaOggetto(Forma):
    id: int
    nome: str
    descrizione: str
    alias: list[str]
    genitori: list[int] = campo("gli id delle categorie sotto cui sta (D160: anche più d'una); vuoto = macro "
                                "categoria")
    figli: int = campo("quante sotto categorie ha; quante definizioni la indicano direttamente")
    oggetti: int
    archiviata: bool


class RequisitoOggetto(Forma):
    statistica_id: int
    codice: str
    valore: float


class QualitaDef(Forma):
    """Un gradino della scala delle qualità (D647, D648)."""
    id: int
    nome: str
    descrizione: str
    ordine: int
    punti_minimi: float | None = campo("da quanti punti di un lavoro si raggiunge, anche sotto zero; vuoto = senza un minimo")
    moltiplicatore: float = campo("quanto conta sulla potenza di una promessa")
    archiviata: bool


class SezQualita(Forma):
    id: int = forse()
    qualita: list[QualitaDef] = campo("dalla peggiore alla migliore")


class DefinizioneOggettoEffettivi(Forma):
    valore: float | None
    arma: list[int] | None


class DefinizioneOggetto(Forma):
    id: int
    nome: str
    descrizione: str
    alias: list[str]
    categorie: list[int]
    stato: str = forse("«abbozzo» (nato al volo, D6), «definita» o «archiviata»")
    slot: list[list[SlotKey]] = campo("le alternative: ciascuna l'insieme di slot che l'oggetto occupa tutti "
                                      "insieme (vuoto = non si indossa)")
    requisiti: list[RequisitoOggetto]
    livello_richiesto: int | None
    valore: float | None = campo("in corone: contratto, il programma non lo legge (D161)")
    peso: float | None
    durabilita_max: int | None
    impilabile: bool
    slot_incantesimi: int | None = forse("D404: quanti incantesimi si scrivono in ogni copia (un grimorio); null = "
                                         "nessuno")
    rarita: str | None = forse("D447: la rarità (chiave di una rarità del catalogo); null = non detta")
    rarita_id: int | None = forse()
    rarita_nome: str | None = forse()
    danno_base: int | None = forse("D456: il danno base dell'arma scritto; null = dalla rarità")
    effettivi: DefinizioneOggettoEffettivi = forse("D456, D457: ciò che vale davvero (scritto, o dalla rarità) e i "
                                                   "campi che vengono dalla rarità")
    dalla_regola: list[Literal["valore", "arma"]] = forse()
    copie: int = campo("quante istanze ne esistono")
    archiviata: bool
    concessioni: list[Concessione] = forse("pacchetto B: ciò che concede e le statistiche che dà, ognuna con "
                                           "«quando vale» (D164); l'uso (D166)")
    statistiche: list[StatisticaFonte] = forse()
    uso: UsoOggetto | None = forse()
    opera: OperaDi | None = forse("D682: da dove viene e com'è riuscita, se è un'opera; vuoto = è del catalogo")


class SezOpere(Forma):
    """Le opere (D682): oggetti creati da qualcuno, fuori dall'elenco del catalogo."""
    id: int = forse()
    opere: list[DefinizioneOggetto]
    qualita: list[QualitaDef]
    note: list[str] = forse()


class OggettiIstanzeRielaboraEsito(Forma):
    id: int = campo("la copia rielaborata")
    oggetto_id: int = campo("l'opera che è diventata")
    a: IstanzeDi
    note: list[str]


class OggettiStatusEsito(Forma):
    id: int = campo("la copia che ha (o aveva) lo status: di una pila, quella che se n'è staccata")
    a: IstanzeDi
    note: list[str]


class SezOggettiStatistiche(Forma):
    id: int
    codice: str
    nome: str


class SezOggettiUsi(Forma):
    id: int
    nome: str
    tipo: str = forse()
    archiviata: bool


class SezOggetti(Forma):
    id: int = forse()
    categorie: list[CategoriaOggetto]
    oggetti: list[DefinizioneOggetto]
    slot: list[SlotDef]
    statistiche: list[SezOggettiStatistiche]
    concedibili: Concedibili = forse("pacchetto B: da dove l'editor sceglie ciò che l'oggetto concede, le "
                                     "statistiche, l'abilità attiva dell'uso, gli stati («indossato» per primo: "
                                     "quello proposto)")
    statistiche_catalogo: list[StatisticaScelta] = forse()
    usi: list[SezOggettiUsi] = forse()
    stati: list[ValeSe] = forse()
    stati_concessione: list[ValeSe] = forse("quando può valere una concessione: anche «mentre lo si studia» (D703)")
    vincolata_proposta: bool = forse("D172: come nasce una concessione nuova di abilità o status di un oggetto "
                                     "(vincolata)")
    note: list[str] = forse()


class EsitoUso(Forma):
    character: Character
    eventi: list[str]
    passi: list[str]
    tiri: dict[str, int]
    consumata: bool
    note: list[str]
    tiri_a_mano: list[str]


class AnteprimaUsoRichieste(Forma):
    key: str
    tipo: str
    label: str
    min: int
    max: int
    soglia: int | None


class AnteprimaUso(Forma):
    stima: dict[str, dict[str, tuple[int, int]]]
    passi: list[str]
    colpire: float | None
    richieste: list[AnteprimaUsoRichieste]
    costo: str
    costo_valore: int


class IstanzeDi(Forma):
    tipo: TipoPortatore
    id: int
    istanze: list[IstanzaOggetto]
