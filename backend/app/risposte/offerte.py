"""L'offerta fra due parti (D500)."""
from __future__ import annotations

from typing import Literal

from ..models import _PASSI_PREZZO
from .base import Forma, campo, forse
from .comuni import Breve, TipoPortatore


class OffertaDa(Forma):
    tipo: TipoPortatore
    id: int
    nome: str


class OffertaA(Forma):
    tipo: TipoPortatore
    id: int
    nome: str


type Lato = Literal["dai", "chiedi"]


class OperaAlPosto(Forma):
    """D683: un'opera che chi dà può scegliere al posto dell'oggetto chiesto, da cui è nata."""
    istanza_id: int
    oggetto_id: int
    nome: str
    qualita: str | None = campo("il nome della sua qualità; vuoto = senza promesse")
    quantita: int
    indossata: bool
    valore: float | None


class DataAlPosto(Forma):
    oggetto_id: int
    nome: str
    qualita: str | None
    quantita: int


class VoceOfferta(Forma):
    id: int = forse()
    lato: Lato
    oggetto_id: int
    nome: str = forse()
    quantita: int
    dal_catalogo: bool = forse()
    valore: float | None = forse()
    qualita: str | None = forse("il nome della qualità, se è un'opera")
    opere: list[OperaAlPosto] = forse("D683: solo per chi decide se accettare: le opere che può dare al posto di ciò che "
                                      "gli è chiesto")
    comuni: int | None = forse("quante copie comuni ha chi accetta; vuoto = chi legge non decide per lui")
    date_al_posto: list[DataAlPosto] = forse("a offerta accettata: le opere passate al posto di ciò che era chiesto")


class OffertaMissioneBreve(Forma):
    id: int
    titolo: str


type StatoOfferta = Literal["aperta", "accettata", "rifiutata", "ritirata"]


class OffertaPuoi(Forma):
    decidere: bool
    ritirare: bool


class DonoOfferta(Forma):
    """D554: una voce del catalogo che l'offerta dà, oltre agli oggetti (razza, titolo, talento, status…)."""
    id: int
    voce_id: int
    nome: str
    tipo: str
    tipo_nome: str
    durata_s: int | None
    sapere: bool = campo("D724: non il materiale, ma ciò che chi offre ne sa")


class RitoccoOfferta(Forma):
    tipo: str
    valore: float
    motivo: str


class Offerta(Forma):
    id: int
    da: OffertaDa
    a: OffertaA
    voci: list[VoceOfferta]
    doni: list[DonoOfferta]
    rimandata_at: str | None = forse("D554: quando il destinatario l'ha rimandata (resta aperta); vuoto = mai")
    al_prezzo: bool = forse("D619: il conguaglio lo calcola il programma, e accettare è eseguire lo scambio")
    luogo: Breve | None = forse("D605: il luogo scritto dal Master; vuoto = quello della controparte")
    ritocco: RitoccoOfferta | None = forse("D605: il ritocco del Master al valore di mercato")
    prezzo_visto: float | None = forse("D619: il conguaglio visto da chi offre (più di zero = paga lui)")
    resto_mancante_accettato: bool = forse("D616: chi offre, se paga lui, accetta che il resto non torni tutto")
    missione: OffertaMissioneBreve | None
    nota: str
    stato: StatoOfferta
    creata_at: str
    decisa_at: str | None
    partecipazione_id: int | None
    puoi: OffertaPuoi = campo("ciò che chi legge può fare adesso: accettare o rifiutare (per il destinatario), "
                              "ritirare (per chi offre)")


class DestinatariOffertaValute(Forma):
    id: int
    nome: str
    valore: float | None


class DestinatariOfferta(Forma):
    pg: list[Breve]
    npc: list[Breve]
    valute: list[DestinatariOffertaValute]


# ---------------------------------------------------------------- lo scambio (D619)

type PassoPrezzo = Literal[*_PASSI_PREZZO]  # l'elenco chiuso sta in app/models.py


class RigaPrezzo(Forma):
    """Una riga del prezzo (D605): a quale passo appartiene, di quale oggetto parla (vuoto = di tutto lo scambio),
    che cosa dice e il totale dopo di lei, se lo dice."""
    passo: PassoPrezzo
    passo_nome: str
    oggetto_id: int | None
    testo: str
    effetto: str
    totale: float | None


class VoceScambio(Forma):
    lato: Lato
    oggetto_id: int
    nome: str
    qualita: str | None = campo("il nome della qualità, se è un'opera (D683)")
    quantita: int
    dal_catalogo: bool
    moneta: bool = campo("è una moneta: vale il cambio del regno del luogo, altrimenti la sua definizione (D605)")
    pagamento: bool = campo("è una moneta con cui chi agisce paga (D615): non ha scarto; le altre monete sono merce")
    valore_di_mercato: float | None
    prezzo: float | None = campo("di una copia, con lo scarto")
    totale: float | None


class ScartoScambio(Forma):
    """D606: lo scarto fra le due parti, in punti percentuali."""
    valore: float
    margine: float
    margine_di_base: bool = campo("la controparte non ha il Commercio")
    bravura: float | None = campo("vuoto = chi agisce non ha il Commercio")
    minimo: float
    al_minimo: bool


class MonetaScambio(Forma):
    oggetto_id: int
    nome: str
    quantita: int


class PagamentoScambio(Forma):
    dovuto: float | None = campo("il conguaglio arrotondato alla moneta più piccola")
    unita: float | None
    monete: list[MonetaScambio]
    proposta: bool = campo("le monete le ha proposte il programma")
    resto: list[MonetaScambio]
    resto_dovuto: float
    resto_mancante: float
    serve_conferma: bool = campo("D615, D616: il resto non torna tutto, lo conferma chi decide per chi paga")


class AnteprimaScambio(Forma):
    """D619: che cosa succederebbe eseguendo lo scambio. Non è stato scritto nulla."""
    agisce: OffertaDa
    controparte: OffertaA
    luogo: Breve | None = campo("vuoto = non c'è, o il PG di chi legge non lo conosce (D640)")
    luogo_scritto: bool = campo("il luogo lo ha scritto il Master; altrimenti è quello della controparte")
    scarto: ScartoScambio | None = campo("vuoto = il PG di chi legge non conosce il Commercio dell'altro (D640)")
    voci: list[VoceScambio]
    righe: list[RigaPrezzo]
    prezzo: float | None = campo("il conguaglio prima dell'arrotondamento: più di zero = paga chi agisce; vuoto = "
                                 "non c'è un prezzo stimato")
    paga: OffertaDa | None
    incassa: OffertaDa | None
    pagamento: PagamentoScambio | None
    impedisce: list[str]
    senza_prezzo: bool
    prezzo_visto: float | None
    cambiato: bool = campo("il prezzo si scosta da quello visto oltre la tolleranza")
    si_puo: bool
