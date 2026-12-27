"""Gli oggetti (D159–D170; docs/migrazione/archivio/OGGETTI_A.md e OGGETTI_B.md): categorie, definizioni, istanze,
e ciò che un oggetto fa (pacchetto B).

È il solo modulo che legge e scrive `categoria_oggetto`, `categoria_oggetto_genitore`, `oggetto`, `oggetto_categoria`,
`oggetto_slot`, `oggetto_requisito` e `oggetto_istanza`.

- **Le categorie** (D159, D160) sono voci del catalogo in un albero con più genitori: classificano soltanto. Nessuna
  funzione qui sotto, né altrove, legge una categoria per decidere qualcosa.
- **La definizione** (D163) è una voce del catalogo: categorie, slot che occupa (alternative di insiemi di slot,
  scelta 3010), requisiti per id, valore in corone (contratto, D161), peso, durabilità massima, se si impila.
- **L'istanza** (D163) è la copia di un portatore (PG, PNG o esemplare di creatura): quantità, durabilità attuale,
  alternativa di slot in cui è indossata (vuota = nella borsa).
- **Dare e spostare** (D168): il Master dà un oggetto del catalogo a un portatore e sposta un'istanza (o una parte di
  una pila) da un portatore a un altro. Le copie di un oggetto impilabile si uniscono in una sola istanza. Un oggetto
  con le cariche sull'istanza non si impila (D204): ogni copia è un'istanza con le sue cariche.
- **Indossare e togliere** (D163, D6; pacchetto B): un'istanza si indossa in una delle alternative di slot della sua
  definizione e le occupa tutte; ciò che occupava uno di quegli slot torna nella borsa (uno slot, un'istanza). Nessun
  caso «due mani»: un'arma a due mani è un'alternativa con due slot.
- **I requisiti** (D649) vietano di indossare: `indossa` si ferma se ne manca uno (`requisiti_mancanti`). Ciò che è già
  indossato resta addosso anche se poi un requisito viene meno. Quanto contano lo dice la derivata «Quota dei
  requisiti»: una passiva o uno status la abbassa fino a 0, cioè esente (`requisiti_per`).
- **Le opere** (D682) sono oggetti con la loro riga in `opera` (app/opere.py): qui si copia la definizione di partenza
  (`copia_per_opera`) e si porta una copia su un'opera nuova (`trasforma`). L'elenco del catalogo non le comprende.
- **L'oggetto è una fonte** (D113, D164, D135, D136), con lo stesso meccanismo di titoli, classi e dei: ciò che
  concede (`concessione`) e le statistiche che dà (`fonte_statistica`), ognuna con la condizione «mentre indossato» o
  «mentre posseduto» (`vale_se`). Si registra in app/concessioni.py con i due **stati** in cui si detiene: posseduto
  (una copia qualsiasi) e indossato (una copia indossata). Ogni gesto che cambia lo stato di un portatore (dare,
  spostare, togliere, indossare, consumare) lo dice alle concessioni (`_cambio`): ciò che è non vincolato si consegna
  quando lo stato comincia, ciò che è vincolato vale finché lo stato dura. La stessa abilità da più oggetti è una sola
  istanza (app/concessioni.py `allinea`).
- **L'uso** (D165, D166, D174): un'abilità del catalogo che si usa (attiva, skill o incantesimo) indicata dalla
  definizione (`uso_id`), con la sua meccanica, i suoi costi, la sua ricarica e i suoi bersagli, eseguita al grado
  scritto sulla definizione (`uso_grado`): il grado e le sfere di chi la usa non contano; si usa mentre è indossato o
  mentre è posseduto (`uso_vale_se`).
- **Una sola consegna e «vincolata» proposta** (D172, D173): registrandosi come fonte l'oggetto dichiara che le sue
  concessioni di abilità e status nascono vincolate e che una non vincolata si consegna una volta per personaggio.
- **I requisiti** si guardano senza ciò che l'oggetto stesso dà (D177).
- **Il giocatore** passa ad altri PG e butta le copie del suo PG (D180), con `sposta` e `togli` (routers/oggetti_pg.py).
  Il motore la riceve fra le azioni del portatore (`usi_per_motore`) e la esegue come ogni abilità. Se l'uso
  consuma (`uso_consuma`), usarlo toglie una copia (`consuma`): a zero l'istanza sparisce. L'arma è un oggetto il cui
  uso è un attacco: chi ne impugna due ha due attacchi; senza, resta l'attacco base (D165).
Il valore lo leggono il registro (app/registro.py) e i pagamenti (app/valute.py, D605); il peso si mostra soltanto (D167).
- **Usare un oggetto lo consuma** (D660, D661, D716): `logora` mette sulla copia lo status «in uso» del catalogo; il resto (quanto ci si
  consuma, a quanto si rompe) lo dicono gli status che il Master ha scritto.
"""
from __future__ import annotations

import math
from collections.abc import Iterable
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from .portatore import e_portatore, Portatore
from . import portatore as PT
from . import calcolo, catalogo, catena, concessioni, etichette, memo, registro, rules, status
from . import lettura_opere as LO
from . import libro_aperto as LA
from . import status as ST
from . import status_copia as SC
from . import status_istanze as SI
from .applicazione import MAX_SECONDI
from .mech import agisce_su_oggetto
from .models import (_VALE_SE, Abilita, Campaign, CategoriaOggetto, CategoriaOggettoGenitore, Character, MaterialeRiga,
                     Npc, Oggetto, OggettoCategoria, OggettoInsegna, OggettoIstanza, OggettoRequisito, OggettoSlot,
                     Opera, OperaPassa, Slot, Statistica, Status, StatusIstanza, Voce, VoceEtichetta, VoceFlag)

TIPO_CATEGORIA, TIPO_OGGETTO = "categoria_oggetto", "oggetto"
QUANTITA_MAX = 10 ** 9
COPIE_MAX = 100  # quante istanze separate nascono al più in un gesto, per un oggetto che non si impila
NUMERO_MAX = 10 ** 12
ALTERNATIVE_MAX = 16  # un tetto tecnico

_MANCA = object()  # in `modifica`: campo non indicato
# D164: gli stati in cui un oggetto si detiene, come fonte. Il primo è quello che l'editor propone
POSSEDUTO, INDOSSATO = SC.POSSEDUTO, SC.INDOSSATO
STATI = (INDOSSATO, POSSEDUTO)
assert set(STATI) == set(_VALE_SE)
# D703: mentre il portatore lo studia, anche se non ne ha una copia. Vale per ciò che l'oggetto concede, non per le
# statistiche che dà né per il suo uso
STUDIATO = SC.STUDIATO
STATI_CONCESSIONE = (*STATI, STUDIATO)
_STUDIO: ContextVar[tuple[int, int] | None] = ContextVar("statisfy_studio", default=None)  # (portatore, oggetto)
TIPO_FONTE = "oggetto"
PREFISSO_USO = "ogg:"  # la chiave nel motore dell'uso di un'istanza: "ogg:<id dell'istanza>"
# D166, D174, D182: l'uso di un oggetto è un'abilità del catalogo che si usa (segue le regole di ogni azione): un'attiva,
# una skill, un incantesimo (una pergamena lancia proprio quell'incantesimo) o un miracolo, la cui potenza viene dalla
# Fede di chi usa l'oggetto (D182). Una passiva non si usa.
TIPI_USO = ("attiva", "skill", "incantesimo", "miracolo")
GRADO_USO_MAX = 99  # come il grado di una concessione (app/concessioni.py)
CARICHE_MAX = 10 ** 6  # quante cariche al più ha una copia (D166)
VALORE_USO_MAX = 1e9  # D506: il numero fisso dell'effetto di un oggetto
RICARICA_MAX_S = 1000 * 365 * 86400  # una ricarica di mille anni di gioco è già molto (D73: senza un tetto di regola)
CON_ATTACCO = "attacco"  # il tipo di meccanica di un attacco: un oggetto indossato con un uso così è un'arma (D165)

# D325: una valuta è un oggetto di Valori o di una sua sotto categoria; è la categoria di partenza della campagna
# (`campaigns.categoria_monete_id`), che il Master può restringere. Le monete del seme stanno sotto «Monete».
CATEGORIA_VALUTE = "Valori"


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
    with se_cambiano_le_monete(db):
        _scrivi_genitori(db, c, genitori)


def _scrivi_genitori(db: Session, c: CategoriaOggetto, genitori) -> None:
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


def _slot(db: Session, alternative) -> list[list[int]]:
    """Le alternative di slot (scelta 3010): un elenco di insiemi di slot del catalogo, per id
    (alla soglia anche la chiave o il nome: `riferimenti.slot`). Ogni alternativa ha almeno uno slot, senza doppioni; due alternative uguali sono una sola. L'ordine dato resta (1, 2, …)."""
    if alternative is None:
        return []
    if isinstance(alternative, (str, bytes)) or not all(isinstance(a, (list, tuple)) for a in alternative):
        raise OggettoNonValido("Slot: un elenco di alternative, ciascuna un elenco di slot.")
    if len(alternative) > ALTERNATIVE_MAX:
        raise OggettoNonValido(f"Slot: al massimo {ALTERNATIVE_MAX} alternative.")
    from . import riferimenti  # import locale: serve solo alla soglia
    out: list[list[int]] = []
    viste: set[frozenset] = set()
    for i, a in enumerate(alternative, 1):
        if not a:
            raise OggettoNonValido(f"Slot: l'alternativa {i} è vuota.")
        try:
            a = [riferimenti.slot(db, s) for s in a]
        except riferimenti.RiferimentoNonValido as ex:
            raise OggettoNonValido(str(ex)) from None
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
    with se_cambiano_le_monete(db):
        _scrivi_categorie(db, o, ids)


def _scrivi_categorie(db: Session, o: Oggetto, ids) -> None:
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


def _imposta_slot(db: Session, o: Oggetto, alternative: list[list[int]]) -> None:
    for riga in list(db.scalars(select(OggettoSlot).where(OggettoSlot.oggetto_id == o.voce_id))):
        db.delete(riga)
    db.flush()
    for i, a in enumerate(alternative, 1):
        for s in a:
            db.add(OggettoSlot(oggetto_id=o.voce_id, alternativa=i, slot_id=s))
    db.flush()


def _imposta_requisiti(db: Session, o: Oggetto, righe: list[tuple[int, float]]) -> None:
    for riga in list(db.scalars(select(OggettoRequisito).where(OggettoRequisito.oggetto_id == o.voce_id))):
        db.delete(riga)
    db.flush()
    for sid, v in righe:
        db.add(OggettoRequisito(oggetto_id=o.voce_id, statistica_id=sid, valore=v))
    db.flush()


def _rarita(db: Session, v) -> int | None:
    """La rarità: l'**id** di una rarità del catalogo (D464); alla soglia anche la chiave o il nome
    (`riferimenti.rarita`). Vuota = non ancora definita (D6)."""
    from . import riferimenti  # import locale: il traduttore dei riferimenti dipende dal catalogo
    try:
        return riferimenti.rarita(db, v)
    except riferimenti.RiferimentoNonValido as e:
        raise OggettoNonValido(str(e)) from None


def crea(db: Session, nome: str, *, descrizione: str | None = None, categorie=(), slot=(), requisiti=(),
         livello_richiesto: int | None = None, valore: float | None = None, peso: float | None = None,
         durabilita_max: int | None = None, impilabile: bool = False, alias=(), creata_da: int | None = None,
         abbozzo: bool = False, slot_incantesimi: int | None = None, rarita: str | None = None,
         danno_base: float | None = None) -> Oggetto:
    """Nuova definizione di oggetto nel catalogo (D163). Bastano id e nome (D6): ogni altro campo vuoto = non definito.
    `abbozzo`: nata al volo da un nome scritto altrove, resta da completare finché non la si modifica."""
    alternative, req = _slot(db, slot), _requisiti(db, requisiti)
    campi = {"livello_richiesto": _numero(livello_richiesto, "Livello richiesto", intero=True, minimo=1),
             "valore": _numero(valore, "Valore"), "peso": _numero(peso, "Peso"),
             "durabilita_max": _numero(durabilita_max, "Durabilità massima", intero=True, minimo=1),
             "slot_incantesimi": _numero(slot_incantesimi, "Slot per gli incantesimi", intero=True, minimo=1),
             "rarita_id": _rarita(db, rarita), "danno_base": _numero(danno_base, "Danno base")}
    voce = _voce(catalogo.crea, db, TIPO_OGGETTO, nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato="abbozzo" if abbozzo else "definita")
    o = Oggetto(voce_id=voce.id, impilabile=bool(impilabile), voce=voce, **campi)
    db.add(o)
    db.flush()
    _imposta_categorie(db, o, categorie)
    _imposta_slot(db, o, alternative)
    _imposta_requisiti(db, o, req)
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    return o


# le colonne di `oggetto` che un'opera copia dalla sua base (D682): tutte, meno la voce
_COLONNE_COPIATE = tuple(c.key for c in Oggetto.__table__.columns if c.key != "voce_id")


