"""La Forgia (`/api/forge`) e il tavolo del Master."""
from __future__ import annotations

from typing import Any, Literal

from .. import forge, ricompense
from .base import Forma, campo, forse
from .catalogo import ElencoVoce, SpecieProposta
from .comuni import Breve, Polarita
from .mech import MechVocabulary
from .scheda import Npc, Resources, SlotDef
from .studio import TempoFermato
from .tempo import TipoPortatore


class ForgeMetaStats(Forma):
    code: str
    name: str


class Opt(Forma):
    v: str
    l: str
    sub: str = forse()


class ForgeMetaWeaponGradeRows(Forma):
    what: str
    unit: str
    vals: list[int]


class ForgeCategoriaSkill(Forma):
    """D535: una categoria delle skill fra cui il wizard sceglie. `nomi` = nome e altri nomi, in forma di confronto."""
    id: int
    nome: str
    primo_grado: str
    nomi: list[str]


class ForgeElenchi(Forma):
    """D535: gli elenchi del mondo, ognuno nel suo ordine, archiviate comprese."""
    ambiente: list[ElencoVoce]
    categoria_bottino: list[ElencoVoce]
    modo_acquisizione: list[ElencoVoce]
    rapporto_razze: list[ElencoVoce]


class ForgeMetaSizes(Forma):
    v: str
    m: float


class ForgeMetaDifficulty(Forma):
    max: float | None
    label: str
    tone: str


class ForgeMetaDropKinds(Forma):
    name: str
    text: str
    up: int
    same: int
    down: int


type ExpMode = Literal[*ricompense.MODI]


class Sphere(Forma):
    key: str
    it: str
    field: str
    pure: bool = forse()


class ForgeMetaSpellOrigins(Forma):
    key: str
    name: str
    text: str
    skill: bool


class ForgeMetaMetamagic(Forma):
    key: str
    name: str
    en: str
    lv: int
    text: str


class ForgeMetaSphereMeta(Forma):
    name: str
    text: str


class ForgeMetaZones(Forma):
    key: str
    name: str
    plus: str = forse()
    minus: str = forse()


class ForgeMetaLeyLines(Forma):
    v: int
    name: str
    surge: int


class God(Forma):
    """`domain_root` = il dominio da cui il suo deriva per primo (D152: «Luce» per Solaria, che ha «Sole»)."""
    key: str
    name: str
    domain: str
    domain_root: str
    epithet: str
    sphere: str
    tone: str
    affine: list[str]
    vows: list[str]


class ForgeMetaNatures(Forma):
    key: str
    name: str
    text: str
    base: tuple[float, float] = forse()


class ForgeMetaAgainst(Forma):
    key: str
    name: str
    text: str
    from_text: bool = forse()


class ForgeMetaMagiaRegole(Forma):
    lancio_divisore: int
    combinazione_tempo: float
    ricarica_divisore: int
    ricarica_minima: int
    zona_sintonia: int


type ForgeKind = Literal[*forge.KINDS]


class ForgeMetaKinds(Forma):
    key: ForgeKind
    label: str


class ForgeRarity(Forma):
    """`key` = la forma per i colori; `chiave` = la chiave della scala, quella che si salva (D68: le creature di un
    incontro)."""
    name: str
    key: str
    chiave: str
    grade: int
    weapon_base: tuple[int, int | None]


class ForgeChar(Forma):
    id: int
    name: str
    level: int
    classe: str
    exp_pct: int


class ForgePng(Forma):
    """D512: un PNG dell'archivio che il wizard Incontro può far combattere (D508)."""
    id: int
    nome: str
    alias: list[str]
    level: int


class ForgeMetaKnownTitles(Forma):
    name: str
    rarity: str


class ForgeOggettiCategorie(Forma):
    id: int
    nome: str
    genitori: list[int]
    archiviata: bool


class ForgeOggettiStatistiche(Forma):
    id: int
    codice: str
    nome: str


class ForgeOggetti(Forma):
    """Il wizard Oggetto (oggetti, pacchetto C): fra che cosa sceglie, per id."""
    categorie: list[ForgeOggettiCategorie]
    slot: list[SlotDef]
    statistiche: list[ForgeOggettiStatistiche]
    quantita_max: int
    copie_max: int


