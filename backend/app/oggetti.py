"""Gli oggetti, pacchetto A (D159–D170; docs/migrazione/archivio/OGGETTI_A.md): categorie, definizioni, istanze.

È il solo modulo che legge e scrive `categoria_oggetto`, `categoria_oggetto_genitore`, `oggetto`, `oggetto_categoria`,
`oggetto_slot`, `oggetto_requisito` e `oggetto_istanza`.

- **Le categorie** (D159, D160) sono voci del catalogo in un albero con più genitori: classificano soltanto. Nessuna
  funzione qui sotto, né altrove, legge una categoria per decidere qualcosa.
- **La definizione** (D163) è una voce del catalogo: categorie, slot che occupa (alternative di insiemi di slot,
  scelta 3010), requisiti per id, valore in corone (contratto, D161), peso, durabilità massima, se si impila.
- **L'istanza** (D163) è la copia di un portatore (PG, PNG o esemplare di creatura): quantità, durabilità attuale,
  alternativa di slot in cui è indossata (vuota = nella borsa).
- **Dare e spostare** (D168): il Master dà un oggetto del catalogo a un portatore e sposta un'istanza (o una parte di
  una pila) da un portatore a un altro. Le copie di un oggetto impilabile si uniscono in una sola istanza.
Il valore non si legge mai per calcolare nulla (D161); peso e durabilità si mostrano soltanto (D167).
"""
from __future__ import annotations

import math
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalogo
from .models import (_SLOT, CategoriaOggetto, CategoriaOggettoGenitore, Character, CreaturaIstanza, Npc, Oggetto,
                     OggettoCategoria, OggettoIstanza, OggettoRequisito, OggettoSlot, Statistica)

TIPO_CATEGORIA, TIPO_OGGETTO = "categoria_oggetto", "oggetto"
SLOT = _SLOT
QUANTITA_MAX = 10 ** 9
COPIE_MAX = 100  # quante istanze separate nascono al più in un gesto, per un oggetto che non si impila
NUMERO_MAX = 10 ** 12
ALTERNATIVE_MAX = len(SLOT)

Portatore = Character | Npc | CreaturaIstanza
COLONNA = {Character: "pg_id", Npc: "npc_id", CreaturaIstanza: "creatura_id"}
TIPI_PORTATORE = {"pg": Character, "npc": Npc, "creatura": CreaturaIstanza}  # come le rotte indicano il portatore
_MANCA = object()  # in `modifica`: campo non indicato

# ---------------------------------------------------------------- seed (D159, D169, D161)

# La tassonomia dell'autore (D159, completata da D169): macro categoria → sotto categorie. Valori di partenza: il Master
# li rinomina, li sposta e ne aggiunge. La revisione 0049 scrive lo stesso elenco sui DB esistenti.
TASSONOMIA = (
    ("Equipaggiamento", ("Armi", "Armature", "Scudi", "Accessori", "Munizioni")),
    ("Consumabili", ("Pozioni", "Cibo e bevande", "Pergamene magiche", "Consumabili utilitari", "Tinture alchemiche")),
    ("Materiali", ("Risorse grezze", "Materiali raffinati", "Componenti di creature", "Componenti arcane")),
    ("Reagenti", ("Catalizzatori", "Polveri arcane", "Essenze elementali", "Incensi rituali", "Sigilli magici")),
    ("Strumenti", ("Strumenti di raccolta", "Strumenti di lavorazione")),
    ("Reliquie", ("Chiavi", "Sigilli", "Mappe", "Artefatti antichi")),
    ("Valori", ("Monete", "Lingotti monetari", "Voucher", "Contratti", "Licenze")),
    ("Arredi", ("Mobili", "Decorazioni", "Trofei", "Illuminazione", "Tappeti", "Librerie")),
    ("Pet Items", ("Uova", "Sigilli di evocazione", "Equipaggiamento per pet", "Cibo per pet", "Armature per mount")),
    ("Libri", ("Libri abilità", "Grimori", "Tomi", "Diari")),
)
# Il terzo livello di D159: (genitore, figli)
SOTTO = (
    ("Armi", ("Armi a una mano", "Armi a due mani", "Armi ad asta", "Armi da tiro", "Armi da lancio", "Armi magiche")),
    ("Armature", ("Armature leggere", "Armature medie", "Armature pesanti")),
    ("Accessori", ("Anelli", "Collane", "Amuleti", "Bracciali", "Cinture", "Orecchini", "Talismani", "Mantelli",
                   "Spille")),
)
# Le monete (D161): oggetti del catalogo con una quantità, sotto Valori → Monete. Una Corona vale 1 corona (l'unità di
# conto); lo Scellino 1/20 di corona, **seed provvisorio** (D26): è la frazione che il tiro del bottino usava (0–19
# scellini accanto alle corone, rules.make_drop_profile). Il Master la corregge.
MONETE = (("Corona", 1.0, "La moneta d'oro dei regni: l'unità di conto del valore (D161)."),
          ("Scellino", 0.05, "La moneta minore."))
