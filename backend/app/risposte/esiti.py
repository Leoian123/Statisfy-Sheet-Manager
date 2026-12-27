"""Ciò che risponde una rotta che fa qualcosa e non ha una forma sua: la scheda aggiornata, l'id nato, le note.

Il nome è quello della rotta: il percorso, poi `Nuovo` (POST), `Modifica` (PATCH), `Scritto` (PUT) o `Tolto` (DELETE)."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .backlash import FasciaBacklash
from .calendari import LunaAllOra
from .catalogo import RigaDaCompletare, SezMagia
from .classi import ClassePosseduta, TipoProponibile
from .comuni import Breve, EntitaNome
from .devozione import Devozione
from .famigli import Stalla
from .fonti import RichiestaRamo
from .forgia import ExpMode, ExpRow, ForgeEntry, RestEsitoPersonaggiScatti
from .gesto import AbilitaGesto, RigaSimulatore
from .improvvisati import Visto
from .inneschi import AvvisoInnesco, Innesco
from .missioni import Avviso, ConNota, Missione, OffertaMissione, Orologio, ScadenzaAttraversata, VoceEditor
from .offerte import Offerta
from .oggetti import IstanzeDi
from .organizzazioni import Consegne, OrgBreve, Organizzazione, TipoOrg
from .pg_abilita import Insight, Regola, RegolaCambio, UsoAbilita
from .png import Combattimento, Comparsa, Composizione, Nota, Scheda
from .regni import MonetaDiConto, Possedimento, Seggio
from .reputazione import RigaReputazione
from .richieste import Ticket
from .studio import StudioAperto, TempoFermato
from .scheda import Character, CopiaDi, Maledizione, Npc, Resources
from .scontri import Battle, RollRequestSpec
from .talenti import TalentoPosseduto
from .scheda import TalentoLivello
from .tavolo import FasciaVita
from .tempo import Contesto, PortatoreTempo, TempoEsito, TipoPortatore
from .titoli import Concedibili, TitoloPosseduto
from .visione import SpiegazioneVisione


class EsitoTitolo(Forma):
    character: Character
    note: list[str]


class EsitoTitoloPng(Forma):
    """D282: dare o togliere un titolo a un PNG risponde con il PNG."""
    npc: Npc
    note: list[str]


class EsitoTalento(Forma):
    """Che cosa risponde una rotta dei talenti di un personaggio: ciò che possiede adesso, le note e, per un PG, la sua
    scheda (D143: un PNG ha talenti come un PG)."""
    character: Character = forse()
    talenti: list[TalentoPosseduto]
    note: list[str]


class EsitoDevozionePg(Forma):
    character: Character
    note: list[str]


class EsitoDevozionePng(Forma):
    npc: Npc
    note: list[str]


class EsitoScheda(Forma):
    """`creata` = la voce è nata adesso, come abbozzo, dal nome scritto (creazione al volo)."""
    character: Character
    note: list[str]
    creata: bool = forse()


class EsitoPng(Forma):
    npc: Npc
    note: list[str]
    creata: bool = forse()


class EsemplareFonti(Forma):
    id: int
    nome: str
    livello: int
    classi: list[ClassePosseduta]
    titoli: list[TitoloPosseduto]
    talenti: list[TalentoPosseduto]
    devozioni: list[Devozione]


class EsitoEsemplare(Forma):
    """D522: una fonte data a un esemplare di creatura, o tolta: ciò che l'esemplare possiede adesso, e le note."""
    creatura: EsemplareFonti
    note: list[str]
    classe_id: int = forse("una classe data: quale")
    creata: bool = forse("una classe data per nome: se è nata adesso")


class NuovoOut(Forma):
    scheda: Scheda
    avvisi: list[str]
    errori: list[str]
    composizione: Composizione
    combattimento: Combattimento
    seme: int
    npc: Npc = forse()


class AbilitaUsiModificaEsito(Forma):
    uso: UsoAbilita


class CharactersAbilitaRiapprendiNuovoEsito(Forma):
    character: Character
    istanza_id: int


class InsightEsito(Forma):
    insight: list[Insight]


class InsightModificaEsito(Forma):
    insight: Insight


