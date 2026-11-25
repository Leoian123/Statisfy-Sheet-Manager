"""Le concessioni (passo 9 della migrazione a entità, docs/migrazione/SCHEMA.md §3.7b; D6, D9, D18).

È **il solo modulo che legge e scrive `concessione`**: un unico meccanismo per «una fonte concede un'entità». Le
fonti sono i titoli (passo 9), i talenti (passo 10, app/talenti.py), le classi e le razze (passo 11), ognuna
registrandosi con `registra_fonte`.

Una concessione è `{fonte_id, oggetto_id, modo, parametri}`, tutti id del catalogo:
- **`tratto`**: vale finché il personaggio possiede la fonte. Chi perde la fonte lo perde; ciò che cambi nella
  definizione vale subito per chi la possiede (D6: retroattivo).
- **`dotazione`**: ricevuta una volta, quando la fonte viene acquisita. Non si toglie perdendo la fonte e non si
  riassegna da sola: una dotazione aggiunta dopo non arriva a chi la fonte la ha già.

Che cosa si può concedere, e come si realizza:

| Oggetto | `tratto` | `dotazione` | `parametri` |
|---|---|---|---|
| un'**abilità** | il personaggio ne ha l'istanza (`pg_abilita`, segnata con `concessione_id`) finché possiede la fonte: `allinea` la crea e la toglie | `pg_abilita.dai`, una volta, se non la conosce già | `grado`: il grado di partenza |
| uno **status** | lo ha addosso finché possiede la fonte, **senza una riga**: si legge da qui (`status_di_tratto`) | `status_istanze.applica`, una volta, origine `sistema` | `stack`, `valore`; `durata_s` solo per la dotazione |

**Perché il tratto di un'abilità ha un'istanza.** Un'abilità si usa con la sua istanza: l'id serve alle ricariche,
allo storico d'uso, al paradigma, al diario (passo 7c). L'istanza non è una copia (non ha né nome né meccanica: tutto
si legge dal catalogo), ma è una riga, e quindi va tenuta allineata al possesso della fonte. Lo fa `allinea`, in un
punto solo, chiamato ogni volta che il possesso o le concessioni cambiano; se la concessione viene cancellata il
database toglie le sue istanze (ON DELETE CASCADE). Uno status di tratto, che non ha bisogno di un id, non ha righe.

Chi sa **chi possiede che cosa** si registra con `registra_fonte(tipo, possedute, possessori)`: questo modulo non
conosce le tabelle di possesso (`pg_titolo`, `pg_classe`, `razza_id`).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math
from typing import Any, Callable, Iterable, Literal, Mapping

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import pg_abilita as PA
from . import status_istanze as SI
from .models import _MODI_CONCESSIONE, Abilita, Character, Concessione, Npc, Status, Voce

Portatore = Character | Npc
MODI = _MODI_CONCESSIONE  # tratto, dotazione
NOMI_MODI = {"tratto": "finché lo possiede", "dotazione": "una volta, quando lo riceve"}
# I tipi di voce che si possono concedere oggi: ognuno ha la sua realizzazione qui sotto. Aggiungerne uno è scrivere
# quella realizzazione (un titolo che concede un altro titolo, un oggetto…).
OGGETTI = ("abilita", "status")
MAX_RIGHE = 50
GRADO_MAX = 99
_PARAMETRI = {"abilita": ("grado",), "status": ("stack", "valore", "durata_s")}


class ConcessioneNonValida(ValueError):
    """Concessione rifiutata: fonte, oggetto, modo o parametri non ammessi."""


class RigaIn(BaseModel):
    """Una concessione come la manda un editor. `id` = la riga che si sta correggendo; senza, è nuova."""
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    oggetto_id: int
    modo: Literal["tratto", "dotazione"]
    parametri: dict[str, Any] | None = None


def righe_di(dati: Iterable[RigaIn] | None) -> list[dict] | None:
    return None if dati is None else [r.model_dump() for r in dati]


# ---------------------------------------------------------------- chi possiede le fonti

# {tipo di voce della fonte: (possedute, possessori)}:
#   possedute(db, portatore) -> [{voce_id, tipo, nome, acquisito_at}]  le fonti di quel tipo che il portatore possiede
#   possessori(db, voce_id)  -> [portatori]                            chi possiede quella fonte
_FONTI: dict[str, tuple[Callable[[Session, Any], list[dict]], Callable[[Session, int], list]]] = {}


def registra_fonte(tipo: str, possedute: Callable[[Session, Any], list[dict]],
                   possessori: Callable[[Session, int], list]) -> None:
    _FONTI[tipo] = (possedute, possessori)


def _fonti_registrate() -> dict:
    from . import classi, razze, talenti, titoli  # noqa: F401  import locale: caricandosi si registrano come fonti
    return _FONTI


def possedute(db: Session, p: Portatore) -> list[dict]:
    """Tutte le fonti che il portatore possiede, di ogni tipo registrato, dalla più vecchia."""
    out = [v for fn, _ in _fonti_registrate().values() for v in fn(db, p)]
    return sorted(out, key=lambda v: (str(v.get("acquisito_at") or ""), v["voce_id"]))


# ---------------------------------------------------------------- validazione

def _intero(v, cosa: str, minimo: int, massimo: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= massimo:
        raise ConcessioneNonValida(f"Concessione: {cosa} è un numero intero da {minimo} a {massimo}.")
    return v


def _parametri(tipo: str, modo: str, grezzi: Any, a: Abilita | None) -> dict | None:
    """I parametri validati per quel tipo di oggetto: solo le chiavi previste, con valori sensati. Vuoti = None."""
    if grezzi is None or grezzi == {}:
        return None
    if not isinstance(grezzi, Mapping):
        raise ConcessioneNonValida("Concessione: i parametri sono un oggetto.")
    ammessi = _PARAMETRI[tipo]
    fuori = sorted(k for k in grezzi if k not in ammessi)
    if fuori:
        raise ConcessioneNonValida(f"Concessione: parametro non previsto ({', '.join(map(str, fuori))}). "
                                   f"Per questo tipo valgono: {', '.join(ammessi)}.")
    out: dict = {}
    if tipo == "abilita":
        if grezzi.get("grado") is not None:
            out["grado"] = _intero(grezzi["grado"], "il grado di partenza", 1, GRADO_MAX)
            if a is not None and out["grado"] > PA.x_di(a):
                raise ConcessioneNonValida(f"Concessione: il grado di partenza non supera il grado che chiude il ciclo "
                                           f"di «{a.voce.nome}» ({PA.x_di(a)}).")
    else:
        if grezzi.get("stack") is not None:
            out["stack"] = _intero(grezzi["stack"], "gli stack", 1, SI.STACK_MAX)
        if grezzi.get("valore") is not None:
            v = grezzi["valore"]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 1e9:
                raise ConcessioneNonValida("Concessione: l'intensità dello status è un numero.")
            out["valore"] = float(v)
        if grezzi.get("durata_s") is not None:
            if modo == "tratto":
                raise ConcessioneNonValida("Concessione: uno status posseduto come tratto non ha una durata: resta "
                                           "finché si possiede la fonte.")
            out["durata_s"] = _intero(grezzi["durata_s"], "la durata in secondi", 1, SI.MAX_SECONDI)
    return out or None


def _fonte(db: Session, fonte: Voce | int) -> Voce:
    v = fonte if isinstance(fonte, Voce) else db.get(Voce, fonte) if isinstance(fonte, int) else None
    if v is None:
        raise ConcessioneNonValida("La voce che concede non esiste.")
    if v.tipo not in _fonti_registrate():
        raise ConcessioneNonValida(f"Una voce di tipo «{v.tipo}» non concede nulla (oggi: {', '.join(_FONTI)}).")
    return v


def _valide(db: Session, fonte: Voce, righe: Any) -> list[dict]:
    if righe is None:
        return []
    if isinstance(righe, (str, bytes, Mapping)) or not isinstance(righe, Iterable):
        raise ConcessioneNonValida("Concessioni: un elenco.")
    righe = list(righe)
    if len(righe) > MAX_RIGHE:
        raise ConcessioneNonValida(f"Concessioni: al massimo {MAX_RIGHE} per fonte.")
    out, visti = [], set()
    for g in righe:
        if not isinstance(g, Mapping):
            raise ConcessioneNonValida("Concessione: un oggetto con ciò che si concede e come.")
        oid, modo = g.get("oggetto_id"), g.get("modo")
        if isinstance(oid, bool) or not isinstance(oid, int):
            raise ConcessioneNonValida("Concessione: ciò che si concede si indica con il suo id.")
        if modo not in MODI:
            raise ConcessioneNonValida(f"Concessione: il modo è uno fra {', '.join(MODI)}.")
        ogg = db.get(Voce, oid)
        if ogg is None or ogg.tipo not in OGGETTI:
            raise ConcessioneNonValida("Concessione: si concede un'abilità o uno status del catalogo.")
        if ogg.id == fonte.id:
            raise ConcessioneNonValida("Concessione: una voce non concede se stessa.")
        if oid in visti:
            raise ConcessioneNonValida(f"Concessioni: «{ogg.nome}» compare due volte. Tienine una sola.")
        visti.add(oid)
        if ogg.tipo == "abilita" and db.get(Abilita, oid) is None or ogg.tipo == "status" and db.get(Status, oid) is None:
            raise ConcessioneNonValida("Concessione: la voce indicata non è completa nel catalogo.")
        a = db.get(Abilita, oid) if ogg.tipo == "abilita" else None
        rid = g.get("id")
        out.append({"id": rid if isinstance(rid, int) and not isinstance(rid, bool) else None, "oggetto_id": oid,
                    "modo": modo, "parametri": _parametri(ogg.tipo, modo, g.get("parametri"), a)})
    return out


# ---------------------------------------------------------------- lettura

def _nomi(db: Session, ids: Iterable[int]) -> dict[int, Voce]:
    ids = set(ids)
    return {v.id: v for v in db.scalars(select(Voce).where(Voce.id.in_(ids)))} if ids else {}


def testo(r: Mapping) -> str:
    """Una concessione da leggere: «All In (attiva) finché lo possiede», «Spada (skill) al grado 3, una volta»."""
    tipo = r.get("oggetto_sottotipo") or r.get("oggetto_tipo") or ""
    par = r.get("parametri") or {}
    extra = []
    if par.get("grado"):
        extra.append(f"al grado {par['grado']}")
    if par.get("stack"):
        extra.append(f"{par['stack']} stack")
    if par.get("valore") is not None:
        extra.append(f"intensità {_n(par['valore'])}")
    if par.get("durata_s"):
        extra.append(f"per {par['durata_s']} s")
    return f"{r.get('oggetto') or 'voce'} ({tipo})" + (" " + ", ".join(extra) if extra else "") \
        + (" · finché lo possiede" if r.get("modo") == "tratto" else " · una volta")


def _n(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x).replace(".", ",")


def _out(c: Concessione, voci: Mapping[int, Voce]) -> dict:
    o = voci.get(c.oggetto_id)
    r = {"id": c.id, "fonte_id": c.fonte_id, "oggetto_id": c.oggetto_id, "oggetto": o.nome if o else None,
         "oggetto_tipo": o.tipo if o else None, "oggetto_sottotipo": (o.sottotipo or None) if o else None,
         "archiviato": bool(o and o.stato == "archiviata"), "modo": c.modo, "parametri": c.parametri or None}
    return {**r, "testo": testo(r)}


def di_fonti(db: Session, fonte_ids: Iterable[int] | None = None) -> dict[int, list[dict]]:
    """{id della fonte: [concessioni con i nomi]}: {id, fonte_id, oggetto_id, oggetto (nome), oggetto_tipo,
    oggetto_sottotipo, archiviato, modo, parametri, testo}. Senza indicare le fonti: tutte."""
    q = select(Concessione).order_by(Concessione.id)
    if fonte_ids is not None:
        ids = list(fonte_ids)
        if not ids:
            return {}
        q = q.where(Concessione.fonte_id.in_(ids))
    righe = list(db.scalars(q))
    voci = _nomi(db, {c.oggetto_id for c in righe})
    out: dict[int, list[dict]] = {}
    for c in righe:
        out.setdefault(c.fonte_id, []).append(_out(c, voci))
    return out


def fonti_di(db: Session, concessione_ids: Iterable[int]) -> dict[int, dict]:
    """{id della concessione: {concessione_id, fonte_id, fonte (nome), fonte_tipo}}: da dove viene un tratto."""
    ids = [i for i in concessione_ids if i is not None]
    if not ids:
        return {}
    righe = list(db.scalars(select(Concessione).where(Concessione.id.in_(ids))))
    voci = _nomi(db, {c.fonte_id for c in righe})
    return {c.id: {"concessione_id": c.id, "fonte_id": c.fonte_id, "fonte": voci[c.fonte_id].nome,
                   "fonte_tipo": voci[c.fonte_id].tipo} for c in righe if c.fonte_id in voci}


def per_editor(db: Session) -> dict:
    """Da dove un editor sceglie che cosa concedere: i modi e, dal catalogo, le abilità e gli status, per id.
    {modi: [{v, nome}], abilita: [{id, nome, tipo, x, archiviata}], status: [{id, nome, archiviata}]}"""
    ab = [{"id": v.id, "nome": v.nome, "tipo": v.sottotipo, "x": v.x_ciclo or 10, "archiviata": v.stato == "archiviata"}
          for v in db.scalars(select(Voce).join(Abilita, Abilita.voce_id == Voce.id).order_by(Voce.nome_norm))]
    st = [{"id": v.id, "nome": v.nome, "archiviata": v.stato == "archiviata"}
          for v in db.scalars(select(Voce).join(Status, Status.voce_id == Voce.id).order_by(Voce.nome_norm))]
    return {"modi": [{"v": m, "nome": NOMI_MODI[m]} for m in MODI], "abilita": ab, "status": st}


def _tratti(db: Session, p: Portatore, tipo: str) -> list[dict]:
    """Le concessioni in modo `tratto` delle fonti che il portatore possiede, il cui oggetto è di quel tipo:
    [{concessione_id, fonte_id, fonte, fonte_tipo, acquisito_at, oggetto_id, parametri}], dalla fonte più vecchia."""
    fonti = possedute(db, p)
    if not fonti:
        return []
    per_id = {f["voce_id"]: f for f in fonti}
    ordine = {f["voce_id"]: i for i, f in enumerate(fonti)}
    q = (select(Concessione).join(Voce, Voce.id == Concessione.oggetto_id)
         .where(Concessione.fonte_id.in_(per_id), Concessione.modo == "tratto", Voce.tipo == tipo))
    righe = sorted(db.scalars(q), key=lambda c: (ordine[c.fonte_id], c.id))
    return [{"concessione_id": c.id, "fonte_id": c.fonte_id, "fonte": per_id[c.fonte_id]["nome"],
             "fonte_tipo": per_id[c.fonte_id]["tipo"], "acquisito_at": per_id[c.fonte_id].get("acquisito_at") or "",
             "oggetto_id": c.oggetto_id, "parametri": c.parametri or {}} for c in righe]


def status_di_tratto(db: Session, p: Any) -> list[dict]:
    """**Gli status che il portatore ha come tratto**, calcolati adesso: nessuna riga li rappresenta. Uno stesso
    status concesso da due fonti compare una volta, dalla più vecchia.
    [{concessione_id, fonte_id, fonte, fonte_tipo, acquisito_at, status_id, stack, valore}]"""
    if not isinstance(p, (Character, Npc)):
        return []
    out, visti = [], set()
    for t in _tratti(db, p, "status"):
        if t["oggetto_id"] in visti:
            continue
        visti.add(t["oggetto_id"])
        par = t["parametri"]
        out.append({**{k: t[k] for k in ("concessione_id", "fonte_id", "fonte", "fonte_tipo", "acquisito_at")},
                    "status_id": t["oggetto_id"], "stack": int(par.get("stack") or 1),
                    "valore": float(par.get("valore") or 0)})
    return out


# ---------------------------------------------------------------- scrittura

def imposta(db: Session, fonte: Voce | int, righe: Any) -> list[str]:
    """Le concessioni di una fonte diventano esattamente `righe`: [{id?, oggetto_id, modo, parametri}]. Una riga
    indicata con il suo `id` resta quella e cambia; una senza nasce; quelle non più indicate spariscono.
    Poi i tratti si riallineano **per tutti quelli che possiedono la fonte** (D6: retroattivo): chi la possiede
    riceve le abilità di tratto nuove e perde quelle tolte. Le dotazioni no: non si riassegnano da sole.
    Ritorna ciò che il Master è bene sappia (un'abilità di tratto che a qualcuno non si è potuta dare)."""
    v = _fonte(db, fonte)
    volute = _valide(db, v, righe)
    attuali = {c.id: c for c in db.scalars(select(Concessione).where(Concessione.fonte_id == v.id).order_by(Concessione.id))}
    tenute: set[int] = set()
    for r in volute:
        c = attuali.get(r["id"]) if r["id"] is not None and r["id"] not in tenute else None
        if c is None:
            c = Concessione(fonte_id=v.id)
            db.add(c)
        else:
            tenute.add(c.id)
        c.oggetto_id, c.modo, c.parametri = r["oggetto_id"], r["modo"], r["parametri"]
    db.flush()
    portatori = _fonti_registrate()[v.tipo][1](db, v.id)
    via = [c for i, c in attuali.items() if i not in tenute]
    # prima le istanze di tratto delle righe che spariscono passano a un'altra concessione posseduta, o si tolgono:
    # la riga non si cancella finché un'istanza la indica (il CASCADE del database resta la rete di sicurezza)
    note: list[str] = []
    for p in portatori:
        note += allinea(db, p, senza={c.id for c in via})
    for c in via:
        db.delete(c)
    db.flush()
    return note


def allinea(db: Session, p: Portatore, *, senza: Iterable[int] = ()) -> list[str]:
    """**Il solo punto che crea e toglie le istanze di tratto** (`pg_abilita.concessione_id`). Porta le abilità che il
    portatore ha come tratto a ciò che le fonti che possiede concedono adesso:
    - un'abilità concessa che non conosce nasce, al grado indicato dai parametri (I se non c'è);
    - una che conosce già per conto suo resta sua, e non diventa un tratto: perdendo la fonte la tiene;
    - un'istanza di tratto la cui concessione non è più posseduta passa a un'altra concessione posseduta della stessa
      abilità, se c'è; altrimenti si toglie, con le sue particolarità e i suoi rami (chi perde il titolo la perde).
    `senza` = concessioni che stanno per sparire: non contano più. Si chiama quando una fonte viene acquisita o
    persa e quando le concessioni di una fonte cambiano. Ritorna le note per il Master."""
    senza = set(senza)
    volute: dict[int, dict] = {}
    for t in _tratti(db, p, "abilita"):
        if t["concessione_id"] not in senza:
            volute.setdefault(t["oggetto_id"], t)  # due fonti, stessa abilità: vale la più vecchia
    note: list[str] = []
    for r in PA.di_tratto(db, p):
        if PA.istanza(db, r.id) is None:  # già tolta insieme alla skill da cui deriva
            continue
        t = volute.get(r.abilita_id)
        if t is None:
            PA.rimuovi(db, r, con_rami=True, di_tratto=True)
        elif r.concessione_id != t["concessione_id"]:
            PA.lega_concessione(db, r, t["concessione_id"])
    restano = dict(volute)
    while restano:  # una skill prima dei suoi rami: si ripete finché qualcosa nasce
        nate = 0
        for oid, t in list(restano.items()):
            if PA.conosce(db, p, oid) is not None:
                del restano[oid]
                continue
            try:
                PA.dai(db, p, oid, grado=int(t["parametri"].get("grado") or 1), concessione_id=t["concessione_id"])
            except PA.IstanzaNonValida:
                continue
            del restano[oid]
            nate += 1
        if not nate:
            break
    for oid, t in restano.items():
        try:  # il motivo, com'è scritto da chi dà le abilità
            PA.dai(db, p, oid, grado=int(t["parametri"].get("grado") or 1), concessione_id=t["concessione_id"])
        except PA.IstanzaNonValida as e:
            note.append(f"{p.name} non riceve l'abilità concessa da «{t['fonte']}»: {e}")
    return note


def acquisita(db: Session, p: Portatore, fonte_id: int, *, applicata_da: int | None = None) -> list[str]:
    """Il portatore ha appena acquisito la fonte: riceve **una volta** le sue dotazioni (D6) e i suoi tratti.
    Ritorna ciò che è successo, da leggere."""
    note: list[str] = []
    voci = _nomi(db, {fonte_id})
    fonte = voci[fonte_id].nome if fonte_id in voci else "la fonte"
    righe = list(db.scalars(select(Concessione).where(Concessione.fonte_id == fonte_id, Concessione.modo == "dotazione")
                            .order_by(Concessione.id)))
    oggetti = _nomi(db, {c.oggetto_id for c in righe})
    for c in righe:
        o = oggetti[c.oggetto_id]
        par = c.parametri or {}
        if o.tipo == "abilita":
            if PA.conosce(db, p, o.id) is not None:
                note.append(f"«{o.nome}» ({fonte}): {p.name} la conosce già, resta com'è.")
                continue
            try:
                r = PA.dai(db, p, o.id, grado=int(par.get("grado") or 1))
                note.append(f"{p.name} riceve «{o.nome}» al grado {r.grado} ({fonte}).")
            except PA.IstanzaNonValida as e:
                note.append(f"«{o.nome}» ({fonte}) non è stata data: {e}")
        else:
            st = db.get(Status, o.id)
            try:
                SI.applica(db, p, o.id, durata_s=par.get("durata_s") or st.durata_suggerita_s,
                           stack=int(par.get("stack") or 1), valore=float(par.get("valore") or 0),
                           origine_voce_id=fonte_id, applicata_da=applicata_da, veicolo="sistema")
                note.append(f"{p.name} riceve lo status «{o.nome}» ({fonte}).")
            except SI.IstanzaNonValida as e:
                note.append(f"Lo status «{o.nome}» ({fonte}) non è stato applicato: {e}")
    return note + allinea(db, p)


def persa(db: Session, p: Portatore) -> list[str]:
    """Il portatore ha appena perso una fonte: i tratti che venivano solo da lei spariscono. Le dotazioni restano."""
    return allinea(db, p)
