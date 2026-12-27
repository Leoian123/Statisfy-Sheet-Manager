"""I pezzi, i progetti e il lavoro dell'artigiano (D643–D670)."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .offerte import OperaAlPosto
from .tempo import TipoPortatore

CosaMateriale = Literal["danno", "durabilita", "requisito", "statistica", "valore", "valore_percento", "effetto"]
CosaPezzo = Literal["danno", "durabilita", "statistica", "abilita", "requisito", "uso", "alleggerisce", "toglie", "smonta"]
VoceVersione = Literal["tempo", "materiali", "grado", "requisiti", "qualita"]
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
    ha: int = campo("quante copie comuni ne ha chi lavora")
    opere: list[OperaAlPosto] = campo("D683: le opere che può dare al suo posto, se le sceglie")


class RigaMateriale(Forma):
    cosa: CosaMateriale
    statistica_id: int | None
    abilita_id: int | None = campo("D724: quale effetto arriva a chi usa l'oggetto")
    nome: str = campo("la statistica o l'abilità; vuoto se non ne ha una")
    valore: float = campo("con il segno; di un effetto, il grado")
    con_materiale_id: int | None = campo("D724: solo se nello stesso pezzo c'è anche questo")
    con_nome: str | None
    abilita_minimo: int | None = campo("D724: solo se chi fa il pezzo ha almeno questo grado nella sua abilità")
    testo: str


class EffettoPassato(Forma):
    abilita_id: int
    nome: str
    grado: int


class RigheMateriale(Forma):
    oggetto_id: int
    righe: list[RigaMateriale]
    passa: list[EffettoPassato] = campo("D724: gli effetti venuti dai materiali di quest'opera, per chi la usa")


class EffettoPezzo(Forma):
    cosa: CosaPezzo
    statistica_id: int | None
    abilita_id: int | None
    status_id: int | None = campo("D716: quale status toglie dall'oggetto")
    valore: float | None = campo("vuoto = lo dice la potenza")
    nome: str
    rarita_id: int | None = campo("D697: di un'abilità, a quale rarità vale; vuota = pesa quanto chi la fa")
    rarita_nome: str | None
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
    difficolta: float | None = campo("vuota = la dice la forza delle promesse (D708)")
    difetto_id: int | None
    difetto_nome: str | None
    deriva_da_id: int | None
    deriva_da_nome: str | None
    maestria_id: int | None = campo("D696: la skill di chi sa fare questa promessa; vuota finché nessuno l'ha fatta")
    maestria_nome: str | None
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
    categoria_id: int | None = campo("D716: se rielabora, quali oggetti; vuota = qualunque")
    categoria_nome: str | None
    livello_richiesto: int | None
    quanti: int
    deriva_da_id: int | None
    deriva_da_nome: str | None
    versione: dict[VoceVersione, int] = campo("D671: di quanti passi si sposta dalla ricetta originale; vuota = non è una versione")
    origine_id: int | None = campo("la ricetta originale di cui è una versione")
    origine_nome: str | None
    pezzi: list[VoceBreve]
    requisiti: list[RequisitoProgetto]
    materiali: list[MaterialeLavoro]
    qualita_id: int | None = campo("la qualità di ciò che esce dalla ricetta; vuota = quella di base")
    qualita_nome: str | None
    opera_id: int | None = campo("l'opera che esce dalla ricetta; vuota = nasce la prima volta")
    opere: list[VoceBreve] = campo("quelle nate da questo progetto")
    mestiere_id: int | None = campo("l'abilità del primo pezzo: su questa si guarda il grado richiesto")
    mestiere_nome: str | None
    grado_richiesto: int | None
    grado_suggerito: int | None
    classe_id: int | None
    classe_nome: str | None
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
    stati: list[VoceBreve] = campo("D716: gli status che un pezzo può togliere")
    categorie: list[VoceBreve]
    rarita: list[VoceBreve]
    classi: list[VoceBreve]
    qualita: list[VoceBreve]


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
    bottone: bool = campo("fatto con la ricetta, senza passaggi")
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
    maestria: int = campo("D696: il grado di chi lavora in questa promessa: divide tempo e fatica")
    cominciato: bool
    punti: int
    sotto_zero: bool
    stop: int | None
    qualita: str | None = campo("quella che i punti raggiungono adesso; vuota = nessun passaggio ancora")
    pronto: bool = campo("chi lavora lo sa già fare e lo mette senza tirare; se è cominciato, lo ha messo così")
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


class MaterialePortato(MaterialeLavoro):
    quantita: float = campo("quanto ne finisce in ogni copia")
    righe: list[str]


class PromessaStimata(Forma):
    pezzo_id: int
    nome: str
    manca: bool = campo("non si sa ancora con quale abilità o statistica si fa: non è contata")
    forza: float | None = campo("a qualità di base; vuota se la promessa non ne ha una")
    massima: float | None = campo("tutta quella che chi lavora sa dare")
    rende: float | None = campo("quella che ne esce a qualità di base, con la maestria di chi lavora (D712)")
    tetto: float | None = campo("la forza oltre cui chi lavora non vuole andare; vuoto = nessun freno")
    si_abbassa: bool = campo("la sua forza viene da chi lavora")
    difficolta: float | None
    riesce: int | None = campo("quante volte su cento la porta alla qualità di base senza perderla")


class StimaLavoro(Forma):
    """D708, l'ambizione: dove si arriverebbe con quelle promesse, letta da chi lavora."""
    semplice: bool = campo("D716: raccoglie o aggiusta: conta solo se riesce, non che cosa ne esce")
    rarita_id: int | None
    rarita: str | None
    forza: float
    riesce: int | None = campo("quante volte su cento riescono tutte; vuota se di una non si sa come si fa")
    promesse: list[PromessaStimata]
    si_cambia: bool = campo("la forza di una promessa si può ancora abbassare")
    materiali: list[MaterialePortato] = campo("che cosa portano quelli che conosce")
    incognite: list[str] = campo("i materiali di cui non sa che cosa portano, che portino qualcosa o no")


