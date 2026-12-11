"""L'archivio e il generatore dei PNG (`/api/png`)."""
from __future__ import annotations

from typing import Any, Literal

from .base import Forma, campo, forse
from .comuni import Breve
from .reputazione import Fascia

type Dettaglio = Literal["comparsa", "scheda", "completa"]


class SchedaProvenienza(Forma):
    ruolo: str
    eta: str
    razza: str
    luogo: str
    insediamento: str
    ritocchi: list[str]
    seme: int


class SchedaEta(Forma):
    fase: str
    apparente: int | None
    vera: int | None


class SchedaMestiere(Forma):
    nome: str
    grado: str | None


# D528: uno degli atteggiamenti che il server manda (`vocabolari.atteggiamenti`).
type Atteggiamento = str


class StatoPartitaMemoria(Forma):
    giorno: float | None = forse()
    testo: str


class StatoPartitaRegistro(Forma):
    giorno: int | None
    chiesto: int
    applicato: int
    motivo: str
    regola: str
    eccezione: bool


class StatoPartitaMorte(Forma):
    giorno: int | None
    causa: str


class StatoPartita(Forma):
    vivo: bool
    atteggiamento_iniziale: Atteggiamento | None
    affinita: int
    memoria: list[StatoPartitaMemoria]
    legami: list[StatoPartitaMemoria]
    registro: list[StatoPartitaRegistro] = forse()
    morte: StatoPartitaMorte = forse()


class Immagine(Forma):
    id: str
    src: str
    principale: bool
    nota: str = forse()


class Ritratto(Forma):
    descrizione: str
    immagini: list[Immagine]


class SchedaPerIdAbilita(Forma):
    id: int
    grado: int


class SchedaPerId(Forma):
    preset: list[int]
    razza_id: int
    spunti: list[list[str | int]]
    abilita: list[SchedaPerIdAbilita]


class Scheda(Forma):
    """La scheda di un PNG composto dagli strati, dalla promozione di una comparsa in su."""
    id: str
    dettaglio: Literal["scheda", "completa"]
    provenienza: SchedaProvenienza
    nome: str
    genere: Literal["m", "f"]
    livello: int
    ruolo: str
    razza: str
    eta: SchedaEta
    luogo: str
    conta: str
    tratti: list[str]
    vuole: str | None
    teme: str | None
    difetto: str | None
    forestieri: str | None
    prezzo: str | None
    vita: str | None
    contraddizione: str | None
    contraddizione_spunto: str | None = forse()
    perche_qui: str | None = forse()
    voce: str
    sa: list[str]
    dicerie: list[str]
    puo_dare: list[str]
    no_tipici: list[str]
    malizia: list[str]
    segni: list[str]
    limiti: list[str]
    corporatura: str
    addestramento: str
    profilo: dict[str, str]
    mestiere: SchedaMestiere | None
    ricchezza: str
    motivo: str | None
    stato_iniziale: StatoPartita
    stato: dict[str, StatoPartita]
    origine: dict[str, str]
    da_ritoccare: list[str]
    ritratto: Ritratto
    completa: dict[str, dict[str, Any] | str | None] = forse()
    db_id: int = forse()
    per_id: SchedaPerId = forse()


class SchedaComparsa(Forma):
    """La scheda di un PNG che è ancora una comparsa: una riga, non i sette campi."""
    id: str
    dettaglio: Literal["comparsa"]
    provenienza: SchedaProvenienza
    nome: str
    genere: Literal["m", "f"]
    livello: int
    ruolo: str
    razza: str
    eta: str
    tratto: str
    difetto: str | None
    atteggiamento: Atteggiamento
    voce: str
    luogo: str = forse("scritto a mano dal Master")
    origine: dict[str, str] = forse("da dove viene ogni campo, se il Master ne ha scritto uno")
    stato: dict[str, StatoPartita] = forse()
    ritratto: Ritratto = forse()
    db_id: int = forse()


class StratoScelta(Forma):
    """Uno strato fra cui scegliere, per id (D515, P-6): `chiave` = il segno del motore, `nome` = come si legge."""
    id: int | None
    chiave: str
    nome: str
    descrizione: str | None = forse()
    eredita_id: int | None = forse()
    preset_id: int | None = forse()


class CatalogoPngZone(StratoScelta):
    regno: str
    insediamento: str


class CatalogoPng(Forma):
    ruoli: list[StratoScelta]
    eta: list[StratoScelta]
    razze: list[StratoScelta]
    regni: list[StratoScelta]
    insediamenti: list[StratoScelta]
    zone: list[CatalogoPngZone]
    modello_numeri: str
    fasce_affinita: list[Fascia] = campo("D535: le parole dell'affinità, dalla scala «affinita» del catalogo")


class Campo(Forma):
    """Valore composto con lo strato che l'ha deciso, il file e la riga, il commento FONTE/PROPOSTA."""
    valore: Any
    da: str
    dove: str
    nota: str
    prima: Any = forse()
    sposta: int = forse()


class VocePng(Forma):
    voce: str
    da: str
    dove: str
    nota: str


class ComposizioneAtteggiamentoStoria(Forma):
    valore: Any = forse()
    da: str = forse()
    dove: str = forse()
    nota: str = forse()
    prima: Any = forse()
    sposta: dict[str, int] = forse()


class ComposizioneAtteggiamento(Forma):
    frequenze: dict[str, int]
    storia: list[ComposizioneAtteggiamentoStoria]


