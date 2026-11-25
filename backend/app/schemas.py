"""Schemi Pydantic per i corpi delle richieste (le risposte sono dict costruiti in serialize.py)."""
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import mech as MECH


# Tetti generici: oltre questi valori i numeri non hanno senso di gioco e gli interi non stanno in SQLite (int64)
MAX_LEVEL = 9999
MAX_AMOUNT = 10 ** 9
MAX_COINS = 10 ** 12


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
    oggetti: float = 0  # calcolata dal server: in /preview vale solo se non si passa `inventory`
    note: str | None = None


class PreviewIn(BaseModel):
    stats: list[StatRowIn] = Field(max_length=100)
    item_bonus: dict[str, float] | None = None
    equip: dict[str, float] | None = None
    magia: dict[str, int] | None = None
    inventory: list[dict[str, Any]] | None = Field(None, max_length=2000)  # se presente, l'equipaggiato ricalcola Oggetti/equip/bonus
    # Creazione guidata: aggiunge l'equipaggiamento iniziale della classe (l'id di una classe del catalogo che si
    # può scegliere alla creazione), indossato come alla creazione del PG
    classe_id: int | None = None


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
    regno_id: str
    owner_id: int | None = None


class Gilda(BaseModel):
    nome: str = ""
    ruolo: str = ""


ProfileText = Annotated[str, Field(max_length=2000)]
PROFILE_KEYS = ("razza", "eta", "sesso", "patria", "alleanze", "capelli", "occhi", "abbigliamento", "segni", "statura")


class Profile(BaseModel):
    """Profilo descrittivo del PG: solo testo, nessun effetto sulle regole. `razza` è il testo scritto prima del
    catalogo delle razze (passo 11): dato di prima, non si modifica più; la razza è `characters.razza_id`."""
    model_config = ConfigDict(extra="forbid")
    razza: ProfileText = ""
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


class Equip(BaseModel):
    difesa: float = 0
    difesaMagica: float = 0
    blocco: float = 0


class Magia(BaseModel):
    nucleo: int = Field(0, ge=0)
    talenti: int = Field(0, ge=0)


class CombatPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    position: str


# Campi modificabili dal player e dal solo master
PLAYER_FIELDS = {"resources", "combat"}
MASTER_FIELDS = {"level", "exp_pct", "regno", "pvp", "gilda", "profile", "corone", "scellini", "stats", "item_bonus", "equip",
                 "magia", "titles", "skills", "active_skills", "talents", "inventory", "pets", "curses", "quests",
                 "reputation", "rimossi", "classe"}
LOCKED_FIELDS = {"name", "id", "owner_id"}
# Passo 11 (D59): `classe` è il testo scritto prima del catalogo delle classi. Sta fra i campi del Master solo perché
# il giocatore riceva il 403 di ogni campo non suo; al Master la modifica è rifiutata (422) da routers/characters.py.

# ---------- Elementi delle sezioni modificabili dal Master ----------
# extra="allow": i campi non previsti (es. slot, bonus e id degli oggetti dell'inventario MMORPG) restano intatti.
# Le regole di gioco (rarità, Gradi, tetti, codici) si controllano in rules.sheet_errors.

Pct = float | Literal["MAX"]
ListField = Literal["titles", "skills", "active_skills", "talents", "inventory", "pets", "curses", "quests", "reputation"]
Name = Annotated[str, Field(min_length=1, max_length=120)]


class StatRowEdit(BaseModel):
    """Riga di statistica inviata dal Master. `total` è calcolato e viene ignorato; `oggetti` è calcolata
    dagli oggetti equipaggiati e non si può cambiare. Passo 9 (D21): `titoli` si calcola dai titoli posseduti e
    `titoli_vecchi` è il dato di prima, solo da leggere: si accettano (la scheda li rimanda com'erano) e si ignorano,
    come la spiegazione `modificatori`."""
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
    titoli_vecchi: float | None = None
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


class TitleIn(_Item):
    rarity: str
    bonus: dict[str, float] = Field(default_factory=dict)


class SkillIn(_Item):
    lvl: int
    pct: Pct = 0
    type: str = ""
    passive: str | None = None


