"""Mappa dei legami (alla «relationship map» di Vampire: the Masquerade): frecce con un tipo e una nota fra PG,
PNG e persone scritte a mano.

- Ogni giocatore compone la mappa del proprio PG: i legami che scrive stanno nella sua mappa (`char_id`).
  Può collegare qualsiasi PG, i PNG che già conosce (compaiono in un legame che vede) e le persone che scrive lui.
- Un legame è di chi lo prova (D370): lo vedono solo chi l'ha scritto (il PG nella cui mappa sta) e il Master, anche
  quando punta al PG di un altro giocatore. Il Master lo **rivela** a PG scelti ("alcuni", `visibile_a` nelle rotte);
  a tutti insieme no. La mappa completa è solo del Master. Dal passo 4 di D354 (D373, revisione 0083) chi vede un
  legame o un segreto lo dice la visione (app/visione.py): le rotte scrivono e leggono righe del Master; l'autore
  ne è parte.
- I segreti (verità dietro un legame) stanno a parte: tabella SegretoLegame e rotte /api/legami/segreti
  (routers/segreti.py), solo Master. Qui la mappa li mostra a chi li conosce.
- Il Master collega una persona scritta da un giocatore a un PNG dell'archivio (o ne crea uno al volo): per il Master
  diventa quel PNG, il giocatore continua a vederla come nodo a sé con il nome che le ha dato (nulla trapela).
- Ogni utente può ridisporre i nodi: la disposizione è salvata per lui e per quella vista (MappaDisposizione).

Un nodo sparito (PG eliminato, persona cancellata) toglie dalla vista i legami che lo toccano."""
import functools
import hashlib
import math
import re
import threading
from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from .. import accesso, classi
from .. import regni as RG
from .. import visione as V
from ..auth import current_user
from ..db import get_db
from ..models import (Character, Legame, Possedimento, Regno, Voce, LegamiImpostazioni, MappaDisposizione, MappaPersona, Npc, SegretoLegame, User,
                      Visione)
from .journal import _clean_text

router = APIRouter(prefix="/api/legami", tags=["legami"])

# Tipi di base: tipo → (etichetta, tono). Il tono dà il colore della freccia. Il Master li rinomina, li nasconde e ne
# aggiunge altri dalla finestra «Mappa dei legami» (LegamiImpostazioni, routers/legami_gestione.py).
TIPI_BASE: dict[str, tuple[str, str]] = {
    "famiglia": ("Famiglia", "positivo"),
    "amore": ("Amore", "positivo"),
    "amicizia": ("Amicizia", "positivo"),
    "alleanza": ("Alleanza", "positivo"),
    "mentore": ("Mentore di", "positivo"),  # da → a: «da» fa da mentore ad «a» (si legge «Kelvin → Mentore di → Eric»)
    "conoscenza": ("Conoscenza", "neutro"),
    "lavoro": ("Lavoro", "neutro"),
    "debito": ("Debito / favore", "teso"),
    "rivalita": ("Rivalità", "teso"),
    "ostilita": ("Ostilità", "negativo"),
    "paura": ("Paura", "negativo"),
}
TONI = ("positivo", "neutro", "teso", "negativo")
Tipo = Annotated[str, Field(pattern=r"^[a-z0-9_]{1,20}$")]   # chiave di un tipo: esistenza e «nascosto» li controlla tipo_ok
Visibilita = Literal["nessuno", "alcuni"]  # D370: niente «tutti»

MAX_LEGAMI_PG = 200      # per mappa di un PG
MAX_LEGAMI_MASTER = 2000
MAX_PERSONE_PG = 60
MAX_PERSONE_MASTER = 300
MAX_POSIZIONI = 600
NOTA_MAX = 300
NOME_MAX = 60
# Controllo e inserimento sotto lo stesso lucchetto: due richieste in parallelo non scavalcano tetti e doppioni
# (un solo processo uvicorn, come per il resto dell'app)
_SCRIVI = threading.Lock()


def in_fila(f):
    @functools.wraps(f)
    def g(*a, **k):
        with _SCRIVI:
            return f(*a, **k)
    return g


_KEY = re.compile(r"^(pg|png|per|org|pos):([1-9][0-9]{0,9})$", re.ASCII)   # solo cifre ASCII: «per:1٠» non è «per:10»
_VISTA = re.compile(r"^(master|come:[1-9][0-9]{0,9}|pg:[1-9][0-9]{0,9})$", re.ASCII)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def riga(v: str) -> str:
    return " ".join(_clean_text(v).split())


def testo(v: str) -> str:
    return "\n".join(" ".join(r.split()) for r in _clean_text(v).split("\n")).strip()


def ids(v: list[int]) -> list[int]:
    return sorted({i for i in v if isinstance(i, int) and 0 < i < 2 ** 62})


def impostazioni(db: Session) -> LegamiImpostazioni:
    """La riga delle impostazioni; se non c'è ancora, quella predefinita (non salvata)."""
    return db.get(LegamiImpostazioni, 1) or LegamiImpostazioni(id=1, tipi=[])


