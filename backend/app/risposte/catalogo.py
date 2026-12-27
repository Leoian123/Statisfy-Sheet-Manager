"""Le sezioni del catalogo (`/api/catalogo`): statistiche, risorse, magia, status, bestiario."""
from __future__ import annotations

from typing import Any, Literal

from .. import elenchi, risorse, rules
from .base import Forma, campo, forse
from .comuni import Breve, Polarita, RaritaDef, TipoPossessore
from .modificatori import Modificatore
from .titoli import Concedibili, Concessione, StatisticaFonte, StatisticaScelta, ValeSe


type TipoElenco = Literal[*elenchi.TIPI]


class RigaDaCompletare(Forma):
    tipo: str
    tipo_nome: str
    sottotipo: str | None
    id: int
    nome: str
    motivo: str
    pg_id: int | None = campo("solo un esemplare: il PG a cui è legato (la sua scheda, tab Pet)")


class VoceCatalogo(Forma):
    id: int
    nome: str
    alias: list[str]
    archiviata: bool


class StatisticaDef(VoceCatalogo):
    """---------------------------------------------------------------- statistiche"""
    codice: str
    descrizione: str
    di_sistema: bool
    flags: list[str] = campo("fra `fede`, `fortuna`, `autorita` (D364) e `commercio` (D606)")
    portatori: int = campo("quante schede la hanno")


class FlagDef(Forma):
    key: str
    testo: str


class SezStatistiche(Forma):
    id: int = forse()
    statistiche: list[StatisticaDef]
    flags: list[FlagDef]


class EtichettaDef(VoceCatalogo):
    """---------------------------------------------------------------- etichette (D368) Un'etichetta del catalogo
    («Proiettile», «Arma»): una meccanica la indica per id. `abbozzo` = nata al volo."""
    descrizione: str
    stato: str
    abbozzo: bool


class SezEtichette(Forma):
    id: int = forse()
    etichette: list[EtichettaDef]


class ElencoVoce(Forma):
    """D535: una voce di un elenco del mondo (ambiente, categoria di bottino, modo di acquisizione, rapporto fra razze)."""
    id: int
    tipo: TipoElenco
    nome: str
    descrizione: str
    abbozzo: bool
    archiviata: bool


class Elenchi(Forma):
    """Gli elenchi del mondo, ognuno nel suo ordine; `tipi` = quali sono."""
    id: int = forse()
    tipi: list[TipoElenco]
    voci: list[ElencoVoce]


class GrandezzaRegistro(Forma):
    """D610: ciò che si legge del registro di un portatore, e che una voce del guadagno può sommare."""
    chiave: str
    nome: str


class VoceGuadagnoDef(Forma):
    """D610, D632: una voce del guadagno, con la formula come dato."""
    id: int
    nome: str
    descrizione: str
    formula: Any = campo("l'albero sulle grandezze del registro (app/derivate.py); vuoto = non definita (D6)")
    formula_testo: str = campo("la formula da leggere; vuota = non definita")
    pesi: dict[str, float] | None = campo("la formula come un peso per grandezza; vuoto = non è una somma di pesi, si "
                                          "legge e si importa soltanto")
    periodo_s: int | None = campo("quanto indietro guarda, in secondi di tempo di gioco; vuoto = da sempre")
    abbozzo: bool
    archiviata: bool


class VociGuadagno(Forma):
    id: int = forse()
    voci: list[VoceGuadagnoDef]
    grandezze: list[GrandezzaRegistro]


class DotazioneDef(Forma):
    """---------------------------------------------------------------- dotazioni (D527) Una dotazione: ciò che ogni PG
    ha dalla nascita. Le concessioni si scrivono con `ConcessioniFonte`."""
    id: int
    nome: str
    archiviata: bool
    descrizione: str
    stato: str
    abbozzo: bool


class SezDotazioni(Forma):
    id: int = forse()
    dotazioni: list[DotazioneDef]
    note: list[str] = forse()


type Aspetto = Literal[*risorse.ASPETTI]


class TermineDef(Forma):
    """---------------------------------------------------------------- risorse, formule, contesti Un termine: una
    statistica **oppure** il massimo di una risorsa, per id."""
    stat_id: int | None
    risorsa_id: int | None
    ref: str
    molt: float
    div: float