class CharactersInsightRiapprendiNuovoEsito(Forma):
    istanza_id: int
    character: Character


class RegoleEsito(Forma):
    regole: list[Regola]


class RegoleScrittoEsito(Forma):
    regola: Regola


class RegoleStoriaEsito(Forma):
    cambi: list[RegolaCambio]


class CatalogoInBloccoModificaEsito(Forma):
    cambiati: int
    nomi: list[str]
    testo: str


class CatalogoDaCompletareEsito(Forma):
    righe: list[RigaDaCompletare]


class CatalogoDominiNuovoEsito(SezMagia):
    id: int


class TempoContestiEsitoRiposo(Forma):
    contesto_id: int
    nome: str
    secondi: int


class TempoContestiEsito(Forma):
    contesti: list[Contesto]
    turno_secondi: int
    riposo: TempoContestiEsitoRiposo | None = forse()
    proposti: list[int] = forse()
    portatori_proposti: list[PortatoreTempo] = forse()
    studiano: list[StudioAperto] = campo("D719: chi ha un oggetto aperto, per cui questo tempo conta come studio")
    proposti_origine: Literal["sessione", "conta"] = forse("D510: da dove vengono i proposti: la sessione dice chi "
                                                           "è al tavolo, oppure chi conta nel tempo (D470)")


class TempoAvanzaNuovoEsito(TempoEsito):
    ora_gioco: int = forse()
    fermi: list[EntitaNome]
    fermata: TempoFermato | None = campo("D719: perché ne sono passati meno di quelli chiesti")


class ForgeEntriesNuovoEsito(Forma):
    entry: ForgeEntry
    messages: list[str]


class ForgeDropRollNuovoEsitoRolls(Forma):
    d100: int
    what: str
    rarity: str


class ForgeDropRollNuovoEsito(Forma):
    rolls: list[ForgeDropRollNuovoEsitoRolls]
    text: str


class ForgeEncountersExpEsito(Forma):
    mode: ExpMode
    party: int
    rows: list[ExpRow]


class ForgeEncountersLiveNuovoEsitoPersonaggi(Forma):
    tipo: TipoPortatore = forse("il tipo di portatore (D15, D29: PG, PNG ed esemplari di creature)")
    id: int
    name: str
    recuperato: dict[str, float]
    resources: Resources
    maxes: dict[str, int]
    scaduti: list[str]
    pronte: list[str] = forse()
    scatti: list[RestEsitoPersonaggiScatti] = forse()
    a_terra: bool = forse()
    registro: list[str] = forse()


class ForgeEncountersLiveNuovoEsito(Forma):
    entry: ForgeEntry
    message: str
    personaggi: list[ForgeEncountersLiveNuovoEsitoPersonaggi]


class ForgeEncountersCloseNuovoEsito(Forma):
    entry: ForgeEntry
    results: list[ExpRow]
    messages: list[str]


class TicketsSummaryEsito(Forma):
    count: int
    lavori: int = campo("i lavori d'artigiano che aspettano la conferma del Master (D664); al giocatore 0")


class TicketsRotateNuovoEsito(Forma):
    archived: int
    archive_days: int


class ClassiPgNuovoEsito(EsitoScheda):
    classe_id: int


class ClassiPngNuovoEsito(EsitoPng):
    classe_id: int


class RichiesteCatalogoTipiEsito(Forma):
    tipi: list[TipoProponibile]


class PngComparseNuovoEsito(Forma):
    comparse: list[Comparsa]
    seme: int
    avvisi: list[str]
    npc: list[Npc] = forse()


class PngSchedeInBloccoModificaEsito(Forma):
    cambiati: int
    nomi: list[str]
    testo: str


class PngSchedeModificaEsito(Forma):
    npc: Npc
    errori: list[Nota]
    avvisi: list[Nota]
    note: list[str]


class PngSchedeSiTrovaScrittoEsito(Forma):
    npc: Npc
    note: list[str]


class PngSchedeAliasNuovoEsito(Forma):
    npc: Npc
    alias: Breve


class PngAliasToltoEsito(Forma):
    npc: Npc


class PngSchedePromuoviNuovoEsito(Forma):
    npc: Npc
    avvisi: list[str]


