"""La sezione Economia (D609, D610, D620–D623): il registro degli scambi, l'annullamento, la ricchezza, la merce."""
from __future__ import annotations

from typing import Literal

from .. import inneschi, scadenze
from ..models import _CAUSE_MOVIMENTO
from .base import Forma, campo
from .calendari import DataCalendario
from .comuni import Breve
from .offerte import Lato, OffertaDa, RigaPrezzo

type CausaMovimento = Literal[*_CAUSE_MOVIMENTO]  # l'elenco chiuso sta in app/models.py


class MovimentoRegistro(Forma):
    """Una riga del registro (D609): quante copie di che cosa, da chi a chi (vuoto = il mondo, D605), per quale
    causa e a quale valore."""
    id: int
    oggetto_id: int
    nome: str
    quantita: int
    da: OffertaDa | None
    a: OffertaDa | None
    valore: float | None = campo("di una copia in quel momento, nella moneta di conto; vuoto = non definito (D6)")
    causa: CausaMovimento
    causa_nome: str
    scambio_id: int | None
    ora_gioco: int | None
    at: str


class VoceContraria(Forma):
    lato: Lato
    oggetto_id: int
    nome: str
    quantita: int


class ScambioContrario(Forma):
    """D609: lo scambio contrario a uno che non si annulla più, da proporre al prezzo di oggi."""
    da: OffertaDa
    a: OffertaDa
    luogo_id: int | None
    voci: list[VoceContraria]


class AnnullaScambio(Forma):
    si_puo: bool = campo("chi legge lo può annullare adesso")
    motivo: str | None = campo("perché non si può")
    contrario: ScambioContrario | None = campo("quando non è più l'ultimo: lo scambio contrario da proporre")


class ScambioRegistro(Forma):
    """Uno scambio avvenuto (D609): l'insieme dei movimenti di un gesto, con il luogo e le righe del prezzo."""
    id: int
    at: str
    ora_gioco: int | None
    offerta_id: int | None
    innesco_id: int | None = campo("D612: la scadenza da cui viene il pagamento; che cos'era lo dice la riga del prezzo")
    agisce: OffertaDa | None
    controparte: OffertaDa | None
    luogo: Breve | None
    causa: CausaMovimento
    causa_nome: str
    prezzo: float | None = campo("il conguaglio prima dell'arrotondamento: più di zero = ha pagato chi agisce; vuoto "
                                 "= il prezzo lo hanno scritto le parti, o è un annullamento")
    scarto: float | None
    valore: float | None = campo("il valore di tutto ciò che si è mosso; vuoto = nulla aveva un valore")
    senza_valore: int = campo("quante copie mosse non avevano un valore, e non contano (D6)")
    movimenti: list[MovimentoRegistro]
    righe: list[RigaPrezzo]
    annulla_scambio_id: int | None = campo("D623: lo scambio che questo annulla")
    annullato_da: int | None = campo("lo scambio che lo ha annullato")
    annulla: AnnullaScambio


class Registro(Forma):
    scambi: list[ScambioRegistro]
    movimenti: list[MovimentoRegistro] = campo("i movimenti fuori da uno scambio: dati a mano, bottino, consumo")


class AnnullamentoEsito(Forma):
    scambio: ScambioRegistro = campo("l'annullamento, che è uno scambio")
    note: list[str]


class Ricchezza(Forma):
    """D610: il valore di ciò che un portatore ha. Vuoto = non definito, mai zero (D6)."""
    totale: float | None
    valute: float | None = campo("delle sole monete")
    senza_valore: int = campo("quante copie non hanno un valore, e non contano")
    valute_senza_valore: int
    moneta: Breve | None = campo("la moneta di conto")


class MerceVoce(Forma):
    oggetto_id: int
    nome: str
    qualita: str | None = campo("il nome della qualità, se è un'opera")
    quantita: int
    moneta: bool


class LuogoScambio(Forma):
    id: int
    nome: str
    regno: str | None


class Merce(Forma):
    """Ciò che una parte può dare in uno scambio (D622: di un PNG il giocatore vede la borsa, non ciò che indossa)."""
    voci: list[MerceVoce]
    ricchezza: Ricchezza | None = campo("solo per chi decide per quella parte")


# ---------------------------------------------------------------- le scadenze (D612, D624–D627)

type TipoParteScadenza = Literal[*inneschi.PARTI, "mondo"]
type StatoScadenza = Literal[*scadenze.STATI]


class ParteScadenza(Forma):
    """Chi paga o chi incassa: un portatore, un luogo (la sua cassa, con il tesoriere di adesso; vuoto = il luogo non
    ha una cassa) o il mondo (senza id)."""
    tipo: TipoParteScadenza
    id: int | None
    nome: str
    tesoriere: OffertaDa | None


