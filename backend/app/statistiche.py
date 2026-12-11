"""Statistiche dei personaggi (passo 3 della migrazione a entità, docs/migrazione/SCHEMA.md §3.1 e §4.1).

È il solo modulo che legge e scrive `statistica` e `pg_statistica`. Al resto del programma dà le righe della scheda
nella forma di sempre, `{code, name, kind, iniziale, creazione, investiti, levelup, altro, titoli, note}`, più
due campi interni che le risposte delle API non mostrano (`serialize.stats_out` li toglie):
- `stat_id`: l'id della statistica nel catalogo;
- `flags`: i flag della sua voce («fortuna», «fede»). Le formule di `rules.py` lavorano su semplici dict, senza
  database: riconoscono Fortuna e Fede da qui, con `rules.emergent`.

**La colonna «Titoli» (passo 9, D21)** non si salva più: `titoli` vale 0 finché `rules.con_modificatori` non la calcola
dai titoli posseduti, e ciò che arriva da fuori in quel campo si ignora. Il numero scritto a mano prima del passo 9
non c'è più: la sua colonna è stata tolta dalla revisione 0035 (D107).

Regole:
- `kind` viene da `di_sistema`: «base» solo per STR, DEX, VIT, INT, che ogni scheda ha sempre;
- una statistica con un codice nuovo nasce nel catalogo con il gesto stesso che la mette su una scheda (D6);
- ogni modifica alle righe fa avanzare la versione del personaggio: due modifiche contemporanee danno ancora 409;
- **statistica e risorsa vanno insieme (D37)**: quando le righe di statistica di un portatore cambiano (`salva`,
  `assegna`, `togli`) le sue righe di risorsa si allineano con `risorse.allinea`, il punto unico della regola. Chi
  riceve la statistica KI riceve la risorsa KI, chi la perde la perde.
"""
from __future__ import annotations

from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session, object_session

from .portatore import Portatore
from . import catalogo, modificatori, rules
from .models import Character, CreaturaIstanza, PgStatistica, Statistica

COLONNE = tuple(rules.STORED_SOURCE_KEYS)  # iniziale, creazione, investiti, levelup, altro
INTERNI = ("stat_id", "flags", "mods")             # campi delle righe che non escono dalle API
CODICE_MAX = 10


class StatisticaNonValida(ValueError):
    pass


def _flag_di_nascita(codice: str, nome: str) -> list[str]:
    """Flag che una statistica riceve quando nasce nel catalogo. È un valore di partenza (D26), non un riconoscimento:
    riproduce ciò che il programma faceva finora con questi codici, così aggiungere «LCK» o «FED» a una scheda
    continua a dare Fortuna e Fede. Dopo la nascita conta solo il flag: codice e nome si possono cambiare."""
    out = []
    if codice.upper() == "LCK":
        out.append("fortuna")
    if codice.upper() in ("FED", "FEDE") or nome.strip().lower() == "fede":
        out.append("fede")
    if codice.upper() == "AUT":  # D364: l'Autorità fa crescere il controllo dei pet
        out.append("autorita")
    return out


def per_codice(db: Session, codice: str) -> Statistica | None:
    return db.scalar(select(Statistica).where(Statistica.codice == codice))


def trova_o_crea(db: Session, codice: str, nome: str | None = None, *, creata_da: int | None = None) -> Statistica:
    """La statistica con quel codice; se non c'è la crea nel catalogo (voce + statistica) con un solo gesto (D6).
    Il codice arriva dalle schede: è la chiave con cui le API di oggi indicano una riga."""
    codice = str(codice or "").strip()
    if not codice or len(codice) > CODICE_MAX:
        raise StatisticaNonValida("Il codice di una statistica ha da 1 a 10 caratteri.")
    st = per_codice(db, codice)
    if st is not None:
        return st
    nome = str(nome or "").strip() or rules.STAT_NAMES.get(codice) or codice
    voce = catalogo.trova(db, "statistica", nome)
    if voce is not None and db.get(Statistica, voce.id) is not None:
        altra = db.get(Statistica, voce.id)
        raise StatisticaNonValida(f"{codice}: il nome «{nome}» è già della statistica {altra.codice}.")
    if voce is None:
        try:
            voce = catalogo.crea(db, "statistica", nome, creata_da=creata_da, stato="definita")
        except catalogo.VoceNonValida as e:
            raise StatisticaNonValida(f"{codice}: {e}") from None
    st = Statistica(voce_id=voce.id, codice=codice, di_sistema=codice in rules.BASE_STATS, voce=voce)
    db.add(st)
    db.flush()
    modificatori.copri_statistica(db, st.voce_id)  # chi modifica «tutte le statistiche» ora modifica anche questa
    for flag in _flag_di_nascita(codice, nome):
        catalogo.imposta_flag(db, voce, flag)
    return st


