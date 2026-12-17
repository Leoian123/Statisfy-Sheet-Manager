"""La libreria della campagna: le voci create con la Forgia del Master (correzioni dopo l'audit dei passi 7a–7d,
docs/migrazione/archivio/AUDIT_7.md: A1, A3, A7).

È **il solo modulo che legge e scrive `forge_entries`**. Le rotte (app/routers/forge.py, incanti.py, scontri.py,
ability_use.py) e gli altri servizi (app/richieste_abilita.py) passano da qui; questo modulo non importa nessuna rotta.

**Una voce indica le entità per id e non ne tiene copia.**
- `abilita_id` (colonna, con foreign key): la definizione del catalogo di una skill, di un incantesimo o di un
  miracolo. Il nome, la descrizione (l'effetto), il dio e il suo dominio, le sfere, la categoria, la potenza e la
  meccanica **si leggono dal catalogo quando la voce si mostra** (`dati`): se il Master rinomina un dio o cambia una
  meccanica dal suo editor, la libreria lo mostra subito. Anche il riepilogo si compone in quel momento
  (`forge.riepilogo`): la colonna `summary` di queste voci resta vuota.
- `assigned_to` (il PG a cui la voce è stata assegnata la prima volta) e `npc_id` (il PNG creato dalla voce): colonne
  con foreign key. Lo storico delle assegnazioni dentro `data` tiene l'id del PG; il nome si legge quando si mostra.
- In `data` resta ciò che il wizard ha raccolto e che non è di nessun'altra tabella: per un incantesimo il ruolo di
  ogni sfera (`spheres: [{sfera_id, role, traverso}]`), l'origine, il backlash stimato; per un miracolo la natura, i
  voti, il livello; per una skill la tabella dei gradi.

- `data.oggetto_id` (oggetti, pacchetto C): la definizione del catalogo degli oggetti che un oggetto della Forgia è
  diventato. Sta in `data`, non in una colonna: una definizione di oggetto non si cancella (si archivia), quindi l'id
  resta valido; nome e riepilogo si leggono dal catalogo quando la voce si mostra.
- `titolo_id` (passo 9, colonna con foreign key): il titolo del catalogo che un titolo della Forgia è diventato. Nome,
  rarità e bonus si leggono dal catalogo quando la voce si mostra.

**Le voci scritte prima** (senza `abilita_id`, cioè salvate prima del catalogo delle abilità; la revisione 0016 ha
già portato agli id ciò che ha trovato) possono ancora indicare un dio per nome o una sfera per codice: diventano id
in un punto solo, `riferimenti`, che per il dio usa `dei.per_nome`.

Nessuna funzione qui fa `commit`: lo fa la rotta, nella sua transazione.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from . import abilita as AB
from . import concessioni, dei, elenchi, etichette, forge, sessioni, sfere
from .catalogo import norm
from .models import Campaign, Character, ForgeEntry, IncontroBottino, Oggetto

TITOLI = "titles"  # un titolo della Forgia ha il suo titolo nel catalogo (passo 9)
CLASSI, RAZZE = "classes", "races"  # una classe e una razza della Forgia hanno la loro voce nel catalogo (passo 11)
INCONTRI = "encounters"
OGGETTI = "items"  # un oggetto della Forgia è una definizione del catalogo degli oggetti (pacchetto C): `data.oggetto_id`
CON_DEFINIZIONE = AB.TIPO_FORGIA  # i tipi di voce che hanno una definizione nel catalogo delle abilità
# ciò che è della definizione del catalogo, o si compone quando si mostra: in una voce che ha la sua definizione non si salva
COPIE = ("mech", "effect", "potenza_a", "potenza_b", "potenza_c", "dio_id", "categoria_id", "god", "domain", "summary")
EVENTI_MAX = 50
PG_ELIMINATO = "PG eliminato"


class VoceNonValida(ValueError):
    """La voce non si può scrivere o collegare: il messaggio dice perché."""


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sessione(db: Session) -> int:
    """Il numero della sessione di gioco in corso (quella della campagna)."""
    c = db.scalar(select(Campaign).order_by(Campaign.id))
    return c.session if c else 1


# ---------------------------------------------------------------- lettura

def voci(db: Session, kind: str | None = None) -> list[ForgeEntry]:
    q = select(ForgeEntry).order_by(ForgeEntry.id)
    if kind:
        q = q.where(ForgeEntry.kind == kind)
    return list(db.scalars(q))


def voce(db: Session, entry_id, kind: str | None = None) -> ForgeEntry | None:
    """La voce con quell'id; con `kind`, solo se è di quel tipo."""
    e = db.get(ForgeEntry, entry_id) if isinstance(entry_id, int) and not isinstance(entry_id, bool) else None
    return e if e is not None and (kind is None or e.kind == kind) else None