class FormulaDef(Forma):
    base: float
    fonte: str
    termini: list[TermineDef]
    testo: str
    id: int


class RigenerazioneDef(Forma):
    contesto_id: int
    ogni_secondi: int
    mostra: bool
    chiave: str | None
    etichetta: str
    unita: str
    formula: FormulaDef


class RisorsaDef(VoceCatalogo):
    codice: str
    descrizione: str
    colore: str
    aspetto: Aspetto
    di_sistema: bool
    segue_statistica: bool
    max: FormulaDef
    rigenerazioni: list[RigenerazioneDef]
    righe: int = campo("quante schede ne hanno la riga")


class ContestoDef(VoceCatalogo):
    descrizione: str
    turno_scontro: bool
    riposo: bool
    riposo_secondi: int | None
    regole: int = campo("quante risorse hanno una regola in questo contesto")


class SezRisorseStatistiche(Forma):
    id: int
    codice: str
    nome: str
    di_sistema: bool
    archiviata: bool


class SezRisorsePersonaggi(Forma):
    id: int
    nome: str
    risorse: list[int]


class SezRisorse(Forma):
    id: int = forse()
    risorse: list[RisorsaDef]
    contesti: list[ContestoDef]
    statistiche: list[SezRisorseStatistiche]
    personaggi: list[SezRisorsePersonaggi] = campo("per ogni PG, gli id delle risorse del catalogo (non di sistema) "
                                                   "che possiede")
    aspetti: list[Aspetto]
    turno_secondi: int


# ---------------------------------------------------------------- sfere, domini, dei
type Giudizio = Literal[*rules.COMPAT_LEVELS]


class SferaDef(VoceCatalogo):
    codice: str
    elemento: str
    campo: str
    pura: bool
    compat_predefinita: Giudizio
    giudizi: dict[str, Giudizio] = campo("{id dell'altra sfera: giudizio}; per le altre vale `compat_predefinita`")
    nota_compat: str
    metamagia_nome: str
    metamagia_testo: str
    note_gradi: str


class DominioDef(VoceCatalogo):
    """D152: i domini sono un albero (`genitore_id` = il dominio da cui deriva; vuoto = da nessuno) e ognuno è di un
    dio solo (`dio_id`, `dio`). D340: avere un dio è un pezzo che può mancare (il Maleficium): `dio_id` e `dio`
    vuoti."""
    descrizione: str
    genitore_id: int | None
    genitore: str
    dio_id: int | None
    dio: str
    risponde_a: Breve | None = forse("D475: il dio a cui il dominio risponde per miracoli e devozione: il suo, o "
                                     "quello del dominio padre")


class DioDefDevoti(Forma):
    tipo: TipoPossessore
    id: int
    nome: str


class DioDef(VoceCatalogo):
    chiave: str
    dominio_id: int | None
    dominio: str
    epiteto: str
    tono: str
    ambito: str
    voti: list[str]
    affini: list[str]
    statistiche: list[StatisticaFonte] = campo("D137: il dio è una fonte, come una classe. Ciò che dà (le "
                                               "statistiche e le concessioni, vincolate o no) e chi gli è devoto.")
    concessioni: list[Concessione]
    devoti: list[DioDefDevoti]


class SezMagiaGiudizi(Forma):
    key: Giudizio
    nome: str
    tono: str


class SezMagiaNature(Forma):
    key: str
    nome: str
    testo: str


class SezMagia(Forma):
    id: int = forse()
    note: list[str] = forse("ciò che una modifica di un dio ha fatto ai suoi devoti (ciò che è stato consegnato)")
    sfere: list[SferaDef]
    domini: list[DominioDef]
    dei: list[DioDef]
    dominio_di_partenza: int | None = campo("D157: da quale dominio deriva un dio nuovo se il Master non lo cambia "
                                            "(«Luce», se c'è e non è archiviata; altrimenti un'altra radice non "
                                            "archiviata; `null` = da nessuno).")
    concedibili: Concedibili = campo("D137: ciò che l'editor di un dio può concedere e le statistiche fra cui "
                                     "sceglie")
    statistiche_catalogo: list[StatisticaScelta]
    giudizi: list[SezMagiaGiudizi]
    nature: list[SezMagiaNature]