CATEGORIA_MONETE = "Monete"


class OggettoNonValido(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise OggettoNonValido(str(e)) from None


def _id(v) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) else None


# ---------------------------------------------------------------- categorie

def categoria(db: Session, categoria_id) -> CategoriaOggetto | None:
    i = _id(categoria_id)
    return db.get(CategoriaOggetto, i) if i is not None else None


def _categoria(db: Session, categoria_id) -> CategoriaOggetto:
    c = categoria(db, categoria_id)
    if c is None:
        raise OggettoNonValido("Categoria non trovata.")
    return c


def categoria_per_nome(db: Session, nome: str) -> CategoriaOggetto | None:
    v = catalogo.trova(db, TIPO_CATEGORIA, nome)
    return db.get(CategoriaOggetto, v.id) if v is not None else None


def _genitori_di(db: Session) -> dict[int, set[int]]:
    out: dict[int, set[int]] = {}
    for cid, gid in db.execute(select(CategoriaOggettoGenitore.categoria_id, CategoriaOggettoGenitore.genitore_id)):
        out.setdefault(cid, set()).add(gid)
    return out


def antenati(db: Session, categoria_id: int, genitori: dict[int, set[int]] | None = None) -> set[int]:
    """Tutte le categorie sopra questa, per ogni via (D160): un antenato comune a due genitori si conta una volta."""
    genitori = _genitori_di(db) if genitori is None else genitori
    visti: set[int] = set()
    da_fare = list(genitori.get(categoria_id, ()))
    while da_fare:
        g = da_fare.pop()
        if g not in visti:
            visti.add(g)
            da_fare.extend(genitori.get(g, ()))
    return visti


def _ids(valori, cosa: str) -> list[int]:
    if valori is None:
        return []
    if isinstance(valori, (str, bytes)) or not all(_id(v) is not None for v in valori):
        raise OggettoNonValido(f"{cosa}: un elenco di id.")
    return list(dict.fromkeys(valori))


def _imposta_genitori(db: Session, c: CategoriaOggetto, genitori) -> None:
    voluti = _ids(genitori, "Genitori")
    for g in voluti:
        _categoria(db, g)
    if c.voce_id in voluti:
        raise OggettoNonValido("Una categoria non sta sotto sé stessa.")
    tutti = _genitori_di(db)
    tutti[c.voce_id] = set(voluti)
    if c.voce_id in antenati(db, c.voce_id, tutti):
        raise OggettoNonValido("Così la categoria finirebbe sotto una sua sotto categoria: l'albero non ha cicli.")
    for riga in list(db.scalars(select(CategoriaOggettoGenitore).where(CategoriaOggettoGenitore.categoria_id == c.voce_id))):
        if riga.genitore_id not in voluti:
            db.delete(riga)
    db.flush()
    gia = set(db.scalars(select(CategoriaOggettoGenitore.genitore_id)
                         .where(CategoriaOggettoGenitore.categoria_id == c.voce_id)))
    for g in voluti:
        if g not in gia:
            db.add(CategoriaOggettoGenitore(categoria_id=c.voce_id, genitore_id=g))
    db.flush()