def catalogo_per(db: Session, righe: Iterable[ForgeEntry]) -> dict:
    """Ciò che serve per mostrare quelle voci con i nomi di adesso, letto una volta sola:
    {abilita: {id: definizione}, dei: {id: definizione}, sfere: {id: codice}, pg: {id: nome}}."""
    righe = list(righe)
    ids = {e.abilita_id for e in righe if e.abilita_id is not None}
    serve = any(e.kind in CON_DEFINIZIONE for e in righe)
    tit = {e.titolo_id for e in righe if e.titolo_id is not None}
    from . import titoli as TIT  # import locale: titoli usa i servizi che usano questo modulo
    from . import classi as CLA
    from . import razze as RAZ
    cla = {e.classe_id for e in righe if e.classe_id is not None}
    raz = {e.razza_id for e in righe if e.razza_id is not None}
    ogg = {(e.data or {}).get("oggetto_id") for e in righe if e.kind == OGGETTI} - {None}
    from . import oggetti as OGG
    return {"elenchi": elenchi.nomi(db), "oggetti": {o["id"]: o for o in OGG.definizioni(db, ogg)} if ogg else {},
            "bottino": bottini(db, [e.id for e in righe if e.kind == INCONTRI]),
"abilita": {d["id"]: d for d in AB.definizioni(db, solo=ids)} if ids else {},
            "titoli": {t["id"]: t for t in TIT.definizioni(db) if t["id"] in tit} if tit else {},
            "classi": {k["id"]: k for k in CLA.definizioni(db) if k["id"] in cla} if cla else {},
            "razze": {r["id"]: r for r in RAZ.definizioni(db) if r["id"] in raz} if raz else {},
            "dei": {g["id"]: g for g in dei.definizioni(db)} if serve else {},
            "sfere": {s["id"]: s["key"] for s in sfere.definizioni(db)} if serve else {},
            "pg": dict(db.execute(select(Character.id, Character.name)).all())}


