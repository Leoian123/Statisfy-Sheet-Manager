"""**La memoria di un PG o di un PNG** (D587, D588, D593; D587-T, D588-T; revisione 0145): ciò che ha visto, com'era.

La visione (app/visione.py) dice che cosa si può vedere **adesso**; un ricordo dice che cosa si è visto **allora**, e non
si aggiorna da solo. Nasce da un fatto di gioco, mai da una pagina aperta:
- **lo scontro** (`dallo_scontro`), quando finisce: chi ha combattuto ricorda gli altri come li ha visti per ultimo; chi
  è uscito prima, com'erano alla sua uscita (`all_uscita`: attendono nello stato, e «Annulla» li toglie con l'azione);
- **il gesto** fuori dallo scontro (`nel_gesto`): chi agisce e i bersagli, e i PG al tavolo che lo vedono fare (D423);
- **ciò che il Master mostra** (`mostrato`): la cosa rivelata, com'è in quel momento.

**Una riga finché non cambia nulla**: lo stesso valore rivisto sposta `vista_fino`; un valore, un grado o un nome
diversi sono una riga nuova, e la vecchia resta. Il programma non confronta un ricordo con il mondo e non dice mai che è
superato o falso.

Solo questo modulo scrive la tabella. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import engine as E
from . import estremi, png_nomi, presenti, quando, regni, rules, sessioni, status, visione, viste
from . import portatore as PT
from . import portatore_motore as PM
from . import status_istanze as SI
from .accesso import per_id
from .mech import STAT_DIFESE
from .models import (_FONTI_RICORDO, Character, Legame, Npc, PngAlias, Regno, Ricordo, Scontro, SegretoLegame,
                     StatusIstanza, Voce)

SCONTRO, GESTO, MASTER, ALTRI = _FONTI_RICORDO
COME = {SCONTRO: "in uno scontro", GESTO: "in un gesto", MASTER: "mostrato dal Master", ALTRI: "saputo da un altro"}
ATTESA = "ricordi"  # nello stato dello scontro: i ricordi di chi è uscito, scritti alla chiusura
NOMI_CAMPI = {"": "Chi è", "vita": "Vita", "risorse": "Risorse", "statistiche": "Statistiche", "livello": "Livello",
              "difese": "Difese", "status": "Status", "abilita": "Abilità", "legame": "Legame"}
NOMI_STAT = {"precisione": "Precisione", "evasione": "Evasione", "critico": "Critico", "blocco": "Blocco",
             "difesa": "Difesa", "difesaMag": "Difesa magica", "moltFis": "Molt. fisico", "moltMag": "Molt. magico",
             "iniziativa": "Iniziativa"}
# I dati senza campi che si ricordano per sé: uno status si ricorda su chi lo porta, un altro nome sul suo PNG
DATI = {t: c for t, (m, c) in visione.DATI.items() if t not in PT.TIPI and m not in (StatusIstanza, PngAlias, visione.Identita)}
LIMITE = 300


class RicordoNonValido(ValueError):
    pass


def ricorda(p: Any) -> bool:
    """Chi ha una memoria: un PG o un PNG (D593). L'archivio di un'organizzazione viene dopo."""
    return isinstance(p, (Character, Npc))


# ---------------------------------------------------------------- che cosa si è visto

def _n(v: Any) -> Any:
    return rules.clean(round(rules.num(v), 2))


def _letto(p: Any, cb: dict, vista: E.Vista) -> dict[str, tuple[int, dict]]:
    """{campo: (grado, valore)} di ciò che la vista lascia passare di un combattente che è un portatore."""
    c = dict(cb)
    c["status"] = [x for x in cb.get("status") or []
                   if vista.istanze.get(x.get("istanza"), E.NULLA if x.get("nascosto") else E.ESATTO) >= E.ESATTO]
    E.riduci(c, vista)
    g = c["vista"]
    out: dict[str, tuple[int, dict]] = {}
    if c.get("hp") is not None:
        out["vita"] = (g["vita"], {"hp": _n(c["hp"]), "max": _n(c.get("hp_max"))})
    elif c.get("stato_vita"):
        out["vita"] = (g["vita"], {"stato": c["stato_vita"]})
    for r in (c.get("risorse") or {}).values():
        k = r.get("campo")
        if k == "hp":
            continue
        campo = r["vista"] if r.get("vista") in E.CAMPI_VISTA else "risorse"
        voce = {"id": r.get("id"), "nome": r.get("nome"), "att": _n(c.get(k) if k else r.get("att")),
                "max": _n(c.get(f"{k}_max") if k else r.get("max"))}
        out.setdefault(campo, (g[campo], {"righe": []}))[1]["righe"].append(voce)
    if g["livello"] >= E.ESATTO:
        out["livello"] = (g["livello"], {"livello": PM.livello_di(p)})
    elif g["livello"] >= E.MINIMO:
        out["livello"] = (g["livello"], {"fascia": list(rules.fascia_di_livello(PM.livello_di(p)))})
    st = {k: _n(v) for k, v in (c.get("stat") or {}).items() if k in NOMI_STAT}
    if g["statistiche"] >= E.ESATTO:
        out["statistiche"] = (g["statistiche"], {"stat": {k: v for k, v in st.items() if k not in STAT_DIFESE}})
    if g["difese"] >= E.ESATTO:
        out["difese"] = (g["difese"], {"stat": {k: v for k, v in st.items() if k in STAT_DIFESE}})
    if g["status"] >= E.ESATTO:
        out["status"] = (g["status"], {"righe": [{"id": x.get("status_id"), "nome": x.get("nome")} for x in c["status"]]})
    if g["abilita"] >= E.ESATTO:
        out["abilita"] = (g["abilita"], {"righe": [{"id": a.get("abilita_id"), "nome": a.get("nome")}
                                                   for a in c.get("abilita") or []
                                                   if not a.get("base") and not a.get("improvvisato")]})
    return out


def testo(campo: str, valore: dict) -> str:
    """Il valore visto, a parole."""
    v = valore or {}
    if "testo" in v:
        return v["testo"]
    if campo == "vita":
        return v["stato"] if "stato" in v else f"{E.fmt_res(v['hp'])} su {E.fmt_res(v['max'])} HP"
    if campo == "livello":
        if "livello" in v:
            return str(v["livello"])
        da, a = v["fascia"]
        return f"da {da} a {a}" if a is not None else f"da {da} in su"
    if "stat" in v:
        return ", ".join(f"{NOMI_STAT.get(k, k)} {E.fmt_res(x)}" for k, x in v["stat"].items())
    if "righe" in v:
        if campo in ("status", "abilita"):
            return ", ".join(str(r["nome"]) for r in v["righe"]) or "Nessuno"
        return ", ".join(f"{r['nome']} {E.fmt_res(r['att'])} su {E.fmt_res(r['max'])}" for r in v["righe"])
    return ""


# ---------------------------------------------------------------- scrivere

def _ora(db: Session, oss: Any) -> int:
    return presenti.presente(db, oss) if isinstance(oss, Character) else sessioni.ora_di_gioco(db)


def _voci(oss: Any, p: Any, nome: str, letto: dict[str, tuple[int, dict]], ora: int) -> list[dict]:
    """I ricordi di un portatore, come dati semplici (possono attendere nello stato dello scontro)."""
    return [{"chi": oss.portatore_id, "col": "di_portatore_id", "id": p.portatore_id, "campo": k, "grado": g,
             "valore": v, "nome": nome, "ora": ora} for k, (g, v) in {"": (E.ESISTE, {}), **letto}.items()]


def _scrivi(db: Session, voci: Iterable[dict], fonte: str, scontro_id: int | None = None, da: int | None = None) -> None:
    """Una riga per ciò che è nuovo o cambiato; il resto è stato rivisto uguale."""
    voci = list(voci)
    ultimi: dict[tuple, Ricordo] = {}
    for col in {v["col"] for v in voci}:
        sue = [v for v in voci if v["col"] == col]
        for r in db.scalars(select(Ricordo).where(Ricordo.portatore_id.in_({v["chi"] for v in sue}),
                                                  getattr(Ricordo, col).in_({v["id"] for v in sue})).order_by(Ricordo.id)):
            ultimi[r.portatore_id, col, getattr(r, col), r.campo] = r
    for v in voci:
        k = (v["chi"], v["col"], v["id"], v["campo"])
        r, nome = ultimi.get(k), v["nome"][:250]
        if r is not None and (r.grado, r.valore, r.nome) == (v["grado"], v["valore"], nome):
            r.vista_fino = max(r.vista_fino, v["ora"])
            continue
        if r is None and v["valore"].get("righe") == []:  # «nessuno status» dice qualcosa solo a chi ne ricordava uno
            continue
        r = Ricordo(portatore_id=v["chi"], campo=v["campo"], grado=v["grado"], valore=v["valore"], nome=nome,
                    ora=v["ora"], vista_fino=v["ora"], fonte=fonte, scontro_id=scontro_id, da_portatore_id=da,
                    created_at=quando.adesso(), **{v["col"]: v["id"]})
        ultimi[k] = r
        db.add(r)
    db.flush()


# ---------------------------------------------------------------- lo scontro

def _dello_stato(db: Session, state: dict, solo: str | None = None) -> list[dict]:
    """Che cosa ogni PG e PNG in campo vede degli altri adesso. `solo` = soltanto le coppie con quel combattente."""
    cs = {cid: c for cid, c in (state.get("combattenti") or {}).items() if not c.get("uscito")}
    chi = {cid: p for cid, c in cs.items() if (p := SI.portatore(db, status.portatore_di(c))) is not None}
    out: list[dict] = []
    for cid, oss in chi.items():
        if not ricorda(oss):
            continue
        suoi = viste.propri(state, cid)
        f = viste.foto(db, state, oss, suoi)
        vista, nomi, ora = viste.vista(f), viste.nomi(f), _ora(db, oss)
        for altro, p in chi.items():
            if altro in suoi or altro in f["ignoti"] or (solo is not None and solo not in (cid, altro)):
                continue
            v = PT.visto(db, cs[altro], p)  # D590: si ricorda la personalità che si aveva davanti
            nome = nomi[v.id] if isinstance(v, Npc) else str(cs[altro].get("nome") or SI.nome_di(p))
            out += _voci(oss, v, nome, _letto(p, cs[altro], vista), ora)
    return out


def all_uscita(db: Session, state: dict, cid: str) -> None:
    """Il combattente sta per uscire: lui ricorda gli altri, e gli altri lui, com'erano in quel momento."""
    state[ATTESA] = (state.get(ATTESA) or []) + _dello_stato(db, state, cid)


