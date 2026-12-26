"""**Il registro dei movimenti** (D609, D605-T; tappa 1 del motore economico, D613).

Niente nasce o sparisce senza una riga che lo dice: ogni via che cambia quante copie di un oggetto ha un portatore
scrive qui un `Movimento`. È il solo modulo che scrive `movimento`, `scambio` e `scambio_riga`.

- **Solo aggiunte.** Una riga non si corregge e non si toglie (D263). L'ordine dei fatti è l'ordine di scrittura
  (`id`), non l'ora di gioco: l'orologio può tornare indietro (D269).
- **«Nessuno» è il mondo** (D605): `da` vuoto = la copia nasce, `a` vuoto = la copia sparisce.
- **La causa** (forma scelta dall'autore il 21/12/2026): un tipo da un elenco chiuso (`CAUSE`, definito una volta in
  app/models.py per il vincolo della tabella) più gli id di ciò che l'ha causato (`Causa`). `oggetti.dai`, `sposta` e
  `togli` la chiedono sempre.
- **La rettifica.** Quattro vie cambiano le borse senza conoscere una causa: l'annullamento di un'azione
  (`oggetti.ripristina`), l'eliminazione di un portatore (app/attori.py), l'esemplare che diventa un PNG
  (`persone._ripunta`), la copia rimessa per leggere il passato (`istantanee.rimetti`). Scrivono una riga con la causa
  «rettifica», per differenza fra il registro e le borse.
- **La conservazione** (`squilibri`): per ogni portatore e oggetto, ciò che il registro dice che ha (entrato meno
  uscito) coincide con le copie nelle sue borse.
- **Il valore** di una riga è quello di una copia in quel momento: scritto sulla definizione, o dalla sua rarità
  (`oggetti.derivati`); vuoto = non definito (D6). Il prezzo con il luogo e il mercato arriva con le tappe dopo.

Pagare, prezzo, anteprima, esecuzione e annullamento di uno scambio non sono qui: app/valute.py, app/prezzi.py,
app/scambi.py.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, fields

from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from . import adesso, attori, quando as Q
from .models import (_CAUSE_MOVIMENTO, Campaign, Movimento, Oggetto, OggettoIstanza, Scambio, ScambioRiga,
                     SessioneTavolo)

CAUSE: tuple[str, ...] = _CAUSE_MOVIMENTO
# che cosa dice ogni causa, per chi legge il registro
NOMI_CAUSE: dict[str, str] = {
    "master": "Il Master, a mano",
    "giocatore": "Il giocatore, dalla scheda",
    "offerta": "Un'offerta accettata",
    "ricompensa": "Il bottino di uno scontro",
    "missione": "La ricompensa di una missione",
    "concessione": "Concesso da una fonte",
    "uso": "Consumato con l'uso",
    "richiesta": "Una richiesta accettata",
    "forgia": "Creato nella Forgia",
    "scambio": "Uno scambio",
    "rettifica": "Rettifica",
    "lavoro": "Un lavoro d'artigiano",
}
assert set(NOMI_CAUSE) == set(CAUSE)
RETTIFICA_TIPO = "rettifica"
# le tabelle che non si riscrivono mai: chi sposta le righe di un portatore a un altro (`persone._ripunta`) le salta.
# `costo_medio` è una memoria del registro (D610): la aggiorna il passaggio delle copie, che il registro scrive
SOLO_AGGIUNTE: frozenset[str] = frozenset({"movimento", "costo_medio"})

_IN_CORSO = "registro.causa"  # nella `info` della sessione: la causa di ciò che si sta dando per una via generica


@dataclass(frozen=True)
class Causa:
    """**Perché le copie si muovono**: il `tipo` (uno di `CAUSE`) e, quando c'è una riga da indicare, il suo id."""
    tipo: str
    autore_id: int | None = None  # l'utente che ha agito
    offerta_id: int | None = None
    scontro_id: int | None = None
    incontro_id: int | None = None  # un incontro della Forgia
    ticket_id: int | None = None  # una richiesta
    missione_id: int | None = None
    voce_id: int | None = None  # la voce che concede, o l'abilità usata
    scambio_id: int | None = None
    lavoro_id: int | None = None  # D656
    costo: float | None = None  # quanto è costata ogni copia, quando a dirlo è un lavoro

    def __post_init__(self) -> None:
        if self.tipo not in CAUSE:
            raise ValueError(f"Causa sconosciuta: una fra {', '.join(CAUSE)}.")

    def colonne(self) -> dict:
        return {"causa": self.tipo, **{f.name: getattr(self, f.name) for f in fields(self) if f.name != "tipo"}}