def dati(e: ForgeEntry, cat: Mapping) -> dict:
    """**La voce come si mostra**: ciò che è salvato in `data`, più ciò che è del catalogo letto adesso (`cat` =
    `catalogo_per`). Per una skill, un incantesimo o un miracolo con la sua definizione: `name`, `effect`, `mech` (con
    i nomi), `potenza_a`, `potenza_b`, `dio_id`, `god`, `domain`, `categoria_id`, `categoria`, le sfere della
    definizione con il loro codice (`spheres[].sphere`) e il `summary` composto ora. Niente di tutto questo è salvato
    nella voce. Nello storico delle assegnazioni compare il nome che il PG ha adesso."""
    d = dict(e.data or {})
    if e.kind == INCONTRI:  # D553: gli oggetti del bottino stanno nella loro tabella, con i nomi di adesso
        d["loot"] = {**(d.get("loot") or {}), "items": (cat.get("bottino") or {}).get(e.id, [])}
    if d.get("assignments"):
        d["assignments"] = [{**a, "name": cat["pg"].get(a.get("char_id")) or a.get("name") or PG_ELIMINATO}
                            for a in d["assignments"] if isinstance(a, Mapping)]
    _con_i_nomi(e.kind, d, cat.get("elenchi") or {})
    if e.kind == TITOLI:
        t = cat.get("titoli", {}).get(e.titolo_id) if e.titolo_id is not None else None
        if t is not None:  # nome, rarità e bonus fissi sulle statistiche sono quelli del catalogo, adesso
            bonus = concessioni.bonus_fissi(t["concessioni"], t.get("statistiche"))  # la lista del titolo (D113) e le passive che concede (D82)
            d.update(name=t["nome"], rarity=t["rarita_nome"] or d.get("rarity"), bonus=bonus, titolo_id=t["id"])
        return d
    if e.kind == CLASSI:
        k = cat.get("classi", {}).get(e.classe_id) if e.classe_id is not None else None
        if k is not None:  # il nome e la classe di provenienza sono quelli del catalogo, adesso
            d.update(name=k["nome"], classe_id=k["id"], **{"from": k["madre"]})
        return d
    if e.kind == RAZZE:
        r = cat.get("razze", {}).get(e.razza_id) if e.razza_id is not None else None
        if r is not None:  # il nome e i bonus fissi sulle statistiche sono quelli del catalogo, adesso
            mods = concessioni.bonus_fissi(r["concessioni"], r.get("statistiche"))  # la lista della razza (D113) e le passive che concede (D82)
            d.update(name=r["nome"], razza_id=r["id"], mods=mods)
        return d
    if e.kind == OGGETTI:
        o = cat.get("oggetti", {}).get(d.get("oggetto_id"))
        if o is not None:  # il nome e i dati sono quelli del catalogo, adesso
            d.update(name=o["nome"], summary=_riepilogo_oggetto(o))
        return d
    if e.kind not in CON_DEFINIZIONE:
        return d
    a = cat["abilita"].get(e.abilita_id) if e.abilita_id is not None else None
    annotate = {x.get("sfera_id"): x for x in d.get("spheres") or [] if isinstance(x, Mapping)}
    if a is not None:
        d.update(name=a["nome"], effect=a["descrizione"], mech=a["mech"])
        if e.kind == "miracles":
            d.update(dio_id=a["dio_id"], potenza_a=a["potenza_a"], potenza_b=a["potenza_b"], potenza_c=a["potenza_c"])
        elif e.kind == "skills":
            d.update(categoria_id=a["categoria_id"], categoria=a["categoria"])
        else:  # le sfere sono quelle della definizione; della voce restano l'ordine, il ruolo e l'uso traverso
            ordine = {sid: i for i, sid in enumerate(annotate)}
            d["spheres"] = [{"sfera_id": s["id"], "sphere": s["codice"], "role": (annotate.get(s["id"]) or {}).get("role", ""),
                             "traverso": bool((annotate.get(s["id"]) or {}).get("traverso"))}
                            for s in sorted(a["sfere"], key=lambda s: ordine.get(s["id"], len(ordine)))]
    elif d.get("spheres"):
        d["spheres"] = [{**x, **({"sphere": cat["sfere"][x["sfera_id"]]} if x.get("sfera_id") in cat["sfere"] else {})}
                        for x in d["spheres"] if isinstance(x, Mapping)]
    if e.kind == "miracles" and d.get("dio_id") is not None:
        g = cat["dei"].get(d["dio_id"]) or {}
        d.update(god=g.get("name", ""), domain=g.get("domain", ""))
    d["summary"] = forge.riepilogo(e.kind, d) if a is not None else e.summary
    return d


def _con_i_nomi(kind: str, d: dict, nomi: Mapping[int, str]) -> None:
    """D535: accanto agli id degli elenchi del mondo, il nome di adesso (l'ambiente di un incontro, come si acquisisce
    una skill, i rapporti di una razza). Non si salva."""
    if kind == "encounters" and d.get("ambiente_id") in nomi:
        d["env"] = nomi[d["ambiente_id"]]
    elif kind == "skills" and d.get("metodo_id") in nomi:
        d["method"] = nomi[d["metodo_id"]]
    elif kind == RAZZE and d.get("relations"):
        d["relations"] = [{**r, **({"rel": nomi[r["rapporto_id"]]} if r.get("rapporto_id") in nomi else {})}
                          for r in d["relations"] if isinstance(r, Mapping)]