def tipi(db: Session, imp: LegamiImpostazioni | None = None) -> dict[str, dict]:
    """Tipi di legame in ordine: {key: {label, tono, nascosto, base}}. Le voci salvate dal Master prima, poi i tipi di
    base che non ha ancora toccato. Voci rovinate si saltano."""
    imp = imp or impostazioni(db)
    out: dict[str, dict] = {}
    for t in imp.tipi or []:
        if not isinstance(t, dict):
            continue
        k, label, tono = t.get("key"), t.get("label"), t.get("tono")
        if not isinstance(k, str) or not re.fullmatch(r"[a-z0-9_]{1,20}", k, re.ASCII) or k in out:
            continue
        if not isinstance(label, str) or not label.strip() or tono not in TONI:
            continue
        out[k] = {"label": label[:30], "tono": tono, "nascosto": bool(t.get("nascosto")), "base": k in TIPI_BASE}
    for k, (label, tono) in TIPI_BASE.items():
        out.setdefault(k, {"label": label, "tono": tono, "nascosto": False, "base": True})
    return out


def tipi_out(t: dict[str, dict]) -> list[dict]:
    return [{"key": k, "label": v["label"], "tono": v["tono"], "nascosto": v["nascosto"]} for k, v in t.items()]


def tipo_ok(t: dict[str, dict], key: str, gia: str | None = None) -> str:
    """Un tipo nuovo per un legame o un segreto: deve esistere e non essere nascosto (salvo che fosse già quello)."""
    if key not in t or (t[key]["nascosto"] and key != gia):
        raise HTTPException(422, "Tipo di legame sconosciuto o nascosto dal Master.")
    return key


_SOLO_MASTER_VIS = "Chi vede un legame lo decide il Master."


# ---------------- schemi ----------------
class LegameIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    char_id: int | None = None      # giocatore: il PG nella cui mappa scrive (obbligatorio); Master: facoltativo
    da: str = Field(max_length=30)
    a: str = Field(max_length=30)
    tipo: Tipo
    nota: str = Field("", max_length=NOTA_MAX)
    reciproco: bool = False
    visibilita: Visibilita | None = None          # solo Master; un legame nasce "nessuno" (D370)
    visibile_a: list[int] | None = Field(None, max_length=50)
    _n = field_validator("nota")(testo)

    @field_validator("visibile_a")
    @classmethod
    def _v(cls, v: list[int] | None) -> list[int] | None:
        return None if v is None else ids(v)


class LegamePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int | None = None
    da: str | None = Field(None, max_length=30)
    a: str | None = Field(None, max_length=30)
    tipo: Tipo | None = None
    nota: str | None = Field(None, max_length=NOTA_MAX)
    reciproco: bool | None = None
    visibilita: Visibilita | None = None          # solo Master
    visibile_a: list[int] | None = Field(None, max_length=50)

    @field_validator("nota")
    @classmethod
    def _n(cls, v: str | None) -> str | None:
        return None if v is None else testo(v)

    @field_validator("visibile_a")
    @classmethod
    def _v(cls, v: list[int] | None) -> list[int] | None:
        return None if v is None else ids(v)


class PersonaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    char_id: int | None = None
    nome: str = Field(min_length=1, max_length=NOME_MAX)
    nota: str = Field("", max_length=NOTA_MAX)
    _r = field_validator("nome")(riga)
    _n = field_validator("nota")(testo)


class PersonaPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int | None = None
    nome: str | None = Field(None, min_length=1, max_length=NOME_MAX)
    nota: str | None = Field(None, max_length=NOTA_MAX)
    npc_id: int | None = None       # solo Master: collega a un PNG
    scollega: bool = False          # solo Master: toglie il collegamento al PNG

    @field_validator("nome")
    @classmethod
    def _r(cls, v: str | None) -> str | None:
        return None if v is None else riga(v)

    @field_validator("nota")
    @classmethod
    def _n(cls, v: str | None) -> str | None:
        return None if v is None else testo(v)


class PngIn(BaseModel):
    """PNG creato al volo dalla mappa (solo Master): finisce nell'archivio come PNG scritto a mano."""
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=100)
    ruolo: str = Field("", max_length=200)
    luogo: str = Field("", max_length=200)
    nota: str = Field("", max_length=NOTA_MAX)
    _r = field_validator("nome", "ruolo", "luogo")(riga)
    _n = field_validator("nota")(testo)


class DisposizioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vista: str = Field(max_length=40)
    pos: dict[str, dict[str, float]] = Field(default_factory=dict)