RETTIFICA = Causa(RETTIFICA_TIPO)


@contextmanager
def per(db: Session, causa: Causa):
    """Dentro il blocco, chi dà un oggetto per una via generica (il `dai` di un tipo di voce, una concessione) trova
    questa causa con `in_corso`."""
    prima = db.info.get(_IN_CORSO)
    db.info[_IN_CORSO] = causa
    try:
        yield
    finally:
        if prima is None:
            db.info.pop(_IN_CORSO, None)
        else:
            db.info[_IN_CORSO] = prima


def in_corso(db: Session) -> Causa | None:
    return db.info.get(_IN_CORSO)


_ORA = "registro.ora"  # nella `info` della sessione: l'ora di gioco dello scambio in corso (D617)


@contextmanager
def all_ora(db: Session, ora: int | None):
    """Dentro il blocco le righe del registro portano `ora` come ora di gioco, invece dell'ora del mondo: l'ora di
    uno scambio è il presente di chi agisce (D617). `None` = l'ora del mondo, come sempre."""
    prima = db.info.get(_ORA)
    db.info[_ORA] = ora
    try:
        yield
    finally:
        if prima is None:
            db.info.pop(_ORA, None)
        else:
            db.info[_ORA] = prima


_MERCATO = "registro.mercato"  # nella `info` della sessione: quanto valgono le copie dello scambio in corso (D610)


@contextmanager
def al_mercato(db: Session, valori: dict[int, object]):
    """Dentro il blocco le righe del registro portano come **valore di mercato** quello di `valori` ({oggetto_id:
    numero, o vuoto se non è definito}): lo dice chi apre lo scambio, che conosce il luogo (app/prezzi.py). Un oggetto
    che non c'è, e ogni movimento fuori da uno scambio, porta il suo valore."""
    prima = db.info.get(_MERCATO)
    db.info[_MERCATO] = valori
    try:
        yield
    finally:
        if prima is None:
            db.info.pop(_MERCATO, None)
        else:
            db.info[_MERCATO] = prima


def _quando(db: Session) -> dict:
    """I campi `Quando` di una riga scritta adesso: l'ora dell'orologio della campagna (o quella dello scambio in
    corso, `all_ora`) e la sessione in corso, se la sua riga c'è. A differenza di `adesso.quando` non fa nascere nulla: il seme dà oggetti prima che la campagna e le
    sessioni esistano, e allora ora e sessione restano vuote (non si sa)."""
    c = db.scalar(select(Campaign).order_by(Campaign.id))
    if c is None:
        return {"sessione_id": None, "ora_gioco": None, "at": Q.adesso()}
    sid = db.scalar(select(SessioneTavolo.id).where(SessioneTavolo.numero == adesso.corrente(db)))
    ora = db.info.get(_ORA)
    return {"sessione_id": sid, "ora_gioco": adesso.ora_di_gioco(db) if ora is None else int(ora), "at": Q.adesso()}


def _ora_mondo(db: Session) -> int | None:
    """L'ora dell'orologio del mondo, qualunque sia l'ora dello scambio in corso (D607: la pressione del mercato si
    conta sul mondo). Vuota senza campagna."""
    return adesso.ora_di_gioco(db) if db.scalar(select(Campaign.id).order_by(Campaign.id)) is not None else None


_VALORE: list = []  # come si legge il valore di una copia: lo dice chi conosce gli oggetti (app/oggetti.py)
_COSTO: dict = {}  # chi tiene il costo di ciò che si ha: lo dice chi legge il registro (app/guadagno.py)


def registra_valore(fn) -> None:
    """`fn(oggetto) -> numero o vuoto`: il valore di una copia adesso. Il registro sta sotto gli oggetti e non li
    importa."""
    _VALORE[:] = [fn]


def registra_costo(movimento, monete) -> None:
    """Chi tiene il costo di ciò che si ha (app/guadagno.py): `movimento(db, m)` dopo ogni movimento fuori da uno
    scambio, `monete(db, oggetti_id)` quando quegli oggetti diventano monete o non lo sono più."""
    _COSTO.update(movimento=movimento, monete=monete)


def monete_cambiate(db: Session, oggetti_id: set[int]) -> None:
    _COSTO["monete"](db, oggetti_id)


def _valore(db: Session, oggetto_id: int) -> float | None:
    o = db.get(Oggetto, oggetto_id)
    v = _VALORE[0](o) if o is not None and _VALORE else None
    return float(v) if v is not None else None