def copia_per_opera(db: Session, da: Oggetto, nome: str, *, descrizione: str | None = None,
                    creata_da: int | None = None) -> Oggetto:
    """**La riga di un'opera nasce copiando quella di partenza** (D682): numeri, categorie, slot, requisiti, uso, ciò che
    concede. Il nome può esserci già. La usa solo app/opere.py, che ci aggiunge le statistiche e le parti del testo."""
    if da.voce_id in {o.voce_id for o in oggetti_valuta(db)}:
        raise OggettoNonValido(f"«{da.voce.nome}» è una moneta: non si lavora.")
    voce = _voce(catalogo.crea_opera, db, nome, creata_da=creata_da,
                 descrizione=da.voce.descrizione if descrizione is None else descrizione.strip() or None)
    o = Oggetto(voce_id=voce.id, voce=voce, **{k: getattr(da, k) for k in _COLONNE_COPIATE})
    db.add(o)
    db.flush()
    for tabella in (OggettoCategoria, OggettoSlot, OggettoRequisito, OggettoInsegna, MaterialeRiga, OperaPassa):
        colonne = [c.key for c in tabella.__table__.columns if c.key not in ("id", "oggetto_id")]
        for r in db.scalars(select(tabella).where(tabella.oggetto_id == da.voce_id)):
            db.add(tabella(oggetto_id=o.voce_id, **{k: getattr(r, k) for k in colonne}))
    db.flush()
    for f in db.scalars(select(VoceFlag).where(VoceFlag.voce_id == da.voce_id)).all():
        db.add(VoceFlag(voce_id=o.voce_id, flag=f.flag, valore=f.valore))
    for e in db.scalars(select(VoceEtichetta).where(VoceEtichetta.voce_id == da.voce_id)).all():
        db.add(VoceEtichetta(voce_id=o.voce_id, etichetta_id=e.etichetta_id))
    db.flush()
    concessioni.imposta(db, voce, [{k: r[k] for k in CAMPI_CONCESSIONE}
                                   for r in concessioni.di_fonti(db, [da.voce_id]).get(da.voce_id, [])])
    return o


CAMPI_CONCESSIONE = concessioni.CAMPI_RIGA


def modifica(db: Session, oggetto_id: int, *, nome=_MANCA, descrizione=_MANCA, categorie=_MANCA, slot=_MANCA,
             requisiti=_MANCA, livello_richiesto=_MANCA, valore=_MANCA, peso=_MANCA, durabilita_max=_MANCA,
             impilabile=_MANCA, alias=_MANCA, slot_incantesimi=_MANCA, rarita=_MANCA, danno_base=_MANCA) -> Oggetto:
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
        alternative = _slot(db, slot or ())
        prima = alternative_di(db, [o.voce_id]).get(o.voce_id, [])
        _imposta_slot(db, o, alternative)
        tolte = []
        for ist in db.scalars(select(OggettoIstanza).where(OggettoIstanza.oggetto_id == o.voce_id,
                                                           OggettoIstanza.alternativa.is_not(None))):
            vecchia = prima[ist.alternativa - 1] if ist.alternativa <= len(prima) else None
            nuova = alternative[ist.alternativa - 1] if ist.alternativa <= len(alternative) else None
            if vecchia is None or nuova is None or set(vecchia) != set(nuova):
                tolte.append((portatore_di(db, ist), _stati(db, portatore_di(db, ist), o.voce_id)))
                ist.alternativa = None
        db.flush()
        for p, stati in tolte:  # chi non la indossa più perde ciò che valeva mentre era indossata
            _cambio(db, p, stati, o.voce_id)
    if requisiti is not _MANCA:
        _imposta_requisiti(db, o, _requisiti(db, requisiti or ()))
    if livello_richiesto is not _MANCA:
        o.livello_richiesto = _numero(livello_richiesto, "Livello richiesto", intero=True, minimo=1)
    if valore is not _MANCA:
        v = _numero(valore, "Valore")
        if o.voce_id == moneta_di_conto(db) and v != 1:  # D326: l'unità si cambia cambiando la moneta di conto
            raise OggettoNonValido("È la moneta di conto: vale sempre 1; per cambiare unità cambia la moneta di conto.")
        o.valore = v
    if peso is not _MANCA:
        o.peso = _numero(peso, "Peso")
    if durabilita_max is not _MANCA:
        o.durabilita_max = _numero(durabilita_max, "Durabilità massima", intero=True, minimo=1)
    if impilabile is not _MANCA:
        if impilabile and o.uso_cariche:
            raise OggettoNonValido(f"«{o.voce.nome}» ha le cariche sull'istanza: non si impila, ogni copia ha le sue "
                                   "cariche (D204). Togli le cariche dall'uso per farlo impilare.")
        o.impilabile = bool(impilabile)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, o.voce, alias or ())
    if slot_incantesimi is not _MANCA:  # D404: gli slot già scritti restano; i liberi possono andare sotto zero
        o.slot_incantesimi = _numero(slot_incantesimi, "Slot per gli incantesimi", intero=True, minimo=1)
    if rarita is not _MANCA:  # D447
        o.rarita_id = _rarita(db, rarita)
    if danno_base is not _MANCA:  # D456: vuoto = dalla rarità
        o.danno_base = _numero(danno_base, "Danno base")
    catalogo.definisci(db, o.voce)
    db.flush()
    return o


def archivia(db: Session, oggetto_id: int, archiviata: bool = True) -> Oggetto:
    """Un oggetto archiviato non si propone più e non si dà; chi ne ha una copia la conserva."""
    o = _oggetto(db, oggetto_id)
    catalogo.imposta_stato(db, o.voce, archiviata)
    return o


def alternative_di(db: Session, oggetto_ids) -> dict[int, list[list[str]]]:
    """Le alternative di slot di più definizioni, con la chiave degli slot: {id: [[slot, …], …]} nell'ordine delle alternative."""
    ids = sorted({i for i in oggetto_ids if i is not None})
    out: dict[int, dict[int, list[str]]] = {}
    if ids:
        for oid, alt, s in db.execute(select(OggettoSlot.oggetto_id, OggettoSlot.alternativa, Slot.chiave)
                                      .join(Slot, Slot.voce_id == OggettoSlot.slot_id)
                                      .where(OggettoSlot.oggetto_id.in_(ids)).order_by(Slot.ordine, Slot.voce_id)):
            out.setdefault(oid, {}).setdefault(alt, []).append(s)
    return {oid: [alts[k] for k in sorted(alts)] for oid, alts in out.items()}


def _per_definizione(db: Session, tabella, colonna, ids) -> dict[int, list]:
    out: dict[int, list] = {}
    if ids:
        for riga in db.scalars(select(tabella).where(tabella.oggetto_id.in_(ids))):
            out.setdefault(riga.oggetto_id, []).append(getattr(riga, colonna) if colonna else riga)
    return out


def definizioni(db: Session, ids=None, *, opere: bool = False) -> list[dict]:
    """Le definizioni del catalogo in ordine alfabetico, archiviate comprese; con `opere`, invece, le opere (D682); con
    `ids`, solo quelle, opere comprese. `opera` = da dove viene un'opera (app/lettura_opere.py), vuoto per le altre:
    [{id, nome, descrizione, alias, categorie: [id], slot: [[slot]], requisiti: [{statistica_id, codice, valore}], livello_richiesto, valore,
    peso, durabilita_max, impilabile, copie: quante istanze ne esistono, archiviata}]."""
    q = select(Oggetto)
    if ids is not None:
        q = q.where(Oggetto.voce_id.in_(sorted(set(ids))))
    else:
        q = q.where(E_OPERA if opere else ~E_OPERA)
    tutte = sorted(db.scalars(q), key=lambda o: o.voce.nome_norm)
    ids_ = [o.voce_id for o in tutte]
    cat = _per_definizione(db, OggettoCategoria, "categoria_id", ids_)
    req = _per_definizione(db, OggettoRequisito, None, ids_)
    alt = alternative_di(db, ids_)
    alias = catalogo.alias_di(db, ids_)
    codici = {s.voce_id: s.codice for s in db.scalars(select(Statistica))}
    # le copie nel mondo sono le quantità, non le istanze: una pila di 3 frecce sono 3 copie
    copie = {k: int(v) for k, v in db.execute(select(OggettoIstanza.oggetto_id, func.sum(OggettoIstanza.quantita))
                                             .group_by(OggettoIstanza.oggetto_id)).all()}
    from . import concessioni, statistiche_fonte as SF  # import locale: concessioni registra questo modulo come fonte
    conc, stat, nate = concessioni.di_fonti(db, ids_), SF.di_fonti(db, ids_), LO.di(db, ids_)
    usi = {v.id: v for v in db.scalars(select(Voce).where(Voce.id.in_({o.uso_id for o in tutte if o.uso_id})))}
    return [{"id": o.voce_id, "nome": o.voce.nome, "descrizione": o.voce.descrizione or "",
             "alias": alias.get(o.voce_id, []), "categorie": sorted(cat.get(o.voce_id, [])),
             "slot": alt.get(o.voce_id, []),
             "requisiti": [{"statistica_id": r.statistica_id, "codice": codici.get(r.statistica_id, ""),
                            "valore": _pulito(r.valore)}
                           for r in sorted(req.get(o.voce_id, []), key=lambda r: r.statistica_id)],
             "livello_richiesto": o.livello_richiesto, "valore": _pulito(o.valore), "peso": _pulito(o.peso),
             "durabilita_max": o.durabilita_max, "impilabile": bool(o.impilabile),
             "slot_incantesimi": o.slot_incantesimi,  # D404
             "rarita": o.rarita, "rarita_id": o.rarita_id, "rarita_nome": rules.rarita_nome(o.rarita) if o.rarita else None,  # D447
             # D456, D457: il danno base scritto e, con la rarità, i valori che valgono davvero
             "danno_base": _pulito(o.danno_base), **_derivati_out(o),
             # pacchetto B: ciò che dà (D113, D164) e il suo uso (D165, D166)
             "concessioni": conc.get(o.voce_id, []), "statistiche": stat.get(o.voce_id, []),
             "uso": _uso_out(o, usi), "opera": nate.get(o.voce_id),
             "copie": copie.get(o.voce_id, 0), "stato": o.voce.stato, "archiviata": o.voce.stato == "archiviata"} for o in tutte]


# D682: l'oggetto è un'opera. Serve anche a chi elenca gli oggetti fra cui scegliere (concessioni, preset)
E_OPERA = Oggetto.voce_id.in_(select(Opera.oggetto_id))


def _pulito(v):
    if v is None:
        return None
    return int(v) if float(v).is_integer() else v


def derivati(o: Oggetto) -> dict:
    """**Scritto, oppure dalla rarità** (D456, D457; il meccanismo di D427, app/derivabili.py): {valori: {valore,
    arma}, dalla_regola: [campi]}. `valore` = quello scritto, altrimenti il valore di partenza della rarità
    (`rarita.valore_oggetto`); `arma` = [min, max] del danno base: [d, d] se scritto (`danno_base`), altrimenti
    `arma_base_min`–`arma_base_max` della rarità. Senza rarità (o se la rarità non lo dice) resta vuoto, e non conta
    come «dalla regola». La regola si legge adesso: cambiata la rarità o il catalogo delle rarità, cambiano anche loro."""
    from . import derivabili  # import locale: il solo meccanismo, che non sa di quale voce si tratta
    d = derivabili.completa({"valore": o.valore, "arma": None if o.danno_base is None else [o.danno_base] * 2},
                            {"valore": lambda: rules.valore_della_rarita(o.rarita),
                             "arma": lambda: rules.arma_della_rarita(o.rarita)})
    d["dalla_regola"] = [k for k in d["dalla_regola"] if d["valori"][k] is not None]
    return d


def _derivati_out(o: Oggetto) -> dict:
    """Per le definizioni: `effettivi` {valore, arma} (ciò che vale davvero) e `dalla_regola` (i campi che vengono
    dalla rarità). `valore` e `danno_base` della definizione restano quelli scritti: l'editor rimanda ciò che ha
    letto senza trasformare un valore della regola in uno del Master."""
    d = derivati(o)
    arma = d["valori"]["arma"]
    return {"effettivi": {"valore": _pulito(d["valori"]["valore"]),
                          "arma": None if arma is None else [_pulito(rules.num(x)) for x in arma]},
            "dalla_regola": d["dalla_regola"]}


def uso_di(o: Oggetto) -> dict | None:
    """L'uso com'è scritto, nella forma che `comportamenti` riceve; vuoto se l'oggetto non si usa."""
    return _uso_out(o)


def _uso_out(o: Oggetto, nomi: dict[int, Voce] | None = None) -> dict | None:
    if o.uso_id is None:
        return None
    v = (nomi or {}).get(o.uso_id)
    return {"abilita_id": o.uso_id, "nome": v.nome if v is not None else "", "consuma": bool(o.uso_consuma),
            "vale_se": o.uso_vale_se, "grado": o.uso_grado, "cariche": o.uso_cariche,
            "ricarica_s": _pulito(o.uso_ricarica_s), "valore": _pulito(o.uso_valore), "costo": bool(o.uso_costo)}


# ---------------------------------------------------------------- la carica sull'istanza (D166, D73, D96)

def cariche_di(ist: OggettoIstanza) -> dict | None:
    """Le cariche di una copia, come le mostra la scheda: {max, disponibili, spese, ricarica_s (i secondi che mancano
    perché tornino tutte; vuoto = nessuna ricarica che scorre), ricarica_tot_s (quanto dura la ricarica intera;
    vuoto = le cariche non tornano con il tempo)}. None se l'uso non ha cariche. Le disponibili si calcolano sul
    momento (D104): cariche della definizione di adesso meno quelle spese, mai sotto zero."""
    o = ist.oggetto
    if o.uso_id is None or not o.uso_cariche:
        return None
    return {"max": o.uso_cariche, "disponibili": max(0, o.uso_cariche - ist.cariche_spese), "spese": ist.cariche_spese,
            "ricarica_s": _pulito(ist.ricarica_s), "ricarica_tot_s": _pulito(o.uso_ricarica_s)}