# ---------------- contesto ----------------
class Ctx:
    """Tutto quello che serve per una vista: PG, PNG, persone, legami e segreti della campagna."""

    def __init__(self, db: Session):
        self.db = db
        self._lettori: dict[int, V.Lettore] = {}
        self.pg = {c.id: c for c in db.scalars(select(Character)).unique()}
        self.classi = classi.nomi_attuali(db)  # la classe attuale di ogni PG, letta dal catalogo (passo 11)
        self.png = {n.id: n for n in db.scalars(select(Npc))}
        self.per = {p.id: p for p in db.scalars(select(MappaPersona))}
        # D496: anche organizzazioni (regni compresi) e possedimenti sono capi di un legame
        self.org = {r.voce_id: r for r in db.scalars(select(Regno)).unique()}
        self.pos = {p.id: p for p in db.scalars(select(Possedimento))}
        self._ignoti: dict[int, dict[int, str]] = {}
        self._nomi: dict = {}
        self.legami = list(db.scalars(select(Legame).order_by(Legame.id)))
        self.segreti = {s.legame_id: s for s in db.scalars(select(SegretoLegame))}
        self.imp = impostazioni(db)
        self.tipi = tipi(db, self.imp)

    def lettore(self, viewer: int) -> V.Lettore:
        """La visione del PG che guarda (D373), letta una volta."""
        if viewer not in self._lettori:
            self._lettori[viewer] = V.Lettore(self.db, self.pg.get(viewer) or self.db.get(Character, viewer))
        return self._lettori[viewer]

    def nome_png(self, n: Npc, viewer: int | None) -> str:
        """D508: il nome del PNG come lo vede chi guarda (app/png_nomi.py): il Master tutti i nomi, il PG quelli che
        conosce, «Merrow (Merren)»."""
        from .. import png_nomi
        k = ("nomi", viewer)
        if k not in self._nomi:
            self._nomi[k] = (png_nomi.Nomi(self.db, master=True) if viewer is None
                             else png_nomi.Nomi(self.db, self.pg.get(viewer) or self.db.get(Character, viewer)))
        return self._nomi[k](n)

    def ignoti(self, viewer: int | None) -> dict[int, str]:
        """D489: i regni nascosti che il PG che guarda non conosce (al Master nessuno): nella mappa sono «????»."""
        if viewer is None:
            return {}
        if viewer not in self._ignoti:
            self._ignoti[viewer] = RG.ignoti_a(self.db, [self.pg.get(viewer) or self.db.get(Character, viewer)])
        return self._ignoti[viewer]

    def tipo_nome(self, voce_id: int | None) -> str:
        v = self.db.get(Voce, voce_id) if voce_id else None
        return v.nome if v else ""

    def rivelati(self, dat) -> list[int]:
        """I PG a cui il Master l'ha rivelato (una riga sua, D373): per le rotte del Master."""
        col = Visione.di_legame_id if isinstance(dat, Legame) else Visione.di_segreto_id
        return sorted(self.db.scalars(select(Visione.pg_id).where(
            col == dat.id, Visione.fonte == V.MASTER, Visione.campo == "", Visione.pg_id.is_not(None),
            Visione.grado >= V.ESATTO)))

    def rivela_a(self, dat, quali: list[int]) -> None:
        """Il Master lo rivela esattamente a quei PG (D370, D373): toglie le sue righe sugli altri PG, scrive le nuove."""
        quali = set(quali)
        col = Visione.di_legame_id if isinstance(dat, Legame) else Visione.di_segreto_id
        for r in list(self.db.scalars(select(Visione).where(col == dat.id, Visione.fonte == V.MASTER,
                                                            Visione.pg_id.is_not(None)))):
            if r.pg_id not in quali:
                self.db.delete(r)
        for pid in sorted(quali):
            if pid in self.pg:
                V.rivela(self.db, self.pg[pid], dat, "", V.ESATTO)
        self.db.flush()
        self._lettori.clear()

    def esiste(self, key: str) -> bool:
        m = _KEY.match(key or "")
        if not m:
            return False
        t, i = m.group(1), int(m.group(2))
        return i in {"pg": self.pg, "png": self.png, "per": self.per, "org": self.org, "pos": self.pos}[t]

    def canon(self, key: str, viewer: int | None) -> str:
        """Persona collegata a un PNG → quel PNG, ma solo per il Master. Il giocatore continua a vedere la sua
        persona come nodo a sé: se diventasse il PNG, da chiave, nome e legami capirebbe chi è."""
        if key.startswith("per:") and viewer is None:
            p = self.per.get(int(key[4:]))
            if p and p.npc_id in self.png:
                return f"png:{p.npc_id}"
        return key


def _vede(ctx: Ctx, l: Legame, viewer: int) -> bool:
    """D373: la visione del PG che guarda (l'autore ne è parte, gli altri con una riga del Master)."""
    return ctx.lettore(viewer).conosce(l)


def sa_segreto(ctx: Ctx, s: SegretoLegame, viewer: int | None) -> bool:
    return viewer is None or ctx.lettore(viewer).conosce(s)


def attivi(ctx: Ctx) -> list[Legame]:
    return [l for l in ctx.legami if ctx.esiste(l.da) and ctx.esiste(l.a)
            and (l.char_id is None or l.char_id in ctx.pg)]