def scrivi(db: Session, oggetto_id: int, quantita: int, da: int | None, a: int | None, causa: Causa) -> Movimento:
    """Una riga del registro: `quantita` copie di `oggetto_id` da un portatore a un altro (per `portatore_id`; vuoto =
    il mondo), con l'ora dell'orologio della campagna, il valore di una copia adesso e quello di mercato (`al_mercato`).
    Un movimento fuori da uno scambio aggiorna subito il costo di ciò che si ha; uno scambio lo aggiorna quando si
    chiude (`dopo_scambio.concludi`), perché il costo dipende da tutti i suoi movimenti insieme."""
    if not isinstance(causa, Causa):
        raise TypeError("Un movimento chiede una causa (registro.Causa).")
    valore, qui = _valore(db, oggetto_id), db.info.get(_MERCATO) or {}
    mercato = qui[oggetto_id] if oggetto_id in qui else valore
    m = Movimento(oggetto_id=oggetto_id, quantita=int(quantita), da_portatore_id=da, a_portatore_id=a, valore=valore,
                  valore_mercato=float(mercato) if mercato is not None else None, **causa.colonne(), **_quando(db))
    db.add(m)
    db.flush()
    if m.scambio_id is None:
        _COSTO["movimento"](db, m)
    return m


def apri_scambio(db: Session, *, possedimento_id: int | None = None, eseguito_da: int | None = None,
                 offerta_id: int | None = None, agisce: int | None = None, controparte: int | None = None,
                 prezzo: float | None = None, scarto: float | None = None, righe=(),
                 annulla: int | None = None, innesco_id: int | None = None) -> Scambio:
    """Uno scambio avvenuto, che raggruppa i movimenti di un gesto (`Causa.scambio_id`). `agisce` e `controparte`
    sono `portatore_id`; `righe` sono le righe del prezzo, nell'ordine in cui si leggono: dizionari {passo,
    oggetto_id, testo, effetto, totale} (D619). `annulla` = lo scambio che questo rifà all'indietro (D623): uno
    scambio si annulla una volta sola, e la seconda scrittura è un errore del DB (il vincolo di unicità).
    `innesco_id` = la scadenza da cui viene il pagamento (D612, app/scadenze.py)."""
    s = Scambio(possedimento_id=possedimento_id, eseguito_da=eseguito_da, offerta_id=offerta_id,
                agisce_portatore_id=agisce, controparte_portatore_id=controparte, prezzo=prezzo, scarto=scarto,
                annulla_scambio_id=annulla, innesco_id=innesco_id, ora_mondo=_ora_mondo(db), **_quando(db))
    db.add(s)
    db.flush()
    for i, r in enumerate(righe, 1):
        db.add(ScambioRiga(scambio_id=s.id, ordine=i, oggetto_id=r.get("oggetto_id"), passo=r["passo"],
                           testo=str(r["testo"])[:300], effetto=str(r.get("effetto") or "")[:60],
                           totale=float(r["totale"]) if r.get("totale") is not None else None))
    db.flush()
    return s


def movimenti_di(db: Session, scambio_id: int) -> list[Movimento]:
    """I movimenti di uno scambio, nell'ordine in cui sono stati scritti."""
    return list(db.scalars(select(Movimento).where(Movimento.scambio_id == scambio_id).order_by(Movimento.id)))


def fuori_conto(db: Session) -> set[int]:
    """Gli scambi che non contano per dire qual è l'ultimo (D609): quelli annullati e i loro annullamenti. Insieme
    non hanno mosso nulla."""
    out: set[int] = set()
    for sid, annullato in db.execute(select(Scambio.id, Scambio.annulla_scambio_id)
                                     .where(Scambio.annulla_scambio_id.is_not(None))):
        out |= {sid, annullato}
    return out


def righe_di(db: Session, scambio_id: int) -> list[ScambioRiga]:
    """Le righe del prezzo di uno scambio, nell'ordine in cui si leggono."""
    return list(db.scalars(select(ScambioRiga).where(ScambioRiga.scambio_id == scambio_id)
                           .order_by(ScambioRiga.ordine)))


# ---------------------------------------------------------------- la conservazione

def borse(db: Session, portatore_id: int | None = None) -> dict[tuple[int, int], int]:
    """Le copie nelle borse: {(portatore_id, oggetto_id): quante}."""
    q = select(OggettoIstanza.portatore_id, OggettoIstanza.oggetto_id, func.sum(OggettoIstanza.quantita))
    if portatore_id is not None:
        q = q.where(OggettoIstanza.portatore_id == portatore_id)
    return {(p, o): int(n) for p, o, n in db.execute(q.group_by(OggettoIstanza.portatore_id,
                                                                 OggettoIstanza.oggetto_id))}