def crea_categoria(db: Session, nome: str, *, descrizione: str | None = None, genitori=(), alias=(),
                   creata_da: int | None = None) -> CategoriaOggetto:
    """Nuova categoria degli oggetti, sotto i `genitori` indicati per id (nessuno = macro categoria)."""
    voce = _voce(catalogo.crea, db, TIPO_CATEGORIA, nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato="definita")
    c = CategoriaOggetto(voce_id=voce.id, voce=voce)
    db.add(c)
    db.flush()
    _imposta_genitori(db, c, genitori)
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    return c


def modifica_categoria(db: Session, categoria_id: int, *, nome=_MANCA, descrizione=_MANCA, genitori=_MANCA,
                       alias=_MANCA) -> CategoriaOggetto:
    c = _categoria(db, categoria_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, c.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, c.voce, descrizione)
    if genitori is not _MANCA:
        _imposta_genitori(db, c, genitori or ())
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, c.voce, alias or ())
    catalogo.definisci(db, c.voce)
    db.flush()
    return c


def archivia_categoria(db: Session, categoria_id: int, archiviata: bool = True) -> CategoriaOggetto:
    """Una categoria archiviata non si propone più; gli oggetti e le sotto categorie che la indicano la conservano."""
    c = _categoria(db, categoria_id)
    catalogo.imposta_stato(db, c.voce, archiviata)
    return c


def categorie(db: Session) -> list[dict]:
    """Le categorie in ordine alfabetico, archiviate comprese: [{id, nome, descrizione, alias, genitori: [id],
    figli: quante sotto categorie, oggetti: quante definizioni la indicano direttamente, archiviata}]."""
    tutte = sorted(db.scalars(select(CategoriaOggetto)), key=lambda c: c.voce.nome_norm)
    genitori = _genitori_di(db)
    figli: dict[int, int] = {}
    for cid, gs in genitori.items():
        for g in gs:
            figli[g] = figli.get(g, 0) + 1
    quanti = dict(db.execute(select(OggettoCategoria.categoria_id, func.count())
                             .group_by(OggettoCategoria.categoria_id)).all())
    alias = catalogo.alias_di(db, [c.voce_id for c in tutte])
    return [{"id": c.voce_id, "nome": c.voce.nome, "descrizione": c.voce.descrizione or "",
             "alias": alias.get(c.voce_id, []), "genitori": sorted(genitori.get(c.voce_id, ())),
             "figli": figli.get(c.voce_id, 0), "oggetti": quanti.get(c.voce_id, 0),
             "archiviata": c.voce.stato == "archiviata"} for c in tutte]


# ---------------------------------------------------------------- definizioni

def definizione(db: Session, oggetto_id) -> Oggetto | None:
    i = _id(oggetto_id)
    return db.get(Oggetto, i) if i is not None else None


def _oggetto(db: Session, oggetto_id) -> Oggetto:
    o = definizione(db, oggetto_id)
    if o is None:
        raise OggettoNonValido("Oggetto non trovato.")
    return o


def per_nome(db: Session, nome: str) -> Oggetto | None:
    v = catalogo.trova(db, TIPO_OGGETTO, nome)
    return db.get(Oggetto, v.id) if v is not None else None


def _numero(v, cosa: str, *, intero: bool = False, minimo: float = 0) -> float | int | None:
    """Un numero facoltativo dell'editor: vuoto = non definito (D6), mai zero al suo posto."""
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise OggettoNonValido(f"{cosa}: un numero, oppure vuoto (non definito).")
    if intero and float(v) != int(v):
        raise OggettoNonValido(f"{cosa}: un intero, oppure vuoto (non definito).")
    if v < minimo or v > NUMERO_MAX:
        raise OggettoNonValido(f"{cosa}: da {minimo:g} in su, oppure vuoto (non definito).")
    return int(v) if intero else float(v)