class ForgeConcedibiliAbilita(Forma):
    id: int
    nome: str
    tipo: str
    x: int
    archiviata: bool
    lingua: bool


class ForgeConcedibiliOggetti(Forma):
    id: int
    nome: str
    archiviata: bool


class ForgeConcedibili(Forma):
    """D357: le abilità (con `lingua` = della categoria «Lingua») e gli oggetti del catalogo; `lingua` = l'id della
    categoria delle lingue, null se non c'è."""
    abilita: list[ForgeConcedibiliAbilita]
    oggetti: list[ForgeConcedibiliOggetti]
    lingua: int | None


class ForgeMeta(Forma):
    stats: list[ForgeMetaStats]
    categorie_skill: list[ForgeCategoriaSkill]
    elenchi: ForgeElenchi
    weapon_grade_rows: list[ForgeMetaWeaponGradeRows]
    class_types: list[Opt]
    talent_levels: list[int]
    race_origins_extra: list[str]
    title_acq: dict[str, str]
    title_examples: dict[str, str]
    title_effects: list[str]
    sizes: list[ForgeMetaSizes]
    difficulty: list[ForgeMetaDifficulty]
    drop_kinds: list[ForgeMetaDropKinds]
    exp_modes: list[ExpMode]
    spheres: list[Sphere]
    spell_roles: list[str]
    spell_origins: list[ForgeMetaSpellOrigins]
    compat_notes: dict[str, str]
    metamagic: list[ForgeMetaMetamagic]
    sphere_meta: dict[str, ForgeMetaSphereMeta]
    sphere_meta_lv: int
    zones: list[ForgeMetaZones]
    ley_lines: list[ForgeMetaLeyLines]
    gods: list[God]
    natures: list[ForgeMetaNatures]
    against: list[ForgeMetaAgainst]
    spell_max_level: int
    magia_regole: ForgeMetaMagiaRegole = forse("D461: i numeri delle regole della magia che i testi d'aiuto della "
                                               "Forgia citano")
    kinds: list[ForgeMetaKinds]
    steps: dict[str, list[str]]
    rarities: list[ForgeRarity]
    bestiario: list[SpecieProposta] = campo("D68: ciò che ogni specie del Bestiario propone a una riga di creature "
                                            "di un incontro")
    roman: list[str]
    grades: list[str]
    stat_codes: list[str]
    characters: list[ForgeChar]
    gruppo: list[int] = forse("D502: gli id dei PG del gruppo (o di quelli al tavolo, D406), per «Tutto il gruppo» "
                              "del wizard Incontro")
    png: list[ForgePng] = forse("D512: i PNG dell'archivio per il wizard Incontro; `nome` come lo vede il Master "
                                "(«Merren (Merrow)»), `alias` per la ricerca")
    known_titles: list[ForgeMetaKnownTitles]
    classes: list[str]
    races: list[str]
    kingdoms: list[str]
    session: int
    assignable: list[ForgeKind]
    oggetti: ForgeOggetti = forse("Il wizard Oggetto (assente nella modalità dimostrativa)")
    concedibili: ForgeConcedibili = forse("D357: ciò che i wizard Classe, Razza e Titolo concedono, per id (assente "
                                          "nella modalità dimostrativa)")
    mech: MechVocabulary = forse("Vocabolario della meccanica strutturata (passo Meccanica): assente nella modalità "
                                 "demo")


# Bozza libera di un wizard (campi del modulo).
type Draft = dict[str, Any]


class ExpRow(Forma):
    id: int
    name: str
    level: int
    exp_pct: int
    full: float
    pct: float
    after_level: int
    after_exp: float
    ups: int


class EncounterClosed(Forma):
    mode: ExpMode
    at: str
    session: int
    text: str
    results: list[ExpRow]


class ForgeEntry(Forma):
    id: int
    kind: ForgeKind
    name: str
    summary: str
    data: Draft
    assigned_to: int | None
    assigned_name: str | None
    npc_id: int | None
    abilita_id: int | None = forse("Skill, incantesimi e miracoli: la definizione nel catalogo delle abilità (Mondo "
                                   "→ Abilità).")
    oggetto_id: int | None = forse("Oggetti (pacchetto C): la definizione nel catalogo degli oggetti (Mondo → "
                                   "Catalogo → Oggetti).")
    closed: EncounterClosed | None
    session: int | None
    created_at: str
    titolo_id: int | None
    classe_id: int | None
    razza_id: int | None