def assicura_sistema(db: Session) -> list[Statistica]:
    """Le quattro statistiche di sistema, create se mancano (DB appena svuotato)."""
    return [trova_o_crea(db, codice) for codice in rules.BASE_STATS]


def _sessione(c: Character) -> Session:
    db = object_session(c)
    if db is None:
        raise RuntimeError("Il personaggio non è in una sessione del database: le statistiche non si possono leggere.")
    return db


def _riga(r: PgStatistica, flags: dict[int, list[str]]) -> dict:
    s = r.statistica
    return {"code": s.codice, "name": s.voce.nome, "kind": "base" if s.di_sistema else "avanzata",
            **{k: rules.clean(rules.num(getattr(r, k))) for k in COLONNE}, "titoli": 0, "oggetti": 0,
            "note": r.note,
            "stat_id": s.voce_id, "flags": list(flags.get(s.voce_id, ()))}


def righe(c: Character) -> list[dict]:
    """Le righe di statistica della scheda, nell'ordine della scheda. Sono copie: modificarle non cambia nulla
    finché non si passano a `salva`."""
    attuali = list(c.righe_stat)
    flags = catalogo.flag_di(_sessione(c), [r.statistica.voce_id for r in attuali]) if attuali else {}
    return [_riga(r, flags) for r in attuali]


def _proprie(db: Session, p: Portatore) -> list[dict]:
    """Le righe di `pg_statistica` di un PNG o di un esemplare."""
    attuali = list(db.scalars(select(PgStatistica).where(PgStatistica.portatore_id == p.portatore_id)
                              .order_by(PgStatistica.ordine)))
    flags = catalogo.flag_di(db, [r.statistica.voce_id for r in attuali]) if attuali else {}
    return [_riga(r, flags) for r in attuali]


def _dell_esemplare(db: Session, e: CreaturaIstanza) -> list[dict]:
    """Le statistiche di un esemplare (D522): quelle della sua specie al suo livello (D345) e le sue; una statistica
    che ha da entrambe le somma."""
    from . import famigli  # import locale: i famigli usano questo modulo
    out = famigli.statistiche_esemplare(db, e)
    per_id = {r["stat_id"]: r for r in out}
    for r in _proprie(db, e):
        base = per_id.get(r["stat_id"])
        if base is None:
            out.append(r)
        else:
            base.update({k: rules.clean(rules.num(base[k]) + rules.num(r[k])) for k in COLONNE})
    return out


def del_portatore(db: Session, p: Portatore) -> list[dict]:
    """Le righe di statistica di un portatore."""
    if isinstance(p, Character):
        return righe(p)
    return _dell_esemplare(db, p) if isinstance(p, CreaturaIstanza) else _proprie(db, p)


def _allinea_risorse(p: Portatore) -> None:
    from . import risorse  # import locale: risorse chiama questo modulo allo stesso modo
    risorse.allinea(p)


def assegna(db: Session, p: Portatore, stat_id: int) -> bool:
    """Dà al portatore una statistica del catalogo, in fondo alla scheda e con tutti i valori a zero (per un PG è una
    statistica «avanzata»: `kind` viene da `di_sistema`). Se una risorsa la segue, il portatore riceve anche quella
    (D37). Non fa nulla se la ha già. Ritorna True se l'ha aggiunta."""
    st = db.get(Statistica, stat_id)
    if st is None:
        raise StatisticaNonValida(f"Statistica sconosciuta (id {stat_id}).")
    attuali = del_portatore(db, p)
    if any(r["stat_id"] == stat_id for r in attuali):
        return False
    riga = PgStatistica(statistica=st, ordine=len(attuali), note=None, **{k: 0 for k in COLONNE})
    if isinstance(p, Character):
        p.righe_stat.append(riga)
        if inspect(p).persistent and not inspect(p).attrs.version.history.has_changes():
            p.version = (p.version or 0) + 1
    else:
        riga.portatore_id = p.portatore_id
        db.add(riga)
    db.flush()
    _allinea_risorse(p)
    return True