def visibili(ctx: Ctx, viewer: int | None) -> list[Legame]:
    tutti = attivi(ctx)
    return tutti if viewer is None else [l for l in tutti if _vede(ctx, l, viewer)]


def png_noti(ctx: Ctx, viewer: int, tipo: str = "png") -> set[int]:
    """PNG (o organizzazioni, possedimenti: `tipo`) che il PG conosce: compaiono in un legame che vede."""
    out = set()
    for l in visibili(ctx, viewer):
        for k in (l.da, l.a):
            if k.startswith(f"{tipo}:"):
                out.add(int(k.split(":")[1]))
    return out


def nodo(ctx: Ctx, key: str, viewer: int | None) -> dict:
    t, i = key.split(":")
    i = int(i)
    if t == "pg":
        c = ctx.pg[i]
        # ai giocatori niente classe e livello degli altri PG (non vedono le loro schede): solo chi lo gioca
        info = (ctx.classi.get(i, ""), f"Liv. {c.level}") if viewer is None or viewer == i else ()
        sotto = " · ".join(x for x in (*info, c.owner.display_name if c.owner else "") if x)
        return {"key": key, "tipo": "pg", "id": i, "nome": c.name, "sotto": sotto, "mio": viewer == i,
                "morto": bool(c.death)}
    if t == "png":
        n = ctx.png[i]
        sotto = " · ".join(x for x in (n.role, n.place) if x) if viewer is None else ""
        vivo = ((n.scheda or {}).get("stato") or {}) if isinstance(n.scheda, dict) else {}
        # la morte di un PNG la sa il Master: ai giocatori non la dice la mappa
        morto = viewer is None and isinstance(vivo, dict) and any(isinstance(s, dict) and s.get("vivo") is False for s in vivo.values())
        g = gettone(n)
        out = {"key": key, "tipo": "png", "id": i, "nome": ctx.nome_png(n, viewer), "sotto": sotto, "mio": False, "morto": morto,
               "gettone": g[0] if g else None}
        if viewer is None:
            out["alias"] = [{"id": p.id, "nome": p.nome, "scritta_da": ctx.pg[p.char_id].name if p.char_id in ctx.pg else "Master"}
                            for p in ctx.per.values() if p.npc_id == i]
        return out
    if t == "org":
        r = ctx.org[i]
        ignoto = i in ctx.ignoti(viewer)
        archiviata = r.voce.stato == "archiviata"
        sotto = "" if ignoto else " · ".join(
            x for x in (ctx.tipo_nome(r.tipo_id), "archiviata" if archiviata and viewer is None else "") if x)
        return {"key": key, "tipo": "org", "id": i, "nome": RG.SEGNAPOSTO if ignoto else r.voce.nome, "sotto": sotto,
                "mio": False, "morto": archiviata and viewer is None}
    if t == "pos":
        p = ctx.pos[i]
        return {"key": key, "tipo": "pos", "id": i, "nome": p.nome, "sotto": ctx.tipo_nome(p.tipo_id), "mio": False,
                "morto": False}
    p = ctx.per[i]
    chi = ctx.pg[p.char_id].name if p.char_id in ctx.pg else "Master"
    out = {"key": key, "tipo": "persona", "id": i, "nome": p.nome, "sotto": p.nota[:120], "mio": False, "morto": False,
           "scritta_da": chi, "char_id": p.char_id, "version": p.version}
    if viewer is None:
        out["npc_id"] = p.npc_id if p.npc_id in ctx.png else None
    return out


def segreto_out(ctx: Ctx, s: SegretoLegame, master: bool) -> dict:
    out = {"id": s.id, "legame_id": s.legame_id, "tipo": s.tipo, "nota": s.nota, "version": s.version}
    if master:
        out["rivelato_a"] = ctx.rivelati(s)
    return out


def legame_out(ctx: Ctx, l: Legame, viewer: int | None, user: User) -> dict:
    autore = ctx.pg[l.char_id].name if l.char_id in ctx.pg else "Master"
    master = user.role == "master" and viewer is None
    out = {
        "id": l.id, "da": ctx.canon(l.da, viewer), "a": ctx.canon(l.a, viewer), "tipo": l.tipo, "nota": l.nota,
        "reciproco": l.reciproco, "char_id": l.char_id, "autore": autore,
        "mio": master or (l.char_id is not None and l.char_id == viewer),
        "visibilita": "nessuno", "visibile_a": [],
        "segreto": None, "scoperto": False, "version": l.version, "updated_at": l.updated_at,
    }
    if master:
        out["visibile_a"] = ctx.rivelati(l)
        out["visibilita"] = "alcuni" if out["visibile_a"] else "nessuno"
    s = ctx.segreti.get(l.id)
    if s and sa_segreto(ctx, s, viewer):
        out["segreto"] = segreto_out(ctx, s, master)
        out["scoperto"] = viewer is not None
    return out