def puo_usare(db: Session, istanza_id: int) -> None:
    """Una copia con le cariche finite non si usa finché non tornano (D166). Dice perché, oppure niente."""
    ist = istanza(db, istanza_id)
    if ist is not None and ist.id in SC.rotte(db, ist.portatore_id):
        raise OggettoNonValido(f"«{ist.oggetto.voce.nome}» si è rotto: finché non lo si aggiusta non si usa (D716).")
    c = cariche_di(ist) if ist is not None else None
    if c is not None and c["disponibili"] <= 0:
        quando = (f": tornano fra {_durata(c['ricarica_s'])} di tempo di gioco" if c["ricarica_s"]
                  else ": non tornano con il tempo, le ridà il Master")
        raise OggettoNonValido(f"«{ist.oggetto.voce.nome}» non ha più cariche{quando}.")


def _durata(secondi) -> str:
    s = int(math.ceil(float(secondi or 0)))
    g, r = divmod(s, 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    return " ".join(x for x in (f"{g} g" if g else "", f"{h} h" if h else "", f"{m} min" if m else "",
                                f"{s} s" if s else "") if x) or "0 s"


def _spendi_carica(ist: OggettoIstanza) -> bool:
    """Una carica in meno (D166). La ricarica **parte al primo uso fatto con tutte le cariche** e dura quanto dice la
    definizione; mentre scorre le altre cariche restano usabili, e non riparte né si allunga (D96, D104). Ritorna
    True se una carica è stata spesa."""
    o = ist.oggetto
    if o.uso_id is None or not o.uso_cariche:
        return False
    if ist.cariche_spese == 0 and ist.ricarica_s is None and o.uso_ricarica_s:
        ist.ricarica_s = float(o.uso_ricarica_s)
    ist.cariche_spese += 1
    return True


def passa_cariche(db: Session, p: Portatore, secondi: float) -> list[str]:
    """**Il tempo passa per le cariche delle copie del portatore** (D166 con D73, D96): la stessa regola di ogni
    ricarica, per l'istanza. Ogni ricarica che scorre perde `secondi`; a zero tornano tutte le cariche. Il risultato
    non dipende da come il tempo viene diviso. La chiama la reazione «ricariche» di `tempo.avanza_tempo` (fuori dagli
    scontri) e la fine turno di uno scontro (6 secondi per chi chiude il turno). Passa anche per gli status messi sulle sue
    copie (D714). Ritorna i nomi degli oggetti le cui cariche sono tornate."""
    if p is None or p.id is None:
        return []
    tornate = []
    for ist in db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == p.portatore_id,
                                                       OggettoIstanza.ricarica_s.is_not(None))
                          .order_by(OggettoIstanza.id)):
        resta = float(ist.ricarica_s) - float(secondi)
        if resta <= 0:
            ist.ricarica_s, ist.cariche_spese = None, 0
            tornate.append(f"{ist.oggetto.voce.nome} (cariche)")
        else:
            ist.ricarica_s = resta
    db.flush()
    _passa_status(db, p, secondi)
    return tornate


# ---------------------------------------------------------------- gli status messi su una copia (D714)

def _passa_status(db: Session, p: Portatore, secondi: float) -> None:
    """Il tempo passa per gli status sulle copie del portatore, come per i suoi: a zero scadono, e con loro ciò che
    concedevano; ciò che «alla scadenza» applicano arriva sulla stessa copia."""
    ids = list(db.scalars(select(OggettoIstanza.id).where(
        OggettoIstanza.portatore_id == p.portatore_id, OggettoIstanza.suo_portatore_id.in_(
            select(StatusIstanza.portatore_id).where(StatusIstanza.durata_s.is_not(None)))).order_by(OggettoIstanza.id)))
    for i in ids:
        SI.passa_tempo(db, PT.copia(db, i), int(secondi))


def stacca(db: Session, ist: OggettoIstanza) -> OggettoIstanza:
    """Una copia sola esce dalla pila, perché da adesso porta degli status (D714). Una copia che è già sola resta quella."""
    if ist.quantita <= 1:
        return ist
    ist.quantita -= 1
    return _nuova(db, portatore_di(db, ist), ist.oggetto_id, 1)


def logora(db: Session, p: Portatore, usate: Iterable[int] = (), *, colpito: bool = False) -> list[int]:
    """**Usare un oggetto lo consuma** (D660, D716): la copia usata, e se il portatore è stato colpito tutto ciò che indossa,
    prende lo status «in uso» del catalogo, con le regole di ogni status. Conta solo chi ha una durabilità scritta e non è già
    rotto. Quanto ci si consuma lo dice quello status, con ciò che applica alla scadenza. Ritorna le copie uscite da una pila."""
    # ciò che si finisce usandolo (un pasto, una pozione) non si consuma due volte
    dove = [and_(OggettoIstanza.id.in_(set(usate)), Oggetto.uso_consuma.is_(False))]
    if colpito:
        dove.append(OggettoIstanza.alternativa.is_not(None))
    copie_ = list(db.scalars(select(OggettoIstanza).join(Oggetto, Oggetto.voce_id == OggettoIstanza.oggetto_id)
                             .where(OggettoIstanza.portatore_id == p.portatore_id, Oggetto.durabilita_max.is_not(None), or_(*dove))
                             .order_by(OggettoIstanza.id)))
    if not copie_:
        return []
    tab = status.per_scontro(db)
    sid = tab["base"].get("in_uso")
    if sid is None:
        return []
    d = status.definizione(tab, sid)
    rotte, sopra = SC.rotte(db, p.portatore_id), SC.di(db, [i.id for i in copie_])
    staccate = []
    for ist in copie_:
        if ist.id in rotte or any(r.status_id == sid and r.durata_s == d.get("durata_suggerita_s") and r.stack >= (d.get("stack_max") or 99)
                                  for r in sopra.get(ist.id, [])):
            continue  # è rotta, o l'ha appena preso: un altro colpo nello stesso istante non cambia niente
        sua = stacca(db, ist)
        if sua is not ist:
            staccate.append(sua.id)
        SI.applica_con_regole(db, PT.Copia(sua), sid, durata_s=d.get("durata_suggerita_s"), veicolo="sistema", occulta=None)
    return staccate


def da_togliere(db: Session, copia_id: int, status_ids: Iterable[int]) -> list[StatusIstanza]:
    """Gli status di una copia che sono uno di quelli, o ne derivano (D716)."""
    vuole, genitori = set(status_ids), catena.genitori(db)
    return [r for r in SC.di(db, [copia_id]).get(copia_id, []) if vuole & {r.status_id, *catena.catena_di(genitori, r.status_id)}]


def rotta(db: Session, copia_id: int) -> bool:
    return copia_id in SC.rotte(db)


def durabilita_di(o: Oggetto, righe: Iterable[StatusIstanza], usura: set[int], rotti: set[int]) -> int | None:
    """Quanto regge ancora una copia (D716): la durabilità dell'oggetto meno l'usura che ha addosso; zero se è rotta, vuota se
    l'oggetto non ne ha una."""
    if o.durabilita_max is None:
        return None
    righe = list(righe)
    if any(r.status_id in rotti for r in righe):
        return 0
    return max(0, o.durabilita_max - sum(r.stack for r in righe if r.status_id in usura))


def _su_una_copia(db: Session, fn, copia: PT.Copia, *args, note: list[str] | None = None, **kw):
    """Un gesto del Master sugli status di una copia, con le regole di ogni status (app/status_istanze.py)."""
    try:
        out = fn(db, *args, **kw)
    except SI.IstanzaNonValida as ex:
        raise OggettoNonValido(str(ex)) from None
    _annota(note, copia.note)
    return out


def metti_status(db: Session, istanza_id: int, status_id: int, *, durata_s: int | None = None, occulta: int | None = 0,
                 stack: int = 1, valore: float = 0, applicata_da: int | None = None, note: list[str] | None = None) -> int:
    """**Il Master mette uno status su una copia** (D714, D715), con le regole di ogni status: gli accumuli si sommano, resta
    la durata più lunga, alla soglia si trasforma, una combinazione diventa una richiesta. Di una pila ne prende una copia
    sola, che da allora sta per conto suo. `occulta` = quanto è nascosto (0 = lo vedono tutti, vuoto = nessuno). Ritorna l'id
    della copia che lo porta."""
    copia = PT.Copia(istanza_esistente(db, istanza_id))
    r = _su_una_copia(db, SI.applica_con_regole, copia, copia, status_id, durata_s=durata_s, stack=stack, valore=valore,
                      visibile=occulta == 0, occulta=occulta or None, applicata_da=applicata_da, note=note)
    _annota(note, r["registro"])
    d = status.definizione(status.per_scontro(db), status_id)
    if not (concessioni.da_una_copia(db, status_id) or d.get("soglia") or d.get("alla_scadenza")
            or SULL_OGGETTO & set(d.get("flags") or ())):
        _annota(note, [f"«{d['nome']}» non concede nulla a chi ha, indossa o studia una copia: da solo, qui, non fa niente."])
    return copia.id


def status_di_copia(db: Session, riga_id: int) -> tuple[PT.Copia, StatusIstanza]:
    r = db.get(StatusIstanza, riga_id)
    copia = SI.portatore_di(db, r) if r is not None else None
    if not isinstance(copia, PT.Copia):
        raise OggettoNonValido("Status su una copia non trovato.")
    return copia, r


SULL_OGGETTO = {"in_uso", "soglia_durabilita", "rotto", "non_si_vende", "non_si_cede"}  # D716, D721, D722: ciò che uno status fa all'oggetto che lo porta


def cambia_status(db: Session, riga_id: int, *, occulta=_MANCA, note: list[str] | None = None, **campi) -> int:
    """Durata, accumuli, intensità e quanto è nascosto uno status su una copia: solo i campi indicati."""
    copia, r = status_di_copia(db, riga_id)
    if occulta is not _MANCA:
        campi.update(visibile=occulta == 0, occulta=occulta or None)
    _su_una_copia(db, SI.modifica, copia, r, note=note, **campi)
    return copia.id


def togli_status(db: Session, riga_id: int, *, note: list[str] | None = None) -> int:
    """Toglie uno status da una copia: ciò che concedeva finché c'era smette di valere."""
    copia, r = status_di_copia(db, riga_id)
    _su_una_copia(db, SI.rimuovi, copia, r, copia, note=note)
    return copia.id


# ---------------------------------------------------------------- portatori e istanze

def portatore(db: Session, tipo: str, pid) -> Portatore | None:
    """Il portatore indicato da tipo («pg», «npc», «creatura») e id; None se non esiste."""
    return PT.corpo(PT.prendi(db, tipo, _id(pid)))


def _di_chi(ist: OggettoIstanza) -> dict:
    return {c: getattr(ist, c) for c in PT.CAMPO.values()}


def _metti(ist: OggettoIstanza, p: Portatore) -> None:
    ist.portatore_id = p.portatore_id


def istanza(db: Session, istanza_id) -> OggettoIstanza | None:
    i = _id(istanza_id)
    return db.get(OggettoIstanza, i) if i is not None else None


def istanza_esistente(db: Session, istanza_id) -> OggettoIstanza:
    ist = istanza(db, istanza_id)
    if ist is None:
        raise OggettoNonValido("Istanza non trovata.")
    return ist


def portatore_di(db: Session, ist: OggettoIstanza) -> Portatore:
    return PT.entita(db, ist.portatore_id)


def _quantita(v) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= QUANTITA_MAX:
        raise OggettoNonValido(f"La quantità è un intero da 1 a {QUANTITA_MAX}.")
    return v


def _pila(db: Session, p: Portatore, oggetto_id: int, tranne: int | None = None) -> OggettoIstanza | None:
    """La pila dello stesso oggetto impilabile che il portatore ha già nella borsa (scelta 3022): le copie arrivate si uniscono a lei. Una copia con uno status sta per conto suo (D714). Un oggetto con le cariche sull'istanza non si impila (D204): non ha
    pile, e le sue copie non arrivano qui."""
    q = select(OggettoIstanza).where(OggettoIstanza.portatore_id == p.portatore_id,
                                     OggettoIstanza.oggetto_id == oggetto_id,
                                     OggettoIstanza.alternativa.is_(None), SC.senza_status())
    if tranne is not None:
        q = q.where(OggettoIstanza.id != tranne)
    return db.scalars(q.order_by(OggettoIstanza.id)).first()


def _nuova(db: Session, p: Portatore, oggetto_id: int, quantita: int) -> OggettoIstanza:
    ist = OggettoIstanza(oggetto_id=oggetto_id, quantita=quantita, created_at=_ora())
    _metti(ist, p)
    db.add(ist)
    db.flush()
    return ist


