"""Il gruppo (D125) e che cosa vuol dire «insieme» (D126): tabelle `gruppo` e `gruppo_membro` (revisione 0043,
docs/migrazione/archivio/D124_D126.md).

Un gruppo è l'elenco di chi viaggia insieme: un nome e i suoi membri, che possono essere PG, PNG ed esemplari di
creature (un famiglio, un alleato di passaggio). Un portatore sta in un solo gruppo alla volta, oppure in nessuno. Non
ha altre proprietà. Lo compone il Master (routers/gruppi.py). È il solo modulo che legge e scrive le due tabelle.

**A cosa serve.**
- Fuori dagli scontri **«alleati» sono i membri del proprio gruppo** (in scontro resta il lato alleato): una passiva
  «sempre» che applica uno status «finché l'origine lo mantiene» (D124) lo tiene sui compagni anche fuori dagli
  scontri (`allinea`, quando il gruppo cambia o quando il Master lo chiede).
- **«Insieme» (D126, `insieme`)**: fuori dagli scontri due portatori sono insieme se sono nello stesso gruppo; in uno
  scontro, finché nessuno dei due esce. Ognuno è insieme a sé stesso. Chi esce dal gruppo smette di mantenere gli
  status che vi aveva portato e perde quelli mantenuti dagli altri: lo fa `status_istanze.controlla_mantenuti`, prima
  del commit.
- Il riposo del gruppo e la scelta dei personaggi per `avanza_tempo` **propongono** i membri del gruppo (`proposti`):
  il Master li cambia.
Nessun comportamento dipende dal nome del gruppo (D119): il programma lo indica per id.

**Il capogruppo (D251).** Un membro del gruppo può essere il capogruppo: riceve le ricompense «una sola» di una
missione e poi le divide. È un segno sulla riga del membro (`gruppo_membro.capogruppo`), uno solo per gruppo (lo
garantisce il database); chi esce dal gruppo smette di esserlo. Lo sceglie il Master (`imposta_capogruppo`).
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import engine as E
from . import risorse
from . import status as ST
from . import status_istanze as SI
from . import uso as USO
from .models import Character, Gruppo, GruppoMembro, Npc

NOME_MAX = 80
MEMBRI_MAX = 60
NOME_SEED = "Gruppo di Alba Chiara"  # il gruppo che nasce con i dati di esempio, come quello della revisione 0043
_LEGGI = object()  # in `insieme`: lo scontro in corso si legge dal database


class GruppoNonValido(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- lettura

def tutti(db: Session) -> list[Gruppo]:
    return list(db.scalars(select(Gruppo).order_by(Gruppo.id)))


def gruppo(db: Session, gid: int) -> Gruppo | None:
    return db.get(Gruppo, gid)


def _righe(db: Session, g: Gruppo) -> list[GruppoMembro]:
    return list(db.scalars(select(GruppoMembro).where(GruppoMembro.gruppo_id == g.id).order_by(GruppoMembro.id)))


def _portatore_di(db: Session, m: GruppoMembro):
    return SI.portatore(db, {c: getattr(m, c) for c in SI.MODELLO if getattr(m, c) is not None})


def membri(db: Session, g: Gruppo) -> list:
    """I membri del gruppo, nell'ordine in cui sono entrati: PG, PNG ed esemplari di creature."""
    return [p for p in (_portatore_di(db, m) for m in _righe(db, g)) if p is not None]


def _riga_di(db: Session, p) -> GruppoMembro | None:
    if p is None or p.id is None:
        return None
    col = getattr(GruppoMembro, SI.COLONNA[type(p)])
    return db.scalar(select(GruppoMembro).where(col == p.id))


def gruppo_di(db: Session, p) -> Gruppo | None:
    """Il gruppo in cui sta il portatore, o None."""
    m = _riga_di(db, p)
    return db.get(Gruppo, m.gruppo_id) if m is not None else None


def stesso_gruppo(db: Session, a, b) -> bool:
    ma, mb = _riga_di(db, a), _riga_di(db, b)
    return ma is not None and mb is not None and ma.gruppo_id == mb.gruppo_id


