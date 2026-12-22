"""Gli inneschi (D358)."""
from __future__ import annotations

from typing import Literal

from .. import inneschi
from .base import Forma, campo, forse
from .calendari import DataCalendario
from .comuni import Breve, EntitaRegno
from .reputazione import BersaglioNome, RigaReputazione
from .titoli import Concessione

# I tipi di azione di oggi; il server ne può avere altri (`azioni` nell'elenco).
type AzioneInnesco = str

# «mondo»: nessun proprietario, un evento del mondo (D383; senza id)
type TipoProprietario = Literal[*inneschi.PROPRIETARI]


class Proprietario(Forma):
    tipo: TipoProprietario
    id: int | None


class InnescoProprietario(Proprietario):
    nome: str


class InnescoMissione(Forma):
    id: int
    titolo: str


class Dovuto(Forma):
    misura_id: int
    misura: str
    per_volta: float
    scatti: int
    totale: float
    dominio_del_vassallo: float | None
    percentuale: float | None
    quantita: float | None
    vassallo: EntitaRegno
    signore: EntitaRegno


class ParteInnesco(Forma):
    tipo: Literal[*inneschi.PARTI]
    id: int
    nome: str


class PagamentoInnesco(Forma):
    per_volta: float
    scatti: int
    totale: float
    pagato: float
    manca: float
    motivo: str | None
    scambio_id: int | None
    richiesta_id: int | None


class InnescoCalendario(Forma):
    secondi: int
    testo: str
    date: list[DataCalendario]


class Innesco(Forma):
    id: int
    azione: AzioneInnesco
    proprietario: InnescoProprietario
    regno_id: int | None
    vassallaggio_id: int | None
    pg: Breve | None
    testo: str
    prossima_ora: int
    ogni_s: int | None
    attivo: bool
    scattato: int = campo("quante volte è scattato e aspetta il Master (0 se fermo, o di un'organizzazione "
                          "archiviata)")
    secondi_rimasti: int | None
    missione: InnescoMissione | None
    bersaglio: BersaglioNome | None = campo("i dati dell'azione: vuoti quando l'azione non li usa")
    delta: int | None
    misura: Breve | None
    percentuale: float | None
    quantita: float | None
    dovuto: Dovuto | None
    durata_s: int | None = campo("D383: quanto dura (un evento); lo sanno tutti; scattato è un avviso per il Master")
    pubblico: bool
    avvisa: bool
    concessioni: list[Concessione] = forse("D385, solo un evento: ciò che concede mentre dura (sempre vincolato) e "
                                           "se dura adesso")
    dura: bool = forse()
    calendario: InnescoCalendario
    da: ParteInnesco | None = campo("D612, un pagamento: chi paga e chi incassa (vuoto = il mondo), che cosa passa "
                                    "(vuoto = monete) e quanto resta in tutto")
    a: ParteInnesco | None
    oggetto: Breve | None
    residuo: float | None


class AvvisoInnescoCalendario(Forma):
    secondi: int
    testo: str
    date: list[DataCalendario]


class AvvisoInnesco(Innesco):
    """Un innesco scattato, con il testo dell'avviso."""
    avviso: str
    calendario: AvvisoInnescoCalendario


class EsitoRegistra(Forma):
    innesco: Innesco
    scatti: int
    dovuto: Dovuto | None = forse("l'esito dell'azione: il dovuto di un contratto, la riga di reputazione cambiata")
    riga: RigaReputazione = forse()
    contato: int = forse()
    pagamento: PagamentoInnesco = forse()