def _slot(alternative) -> list[list[str]]:
    """Le alternative di slot (scelta 3010): un elenco di insiemi di slot del vocabolario chiuso. Ogni alternativa ha
    almeno uno slot, senza doppioni; due alternative uguali sono una sola. L'ordine dato resta (1, 2, …)."""
    if alternative is None:
        return []
    if isinstance(alternative, (str, bytes)) or not all(isinstance(a, (list, tuple)) for a in alternative):
        raise OggettoNonValido("Slot: un elenco di alternative, ciascuna un elenco di slot.")
    if len(alternative) > ALTERNATIVE_MAX:
        raise OggettoNonValido(f"Slot: al massimo {ALTERNATIVE_MAX} alternative.")
    out: list[list[str]] = []
    viste: set[frozenset] = set()
    for i, a in enumerate(alternative, 1):
        if not a:
            raise OggettoNonValido(f"Slot: l'alternativa {i} è vuota.")
        ignoti = [s for s in a if s not in SLOT]
        if ignoti:
            raise OggettoNonValido(f"Slot sconosciuto: {ignoti[0]}. Valgono: {', '.join(SLOT)}.")
        if len(set(a)) != len(a):
            raise OggettoNonValido(f"Slot: l'alternativa {i} ripete uno slot.")
        if frozenset(a) not in viste:
            viste.add(frozenset(a))
            out.append(list(a))
    return out


def _requisiti(db: Session, righe) -> list[tuple[int, float]]:
    """I requisiti sulle statistiche: [{statistica_id, valore}], per id (D6), una riga per statistica."""
    if righe is None:
        return []
    if isinstance(righe, (str, bytes)) or not all(isinstance(r, dict) for r in righe):
        raise OggettoNonValido("Requisiti: un elenco di {statistica_id, valore}.")
    out: dict[int, float] = {}
    for r in righe:
        sid = _id(r.get("statistica_id"))
        if sid is None or db.get(Statistica, sid) is None:
            raise OggettoNonValido("Requisito: statistica non trovata.")
        if sid in out:
            raise OggettoNonValido("Requisiti: una statistica compare due volte.")
        v = _numero(r.get("valore"), "Requisito", minimo=0)
        if v is None or v <= 0:
            raise OggettoNonValido("Requisito: il valore minimo è un numero maggiore di 0.")
        out[sid] = v
    return list(out.items())


def _imposta_categorie(db: Session, o: Oggetto, ids) -> None:
    voluti = _ids(ids, "Categorie")
    for c in voluti:
        _categoria(db, c)
    for riga in list(db.scalars(select(OggettoCategoria).where(OggettoCategoria.oggetto_id == o.voce_id))):
        if riga.categoria_id not in voluti:
            db.delete(riga)
    db.flush()
    gia = set(db.scalars(select(OggettoCategoria.categoria_id).where(OggettoCategoria.oggetto_id == o.voce_id)))
    for c in voluti:
        if c not in gia:
            db.add(OggettoCategoria(oggetto_id=o.voce_id, categoria_id=c))
    db.flush()


def _imposta_slot(db: Session, o: Oggetto, alternative: list[list[str]]) -> None:
    for riga in list(db.scalars(select(OggettoSlot).where(OggettoSlot.oggetto_id == o.voce_id))):
        db.delete(riga)
    db.flush()
    for i, a in enumerate(alternative, 1):
        for s in a:
            db.add(OggettoSlot(oggetto_id=o.voce_id, alternativa=i, slot=s))
    db.flush()


def _imposta_requisiti(db: Session, o: Oggetto, righe: list[tuple[int, float]]) -> None:
    for riga in list(db.scalars(select(OggettoRequisito).where(OggettoRequisito.oggetto_id == o.voce_id))):
        db.delete(riga)
    db.flush()
    for sid, v in righe:
        db.add(OggettoRequisito(oggetto_id=o.voce_id, statistica_id=sid, valore=v))
    db.flush()


