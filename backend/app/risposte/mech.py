"""La meccanica di un'abilità e il vocabolario del suo editor (app/mech.py)."""
from __future__ import annotations

from typing import Literal

from .. import mech, status
from .base import Forma, campo, forse

type MechKind = Literal[*mech.KINDS]


class MechCost(Forma):
    """`risorsa`: codice di una risorsa del catalogo (MP, KI…: l'elenco arriva dal server in
    `MechVocabulary.resources`), oppure "stack" (stack di uno status) o "cariche"."""
    risorsa: str
    valore: float
    per: Literal["lancio", "turno"] = forse()
    status: str = forse()


# Le unità di una ricarica (D73): i turni di scontro oppure tempo di gioco, anche molto lungo. Tutte si contano
# sul tempo di gioco che passa per il personaggio, mai sull'ora reale.
type MechCdUnit = Literal[*mech.CD_UNITS]


class MechCooldown(Forma):
    valore: int
    unita: MechCdUnit


class MechUsi(Forma):
    n: float
    per: Literal["scontro", "giorno"]


type MechTiming = Literal[*mech.TIMINGS]

type MechActionSlot = Literal[*mech.ACTIONS]

type MechDuration = Literal[*mech.DURATIONS]


class MechDurata(Forma):
    tipo: MechDuration
    turni: int = forse()
    interrompibile: bool = forse()


type MechEvent = Literal[*mech.EVENTS]


class MechTrigger(Forma):
    evento: MechEvent
    chi: Literal["se", "bersaglio"] = forse()
    abilita: str = forse()
    soglia: float = forse()


# `pet` (D378): i propri pet di chi agisce, le abilità di comando (D351).
type MechSide = Literal[*mech.SIDES]

type MechShape = Literal[*mech.SHAPES]

type MechReach = Literal[*mech.REACH]


class MechTarget(Forma):
    lato: MechSide
    forma: MechShape
    n: int = forse()
    raggio: float = forse()
    calo: float = forse()
    portata: MechReach = forse()


type MechOp = Literal[*mech.OPS]


class MechApplication(Forma):
    """*L'applicazione di uno status in una meccanica** (D4, D131): la forma comune di ogni veicolo (`Applicazione` del
    catalogo degli status). Lo status è il suo id (D4, D356). La durata è in secondi (`durata_s`, un turno = 6),
    `perenne` o `finche_origine` (D124); nessuna = la durata suggerita dello status."""
    status_id: str | int
    durata_s: int | None = forse()
    perenne: bool = forse()
    finche_origine: bool = forse()
    stack: int = forse()
    valore: float = forse()
    probabilita: float = forse()


class MechAction(Forma):
    op: MechOp
    status: str = forse()
    stack: int = forse()
    turni: int = forse()
    stat: str = forse()
    valore: float = forse()
    pct: float = forse()
    applicazione: MechApplication = forse("status_applica (D131): status, durata, stack, intensità e probabilità "
                                          "stanno qui, nella forma comune")
    risorsa: str = forse("op «risorsa»: codice minuscolo di una risorsa del catalogo (\"mp\", \"ki\"…)")
    modo: str = forse()
    nome: str = forse()
    hp: float = forse()
    eccesso_scudo: bool = forse()
    polarita: Literal["", "buono", "cattivo"] = forse()
    testo: str = forse()


# "potenza": nei miracoli e negli effetti che una passiva aggiunge a un miracolo in uso (D199), `pct% × potenza`
# con `pct` = 100 se non indicato; potenza = `(1 + c × (grado − 1)) × (a + b × Fede)` (D16, D27, D67).
type MechBase = Literal[*mech.FORMULA_BASES]


class MechFormula(Forma):
    base: MechBase
    min: float = forse()
    max: float = forse()
    dadi: str = forse()
    pct: float = forse()
    di: Literal["se", "bersaglio"] = forse()
    quale: Literal["max", "attuale", "mancante"] = forse()
    molt: Literal[*mech.MULTS] = forse()
    tipo: str = forse()
    penetrazione: float = forse()
    sfera: str = forse("molt «grado_sfera» (D63): di quale sfera si legge il grado (il nome o il codice; il server "
                       "lo salva per id). Vuota = l'unica sfera dell'incantesimo.")
    stat: str = forse("molt «statistica» (D193): la statistica di chi usa che la formula legge (il codice o il "
                      "nome; il server la salva per id) e il coefficiente (vuoto = 1): il valore si moltiplica per "
                      "coefficiente × statistica.")
    coeff: float = forse()
    voce: str = forse("base «voce_guadagno» (D634): la voce del guadagno di chi usa che la formula legge "
                      "(`voce:<id>`); il valore è 1 per ogni `ogni` interi, mai sotto `min` e, se c'è, mai sopra `max`.")
    ogni: float = forse()


class MechCondition(Forma):
    """Gli status in una meccanica si indicano **per id** (D1, D4, D356): `voce:<id>` nei campi `status` (azione,
    condizione, scaling, costo in stack, combo), l'id nell'applicazione. Un nome che il catalogo non ha (scritto
    prima) resta testo: l'editor lo segna da sostituire. Funzioni in lib/statusMech.ts."""
    soggetto: Literal["se", "bersaglio"]
    test: str
    status: str = forse()
    valore: float = forse()
    testo: str = forse()
    entro: int = forse()