def _stesso(a, b) -> bool:
    return a is not None and b is not None and type(a) is type(b) and a.id == b.id


def insieme(db: Session, a, b, stato=_LEGGI) -> bool:
    """**Due portatori sono insieme?** (D126). Ognuno è insieme a sé stesso. Se tutti e due sono combattenti dello
    scontro in corso (`stato`; senza indicarlo si legge dal database), sono insieme finché nessuno dei due esce
    (`engine.esce`). **Se uno dei due è nello scontro e l'altro no, non sono insieme** (D192), qualunque sia il gruppo.
    Fuori dagli scontri decide il gruppo: insieme se sono nello stesso."""
    if _stesso(a, b):
        return True
    if stato is _LEGGI:
        stato = SI.scontro_attivo(db)
    ca, cb = SI.in_scontro(stato, a), SI.in_scontro(stato, b)
    if ca is not None and cb is not None:
        return not ca.get("uscito") and not cb.get("uscito")
    # chi è uscito dallo scontro (D126) non vi è più: con chi è fuori decide il gruppo, come prima
    dentro_a, dentro_b = ca is not None and not ca.get("uscito"), cb is not None and not cb.get("uscito")
    if dentro_a != dentro_b:
        return False
    return stesso_gruppo(db, a, b)


def per_api(db: Session, g: Gruppo) -> dict:
    """{id, nome, creato_at, membri: [{tipo (pg, npc, creatura), id, nome}], capogruppo: {tipo, id, nome} o null}."""
    capo = capogruppo(db, g)
    return {"id": g.id, "nome": g.nome, "creato_at": g.creato_at,
            "membri": [{"tipo": _tipo(p), "id": p.id, "nome": SI.nome_di(p)} for p in membri(db, g)],
            "capogruppo": chiave_api(capo) if capo is not None else None}


def capogruppo(db: Session, g: Gruppo):
    """Il capogruppo (D251): il membro segnato, o None."""
    m = db.scalar(select(GruppoMembro).where(GruppoMembro.gruppo_id == g.id, GruppoMembro.capogruppo.is_(True)))
    return _portatore_di(db, m) if m is not None else None


def _tipo(p) -> str:
    return next(t for t, m in SI.TIPI.items() if isinstance(p, m))


def proposti_portatori(db: Session) -> list:
    """**Chi il riposo del gruppo e «Il tempo passa» propongono** (D125): tutti i membri del primo gruppo che ne ha,
    PG, PNG ed esemplari di creature (D15, D29: il tempo passa per ogni portatore). Il Master li cambia. Vuoto se
    nessun gruppo ha membri."""
    for g in tutti(db):
        chi = membri(db, g)
        if chi:
            return chi
    return []


def proposti(db: Session) -> list[int]:
    """Gli id dei PG fra i proposti (`proposti_portatori`)."""
    return [p.id for p in proposti_portatori(db) if isinstance(p, Character)]


def chiave_api(p) -> dict:
    """{tipo (pg, npc, creatura), id, nome}: come le rotte indicano un portatore."""
    return {"tipo": _tipo(p), "id": p.id, "nome": SI.nome_di(p)}


# ---------------------------------------------------------------- scrittura (solo il Master: routers/gruppi.py)

def _nome(nome) -> str:
    n = " ".join(str(nome or "").split())
    if not n or len(n) > NOME_MAX:
        raise GruppoNonValido(f"Il nome del gruppo va da 1 a {NOME_MAX} caratteri.")
    return n


def risolvi_membri(db: Session, righe) -> list:
    """[{tipo, id}] → i portatori, senza doppioni. Un portatore che non esiste è rifiutato."""
    out, visti = [], set()
    for r in righe or []:
        tipo, pid = (r.get("tipo"), r.get("id")) if isinstance(r, dict) else (getattr(r, "tipo", None), getattr(r, "id", None))
        modello = SI.TIPI.get(tipo)
        p = db.get(modello, pid) if modello is not None and isinstance(pid, int) else None
        if p is None:
            raise GruppoNonValido(f"Membro non trovato: {tipo} {pid}.")
        if (tipo, pid) not in visti:
            visti.add((tipo, pid))
            out.append(p)
    if len(out) > MEMBRI_MAX:
        raise GruppoNonValido(f"Al più {MEMBRI_MAX} membri in un gruppo.")
    return out


