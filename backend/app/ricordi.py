"""**La memoria di un PG o di un PNG** (D587, D588, D593; D587-T, D588-T; revisione 0145): ciò che ha visto, com'era.

La visione (app/visione.py) dice che cosa si può vedere **adesso**; un ricordo dice che cosa si è visto **allora**, e non
si aggiorna da solo. Nasce da un fatto di gioco, mai da una pagina aperta:
- **lo scontro** (`dallo_scontro`), quando finisce: chi ha combattuto ricorda gli altri come li ha visti per ultimo; chi
  è uscito prima, com'erano alla sua uscita (`all_uscita`: attendono nello stato, e «Annulla» li toglie con l'azione);
- **il gesto** fuori dallo scontro (`nel_gesto`): chi agisce e i bersagli, e i PG al tavolo che lo vedono fare (D423);
- **ciò che il Master mostra** (`mostrato`): la cosa rivelata, com'è in quel momento; di ciò che si sa solo che esiste
  (D596), fra chi o di che cosa, mai il contenuto (`esistenza`);
- **chi si segue** (`_segue`, D717): finché dura uno status che mostra qualcosa di chi lo porta, chi glielo ha messo lo ricorda
  a ogni tratto di tempo che quello vive, e a ogni routine che finisce;
- **un luogo** (D595): chi lo vede lo ricorda com'è quando cambia, quando ci passa (`visto`) e quando smette di vederlo
  (app/mappa.py);
- **ciò che si sa da altri** (`saputo`): raccontato, anche il falso, o letto in un archivio (app/passaparola.py).

**Una riga finché non cambia nulla**: lo stesso valore rivisto sposta `vista_fino`; un valore, un grado o un nome
diversi sono una riga nuova, e la vecchia resta. Il programma non confronta un ricordo con il mondo e non dice mai che è
superato o falso. **Ciò che si sa da altri è sempre una riga a sé**, e chi la riceve ha le parole, non il filo: gli si
dice il nome che gli è stato detto, mai di chi si parlava davvero (D591).

Solo questo modulo scrive la tabella. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, object_session

from . import catalogo
from . import engine as E
from . import routine as R
from . import calendari, estremi, png_nomi, presenti, quando, regni, rules, sessioni, status, testimoni, visione, viste
from . import portatore as PT
from . import organizzazioni as OR
from . import portatore_motore as PM
from . import status_istanze as SI
from .accesso import per_id
from .mech import STAT_DIFESE
from .models import (_FONTI_RICORDO, Character, Innesco, Legame, Missione, MissioneFinale, MissioneObiettivo, Npc,
                     OggettoParte, PngAlias, Possedimento, PossedimentoPosizione, Regno, RegnoEvento, RegnoRelazione, ReputazioneEvento,
                     Ricordo, RoutineEsito, Scontro, Seggio, SegretoLegame, StatusIstanza, TerrenoCaccia, Vassallaggio, Voce)

SCONTRO, GESTO, MASTER, ALTRI, ARCHIVIO, STATUS = _FONTI_RICORDO
COME = {SCONTRO: "in uno scontro", GESTO: "in un gesto", MASTER: "mostrato dal Master", ALTRI: "saputo da un altro",
        ARCHIVIO: "letto in un archivio", STATUS: "da uno status che gli ha messo"}
ATTESA = "ricordi"  # nello stato dello scontro: i ricordi di chi è uscito, scritti alla chiusura
NOMI_CAMPI = {"": "Chi è", "vita": "Vita", "risorse": "Risorse", "statistiche": "Statistiche", "livello": "Livello",
              "difese": "Difese", "status": "Status", "abilita": "Abilità", "legame": "Legame", "routine": "Routine",
              **{c: n for c, n in visione.NOMI_LUOGO.items() if c}}
NOMI_STAT = {"precisione": "Precisione", "evasione": "Evasione", "critico": "Critico", "blocco": "Blocco",
             "difesa": "Difesa", "difesaMag": "Difesa magica", "moltFis": "Molt. fisico", "moltMag": "Molt. magico",
             "iniziativa": "Iniziativa"}
# I dati senza campi che si ricordano per sé: uno status si ricorda su chi lo porta, un altro nome sul suo PNG
DATI = {t: c for t, (m, c) in visione.DATI.items() if t not in PT.TIPI and m not in (StatusIstanza, PngAlias, visione.Identita)}
LIMITE = 300


class RicordoNonValido(ValueError):
    pass


def ricorda(p: Any) -> bool:
    """Chi ha una memoria: un PG o un PNG (D593). Un'organizzazione ha un archivio (app/passaparola.py)."""
    return isinstance(p, (Character, Npc))


