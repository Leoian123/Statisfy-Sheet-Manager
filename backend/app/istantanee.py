"""**Le istantanee del tempo asincrono: il seme** (D561, D561-T; studio del tempo asincrono §9, artefatto A005).

Un PG indietro deve leggere un PNG o un esemplare com'era al suo presente, anche se un PG più avanti lo ha già fatto
vivere oltre. Il seme è una **copia dello stato presa prima che cambi**:

- vale per un intervallo **[da, a)**: lo stato com'era da `da` fino al cambio che l'ha superato, all'ora `a`;
- nasce nel tempo pigro (`tempo.vivi`), prima che il portatore viva oltre la frontiera, e solo allora: con tutti i
  presenti uguali non nasce nessuna copia, e il programma fa ciò che faceva;
- vive e muore con la transazione di chi l'ha fatta nascere: una lettura che non salva non lascia né l'avanzamento né
  la copia (D388);
- due copie consecutive uguali diventano una sola, più lunga;
- nessuno scrive mai su una copia. Chi è indietro e agisce, agisce sul portatore vero, ed è un contatto (D473).

Chi legge a T (`tempo.leggi_a`) rimette la copia in un punto di salvataggio, la fa vivere col tempo pigro fino a T,
legge, e annulla: lo stato vero non cambia mai.

La copia tiene ciò che **il tempo e il gesto** cambiano (`TABELLE`, `FIGLIE`, `COLONNE`): un elenco solo, qui. Ciò che
cambia solo con la progressione (gradi, statistiche, titoli) non c'è. Regni e luoghi non hanno copie: ricordano a
modo loro (tensione 8 dello studio, da chiedere).

Le copie sotto la frontiera non si buttano ancora: la seconda metà della domanda 16 è aperta (Da confermare,
D561-T).
"""
from __future__ import annotations

from functools import cache

from sqlalchemy import Table, delete, func, insert, inspect, select, update
from sqlalchemy.orm import Session

from . import memo, registro
from .models import Base, CreaturaIstanza, Istantanea, Npc, TempoVissuto

# Le tabelle con una colonna `portatore_id` che il tempo e il gesto cambiano: risorse, status addosso, ricariche,
# scudo speso, scatti dei tratti, oggetti posseduti. **Per nome, a livello di schema** (scelta 5843): la copia tratta
# le righe come dati, senza leggerne le regole, come `persone._ripunta`; le regole di ogni tabella restano al suo
# modulo (ricariche, status_istanze, oggetti), che nessun altro importa.
TABELLE = ("pg_risorsa", "status_istanza", "ricarica", "passiva_spesa", "tratto_scatto", "oggetto_istanza")
# le righe che dipendono da una riga di TABELLE: (tabella, colonna verso il padre, padre)
FIGLIE = (("status_istanza_aggiunta", "status_istanza_id", "status_istanza"),)
# le colonne dell'entità stessa che cambiano col gioco
COLONNE: dict[type, tuple[str, ...]] = {Npc: ("si_trova_id", "scheda"), CreaturaIstanza: ("viva", "exp_pct", "livello")}

IN_LETTURA = "istantanee.in_lettura"  # dentro `tempo.leggi_a`: niente semi (tutto si annulla comunque)


def _t(nome: str) -> Table:
    return Base.metadata.tables[nome]


def _portano(db: Session, nome: str, pid: int) -> list[int]:
    """Di chi sono le righe di quella tabella: del portatore e, gli status, anche delle copie che ha (D715)."""
    if nome != "status_istanza":
        return [pid]
    c = _t("oggetto_istanza").c
    return [pid, *db.scalars(select(c.suo_portatore_id).where(c.portatore_id == pid, c.suo_portatore_id.is_not(None)))]


@cache
def _modello(nome: str) -> type:
    """Il modello della tabella: le letture passano dall'ORM, così vedono ciò che la sessione non ha ancora salvato."""
    return next(m.class_ for m in Base.registry.mappers if m.local_table is _t(nome))


def _riga(o) -> dict:
    m = inspect(type(o))
    return {c.name: getattr(o, m.get_property_by_column(c).key) for c in type(o).__table__.columns}


def fotografa(db: Session, p) -> dict:
    """Lo stato del portatore come sta adesso nel DB e nella sessione: {tabelle: {nome: [righe]}, entita: {colonna:
    valore}}. Le righe sono in ordine di id."""
    pid = p.portatore_id
    tab: dict[str, list[dict]] = {}
    for nome in TABELLE:
        m = _modello(nome)
        tab[nome] = [_riga(o) for o in db.scalars(select(m).where(m.portatore_id.in_(_portano(db, nome, pid))).order_by(m.id))]
    for nome, col, padre in FIGLIE:
        m = _modello(nome)
        ids = [r["id"] for r in tab[padre]]
        tab[nome] = [_riga(o) for o in db.scalars(
            select(m).where(getattr(m, col).in_(ids)).order_by(m.id))] if ids else []
    return {"tabelle": tab, "entita": {c: getattr(p, c) for c in COLONNE.get(type(p), ())}}