class ActiveSkillIn(_Item):
    effect: str = ""
    lvl: int = 1
    pct: Pct = 0
    cost: str = ""
    cd: int = Field(0, ge=0)


class TalentIn(_Item):
    rarity: str
    origin: str = ""
    effect: str = ""


class InventoryItemIn(_Item):
    rarity: str
    type: str = ""
    stats: str | dict[str, float] | None = ""
    qty: int = Field(1, ge=0)
    weight: float = Field(0, ge=0)


class PetSkillIn(_Item):
    lvl: int
    pct: Pct = 0


class PetIn(_Item):
    species: str = ""
    lvl: int = Field(1, ge=1)
    passive: str = ""
    skills: list[PetSkillIn] = Field(default_factory=list)


class CurseIn(_Item):
    desc: str = ""
    bonus: str = ""
    malus: str = ""


class QuestIn(_Item):
    progress: str = ""
    reward: str = ""
    rarity: str = ""


class ReputationIn(BaseModel):
    model_config = ConfigDict(extra="allow")
    scope: str = ""
    target: Name
    value: float = 0
    range: float = Field(0, ge=0)
    label: str = ""


class CharacterPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resources: Resources | None = None
    combat: CombatPatch | None = None
    level: int | None = Field(None, ge=1, le=MAX_LEVEL)
    exp_pct: float | None = Field(None, ge=0, le=100)
    regno: str | None = None
    pvp: Literal["Bianco", "Grigio", "Rosso"] | None = None
    gilda: Gilda | None = None
    profile: Profile | None = None
    corone: int | None = Field(None, ge=0, le=MAX_COINS)
    scellini: int | None = Field(None, ge=0, le=MAX_COINS)
    stats: list[StatRowEdit] | None = None
    item_bonus: dict[str, float] | None = None
    equip: Equip | None = None
    magia: Magia | None = None
    titles: list[TitleIn] | None = None
    skills: list[SkillIn] | None = None
    active_skills: list[ActiveSkillIn] | None = None
    talents: list[TalentIn] | None = None
    inventory: list[InventoryItemIn] | None = None
    pets: list[PetIn] | None = None
    curses: list[CurseIn] | None = None
    quests: list[QuestIn] | None = None
    reputation: list[ReputationIn] | None = None
    # Id degli elementi da togliere da una lista inviata (D35): una lista più corta senza «rimossi» è rifiutata
    rimossi: dict[ListField, list[Annotated[str, Field(min_length=1, max_length=40)]]] | None = None


SlotKey = Literal["testa", "collo", "spalle", "mantello", "torso", "polsi", "mani", "cintura", "gambe", "piedi",
                  "anello1", "anello2", "ninnolo1", "ninnolo2", "manoPrincipale", "manoSecondaria"]


class EquipIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: str = Field(min_length=1)
    slot: SlotKey | None = None


class UnequipIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slot: SlotKey


class MoveSlotIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    from_slot: SlotKey
    to_slot: SlotKey


class DistributeIn(BaseModel):
    alloc: dict[str, int]


class CombatActionIn(BaseModel):
    # spend / restore: spendi o ripristina una risorsa posseduta, indicata con `risorsa_id` (id del catalogo).
    # restore: recupero relativo fino al massimo, non registrato (i +/- della plancia), calcolato sul valore salvato.
    # Le forme «spend_mp», «restore_ki» (codice della risorsa nel tipo) restano accettate: routers/combat.py le
    # risolve nell'id.
    type: Annotated[str, Field(pattern=r"^(damage|heal|spend|restore|(spend|restore)_[a-z][a-z0-9]{0,9})$")]
    risorsa_id: int | None = None
    amount: int = Field(gt=0, le=MAX_AMOUNT)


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
    se non c'è nasce come abbozzo. Il testo `race` di prima non si scrive più (passo 11)."""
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


class InteractionIn(BaseModel):
    text: str = Field(min_length=1)


class IssuePatch(BaseModel):
    resolved: bool | None = None
    decision: str | None = None


class QuestAssign(BaseModel):
    """PG a cui è assegnata una quest della campagna (passo 0c): id, mai nomi."""
    model_config = ConfigDict(extra="forbid")
    pg_ids: list[int] = Field(default_factory=list, max_length=50)