def _riepilogo_oggetto(o: Mapping) -> str:
    """«si impila · 2 kg · 3 copie»: la riga della libreria di un oggetto, dai dati del catalogo letti adesso."""
    def nf(v) -> str:
        return f"{v:g}".replace(".", ",")
    parti = [f"Livello {o['livello_richiesto']}" if o.get("livello_richiesto") is not None else "",
             *(f"{r['codice']} {nf(r['valore'])}" for r in o.get("requisiti") or []),
             "si indossa" if o.get("slot") else "", "si impila" if o.get("impilabile") else "",
             f"{nf(o['peso'])} kg" if o.get("peso") is not None else "",
             f"{o['copie']} {'copia' if o['copie'] == 1 else 'copie'}", "archiviato" if o.get("archiviata") else ""]
    return " · ".join(p for p in parti if p)


def esposta(e: ForgeEntry, cat: Mapping) -> dict:
    """La voce come esce dalle API (`cat` = `catalogo_per`)."""
    d = dati(e, cat)
    con_definizione = e.kind in CON_DEFINIZIONE and e.abilita_id in cat["abilita"]
    con_oggetto = e.kind == OGGETTI and d.get("oggetto_id") in cat.get("oggetti", {})
    del_catalogo = con_definizione or con_oggetto or (e.kind == CLASSI and e.classe_id in cat.get("classi", {})) \
        or (e.kind == RAZZE and e.razza_id in cat.get("razze", {})) or (e.kind == TITOLI and e.titolo_id in cat.get("titoli", {}))
    return {"id": e.id, "kind": e.kind, "name": d.get("name") or e.name if del_catalogo else e.name,
            "summary": d["summary"] if con_definizione or con_oggetto else e.summary, "data": d,
            "oggetto_id": d.get("oggetto_id") if e.kind == OGGETTI else None, "assigned_to": e.assigned_to,
            "assigned_name": cat["pg"].get(e.assigned_to) if e.assigned_to else None, "npc_id": e.npc_id,
            "abilita_id": e.abilita_id, "titolo_id": e.titolo_id, "classe_id": e.classe_id, "razza_id": e.razza_id, "closed": e.closed, "session": e.sessione, "created_at": e.created_at}


def esposte(db: Session, righe: Iterable[ForgeEntry]) -> list[dict]:
    righe = list(righe)
    cat = catalogo_per(db, righe)
    return [esposta(e, cat) for e in righe]


def per_contesto(db: Session, tipi: Iterable[str] | None = None) -> dict[str, list[dict]]:
    """La libreria nella forma che i wizard ricevono (`ctx["library"]` di app/forge.py): {tipo: [voce come si mostra]}."""
    righe = [e for e in voci(db) if tipi is None or e.kind in tipi]
    cat = catalogo_per(db, righe)
    out: dict[str, list[dict]] = {k: [] for k in forge.KINDS}
    for e in righe:
        out.setdefault(e.kind, []).append(dati(e, cat))
    return out


# ---------------------------------------------------------------- le voci scritte prima

def riferimenti(db: Session, kind: str, dati_voce: Mapping) -> dict:
    """Ciò che una voce scritta prima indica ancora per nome o per codice, portato agli id: il dio di un miracolo
    (`god` → `dio_id`, con `dei.per_nome`), le sfere di un incantesimo (`sphere` → `sfera_id`), la categoria di una
    skill (il tipo del wizard → `categoria_id`). **È il solo punto in cui lo si fa**; ciò che non si trova resta
    senza id, e chi poi crea la definizione (`abilita.da_forgia`) lo rifiuta dicendo che cosa manca."""
    d = dict(dati_voce)
    if kind == "miracles" and d.get("dio_id") is None and d.get("god"):
        g = dei.per_nome(db, d["god"])
        if g is not None:
            d["dio_id"] = g.voce_id
    elif kind == "spells":
        nuove = []
        for x in d.get("spheres") or []:
            x = dict(x) if isinstance(x, Mapping) else {"sphere": x}
            if x.get("sfera_id") is None and x.get("sphere"):
                s = sfere.per_codice(db, str(x["sphere"]))
                if s is not None:
                    x["sfera_id"] = s.voce_id
            nuove.append(x)
        d["spheres"] = nuove
    elif kind == "skills" and d.get("categoria_id") is None:
        c = AB.categoria_per_nome(db, d.get("type"))
        if c is not None and c.voce.stato != "archiviata":
            d["categoria_id"] = c.voce_id
    return d