def crea(db: Session, nome: str, *, descrizione: str | None = None, categorie=(), slot=(), requisiti=(),
         livello_richiesto: int | None = None, valore: float | None = None, peso: float | None = None,
         durabilita_max: int | None = None, impilabile: bool = False, alias=(), creata_da: int | None = None) -> Oggetto:
    """Nuova definizione di oggetto nel catalogo (D163). Bastano id e nome (D6): ogni altro campo vuoto = non definito."""
    alternative, req = _slot(slot), _requisiti(db, requisiti)
    campi = {"livello_richiesto": _numero(livello_richiesto, "Livello richiesto", intero=True, minimo=1),
             "valore": _numero(valore, "Valore"), "peso": _numero(peso, "Peso"),
             "durabilita_max": _numero(durabilita_max, "Durabilità massima", intero=True, minimo=1)}
    voce = _voce(catalogo.crea, db, TIPO_OGGETTO, nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato="definita")
    o = Oggetto(voce_id=voce.id, impilabile=bool(impilabile), voce=voce, **campi)
    db.add(o)
    db.flush()
    _imposta_categorie(db, o, categorie)
    _imposta_slot(db, o, alternative)
    _imposta_requisiti(db, o, req)
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    return o


def modifica(db: Session, oggetto_id: int, *, nome=_MANCA, descrizione=_MANCA, categorie=_MANCA, slot=_MANCA,
             requisiti=_MANCA, livello_richiesto=_MANCA, valore=_MANCA, peso=_MANCA, durabilita_max=_MANCA,
             impilabile=_MANCA, alias=_MANCA) -> Oggetto:
    """Cambia una definizione: le istanze la indicano per id e la seguono (D1, D6). Un'istanza indossata in
    un'alternativa di slot che non c'è più torna nella borsa."""
    o = _oggetto(db, oggetto_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, o.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, o.voce, descrizione)
    if categorie is not _MANCA:
        _imposta_categorie(db, o, categorie or ())
    if slot is not _MANCA:
        alternative = _slot(slot or ())
        prima = alternative_di(db, [o.voce_id]).get(o.voce_id, [])
        _imposta_slot(db, o, alternative)
        for ist in db.scalars(select(OggettoIstanza).where(OggettoIstanza.oggetto_id == o.voce_id,
                                                           OggettoIstanza.alternativa.is_not(None))):
            vecchia = prima[ist.alternativa - 1] if ist.alternativa <= len(prima) else None
            nuova = alternative[ist.alternativa - 1] if ist.alternativa <= len(alternative) else None
            if vecchia is None or nuova is None or set(vecchia) != set(nuova):
                ist.alternativa = None
    if requisiti is not _MANCA:
        _imposta_requisiti(db, o, _requisiti(db, requisiti or ()))
    if livello_richiesto is not _MANCA:
        o.livello_richiesto = _numero(livello_richiesto, "Livello richiesto", intero=True, minimo=1)
    if valore is not _MANCA:
        o.valore = _numero(valore, "Valore")
    if peso is not _MANCA:
        o.peso = _numero(peso, "Peso")
    if durabilita_max is not _MANCA:
        o.durabilita_max = _numero(durabilita_max, "Durabilità massima", intero=True, minimo=1)
    if impilabile is not _MANCA:
        o.impilabile = bool(impilabile)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, o.voce, alias or ())
    catalogo.definisci(db, o.voce)
    db.flush()
    return o


def archivia(db: Session, oggetto_id: int, archiviata: bool = True) -> Oggetto:
    """Un oggetto archiviato non si propone più e non si dà; chi ne ha una copia la conserva."""
    o = _oggetto(db, oggetto_id)
    catalogo.imposta_stato(db, o.voce, archiviata)
    return o