def dallo_scontro(db: Session, s: Scontro, state: dict) -> None:
    """Lo scontro finisce: prima i ricordi di chi è uscito, poi quelli di chi c'è ancora."""
    _scrivi(db, state.pop(ATTESA, None) or [], SCONTRO, s.id)
    _scrivi(db, _dello_stato(db, state), SCONTRO, s.id)


# ---------------------------------------------------------------- il gesto e ciò che il Master mostra

def nel_gesto(db: Session, state: dict, attore: Any, bersagli: dict[str, Any], cid_attore: str) -> None:
    """Chi agisce ricorda i bersagli e ognuno di loro chi ha agito, come li vede dopo il gesto; i PG al tavolo (D423)
    ricordano tutti. Due bersagli fra loro no, come per gli incontri (D586)."""
    chi = {cid: p for cid, p in {cid_attore: attore, **bersagli}.items()
           if PT.e_portatore(p) and cid in state["combattenti"]}
    coppie: dict[int, tuple[Any, set[str]]] = {}
    for cid, p in chi.items():
        if ricorda(p):
            altri = set(chi) if cid == cid_attore else {cid_attore} & set(chi)
            coppie.setdefault(p.portatore_id, (p, set()))[1].update(altri)
    for pid in sessioni.presenza(db) or []:
        pg = db.get(Character, pid)
        if pg is not None:
            coppie.setdefault(pg.portatore_id, (pg, set()))[1].update(chi)
    voci: list[dict] = []
    for oss, altri in coppie.values():
        visti = {c: p for c, p in chi.items() if c in altri and p is not oss}
        if visti:
            voci += _visti(db, oss, state, visti)
    _scrivi(db, voci, GESTO)