def saldi(db: Session, portatore_id: int | None = None) -> dict[tuple[int, int], int]:
    """Ciò che il registro dice che ognuno ha: {(portatore_id, oggetto_id): entrato meno uscito}, senza gli zeri."""
    out: dict[tuple[int, int], int] = {}
    for col, segno in ((Movimento.a_portatore_id, 1), (Movimento.da_portatore_id, -1)):
        q = select(col, Movimento.oggetto_id, func.sum(Movimento.quantita)).where(col.is_not(None))
        if portatore_id is not None:
            q = q.where(col == portatore_id)
        for p, o, n in db.execute(q.group_by(col, Movimento.oggetto_id)):
            out[(p, o)] = out.get((p, o), 0) + segno * int(n)
    return {k: v for k, v in out.items() if v}


def squilibri(db: Session, portatore_id: int | None = None) -> list[dict]:
    """**Il controllo di conservazione** (D609): dove il registro e le borse non coincidono, [{portatore_id,
    oggetto_id, registro, borse}]. Vuoto = le copie tornano."""
    r, b = saldi(db, portatore_id), borse(db, portatore_id)
    return [{"portatore_id": p, "oggetto_id": o, "registro": r.get((p, o), 0), "borse": b.get((p, o), 0)}
            for p, o in sorted(set(r) | set(b)) if r.get((p, o), 0) != b.get((p, o), 0)]


def rettifica(db: Session, portatore_id: int | None = None) -> list[Movimento]:
    """**Una riga di rettifica per ogni differenza** fra il registro e le borse (di un portatore, o di tutti): ciò che
    le borse hanno in più arriva dal mondo, ciò che hanno in meno ci torna. Per le vie che non conoscono una causa."""
    out = []
    for x in squilibri(db, portatore_id):
        d = x["borse"] - x["registro"]
        p = x["portatore_id"]
        out.append(scrivi(db, x["oggetto_id"], abs(d), None if d > 0 else p, p if d > 0 else None, RETTIFICA))
    return out


def passaggio(db: Session, da: int, a: int, copie: dict[tuple[int, int], int]) -> list[Movimento]:
    """Le copie che un portatore aveva (`copie`, da `borse`) sono ora di un altro, senza una causa: una riga di
    rettifica per oggetto, dall'uno all'altro (l'esemplare che diventa un PNG, D508)."""
    return [scrivi(db, o, n, da, a, RETTIFICA) for (_, o), n in sorted(copie.items()) if n > 0]


def _eliminato(conn, portatore_id: int) -> None:
    """**Un portatore sta per essere eliminato**: le sue copie se ne vanno con lui (la chiave esterna le toglie), e il
    registro lo dice con una riga di rettifica per oggetto, verso il mondo. Dentro il salvataggio della sessione: si
    scrive con la connessione, e il valore è solo quello scritto sulla definizione. Tolta la riga del portatore, il
    lato `da` resta vuoto."""
    oi, m, o, c = OggettoIstanza.__table__, Movimento.__table__, Oggetto.__table__, Campaign.__table__
    righe = conn.execute(select(oi.c.oggetto_id, func.sum(oi.c.quantita), o.c.valore)
                         .join(o, o.c.voce_id == oi.c.oggetto_id).where(oi.c.portatore_id == portatore_id)
                         .group_by(oi.c.oggetto_id, o.c.valore).order_by(oi.c.oggetto_id)).all()
    if not righe:
        return
    ora = conn.scalar(select(c.c.ora_gioco).order_by(c.c.id).limit(1))
    conn.execute(insert(m), [{"oggetto_id": oid, "quantita": int(n), "da_portatore_id": portatore_id,
                              "a_portatore_id": None, "causa": RETTIFICA_TIPO, "valore": v, "ora_gioco": ora,
                              "at": Q.adesso()} for oid, n, v in righe])


attori.PRIMA_DI_ELIMINARE.append(_eliminato)


# ---------------------------------------------------------------- leggere

def di(db: Session, portatore_id: int | None = None, *, limite: int = 200) -> list[Movimento]:
    """Le ultime righe del registro (di un portatore, o di tutti), dalla più recente: l'ordine è quello di scrittura."""
    q = select(Movimento)
    if portatore_id is not None:
        q = q.where((Movimento.da_portatore_id == portatore_id) | (Movimento.a_portatore_id == portatore_id))
    return list(db.scalars(q.order_by(Movimento.id.desc()).limit(limite)))
