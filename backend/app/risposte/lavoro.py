"""I pezzi, i progetti e il lavoro dell'artigiano (D643–D670)."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .tempo import TipoPortatore

CosaPezzo = Literal["danno", "durabilita", "statistica", "abilita", "requisito"]
LegameAbilita = Literal["gemelle", "compatibili", "diverse"]
StatoLavoro = Literal["in_corso", "da_confermare", "concluso", "perso", "annullato"]


class VoceBreve(Forma):
    id: int
    nome: str


class MaterialeLavoro(Forma):
    oggetto_id: int
    nome: str
    quantita: int


class MaterialeDaAvere(MaterialeLavoro):
    ha: int = campo("quante copie ne ha chi lavora")


class EffettoPezzo(Forma):
    cosa: CosaPezzo
    statistica_id: int | None
    abilita_id: int | None
    valore: float | None = campo("vuoto = lo dice la potenza")
    nome: str
    testo: str


class PezzoDef(Forma):
    id: int
    nome: str
    descrizione: str
    abilita_id: int
    abilita_nome: str
    statistica_id: int
    statistica_nome: str
    ausiliarie: list[VoceBreve]
    difficolta: float | None = campo("vuota = la dice l'ambizione del progetto")
    difetto_id: int | None
    difetto_nome: str | None
    deriva_da_id: int | None
    deriva_da_nome: str | None
    effetti: list[EffettoPezzo]
    materiali: list[MaterialeLavoro]
    usato: bool = campo("è servito a un lavoro: non cambia più")
    archiviato: bool


class RequisitoProgetto(Forma):
    statistica_id: int
    nome: str
    valore: float


class ProgettoDef(Forma):
    id: int
    nome: str
    descrizione: str
    oggetto_id: int | None = campo("l'oggetto di base; vuoto = rielabora una copia")
    oggetto_nome: str | None
    rarita_id: int
    rarita_nome: str
    livello_richiesto: int | None
    quanti: int
    deriva_da_id: int | None
    deriva_da_nome: str | None
    pezzi: list[VoceBreve]
    requisiti: list[RequisitoProgetto]
    materiali: list[MaterialeLavoro]
    usato: bool
    archiviato: bool


class CompatibilitaAbilita(Forma):
    abilita_id: int
    abilita_nome: str
    altra_id: int
    altra_nome: str
    legame: LegameAbilita


class ScelteLavoro(Forma):
    abilita: list[VoceBreve]
    passive: list[VoceBreve]
    statistiche: list[VoceBreve]
    oggetti: list[VoceBreve]
    rarita: list[VoceBreve]


class SezPezzi(Forma):
    id: int = forse("ciò che si è appena scritto")
    pezzi: list[PezzoDef]
    progetti: list[ProgettoDef]
    compatibilita: list[CompatibilitaAbilita]
    scelte: ScelteLavoro


class ChiLavora(Forma):
    tipo: TipoPortatore
    id: int
    nome: str


class LavoroBreve(Forma):
    id: int
    stato: StatoLavoro
    nome: str
    chi: ChiLavora
    rielabora: bool
    inizio_ora: int | None
    fine_ora: int | None


class ProgettoBreve(Forma):
    id: int
    nome: str
    rielabora: bool


class SezLavori(Forma):
    lavori: list[LavoroBreve]
    progetti: list[ProgettoBreve] = campo("quelli che il Master può aprire; al giocatore non arrivano")


class GiornataLavoro(Forma):
    fatica: float
    regge: float
    malus: float = campo("quanto toglie al tiro ogni punto di fatica oltre ciò che si regge")


class ProvaPassaggio(Forma):
    difficolta: float
    da: float
    a: float
    riesce: int = campo("quante volte su cento il passaggio riesce, da riposati")
    fatica: float
    secondi: int
    stanco: bool = campo("il prossimo passaggio va oltre ciò che si regge oggi")
    malus: float
    riesce_insistendo: int


class PassaggioFatto(Forma):
    id: int
    tentativo: int
    risultato: float
    difficolta: float
    malus: float
    punti: int
    critico: bool
    secondi: int


class PezzoAlBanco(Forma):
    pezzo_id: int
    nome: str
    descrizione: str
    abilita: str
    statistica: str
    ausiliarie: list[str]
    effetti: list[str]
    materiali: list[MaterialeDaAvere]
    chi: ChiLavora
    persi: int
    cominciato: bool
    punti: int
    sotto_zero: bool
    stop: int | None
    qualita: str | None = campo("quella che i punti raggiungono adesso; vuota = nessun passaggio ancora")
    prova: ProvaPassaggio | None
    passaggi: list[PassaggioFatto]


class PezzoProposto(Forma):
    pezzo_id: int
    nome: str
    riuscito: bool
    rotto: bool = campo("sotto il gradino più basso: il pezzo si rompe, e con lui l'oggetto che si rielabora")
    qualita_id: int | None
    potenza: float | None
    difetto: bool
    difetto_id: int | None


class PropostaLavoro(Forma):
    pezzi: list[PezzoProposto]
    somma: float
    limite: float
    rarita_id: int | None
    costo: float | None


class LavoroIntero(LavoroBreve):
    progetto_id: int
    descrizione: str
    istanza_id: int | None
    base: str | None
    ambizione_id: int
    ambizione: str
    limite: float
    quanti: int
    giornata: GiornataLavoro | None
    materiali: list[MaterialeLavoro]
    pezzi: list[PezzoAlBanco]
    opera_id: int | None
    opera_nome: str | None
    proposta: PropostaLavoro | None = campo("solo al Master")
    difetti_di_prima: list[VoceBreve]
    pagato: float | None = campo("solo al Master")
    costo: float | None = campo("solo al Master; vuoto anche se di un materiale non si sa il costo")


class LavoroEsito(Forma):
    lavoro: LavoroIntero
    note: list[str]
    passaggi: list[int] = forse("i passaggi appena fatti")
    perche: Literal["uno", "stop", "avviso", "perso", "rotto", "stanco", "troppi"] = forse("perché ci si è fermati")