def alternative_di(db: Session, oggetto_ids) -> dict[int, list[list[str]]]:
    """Le alternative di slot di più definizioni: {id: [[slot, …], …]} nell'ordine delle alternative."""
    ids = sorted({i for i in oggetto_ids if i is not None})
    out: dict[int, dict[int, list[str]]] = {}
    if ids:
        for oid, alt, s in db.execute(select(OggettoSlot.oggetto_id, OggettoSlot.alternativa, OggettoSlot.slot)
                                      .where(OggettoSlot.oggetto_id.in_(ids))):
            out.setdefault(oid, {}).setdefault(alt, []).append(s)
    ordine = {s: i for i, s in enumerate(SLOT)}
    return {oid: [sorted(alts[k], key=ordine.__getitem__) for k in sorted(alts)] for oid, alts in out.items()}


def _per_definizione(db: Session, tabella, colonna, ids) -> dict[int, list]:
    out: dict[int, list] = {}
    if ids:
        for riga in db.scalars(select(tabella).where(tabella.oggetto_id.in_(ids))):
            out.setdefault(riga.oggetto_id, []).append(getattr(riga, colonna) if colonna else riga)
    return out


def definizioni(db: Session, ids=None) -> list[dict]:
    """Le definizioni in ordine alfabetico, archiviate comprese (o solo quelle di `ids`): [{id, nome, descrizione,
    alias, categorie: [id], slot: [[slot]], requisiti: [{statistica_id, codice, valore}], livello_richiesto, valore,
    peso, durabilita_max, impilabile, copie: quante istanze ne esistono, archiviata}]."""
    q = select(Oggetto)
    if ids is not None:
        q = q.where(Oggetto.voce_id.in_(sorted(set(ids))))
    tutte = sorted(db.scalars(q), key=lambda o: o.voce.nome_norm)
    ids_ = [o.voce_id for o in tutte]
    cat = _per_definizione(db, OggettoCategoria, "categoria_id", ids_)
    req = _per_definizione(db, OggettoRequisito, None, ids_)
    alt = alternative_di(db, ids_)
    alias = catalogo.alias_di(db, ids_)
    codici = {s.voce_id: s.codice for s in db.scalars(select(Statistica))}
    copie = dict(db.execute(select(OggettoIstanza.oggetto_id, func.count()).group_by(OggettoIstanza.oggetto_id)).all())
    return [{"id": o.voce_id, "nome": o.voce.nome, "descrizione": o.voce.descrizione or "",
             "alias": alias.get(o.voce_id, []), "categorie": sorted(cat.get(o.voce_id, [])),
             "slot": alt.get(o.voce_id, []),
             "requisiti": [{"statistica_id": r.statistica_id, "codice": codici.get(r.statistica_id, ""),
                            "valore": _pulito(r.valore)}
                           for r in sorted(req.get(o.voce_id, []), key=lambda r: r.statistica_id)],
             "livello_richiesto": o.livello_richiesto, "valore": _pulito(o.valore), "peso": _pulito(o.peso),
             "durabilita_max": o.durabilita_max, "impilabile": bool(o.impilabile),
             "copie": copie.get(o.voce_id, 0), "archiviata": o.voce.stato == "archiviata"} for o in tutte]


def _pulito(v):
    if v is None:
        return None
    return int(v) if float(v).is_integer() else v


# ---------------------------------------------------------------- portatori e istanze

def portatore(db: Session, tipo: str, pid) -> Portatore | None:
    """Il portatore indicato da tipo («pg», «npc», «creatura») e id; None se non esiste."""
    modello = TIPI_PORTATORE.get(tipo)
    i = _id(pid)
    return db.get(modello, i) if modello is not None and i is not None else None


def _colonna(p: Portatore):
    return getattr(OggettoIstanza, COLONNA[type(p)])


def _di_chi(ist: OggettoIstanza) -> dict:
    return {COLONNA[m]: getattr(ist, COLONNA[m]) for m in COLONNA}


def _metti(ist: OggettoIstanza, p: Portatore) -> None:
    for m, col in COLONNA.items():
        setattr(ist, col, p.id if isinstance(p, m) else None)


def istanza(db: Session, istanza_id) -> OggettoIstanza | None:
    i = _id(istanza_id)
    return db.get(OggettoIstanza, i) if i is not None else None