def dai(db: Session, p: Portatore, oggetto_id: int, quantita: int = 1, *, causa: registro.Causa,
        note: list[str] | None = None) -> list[OggettoIstanza]:
    """**Il Master dà un oggetto del catalogo** a un portatore (D168), nella borsa. Un oggetto impilabile si unisce
    alla pila che il portatore ha già (una sola istanza con la quantità); uno che non si impila dà `quantita` istanze
    da 1. Chi non lo
    possedeva lo riceve come fonte (D164): in `note` ciò che gli è stato consegnato.
    Le copie nascono dal mondo: il registro lo scrive con la `causa` (D609). Ritorna le istanze toccate."""
    o = _oggetto(db, oggetto_id)
    if o.voce.stato == "archiviata":
        raise OggettoNonValido(f"«{o.voce.nome}» è archiviato: riportalo nel catalogo per darlo.")
    quantita = _quantita(quantita)
    prima = _stati(db, p, o.voce_id)
    if o.impilabile:
        pila = _pila(db, p, o.voce_id)
        if pila is not None:
            pila.quantita = _quantita(pila.quantita + quantita)
            db.flush()
            toccate = [pila]
        else:
            toccate = [_nuova(db, p, o.voce_id, quantita)]
    else:
        if quantita > COPIE_MAX:
            raise OggettoNonValido(f"«{o.voce.nome}» non si impila: se ne danno al più {COPIE_MAX} copie per volta.")
        toccate = [_nuova(db, p, o.voce_id, 1) for _ in range(quantita)]
    registro.scrivi(db, o.voce_id, quantita, None, p.portatore_id, causa)
    _annota(note, _cambio(db, p, prima, o.voce_id))
    return toccate


def sposta(db: Session, istanza_id: int, verso: Portatore, quantita: int | None = None, *, causa: registro.Causa,
           note: list[str] | None = None) -> OggettoIstanza:
    """**Un'istanza passa a un altro portatore** (D168: scambio, furto, bottino raccolto), tutta o una parte della
    pila (`quantita`; vuota = tutta). Arriva nella borsa: chi la indossava se la toglie. Un oggetto impilabile si unisce
    alla pila che il nuovo portatore ha già. Chi la lascia perde ciò che valeva mentre la aveva, chi la riceve lo
    riceve (D164; in `note`). Il registro scrive il passaggio con la `causa` (D609). Ritorna l'istanza arrivata."""
    ist = istanza_esistente(db, istanza_id)
    da = portatore_di(db, ist)
    q = ist.quantita if quantita is None else _quantita(quantita)
    if q > ist.quantita:
        raise OggettoNonValido(f"La pila ha {ist.quantita} copie: non se ne spostano {q}.")
    if type(da) is type(verso) and da.id == verso.id:
        raise OggettoNonValido("L'istanza è già di questo portatore.")
    oid = ist.oggetto_id
    prima_da, prima_verso = _stati(db, da, oid), _stati(db, verso, oid)
    pila = _pila(db, verso, ist.oggetto_id, tranne=ist.id) \
        if ist.oggetto.impilabile and not SC.di(db, [ist.id]) else None
    if q == ist.quantita:
        if pila is not None:
            pila.quantita = _quantita(pila.quantita + q)
            db.delete(ist)
            db.flush()
            arrivata = pila
        else:
            _metti(ist, verso)
            ist.alternativa = None
            db.flush()
            arrivata = ist
    else:
        ist.quantita -= q
        if pila is not None:
            pila.quantita = _quantita(pila.quantita + q)
            db.flush()
            arrivata = pila
        else:
            arrivata = _nuova(db, verso, ist.oggetto_id, q)
    registro.scrivi(db, oid, q, da.portatore_id, verso.portatore_id, causa)
    _annota(note, _cambio(db, da, prima_da, oid))
    _annota(note, _cambio(db, verso, prima_verso, oid))
    return arrivata


def copie_di(db: Session, p: Portatore, oggetto_id: int) -> list[OggettoIstanza]:
    """Le istanze di un oggetto che un portatore ha, nell'ordine in cui se ne separa: prima quelle nella borsa, poi
    quelle indossate; fra pari, la più vecchia."""
    return list(db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == PT.corpo(p).portatore_id,
                                                        OggettoIstanza.oggetto_id == oggetto_id)
                           .order_by(OggettoIstanza.alternativa.is_not(None), OggettoIstanza.id)))


def quante(db: Session, p: Portatore, oggetto_id: int) -> int:
    """Quante copie di un oggetto ha un portatore, su tutte le sue pile."""
    return sum(i.quantita for i in copie_di(db, p, oggetto_id))


def _giro(db: Session, p: Portatore, oggetto_id: int, n: int,
          gia: dict[int, int] | None = None) -> list[tuple[OggettoIstanza, int | None]]:
    """Da quali istanze escono `n` copie, e quante da ciascuna (vuoto = tutta l'istanza). Se non bastano, errore: non
    si è ancora mosso nulla. `gia` = quante ne sono già impegnate, per id (chi dà le ha scelte: app/al_posto.py)."""
    n = _quantita(n)
    gia = gia or {}
    copie = [i for i in copie_di(db, p, oggetto_id) if i.quantita > gia.get(i.id, 0)]
    ha = sum(i.quantita - gia.get(i.id, 0) for i in copie)
    if ha < n:
        raise OggettoNonValido(f"{p.name} non ha {n} × «{catalogo.nome(db, oggetto_id)}»: ne ha {ha}.")
    out, resta = [], n
    for ist in copie:
        if resta <= 0:
            break
        q = min(resta, ist.quantita - gia.get(ist.id, 0))
        out.append((ist, q if q < ist.quantita else None))
        resta -= q
    return out


def sposta_quantita(db: Session, da: Portatore, verso: Portatore, oggetto_id: int, n: int, *, causa: registro.Causa,
                    note: list[str] | None = None) -> None:
    """**`n` copie di un oggetto passano da un portatore a un altro**, girando sulle sue pile (D605-T): prima le copie
    nella borsa, poi quelle indossate. Vale per ogni oggetto (D112). Se le copie non bastano non si muove nulla. Ogni
    pila toccata è un `sposta`, con la sua riga nel registro. Per la copia precisa resta `sposta`."""
    da, verso = PT.corpo(da), PT.corpo(verso)  # D590: gli oggetti sono del corpo
    for ist, q in _giro(db, da, oggetto_id, n):
        sposta(db, ist.id, verso, q, note=note, causa=causa)


def togli_quantita(db: Session, p: Portatore, oggetto_id: int, n: int, *, causa: registro.Causa,
                   note: list[str] | None = None) -> None:
    """**`n` copie di un oggetto tornano al mondo**, girando sulle pile come `sposta_quantita`. Se non bastano non si
    toglie nulla."""
    for ist, q in _giro(db, PT.corpo(p), oggetto_id, n):
        togli(db, ist.id, q, note=note, causa=causa)


def togli(db: Session, istanza_id: int, quantita: int | None = None, *, causa: registro.Causa,
          note: list[str] | None = None) -> None:
    """Toglie un'istanza, oppure `quantita` copie della sua pila: a quantità zero l'istanza sparisce (D166). Chi non
    ne ha più una copia perde ciò che l'oggetto dava mentre lo possedeva (D164). Le copie tornano al mondo: il registro lo scrive con la
    `causa` (D609)."""
    ist = istanza_esistente(db, istanza_id)
    q = ist.quantita if quantita is None else _quantita(quantita)
    if q > ist.quantita:
        raise OggettoNonValido(f"La pila ha {ist.quantita} copie: non se ne tolgono {q}.")
    p, oid = portatore_di(db, ist), ist.oggetto_id
    prima = _stati(db, p, oid)
    if q == ist.quantita:
        db.delete(ist)
    else:
        ist.quantita -= q
    db.flush()
    registro.scrivi(db, oid, q, p.portatore_id, None, causa)
    _annota(note, _cambio(db, p, prima, oid))


def copie(db: Session, p: Portatore) -> list[dict]:
    """Le copie di un portatore, per sceglierne una: [{id, nome, quantita}], in ordine di arrivo."""
    return [{"id": i, "nome": nome, "quantita": q} for i, nome, q in db.execute(
        select(OggettoIstanza.id, Voce.nome, OggettoIstanza.quantita).join(Voce, Voce.id == OggettoIstanza.oggetto_id)
        .where(OggettoIstanza.portatore_id == PT.corpo(p).portatore_id).order_by(OggettoIstanza.id))]


def di(db: Session, p: Portatore) -> list[dict]:
    """Le istanze di un portatore, in ordine di arrivo: [{id, oggetto_id, nome, descrizione, quantita, durabilita,
    durabilita_max, alternativa, indossata: [slot] (vuota = nella borsa), slot: le alternative della definizione,
    impilabile, peso, valore, opera (com'è riuscita, D665; vuoto se non è un'opera), categorie: [id], categorie_nomi: [{id, nome}] (per la scheda dell'oggetto),
    rarita, rarita_id, rarita_nome, archiviato, requisiti_mancanti (D10, D30: [{statistica_id, codice,
    richiesto, attuale}], più il livello con `statistica_id` vuoto e codice «Livello»; vietano di indossarla, D649), requisiti_quota ({valore, perche}: quanto
    contano i requisiti per lui, se non contano per intero), concede
    (i testi di ciò che dà, D113), uso ({abilita_id, nome, consuma, vale_se, usabile: lo stato lo permette adesso}
    oppure vuoto)}]. Nome e dati si leggono adesso dalla definizione (D1): l'istanza non ne copia nulla."""
    righe = list(db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == p.portatore_id)
                            .order_by(OggettoIstanza.id)))
    ids = {r.oggetto_id for r in righe}
    alt = alternative_di(db, ids)
    cat = _per_definizione(db, OggettoCategoria, "categoria_id", sorted(ids))
    requisiti = requisiti_per(db, p, ids)
    from . import concessioni, statistiche_fonte as SF  # import locale: concessioni registra questo modulo come fonte
    conc, stat = concessioni.di_fonti(db, ids), SF.di_fonti(db, ids)
    nate = LO.di(db, ids, master=False)
    usi = {v.id: v for v in db.scalars(select(Voce).where(Voce.id.in_({r.oggetto.uso_id for r in righe
                                                                       if r.oggetto.uso_id})))} if righe else {}
    su_oggetto = {a.voce_id for a in db.scalars(select(Abilita).where(Abilita.voce_id.in_(usi)))
                  if agisce_su_oggetto(a.mech)} if usi else set()  # D714
    nomi_cat = {v.id: v.nome for v in db.scalars(select(Voce).where(Voce.id.in_({c for cs in cat.values() for c in cs})))}         if cat else {}
    out, sopra = [], SC.di(db, [r.id for r in righe])
    usura, rotti = (SC.con_flag(db, "soglia_durabilita"), SC.con_flag(db, "rotto")) if sopra else (set(), set())
    for r in righe:
        o = r.oggetto
        rotta = any(s.status_id in rotti for s in sopra.get(r.id, []))
        alts = alt.get(o.voce_id, [])
        uso = _uso_out(o, usi)
        if uso is not None:
            uso["usabile"] = not rotta and (o.uso_vale_se != INDOSSATO or r.alternativa is not None)
            uso["cariche_istanza"] = cariche_di(r)  # D166: le cariche di questa copia
            uso["su_oggetto"] = o.uso_id in su_oggetto
        out.append({"id": r.id, "oggetto_id": o.voce_id, "nome": o.voce.nome, "descrizione": o.voce.descrizione or "",
                    "quantita": r.quantita, "durabilita": durabilita_di(o, sopra.get(r.id, []), usura, rotti),
                    "durabilita_max": o.durabilita_max, "rotta": rotta,
                    "alternativa": r.alternativa,
                    "indossata": alts[r.alternativa - 1] if r.alternativa and r.alternativa <= len(alts) else [],
                    "slot": alts,
                    "impilabile": bool(o.impilabile), "peso": _pulito(o.peso), "valore": _pulito(o.valore),
                    "categorie": sorted(cat.get(o.voce_id, [])),
                    "categorie_nomi": [{"id": c, "nome": nomi_cat.get(c, "?")} for c in sorted(cat.get(o.voce_id, []))],
                    "rarita": o.rarita, "rarita_id": o.rarita_id, "rarita_nome": rules.rarita_nome(o.rarita) if o.rarita else "",
                    "archiviato": o.voce.stato == "archiviata",
                    "requisiti_mancanti": (requisiti.get(o.voce_id) or {}).get("mancanti", []),
                    "requisiti_quota": _quota_out(requisiti.get(o.voce_id)),
                    "concede": [*(s["testo"] for s in stat.get(o.voce_id, [])),
                                # D703: ciò che dà a chi lo studia si scopre studiandolo (D354)
                                *(c["testo"] for c in conc.get(o.voce_id, []) if c["vale_se"] != STUDIATO)],
                    "uso": uso, "opera": nate.get(o.voce_id)})
    return out


# ---------------------------------------------------------------- l'oggetto come fonte (D113, D164)

_CAMPI_COPIA = ("oggetto_id", "quantita", "alternativa", "cariche_spese", "ricarica_s", "created_at")


def fotografa(db: Session, p: Portatore) -> list[dict]:
    """Le copie degli oggetti del portatore come sono adesso (quantità, cariche, dove sono indossate), per «Annulla»
    di uno scontro (D228)."""
    righe = list(db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == p.portatore_id)
                            .order_by(OggettoIstanza.id)))
    sopra = SC.di(db, [r.id for r in righe])
    return [{"id": r.id, **{k: getattr(r, k) for k in _CAMPI_COPIA},
             **({"status": SI.fotografa(db, PT.Copia(r))} if r.id in sopra else {})} for r in righe]