def chiave_vista(viewer: int | None, anteprima: bool) -> str:
    return "master" if viewer is None else (f"come:{viewer}" if anteprima else f"pg:{viewer}")


def vista(ctx: Ctx, viewer: int | None, user: User, db: Session, anteprima: bool = False) -> dict:
    legami = visibili(ctx, viewer)
    keys: list[str] = []

    def add(k: str):
        if k not in keys:
            keys.append(k)

    if viewer is not None:
        add(f"pg:{viewer}")
    out_l = []
    for l in legami:
        o = legame_out(ctx, l, viewer, user)
        if o["da"] == o["a"]:
            continue   # persona collegata al PNG con cui era già legata: la freccia diventerebbe un cappio
        add(o["da"])
        add(o["a"])
        out_l.append(o)
    # Le persone scritte dal PG compaiono nella sua mappa anche senza legami (appena create). Il Master le trova nel
    # riquadro «Persone scritte dai giocatori» (e nelle scelte): nella sua mappa solo chi ha legami.
    if viewer is not None:
        for p in ctx.per.values():
            if p.char_id == viewer:
                add(f"per:{p.id}")
    nodi = [nodo(ctx, k, viewer) for k in keys]
    if viewer is None:
        scelte = [f"pg:{i}" for i in ctx.pg] + [f"png:{i}" for i in ctx.png] + \
                 [f"per:{p.id}" for p in ctx.per.values() if p.npc_id not in ctx.png] + \
                 [f"org:{i}" for i, r in ctx.org.items() if r.voce.stato != "archiviata"] + [f"pos:{i}" for i in ctx.pos]
    else:
        noti = png_noti(ctx, viewer)
        scelte = [f"pg:{i}" for i in ctx.pg] + [f"png:{i}" for i in sorted(noti)] + \
                 [f"per:{p.id}" for p in ctx.per.values() if p.char_id == viewer] + \
                 [f"org:{i}" for i in sorted(png_noti(ctx, viewer, "org"))] + [f"pos:{i}" for i in sorted(png_noti(ctx, viewer, "pos"))]
    scelte_out = []
    for k in scelte:
        n = nodo(ctx, k, viewer)
        scelte_out.append({"key": n["key"], "tipo": n["tipo"], "nome": n["nome"], "sotto": n["sotto"] if n["tipo"] != "persona" else ""})
    chiave = chiave_vista(viewer, anteprima)
    disp = db.scalar(select(MappaDisposizione).where(MappaDisposizione.user_id == user.id, MappaDisposizione.chiave == chiave))
    return {
        "vista": "master" if viewer is None else "giocatore",
        "pg": viewer,
        "anteprima": anteprima,
        "tipi": tipi_out(ctx.tipi),
        "nodi": nodi,
        "legami": out_l,
        "scelte": scelte_out,
        "pg_tutti": [{"id": c.id, "nome": c.name} for c in ctx.pg.values()],
        "png_tutti": [{"id": n.id, "nome": n.name} for n in ctx.png.values()] if viewer is None else [],
        "da_collegare": [nodo(ctx, f"per:{p.id}", None) for p in ctx.per.values()
                         if p.char_id is not None and p.npc_id not in ctx.png] if viewer is None else [],
        "chiave_disposizione": chiave,
        "disposizione": (disp.pos if disp else {}) or {},
    }


def mio_pg(db: Session, user: User, char_id: int | None) -> int:
    if char_id is None:
        raise HTTPException(422, "Scegli il personaggio di cui stai scrivendo la mappa.")
    return accesso.mio_pg(db, user, char_id).id


def scrittore(db: Session, user: User, char_id: int | None) -> int | None:
    """Chi scrive: il PG del giocatore. Il Master scrive legami suoi (None), oppure nella mappa di un PG se lo indica
    (serve ad «Annulla» dopo aver tolto per errore il legame di un giocatore)."""
    if user.role == "master":
        if char_id is None:
            return None
        if accesso.per_id(db, Character, char_id) is None:
            raise HTTPException(404, "Personaggio non trovato.")
        return char_id
    return mio_pg(db, user, char_id)


def controlla_capi(ctx: Ctx, autore: int | None, da: str, a: str) -> tuple[str, str]:
    da, a = (da or "").strip(), (a or "").strip()
    noti = png_noti(ctx, autore) if autore is not None else set()
    for k in (da, a):
        ok = ctx.esiste(k)
        if ok and autore is not None:
            # al giocatore lo stesso messaggio per «non c'è» e «non lo conosci»: niente indovinelli sugli id
            t, i = k.split(":")
            ok = t == "pg" or (t == "png" and int(i) in noti) or (t == "per" and ctx.per[int(i)].char_id == autore) or \
                (t in ("org", "pos") and int(i) in png_noti(ctx, autore, t))
        if not ok:
            raise HTTPException(422, "Non trovo una delle due persone nella tua mappa: ricarica la pagina. "
                                     "Chi non conosci ancora lo aggiungi come «persona nuova».")
    if ctx.canon(da, autore) == ctx.canon(a, autore):
        raise HTTPException(422, "Un legame unisce due persone diverse.")
    return da, a