def istanza_esistente(db: Session, istanza_id) -> OggettoIstanza:
    ist = istanza(db, istanza_id)
    if ist is None:
        raise OggettoNonValido("Istanza non trovata.")
    return ist


def portatore_di(db: Session, ist: OggettoIstanza) -> Portatore:
    for m, col in COLONNA.items():
        if getattr(ist, col) is not None:
            return db.get(m, getattr(ist, col))
    raise OggettoNonValido("Istanza senza portatore.")  # pragma: no cover: lo vieta il vincolo del database


def _quantita(v) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= QUANTITA_MAX:
        raise OggettoNonValido(f"La quantità è un intero da 1 a {QUANTITA_MAX}.")
    return v


def _pila(db: Session, p: Portatore, oggetto_id: int, durabilita: int | None,
          tranne: int | None = None) -> OggettoIstanza | None:
    """La pila dello stesso oggetto impilabile che il portatore ha già nella borsa, con la stessa durabilità (scelta
    3022): le copie arrivate si uniscono a lei."""
    q = select(OggettoIstanza).where(_colonna(p) == p.id, OggettoIstanza.oggetto_id == oggetto_id,
                                     OggettoIstanza.alternativa.is_(None))
    q = q.where(OggettoIstanza.durabilita.is_(None) if durabilita is None else OggettoIstanza.durabilita == durabilita)
    if tranne is not None:
        q = q.where(OggettoIstanza.id != tranne)
    return db.scalars(q.order_by(OggettoIstanza.id)).first()


def _nuova(db: Session, p: Portatore, oggetto_id: int, quantita: int, durabilita: int | None) -> OggettoIstanza:
    ist = OggettoIstanza(oggetto_id=oggetto_id, quantita=quantita, durabilita=durabilita, created_at=_ora())
    _metti(ist, p)
    db.add(ist)
    db.flush()
    return ist


def dai(db: Session, p: Portatore, oggetto_id: int, quantita: int = 1) -> list[OggettoIstanza]:
    """**Il Master dà un oggetto del catalogo** a un portatore (D168), nella borsa. Un oggetto impilabile si unisce
    alla pila che il portatore ha già (una sola istanza con la quantità); uno che non si impila dà `quantita` istanze
    da 1. La durabilità attuale parte dalla massima della definizione (vuota se non è definita).
    Ritorna le istanze toccate."""
    o = _oggetto(db, oggetto_id)
    if o.voce.stato == "archiviata":
        raise OggettoNonValido(f"«{o.voce.nome}» è archiviato: riportalo nel catalogo per darlo.")
    quantita = _quantita(quantita)
    dur = o.durabilita_max
    if o.impilabile:
        pila = _pila(db, p, o.voce_id, dur)
        if pila is not None:
            pila.quantita = _quantita(pila.quantita + quantita)
            db.flush()
            return [pila]
        return [_nuova(db, p, o.voce_id, quantita, dur)]
    if quantita > COPIE_MAX:
        raise OggettoNonValido(f"«{o.voce.nome}» non si impila: se ne danno al più {COPIE_MAX} copie per volta.")
    return [_nuova(db, p, o.voce_id, 1, dur) for _ in range(quantita)]


def sposta(db: Session, istanza_id: int, verso: Portatore, quantita: int | None = None) -> OggettoIstanza:
    """**Un'istanza passa a un altro portatore** (D168: scambio, furto, bottino raccolto), tutta o una parte della
    pila (`quantita`; vuota = tutta). Arriva nella borsa: chi la indossava se la toglie. Un oggetto impilabile si unisce
    alla pila che il nuovo portatore ha già. Ritorna l'istanza arrivata."""
    ist = istanza_esistente(db, istanza_id)
    da = portatore_di(db, ist)
    q = ist.quantita if quantita is None else _quantita(quantita)
    if q > ist.quantita:
        raise OggettoNonValido(f"La pila ha {ist.quantita} copie: non se ne spostano {q}.")
    if type(da) is type(verso) and da.id == verso.id:
        raise OggettoNonValido("L'istanza è già di questo portatore.")
    impilabile = bool(ist.oggetto.impilabile)
    pila = _pila(db, verso, ist.oggetto_id, ist.durabilita, tranne=ist.id) if impilabile else None
    if q == ist.quantita:
        if pila is not None:
            pila.quantita = _quantita(pila.quantita + q)
            db.delete(ist)
            db.flush()
            return pila
        _metti(ist, verso)
        ist.alternativa = None
        db.flush()
        return ist
    ist.quantita -= q
    if pila is not None:
        pila.quantita = _quantita(pila.quantita + q)
        db.flush()
        return pila
    return _nuova(db, verso, ist.oggetto_id, q, ist.durabilita)