def ripristina(db: Session, p: Portatore, foto: list[dict], staccate: Iterable[int] = ()) -> list[str]:
    """Le copie del portatore tornano come nella foto (`fotografa`): «Annulla» restituisce gli oggetti consumati e le
    cariche spese con l'azione annullata (D228). Una copia sparita torna con il suo id, e ogni copia con gli status che
    aveva (D714). Una copia che la foto non conosce resta: è arrivata da fuori (il Master l'ha data dopo). Solo `staccate`,
    quelle uscite da una pila con l'azione annullata, ci tornano. Le concessioni
    seguono il cambio di stato (D164), come quando un oggetto si riceve o si perde. Ritorna le note."""
    adesso = {r.id: r for r in db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == p.portatore_id))}
    voluti = {x["id"]: x for x in foto or []}
    toccati = {x["oggetto_id"] for x in voluti.values()}
    prima = _stati(db, p, *toccati)
    for i in set(staccate) & adesso.keys() - voluti.keys():
        toccati.add(adesso[i].oggetto_id)
        db.delete(adesso.pop(i))
    for i, x in voluti.items():
        r = adesso.get(i)
        if r is None:
            if db.get(Oggetto, x["oggetto_id"]) is None or db.get(OggettoIstanza, i) is not None:
                continue  # la definizione non c'è più, o la copia ora è di un altro portatore
            r = OggettoIstanza(id=i, **{k: x[k] for k in _CAMPI_COPIA})
            _metti(r, p)
            db.add(r)
            db.flush()
        else:
            for k in _CAMPI_COPIA:
                if getattr(r, k) != x[k]:
                    setattr(r, k, x[k])
        SI.ripristina(db, PT.Copia(r), x.get("status") or [])
    db.flush()
    registro.rettifica(db, p.portatore_id)  # D609: l'annullamento non conosce una causa
    return _cambio(db, p, prima, *sorted(toccati))



def _annota(note: list[str] | None, altre: list[str]) -> None:
    if note is not None:
        note.extend(altre)


def _stati(db: Session, p: Portatore, *oggetti: int) -> set[tuple[int, str]]:
    """Gli stati in cui il portatore detiene quegli oggetti come fonti (D164), {(oggetto, stato)}: `posseduto` se ne ha una
    copia, e in più `indossato` se una copia è indossata; una copia rotta non conta (D716). Con gli status messi sulle sue copie, di qualunque oggetto (D714)."""
    out: set[tuple[int, str]] = set()
    rotte = SC.rotte(db, p.portatore_id)
    for iid, oid, alt in db.execute(select(OggettoIstanza.id, OggettoIstanza.oggetto_id, OggettoIstanza.alternativa)
                                    .where(OggettoIstanza.portatore_id == p.portatore_id, OggettoIstanza.oggetto_id.in_(oggetti))):
        if iid in rotte:
            continue
        out.add((oid, POSSEDUTO))
        if alt is not None:
            out.add((oid, INDOSSATO))
    if (studio := _studia(db, p)) is not None:
        out.add((studio, STUDIATO))
    return out | {(f["voce_id"], s) for f in SC.fonti(db, p) for s in f["stati"]}


def _cambio(db: Session, p: Portatore, prima: set[tuple[int, str]], *oggetti: int) -> list[str]:
    """**Lo stato del portatore rispetto a quegli oggetti è cambiato** (`prima` = `_stati` → adesso): lo si dice alle concessioni, come
    quando si riceve o si perde un titolo (D80, D164). Uno stato che comincia consegna le righe non vincolate che
    valgono in quello stato (`concessioni.acquisita`); uno che finisce fa smettere le vincolate (`concessioni.persa`).
    Vale per ogni portatore (D522)."""
    if not e_portatore(p):
        return []
    dopo = _stati(db, p, *oggetti)
    note: list[str] = []
    fonti = (*oggetti, *sorted({f for f, _ in dopo} - set(oggetti)))
    for fonte in fonti:
        for stato in SC.STATI[1::-1]:  # prima `posseduto`, poi `indossato`
            if (fonte, stato) in dopo - prima:
                note += concessioni.acquisita(db, p, fonte, stato=stato)
    if prima - dopo:
        note += concessioni.persa(db, p)
    return note + LA.se_perso(db, p)


def _fonti(db: Session, p: Portatore) -> list[dict]:
    """Gli oggetti che il portatore detiene, come fonti (app/concessioni.py): uno per definizione, anche con più
    copie (la stessa abilità da più copie è una sola istanza), con gli stati in cui lo detiene adesso (D164) e, come
    data, l'arrivo della copia più vecchia. Una copia rotta non dà niente (D716)."""
    if not e_portatore(p):
        return []
    per: dict[int, dict] = {}
    rotte = SC.rotte(db, p.portatore_id)
    for iid, oid, alt, quando, nome in db.execute(
            select(OggettoIstanza.id, OggettoIstanza.oggetto_id, OggettoIstanza.alternativa, OggettoIstanza.created_at, Voce.nome)
            .join(Voce, Voce.id == OggettoIstanza.oggetto_id).where(OggettoIstanza.portatore_id == p.portatore_id).order_by(OggettoIstanza.id)):
        if iid in rotte:
            continue
        f = per.setdefault(oid, {"voce_id": oid, "tipo": TIPO_FONTE, "nome": nome, "acquisito_at": quando or "",
                                 "stati": {POSSEDUTO}})
        if alt is not None:
            f["stati"].add(INDOSSATO)
    studio = _studia(db, p)
    if studio is not None:
        per.setdefault(studio, {"voce_id": studio, "tipo": TIPO_FONTE, "nome": catalogo.nome(db, studio) or "",
                                   "acquisito_at": "", "stati": set()})["stati"].add(STUDIATO)
    return [{**f, "stati": tuple(sorted(f["stati"]))} for f in per.values()]


def _studia(db: Session, p: Portatore) -> int | None:
    """L'oggetto che il portatore sta studiando adesso: nel passo di una routine (D703), o aperto al tavolo (D719)."""
    studio = _STUDIO.get()
    if studio is not None and studio[0] == p.portatore_id:
        return studio[1]
    a = LA.di(db, p.portatore_id)
    return a.oggetto_id if a is not None else None


def _detentori_in(db: Session, oggetto_id: int, stato: str | None = None) -> list:
    """I PG e i PNG che hanno una copia dell'oggetto (`stato` = `indossato`: una copia indossata; `studiato`: chi l'ha aperto al
    tavolo, D719; ciò che vale nel passo di una routine lo decide `mentre_studia`)."""
    if stato == STUDIATO:
        return [PT.entita(db, i) for i in LA.chi(db, oggetto_id=oggetto_id)]
    out: list = []
    for modello, col in ((Character, OggettoIstanza.pg_id), (Npc, OggettoIstanza.npc_id)):
        q = select(col).where(OggettoIstanza.oggetto_id == oggetto_id, col.is_not(None))
        if stato == INDOSSATO:
            q = q.where(OggettoIstanza.alternativa.is_not(None))
        ids = sorted(set(db.scalars(q)))
        out += [db.get(modello, i) for i in ids]
    return [p for p in out if p is not None]


@contextmanager
def mentre_studia(db: Session, p: Portatore, oggetto_id: int | None, copia_id: int | None = None):
    """**Il portatore studia quell'oggetto** (D703): finché dura lo detiene anche nello stato `studiato`. Le vincolate
    di quello stato valgono (calcolate in lettura), le non vincolate si consegnano all'inizio, come per il contesto di
    un'attività (`fonti_mondo.in_attivita`). `copia_id` = la copia che studia: valgono anche gli status messi lì sopra (D714).
    Se né l'oggetto né quegli status concedono qualcosa a chi lo studia non fa niente."""
    fonti = concessioni.fonti_nello_stato(db, STUDIATO)
    gen = catena.genitori(db) if copia_id is not None else {}
    sopra = {a for r in (SC.di(db, [copia_id]).get(copia_id, []) if copia_id is not None else [])
             for a in catena.catena_di(gen, r.status_id)}
    if oggetto_id is None or not fonti & {oggetto_id, *sopra}:
        yield
        return
    prima = concessioni.istantanea(db, p)
    tok, tok_copia = _STUDIO.set((p.portatore_id, oggetto_id)), SC.IN_STUDIO.set(copia_id)
    riuscito = False
    try:
        concessioni.dopo_il_cambio(db, p, prima)
        yield
        riuscito = True
    finally:
        _STUDIO.reset(tok)
        SC.IN_STUDIO.reset(tok_copia)
        memo.dimentica(db)
    if riuscito:
        concessioni.allinea(db, p)


def _detentori(db: Session, oggetto_id: int) -> list:
    return _detentori_in(db, oggetto_id)


def allinea_difetti(db: Session, o: Oggetto, prima: set[int]) -> list[str]:
    """Ciò che un'opera concede segue i suoi difetti (D647): quelli di `prima` che non ci sono più si tolgono, quelli
    nuovi si aggiungono, vincolati (valgono finché l'opera è indossata o, se non si indossa, posseduta)."""
    ora = LO.difetti(db, o.voce_id)
    righe = [{"id": r["id"], **{k: r[k] for k in CAMPI_CONCESSIONE}}
             for r in concessioni.di_fonti(db, [o.voce_id]).get(o.voce_id, []) if r["oggetto_id"] not in prima - ora]
    ci_sono = {r["oggetto_id"] for r in righe}
    stato = INDOSSATO if alternative_di(db, [o.voce_id]).get(o.voce_id) else POSSEDUTO
    righe += [{"oggetto_id": did, "vincolata": True, "parametri": None, "limite_consegne": None, "vale_se": stato}
              for did in sorted(ora - ci_sono)]
    try:
        return concessioni.imposta(db, o.voce, righe)
    except concessioni.ConcessioneNonValida as e:
        raise OggettoNonValido(str(e)) from None


def comportamenti(db: Session, oggetto_id: int, *, concessioni_=_MANCA, bonus=_MANCA, statistiche=_MANCA, uso=_MANCA,
                  creata_da: int | None = None) -> list[str]:
    """**Ciò che l'oggetto fa**, come per ogni fonte (D113 §3, D164) più il suo uso (D166): `statistiche` = le
    statistiche che dà [{statistica_id, valore, vincolata, vale_se}], tutte; `concessioni_` = le righe di `concessione`
    [{id?, oggetto_id, vincolata, parametri, limite_consegne, vale_se}], tutte; `bonus` = [{nome?, vincolata,
    modificatori, vale_se}]: ognuno diventa una passiva concessa (D82); `uso` = {abilita_id, consuma, vale_se} oppure
    vuoto (non si usa). `vale_se` vuoto = «indossato», quello che l'editor propone (D164). Cambiano solo i campi
    indicati, e il cambiamento vale subito per chi ne ha una copia (D135). Ritorna le note."""
    from . import statistiche_fonte as SF  # import locale: statistiche_fonte legge le fonti da concessioni
    o = _oggetto(db, oggetto_id)
    note: list[str] = []
    try:
        if statistiche is not _MANCA:
            note += SF.imposta(db, o.voce, statistiche or [])
        if concessioni_ is not _MANCA:
            note += concessioni.imposta(db, o.voce, concessioni_ or [], applicata_da=creata_da)
            if LO.difetti(db, o.voce_id):  # i difetti di un'opera ci restano: si tolgono dalla promessa
                note += allinea_difetti(db, o, set())
        if bonus is not _MANCA and bonus:
            note += concessioni.aggiungi_bonus(db, o.voce, bonus, creata_da=creata_da)
    except (concessioni.ConcessioneNonValida, SF.StatisticheNonValide) as e:
        raise OggettoNonValido(str(e)) from None
    if uso is not _MANCA:
        _imposta_uso(db, o, uso, note)
    db.flush()
    return note