type Computed = dict[str, Any]


class ForgePreview(Forma):
    kind: ForgeKind
    steps: list[str]
    first_bad: int
    computed: Computed


class DropRow(Forma):
    from_: int = campo(alias="from")
    to: int
    what: str
    rarity: str
    categoria_id: int | None = forse("D535: la categoria di bottino (un profilo di prima non la ha)")


class DropProfileMats(Forma):
    name: str
    qty: int
    rarity: str


class DropProfile(Forma):
    kind: str
    text: str
    top: str
    rows: list[DropRow]
    rolls: int
    corone: int
    scellini: int
    mats: list[DropProfileMats]


class BoardCampaign(Forma):
    name: str
    session: int
    master_name: str


class BoardPcRisorse(Forma):
    id: int
    codice: str
    cur: float
    max: int


class BoardPcStatus(Forma):
    id: int | None
    nome: str
    polarita: Polarita
    durata_s: int | None
    turni: int
    stack: int
    visibile: bool


class BoardPc(Forma):
    id: int
    name: str
    classe: str
    owner_name: str
    level: int
    exp_pct: float
    power_rank: str
    resources: dict[str, float]
    maxes: dict[str, int]
    dead: bool
    risorse: list[BoardPcRisorse] = campo("le risorse che possiede, per id del catalogo: per la rettifica del "
                                          "Master (D225)")
    status: list[BoardPcStatus] = campo("gli status che ha addosso, anche quelli nascosti al giocatore (`visibile: "
                                        "false`)")
    presente: bool


class BoardEncounterLive(Forma):
    active: bool = forse()
    turn: int = forse()


class LiveCreature(Forma):
    name: str
    count: int
    rarity: str
    level: int


class EsemplareIncontro(Forma):
    """Un esemplare nato all'«Avvia» dell'incontro (D234): la sua vita e le risorse per la rettifica del Master (D225)."""
    id: int
    nome: str
    specie: str
    livello: int
    viva: bool
    hp: int
    hp_max: int
    risorse: list[BoardPcRisorse]


class BoardEncounter(ForgeEntry):
    live: BoardEncounterLive
    creatures: list[LiveCreature]
    esemplari: list[EsemplareIncontro] = campo("vuoto finché l'incontro non è stato avviato")


class BoardLog(Forma):
    at: str
    text: str
    entry_id: int
    kind: ForgeKind


class Board(Forma):
    campaign: BoardCampaign | None
    party: list[BoardPc]
    npcs: list[Npc]
    encounters: list[BoardEncounter]
    active_encounter_id: int | None
    library: list[ForgeEntry]
    counts: dict[str, int]
    log: list[BoardLog]


class AssignPreviewLines(Forma):
    code: str
    missing: bool
    delta: int
    before: int = forse()
    after: int = forse()
    total_before: int = forse()
    total_after: int = forse()


class AssignPreview(Forma):
    error: str
    issues: list[str]
    replaces: str | None
    unmet: list[str] = forse()
    info: list[str] = forse("Solo da leggere: il grado del PG nelle sfere dell'incantesimo. Non blocca nulla e non "
                            "chiede di forzare.")
    lines: list[AssignPreviewLines]


class RestEsitoRested(Forma):
    id: int
    name: str
    tipo: str


class RestEsitoPersonaggiScatti(Forma):
    nome: str
    scatti: int
    hp: float
    nascosto: bool


class RestEsitoPersonaggi(Forma):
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
    tolti: list[str]


class RestEsito(Forma):
    """Esito del «Riposo del gruppo» (D56): come «Il tempo passa», più gli status che il riposo ha tolto a ognuno."""
    rested: list[RestEsitoRested]
    secondi: int
    fermata: TempoFermato | None = campo("D719: perché il riposo è stato interrotto")
    contesto: Breve
    personaggi: list[RestEsitoPersonaggi]