class Applicazione(Forma):
    """D113 §6: quando un'istanza scade per durata, chi la portava riceve questo status per questi secondi.
    *L'applicazione di uno status** (D4, D131): la stessa forma in ogni veicolo. La durata ha tre tipi: `durata_s`
    in secondi, `perenne`, `finche_origine` (D124); nessuno = la durata suggerita dello status che arriva. Vuoti:
    uno stack, intensità 0, probabilità 100%."""
    status_id: int
    durata_s: int | None
    perenne: bool
    finche_origine: bool
    stack: int
    valore: float
    probabilita: float


class AllaScadenza(Applicazione):
    """D113 §6, D131: «alla scadenza applica» come lo legge l'editor, con il nome dello status che arriva."""
    nome: str | None


class CampoMostrato(Forma):
    """D717: un campo della visione ("" = tutto) e il grado con cui si mostra a chi ha messo lo status."""
    campo: str
    grado: int


class StatusPropri(Forma):
    """Ciò che lo status dice di suo: vuoto = ereditato dal genitore (o non definito)."""
    durata_suggerita_s: int | None
    stack_max: int | None
    soglia: int | None
    durata_suggerita_origine: bool | None = forse("D124: il suggerimento è «finché l'origine lo mantiene» (null = "
                                                  "non dichiarato: si eredita)")
    diventa_id: int | None
    tipo_danno: str | None
    alla_scadenza: AllaScadenza | None
    mostra: list[CampoMostrato]
    unibile: bool | None = campo("D122: la regola di ramo come lo status la dichiara (null = non dichiarata: si "
                                 "eredita)")
    priorita: int | None
    eccezione_priorita: float | None


class StatusCatModificatoriEreditati(Modificatore):
    da_id: int = forse()


class StatusCatConcessioniEreditate(Concessione):
    da_id: int


class StatusCat(VoceCatalogo):
    descrizione: str | None
    parent_id: int | None
    polarita: Polarita
    dispellabile: bool
    durata_suggerita_s: int | None = campo("valori effettivi, eredità compresa")
    stack_max: int | None
    soglia: int | None
    durata_suggerita_origine: bool | None = forse("D124: il suggerimento è «finché l'origine lo mantiene» (null = "
                                                  "non dichiarato: si eredita)")
    diventa_id: int | None
    tipo_danno: str | None
    alla_scadenza: AllaScadenza | None = campo("D113 §6, D131: «alla scadenza applica», eredità compresa "
                                               "(l'applicazione si eredita intera)")
    mostra: list[CampoMostrato] = campo("D717: che cosa di chi lo porta mostra a chi l'ha messo, finché dura; eredità "
                                        "compresa (l'elenco si eredita intero)")
    genitori_ids: list[int] = campo("D122: i genitori diretti (il primo è `parent_id`) e la regola di ramo come "
                                    "vale (ereditata)")
    unibile: bool
    priorita: int
    eccezione_priorita: float | None
    flags: list[str] = campo("D113: tutti i flag dello status, comportamenti compresi, propri ed ereditati. Quelli "
                             "propri sono quelli che il genitore non ha (`lib/catalogo.ts::flagPropri`).")
    propri: StatusPropri
    modificatori: list[Modificatore] = campo("D113: ciò che lo status cambia ai numeri di chi lo ha addosso: le sue "
                                             "righe (l'editor le scrive) e quelle dei genitori (`da_id`, in sola "
                                             "lettura).")
    modificatori_ereditati: list[StatusCatModificatoriEreditati]
    concessioni: list[Concessione] = campo("D81, D113 §1: ciò che lo status concede a chi lo ha addosso (abilità e "
                                           "status del catalogo): le sue, e quelle degli status da cui deriva "
                                           "(`da_id`), che chi lo porta riceve allo stesso modo. Ciò che lo status "
                                           "fa da sé sta nei suoi flag e nei suoi modificatori.")
    concessioni_ereditate: list[StatusCatConcessioniEreditate]
    abbozzo: bool


class Combinazione(Forma):
    """D122: `risultato` null = i due status si tolgono e non nasce nulla."""
    id: int
    a: int
    b: int
    risultato: int | None
    a_nome: str | None
    b_nome: str | None
    risultato_nome: str | None


class SezStatusFlags(Forma):
    key: str
    testo: str
    modificatore: bool


class SezStatusTipiDanno(Forma):
    rif: str
    nome: str
    origine: str
    archiviata: bool