def _visti(db: Session, oss: Any, state: dict, chi: dict[str, Any], campo: str = "") -> list[dict]:
    """Ciò che `oss` vede adesso di quei combattenti (`campo`: solo quello, e chi è)."""
    nomi, ora = png_nomi.Nomi(db, oss), _ora(db, oss)
    lettore = nomi.lettore
    vista = visione.vista_scontro(db, state, oss, lettore=lettore)
    out: list[dict] = []
    for cid, p in chi.items():
        v = PT.visto(db, state["combattenti"][cid], p)
        if lettore.grado(v) < E.ESISTE:
            continue
        letto = _letto(p, state["combattenti"][cid], vista)
        if campo:
            letto = {k: v for k, v in letto.items() if k == campo}
        out += _voci(oss, v, nomi(v) if isinstance(v, Npc) else SI.nome_di(p), letto, ora)
    return out


def mostrato(db: Session, oss: Any, dat: Any, campo: str = "", *, fonte: str = MASTER, da: Any = None) -> None:
    """**Ciò che il Master ha mostrato** a un PG o a un PNG, com'è adesso. Uno status si ricorda su chi lo porta, un
    altro nome sul suo PNG. Se chi guarda non vede comunque nulla, o non ha una memoria (un'organizzazione, un
    esemplare), niente."""
    if not ricorda(oss):
        return
    oss = PT.corpo(oss)  # D590: la memoria è del corpo
    if isinstance(dat, visione.Identita):
        _stessa_persona(db, oss, dat.npc, fonte, da)
        return
    if isinstance(dat, StatusIstanza):
        dat, campo = PT.volto(PT.entita(db, dat.portatore_id)), "status"
    solo_nome = isinstance(dat, PngAlias)
    if solo_nome:
        dat = db.get(Npc, dat.npc_id)
    if dat is None or PT.corpo(dat) is oss:
        return
    da_id = da.portatore_id if da is not None else None
    if PT.e_portatore(dat):
        corpo = PT.corpo(dat)
        cb, _ = PM.carica(db, corpo, cid="x")
        cb["volto"] = dat.id if isinstance(dat, Npc) else None  # si mostra proprio questa, chiunque sia in scena
        voci = _visti(db, oss, {"combattenti": {"x": cb}}, {"x": corpo}, campo)
        _scrivi(db, [v for v in voci if not solo_nome or v["campo"] == ""], fonte, da=da_id)
        return
    if not visione.Lettore(db, oss).conosce(dat):
        return
    rif = visione.chiave_api(db, dat, dato_=True)
    nome, nota = _narrativo(db, oss, dat, rif["nome"])
    _scrivi(db, [{"chi": oss.portatore_id, "col": DATI[rif["tipo"]], "id": rif["id"], "campo": "", "grado": E.ESATTO,
                  "valore": {"testo": nota} if nota else {}, "nome": nome, "ora": _ora(db, oss)}], fonte, da=da_id)