# ---------------------------------------------------------------- che cosa si è visto

def _n(v: Any) -> Any:
    return rules.clean(round(rules.num(v), 2))


def letto(p: Any, cb: dict, vista: E.Vista, ora: int | None = None) -> dict[str, tuple[int, dict]]:
    """{campo: (grado, valore)} di ciò che la vista lascia passare di un combattente che è un portatore. `ora` = il presente di
    chi guarda: com'è andata una routine dopo, non lo sa ancora."""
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
    if isinstance(p, Character):  # D717
        db = object_session(p)
        r = note_di_routine(db, p, g["routine"], presenti.presente(db, p) if ora is None else ora)
        if r is not None:
            out["routine"] = (g["routine"], {"righe": r})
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
        if campo == "routine":
            return "; ".join(_testo_routine(r) for r in v["righe"]) or "Nessuna"
        if campo in ("status", "abilita"):
            return ", ".join(str(r["nome"]) for r in v["righe"]) or "Nessuno"
        return ", ".join(f"{r['nome']} {E.fmt_res(r['att'])} su {E.fmt_res(r['max'])}" for r in v["righe"])
    return ""


# ---------------------------------------------------------------- le routine (D717)
# Le parole con cui chi incontra un PG, o lo segue, ne ricorda le routine. La scala è quella della visione: **esiste** e **minimo**
# dicono solo che ha delle abitudini; **esatto**, quali sono e quando le fa; **intero**, anche com'è andata l'ultima volta (D695).
# Contano le routine in programma: un modello che nessuno segue non si nota.
NON_SI_SA = "Ha delle abitudini, ma non si capisce quali"


def _ora(db: Session, secondi: int) -> str:
    return calendari.leggi(db, secondi)["testo"].rsplit(" · ", 1)[-1]


def _quando(db: Session, i: Innesco) -> str:
    """«ogni giorno, 08:00–12:00», «ogni 3 giorni, 08:00–12:00», «ogni 36 h, per 2 h», «1 Gennaio 1 · 08:00, per 2 h». Non
    dipende da quante volte è già successo: chi la rivede uguale non ha un ricordo nuovo."""
    dur, ogni = int(i.durata_s), i.ogni_s
    if not ogni:
        return f"{calendari.leggi(db, i.prossima_ora)['testo']}, per {R.durata_testo(dur)}"
    if ogni % R.GIORNO or dur >= R.GIORNO:
        return f"ogni {R.durata_testo(ogni)}, per {R.durata_testo(dur)}"
    volte = "ogni giorno" if ogni == R.GIORNO else f"ogni {ogni // R.GIORNO} giorni"
    return f"{volte}, {_ora(db, i.prossima_ora)}–{_ora(db, i.prossima_ora + dur)}"


def _andata(e: RoutineEsito) -> str:
    """Com'è andata, in poche parole."""
    vinte = sum(x.quante for x in e.prede if x.finale == "vinta")
    pezzi = [f"{e.giri} gir{'o' if e.giri == 1 else 'i'}"] * bool(e.giri) \
        + [f"{vinte} pred{'a vinta' if vinte == 1 else 'e vinte'}"] * bool(vinte) \
        + ["si è fermato prima"] * bool(e.stop_risorsa_id or e.stop_oggetto_id) + ["è finito a terra"] * bool(e.caduto)
    return ", ".join(pezzi) or "niente di fatto"


