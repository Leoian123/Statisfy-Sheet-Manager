"""Schemi Pydantic per i corpi delle richieste (le risposte sono dict costruiti in serialize.py)."""
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import mech as MECH


# Tetti generici: oltre questi valori i numeri non hanno senso di gioco e gli interi non stanno in SQLite (int64)
MAX_LEVEL = 9999
MAX_AMOUNT = 10 ** 9


class LoginIn(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=256)


class StatRowIn(BaseModel):
    model_config = ConfigDict(extra="ignore")
    code: str
    name: str = ""
    kind: Literal["base", "avanzata"] = "base"
    iniziale: float = 0
    creazione: float = 0
    investiti: float = 0
    levelup: float = 0
    altro: float = 0
    titoli: float = 0
    oggetti: float = 0  # calcolata dal server; dalla revisione 0049 nessun oggetto la riempie (pacchetto B)
    note: str | None = None


class PreviewIn(BaseModel):
    """L'anteprima dei numeri di una scheda (creazione guidata, level up). Non porta oggetti: `inventory`,
    `item_bonus` ed `equip` rispondono 422 (D118). **D486:** `classe_id` (una classe che si sceglie alla creazione)
    calcola la scheda come nascerebbe con quella classe: ciò che la classe concede e la dotazione indossata (D485),
    così l'anteprima coincide con il PG creato."""
    model_config = ConfigDict(extra="forbid")
    stats: list[StatRowIn] = Field(max_length=100)
    magia: dict[str, int] | None = None
    classe_id: int | None = None
    # D504: con `pg_id` l'anteprima è la scheda intera del PG (oggetti, status, titoli) con i punti investiti mandati
    pg_id: int | None = None


class CreationStats(BaseModel):
    STR: int
    DEX: int
    VIT: int
    INT: int


class CharacterCreate(BaseModel):
    """`classe_id` = l'id di una classe del catalogo che si può scegliere alla creazione (`GET /api/classi/creazione`)."""
    name: str
    classe_id: int
    stats: CreationStats
    regno_id: int  # D291: il regno di partenza, per id, fra quelli di `GET /api/regni/partenza`
    owner_id: int | None = None


ProfileText = Annotated[str, Field(max_length=2000)]
PROFILE_KEYS = ("eta", "sesso", "patria", "alleanze", "capelli", "occhi", "abbigliamento", "segni", "statura")


class Profile(BaseModel):
    """Profilo descrittivo del PG: solo testo, nessun effetto sulle regole. La razza non sta qui: è una voce del
    catalogo (`characters.razza_id`); il testo scritto prima del catalogo non c'è più (D107)."""
    model_config = ConfigDict(extra="forbid")
    eta: ProfileText = ""
    sesso: ProfileText = ""
    patria: ProfileText = ""
    alleanze: ProfileText = ""
    capelli: ProfileText = ""
    occhi: ProfileText = ""
    abbigliamento: ProfileText = ""
    segni: ProfileText = ""
    statura: ProfileText = ""


# Risorse attuali: {chiave: valore}, dove la chiave è il codice minuscolo di una risorsa che il personaggio possiede
# ("hp", "mp", "sp", "ki"…). Nessun elenco fisso: quali chiavi valgono lo dice il catalogo (app/risorse.py).
# Una risorsa assente resta quella salvata: chi cambia solo l'MP non riscrive HP magari vecchi di un'altra sessione
ResourceKey = Annotated[str, Field(pattern=r"^[a-z][a-z0-9]{0,9}$")]
Resources = Annotated[dict[ResourceKey, Annotated[float, Field(ge=0)] | None], Field(max_length=50)]


class CombatPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    position: str


# Campi modificabili dal player e dal solo master
PLAYER_FIELDS = {"resources", "combat"}
# D225: anche le risorse (`resources`): il giocatore non le cambia a mano, il Master le rettifica
MASTER_FIELDS = {"level", "exp_pct", "cittadinanza_id", "regno_di_partenza_id", "pvp", "profile", "stats", "resources"}
LOCKED_FIELDS = {"name", "id", "owner_id"}
# D107: i campi scritti sulla scheda prima del catalogo non esistono più. Chi li invia (Master o giocatore) riceve un
# 422 che dice dove si fa adesso la stessa cosa (routers/characters.py).
CAMPI_TOLTI = {"titles": "i titoli si danno e si tolgono dal catalogo (Titoli, sulla scheda)",
               # D398 (revisione 0098): il nucleo magico è una skill del catalogo, con i suoi gradi
               "magia": "il nucleo magico è una skill del catalogo (Abilità, sulla scheda): il suo grado abbassa il "
                        "divisore magico, e un talento affine la concede o le aggiunge gradi",
               "talents": "i talenti si danno e si tolgono dal catalogo (Talenti, sulla scheda)",
               "skills": "le abilità si danno dal catalogo (Abilità, sulla scheda)",
               "active_skills": "le abilità si danno dal catalogo (Abilità, sulla scheda)",
               "classe": "la classe si dà e si toglie dal catalogo (Classi, sulla scheda)",
               # D161, D163 (revisione 0049): gli oggetti sono istanze di una definizione del catalogo, il denaro è un
               # oggetto con una quantità
               "inventory": "gli oggetti si danno e si spostano dal catalogo (Mondo → Catalogo → Oggetti)",
               "item_bonus": "ciò che un oggetto dà sta sulla sua definizione nel catalogo",
               "equip": "ciò che un oggetto dà sta sulla sua definizione nel catalogo",
               "corone": "il denaro è un oggetto del catalogo (Valori → Monete) con una quantità",
               "scellini": "il denaro è un oggetto del catalogo (Valori → Monete) con una quantità",
               # D244 (revisione 0060): le missioni sono entità, con obiettivi e finali
               "quests": "le missioni sono entità a parte (/api/missioni): il Master le apre e le assegna",
               # D291, D298 (revisione 0067): il regno è un'entità per id
               "regno": "il regno di partenza (`regno_di_partenza_id`) e la cittadinanza (`cittadinanza_id`) sono "
                        "regni per id (/api/regni)",
               # D330, D333 (revisione 0071): la gilda è un'appartenenza, la reputazione una riga per bersaglio
               "gilda": "la gilda è un'organizzazione di cui il PG è membro (/api/organizzazioni)",
               "reputation": "la reputazione è verso un PNG, un dio o un'organizzazione per id; la cambia il Master "
                             "con una rettifica (/api/reputazione)",
               # D341, D343 (revisione 0073): una maledizione è uno status del ramo «Maledizione» addosso al PG
               "curses": "una maledizione è uno status del ramo «Maledizione»: il Master la dà e la toglie come ogni "
                         "status (Plancia → Status addosso, o la tab Maledizioni della scheda); il catalogo degli "
                         "status è in Mondo → Catalogo → Status",
               # D344, D349 (revisione 0074): un famiglio è un esemplare di una specie del bestiario legato al PG; le
               # liste con «rimossi» (D35) finiscono con lui
               "pets": "un famiglio è un esemplare di una specie del bestiario legato al PG: il Master lo lega, lo "
                       "corregge e gli dà le abilità dalla tab Famigli della scheda (/api/famigli)",
               "rimossi": "la scheda non ha più liste di elementi: i famigli sono esemplari legati (/api/famigli)"}