class LuogoLavoro(Forma):
    id: int
    nome: str
    produce: list[int] = campo("D716: gli oggetti che ci si possono raccogliere, fra quelli che sa raccogliere")


class InflussoProposto(Forma):
    """D723: un influsso tirato alla fine del lavoro. Lo legge solo il Master."""
    passiva_id: int
    nome: str
    dona: str
    chi: str | None = campo("chi lavorava e ne aveva le condizioni")
    possibilita: float
    tiro: float
    vale: bool


class PropostaLavoro(Forma):
    pezzi: list[PezzoProposto]
    trovati: int | None = campo("D716: quanto si è raccolto; vuoto se il lavoro fa un oggetto")
    somma: float
    rarita_id: int | None
    costo: float | None
    materiali: list[MaterialePortato] = campo("D705: che cosa portano i materiali dei pezzi riusciti; solo quelli che portano qualcosa")
    influssi: list[InflussoProposto]


class PagaLavoro(Forma):
    scambio_id: int
    a: ChiLavora | None = campo("vuoto = qualcuno che non è nel gioco")
    quanto: float


class LavoroIntero(LavoroBreve):
    ripara: bool = campo("D716: toglie soltanto, l'oggetto resta lo stesso: nessuna opera nuova")
    raccoglie: bool = campo("D716: non entra niente, e ciò che esce lo si trova")
    smonta: bool = campo("D718: disfa l'oggetto: tornano dei materiali, e chi lavora ne impara la base")
    tornano: list[MaterialeLavoro] = campo("i materiali tornati smontando, o che tornerebbero adesso")
    versione: str | None = campo("D671: che cosa cambia dalla ricetta originale")
    qualita_versione: str | None = campo("se è una versione da trovare, la qualità a cui ogni pezzo deve arrivare")
    rotta: bool = campo("D716: la copia che si rielabora è rotta, e ogni pezzo si tira")
    progetto_id: int
    descrizione: str
    istanza_id: int | None
    luogo: VoceBreve | None = campo("D704: dove si lavora")
    base: str | None
    stima: StimaLavoro | None = campo("D708: dove si arriverebbe; vuota se il lavoro non è più al banco")
    quanti: int
    giornata: GiornataLavoro | None
    materiali: list[MaterialeLavoro]
    pezzi: list[PezzoAlBanco]
    opera_id: int | None
    opera_nome: str | None
    proposta: PropostaLavoro | None = campo("solo al Master")
    difetti_di_prima: list[VoceBreve]
    pagato: float | None = campo("a chi l'ha aperto e al Master: quanto è andato a chi ha aiutato")
    pagamenti: list[PagaLavoro]
    aiutanti: list[ChiLavora] | None = campo("D720: chi si può pagare; vuoto se chi guarda non paga qui, o se il lavoro è chiuso")
    costo: float | None = campo("solo al Master; vuoto anche se di un materiale non si sa il costo")