def note_di_routine(db: Session, pg: Character, grado: int, ora: int) -> list[dict] | None:
    """Le routine come si notano a quel grado, a quell'ora: [{id, nome, quando, andata?}]; None se non se ne nota nulla. Sotto
    l'esatto una riga sola, che dice soltanto che ce ne sono. Una lista vuota: non ne ha."""
    if grado < E.ESISTE:
        return None
    sue = R.pianificate(db, pg.id)
    if grado < E.ESATTO:
        return [{"nome": NON_SI_SA}] if sue else []
    out = []
    for r, i in sue:
        x = {"id": r.id, "nome": r.nome, "quando": _quando(db, i)}
        if grado >= E.INTERO:
            e = db.scalar(select(RoutineEsito).where(RoutineEsito.routine_id == r.id, RoutineEsito.fine <= ora)
                          .order_by(RoutineEsito.fine.desc(), RoutineEsito.id.desc()).limit(1))
            if e is not None:
                x["andata"] = _andata(e)
        out.append(x)
    return out


def _testo_routine(r: dict) -> str:
    return r["nome"] + (f" ({r['quando']}" + (f"; l'ultima volta: {r['andata']}" if r.get("andata") else "") + ")" if r.get("quando") else "")


# ---------------------------------------------------------------- scrivere

def _voci(oss: Any, p: Any, nome: str, letto: dict[str, tuple[int, dict]], ora: int) -> list[dict]:
    """I ricordi di un portatore, come dati semplici (possono attendere nello stato dello scontro)."""
    return [{"chi": oss.portatore_id, "col": "di_portatore_id", "id": p.portatore_id, "campo": k, "grado": g,
             "valore": v, "nome": nome, "ora": ora} for k, (g, v) in {"": (E.ESISTE, {}), **letto}.items()]


