"""La sezione Economia (D609, D610, D620–D623): il registro degli scambi, l'annullamento, la ricchezza, la merce."""
from __future__ import annotations

from typing import Literal

from ..models import _CAUSE_MOVIMENTO
from .base import Forma, campo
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