def pg_validi(ctx: Ctx, lista: list[int]) -> list[int]:
    return [i for i in lista if i in ctx.pg]


def _uguale(ctx: Ctx, autore: int | None, da: str, a: str, tipo: str, escludi: int | None = None) -> bool:
    for l in ctx.legami:
        if l.id != escludi and l.char_id == autore and l.tipo == tipo and {l.da, l.a} == {da, a}:
            return True
    return False


def _applica_visibilita(ctx: Ctx, l: Legame, vis: str | None, quali: list[int] | None) -> None:
    """D370, D373: «nessuno» toglie le righe del Master sui PG; «alcuni» le scrive esattamente per quei PG."""
    if vis is None and quali is None:
        return
    prima = ctx.rivelati(l)
    vis = vis if vis is not None else ("alcuni" if prima else "nessuno")
    lista = pg_validi(ctx, quali) if quali is not None else prima
    if vis != "alcuni":
        lista = []
    elif not lista:
        raise HTTPException(422, "Con «Alcuni» spunta almeno un personaggio che lo vede.")
    ctx.rivela_a(l, lista)


def togli_legami(db: Session, cond) -> None:
    """Toglie legami e i loro segreti."""
    lid = list(db.scalars(select(Legame.id).where(cond)))
    if lid:
        db.execute(delete(SegretoLegame).where(SegretoLegame.legame_id.in_(lid)))
        db.execute(delete(Legame).where(Legame.id.in_(lid)))


# ---------------- per il diario ----------------
_IMG = re.compile(r"data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+")


def gettone(n: Npc) -> tuple[str, str] | None:
    """Gettone del PNG: l'immagine principale del ritratto (sezione PNG). → (versione, data URL) o None.
    La versione cambia quando cambia l'immagine: il browser la tiene in memoria finché resta uguale."""
    r = (n.scheda or {}).get("ritratto") if isinstance(n.scheda, dict) else None
    imm = [i for i in ((r or {}).get("immagini") or []) if isinstance(i, dict)] if isinstance(r, dict) else []
    i = next((x for x in imm if x.get("principale")), imm[0] if imm else None)
    src = str((i or {}).get("src") or "")
    if not src or len(src) > 400_000 or not _IMG.fullmatch(src):
        return None
    return hashlib.sha1(src.encode()).hexdigest()[:12], src


def nodi_noti(db: Session, user: User, char_id: int | None) -> list[dict]:
    """Nodi PNG e persone che l'utente può citare nel diario: quelli della mappa del PG (il Master: tutti)."""
    ctx = Ctx(db)
    if user.role == "master" and char_id is None:
        keys = [f"png:{i}" for i in ctx.png] + [f"per:{i}" for i in ctx.per]
        return [nodo(ctx, k, None) for k in keys]
    if char_id is None:
        return []
    if user.role == "master":
        return [n for n in vista(ctx, char_id, user, db)["nodi"] if n["tipo"] != "pg"]
    return [n for n in vista(ctx, mio_pg(db, user, char_id), user, db)["nodi"] if n["tipo"] != "pg"]