def _stessa_persona(db: Session, oss: Any, n: Npc, fonte: str, da: Any) -> None:
    """D590: chi ricorda viene a sapere che `n` e altre personalità che conosce sono la stessa persona."""
    nomi = png_nomi.Nomi(db, oss)
    altre = [x for x in PT.tutte(n) if x is not n and nomi.lettore.conosce(visione.Identita(x))]
    if not altre or not nomi.lettore.conosce(visione.Identita(n)):
        return
    _scrivi(db, [{"chi": oss.portatore_id, "col": "di_portatore_id", "id": n.portatore_id, "campo": "",
                  "grado": E.ESATTO, "valore": {"testo": f"È la stessa persona di {', '.join(nomi(x) for x in altre)}."},
                  "nome": nomi(n), "ora": _ora(db, oss)}], fonte, da=da.portatore_id if da is not None else None)


def _narrativo(db: Session, oss: Any, dat: Any, nome: str) -> tuple[str, str]:
    """(il nome, ciò che dice) di un dato del narrativo, con i PNG e i regni come chi ricorda li conosce."""
    legame = db.get(Legame, dat.legame_id) if isinstance(dat, SegretoLegame) else dat if isinstance(dat, Legame) else None
    nota = str(dat.nota or "") if legame is not None else ""
    if isinstance(dat, SegretoLegame) and dat.tipo_id is not None:
        tipo = db.get(Voce, dat.tipo_id)
        nota = f"In realtà è «{tipo.nome}». {nota}".strip() if tipo is not None else nota
    capi = [estremi.leggi(k) for k in (legame.da, legame.a)] if legame is not None else []
    x = png_nomi.Nomi(db, oss).maschera([nome, nota], testi=[i for t, i in capi if t == "png"])
    nome, nota = regni.maschera(x, {} if isinstance(dat, Regno) else regni.ignoti_a(db, [oss]))
    return nome, nota