def categorie_del_wizard(db: Session) -> list[dict]:
    """Le categorie delle skill (D60) fra cui il wizard Skill sceglie, per id (D535): [{id, nome, primo_grado, nomi,
    etichetta}], le non archiviate. `nomi` = il nome e gli altri nomi in forma di confronto (una bozza di prima scrive
    «Combat»); `etichetta` = l'etichetta che la meccanica della skill porta: quella del catalogo che ha uno di quei
    nomi, se c'è, altrimenti il nome della categoria."""
    per_nome = {norm(n): e["nome"] for e in etichette.definizioni(db) for n in (e["nome"], *e["alias"])}
    out = []
    for c in AB.categorie(db):
        if c["archiviata"]:
            continue
        nomi = [norm(n) for n in (c["nome"], *c["alias"])]
        out.append({"id": c["id"], "nome": c["nome"], "primo_grado": c["primo_grado"],
                    "nomi": nomi, "etichetta": next((per_nome[n] for n in nomi if n in per_nome), c["nome"])})
    return out


def definizione(db: Session, e: ForgeEntry, *, creata_da: int | None = None):
    """La definizione del catalogo di una skill, di un incantesimo o di un miracolo della libreria: quella che la voce
    indica per id. Una voce scritta prima del catalogo non ne ha una: vale quella dello stesso tipo con lo stesso
    nome, e se non c'è nasce adesso dalla voce (solo con `creata_da`, cioè quando si assegna; senza, torna None e
    nulla si scrive). Con `creata_da` la voce viene collegata alla definizione e perde le sue copie."""
    if e.kind not in CON_DEFINIZIONE:
        return None
    a = AB.per_id(db, e.abilita_id)
    if a is not None:
        return a
    a = AB.per_nome(db, CON_DEFINIZIONE[e.kind], (e.data or {}).get("name") or e.name)
    if a is None and creata_da is not None:
        try:
            a = AB.da_forgia(db, e.kind, riferimenti(db, e.kind, e.data or {}), creata_da=creata_da)
        except AB.AbilitaNonValida as ex:
            raise VoceNonValida(f"Catalogo delle abilità: {ex}") from None
    if a is not None and creata_da is not None:
        e.abilita_id = a.voce_id
        e.summary = ""
        e.data = _senza_copie(riferimenti(db, e.kind, e.data or {}))
        flag_modified(e, "data")
        db.flush()
    return a


def titolo(db: Session, e: ForgeEntry, *, creata_da: int | None = None):
    """Il titolo del catalogo di un titolo della libreria: quello che la voce indica per id. Una voce scritta prima
    del catalogo dei titoli non ne ha uno: vale il titolo con lo stesso nome (`titoli.per_nome`), e se non c'è nasce
    adesso dalla voce (solo con `creata_da`, cioè quando si assegna). Con `creata_da` la voce viene collegata.
    Ritorna (titolo o None, note)."""
    from . import titoli as TIT
    if e.kind != TITOLI:
        return None, []
    if e.titolo_id is not None:
        return db.get(TIT.Titolo, e.titolo_id), []
    t, note = TIT.per_nome(db, (e.data or {}).get("name") or e.name), []
    if t is None and creata_da is not None:
        try:
            t, note = TIT.da_forgia(db, e.data or {}, creata_da=creata_da)
        except TIT.TitoloNonValido as ex:
            raise VoceNonValida(f"Catalogo dei titoli: {ex}") from None
    if t is not None and creata_da is not None:
        e.titolo_id = t.voce_id
        db.flush()
    return t, note


# ---------------------------------------------------------------- scrittura