def togli(db: Session, istanza_id: int, quantita: int | None = None) -> None:
    """Toglie un'istanza, oppure `quantita` copie della sua pila: a quantità zero l'istanza sparisce (D166)."""
    ist = istanza_esistente(db, istanza_id)
    q = ist.quantita if quantita is None else _quantita(quantita)
    if q > ist.quantita:
        raise OggettoNonValido(f"La pila ha {ist.quantita} copie: non se ne tolgono {q}.")
    if q == ist.quantita:
        db.delete(ist)
    else:
        ist.quantita -= q
    db.flush()


def di(db: Session, p: Portatore) -> list[dict]:
    """Le istanze di un portatore, in ordine di arrivo: [{id, oggetto_id, nome, descrizione, quantita, durabilita,
    durabilita_max, alternativa, indossata: [slot] (vuota = nella borsa), impilabile, peso, valore, categorie: [id],
    archiviato}]. Nome e dati si leggono adesso dalla definizione (D1): l'istanza non ne copia nulla."""
    righe = list(db.scalars(select(OggettoIstanza).where(_colonna(p) == p.id).order_by(OggettoIstanza.id)))
    ids = {r.oggetto_id for r in righe}
    alt = alternative_di(db, ids)
    cat = _per_definizione(db, OggettoCategoria, "categoria_id", sorted(ids))
    out = []
    for r in righe:
        o = r.oggetto
        alts = alt.get(o.voce_id, [])
        out.append({"id": r.id, "oggetto_id": o.voce_id, "nome": o.voce.nome, "descrizione": o.voce.descrizione or "",
                    "quantita": r.quantita, "durabilita": r.durabilita, "durabilita_max": o.durabilita_max,
                    "alternativa": r.alternativa,
                    "indossata": alts[r.alternativa - 1] if r.alternativa and r.alternativa <= len(alts) else [],
                    "impilabile": bool(o.impilabile), "peso": _pulito(o.peso), "valore": _pulito(o.valore),
                    "categorie": sorted(cat.get(o.voce_id, [])), "archiviato": o.voce.stato == "archiviata"})
    return out


# ---------------------------------------------------------------- seed

def assicura_seed(db: Session) -> None:
    """La tassonomia di partenza (D159, D169) e le monete (D161), se il catalogo degli oggetti è vuoto. DB di sviluppo
    o di test appena svuotato; la revisione 0049 fa lo stesso sui DB esistenti."""
    if db.scalar(select(func.count()).select_from(CategoriaOggetto)) == 0:
        ids: dict[str, int] = {}
        for macro, figli in TASSONOMIA:
            ids[macro] = crea_categoria(db, macro).voce_id
            for f in figli:
                ids[f] = crea_categoria(db, f, genitori=[ids[macro]]).voce_id
        for padre, figli in SOTTO:
            for f in figli:
                ids[f] = crea_categoria(db, f, genitori=[ids[padre]]).voce_id
    if db.scalar(select(func.count()).select_from(Oggetto)) == 0:
        monete = categoria_per_nome(db, CATEGORIA_MONETE)
        for nome, valore, descr in MONETE:
            crea(db, nome, descrizione=descr, categorie=[monete.voce_id] if monete else [], valore=valore, peso=None,
                 impilabile=True)