def _imposta_uso(db: Session, o: Oggetto, uso, note: list[str] | None = None) -> None:
    """L'uso (D165, D166, D174): un'abilità del catalogo che si usa (`TIPI_USO`: un'attiva, una skill, un
    incantesimo), per id, con la sua meccanica (costi, ricarica, bersagli, tipo di danno obbligatorio: D127, lo
    controlla chi la salva); `grado` = il grado a cui l'oggetto la esegue (vuoto = 1): il grado e le sfere di chi la
    usa non contano (D174); `consuma` = usarlo toglie una copia; `vale_se` = si usa mentre è indossato o mentre è
    posseduto (vuoto: indossato se l'oggetto si indossa, altrimenti posseduto); `cariche` = la carica sull'istanza
    (D166: quante cariche ha ogni copia; vuoto = nessuna), `ricarica_s` = in quanti secondi di tempo di gioco tornano
    tutte, come ogni ricarica (D73, D96; vuoto = non tornano con il tempo).
    **D506**: `valore` = il numero fisso dell'effetto dell'oggetto («cura 80»): prende il posto delle formule degli
    effetti dell'abilità (danno, cura, scudo, risorse, intensità di uno status); vuoto = le formule, su chi lo usa.
    `costo` = usarlo paga i costi dell'abilità (Mana, Stamina…); no (il seme) = costa l'azione e, se consuma, la copia."""
    if uso is None:
        o.uso_id, o.uso_consuma, o.uso_vale_se, o.uso_grado = None, False, None, None
        o.uso_cariche, o.uso_ricarica_s, o.uso_valore, o.uso_costo = None, None, None, False
        return
    if not isinstance(uso, dict):
        raise OggettoNonValido("Uso: {abilita_id, grado, consuma, vale_se}, oppure vuoto.")
    a = db.get(Abilita, _id(uso.get("abilita_id"))) if _id(uso.get("abilita_id")) is not None else None
    if a is None:
        raise OggettoNonValido("Uso: l'abilità indicata non è nel catalogo.")
    if a.sottotipo not in TIPI_USO or (a.mech or {}).get("tipo") == "passiva":
        raise OggettoNonValido(f"Uso: «{a.voce.nome}» non si usa. L'uso di un oggetto è un'abilità del catalogo che "
                               "si usa: un'attiva, una skill o un incantesimo, con la sua meccanica (D166, D174).")
    grado = uso.get("grado")
    if grado is not None and (isinstance(grado, bool) or not isinstance(grado, int)
                              or not 1 <= grado <= GRADO_USO_MAX):
        raise OggettoNonValido(f"Uso: il grado è un intero da 1 a {GRADO_USO_MAX}, oppure vuoto (1).")
    consuma = uso.get("consuma", False)
    if not isinstance(consuma, bool):
        raise OggettoNonValido("Uso: «consuma» è sì o no.")
    vale_se = uso.get("vale_se") or (INDOSSATO if alternative_di(db, [o.voce_id]).get(o.voce_id) else POSSEDUTO)
    if vale_se not in STATI:
        raise OggettoNonValido(f"Uso: «quando si usa» è uno fra {', '.join(STATI)}.")
    cariche = uso.get("cariche")
    if cariche is not None and (isinstance(cariche, bool) or not isinstance(cariche, int)
                                or not 1 <= cariche <= CARICHE_MAX):
        raise OggettoNonValido(f"Uso: le cariche sono un intero da 1 a {CARICHE_MAX}, oppure vuote (nessuna).")
    ricarica = uso.get("ricarica_s")
    if ricarica is not None:
        if cariche is None:
            raise OggettoNonValido("Uso: si ricarica solo un uso con le cariche (D166).")
        if isinstance(ricarica, bool) or not isinstance(ricarica, (int, float)) or not 1 <= ricarica <= RICARICA_MAX_S:
            raise OggettoNonValido("Uso: la ricarica delle cariche è un numero di secondi di tempo di gioco, almeno 1.")
    valore = uso.get("valore")
    if valore is not None and (isinstance(valore, bool) or not isinstance(valore, (int, float))
                               or not math.isfinite(valore) or not 0 <= valore <= VALORE_USO_MAX):
        raise OggettoNonValido(f"Uso: il numero fisso dell'effetto va da 0 a {VALORE_USO_MAX}, oppure vuoto (le "
                               "formule dell'abilità).")
    costo = uso.get("costo", False)
    if not isinstance(costo, bool):
        raise OggettoNonValido("Uso: «paga i costi dell'abilità» è sì o no.")
    o.uso_id, o.uso_consuma, o.uso_vale_se, o.uso_grado = a.voce_id, consuma, vale_se, grado
    o.uso_cariche, o.uso_ricarica_s = cariche, float(ricarica) if ricarica is not None else None
    o.uso_valore, o.uso_costo = float(valore) if valore is not None else None, costo
    if cariche is not None:
        _dividi_pile(db, o, note)


def _dividi_pile(db: Session, o: Oggetto, note: list[str] | None = None) -> int:
    """**Un oggetto con le cariche sull'istanza non si impila** (D204): ogni copia è un'istanza con le sue cariche.
    Dare le cariche a un oggetto che si impilava lo rende non impilabile e divide ogni sua pila in copie da 1, nello
    stesso posto (la borsa, o lo slot per la copia indossata); **ogni copia parte con tutte le sue cariche** (D218:
    nessuna carica spesa, nessuna ricarica che scorre), anche quella che resta dov'era. Ciò che l'oggetto dà non
    cambia: chi lo possedeva o lo indossava lo possiede o lo indossa ancora. Ritorna quante copie sono nate."""
    o.impilabile = False
    nate = 0
    for ist in list(db.scalars(select(OggettoIstanza).where(OggettoIstanza.oggetto_id == o.voce_id,
                                                            OggettoIstanza.quantita > 1).order_by(OggettoIstanza.id))):
        p = portatore_di(db, ist)
        for _ in range(ist.quantita - 1):
            nuova = _nuova(db, p, o.voce_id, 1)
            nuova.cariche_spese, nuova.ricarica_s = 0, None  # D218: piena
            nate += 1
        ist.quantita, ist.cariche_spese, ist.ricarica_s = 1, 0, None
    db.flush()
    if nate and note is not None:
        note.append(f"«{o.voce.nome}» ha le cariche sull'istanza e non si impila più: le pile sono diventate "
                    f"{nate} copie in più, ognuna con le sue cariche (D204).")
    return nate


# ---------------------------------------------------------------- indossare e togliere (D163, D6)

def _slot_di(alts: dict[int, list[list[str]]], ist: OggettoIstanza) -> set[str]:
    a = alts.get(ist.oggetto_id, [])
    return set(a[ist.alternativa - 1]) if ist.alternativa and ist.alternativa <= len(a) else set()


def indossa_se_libero(db: Session, ist: OggettoIstanza, *, note: list[str] | None = None) -> bool:
    """**Indossa l'istanza solo se un'alternativa dei suoi slot è tutta libera** (D485: la dotazione di partenza nasce
    indossata, senza togliere di dosso nulla). Un oggetto senza slot, già indossato, o di cui chi lo porta non
    ha i requisiti (D649: lo dice in `note`) resta com'è. Ritorna se lo ha indossato."""
    if ist.alternativa is not None:
        return False
    p = portatore_di(db, ist)
    tutte = list(db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == p.portatore_id)))
    alts = alternative_di(db, {i.oggetto_id for i in tutte})
    proprie = alts.get(ist.oggetto_id, [])
    occupati = set().union(*(_slot_di(alts, i) for i in tutte if i.id != ist.id and i.alternativa is not None))
    libera = next((n for n, a in enumerate(proprie, 1) if not set(a) & occupati), None)
    if libera is None:
        return False
    manca = _manca(db, p, ist.oggetto_id)
    if manca:
        _annota(note, [f"{p.name} non può ancora equipaggiare «{ist.oggetto.voce.nome}» ({manca}): resta in borsa."])
        return False
    indossa(db, ist.id, libera, note=note)
    return True


def indossa(db: Session, istanza_id: int, alternativa: int | None = None, *,
            note: list[str] | None = None) -> list[OggettoIstanza]:
    """**Indossa un'istanza** in una delle alternative di slot della sua definizione (`alternativa`, da 1; vuota = la
    prima che ha tutti gli slot liberi, altrimenti la prima). L'istanza occupa **tutti** gli slot dell'alternativa;
    ogni altra istanza del portatore che occupa uno di quegli slot torna nella borsa (uno slot, un'istanza). Nessun
    caso «due mani» (D6): un'arma a due mani è un'alternativa con due slot. **Chi non ha i requisiti non
    la indossa** (D649), nemmeno se lo chiede il Master: abbassa i requisiti dell'oggetto, o ne rende esente lui (`requisiti_per`). Le concessioni seguono (D164). Ritorna le istanze tolte di dosso."""
    ist = istanza_esistente(db, istanza_id)
    p = portatore_di(db, ist)
    nome = ist.oggetto.voce.nome
    tutte = list(db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == p.portatore_id)))
    alts = alternative_di(db, {i.oggetto_id for i in tutte})
    proprie = alts.get(ist.oggetto_id, [])
    if not proprie:
        raise OggettoNonValido(f"«{nome}» non si indossa: la sua definizione non dichiara slot.")
    occupati = set().union(*(_slot_di(alts, i) for i in tutte if i.id != ist.id and i.alternativa is not None))
    if alternativa is None:
        alternativa = next((n for n, a in enumerate(proprie, 1) if not set(a) & occupati), 1)
    if isinstance(alternativa, bool) or not isinstance(alternativa, int) or not 1 <= alternativa <= len(proprie):
        raise OggettoNonValido(f"«{nome}» si indossa in {len(proprie)} modi: l'alternativa va da 1 a {len(proprie)}.")
    if ist.alternativa == alternativa:
        return []
    manca = _manca(db, p, ist.oggetto_id) if ist.alternativa is None else ""  # cambiare mano non è equipaggiare
    if manca:
        raise OggettoNonValido(f"{p.name} non può equipaggiare «{nome}»: {manca}.")
    voluti = set(proprie[alternativa - 1])
    toccati = {ist.oggetto_id} | {i.oggetto_id for i in tutte if i.id != ist.id and _slot_di(alts, i) & voluti}
    prima = _stati(db, p, *toccati)
    tolte = [i for i in tutte if i.id != ist.id and _slot_di(alts, i) & voluti]
    for i in tolte:
        i.alternativa = None
    ist.alternativa = alternativa
    db.flush()
    _annota(note, _cambio(db, p, prima, *sorted(toccati)))
    return tolte


def togli_di_dosso(db: Session, istanza_id: int, *, note: list[str] | None = None) -> OggettoIstanza:
    """L'istanza indossata torna nella borsa: smette di valere ciò che l'oggetto dava mentre era indossato (D164)."""
    ist = istanza_esistente(db, istanza_id)
    if ist.alternativa is None:
        raise OggettoNonValido(f"«{ist.oggetto.voce.nome}» non è indossato.")
    p = portatore_di(db, ist)
    prima = _stati(db, p, ist.oggetto_id)
    ist.alternativa = None
    db.flush()
    _annota(note, _cambio(db, p, prima, ist.oggetto_id))
    return ist


def _se_uguali(db: Session, ist: OggettoIstanza, nuovo_id: int) -> int | None:
    """L'alternativa dell'oggetto nuovo che occupa gli stessi slot della copia indossata; vuota se non c'è."""
    alts = alternative_di(db, [ist.oggetto_id, nuovo_id])
    miei = _slot_di(alts, ist)
    return next((n for n, a in enumerate(alts.get(nuovo_id, []), 1) if miei and set(a) == miei), None)


def trasforma(db: Session, istanza_id: int, nuovo: Oggetto, *, causa: registro.Causa, entra: registro.Causa | None = None,
              note: list[str] | None = None) -> OggettoIstanza:
    """**Una copia diventa un'altra definizione** (D682, D651): quella copia sola, il resto della pila resta com'è. Tiene
    il suo posto e, se era indossata, resta addosso se gli slot sono gli stessi e chi la porta ha i nuovi requisiti;
    altrimenti torna nella borsa. Gli status che ha sopra restano; ciò che regge ancora non supera la nuova durabilità, ma cambiarla
    non la rompe. Il registro scrive che quella di prima
    esce e la nuova entra (`entra` = la sua causa, se è un'altra). La usa solo app/opere.py. Ritorna la copia nuova."""
    ist = istanza_esistente(db, istanza_id)
    p, vecchio = portatore_di(db, ist), ist.oggetto
    prima = _stati(db, p, vecchio.voce_id, nuovo.voce_id)
    dove = _se_uguali(db, ist, nuovo.voce_id) if ist.alternativa is not None else None
    if ist.quantita > 1:
        ist.quantita -= 1
        ist = _nuova(db, p, vecchio.voce_id, 1)
    sopra, usura = SC.di(db, [ist.id]).get(ist.id, []), SC.con_flag(db, "soglia_durabilita")
    regge = durabilita_di(vecchio, sopra, usura, set())
    ist.oggetto_id, ist.oggetto, ist.alternativa = nuovo.voce_id, nuovo, None
    if regge is not None and nuovo.durabilita_max is not None:
        consumata = nuovo.durabilita_max - max(1, min(regge, nuovo.durabilita_max))
        for r in (r for r in sopra if r.status_id in usura):
            r.stack, consumata = min(r.stack, consumata), max(0, consumata - r.stack)
            if r.stack == 0:
                db.delete(r)
    if not nuovo.uso_cariche:
        ist.cariche_spese, ist.ricarica_s = 0, None
    db.flush()
    registro.scrivi(db, vecchio.voce_id, 1, p.portatore_id, None, causa)
    registro.scrivi(db, nuovo.voce_id, 1, None, p.portatore_id, entra or causa)
    _annota(note, _cambio(db, p, prima, vecchio.voce_id, nuovo.voce_id))
    if dove is not None:
        manca = _manca(db, p, nuovo.voce_id)
        if manca:
            _annota(note, [f"{p.name} non può più equipaggiare «{nuovo.voce.nome}» ({manca}): torna nella borsa."])
        else:
            indossa(db, ist.id, dove, note=note)
    return ist


# ---------------------------------------------------------------- i requisiti (D649)

def _quota_out(r: dict | None) -> dict | None:
    """Quanto contano i requisiti per chi porta la copia, da mostrare: vuoto se contano per intero o non ce ne sono."""
    return {"valore": r["quota"], "perche": r["perche"]} if r and r["quota"] != 100 else None


def _manca(db: Session, p: Portatore, oggetto_id: int) -> str:
    """I requisiti che mancano, da leggere («STR 15 su 35 · Livello 3 su 5»); vuoto se li ha tutti."""
    return " · ".join(f"{r['codice']} {r['attuale']} su {r['richiesto']}"
                      for r in requisiti_mancanti(db, p, [oggetto_id]).get(oggetto_id, []))