def togli(db: Session, p: Portatore, stat_id: int) -> bool:
    """Toglie al portatore una statistica emergente (la voce del catalogo resta). Se una risorsa la segue, il
    portatore perde anche quella (D37). Le quattro di sistema non si tolgono. Ritorna True se l'aveva."""
    st = db.get(Statistica, stat_id)
    if st is not None and st.di_sistema:
        raise StatisticaNonValida(f"La statistica base {st.codice} non si può rimuovere.")
    if isinstance(p, Character):
        sue = [r for r in p.righe_stat if r.statistica.voce_id == stat_id]
        for r in sue:
            p.righe_stat.remove(r)
        if sue and inspect(p).persistent and not inspect(p).attrs.version.history.has_changes():
            p.version = (p.version or 0) + 1
    else:
        sue = list(db.scalars(select(PgStatistica).where(PgStatistica.portatore_id == p.portatore_id,
                                                         PgStatistica.statistica_id == stat_id)))
        for r in sue:
            db.delete(r)
    if sue:
        db.flush()
        _allinea_risorse(p)
    return bool(sue)


def pubblica(row: dict) -> dict:
    """La riga come esce dalle API: senza i campi interni."""
    return {k: v for k, v in row.items() if k not in INTERNI}


def annota(db: Session, rows: list[dict]) -> list[dict]:
    """Righe arrivate da fuori (anteprime, modifica del Master): aggiunge `stat_id` e `flags` a quelle il cui codice
    è già nel catalogo, senza creare nulla. Le altre restano senza: sono statistiche che ancora non esistono."""
    mancanti = [r for r in rows if r.get("stat_id") is None and r.get("code")]
    if mancanti:
        cat = {s.codice: s for s in db.scalars(select(Statistica).where(Statistica.codice.in_([r["code"] for r in mancanti])))}
        for r in mancanti:
            if r["code"] in cat:
                r["stat_id"] = cat[r["code"]].voce_id
    flags = catalogo.flag_di(db, [r.get("stat_id") for r in rows])
    for r in rows:
        r["flags"] = list(flags.get(r.get("stat_id"), ()))
        r.setdefault("stat_id", None)
    return rows


def _attive(db: Session) -> list[Statistica]:
    return [s for s in db.scalars(select(Statistica).order_by(Statistica.voce_id)) if s.voce.stato != "archiviata"]


def elenco(db: Session) -> list[dict]:
    """Le statistiche che la Forgia propone (D9): le quattro di sistema, sempre, poi tutte le emergenti del catalogo
    non archiviate. [{code, name}]"""
    cat = {s.codice: s for s in _attive(db)}
    out = [{"code": k, "name": cat[k].voce.nome if k in cat else rules.STAT_NAMES[k]} for k in rules.BASE_STATS]
    return out + [{"code": s.codice, "name": s.voce.nome} for s in cat.values() if not s.di_sistema and s.codice not in rules.BASE_STATS]


def mappa(db: Session) -> dict[str, dict]:
    """{codice: {stat_id, name, flags}} di tutte le statistiche del catalogo: serve a chi costruisce righe di prova
    (anteprima di una razza) per dare loro id e flag."""
    tutte = _attive(db)
    flags = catalogo.flag_di(db, [s.voce_id for s in tutte])
    return {s.codice: {"stat_id": s.voce_id, "name": s.voce.nome, "flags": list(flags.get(s.voce_id, ()))} for s in tutte}