class SezStatus(Forma):
    id: int = forse()
    note: list[str] = forse("ciò che è successo a chi ha addosso lo status dopo aver cambiato le sue concessioni "
                            "(D81)")
    concedibili: Concedibili = campo("le abilità e gli status fra cui scegliere che cosa lo status concede")
    stati_concessione: list[ValeSe] = campo("D714: quando vale ciò che concede dalla copia di un oggetto su cui è messo; "
                                            "una concessione senza `vale_se` vale per chi lo ha addosso")
    status: list[StatusCat]
    combinazioni: list[Combinazione]
    turno_secondi: int
    flags: list[SezStatusFlags]
    tipi_danno: list[SezStatusTipiDanno]
    basi: dict[str, int] = campo("{flag: id dello status che il motore usa quando applica da solo quell'effetto}")
    priorita_regola: int = campo("D122: la priorità della regola di ramo (1), con cui si confronta un'eccezione «si "
                                 "unisce comunque»")


class SezStatusConNuovo(SezStatus):
    id: int = campo("lo status appena creato")


class StatisticaSpecie(Forma):
    statistica_id: int
    codice: str
    nome: str
    base: int
    crescita: int


class ScalaSpecie(Forma):
    livello: int
    rarita: str
    taglia: str
    vita: int
    danno: int
    arma: tuple[int, int]
    dalla_regola: list[Literal["livello", "rarita", "taglia"]]


class MossaSpecie(Forma):
    """D706: quanto la specie preferisce una sua mossa; un'abilità che non c'è vale 0"""
    abilita_id: int
    priorita: int


class CreaturaDef(VoceCatalogo):
    """---------------------------------------------------------------- bestiario"""
    descrizione: str = campo("`rarita` = la chiave della scala chiusa (passo 9); `rarita_nome` = come si mostra")
    livello_base: int | None
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    stato: str
    abbozzo: bool = campo("nata da un nome scritto in un incontro, non ancora curata")
    esemplari: int
    statistiche: list[StatisticaSpecie] = campo("D345 (revisione 0074): le statistiche al livello di riferimento "
                                                "(il livello di base; vuoto = 1) e la crescita per livello")
    cavalcabile: bool = campo("D344: se si può cavalcare")
    concessioni: list[Concessione] = campo("D346: le abilità (e il resto) che la specie dà ai suoi esemplari, come "
                                           "per ogni fonte")
    scala: ScalaSpecie = forse("D427: i numeri che un esemplare riceve dalla scala entrando in uno scontro; "
                               "`dalla_regola` = ciò che la specie non scrive e vale come lo legge lo scontro "
                               "(livello 0, prima rarità, taglia normale)")
    taglia: str | None
    fugge_sotto_pct: int | None = campo("D706: sotto quale parte della vita scappa; vuota = combatte fino alla fine")
    mosse: list[MossaSpecie] = campo("D706: fra le mosse pronte usa quella con la priorità più alta")


class SezBestiarioCrescita(Forma):
    chiave: str
    valore: float


class SezBestiarioStatistiche(Forma):
    id: int
    codice: str
    nome: str
    archiviata: bool


class SezBestiario(Forma):
    id: int = forse()
    note: list[str] = forse()
    creature: list[CreaturaDef]
    rarita: list[RaritaDef]
    crescita: list[SezBestiarioCrescita] = campo("D345: quanto ogni rarità moltiplica la crescita per livello (una "
                                                 "regola del Master)")
    statistiche: list[SezBestiarioStatistiche] = campo("le statistiche del catalogo fra cui scegliere")
    concedibili: Concedibili
    taglie: list[str]


class SpecieConcede(Forma):
    """D546: un'abilità o uno status che la specie concede (`tipo`: «abilita» o «status»)."""
    oggetto_id: int
    nome: str
    tipo: str


class SpecieProposta(Forma):
    """Ciò che una specie propone: `rarita` è la chiave della scala. Vuoto = la specie non propone nulla per quel
    campo."""
    id: int
    nome: str
    alias: list[str]
    livello_base: int | None
    rarita: str | None
    rarita_nome: str
    taglia: str | None
    concede: list[SpecieConcede] = campo("D546: le abilità e gli status che la specie concede ai suoi esemplari, "
                                         "anche ai nemici di uno scontro")