class PngSchedeRigaEsito(Forma):
    celle: list[str]
    markdown: str


class CalendariLunaEsito(Forma):
    ora: int
    lune: list[LunaAllOra]


class ImprovvisatiVistiEsito(Forma):
    visti: list[Visto]


class ImprovvisatiUsiConsolidaNuovoEsito(Forma):
    richiesta: Ticket


class ScontriAttivoEsito(Forma):
    scontro: Battle | None


class ScontroInAttesa(Forma):
    """D706: uno scontro nato in una routine, che si gioca quando il tavolo è libero"""
    id: int
    nome: str
    ora_inizio: int | None
    calendario: str | None


class ScontriCombattentiDiventaPngNuovoEsito(Battle):
    npc_id: int
    note: list[str]


class NovitaLetteNuovoEsito(Forma):
    non_lette: int


class GestoAbilitaEsito(Forma):
    abilita: list[AbilitaGesto]
    oggetti: list[CopiaDi] = campo("D714: le copie che chi agisce ha con sé, per le abilità che agiscono su un oggetto")


class GestoNuovoEsitoChi(Forma):
    nome: str
    tipo: str
    id: int | None


class GestoNuovoEsito(Forma):
    chi: GestoNuovoEsitoChi
    risultati: list[RigaSimulatore]


class StatusPortatoriMaledizioniEsito(Forma):
    maledizioni: list[Maledizione]


class CharactersOggettiIndossaNuovoEsito(Forma):
    character: Character
    tolte: list[int]
    note: list[str]


class CharactersOggettiTogliNuovoEsito(Forma):
    character: Character
    note: list[str]


class CharactersOggettiDestinatariEsito(Forma):
    pg: list[Breve]


class OggettiIstanzeIndossaNuovoEsito(Forma):
    tolte: list[float]
    a: IstanzeDi
    note: list[str]


class OggettiIstanzeTogliDiDossoNuovoEsito(Forma):
    a: IstanzeDi
    note: list[str]


class OggettiDaiNuovoEsito(Forma):
    ids: list[int]
    a: IstanzeDi
    note: list[str]


class OggettiIstanzeSpostaNuovoEsito(Forma):
    id: int
    da: IstanzeDi
    a: IstanzeDi
    note: list[str]


class OggettiIstanzeToltoEsito(Forma):
    da: IstanzeDi
    note: list[str]


class VisioneSpiegaNuovoEsito(SpiegazioneVisione):
    campo: str
    osservatore: EntitaNome
    dato: EntitaNome


class GruppiMantenutiSmettiNuovoEsitoTolti(Forma):
    id: int
    nome: str = forse()
    portatore: str


class GruppiMantenutiSmettiNuovoEsito(Forma):
    tolti: list[GruppiMantenutiSmettiNuovoEsitoTolti]


class OrganizzazioniEsito(Forma):
    tipi: list[TipoOrg]
    organizzazioni: list[OrgBreve]


class OrganizzazioniMembriNuovoEsito(Organizzazione, Consegne):
    pass


class OrganizzazioniMembriInBloccoModificaEsitoInBlocco(Forma):
    cambiati: int
    nomi: list[str]
    testo: str
    evento_id: int


class OrganizzazioniMembriInBloccoModificaEsito(Organizzazione):
    in_blocco: OrganizzazioniMembriInBloccoModificaEsitoInBlocco


class OrganizzazioniMembriModificaEsito(Organizzazione, Consegne):
    pass


class OrganizzazioniMembriEsceNuovoEsito(Organizzazione, Consegne):
    pass


class ReputazionePgNuovoEsito(Forma):
    riga: RigaReputazione
    reputazione: list[RigaReputazione]


class ReputazionePgToltoEsito(Forma):
    reputazione: list[RigaReputazione]


class MissioniAvvisiEsito(Forma):
    avvisi: list[Avviso]


class MissioniVociEsito(Forma):
    voci: list[VoceEditor]
    concedibili: Concedibili


class MissioniPartecipazioniConcessioniScrittoEsito(ConNota):
    partecipazione_id: int


class MissioniPartecipazioniNuovoEsito(Missione):
    partecipazione_id: int


class MissioniPartecipazioniSuccessivaNuovoEsito(Missione):
    partecipazione_id: int | None