def _senza_copie(d: Mapping) -> dict:
    """`data` di una voce che ha la sua definizione: senza ciò che è della definizione, e con le sfere per id."""
    out = {k: v for k, v in d.items() if k not in COPIE}
    if out.get("spheres"):
        out["spheres"] = [{k: v for k, v in x.items() if k != "sphere" or x.get("sfera_id") is None}
                          for x in out["spheres"] if isinstance(x, Mapping)]
    return out


def _assegnazione(c: Character, sessione_n: int, forzata: bool | None = None) -> dict:
    return {"char_id": c.id, "at": _ora(), "session": sessione_n, **({} if forzata is None else {"forced": forzata})}


def crea(db: Session, kind: str, dati_voce: Mapping, *, abilita_id: int | None = None, titolo_id: int | None = None,
         classe_id: int | None = None, razza_id: int | None = None,
         assegnata_a: Character | None = None, npc_id: int | None = None, messaggi: Iterable[str] = ()) -> ForgeEntry:
    """Nuova voce della libreria, già valida (la costruisce `forge.build`, o chi esegue una richiesta accettata).
    `abilita_id` = la definizione del catalogo che la voce indica: ciò che è della definizione non si salva.
    `assegnata_a` = il PG che l'ha ricevuta al salvataggio; `messaggi` = le righe del registro della voce."""
    if kind not in forge.KINDS:
        raise VoceNonValida(f"Tipo di voce sconosciuto: {kind}.")
    if abilita_id is not None and (kind not in CON_DEFINIZIONE or AB.per_id(db, abilita_id) is None):
        raise VoceNonValida("La definizione indicata non è nel catalogo delle abilità.")
    n = sessione(db)
    d = _senza_copie(dati_voce) if abilita_id is not None else dict(dati_voce)
    del_catalogo = abilita_id is not None or (kind == OGGETTI and d.get("oggetto_id") is not None)  # si compone leggendo
    e = ForgeEntry(kind=kind, name=str(dati_voce.get("name") or "")[:100],
                   summary="" if del_catalogo else str(dati_voce.get("summary") or ""),
                   abilita_id=abilita_id, titolo_id=titolo_id if kind == TITOLI else None,
                   classe_id=classe_id if kind == CLASSI else None, razza_id=razza_id if kind == RAZZE else None,
                   npc_id=npc_id, sessione_id=sessioni.id_di(db, n),
                   created_at=_ora())
    if assegnata_a is not None:
        e.assigned_to = assegnata_a.id
        d["assignments"] = [_assegnazione(assegnata_a, n)]
    d["events"] = [{"at": _ora(), "session": n, "text": m} for m in messaggi]
    d = _senza_bottino(d)
    e.data = d
    db.add(e)
    db.flush()
    if kind == INCONTRI:
        _scrivi_bottino(db, e, dati_voce)
    return e


MODIFICABILI = ("encounters",)  # D502: i tipi di voce che si riscrivono dal wizard (gli altri vivono in un catalogo)
STORIA = ("events", "assignments")  # D502: ciò che una voce riscritta tiene: è la sua storia, non ciò che il wizard scrive


def aggiorna(db: Session, e: ForgeEntry, dati_voce: Mapping, messaggio: str = "") -> None:
    """D502: riscrive una voce della libreria con ciò che il wizard ha ricostruito (già valido: `forge.build`).
    L'id resta, e restano la sessione, la data di creazione e la storia (`STORIA`); nome, riepilogo e dati sono quelli
    nuovi. Solo per i tipi in `MODIFICABILI`: le altre voci indicano una definizione di un catalogo, che si modifica
    dal suo editor. Chi decide se la voce si può ancora riscrivere (un incontro avviato no) è la rotta."""
    if e.kind not in MODIFICABILI:
        raise VoceNonValida("Questa voce si modifica dal suo catalogo, non dalla Forgia.")
    vecchi = e.data or {}
    d = dict(dati_voce)
    for k in STORIA:
        if vecchi.get(k):
            d[k] = vecchi[k]
    e.name = str(dati_voce.get("name") or "")[:100]
    e.summary = str(dati_voce.get("summary") or "")
    e.data = _senza_bottino(d)
    flag_modified(e, "data")
    if e.kind == INCONTRI:
        _scrivi_bottino(db, e, dati_voce)
    if messaggio:
        evento(db, e, messaggio)
    db.flush()