class MechScaling(Forma):
    """`sfera`: solo con `da: "grado_sfera"` (D63), come in `MechFormula`."""
    da: str
    status: str = forse()
    evento: str = forse()
    sfera: str = forse()
    passo: float
    max: float = forse()


class MechEffect(Forma):
    trigger: MechTrigger
    bersaglio: MechTarget
    azione: MechAction
    formula: MechFormula | None = forse()
    condizioni: list[MechCondition] = forse()
    scaling: list[MechScaling] = forse()
    probabilita: float = forse()
    critico: float = forse()
    ritardo: int = forse()
    figli: list[MechEffect] = forse()


class MechInterazioni(Forma):
    dopo: str
    entro_turni: int
    consuma_status: str = forse()
    effetto: MechEffect


class MechRider(Forma):
    etichetta: str
    effetto: MechEffect | None = forse()
    grado: int = forse()


class Mech(Forma):
    v: Literal[1]
    tipo: MechKind
    costi: list[MechCost] = forse()
    cooldown: MechCooldown = forse()
    usi: MechUsi | None = forse()
    timing: MechTiming = forse()
    azione: MechActionSlot = forse()
    durata: MechDurata = forse()
    tiro_colpire: bool = forse()
    rischio: float = forse()
    etichette: list[str] = forse()
    effetti: list[MechEffect]
    interazioni: list[MechInterazioni] = forse()
    rider: list[MechRider] = forse()
    fusione: list[str] = forse()


class StatusMech(Forma):
    """Uno status che l'editor delle meccaniche può scegliere (`vocab.status.status`, chiave = l'id scritto come
    testo). `abbozzo` (D356): nato al volo dall'editor, da completare nel catalogo."""
    id: int
    nome: str
    alias: list[str] = forse()
    abbozzo: bool = forse()
    polarita: Literal[*status.POLARITA]
    desc: str
    mod: dict[str, bool] = forse()
    stack_max: int = forse()
    soglia: int = forse()
    diventa: str = forse()
    tipo: str = forse()
    negativo: bool = forse()


class MechVocabularyStatus(Forma):
    status: dict[str, StatusMech]
    modifiers: dict[str, str]


class VoceMech(Forma):
    """*D368: una voce che una meccanica indica**, nel vocabolario per id dell'editor (`vocab.voci`): il nome e gli
    altri nomi servono a mostrarla e a cercarla; `gruppo` raggruppa il menu; `abbozzo` = nata al volo, da
    completare."""
    nome: str
    alias: list[str] = forse()
    gruppo: str = forse()
    abbozzo: bool = forse()
    desc: str = forse()


# Le voci di un tipo: chiave = il riferimento **come si scrive nella meccanica** (`voce:<id>`, oppure il codice
# del motore: `fisico`, `precisione`, `attacco`). Funzioni pure in lib/vociMech.ts.
type CatalogoVoci = dict[str, VoceMech]


class VociMech(Forma):
    """Ogni tipo di voce che l'editor delle meccaniche sceglie per id (backend: `abilita.voci_editor`). Gli status
    hanno il loro (`status.status`, D356). `etichette` comprende le sfere e gli dei, che una meccanica usa anche
    come etichette."""
    tipi_danno: CatalogoVoci
    statistiche: CatalogoVoci
    stat_combattimento: CatalogoVoci
    sfere: CatalogoVoci
    risorse: CatalogoVoci
    abilita: CatalogoVoci
    specie: CatalogoVoci
    etichette: CatalogoVoci
    voci_guadagno: CatalogoVoci


class MechTemplateMiracolo(Forma):
    mech: Mech
    potenza_a: float
    potenza_b: float


class MechTemplate(Forma):
    """`miracolo`: lo stesso modello convertito per un miracolo (D27): i valori usano la base `potenza` e `potenza_a`,
    `potenza_b` sono i due numeri che lo riproducono. null = il modello non ha valori da convertire."""
    id: str
    cat: int
    gruppo: str
    nome: str
    desc: str
    mech: Mech
    miracolo: MechTemplateMiracolo | None = forse()


class MechVocabulary(Forma):
    """Vocabolario: chiave → etichetta italiana."""
    events: dict[str, str]
    reactive: list[MechEvent]
    sides: dict[str, str]
    shapes: dict[str, str]
    object_ops: list[MechOp] = campo("D714: ciò che si fa a un oggetto (lato «oggetto»)")
    reach: dict[str, str]
    ops: dict[str, str]
    bases: dict[str, str]
    mults: dict[str, str]
    damage_types: list[str]
    tests: dict[str, str]
    scales: dict[str, str]
    timings: dict[str, str]
    actions: dict[str, str]
    durations: dict[str, str]
    resources: dict[str, str]
    cd_units: dict[str, str]
    cd_max: int = forse()
    kinds: dict[str, str]
    max_effects: int
    turno_secondi: int = forse("D461: la durata di un turno di scontro, in secondi (la regola `turno_secondi`).")
    status: MechVocabularyStatus
    voci: VociMech = campo("D368: ogni altra voce, per id")
    templates: list[MechTemplate]