def salva(db: Session, c: Character, rows: list[dict], *, creata_da: int | None = None) -> bool:
    """Porta le statistiche della scheda a `rows`, nell'ordine dato. Una riga con `stat_id` è quella statistica;
    una senza è cercata per codice e, se il codice è nuovo, nasce nel catalogo. Le righe non inviate si tolgono
    dalla scheda (la voce del catalogo resta). Un nome diverso rinomina la voce: il nome è del catalogo, vale per tutti.
    Le righe di risorsa seguono (D37): una statistica nuova porta la risorsa che la segue, una tolta la toglie.
    Ritorna True se qualcosa è cambiato; in quel caso la versione del personaggio avanza."""
    attuali = {r.statistica.voce_id: r for r in c.righe_stat}
    nuove: list[PgStatistica] = []
    visti: set[int] = set()
    cambiato = False
    senza_id = [str(r.get("code") or "") for r in rows if r.get("stat_id") is None]
    note = {s.codice: s for s in db.scalars(select(Statistica).where(Statistica.codice.in_(senza_id)))} if senza_id else {}
    for ordine, row in enumerate(rows):
        if row.get("stat_id") is not None:
            st = db.get(Statistica, row["stat_id"])
            if st is None:
                raise StatisticaNonValida(f"Statistica sconosciuta (id {row['stat_id']}).")
        else:
            st = note.get(row.get("code")) or trova_o_crea(db, row.get("code"), row.get("name"), creata_da=creata_da)
        if st.voce_id in visti:
            raise StatisticaNonValida(f"Statistiche duplicate: {st.codice}.")
        visti.add(st.voce_id)
        nome = str(row.get("name") or "").strip()
        if nome and nome != st.voce.nome:
            try:
                catalogo.rinomina(db, st.voce, nome)
            except catalogo.VoceNonValida as e:
                raise StatisticaNonValida(f"{st.codice}: {e}") from None
            cambiato = True
        r = attuali.get(st.voce_id)
        if r is None:
            r = PgStatistica(statistica=st, ordine=ordine, note=None, **{k: 0 for k in COLONNE})
            cambiato = True
        valori = {**{k: float(rules.num(row.get(k))) for k in COLONNE}, "ordine": ordine,
                  "note": row.get("note") if isinstance(row.get("note"), str) else None}
        for k, v in valori.items():
            if getattr(r, k) != v:
                setattr(r, k, v)
                cambiato = True
        nuove.append(r)
    mancano = [k for k in rules.BASE_STATS if k not in {r.statistica.codice for r in nuove}]
    if mancano:
        raise StatisticaNonValida(f"La statistica base {mancano[0]} non si può rimuovere.")
    if len(nuove) != len(attuali):
        cambiato = True
    if cambiato:
        c.righe_stat = nuove  # le righe tolte dalla scheda si cancellano (delete-orphan)
        if inspect(c).persistent:
            # Blocco ottimistico: le righe stanno in un'altra tabella, quindi la versione del personaggio si fa
            # avanzare qui. L'UPDATE controlla comunque la versione letta: chi arriva secondo riceve 409.
            c.version = (c.version or 0) + 1
        if object_session(c) is not None:
            _allinea_risorse(c)
    return cambiato


# ---------------------------------------------------------------- editor del catalogo (Mondo → Statistiche)

FLAG = catalogo.FLAG_PER_TIPO["statistica"]  # fede, fortuna
_MANCA = object()  # in `modifica`: campo non indicato


def definizioni(db: Session) -> list[dict]:
    """Tutte le statistiche del catalogo per l'editor, prima le quattro di sistema, archiviate comprese:
    [{id, codice, nome, descrizione, di_sistema, flags, alias, archiviata, portatori: quante schede la hanno}]."""
    tutte = sorted(db.scalars(select(Statistica)), key=lambda s: (not s.di_sistema, s.voce_id))
    ids = [s.voce_id for s in tutte]
    flags, alias = catalogo.flag_di(db, ids), catalogo.alias_di(db, ids)
    usi = dict(db.execute(select(PgStatistica.statistica_id, func.count()).group_by(PgStatistica.statistica_id)).all())
    return [{"id": s.voce_id, "codice": s.codice, "nome": s.voce.nome, "descrizione": s.voce.descrizione or "",
             "di_sistema": bool(s.di_sistema), "flags": [f for f in flags.get(s.voce_id, ()) if f in FLAG],
             "alias": alias.get(s.voce_id, []), "archiviata": s.voce.stato == "archiviata",
             "portatori": usi.get(s.voce_id, 0)} for s in tutte]


def _esiste(db: Session, stat_id) -> Statistica:
    s = db.get(Statistica, stat_id) if isinstance(stat_id, int) and not isinstance(stat_id, bool) else None
    if s is None:
        raise StatisticaNonValida("Statistica non trovata.")
    return s


def _codice(db: Session, codice, *, tranne: int | None = None) -> str:
    """Il codice di una statistica: da 1 a 10 caratteri senza spazi, unico (maiuscole e minuscole non contano)."""
    codice = str(codice or "").strip()
    if not codice or len(codice) > CODICE_MAX or any(ch.isspace() for ch in codice):
        raise StatisticaNonValida("Il codice di una statistica ha da 1 a 10 caratteri, senza spazi.")
    for altra in db.scalars(select(Statistica)):
        if altra.voce_id != tranne and altra.codice.casefold() == codice.casefold():
            raise StatisticaNonValida(f"Esiste già una statistica con il codice {altra.codice}: «{altra.voce.nome}».")
    return codice