class Composizione(Forma):
    strati: dict[str, Any]
    campi: dict[str, Campo]
    elenchi: dict[str, list[VocePng]]
    atteggiamento: ComposizioneAtteggiamento
    canone: list[str]
    motivo_richiesto: list[str]
    avvisi: list[str]
    errori: list[str]


class ConfrontoPngVarianti(Forma):
    cambia: dict[str, dict[str, Any]]
    errori: list[str]
    motivo_richiesto: list[str]


class ConfrontoPngLuogo(Forma):
    regno: str
    insediamento: str


class ConfrontoPng(Forma):
    ruolo: str
    varianti: dict[str, ConfrontoPngVarianti]
    luogo: ConfrontoPngLuogo


class Combattimento(Forma):
    combatte: bool | None
    nota: str = forse()
    vita: int = forse()
    danno: int = forse()
    mana: float = forse()
    stamina: float = forse()
    formula_vita: str = forse()
    formula_danno: str = forse()
    modello: str = forse()
    livello: int = forse()
    taglia: str = forse()
    rarita: str = forse()
    addestramento: str = forse()
    abilita: list[float] | None = forse()
    rango: str = forse()


class ComparsaPerId(Forma):
    preset: list[int]
    razza_id: int
    spunti: list[list[str | int]]
    abilita: list[Any]


class Comparsa(Forma):
    dettaglio: Literal["comparsa"]
    id: str
    nome: str
    genere: Literal["m", "f"]
    ruolo: str
    razza: str
    eta: str
    livello: int
    tratto: str
    difetto: str
    atteggiamento: Atteggiamento
    voce: str
    provenienza: SchedaProvenienza
    per_id: ComparsaPerId


class CreaInBloccoEsitoPngDalContesto(Forma):
    fonte: str
    fonte_tipo: str
    concessione_id: int
    oggetto_id: int
    oggetto: str
    testo: str
    vincolata: bool


class CreaInBloccoEsitoPng(Forma):
    rif: str
    key: str
    id: int
    nome: str
    livello: int
    ruolo: str
    razza: str
    possedimento: Breve | None
    avvisi: list[str]
    dal_contesto: list[CreaInBloccoEsitoPngDalContesto]


class CreaInBloccoEsitoPersone(Forma):
    rif: str
    key: str
    id: int
    nome: str


class CreaInBloccoEsitoLegami(Forma):
    id: int
    da: str
    a: str
    tipo: str | int
    da_nome: str
    a_nome: str


class CreaInBloccoEsitoMembri(Forma):
    chi: str
    nome: str
    organizzazione: str
    organizzazione_id: int


class CreaInBloccoEsito(Forma):
    """D496: l'esito di `POST /api/png/in-blocco`."""
    png: list[CreaInBloccoEsitoPng]
    persone: list[CreaInBloccoEsitoPersone]
    legami: list[CreaInBloccoEsitoLegami]
    membri: list[CreaInBloccoEsitoMembri]
    testo: str
    prova: bool


class VocabolarioZone(Forma):
    zona: str
    nome: str | None = forse()


class VocabolarioStratiIdRuoli(Forma):
    chiave: str
    ruolo_id: int


class VocabolarioStratiIdEta(Forma):
    chiave: str
    eta_id: int


class VocabolarioStratiIdRazze(Forma):
    chiave: str
    razza_id: int | None


class VocabolarioStratiIdRegni(Forma):
    chiave: str
    regno_id: int | None


class VocabolarioStratiId(Forma):
    ruoli: list[VocabolarioStratiIdRuoli]
    eta: list[VocabolarioStratiIdEta]
    razze: list[VocabolarioStratiIdRazze]
    regni: list[VocabolarioStratiIdRegni]


class VocabolarioTipiLegame(Forma):
    tipo_id: int
    nome: str


class VocabolarioOrganizzazioniRanghi(Forma):
    rango_id: int
    nome: str


class VocabolarioOrganizzazioni(Forma):
    organizzazione_id: int
    key: str
    nome: str
    ranghi: list[VocabolarioOrganizzazioniRanghi]


class VocabolarioPossedimenti(Forma):
    possedimento_id: int
    key: str
    nome: str


class VocabolarioPg(Forma):
    key: str
    nome: str


class VocabolarioPng(Forma):
    key: str
    nome: str
    ruolo: str


class Vocabolario(Forma):
    ruoli: list[str]
    eta: list[str]
    razze: list[str]
    regni: list[str]
    insediamenti: list[str]
    zone: list[VocabolarioZone]
    strati_id: VocabolarioStratiId = forse("D515: gli stessi strati per id.")
    tipi_legame: list[VocabolarioTipiLegame]
    organizzazioni: list[VocabolarioOrganizzazioni]
    possedimenti: list[VocabolarioPossedimenti]
    pg: list[VocabolarioPg]
    png: list[VocabolarioPng]
    persone: list[VocabolarioPg]


class Nota(Forma):
    dove: str
    testo: str
    genere: Literal["avviso", "proposta", "null"] = forse()


class Prova(Forma):
    nome: str
    prova: str
    atteso: str
    esito: str
    ok: bool
    dettagli: list[str]
    note: list[str]


class Controllo(Forma):
    errori: list[Nota]
    avvisi: list[Nota]
    prove: list[Prova]
    prove_ok: bool
