"""I regni, per il Master."""
from __future__ import annotations

from typing import Any, Literal

from .base import Forma, campo, forse
from .calendari import DataCalendario
from .comuni import TipoPortatore, Breve, EntitaRegno
from .inneschi import Dovuto, Innesco
from .partenza import AccessoRegno
from .scheda import CartaRegno


class RegnoCulti(Forma):
    dio_id: int
    nome: str
    quota: int


class RegnoPopoli(Forma):
    razza_id: int
    nome: str
    quota: int


class RegnoMercato(Forma):
    id: int
    verso: Literal["produce", "cerca"]
    oggetto_id: int | None
    categoria_id: int | None
    nome: str
    nota: str


class RegnoCambi(Forma):
    id: int
    moneta_id: int
    moneta: str
    in_moneta_id: int
    in_moneta: str
    tasso: float


class RelazioneRegno(Breve):
    archiviato: bool


class RelazioneAltro(Breve):
    archiviato: bool


class Relazione(Forma):
    id: int
    regno: RelazioneRegno | None
    altro: RelazioneAltro | None
    tipo: Breve | None
    dall_ora: int
    all_ora: int | None
    in_corso: bool
    pubblica: bool
    vista: bool
    nota: str


class SeggioLegge(Breve):
    descrizione: str
    flag: list[str]


class Elettore(Forma):
    tipo: Literal["seggio", "gruppo"]
    id: int
    nome: str


class SeggioCalendario(Forma):
    secondi: int
    testo: str
    date: list[DataCalendario]


class Seggio(Forma):
    id: int
    regno_id: int
    nome: str
    descrizione: str
    ordine: int
    titolo: Breve | None
    legge: SeggioLegge | None
    mandato_s: int | None
    occupante: EntitaRegno | None
    insediato_ora: int | None
    scade_ora: int | None
    secondi_rimasti: int | None
    elettori: list[Elettore]
    facolta: list[str]
    calendario: SeggioCalendario | None


class Regno(CartaRegno):
    id: int
    nome: str
    descrizione: str
    opportunita: str
    chiave: str | None
    archiviato: bool
    alias: list[str]
    accesso: AccessoRegno = campo("D489: l'accesso alla creazione e il motivo di un regno chiuso")
    motivo: str
    forma_governo: Breve | None
    culto: Breve | None
    culti: list[RegnoCulti]
    moneta: Breve | None = campo("D311, D323: la moneta (o quella di conto se non definita), il baratto")
    baratto: bool
    moneta_definita: bool
    capitale: Breve | None
    popoli: list[RegnoPopoli]
    mercato: list[RegnoMercato]
    cambi: list[RegnoCambi]
    relazioni: list[Relazione]
    seggi: list[Seggio]


class PossedimentoMisure(Forma):
    misura_id: int
    nome: str
    valore: float


class Posizione(Forma):
    piano: Breve | None
    x: float
    y: float
    da_ora: int
    a_ora: int | None


class Evento(Forma):
    id: int
    ora: int
    creato_at: str
    genere: str
    regno_id: int | None
    possedimento_id: int | None
    seggio_id: int | None
    innesco_id: int | None
    da: str
    a: str
    dati: dict[str, Any] | None
    nota: str


class PossedimentoAbitanti(Forma):
    id: int
    nome: str
    ruolo: str


class Possedimento(Forma):
    id: int
    nome: str
    descrizione: str
    tipo: Breve
    contenitore: Breve | None
    titolare: EntitaRegno | None
    terra_di_nessuno: bool
    amministratore: EntitaRegno | None
    capitale: bool
    partenza: bool
    portata: float | None
    portata_propria: float | None
    misure: list[PossedimentoMisure]
    posizione: Posizione | None
    posizioni: list[Posizione] = forse("solo nel dettaglio")
    storia: list[Evento] = forse()
    contiene: list[Breve] = forse()
    mercato: list[RegnoMercato] = forse("D724: ciò che il luogo produce o cerca al posto del suo regno")
    abitanti: list[PossedimentoAbitanti] = forse("D496: i PNG che ci vivono")