class LavoroEsito(Forma):
    lavoro: LavoroIntero
    note: list[str]
    passaggi: list[int] = forse("i passaggi appena fatti")
    perche: Literal["uno", "stop", "avviso", "perso", "rotto", "stanco", "troppi"] = forse("perché ci si è fermati")


class SaFareComune(Forma):
    conoscenza_id: int
    id: int
    nome: str
    descrizione: str
    da: str | None = campo("chi gliel'ha insegnato")
    dal_lavoro_id: int | None


class ProgettoSaputo(SaFareComune):
    come: Literal["preset", "ricetta"]
    base: str | None
    base_id: int | None
    rielabora: bool
    categoria_id: int | None = campo("D716: se rielabora, quali oggetti; vuota = qualunque")
    categoria: str | None
    copie: list[int] = campo("D716: se rielabora, le sue copie su cui si può usare")
    raccoglie: bool = campo("D716: non ci entra niente: si trova, dove c'è")
    smonta: bool = campo("D718: disfa l'oggetto")
    versione: str | None = campo("D671: che cosa cambia dalla ricetta originale; vuota = non è una versione")
    stima: StimaLavoro
    quanti: int
    pezzi: list[str]
    materiali: list[MaterialeDaAvere] = campo("quelli della base e di ogni pezzo, insieme")
    manca: str | None = campo("perché non lo può ancora usare; vuoto = può")
    senza_bottone: str | None = campo("perché con la ricetta deve lavorare a mano; vuoto = può usarla")
    secondi: int | None = campo("quanto dura con la ricetta, notti comprese; vuoto = non ha la ricetta")


class PezzoSaputo(SaFareComune):
    abilita: str
    effetti: list[str]
    risolto: str | None = campo("la rarità a cui puntava l'opera in cui l'ha fatto con le sue mani")
    pronto: bool
    maestria: int = campo("D696: il grado in questa promessa")
    istanza_id: int | None = campo("la sua maestria fra le abilità; vuota = non l'ha ancora")
    opere: int = campo("quanti lavori conclusi l'hanno fatta")


class MaterialeSaputo(Forma):
    conoscenza_id: int
    id: int
    nome: str
    da: str | None
    dal_lavoro_id: int | None
    righe: list[str]


class BaseSaputa(Forma):
    """D665: la base di un oggetto smontato, da cui far partire un progetto."""
    conoscenza_id: int
    id: int
    nome: str
    rarita: str | None
    numeri: list[str]
    manca: str | None = campo("perché non la può ancora usare; vuoto = può")


class SceltaVersione(Forma):
    voce: VoceVersione
    nome: str
    passi: int = campo("di quanto si è già spostata dalla ricetta originale: in più = meglio")
    migliora: str | None = campo("che cosa cambia migliorandola; vuoto = non si può")
    non_migliora: str | None
    peggiora: str | None = campo("che cosa cambia peggiorandola; vuoto = non si può")
    non_peggiora: str | None


class SezVersioni(Forma):
    voci: list[SceltaVersione]


class SaFare(Forma):
    basi: list[BaseSaputa] = campo("D718: quelle imparate smontando, di ogni oggetto la più pregevole")
    progetti: list[ProgettoSaputo]
    pezzi: list[PezzoSaputo]
    materiali: list[MaterialeSaputo] = campo("D705: quelli con cui è riuscito, e che cosa portano")
    luoghi: list[LuogoLavoro] = campo("D704: dove può dire di lavorare")


class PezzoNoto(VoceBreve):
    effetti: list[str]


class ProgettoNoto(VoceBreve):
    oggetto_id: int | None
    categoria_id: int | None
    livello_richiesto: int | None
    quanti: int
    pezzi: list[VoceBreve]
    requisiti: list[RequisitoProgetto]
    materiali: list[MaterialeLavoro]


class ScelteProposta(Forma):
    """D645: ciò che un giocatore può indicare in una proposta, preso da ciò che il suo personaggio conosce o ha con sé."""
    abilita: list[VoceBreve]
    statistiche: list[VoceBreve]
    oggetti: list[VoceBreve]
    stati: list[VoceBreve] = campo("D716: l'usura e la rottura, e ciò che tolgono i pezzi che conosce")
    categorie: list[VoceBreve]
    pezzi: list[PezzoNoto]
    progetti: list[ProgettoNoto]
    ricette: list[int] = campo("D644: i progetti di cui può chiedere la ricetta adesso")


class ContestoLavoro(Forma):
    righe: list[tuple[str, str]]
    avviso: str = campo("perché così com'è non si può accettare; vuoto = si può")