def crea(db: Session, nome: str, chi: list | None = None) -> tuple[Gruppo, list[dict]]:
    """Un gruppo nuovo, con i suoi membri. Chi era in un altro gruppo passa a questo (un portatore sta in un gruppo
    solo). Ritorna (gruppo, spostati: [{nome, da}])."""
    g = Gruppo(nome=_nome(nome), creato_at=_ora())
    db.add(g)
    db.flush()
    return g, imposta_membri(db, g, chi or [])


def rinomina(db: Session, g: Gruppo, nome: str) -> Gruppo:
    g.nome = _nome(nome)
    db.flush()
    return g


def imposta_membri(db: Session, g: Gruppo, chi: list) -> list[dict]:
    """**I membri del gruppo diventano questi** (D125). Chi era in un altro gruppo passa a questo; chi non c'è più
    esce. Chi esce smette di mantenere gli status che aveva portato e perde quelli che gli altri mantenevano su di lui
    (`status_istanze.controlla_mantenuti`); chi entra riceve ciò che le passive «sempre» dei compagni tengono sul
    gruppo, e porta le sue (`allinea`). Ritorna [{nome, da}] di chi è passato da un altro gruppo."""
    voluti = {(SI.COLONNA[type(p)], p.id): p for p in chi}
    spostati = []
    usciti = []
    for m in _righe(db, g):
        k = next((c, getattr(m, c)) for c in SI.MODELLO if getattr(m, c) is not None)
        if k not in voluti:
            usciti.append(_portatore_di(db, m))
            db.delete(m)
        else:
            voluti.pop(k)
    db.flush()
    for (col, pid), p in voluti.items():
        prima = _riga_di(db, p)
        if prima is not None:
            spostati.append({"nome": SI.nome_di(p), "da": db.get(Gruppo, prima.gruppo_id).nome})
            db.delete(prima)
            db.flush()
        db.add(GruppoMembro(gruppo_id=g.id, entrato_at=_ora(), **{col: pid}))
    db.flush()
    SI.controlla_mantenuti(db)
    if voluti:
        allinea(db, g)
    _missioni_cambiate(db, usciti + list(voluti.values()))
    return spostati


def _missioni_cambiate(db: Session, chi: list) -> None:
    """D253: chi entra in un gruppo o ne esce riceve o perde ciò che concedono le missioni aperte del gruppo."""
    from . import missioni  # import locale: le missioni usano i gruppi
    missioni.membri_cambiati(db, [p for p in chi if p is not None])


def imposta_capogruppo(db: Session, g: Gruppo, p) -> None:
    """**Il capogruppo diventa `p`** (D251), che deve essere un membro del gruppo; None = nessuno."""
    m = _riga_di(db, p) if p is not None else None
    if p is not None and (m is None or m.gruppo_id != g.id):
        raise GruppoNonValido(f"{SI.nome_di(p)} non è nel gruppo «{g.nome}»: il capogruppo è uno dei membri.")
    for r in _righe(db, g):
        if r.capogruppo and r is not m:
            r.capogruppo = None
    db.flush()  # prima si toglie il segno al capogruppo di prima: il database ne ammette uno solo
    if m is not None:
        m.capogruppo = True
        db.flush()


def togli(db: Session, p) -> Gruppo | None:
    """Il portatore esce dal suo gruppo (e non entra in nessun altro). Ritorna il gruppo che ha lasciato."""
    m = _riga_di(db, p)
    if m is None:
        return None
    g = db.get(Gruppo, m.gruppo_id)
    db.delete(m)
    db.flush()
    SI.controlla_mantenuti(db)
    _missioni_cambiate(db, [p])
    return g