def requisiti_mancanti(db: Session, p: Portatore, oggetto_ids) -> dict[int, list[dict]]:
    """**I requisiti che il portatore non raggiunge**, per definizione: {id: [{statistica_id, codice, richiesto,
    attuale}]} (`requisiti_per`). Chi ne ha anche uno solo non indossa l'oggetto (D649, `indossa`)."""
    return {oid: r["mancanti"] for oid, r in requisiti_per(db, p, oggetto_ids).items() if r["mancanti"]}


def requisiti_per(db: Session, p: Portatore, oggetto_ids) -> dict[int, dict]:
    """**I requisiti di ogni oggetto per quel portatore**: {id: {mancanti: [{statistica_id, codice, richiesto,
    attuale}], quota, perche}}, solo per gli oggetti che ne hanno. Il totale è quello della scheda (la funzione unica,
    con ogni modificatore che il portatore ha) **senza ciò che dà l'oggetto stesso** (D177: un guanto +5 STR che chiede
    STR 30 non è raggiunto con STR 25); il livello è una riga con `statistica_id` vuoto e codice «Livello». Una
    statistica che il portatore non ha vale 0.
    **La quota** (D649) dice quanto contano i requisiti, livello compreso, in percentuale: 100, meno (o più) ciò che la
    cambia; a 0 il portatore è esente. `perche` = chi la cambia, da leggere."""
    ids = sorted({i for i in oggetto_ids if i is not None})
    if not ids:
        return {}
    req = _per_definizione(db, OggettoRequisito, None, ids)
    chiedono = {o.voce_id: o for o in db.scalars(select(Oggetto).where(Oggetto.voce_id.in_(ids)))
                if o.livello_richiesto is not None or o.voce_id in req}
    if not chiedono:
        return {}
    totali: dict[int, dict[int, float]] = {}  # {oggetto: {statistica: totale senza ciò che quell'oggetto dà}}
    quote: dict[int, tuple[float, list[str]]] = {}
    if e_portatore(p):
        from . import modificatori as MOD, statistiche  # import locale: il calcolo della scheda
        righe_stat, mods = statistiche.del_portatore(db, p), MOD.del_portatore(db, p)
        della_quota = MOD.sulla_quota(mods)
        mods = [m for m in mods if m not in della_quota] if della_quota else mods
        di_tutti = [m for m in della_quota if not m.get("solo_suo") and m.get("tace") != MOD.SENZA_INTENSITA]
        suoi = MOD.quota_requisiti_di(db, [o.voce for o in chiedono.values()])
        portate = etichette.portate(db, list(chiedono)) if di_tutti or suoi else {}
        dell_oggetto = {(m.get("origine") or {}).get("fonte_id") for m in mods if (m.get("origine") or {}).get("vincolata")}

        def calcola(oid: int | None, quota: list[dict]) -> tuple[dict, tuple[float, list[str]]]:
            # D177: il confronto si fa senza i contributi dell'oggetto di cui si guardano i requisiti: le righe che
            # valgono perché il portatore ha quell'oggetto (vincolate, con l'oggetto come fonte). Ciò che l'oggetto
            # ha già consegnato (non vincolato) è del personaggio (D80) e conta. La quota è a parte: ciò che un
            # oggetto dice dei requisiti vale per i suoi, e solo per i suoi (D649)
            tenuti = [m for m in mods if not ((m.get("origine") or {}).get("fonte_id") == oid
                                              and (m.get("origine") or {}).get("vincolata"))] if oid else mods
            scheda = rules.con_modificatori({"stats": righe_stat}, [*tenuti, *quota])
            return ({r["stat_id"]: rules.num(rules.stat_total(r)) for r in scheda["stats"] if r.get("stat_id") is not None},
                    rules.quota_requisiti(scheda))
        tutti = calcola(None, [])
        for oid in chiedono:
            # D477: una riga «contro un'etichetta» vale per gli oggetti che la portano
            quota = calcolo.nel_contesto([*di_tutti, *suoi.get(oid, [])], None, portate.get(oid, []))
            totali[oid], quote[oid] = calcola(oid, quota) if quota or oid in dell_oggetto else tutti
    codici = {s.voce_id: s.codice for s in db.scalars(select(Statistica).where(
        Statistica.voce_id.in_({r.statistica_id for rr in req.values() for r in rr})))} if req else {}
    livello = getattr(p, "level", None)
    livello = (getattr(p, "livello", 0) if livello is None else livello) or 0
    out: dict[int, dict] = {}
    for oid in sorted(chiedono):
        quota, perche = quote.get(oid, (100.0, []))
        righe = []
        voluto = chiedono[oid].livello_richiesto
        if voluto is not None and livello < (serve := math.ceil(round(voluto * quota / 100, 6))):
            righe.append({"statistica_id": None, "codice": "Livello", "richiesto": serve, "attuale": livello})
        for r in sorted(req.get(oid, []), key=lambda r: r.statistica_id) if quota else ():
            attuale, serve = totali.get(oid, {}).get(r.statistica_id, 0), round(r.valore * quota / 100, 6)
            if attuale < serve:
                righe.append({"statistica_id": r.statistica_id, "codice": codici.get(r.statistica_id, ""),
                              "richiesto": _pulito(serve), "attuale": _pulito(float(attuale))})
        out[oid] = {"mancanti": righe, "quota": _pulito(quota), "perche": perche}
    return out


# ---------------------------------------------------------------- l'uso (D165, D166)

def istanza_di_chiave(testo) -> int | None:
    """L'id dell'istanza di oggetto indicata dalla chiave del motore («ogg:<id>»); None se non è l'uso di un oggetto."""
    t = str(testo or "")
    if not t.startswith(PREFISSO_USO):
        return None
    resto = t[len(PREFISSO_USO):]
    return int(resto) if resto.isdigit() else None


def _passano(db: Session, oggetti_ids: Iterable[int]) -> dict[int, list[tuple[Abilita, int]]]:
    """{opera: [(abilità, grado)]}: ciò che i suoi materiali passano a chi l'uso raggiunge (D724)."""
    out: dict[int, list[tuple[Abilita, int]]] = {}
    for r in db.scalars(select(OperaPassa).where(OperaPassa.oggetto_id.in_(set(oggetti_ids))).order_by(OperaPassa.abilita_id)):
        out.setdefault(r.oggetto_id, []).append((db.get(Abilita, r.abilita_id), r.grado))
    return out


def usi_per_motore(db: Session, p: Portatore) -> list[dict]:
    """**Gli usi degli oggetti del portatore, per il motore** (D165, D166), nella forma delle abilità che riceve
    (engine.py, «Abilità»): uno per istanza che si può usare adesso (indossata, se l'uso vale «mentre indossato»), con
    la meccanica dell'abilità indicata dalla definizione, al grado scritto sull'oggetto (D174). `id` = «ogg:<id
    dell'istanza>»: due spade sono due attacchi. Ricarica e usi sono dell'abilità (D86, D176: `abilita_id`), come per
    ogni sua istanza: due oggetti con lo stesso uso vanno in ricarica insieme. Il nome è quello dell'oggetto (con
    l'abilità, se si chiama diversamente). `passa` (D724) = gli effetti venuti dai materiali di un'opera, nella stessa forma: il
    motore li dà a chi l'uso ha raggiunto, e `engine.public` non li manda a nessuno."""
    if not e_portatore(p):
        return []
    rotte = SC.rotte(db, p.portatore_id)
    righe = [r for r in db.scalars(select(OggettoIstanza).where(OggettoIstanza.portatore_id == p.portatore_id)
                                   .order_by(OggettoIstanza.id))
             if r.oggetto.uso_id is not None and r.id not in rotte and (r.oggetto.uso_vale_se != INDOSSATO or r.alternativa is not None)]
    if not righe:
        return []
    from . import abilita as AB, mech as MECH, tipi_danno as TD, uso as USO  # import locale: il motore e le abilità
    from . import modificatori as MOD, pg_abilita as PA
    tab = AB.tabella(db)
    # D86, D182: i modificatori del portatore, letti una volta: quelli che lo scontro non ricalcola da solo (`fissi`)
    # danno gli usi per ricarica dell'uso e la potenza di un miracolo; la Fede si legge solo se c'è un miracolo
    tutti = MOD.del_portatore(db, p)
    fissi, fede = calcolo.senza_vivi(tutti), None
    totali: dict[str, float] | None = None  # D193: le statistiche di chi usa, solo se una formula ne legge una

    def lette(mech: dict) -> dict:
        nonlocal totali
        ids = [TD.voce_di(x) for x in MECH.statistiche_citate(mech) if TD.voce_di(x) is not None]
        if ids and totali is None:
            totali = PA.statistiche_di(db, p, tutti)
        return {"statistiche": {str(i): (totali or {}).get(str(i), 0) for i in ids}} if ids else {}

    def passato(a: Abilita, grado: int) -> dict | None:
        grezza, sfere = dict(AB.mech_letta(db, a)), [s.sfera_id for s in a.sfere]
        grezza["etichette"] = list(dict.fromkeys([*(grezza.get("etichette") or []), *(TD.rif_voce(s) for s in sfere)]))[:12]
        m, errori = MECH.parse(grezza)
        if m is None or errori:
            return None
        return {"id": f"passa:{a.voce_id}", "abilita_id": a.voce_id, "nome": a.voce.nome, "grado": grado,
                "efficacia": a.efficacia or grado, "mech": (salvata := MECH.dump(m)), **lette(salvata),
                **({"gradi_sfere": {str(s): grado for s in sfere}} if sfere else {})}
    passano = _passano(db, {r.oggetto_id for r in righe})
    quante: dict[int, int] = {}
    for r in righe:
        quante[r.oggetto_id] = quante.get(r.oggetto_id, 0) + 1
    visti: dict[int, int] = {}
    out = []
    for r in righe:
        o = r.oggetto
        a = db.get(Abilita, o.uso_id)
        if a is None or not a.mech:
            continue
        grezza = dict(AB.mech_letta(db, a))  # D418: costo e ricarica delle regole di oggi
        # D174: il grado è quello scritto sull'oggetto (vuoto = 1); per un incantesimo è anche il grado in ognuna delle
        # sue sfere, qualunque sia quello di chi lo usa (anche senza la sfera). Le etichette comprendono le sfere,
        # per riferimento, come per l'incantesimo conosciuto (app/uso.py `per_motore`, D3)
        grado = int(o.uso_grado or 1)
        sfere = [s.sfera_id for s in a.sfere]
        if sfere:
            grezza["etichette"] = list(dict.fromkeys([*(grezza.get("etichette") or []),
                                                      *(TD.rif_voce(s) for s in sfere)]))[:12]
        potenza = None
        if a.sottotipo == "miracolo" or a.potenza_a is not None or a.potenza_b is not None:
            # D182: la potenza viene dalla Fede di chi usa l'oggetto, con i suoi modificatori sulla potenza, per la
            # stessa via del miracolo conosciuto (pg_abilita.potenza_per_motore); il grado è quello dell'oggetto (D174)
            if a.dio_id is not None:
                grezza["etichette"] = list(dict.fromkeys([*(grezza.get("etichette") or []), TD.rif_voce(a.dio_id)]))[:12]
            if fede is None:
                fede = PA.fede_di(db, p, tutti)
            pt = AB.potenza(a, fede, grado=grado)
            if pt is not None:
                potenza = {"a": pt["a"], "b": pt["b"], "c": pt["c"], "fede": fede,
                           "mods": [x for x in PA._mods_potenza(fissi, a.voce_id, AB.catena(db, a.voce_id))
                                    if not x.get("tace")]}
        if not o.uso_costo:  # D506: l'oggetto costa l'azione e la copia, non i costi dell'abilità
            grezza["costi"] = []
        if o.uso_valore is not None:  # D506: l'effetto dell'oggetto, con il suo numero fisso
            grezza["effetti"] = effetti_fissi(grezza.get("effetti") or [], float(o.uso_valore))
        m, errori = MECH.parse(grezza)
        if m is None or errori:
            continue
        salvata = MECH.dump(m)
        nomi = AB.mech_con_nomi(tab, salvata) or {}
        visti[o.voce_id] = visti.get(o.voce_id, 0) + 1
        nome = o.voce.nome if catalogo.norm(a.voce.nome) == o.voce.nome_norm else f"{o.voce.nome}: {a.voce.nome}"
        if quante[o.voce_id] > 1:
            nome += f" ({visti[o.voce_id]}ª copia)"
        catena = AB.catena(db, a.voce_id)
        car = cariche_di(r)
        if car is not None:  # D166: le cariche di questa copia, nel nome che si legge in scontro
            nome += f" · cariche {car['disponibili']}/{car['max']}"
        out.append({"id": f"{PREFISSO_USO}{r.id}", "oggetto_istanza_id": r.id, "oggetto_id": o.voce_id,
                    **({"cariche": car} if car is not None else {}),
                    "abilita_id": a.voce_id, "tipo_abilita": a.sottotipo, "fonte": "oggetto", "grado": grado,
                    # D64: l'abilità dell'uso è anche quelle da cui deriva; D86: i suoi usi per ricarica per la via di
                    # ogni abilità (`uso.usi_ricarica_per_motore`), con le righe delle passive di chi usa l'oggetto
                    "antenati": list(catena[1:]), **USO.usi_ricarica_per_motore(fissi, a.voce_id, catena),
                    "efficacia": a.efficacia or grado, "nome": nome, "mech": salvata,
                    **({"livello_lancio": a.livello_lancio} if a.livello_lancio is not None else {}),
                    **({"gradi_sfere": {str(s): grado for s in sfere}} if sfere else {}),
                    **({"potenza": potenza} if potenza is not None else {}),
                    # D456: l'attacco di un'arma colpisce con il suo danno base (scritto, o dalla sua rarità); senza,
                    # la formula «arma» legge l'arma di chi la usa
                    **({"arma": arma} if (arma := _arma_dell_uso(o, salvata)) is not None else {}),
                    **lette(salvata),  # D193
                    **({"passa": pp} if (pp := [x for y in passano.get(o.voce_id, []) if (x := passato(*y)) is not None]) else {}),
                    **USO.guadagni_per_motore(db, p, salvata),  # D634
                    "descrizione": (a.voce.descrizione or o.voce.descrizione or "")[:300],
                    "citate": USO._citate(salvata, tab),
                    "mostra": {"etichette": list(nomi.get("etichette") or []), "costi": list(nomi.get("costi") or [])}})
    return out