# ---------- Elementi delle sezioni modificabili dal Master ----------
# extra="allow": i campi non previsti (es. slot, bonus e id degli oggetti dell'inventario MMORPG) restano intatti.
# Le regole di gioco (rarità, Gradi, tetti, codici) si controllano in rules.sheet_errors.

Pct = float | Literal["MAX"]
Name = Annotated[str, Field(min_length=1, max_length=120)]


class StatRowEdit(BaseModel):
    """Riga di statistica inviata dal Master. `total` è calcolato e viene ignorato; `oggetti` è calcolata
    dagli oggetti equipaggiati e non si può cambiare. Passo 9 (D21): `titoli` si calcola dai titoli posseduti: si
    accetta (la scheda la rimanda com'era) e si ignora, come la spiegazione `modificatori`."""
    model_config = ConfigDict(extra="forbid")
    code: str = Field(pattern=r"^[A-Z]{2,5}$")
    name: str = Field(min_length=1, max_length=40)
    kind: Literal["base", "avanzata"] = "avanzata"
    iniziale: float = 0
    creazione: float = 0
    investiti: float = 0
    levelup: float = 0
    altro: float = 0
    titoli: float = 0
    note: str | None = None
    oggetti: float | None = None
    total: float | None = None
    modificatori: dict[str, Any] | None = None


class _Item(BaseModel):
    model_config = ConfigDict(extra="allow")
    name: Name

    @model_validator(mode="after")
    def _mech(self):
        """`mech` (meccanica strutturata, facoltativa) deve essere valida: si salva normalizzata."""
        extra = self.model_extra or {}
        raw = extra.get("mech")
        if raw is None:
            return self
        m, errs = MECH.parse(raw)
        if errs:
            raise ValueError(f"Meccanica di «{self.name}»: " + "; ".join(errs[:3]))
        extra["mech"] = MECH.dump(m)
        return self



class CharacterPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resources: Resources | None = None
    combat: CombatPatch | None = None
    level: int | None = Field(None, ge=1, le=MAX_LEVEL)
    exp_pct: float | None = Field(None, ge=0, le=100)
    # D291, D298: regni per id; null = nessuno (si applicano anche vuoti: routers/characters.py)
    cittadinanza_id: int | None = None
    regno_di_partenza_id: int | None = None
    pvp: Literal["Bianco", "Grigio", "Rosso"] | None = None
    profile: Profile | None = None
    stats: list[StatRowEdit] | None = None


class DistributeIn(BaseModel):
    alloc: dict[str, int]


class DeathIn(BaseModel):
    hubris: bool = False
    respawn: Literal["checkpoint", "here"] = "checkpoint"


Trust = Literal["Scarso", "Neutrale", "Buono", "Eccellente"]


def _nome_pieno(v: str | None) -> str | None:
    """Nome con gli spazi compattati; vuoto (anche solo spazi) non è un nome."""
    if v is None:
        return v
    v = " ".join(v.split())
    if not v:
        raise ValueError("il nome non può essere vuoto")
    return v


class NpcCreate(BaseModel):
    """`razza_id` = una razza del catalogo; oppure `razza_nome` = creazione al volo (D6): la razza con quel nome, e
    se non c'è nasce come abbozzo. Il testo `race` di prima non c'è più (D107)."""
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    _nome = field_validator("name")(_nome_pieno)
    level: int = Field(1, ge=1)
    razza_id: int | None = None
    razza_nome: str | None = Field(None, min_length=1, max_length=120)
    place: str = ""
    role: str = ""
    trust: Trust = "Neutrale"
    knows: str = ""
    debts: str = ""
    last: str = ""
    secret: str = ""


class NpcPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(None, min_length=1, max_length=100)
    _nome = field_validator("name")(_nome_pieno)
    level: int | None = Field(None, ge=1)
    place: str | None = None
    role: str | None = None
    trust: Trust | None = None
    knows: str | None = None
    debts: str | None = None
    last: str | None = None
    secret: str | None = None
    possedimento_id: int | None = None  # D496: dove sta; null esplicito = in nessun possedimento


class InteractionIn(BaseModel):
    text: str = Field(min_length=1)


class IssuePatch(BaseModel):
    resolved: bool | None = None
    decision: str | None = None