def elimina(db: Session, g: Gruppo) -> None:
    """Il gruppo non c'è più: i suoi membri non sono più in nessun gruppo (e quindi non più insieme fuori dagli
    scontri). Le sue missioni aperte se ne vanno, le chiuse restano come storia (D263)."""
    from . import missioni  # import locale: le missioni usano i gruppi
    missioni.titolare_eliminato(db, gruppo=g)
    for m in _righe(db, g):
        db.delete(m)
    db.flush()  # prima i membri, poi il gruppo
    db.delete(g)
    db.flush()
    SI.controlla_mantenuti(db)
    db.expire_all()  # D263: il database ha svuotato il gruppo nelle partecipazioni chiuse (SET NULL)


def seed(db: Session, pg: list[Character]) -> Gruppo | None:
    """I dati di esempio: «Gruppo di Alba Chiara» con i PG, come la revisione 0043 fa sui dati veri."""
    if not pg or tutti(db):
        return None
    g = Gruppo(nome=NOME_SEED, creato_at=_ora())
    db.add(g)
    db.flush()
    for p in pg:
        db.add(GruppoMembro(gruppo_id=g.id, pg_id=p.id, entrato_at=g.creato_at))
    db.flush()
    return g


# ---------------------------------------------------------------- le passive «sempre» fuori dagli scontri (D125)

def allinea(db: Session, g: Gruppo) -> list[dict]:
    """**Fuori dagli scontri «alleati» sono i membri del gruppo** (D125). Le passive «sempre» (innesco `passivo`) dei
    membri che hanno abilità del catalogo (PG e PNG) applicano ai compagni gli status «finché l'origine lo mantiene»
    (D124) che il motore applicherebbe in uno scontro al lato alleato: con il motore stesso (`engine.run_effects`), su
    uno stato di lavoro in cui i membri del gruppo sono tutti alleati. Gli altri effetti di quelle passive (un danno,
    uno status a tempo) sono cose di uno scontro e qui non agiscono: riapplicarli ogni volta che il gruppo cambia li
    ripeterebbe. Uno status già mantenuto dalla stessa origine non si somma (`engine.stessa_origine`). Poi gli status
    tornano sulle righe con le tre operazioni (`status_istanze.sincronizza`). Ritorna [{portatore, nome}] di ciò che
    è arrivato."""
    chi = membri(db, g)
    if len(chi) < 1:
        return []
    tab = ST.per_scontro(db)
    cbs = []
    for i, p in enumerate(chi):
        ab = USO.per_motore(db, p) if isinstance(p, (Character, Npc)) else []
        cb = E.combatant(f"g{i}", SI.nome_di(p), "alleati", 1, abilita=ab)
        cb["portatore"] = SI.chiave_di(p)
        cb["status"] = [SI._per_motore(tab, r) for r in SI._righe(db, p)]
        cbs.append(cb)
    state = E.new_state(cbs, risorse.codici(db), tab)
    prima = {cb["id"]: len(cb["status"]) for cb in cbs}
    ctx = E.Ctx(state, None, None)
    for cb in cbs:
        for ab in cb.get("abilita") or []:
            m = E.mech_of(ab)
            effs = [e for e in m.effetti if e.trigger.evento == "passivo" and e.azione.op == "status_applica"
                    and e.azione.applicazione is not None and e.azione.applicazione.finche_origine]
            if m.tipo != "passiva" or not effs or not E.vale(ctx, cb, ab):
                continue
            try:
                E.run_effects(ctx, cb, effs, [], {**ab, "_m": m}, f"gruppo.{E.kid(ab)}", False, only_event=None)
            except E.EngineError:  # un bersaglio da scegliere: fuori da uno scontro non c'è chi lo sceglie
                continue
    fonti = {cb["id"]: cb["portatore"] for cb in cbs}
    out = []
    for p, cb in zip(chi, cbs):
        out += [{"portatore": SI.nome_di(p), "nome": st["nome"]} for st in cb["status"][prima[cb["id"]]:]]
        SI.sincronizza(db, p, cb["status"], tab, None, "sistema", fonti=fonti)
    db.flush()
    return out


def allinea_di(db: Session, p) -> list[dict]:
    """`allinea` per il gruppo del portatore, se ne ha uno."""
    g = gruppo_di(db, p)
    return allinea(db, g) if g is not None else []