# ---------------------------------------------------------------- D553: il bottino di un incontro

def _righe_bottino(dati_voce: Mapping) -> list[dict]:
    loot = dati_voce.get("loot")
    return [x for x in ((loot or {}).get("items") or []) if isinstance(x, Mapping)] if isinstance(loot, Mapping) else []


def _senza_bottino(d: dict) -> dict:
    """`data` senza gli oggetti del bottino, che stanno in `incontro_bottino` (il testo libero `loot.note` resta)."""
    if isinstance(d.get("loot"), Mapping) and "items" in d["loot"]:
        d = {**d, "loot": {k: v for k, v in d["loot"].items() if k != "items"}}
    return d


def _scrivi_bottino(db: Session, e: ForgeEntry, dati_voce: Mapping) -> None:
    """Riscrive le righe del bottino dell'incontro con quelle che il wizard ha costruito (già valide)."""
    for r in db.scalars(select(IncontroBottino).where(IncontroBottino.incontro_id == e.id)):
        db.delete(r)
    db.flush()
    for i, x in enumerate(_righe_bottino(dati_voce)):
        db.add(IncontroBottino(incontro_id=e.id, ordine=i, oggetto_id=int(x["oggetto_id"]),
                               quantita=int(x.get("quantita") or 1)))
    db.flush()


def bottini(db: Session, incontro_ids: Iterable[int]) -> dict[int, list[dict]]:
    """D553: il bottino di quegli incontri, {id: [{oggetto_id, nome, quantita}]} in ordine, con i nomi di adesso."""
    ids = sorted(set(incontro_ids))
    if not ids:
        return {}
    out: dict[int, list[dict]] = {}
    for r, o in db.execute(select(IncontroBottino, Oggetto).join(Oggetto, Oggetto.voce_id == IncontroBottino.oggetto_id)
                           .where(IncontroBottino.incontro_id.in_(ids))
                           .order_by(IncontroBottino.incontro_id, IncontroBottino.ordine, IncontroBottino.id)):
        out.setdefault(r.incontro_id, []).append({"oggetto_id": r.oggetto_id, "nome": o.voce.nome,
                                                  "quantita": r.quantita})
    return out


def evento(db: Session, e: ForgeEntry, testo: str) -> None:
    """Una riga nel registro della voce (le ultime 50)."""
    d = dict(e.data or {})
    d["events"] = [*(d.get("events") or []), {"at": _ora(), "session": sessione(db), "text": testo}][-EVENTI_MAX:]
    e.data = d
    flag_modified(e, "data")


def assegna(db: Session, e: ForgeEntry, c: Character, *, forzata: bool = False, messaggio: str = "",
            campi: Mapping | None = None) -> None:
    """Scrive nella voce che il PG l'ha ricevuta: una riga nello storico (con l'id del PG) e, se è la prima,
    `assigned_to`. `campi` = ciò che l'assegnazione ha cambiato in `data` (il riepilogo di un titolo)."""
    d = {**(e.data or {}), **(campi or {})}
    d["assignments"] = [*(d.get("assignments") or []), _assegnazione(c, sessione(db), forzata)]
    if e.assigned_to is None:
        e.assigned_to = c.id
    e.data = d
    flag_modified(e, "data")
    if messaggio:
        evento(db, e, messaggio)


def imposta_live(db: Session, e: ForgeEntry, live: Mapping) -> None:
    """Lo stato di un incontro in corso sulla plancia (`data.live`)."""
    e.data = {**(e.data or {}), "live": dict(live)}
    flag_modified(e, "data")


def chiudi(db: Session, e: ForgeEntry, chiusura: Mapping) -> None:
    """Chiude un incontro: scrive l'esito e lo toglie da quelli in corso."""
    e.closed = dict(chiusura)
    flag_modified(e, "closed")
    live = dict((e.data or {}).get("live") or {})
    if live:
        imposta_live(db, e, {**live, "active": False})


def elimina(db: Session, e: ForgeEntry) -> None:
    db.delete(e)