class DominioPossedimenti(Forma):
    id: int
    nome: str
    tipo: str


class ModificatoreRegno(Forma):
    id: int
    misura_id: int
    misura: str
    tipo: Literal["somma", "aumenta"]
    valore: float


class StatisticaModificatori(ModificatoreRegno):
    fonte: str


class Statistica(Forma):
    misura_id: int
    nome: str
    base: float
    valore: float
    modificatori: list[StatisticaModificatori]


class DominioVassalliProvinceEmerse(Forma):
    tipo_id: int
    tipo: str
    quante: int
    da_tipo: str
    conta: int
    soglia: int


class DominioVassalliProvince(Forma):
    con_nome: list[DominioPossedimenti]
    emerse: list[DominioVassalliProvinceEmerse]


class DominioVassalli(Forma):
    titolare: EntitaRegno
    possedimenti: list[DominioPossedimenti]
    statistiche: list[Statistica]
    province: DominioVassalliProvince
    vassallaggio_id: int
    vassalli: list[DominioVassalli]


class Dominio(Forma):
    titolare: EntitaRegno
    possedimenti: list[DominioPossedimenti]
    vassalli: list[DominioVassalli]
    statistiche: list[Statistica]
    province: DominioVassalliProvince


class Vassallaggio(Forma):
    id: int
    vassallo: EntitaRegno | None
    signore: EntitaRegno | None
    dall_ora: int
    all_ora: int | None
    in_corso: bool
    nota: str
    contratto: list[Innesco]


class RegnoDettaglio(Regno):
    possedimenti: list[Possedimento]
    dominio: Dominio
    vassallaggi: list[Vassallaggio]
    inneschi: list[Innesco]
    storia: list[Evento]


class InBloccoEsito(Forma):
    cambiati: int
    evento_id: int
    testo: str


class Pezzo(Forma):
    id: int
    nome: str
    descrizione: str
    archiviato: bool
    modificatori: list[ModificatoreRegno]
    emerge_da_id: int | None = forse("solo il tipo di possedimento (D294, D295)")
    emerge_soglia: int | None = forse()
    portata: float | None = forse()
    flag: list[str] = forse("solo la legge di successione (D300)")


class PezziFacolta(Forma):
    codice: str
    descrizione: str


class Pezzi(Forma):
    forma_governo: list[Pezzo]
    tipo_possedimento: list[Pezzo]
    tipo_relazione: list[Pezzo]
    legge_successione: list[Pezzo]
    misura: list[Pezzo]
    piano: list[Pezzo]
    facolta: list[PezziFacolta]


class SuccessioneElettori(Forma):
    tipo: TipoPortatore
    id: int
    nome: str
    via: str


class Successione(Forma):
    seggio_id: int
    seggio: str
    legge: Breve | None
    elettori: list[SuccessioneElettori]
    candidati: list[SuccessioneElettori]
    decide: Literal["elettori", "master"]
    giocatori_fra_elettori: bool
    testo: str


class AvvisoRegno(Forma):
    tipo: Literal["seggio_vacante", "occupante_morto", "mandato_scaduto", "innesco", "relazione"]
    regno_id: int | None
    testo: str
    seggio_id: int = forse()
    successione: Successione = forse()
    innesco_id: int = forse()
    scatti: int = forse()
    dovuto: Dovuto | None = forse()
    missione_id: int | None = forse()
    relazione_id: int = forse()


class MonetaDiContoMoneta(Breve):
    valore: int | None


class MonetaDiContoValute(Breve):
    valore: float | None


class MonetaDiConto(Forma):
    moneta: MonetaDiContoMoneta | None
    categoria: Breve | None
    valute: list[MonetaDiContoValute] = campo("D327: le valute che i menu propongono (gli oggetti della categoria "
                                              "delle monete e sotto).")