# ---------------- rotte ----------------
@router.get("")
def mappa(char_id: int | None = Query(None), come: int | None = Query(None),
          user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Giocatore: la mappa del suo PG `char_id`. Master: tutto, oppure `come` = come la vede quel PG."""
    ctx = Ctx(db)
    if user.role == "master":
        if come is not None:
            if come not in ctx.pg:
                raise HTTPException(404, "Personaggio non trovato.")
            out = vista(ctx, come, user, db, anteprima=True)
            for l in out["legami"]:
                l["mio"] = False   # anteprima: si guarda, non si tocca
            return out
        return vista(ctx, None, user, db)
    if char_id is None:
        mine = [c.id for c in ctx.pg.values() if accesso.e_suo(user, c)]
        if not mine:
            return {"vista": "giocatore", "pg": None, "anteprima": False, "tipi": tipi_out(ctx.tipi), "nodi": [], "legami": [],
                    "scelte": [], "pg_tutti": [], "png_tutti": [], "da_collegare": [], "chiave_disposizione": "",
                    "disposizione": {}}
        char_id = mine[0]
    return vista(ctx, mio_pg(db, user, char_id), user, db)


@router.get("/gettoni")
def gettoni(keys: str = Query(..., max_length=2000), char_id: int | None = Query(None), come: int | None = Query(None),
            user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Immagini dei gettoni dei PNG chiesti (`keys` = "png:1,png:4", al più 60) → {key: data URL}.
    Il giocatore riceve solo quelli dei PNG nella mappa del suo PG; quelli senza ritratto non compaiono."""
    chieste = [k for k in dict.fromkeys(x.strip() for x in keys.split(",")) if _KEY.match(k) and k.startswith("png:")][:60]
    ctx = Ctx(db)
    if user.role == "master" and come is None:
        visibili_k = set(chieste)
    else:
        viewer = come if user.role == "master" else mio_pg(db, user, char_id)
        if viewer not in ctx.pg:
            raise HTTPException(404, "Personaggio non trovato.")
        visibili_k = {n["key"] for n in vista(ctx, viewer, user, db)["nodi"]}
    out = {}
    for k in chieste:
        n = ctx.png.get(int(k[4:]))
        g = gettone(n) if n is not None and k in visibili_k else None
        if g:
            out[k] = g[1]
    return out


@router.post("", status_code=201)
@in_fila
def crea(data: LegameIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "master" and (data.visibilita is not None or data.visibile_a is not None):
        raise HTTPException(403, _SOLO_MASTER_VIS)
    autore = scrittore(db, user, data.char_id)
    ctx = Ctx(db)
    da, a = controlla_capi(ctx, autore, data.da, data.a)
    tipo_ok(ctx.tipi, data.tipo)
    quanti = sum(1 for l in ctx.legami if l.char_id == autore)
    if quanti >= (MAX_LEGAMI_MASTER if autore is None else MAX_LEGAMI_PG):
        raise HTTPException(422, "La mappa è piena: togli qualche legame vecchio prima di aggiungerne.")
    if _uguale(ctx, autore, da, a, data.tipo):
        raise HTTPException(409, "Questo legame c'è già: modificalo invece di aggiungerne un altro.")
    l = Legame(char_id=autore, autore_id=user.id, da=da, a=a, tipo=data.tipo, nota=data.nota, reciproco=data.reciproco,
               created_at=now(), updated_at=now())
    db.add(l)
    db.flush()
    # D370: un legame nasce visibile solo all'autore e al Master; il Master può rivelarlo subito a PG scelti
    _applica_visibilita(ctx, l, data.visibilita or "nessuno", data.visibile_a)
    db.commit()
    ctx.legami.append(l)
    return legame_out(ctx, l, None if user.role == "master" else autore, user)


def legame_mio(db: Session, user: User, legame_id: int) -> Legame:
    l = db.get(Legame, legame_id) if 0 < legame_id < 2 ** 62 else None
    if l is None:
        raise HTTPException(404, "Legame non trovato.")
    if user.role != "master":
        if not accesso.e_suo(user, db.get(Character, l.char_id) if l.char_id is not None else None):
            raise HTTPException(404, "Legame non trovato.")
    return l


@router.patch("/{legame_id}")
@in_fila
def modifica(legame_id: int, data: LegamePatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    l = legame_mio(db, user, legame_id)
    if user.role != "master" and (data.visibilita is not None or data.visibile_a is not None):
        raise HTTPException(403, _SOLO_MASTER_VIS)
    if data.version is not None and data.version != l.version:
        raise HTTPException(409, "Questo legame è stato cambiato altrove: ricarica la mappa.")
    ctx = Ctx(db)
    autore = l.char_id
    if data.da is not None or data.a is not None:
        l.da, l.a = controlla_capi(ctx, autore, data.da if data.da is not None else l.da, data.a if data.a is not None else l.a)
    if data.tipo is not None:
        l.tipo = tipo_ok(ctx.tipi, data.tipo, gia=l.tipo)
    if _uguale(ctx, autore, l.da, l.a, l.tipo, escludi=l.id):
        raise HTTPException(409, "Questo legame c'è già: modificalo invece di aggiungerne un altro.")
    if data.nota is not None:
        l.nota = data.nota
    if data.reciproco is not None:
        l.reciproco = data.reciproco
    _applica_visibilita(ctx, l, data.visibilita, data.visibile_a)
    l.updated_at = now()
    db.commit()
    return legame_out(Ctx(db), l, None if user.role == "master" else autore, user)


@router.delete("/{legame_id}", status_code=204)
@in_fila
def elimina(legame_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    l = legame_mio(db, user, legame_id)
    togli_legami(db, Legame.id == l.id)
    db.commit()
    return Response(status_code=204)


@router.put("/disposizione", status_code=204)
def salva_disposizione(data: DisposizioneIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Posizioni dei nodi trascinati a mano, per chi guarda e per quella vista. `pos` vuoto = rimetti in ordine."""
    if not _VISTA.match(data.vista):
        raise HTTPException(422, "Vista non valida.")
    if user.role != "master" and not data.vista.startswith("pg:"):
        raise HTTPException(403, "Vista non valida.")
    if data.vista.startswith("pg:") and user.role != "master":
        mio_pg(db, user, int(data.vista[3:]))
    if len(data.pos) > MAX_POSIZIONI:
        raise HTTPException(422, "Troppi nodi.")
    pos = {}
    for k, p in data.pos.items():
        x, y = p.get("x"), p.get("y")
        if not _KEY.match(k) or x is None or y is None or not all(math.isfinite(v) and abs(v) < 1e6 for v in (x, y)):
            raise HTTPException(422, "Posizione non valida.")
        pos[k] = {"x": round(x, 1), "y": round(y, 1)}
    d = db.scalar(select(MappaDisposizione).where(MappaDisposizione.user_id == user.id, MappaDisposizione.chiave == data.vista))
    if d is None:
        d = MappaDisposizione(user_id=user.id, chiave=data.vista)
        db.add(d)
    d.pos, d.updated_at = pos, now()
    db.commit()
    return Response(status_code=204)


@router.post("/png", status_code=201)
def nuovo_png(data: PngIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """PNG nuovo creato sul momento dalla mappa (solo Master). Va nell'archivio come PNG scritto a mano."""
    if user.role != "master":
        raise HTTPException(403, "Solo il Master crea PNG.")
    if not data.nome:
        raise HTTPException(422, "Dai un nome al PNG.")
    n = Npc(name=data.nome, role=data.ruolo, place=data.luogo, knows=data.nota, history=[])
    db.add(n)
    db.commit()
    return nodo(Ctx(db), f"png:{n.id}", None)


@router.post("/persone", status_code=201)
@in_fila
def nuova_persona(data: PersonaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    autore = scrittore(db, user, data.char_id)
    if not data.nome:
        raise HTTPException(422, "Dai un nome alla persona.")
    gia = list(db.scalars(select(MappaPersona).where(
        MappaPersona.char_id == autore if autore is not None else MappaPersona.char_id.is_(None))))
    if len(gia) >= (MAX_PERSONE_MASTER if autore is None else MAX_PERSONE_PG):
        raise HTTPException(422, "Hai già scritto troppe persone: unisci o togli quelle che non servono.")
    if any(p.nome.lower() == data.nome.lower() for p in gia):
        raise HTTPException(409, f"«{data.nome}» c'è già nella mappa.")
    p = MappaPersona(char_id=autore, nome=data.nome, nota=data.nota, created_at=now())
    db.add(p)
    db.commit()
    return nodo(Ctx(db), f"per:{p.id}", autore)


def persona_mia(db: Session, user: User, pid: int) -> MappaPersona:
    p = db.get(MappaPersona, pid) if 0 < pid < 2 ** 62 else None
    if p is None:
        raise HTTPException(404, "Persona non trovata.")
    if user.role != "master":
        if not accesso.e_suo(user, db.get(Character, p.char_id) if p.char_id is not None else None):
            raise HTTPException(404, "Persona non trovata.")
    return p


@router.patch("/persone/{pid}")
@in_fila
def modifica_persona(pid: int, data: PersonaPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = persona_mia(db, user, pid)
    if data.version is not None and data.version != p.version:
        raise HTTPException(409, "Questa persona è stata cambiata altrove: ricarica la mappa.")
    if data.nome is not None:
        if not data.nome:
            raise HTTPException(422, "Dai un nome alla persona.")
        gia = db.scalars(select(MappaPersona).where(MappaPersona.id != p.id, MappaPersona.char_id == p.char_id
                         if p.char_id is not None else MappaPersona.char_id.is_(None)))
        if any(x.nome.lower() == data.nome.lower() for x in gia):
            raise HTTPException(409, f"«{data.nome}» c'è già nella mappa.")
        p.nome = data.nome
    if data.nota is not None:
        p.nota = data.nota
    if data.npc_id is not None or data.scollega:
        if user.role != "master":
            raise HTTPException(403, "Solo il Master collega una persona a un PNG.")
        if data.scollega:
            p.npc_id = None
        else:
            if not (0 < data.npc_id < 2 ** 62) or db.get(Npc, data.npc_id) is None:
                raise HTTPException(404, "PNG non trovato.")
            p.npc_id = data.npc_id
    db.commit()
    return nodo(Ctx(db), f"per:{p.id}", None if user.role == "master" else p.char_id)


@router.post("/persone/{pid}/png", status_code=201)
@in_fila
def persona_in_png(pid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master trasforma la persona scritta da un giocatore in un PNG dell'archivio (stesso nome e nota) e ce la
    collega. Il giocatore non vede differenze."""
    if user.role != "master":
        raise HTTPException(403, "Solo il Master crea PNG.")
    p = persona_mia(db, user, pid)
    if p.npc_id is not None and db.get(Npc, p.npc_id) is not None:
        raise HTTPException(409, "Questa persona è già collegata a un PNG.")
    n = Npc(name=p.nome[:100], knows=p.nota, history=[])
    db.add(n)
    db.flush()
    p.npc_id = n.id
    db.commit()
    return nodo(Ctx(db), f"png:{n.id}", None)


@router.delete("/persone/{pid}", status_code=204)
@in_fila
def elimina_persona(pid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = persona_mia(db, user, pid)
    key = f"per:{p.id}"
    togli_legami(db, or_(Legame.da == key, Legame.a == key))
    db.delete(p)
    db.commit()
    return Response(status_code=204)