class Arretrato(Forma):
    """Un pagamento non avvenuto: la richiesta aperta che il Master decide (D624)."""
    richiesta_id: int
    importo: float
    motivo: str
    at: str


class ScadenzaCalendario(Forma):
    secondi: int
    testo: str
    date: list[DataCalendario]


class Scadenza(Forma):
    """Un pagamento che scatta sull'orologio (D612): paga, debito, tributo, affitto sono questo, con dati diversi."""
    id: int
    testo: str
    da: ParteScadenza
    a: ParteScadenza
    oggetto: Breve | None = campo("che cosa passa; vuoto = monete, per un importo nella moneta di conto")
    moneta: Breve | None = campo("la moneta di conto")
    quantita: float = campo("quanto per volta")
    residuo: float | None = campo("D625: quanto resta da pagare in tutto; vuoto = senza fine")
    ogni_s: int | None
    prossima_ora: int
    calendario: ScadenzaCalendario
    ora_gioco: int = campo("l'adesso di questa scadenza: il presente del PG che paga, o l'ora del mondo (D617)")
    secondi_rimasti: int | None
    attivo: bool
    stato: StatoScadenza
    stato_nome: str
    scattato: int = campo("quante volte è scattata e aspetta che il Master la registri")
    dovuto: float | None = campo("quanto si deve per gli scatti che aspettano")
    avviso: str | None
    arretrati: list[Arretrato]
    arretrato: float
    pagato: float | None = campo("quanto è già passato in monete; vuoto se si paga in oggetti")


class Scadenze(Forma):
    ora_gioco: int
    scadenze: list[Scadenza]


class PagamentoEsito(Forma):
    """Che cosa è successo registrando una scadenza scattata."""
    per_volta: float
    scatti: int
    totale: float = campo("quanto si doveva")
    pagato: float
    manca: float = campo("ciò che non è passato: è nella richiesta")
    motivo: str | None
    scambio_id: int | None
    richiesta_id: int | None


class ScadenzaRegistrata(Forma):
    scadenza: Scadenza
    scatti: int
    pagamento: PagamentoEsito


# ---------------------------------------------------------------- il guadagno (D610)

class QuotaGuadagno(Forma):
    chiave: str
    nome: str
    valore: float


class VoceGuadagnoLetta(Forma):
    """Quanto vale una voce del guadagno per un portatore, adesso, e di che cosa è fatta."""
    id: int
    nome: str
    descrizione: str
    formula_testo: str
    periodo_s: int | None = campo("quanto indietro guarda; vuoto = da sempre")
    abbozzo: bool
    valore: float | None = campo("vuoto = la voce non ha una formula (D6)")
    grandezze: list[QuotaGuadagno] = campo("ciò che la formula legge, nel periodo")
    fuori: int = campo("le copie vendute nel periodo che non contano: senza un valore di mercato o un costo definito")


class CosaMossa(Forma):
    oggetto_id: int
    nome: str
    quantita: int
    ricevuto: bool


class FattoGuadagno(Forma):
    """Uno scambio, o un movimento fuori da uno scambio, com'è contato per chi si legge."""
    scambio_id: int | None = campo("vuoto = un movimento fuori da uno scambio: un dono del Master, un bottino")
    ora_gioco: int | None
    causa_nome: str
    controparte: OffertaDa | None = campo("vuoto = il mondo, o chi non c'è più")
    cose: list[CosaMossa]
    grandezze: list[QuotaGuadagno]
    voci: list[int] = campo("le voci a cui conta, per id")
    fuori: int


class CostoDiCioCheHa(Forma):
    oggetto_id: int
    nome: str
    copie: int = campo("dal costo noto")
    medio: float | None = campo("quanto è costata in media una copia")
    ignote: int = campo("copie il cui costo non è definito (D6)")


class PuntoGuadagno(Forma):
    """La forza che una voce del guadagno dà adesso per un'abilità passiva, e quanto manca al prossimo punto (D634)."""
    abilita: str
    status: str | None = campo("lo status che l'effetto applica; vuoto = l'effetto fa altro")
    voce: Breve
    valore: float = campo("quanto vale la voce adesso")
    ogni: float
    forza: float = campo("la forza che la formula dà adesso; lo status addosso la prende al prossimo scambio (D633)")
    prossimo: float | None = campo("a quanto deve arrivare la voce per il punto dopo; vuoto = è al tetto")


class Guadagno(Forma):
    """D610: il guadagno di un portatore, riletto dal registro."""
    adesso: int = campo("il presente di chi si legge, da cui si contano i periodi")
    voci: list[VoceGuadagnoLetta]
    fatti: list[FattoGuadagno] = campo("dal più recente")
    altri: int = campo("quanti fatti più vecchi non sono nell'elenco; i valori li contano lo stesso")
    costi: list[CostoDiCioCheHa]