def _flag_liberi(db: Session, s: Statistica | None, flags: list[str]) -> None:
    """Fede, Fortuna e Autorità sono una statistica sola ciascuna: le formule cercano «la statistica con quel flag». Un flag che
    la statistica ha già non si ricontrolla."""
    if s is not None and s.di_sistema and flags:
        raise StatisticaNonValida("Fede, Fortuna e Autorità sono statistiche emergenti: una statistica di sistema non può esserlo.")
    suoi = set(catalogo.flag_di(db, [s.voce_id]).get(s.voce_id, ())) if s is not None else set()
    for f in flags:
        if f in suoi:
            continue
        for altra in db.scalars(select(Statistica)):
            if (s is None or altra.voce_id != s.voce_id) and altra.voce.stato != "archiviata" \
                    and catalogo.ha_flag(db, altra.voce_id, f):
                raise StatisticaNonValida(f"Il flag «{f}» è già della statistica {altra.codice} («{altra.voce.nome}»): "
                                          "toglilo prima da quella.")


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise StatisticaNonValida(str(e)) from None


def crea(db: Session, codice: str, nome: str, *, descrizione: str | None = None, flags=(), alias=(),
         creata_da: int | None = None) -> Statistica:
    """Nuova statistica emergente, creata dall'editor: voce e statistica con un solo gesto. I flag sono solo quelli
    indicati (qui non valgono i flag di nascita di `trova_o_crea`: chi crea dall'editor li sceglie)."""
    codice = _codice(db, codice)
    if codice.upper() in rules.BASE_STATS:
        raise StatisticaNonValida(f"{codice.upper()} è una statistica di sistema.")
    flags = _voce(catalogo.flag_scelti, flags, FLAG)
    _flag_liberi(db, None, flags)
    voce = _voce(catalogo.crea, db, "statistica", nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato="definita")
    s = Statistica(voce_id=voce.id, codice=codice, di_sistema=False, voce=voce)
    db.add(s)
    db.flush()
    modificatori.copri_statistica(db, s.voce_id)  # chi modifica «tutte le statistiche» ora modifica anche questa
    _voce(catalogo.imposta_flags, db, voce, flags, FLAG)
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    return s


def modifica(db: Session, stat_id: int, *, codice=_MANCA, nome=_MANCA, descrizione=_MANCA, flags=_MANCA,
             alias=_MANCA) -> Statistica:
    """Cambia una statistica del catalogo: vale subito per tutte le schede (il nome è del catalogo, l'id non cambia).
    **Il codice non cambia mai**, né per le quattro di sistema né per un'emergente: è ciò che i requisiti e i bonus
    degli oggetti, i bonus dei titoli e i modificatori delle razze scrivono ancora per indicarla (oggetti, titoli e
    razze non sono ancora entità del catalogo), e cambiarlo li lascerebbe senza la loro statistica. Come il codice di
    una risorsa o di una sfera e la chiave di un dio. Mandare il codice che ha già non è un errore."""
    s = _esiste(db, stat_id)
    if codice is not _MANCA and str(codice or "").strip() != s.codice:
        raise StatisticaNonValida(
            f"Il codice di una statistica non cambia: {s.codice} è ciò che oggetti, titoli e razze scrivono per "
            "indicarla. Cambia il nome, oppure archiviala e creane un'altra.")
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, s.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, s.voce, descrizione)
    if flags is not _MANCA:
        scelti = _voce(catalogo.flag_scelti, flags or (), FLAG)
        _flag_liberi(db, s, scelti)
        _voce(catalogo.imposta_flags, db, s.voce, scelti, FLAG)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, s.voce, alias or ())
    db.flush()
    return s


def archivia(db: Session, stat_id: int, archiviata: bool = True) -> Statistica:
    """Una statistica archiviata non si propone più (Forgia, formule nuove); le schede che la hanno la conservano, con
    i suoi flag. Le quattro di sistema non si archiviano."""
    s = _esiste(db, stat_id)
    if s.di_sistema:
        raise StatisticaNonValida(f"La statistica di sistema {s.codice} non si archivia.")
    if not archiviata:
        _flag_liberi(db, None, [f for f in catalogo.flag_di(db, [s.voce_id]).get(s.voce_id, ()) if f in FLAG])
    catalogo.imposta_stato(db, s.voce, archiviata)
    return s