# D506: gli effetti che hanno un numero (le stesse cose delle abilità: danno, cura, scudo, risorse, status)
OP_CON_NUMERO = frozenset(("danno", "danno_e_cura", "cura", "scudo", "risorsa", "status_applica"))


def effetti_fissi(effetti: list, valore: float) -> list:
    """**L'effetto fisso di un oggetto** (D506): gli effetti dell'abilità dell'uso con `valore` al posto della formula
    (base «fissa», stesso tipo di danno e penetrazione, senza scaling), anche negli effetti figli. Gli effetti senza
    numero (sposta, dissolvi…) restano com'erano."""
    out = []
    for e in effetti:
        if not isinstance(e, dict):
            out.append(e)
            continue
        e = dict(e)
        op = (e.get("azione") or {}).get("op")
        if op in OP_CON_NUMERO:
            f = dict(e.get("formula") or {})
            e["formula"] = {**({"tipo": f["tipo"]} if f.get("tipo") else {}),
                            **({"penetrazione": f["penetrazione"]} if f.get("penetrazione") else {}),
                            "base": "fissa", "min": valore, "max": valore}
            e["scaling"] = []
        if e.get("figli"):
            e["figli"] = effetti_fissi(e["figli"], valore)
        out.append(e)
    return out


def _arma_dell_uso(o: Oggetto, mech: dict) -> list[float] | None:
    """D456: il danno base [min, max] dell'arma, solo per un uso che è un attacco (D165: lo dice il tipo della
    meccanica). None = non è un attacco, oppure l'oggetto non ha un danno base (né scritto né dalla rarità)."""
    if (mech or {}).get("tipo") != CON_ATTACCO:
        return None
    arma = derivati(o)["valori"]["arma"]
    return None if arma is None else [rules.num(x) for x in arma]


def arma_pronta(usi: list[dict]) -> list[float] | None:
    """D456: l'arma con cui il portatore colpisce, fra gli usi dei suoi oggetti (`usi_per_motore`): il danno base del
    primo attacco che ne ha uno. È l'arma del combattente: la leggono anche le abilità con la formula «arma» (Attacco
    Possente, Colpo Furtivo). None = nessuna arma pronta con un danno base."""
    return next((list(u["arma"]) for u in usi if u.get("arma") and (u.get("mech") or {}).get("tipo") == CON_ATTACCO),
                None)


def armato(usi: list[dict]) -> bool:
    """Il portatore ha un'arma pronta (D165): fra gli usi dei suoi oggetti (`usi_per_motore`) c'è un attacco. Allora
    l'attacco è quello dell'arma; senza, resta l'attacco base. Lo dice il tipo della meccanica, mai la categoria."""
    # solo gli usi degli oggetti: un'abilità sua di tipo «attacco» non è un'arma, e l'attacco base gli resta
    return any(u.get("oggetto_istanza_id") is not None and (u.get("mech") or {}).get("tipo") == CON_ATTACCO for u in usi)


def consuma(db: Session, istanza_id: int, *, note: list[str] | None = None, scontro_id: int | None = None,
            autore_id: int | None = None) -> bool:
    """**L'oggetto è stato usato** (D166): se l'uso ha la carica sull'istanza se ne spende una (`_spendi_carica`); se
    consuma, si toglie una copia; a zero l'istanza sparisce, e con lei ciò che l'oggetto dava (D164). Ritorna True se
    una copia è stata consumata."""
    ist = istanza(db, istanza_id)
    if ist is None:
        return False
    if _spendi_carica(ist):
        db.flush()
        c = cariche_di(ist)
        if note is not None and c is not None:  # le cariche dopo l'uso: il nome dell'azione porta quelle di prima
            note.append(f"{ist.oggetto.voce.nome}: restano {c['disponibili']}/{c['max']} cariche.")
    if not ist.oggetto.uso_consuma:
        return False
    togli(db, ist.id, 1, note=note, causa=registro.Causa("uso", voce_id=ist.oggetto.uso_id, scontro_id=scontro_id,
                                                         autore_id=autore_id))
    return True


# ---------------------------------------------------------------- la fonte

# Gli oggetti sono fonti di concessioni (D164), come titoli e talenti: chi ne ha una copia riceve ciò che concedono,
# nello stato in cui la ha (posseduta, indossata). D172: le sue concessioni di abilità e status nascono vincolate, se
# non dicono altro. D173: una non vincolata si consegna una volta sola per personaggio e per definizione (la prima
# volta che entra nello stato dichiarato, con qualunque copia): rimettere l'oggetto o indossarne un'altra copia non
# consegna di nuovo.
concessioni.registra_fonte(TIPO_FONTE, _fonti, _detentori, stati=STATI_CONCESSIONE, detentori_in=_detentori_in,
                           vincolata_proposta=True, una_consegna=True)
# D609: il valore che il registro scrive su ogni movimento è quello di una copia adesso (scritto, o dalla rarità)
registro.registra_valore(lambda o: derivati(o)["valori"]["valore"])


# ---------------------------------------------------------------- la moneta di conto (D323)

def _campagna(db: Session) -> Campaign | None:
    return db.scalar(select(Campaign).order_by(Campaign.id))


def moneta_di_conto(db: Session) -> int | None:
    """**La moneta di conto** (D323): l'id dell'oggetto in cui sono espressi i valori degli oggetti e i cambi, una
    scelta della campagna (oggi la Corona). Una moneta non definita di un regno (D311) vale lei. None senza campagna o
    senza scelta. Letta una volta per sessione finché nessuno scrive (app/memo.py)."""
    def calcola() -> int | None:
        c = _campagna(db)
        return c.moneta_conto_id if c is not None else None
    return memo.di_sessione(db, "oggetti.moneta_di_conto", calcola, copia=False)


def in_categoria(db: Session, o: Oggetto, categoria_id: int) -> bool:
    """L'oggetto sta nella categoria o in una sua sotto categoria (D160: per ogni via)."""
    genitori = _genitori_di(db)
    mie = set(db.scalars(select(OggettoCategoria.categoria_id).where(OggettoCategoria.oggetto_id == o.voce_id)))
    return any(c == categoria_id or categoria_id in antenati(db, c, genitori) for c in mie)


def assicura_valuta(db: Session, oggetto_id) -> None:
    """D325: l'oggetto è una valuta, cioè sta nella categoria delle monete della campagna (di partenza «Valori») o in una
    sua sotto categoria. Senza una categoria scelta non c'è nulla da controllare. Lo chiamano i regni (moneta e
    cambi) e la moneta di conto."""
    c = _campagna(db)
    if c is None or c.categoria_monete_id is None:
        return
    o = _oggetto(db, oggetto_id)
    if not in_categoria(db, o, c.categoria_monete_id):
        raise OggettoNonValido(f"«{o.voce.nome}» non è una valuta: una valuta è un oggetto della categoria "
                               f"«{catalogo.nome(db, c.categoria_monete_id)}» o di una sua sotto categoria (D325).")


def moneta_di_conto_api(db: Session) -> dict:
    """{moneta: {id, nome, valore} o None, categoria: {id, nome} o None, valute: [{id, nome, valore}]} (D323, D327)."""
    c = _campagna(db)
    m = db.get(Oggetto, c.moneta_conto_id) if c is not None and c.moneta_conto_id is not None else None
    cat = db.get(CategoriaOggetto, c.categoria_monete_id) if c is not None and c.categoria_monete_id else None
    return {"moneta": {"id": m.voce_id, "nome": m.voce.nome, "valore": _pulito(m.valore)} if m else None,
            "categoria": {"id": cat.voce_id, "nome": cat.voce.nome} if cat else None,
            "valute": valute(db)}


def valute(db: Session) -> list[dict]:
    """D327: le valute che i menu propongono, cioè gli oggetti della categoria delle monete e delle sue sotto categorie
    (D325), per nome. Senza una categoria scelta ogni oggetto può fare da valuta."""
    c = _campagna(db)
    tutti = db.scalars(select(Oggetto)).all()
    scelte = [o for o in tutti if o.voce.stato != "archiviata" and (c is None or c.categoria_monete_id is None or in_categoria(db, o, c.categoria_monete_id))]
    return sorted(({"id": o.voce_id, "nome": o.voce.nome, "valore": _pulito(o.valore)} for o in scelte),
                  key=lambda v: v["nome"].casefold())


def oggetti_valuta(db: Session) -> list[Oggetto]:
    """D325: le definizioni che sono valute, cioè gli oggetti della categoria delle monete della campagna e delle sue
    sotto categorie, archiviati compresi (una moneta fuori corso che qualcuno ha in borsa resta una moneta). Senza
    una categoria scelta nessun oggetto è riconosciuto come valuta."""
    c = _campagna(db)
    if c is None or c.categoria_monete_id is None:
        return []
    genitori = _genitori_di(db)
    dentro = {k for k in genitori if k == c.categoria_monete_id or c.categoria_monete_id in antenati(db, k, genitori)}
    dentro.add(c.categoria_monete_id)
    ids = set(db.scalars(select(OggettoCategoria.oggetto_id).where(OggettoCategoria.categoria_id.in_(dentro))))
    return list(db.scalars(select(Oggetto).where(Oggetto.voce_id.in_(ids)).order_by(Oggetto.voce_id))) if ids else []


@contextmanager
def se_cambiano_le_monete(db: Session):
    """Intorno a ciò che può cambiare **quali oggetti sono monete** (D325: la categoria delle monete, le sue sotto
    categorie, le categorie di un oggetto): se cambiano, lo sa chi tiene il costo di ciò che si ha (D610)."""
    prima = {o.voce_id for o in oggetti_valuta(db)}
    yield
    db.flush()
    diverse = prima ^ {o.voce_id for o in oggetti_valuta(db)}
    if diverse:
        registro.monete_cambiate(db, diverse)


def imposta_moneta_di_conto(db: Session, moneta_id, *, categoria_id=_MANCA) -> list[str]:
    """**Il Master sceglie la moneta di conto** (D323): un oggetto della categoria delle monete (o di una sua sotto
    categoria). `categoria_id` sceglie anche la categoria delle monete (Valori → Monete, D161). Cambiarla **riscala**
    i valori: se la nuova valeva `f` della vecchia (il suo `valore`), ogni valore si divide per `f` (la nuova vale 1,
    la vecchia 1/f) e i cambi dei regni espressi nella vecchia si esprimono nella nuova (`regni.riscala_cambi`); il
    valore relativo di ogni cosa resta lo stesso. Senza una moneta di conto di prima non c'è nulla da riscalare. La
    nuova deve avere un valore maggiore di zero. Ritorna le note."""
    from . import regni  # import locale: i cambi sono dei regni, il solo modulo che li scrive
    c = _campagna(db)
    if c is None:
        raise OggettoNonValido("Nessuna campagna presente.")
    cat_id = c.categoria_monete_id
    if categoria_id is not _MANCA:
        cat_id = _categoria(db, categoria_id).voce_id
    if cat_id is None:
        raise OggettoNonValido("Scegli prima la categoria delle monete (D323).")
    nuova = _oggetto(db, moneta_id)
    if not in_categoria(db, nuova, cat_id):
        raise OggettoNonValido(f"«{nuova.voce.nome}» non è una moneta: la moneta di conto è un oggetto della "
                               f"categoria «{catalogo.nome(db, cat_id)}» (D323).")
    note: list[str] = []
    vecchia = c.moneta_conto_id
    if vecchia is not None and vecchia != nuova.voce_id:
        f = nuova.valore
        if f is None or f <= 0:
            raise OggettoNonValido(f"«{nuova.voce.nome}» non ha un valore nella moneta di conto di adesso: senza, "
                                   "valori e cambi non si riscalano (D323). Dagli un valore prima.")
        n = 0
        for o in db.scalars(select(Oggetto).where(Oggetto.valore.is_not(None))):
            o.valore = 1.0 if o.voce_id == nuova.voce_id else o.valore / f
            n += 1
        note.append(f"Valori riscalati: {n} oggetti, ora in «{nuova.voce.nome}» (1 «{catalogo.nome(db, vecchia)}» "
                    f"= {_pulito(round(1 / f, 4))}).")
        note += regni.riscala_cambi(db, vecchia, nuova.voce_id, f)
    with se_cambiano_le_monete(db):
        c.moneta_conto_id, c.categoria_monete_id = nuova.voce_id, cat_id
    return note