def frontiera(db: Session) -> int | None:
    """La frontiera vista dal seme: il presente più indietro fra i PG in conta (D470). Più prudente di
    `presenti.frontiera`: non toglie chi è fuori conta durante un evento (D474), quindi al più fa nascere una copia
    in più, mai una in meno. Una sola lettura, senza scrivere: si può chiedere dentro il tempo pigro."""
    return db.scalar(select(func.min(TempoVissuto.ora)).where(TempoVissuto.pg_id.is_not(None),
                                                              TempoVissuto.in_conta.is_(True)))


def seme(db: Session, p, da: int, a: int) -> Istantanea | None:
    """**Prima che `p` cambi** passando dall'ora `da` (la sua marca) all'ora `a`: se `a` supera la frontiera, la copia
    del suo stato com'è adesso vale per [da, a). Se l'ultima copia finisce a `da` ed è uguale, si allunga. Non salva."""
    if db.info.get(IN_LETTURA) or a <= da or not isinstance(p, (Npc, CreaturaIstanza)) or p.id is None:
        return None
    fr = frontiera(db)
    if fr is None or a <= fr:
        return None
    stato = fotografa(db, p)
    ultima = db.scalar(select(Istantanea).where(Istantanea.portatore_id == p.portatore_id)
                       .order_by(Istantanea.a.desc(), Istantanea.id.desc()).limit(1))
    if ultima is not None and ultima.a == da and ultima.stato == stato:
        ultima.a = a
        return ultima
    copia = Istantanea(portatore_id=p.portatore_id, da=da, a=a, stato=stato)
    db.add(copia)
    return copia


def di_ora(db: Session, portatore_id: int, ora: int) -> Istantanea | None:
    """La copia che vale all'ora `ora` (da ≤ ora < a), o None."""
    return db.scalar(select(Istantanea).where(Istantanea.portatore_id == portatore_id, Istantanea.da <= ora,
                                              Istantanea.a > ora)
                     .order_by(Istantanea.a.desc(), Istantanea.id.desc()).limit(1))


def di(db: Session, portatore_id: int) -> list[Istantanea]:
    """Le copie di un portatore, in ordine di tempo."""
    return list(db.scalars(select(Istantanea).where(Istantanea.portatore_id == portatore_id)
                           .order_by(Istantanea.da, Istantanea.id)))


def rimetti(db: Session, p, copia: Istantanea) -> None:
    """Rimette sulle righe vere lo stato della copia, con la marca del tempo vissuto a `da`. **Solo dentro un punto di
    salvataggio che poi si annulla** (`tempo.leggi_a`): fuori, riscriverebbe il passato."""
    pid = p.portatore_id
    ent = {c: copia.stato["entita"].get(c) for c in COLONNE.get(type(p), ())}
    righe = copia.stato["tabelle"]
    db.flush()
    for nome, col, padre in FIGLIE:
        db.execute(delete(_t(nome)).where(_t(nome).c[col].in_(
            select(_t(padre).c.id).where(_t(padre).c.portatore_id.in_(_portano(db, padre, pid))))))
    for nome in TABELLE:
        db.execute(delete(_t(nome)).where(_t(nome).c.portatore_id.in_(_portano(db, nome, pid))))
    # una copia che da allora è sparita ha portato via la sua riga `portatore`: torna con lei
    sue = {r["suo_portatore_id"] for r in righe.get("oggetto_istanza") or [] if r.get("suo_portatore_id") is not None}
    t = _t("portatore")
    if manca := sue - set(db.scalars(select(t.c.id).where(t.c.id.in_(sue)))):
        db.execute(insert(t), [{"id": i, "tipo": "copia"} for i in sorted(manca)])
    for nome in TABELLE + tuple(f for f, _, _ in FIGLIE):
        if righe.get(nome):
            db.execute(insert(_t(nome)), righe[nome])
    if ent:
        db.execute(update(type(p).__table__).where(type(p).__table__.c.id == p.id).values(**ent))
    db.execute(update(TempoVissuto.__table__).where(TempoVissuto.__table__.c.portatore_id == pid)
               .values(ora=copia.da))
    db.expire_all()
    memo.dimentica(db)
    registro.rettifica(db, pid)  # D609: le borse rimesse tornano con il registro, finché il punto di salvataggio vive