class MissioniObiettiviNuovoEsito(Missione):
    obiettivo_id: int


class MissioniFinaliNuovoEsito(Missione):
    finale_id: int


class MissioniOfferteEsito(Forma):
    offerte: list[OffertaMissione]


class MissioniPartecipazioniReportNuovoEsito(Missione):
    report_id: int


class MissioniPrendiNuovoEsito(Missione):
    partecipazione_id: int


class MissioniOffertePngNuovoEsito(Missione):
    offerta_png_id: int


class TempoOrologioScrittoEsito(Orologio):
    prima: int
    anteprima: bool
    scadenze: list[ScadenzaAttraversata]
    avviso: str


class InneschiEsito(Forma):
    ora_gioco: int
    azioni: list[str]
    inneschi: list[Innesco]
    avvisi: list[AvvisoInnesco]


class InneschiConcessioniScrittoEsito(Forma):
    innesco: Innesco
    note: list[str]


class RegniSeggiEsito(Forma):
    id: int
    nome: str
    regno_id: int
    organizzazione: str


class RegniPossedimentiModificaEsito(Possedimento):
    note: list[str] = forse()


class RegniSeggiModificaEsito(Forma):
    seggio: Seggio
    note: list[str]


class RegniSeggiToltoEsito(Forma):
    note: list[str]


class RegniSeggiInsediaNuovoEsito(Forma):
    seggio: Seggio
    note: list[str]


class CatalogoMonetaDiContoScrittoEsito(MonetaDiConto):
    note: list[str]


class FamigliStalleEsito(Forma):
    stalle: list[Stalla]


class IdNome(Forma):
    id: int
    nome: str


class TalentiLivelloEsito(Forma):
    livelli: list[TalentoLivello]
    rarita: list[IdNome]


class FasceVitaEsito(Forma):
    fasce: list[FasciaVita]


class BacklashFasceEsito(Forma):
    fasce: list[FasciaBacklash]


class PresentiEventiPartecipantiEsito(Forma):
    innesco_id: int
    pg_ids: list[int]


class OfferteNuovoEsito(Offerta):
    note: list[str]


class FontiRamiNuovoEsito(Forma):
    prova: bool
    richieste: list[RichiestaRamo]


class EsitoUsoPlancia(Forma):
    character: Character
    eventi: list[str]
    passi: list[str]
    tiri: dict[str, float]
    tiri_a_mano: list[str]
    uso: UsoAbilita | None


class CharactersAbilitaAnteprimaNuovoEsitoParadigmaAlberi(Forma):
    sfera_id: int | None
    sfera: str | None
    nodi: list[int]
    nomi: list[str]
    grado: int


class CharactersAbilitaAnteprimaNuovoEsitoParadigma(Forma):
    alberi: list[CharactersAbilitaAnteprimaNuovoEsitoParadigmaAlberi]
    grado: int
    efficacia: int
    livello_lancio: int | None
    overcast: bool
    note: list[str]
    livello_costo: int | None
    costo_fattore: float
    tempo_lancio: int | None
    grado_lancio: None


class CharactersAbilitaAnteprimaNuovoEsito(Forma):
    stima: dict[str, dict[str, list[int]]]
    passi: list[str]
    richieste: list[RollRequestSpec]
    colpire: int | None
    costo: str
    costo_valore: int
    paradigma: CharactersAbilitaAnteprimaNuovoEsitoParadigma


class CharactersAbilitaEsitoBersagliCreature(Forma):
    id: int
    nome: str
    hp: int
    max: int


class CharactersAbilitaEsitoBersagli(Forma):
    pg: list[Breve]
    creature: list[CharactersAbilitaEsitoBersagliCreature]


class CharactersAbilitaEsito(Forma):
    abilita: list[AbilitaGesto]
    bersagli: CharactersAbilitaEsitoBersagli


class TalentiNuovoEsito(Forma):
    character: Character = forse()
    talenti: list[TalentoPosseduto]
    note: list[str]


class FontiTipiEsitoTipi(Forma):
    tipo: str
    nome: str


class FontiTipiEsito(Forma):
    tipi: list[FontiTipiEsitoTipi]