def scrivi(db: Session, voci: Iterable[dict], fonte: str, scontro_id: int | None = None) -> None:
    """Una riga per ciò che è nuovo o cambiato; il resto è stato rivisto uguale. Ciò che si è saputo da altri non conta:
    averlo sentito dire non è averlo visto."""
    voci = list(voci)
    ultimi: dict[tuple, Ricordo] = {}
    for col in {v["col"] for v in voci}:
        sue = [v for v in voci if v["col"] == col]
        for r in db.scalars(select(Ricordo).where(Ricordo.saputo.is_(None), Ricordo.portatore_id.in_({v["chi"] for v in sue}),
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
                    ora=v["ora"], vista_fino=v["ora"], fonte=fonte, scontro_id=scontro_id,
                    created_at=quando.adesso(), **{v["col"]: v["id"]})
        ultimi[k] = r
        db.add(r)
    db.flush()


def saputo(db: Session, chi: dict, fonte: str, quando_: int, *, di: dict, campo: str, grado: int, nome: str,
           valore: dict, ora: int, **da: int | None) -> Ricordo:
    """Una cosa saputa da altri: una riga nuova, sempre. `chi` e `di` = la colonna e l'id di chi la sa e di che cosa è."""
    r = Ricordo(fonte=fonte, saputo=quando_, campo=campo, grado=grado, nome=nome[:250], valore=valore, ora=ora,
                vista_fino=ora, created_at=quando.adesso(), **chi, **di, **da)
    db.add(r)
    db.flush()
    return r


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
        vista, nomi, ora = viste.vista(f), viste.nomi(f), presenti.ora_di(db, oss)
        for altro, p in chi.items():
            if altro in suoi or altro in f["ignoti"] or (solo is not None and solo not in (cid, altro)):
                continue
            v = PT.visto(db, cs[altro], p)  # D590: si ricorda la personalità che si aveva davanti
            nome = nomi[v.id] if isinstance(v, Npc) else str(cs[altro].get("nome") or SI.nome_di(p))
            out += _voci(oss, v, nome, letto(p, cs[altro], vista, ora), ora)
    return out


def all_uscita(db: Session, state: dict, cid: str) -> None:
    """Il combattente sta per uscire: lui ricorda gli altri, e gli altri lui, com'erano in quel momento."""
    state[ATTESA] = (state.get(ATTESA) or []) + _dello_stato(db, state, cid)


def dallo_scontro(db: Session, s: Scontro, state: dict) -> None:
    """Lo scontro finisce: prima i ricordi di chi è uscito, poi quelli di chi c'è ancora."""
    scrivi(db, state.pop(ATTESA, None) or [], SCONTRO, s.id)
    scrivi(db, _dello_stato(db, state), SCONTRO, s.id)


# ---------------------------------------------------------------- il gesto e ciò che il Master mostra

def nel_gesto(db: Session, state: dict, attore: Any, bersagli: dict[str, Any], cid_attore: str,
              ignari: Iterable[str] = ()) -> None:
    """Chi agisce ricorda i bersagli e ognuno di loro chi ha agito, come li vede dopo il gesto; i PG al tavolo (D423)
    ricordano tutti. Due bersagli fra loro no, come per gli incontri (D586). Gli `ignari` non si sono accorti di niente e
    non ricordano (D717)."""
    non_sanno = {bersagli[c].portatore_id for c in ignari if PT.e_portatore(bersagli.get(c))}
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
        if oss.portatore_id in non_sanno:
            continue
        visti = {c: p for c, p in chi.items() if c in altri and p is not oss}
        if visti:
            voci += _visti(db, oss, state, visti)
    scrivi(db, voci, GESTO)


def _visti(db: Session, oss: Any, state: dict, chi: dict[str, Any], campi: Iterable[str] = (),
           incontro: bool = True) -> list[dict]:
    """Ciò che `oss` vede adesso di quei combattenti (`campi`: solo quelli, e chi è). Senza un `incontro` le routine non si
    percepiscono: valgono solo il Master e uno status che le mostra (D717)."""
    nomi, ora = png_nomi.Nomi(db, oss), presenti.ora_di(db, oss)
    lettore = nomi.lettore
    vista = visione.vista_scontro(db, state, oss, lettore=lettore)
    out: list[dict] = []
    for cid, p in chi.items():
        v = PT.visto(db, state["combattenti"][cid], p)
        if lettore.grado(v) < E.ESISTE:
            continue
        if not incontro and isinstance(p, Character):
            vista.gradi[cid]["routine"] = max((f.grado for f in lettore.sulle_routine(p)), default=E.NULLA)
        sa = letto(p, state["combattenti"][cid], vista, ora)
        if campi:
            sa = {k: v for k, v in sa.items() if k in campi}
        out += _voci(oss, v, nomi(v) if isinstance(v, Npc) else SI.nome_di(p), sa, ora)
    return out


def mostrato(db: Session, oss: Any, dat: Any, campo: str = "") -> None:
    """**Ciò che il Master ha mostrato** a un PG o a un PNG, com'è adesso. Uno status si ricorda su chi lo porta, un
    altro nome sul suo PNG. Se chi guarda non vede comunque nulla, o non ha una memoria (un'organizzazione, un
    esemplare), niente."""
    if not ricorda(oss):
        return
    oss = PT.corpo(oss)  # D590: la memoria è del corpo
    if isinstance(dat, visione.NARRATIVO) and visione.grado(db, oss, dat) == visione.ESISTE:
        col, ident, nome = esistenza(db, png_nomi.Nomi(db, oss), dat)
        scrivi(db, [{"chi": oss.portatore_id, "col": col, "id": ident, "campo": "", "grado": E.ESISTE,
                      "valore": {}, "nome": nome, "ora": presenti.ora_di(db, oss)}], MASTER)
        return
    if isinstance(dat, visione.Identita):
        _stessa_persona(db, oss, dat.npc)
        return
    if isinstance(dat, StatusIstanza):
        dat, campo = PT.volto(PT.entita(db, dat.portatore_id)), "status"
    solo_nome = isinstance(dat, PngAlias)
    if solo_nome:
        dat = db.get(Npc, dat.npc_id)
    if dat is None or PT.corpo(dat) is oss:
        return
    if PT.e_portatore(dat):
        corpo = PT.corpo(dat)
        cb, _ = PM.carica(db, corpo, cid="x")
        cb["volto"] = dat.id if isinstance(dat, Npc) else None  # si mostra proprio questa, chiunque sia in scena
        voci = _visti(db, oss, {"combattenti": {"x": cb}}, {"x": corpo}, (campo,) if campo else (), incontro=False)
        scrivi(db, [v for v in voci if not solo_nome or v["campo"] == ""], MASTER)
        return
    if not visione.Lettore(db, oss).conosce(dat):
        return
    rif = visione.chiave_api(db, dat, dato_=True)
    nome, nota = narrativo(db, oss, dat, rif["nome"])
    scrivi(db, [{"chi": oss.portatore_id, "col": DATI[rif["tipo"]], "id": rif["id"], "campo": "", "grado": E.ESATTO,
                  "valore": {"testo": nota} if nota else {}, "nome": nome, "ora": presenti.ora_di(db, oss)}], MASTER)


def _segue(db: Session, p: Any) -> None:
    """**Chi segue qualcuno lo ricorda** (D717): `p` sta vivendo, e chi gli ha messo uno status che mostra qualcosa di lui ricorda
    quei campi com'è adesso. Un campo uguale a prima non fa un ricordo nuovo (`scrivi`)."""
    mostra = {d["id"]: [x["campo"] for x in d["mostra"]] for d in status.definizioni(db) if d["mostra"]}
    if not mostra or not PT.e_portatore(p):
        return
    p = PT.corpo(p)
    chi: dict[int, set[str]] = {}
    for sid, pid in db.execute(select(StatusIstanza.status_id, StatusIstanza.usata_da_portatore_id).where(
            StatusIstanza.portatore_id == p.portatore_id, StatusIstanza.status_id.in_(mostra),
            StatusIstanza.usata_da_portatore_id.is_not(None))):
        chi.setdefault(pid, set()).update(mostra[sid])
    cb = None
    for pid, campi in chi.items():
        oss = PT.corpo(PT.entita(db, pid))
        if oss is p or not ricorda(oss):
            continue
        cb = cb or PM.carica(db, p, cid="x")[0]
        scrivi(db, _visti(db, oss, {"combattenti": {"x": cb}}, {"x": p}, () if "" in campi else campi, incontro=False), STATUS)


testimoni.registra_segue(_segue)


def _stessa_persona(db: Session, oss: Any, n: Npc) -> None:
    """D590: chi ricorda viene a sapere che `n` e altre personalità che conosce sono la stessa persona."""
    nomi = png_nomi.Nomi(db, oss)
    altre = [x for x in PT.tutte(n) if x is not n and nomi.lettore.conosce(visione.Identita(x))]
    if not altre or not nomi.lettore.conosce(visione.Identita(n)):
        return
    scrivi(db, [{"chi": oss.portatore_id, "col": "di_portatore_id", "id": n.portatore_id, "campo": "",
                  "grado": E.ESATTO, "valore": {"testo": f"È la stessa persona di {', '.join(nomi(x) for x in altre)}."},
                  "nome": nomi(n), "ora": presenti.ora_di(db, oss)}], MASTER)


# ---------------------------------------------------------------- sapere che qualcosa c'è (D596)

def _fra(nomi: list[str]) -> str:
    return " e ".join(nomi)


def esistenza(db: Session, nomi: png_nomi.Nomi, dat: Any) -> tuple[str, int, str]:
    """(la colonna, l'id, le parole) di un dato di cui si sa solo che c'è: **di chi o di che cosa è**, mai che cosa dice.
    Vale per ogni tipo del narrativo allo stesso modo; chi guarda legge i nomi che conosce."""
    lettore = nomi.lettore
    ignoti = lettore.regni_ignoti()

    def chiama(x: Any) -> str:
        if isinstance(x, Npc):
            return nomi(x)
        if isinstance(x, Regno) and x.voce_id in ignoti or x is None:
            return png_nomi.SEGNAPOSTO
        if isinstance(x, Possedimento) and not (lettore.master or lettore.grado(x) >= E.ESISTE):
            return "un luogo"
        return x.name if PT.e_portatore(x) else x.nome if hasattr(x, "nome") else visione.chiave_api(db, x, dato_=True)["nome"]

    def capo(chiave: str) -> str:
        return chiama(visione.entita_del_nodo(db, chiave))

    def org(rid: int | None) -> str:
        return chiama(db.get(Regno, rid)) if rid is not None else "un'organizzazione"

    if isinstance(dat, visione.Identita):
        return "di_portatore_id", dat.npc.portatore_id, f"Chi è in realtà {nomi(dat.npc)}"
    if isinstance(dat, PngAlias):
        n = db.get(Npc, dat.npc_id)
        return "di_portatore_id", n.portatore_id, f"Un altro nome di {nomi(n)}"
    if isinstance(dat, Legame):
        t = f"Un legame fra {_fra([capo(dat.da), capo(dat.a)])}"
    elif isinstance(dat, SegretoLegame):
        l = db.get(Legame, dat.legame_id)
        t = f"Un segreto fra {_fra([capo(l.da), capo(l.a)])}"
    elif isinstance(dat, Missione):
        t = "Una missione"
    elif isinstance(dat, (MissioneObiettivo, MissioneFinale)):
        m = db.get(Missione, dat.missione_id) if dat.missione_id is not None else None
        cosa = "Un obiettivo" if isinstance(dat, MissioneObiettivo) else "Un finale"
        t = f"{cosa} della missione «{m.titolo}»" if m is not None and lettore.conosce(m) else f"{cosa} di una missione"
    elif isinstance(dat, RegnoRelazione):
        t = f"Una relazione fra {_fra([org(dat.regno_id), org(dat.altro_id)])}"
    elif isinstance(dat, Vassallaggio):
        t = f"Un vassallaggio fra {_fra([chiama(regni.lato(db, dat, k)) for k in ('vassallo', 'signore')])}"
    elif isinstance(dat, Seggio):
        t = f"Un mandato in {org(dat.regno_id)}"
    elif isinstance(dat, RegnoEvento):
        p = db.get(Possedimento, dat.possedimento_id) if dat.possedimento_id is not None else None
        t = f"Qualcosa è successo a {chiama(p) if p is not None else org(dat.regno_id)}"
    elif isinstance(dat, PossedimentoPosizione):
        t = f"{chiama(db.get(Possedimento, dat.possedimento_id))} si è spostato"
        t = t[:1].upper() + t[1:]
    elif isinstance(dat, ReputazioneEvento):
        t = f"Qualcosa è cambiato nella reputazione di {chiama(db.get(Character, dat.pg_id))}"
    elif isinstance(dat, Innesco):
        pg = db.get(Character, dat.pg_id) if visione.con_esiti(dat) else None
        t = f"Un'abitudine di {chiama(pg)}" if pg is not None else "Qualcosa deve accadere"
    elif isinstance(dat, Regno):
        t = "Un'organizzazione che non si mostra"
    elif isinstance(dat, TerrenoCaccia):
        t = "Un posto da cui nascono i mostri della zona"
    elif isinstance(dat, OggettoParte):
        t = f"Altro da leggere su «{catalogo.nome(db, dat.oggetto_id)}»"
    else:
        raise RicordoNonValido("Di questo dato non si dice che esiste.")
    return DATI[visione.chiave_api(db, dat, dato_=True)["tipo"]], visione.id_di(dat), t


def esistenze(db: Session, oss: Any) -> list[dict]:
    """Ciò di cui `oss` sa, adesso, solo che c'è: [{id, testo}]. Anche attraverso le sue organizzazioni."""
    nomi = png_nomi.Nomi(db, oss)
    return [{"id": f"{visione.tipo_dato(x)}:{visione.id_di(x)}", "testo": esistenza(db, nomi, x)[2]}
            for x in nomi.lettore.esistenze()]


def narrativo(db: Session, oss: Any, dat: Any, nome: str) -> tuple[str, str]:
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

def suoi(oss: Any) -> list[int]:
    """La memoria di un PNG è di tutte le sue personalità (D590)."""
    return [x.portatore_id for x in PT.tutte(oss)] if isinstance(oss, Npc) else [oss.portatore_id]


def di_allora(db: Session, oss: Any, p: Any, campo: str = "", al: str = "") -> Ricordo | None:
    """Il ricordo che `oss` aveva di `p` in quel momento vero (`al`), visto da sé; None se non ne aveva (D588: la
    cronaca)."""
    if not al or not ricorda(oss) or not PT.e_portatore(p):
        return None
    return db.scalar(select(Ricordo).where(
        Ricordo.saputo.is_(None), Ricordo.portatore_id.in_(suoi(oss)), Ricordo.di_portatore_id == p.portatore_id,
        Ricordo.campo == campo,
        Ricordo.created_at <= al).order_by(Ricordo.id.desc()).limit(1))


def _su(db: Session, r: Ricordo) -> dict | None:
    """Di che cosa è il ricordo, per id; None se non c'è più."""
    p = PT.entita(db, r.di_portatore_id)
    if p is not None:
        return {"tipo": PM.tipo_di(p), "id": p.id}
    return next(({"tipo": t, "id": i} for t, c in DATI.items() if (i := getattr(r, c)) is not None), None)


def campo_nome(db: Session, r: Ricordo) -> str:
    di_che = _su(db, r)
    return NOMI_CAMPI[r.campo] if r.campo or di_che is None or di_che["tipo"] in PT.TIPI \
        else visione.NOMI_DATI[di_che["tipo"]]


def chi_e(nomi: png_nomi.Nomi, p: Any) -> str | None:
    """Chi l'ha detto, con il nome che gli dà chi legge."""
    return None if p is None else nomi(p) if isinstance(p, Npc) else SI.nome_di(p)


def come(r: Ricordo) -> str:
    if r.fonte == MASTER and (r.saputo is not None or r.di_possedimento_id is not None):
        return "detto dal Master" if r.saputo is not None else "visto"
    return COME[r.fonte]


def catena(db: Session, r: Ricordo) -> list[dict]:
    """Per il Master: da quale ricordo viene, e quello da quale, fino al primo (D591)."""
    nomi, out = png_nomi.Nomi(db, master=True), []
    while r.origine_id is not None and (r := db.get(Ricordo, r.origine_id)) is not None:
        out.append({"id": r.id, "chi": chi_e(nomi, PT.entita(db, r.portatore_id)) or OR.nome_org(db, r.regno_id),
                    "nome": r.nome, "testo": testo(r.campo, r.valore), "ora": r.vista_fino, "come": come(r)})
    return out


def _nomi_noti(nomi: png_nomi.Nomi, p: Any) -> set[str]:
    return ({nomi(p), *nomi.noti(p)} if isinstance(p, Npc) else {SI.nome_di(p)}) - {png_nomi.SEGNAPOSTO}


def per_api(db: Session, oss: Any, su: Any = None, *, master: bool = False) -> list[dict]:
    """I ricordi di un PG o di un PNG, dal più recente; `su` = solo quelli di un PG, di un PNG o di un esemplare: di
    quelli saputi da altri, quelli che lo nominano con un nome che chi ricorda gli conosce. `master` = con la catena."""
    nomi = png_nomi.Nomi(db, oss)
    q = select(Ricordo).where(Ricordo.portatore_id.in_(suoi(oss)))
    if su is not None:
        q = q.where(or_(and_(Ricordo.saputo.is_(None), Ricordo.di_portatore_id == su.portatore_id),
                        and_(Ricordo.saputo.is_not(None), Ricordo.nome.in_(_nomi_noti(nomi, su)))))
    out = []
    for r in db.scalars(q.order_by(func.coalesce(Ricordo.saputo, Ricordo.vista_fino).desc(), Ricordo.id.desc()).limit(LIMITE)):
        s = db.get(Scontro, r.scontro_id) if r.scontro_id is not None else None
        x = {"id": r.id, "su": _su(db, r) if r.saputo is None else None, "nome": r.nome, "campo": r.campo,
             "campo_nome": campo_nome(db, r), "testo": testo(r.campo, r.valore), "ora": r.ora, "vista_fino": r.vista_fino,
             "saputo": r.saputo, "fonte": r.fonte, "come": come(r), "scontro": s.name if s is not None else None,
             "da": chi_e(nomi, PT.entita(db, r.da_portatore_id)),
             "archivio": OR.nome_org(db, r.da_regno_id) if r.da_regno_id is not None else None,
             "si_racconta": racconto_vietato(r) is None}
        out.append({**x, "catena": catena(db, r)} if master else x)
    return out


def racconto_vietato(r: Ricordo) -> str | None:
    """D591, D267: le missioni restano fuori, si condividono."""
    if r.di_missione_id is not None or r.di_obiettivo_id is not None or r.di_finale_id is not None:
        return "Una missione non si racconta: si condivide dalla pagina delle missioni (D267)."
    return None


def togli(db: Session, ricordo_id: int) -> None:
    """Il Master toglie un ricordo scritto per sbaglio."""
    r = per_id(db, Ricordo, ricordo_id)
    if r is None:
        raise RicordoNonValido("Ricordo non trovato.")
    db.delete(r)
    db.flush()