# ---------------------------------------------------------------- leggere

def _suoi(oss: Any) -> list[int]:
    """La memoria di un PNG è di tutte le sue personalità (D590)."""
    return [x.portatore_id for x in PT.tutte(oss)] if isinstance(oss, Npc) else [oss.portatore_id]


def di_allora(db: Session, oss: Any, p: Any, campo: str = "", al: str = "") -> Ricordo | None:
    """Il ricordo che `oss` aveva di `p` in quel momento vero (`al`); None se non ne aveva (D588: la cronaca)."""
    if not al or not ricorda(oss) or not PT.e_portatore(p):
        return None
    return db.scalar(select(Ricordo).where(
        Ricordo.portatore_id.in_(_suoi(oss)), Ricordo.di_portatore_id == p.portatore_id, Ricordo.campo == campo,
        Ricordo.created_at <= al).order_by(Ricordo.id.desc()).limit(1))


def _su(db: Session, r: Ricordo) -> dict | None:
    """Di che cosa è il ricordo, per id; None se non c'è più."""
    p = PT.entita(db, r.di_portatore_id)
    if p is not None:
        return {"tipo": PM.tipo_di(p), "id": p.id}
    return next(({"tipo": t, "id": i} for t, c in DATI.items() if (i := getattr(r, c)) is not None), None)


def per_api(db: Session, oss: Any, su: Any = None) -> list[dict]:
    """I ricordi di un PG o di un PNG, dal più recente; `su` = solo quelli di un PG, di un PNG o di un esemplare."""
    q = select(Ricordo).where(Ricordo.portatore_id.in_(_suoi(oss)))
    if su is not None:
        q = q.where(Ricordo.di_portatore_id == su.portatore_id)
    nomi = png_nomi.Nomi(db, oss)
    out = []
    for r in db.scalars(q.order_by(Ricordo.vista_fino.desc(), Ricordo.id.desc()).limit(LIMITE)):
        da = PT.entita(db, r.da_portatore_id)
        s = db.get(Scontro, r.scontro_id) if r.scontro_id is not None else None
        di_che = _su(db, r)
        campo_nome = NOMI_CAMPI[r.campo] if r.campo or di_che is None or di_che["tipo"] in PT.TIPI \
            else visione.NOMI_DATI[di_che["tipo"]]
        out.append({"id": r.id, "su": di_che, "nome": r.nome, "campo": r.campo, "campo_nome": campo_nome,
                    "grado": r.grado, "testo": testo(r.campo, r.valore), "ora": r.ora, "vista_fino": r.vista_fino,
                    "fonte": r.fonte, "come": COME[r.fonte], "scontro": s.name if s is not None else None,
                    "da": (nomi(da) if isinstance(da, Npc) else SI.nome_di(da)) if da is not None else None})
    return out


def togli(db: Session, ricordo_id: int) -> None:
    """Il Master toglie un ricordo scritto per sbaglio."""
    r = per_id(db, Ricordo, ricordo_id)
    if r is None:
        raise RicordoNonValido("Ricordo non trovato.")
    db.delete(r)
    db.flush()
