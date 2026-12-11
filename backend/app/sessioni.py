"""**Le sessioni del tavolo con l'ora di gioco** (C11, D380, D389; studio del calendario, passo 8).

Il tavolo conta le sessioni (`Campaign.session`, «Nuova sessione»); ognuna ricorda **l'ora di gioco a cui è
cominciata** (`SessioneTavolo`, revisione 0093). Il tempo del tavolo resta fuori (D379): basta l'ora di gioco.

- «Nuova sessione» (`apri`) ne apre una all'ora di adesso.
- Il Master scrive o corregge l'ora d'inizio di ogni sessione, anche passata (`correggi`): le sessioni di prima
  della revisione non l'hanno.
- Una sessione dura dal suo inizio all'inizio della sessione dopo che ha un'ora; l'ultima fino ad adesso
  (`finestra`). Una porzione può essere una sessione, o «l'ultima» (app/porzioni.py).
- Il calendario mostra l'inizio di ogni sessione a tutti (la fonte «sessioni», genere «sessione»).
- **Chi è al tavolo** (D406, revisione 0100): il Master dice quali PG sono presenti quando apre la sessione (senza
  dirlo restano quelli della sessione prima) e lo cambia durante (`imposta_presenti`). Le azioni di gruppo (il riposo
  del gruppo, il tempo che passa per «il gruppo», «tutti» in uno scontro) leggono i presenti (`presenti`). Una
  sessione che non lo ha detto fa come prima: `presenti` è None. **D444 (l'autore, 05/12)**: «nessuno al tavolo» è uno
  stato a sé (la presenza dichiarata e vuota, `SessioneTavolo.presenza_dichiarata`, revisione 0103): «tutti» vale solo
  se la presenza non è mai stata dichiarata; un PG creato a sessione aperta entra fra i presenti (`entra`).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from . import quando as Q
from .models import Campaign, Character, SessionePresenza, SessioneTavolo


class SessioneNonValida(ValueError):
    """Un'ora d'inizio scritta male (422)."""


class SessioneNonTrovata(LookupError):
    """Una sessione che il tavolo non ha ancora giocato (404)."""


def _campagna(db: Session) -> Campaign | None:
    return db.scalar(select(Campaign).order_by(Campaign.id))


def corrente(db: Session) -> int:
    """Il numero della sessione in corso."""
    c = _campagna(db)
    return max(1, c.session) if c is not None else 1


def _righe(db: Session) -> dict[int, SessioneTavolo]:
    return {r.numero: r for r in db.scalars(select(SessioneTavolo))}


def ora_inizio(db: Session, numero: int) -> int | None:
    r = db.scalar(select(SessioneTavolo).where(SessioneTavolo.numero == numero))
    return r.ora_inizio if r is not None else None


def semina(db: Session, n: int, ora: int) -> None:
    """Le sessioni di una campagna nuova alla sessione `n`, come la revisione 0093: quella in corso comincia a `ora`,
    le passate senza ora."""
    db.add_all(SessioneTavolo(numero=i, ora_inizio=ora if i == n else None) for i in range(1, n + 1))


def apri(db: Session, presenti: list[int] | None = None) -> Campaign:
    """«Nuova sessione»: il numero cresce di uno, e la sessione comincia all'ora di gioco di adesso. `presenti` = gli id
    dei PG al tavolo (D406); None = gli stessi della sessione prima (nessuno detto, se lei non lo diceva)."""
    from . import tempo
    c = _campagna(db)
    if c is None:
        raise SessioneNonTrovata("Nessuna campagna.")
    if presenti is not None:
        _controlla_pg(db, presenti)
    prima = presenza(db, c.session)
    c.session += 1
    ora = tempo.ora_di_gioco(db)
    r = db.scalar(select(SessioneTavolo).where(SessioneTavolo.numero == c.session))
    if r is None:
        r = SessioneTavolo(numero=c.session, ora_inizio=ora)
        db.add(r)
    else:
        r.ora_inizio = ora
    db.flush()
    scelti = presenti if presenti is not None else prima
    if scelti is not None:
        _scrivi_presenti(db, r, scelti)
    return c


# ---------------------------------------------------------------- chi è al tavolo (D406)

def _controlla_pg(db: Session, ids: list[int]) -> None:
    mancano = sorted({i for i in ids} - set(db.scalars(select(Character.id).where(Character.id.in_(ids)))))
    if mancano:
        raise SessioneNonTrovata(f"Personaggio {mancano[0]} non trovato.")


def _riga(db: Session, numero: int) -> SessioneTavolo | None:
    return db.scalar(select(SessioneTavolo).where(SessioneTavolo.numero == numero))


# ---------------------------------------------------------------- il «quando» dei registri (D533)

def id_di(db: Session, numero: int) -> int:
    """L'id della riga di una sessione; una che non è mai stata scritta nasce adesso, senza ora d'inizio."""
    if any(isinstance(o, SessioneTavolo) for o in db.new):
        db.flush()
    trovato = db.scalar(select(SessioneTavolo.id).where(SessioneTavolo.numero == numero))
    return trovato if trovato is not None else db.execute(
        insert(SessioneTavolo.__table__).values(numero=numero)).inserted_primary_key[0]


def numero_di(db: Session, sessione_id: int | None) -> int | None:
    r = db.get(SessioneTavolo, sessione_id) if sessione_id is not None else None
    return r.numero if r is not None else None


def quando(db: Session, ora_gioco: int | None = None) -> dict:
    """I campi `Quando` (app/quando.py) di una riga di registro scritta adesso: la sessione in corso, l'ora vera e
    l'ora di gioco (`ora_gioco`, o quella dell'orologio della campagna)."""
    from . import tempo
    return {"sessione_id": id_di(db, corrente(db)), "at": Q.adesso(),
            "ora_gioco": tempo.ora_di_gioco(db) if ora_gioco is None else ora_gioco}


def nella(modello, numero: int):
    """La condizione «è di quella sessione» per un modello con `sessione_id`."""
    return modello.sessione_id == select(SessioneTavolo.id).where(SessioneTavolo.numero == numero).scalar_subquery()


def _scrivi_presenti(db: Session, r: SessioneTavolo, ids: list[int] | None) -> None:
    """Scrive chi è al tavolo; None toglie la dichiarazione (la sessione non lo dice più), [] è «nessuno» (D444)."""
    r.presenza_dichiarata = ids is not None
    voluti = list(dict.fromkeys(int(i) for i in ids or []))
    for x in db.scalars(select(SessionePresenza).where(SessionePresenza.sessione_id == r.id)):
        if x.pg_id not in voluti:
            db.delete(x)
    gia = set(db.scalars(select(SessionePresenza.pg_id).where(SessionePresenza.sessione_id == r.id)))
    db.add_all(SessionePresenza(sessione_id=r.id, pg_id=i) for i in voluti if i not in gia)
    db.flush()


def presenza(db: Session, numero: int | None = None) -> list[int] | None:
    """Gli id dei PG presenti nella sessione `numero` (None = quella in corso), in ordine di id; None se la sessione
    non ha detto chi c'è; [] se ha detto «nessuno» (D444)."""
    r = _riga(db, corrente(db) if numero is None else numero)
    if r is None or not r.presenza_dichiarata:
        return None
    return sorted(db.scalars(select(SessionePresenza.pg_id).where(SessionePresenza.sessione_id == r.id)))


def entra(db: Session, pg_id: int) -> None:
    """D444: un PG creato a sessione aperta entra fra i presenti, se la sessione dice chi c'è (se non lo dice, è già
    fra «tutti»)."""
    r = _riga(db, corrente(db))
    if r is None or not r.presenza_dichiarata:
        return
    if db.scalar(select(SessionePresenza.id).where(SessionePresenza.sessione_id == r.id,
                                                   SessionePresenza.pg_id == pg_id)) is None:
        db.add(SessionePresenza(sessione_id=r.id, pg_id=pg_id))
        db.flush()


def imposta_presenti(db: Session, numero: int, ids: list[int] | None) -> list[int] | None:
    """Il Master scrive chi è al tavolo in una sessione già cominciata: [] = nessuno (D444), None = la sessione non lo
    dice più («tutti»)."""
    if not 1 <= numero <= corrente(db):
        raise SessioneNonTrovata(f"La sessione {numero} non c'è ancora (siamo alla {corrente(db)}).")
    _controlla_pg(db, ids or [])
    r = _riga(db, numero)
    if r is None:
        r = SessioneTavolo(numero=numero, ora_inizio=None)
        db.add(r)
        db.flush()
    _scrivi_presenti(db, r, ids)
    return presenza(db, numero)


def presenti(db: Session) -> list[Character] | None:
    """I PG al tavolo nella sessione in corso (D406); None se la sessione non lo dice (le azioni di gruppo fanno come
    prima)."""
    ids = presenza(db)
    if ids is None:
        return None
    return list(db.scalars(select(Character).where(Character.id.in_(ids)).order_by(Character.id)))


def e_presente(db: Session, pg_id: int) -> bool:
    """Se il PG è al tavolo nella sessione in corso; vero anche quando la sessione non dice chi c'è."""
    ids = presenza(db)
    return ids is None or pg_id in ids


def correggi(db: Session, numero: int, ora: int | None) -> None:
    """Il Master scrive (o toglie, None) l'ora d'inizio di una sessione già cominciata."""
    if not 1 <= numero <= corrente(db):
        raise SessioneNonTrovata(f"La sessione {numero} non c'è ancora (siamo alla {corrente(db)}).")
    if ora is not None and ora < 0:
        raise SessioneNonValida("L'ora d'inizio è un'ora dell'orologio (0 o più).")
    r = db.scalar(select(SessioneTavolo).where(SessioneTavolo.numero == numero))
    if r is None:
        db.add(SessioneTavolo(numero=numero, ora_inizio=ora))
    else:
        r.ora_inizio = ora


def _fine(righe: dict[int, SessioneTavolo], numero: int, n: int) -> int | None:
    """L'inizio della prima sessione dopo `numero` che ha un'ora; None se non ce n'è (dura fino ad adesso)."""
    for k in range(numero + 1, n + 1):
        r = righe.get(k)
        if r is not None and r.ora_inizio is not None:
            return r.ora_inizio
    return None


def finestra(db: Session, numero: int) -> tuple[int, int] | None:
    """[da, a] della sessione: dal suo inizio a un secondo prima dell'inizio della successiva (che ha un'ora), o ad
    adesso. None se la sessione non ha un'ora d'inizio. Se l'orologio è tornato indietro, la finestra non è mai
    più corta di un istante."""
    from . import tempo
    n = corrente(db)
    righe = _righe(db)
    r = righe.get(numero)
    if r is None or r.ora_inizio is None or not 1 <= numero <= n:
        return None
    dopo = _fine(righe, numero, n)
    a = dopo - 1 if dopo is not None else tempo.ora_di_gioco(db)
    return r.ora_inizio, max(r.ora_inizio, a)


def elenco(db: Session) -> list[dict]:
    """Le sessioni giocate, dalla prima alla corrente: {id, numero, ora_inizio, data, fine, data_fine, corrente,
    presenti (gli id dei PG al tavolo, D406; None = la sessione non lo dice)}.
    `fine` = l'inizio della sessione dopo (None: l'ultima, o una senza ora)."""
    from . import calendari
    n = corrente(db)
    righe = _righe(db)
    out = []
    for k in range(1, n + 1):
        r = righe.get(k)
        ora = r.ora_inizio if r is not None else None
        fine = _fine(righe, k, n) if ora is not None else None
        out.append({"id": r.id if r is not None else None, "numero": k, "ora_inizio": ora,
                    "data": calendari.leggi(db, ora) if ora is not None else None,
                    "fine": fine, "data_fine": calendari.leggi(db, fine) if fine is not None else None,
                    "corrente": k == n, "presenti": presenza(db, k)})
    return out


def voci_calendario(db: Session, finestra, lettore) -> list[dict]:
    """La fonte del calendario: l'inizio di ogni sessione nella finestra, per tutti (D389)."""
    from . import calendario as CAL
    n = corrente(db)
    q = select(SessioneTavolo).where(SessioneTavolo.ora_inizio.is_not(None), SessioneTavolo.numero <= n,
                                     SessioneTavolo.ora_inizio >= finestra.da, SessioneTavolo.ora_inizio <= finestra.a)
    return [CAL.voce(db, r.ora_inizio, "sessione", dato=("sessione", r.id), testo=f"Sessione {r.numero}")
            for r in db.scalars(q.order_by(SessioneTavolo.ora_inizio, SessioneTavolo.numero))]


def _registra_calendario() -> None:
    from . import calendario
    calendario.registra_fonte("sessioni", voci_calendario)


_registra_calendario()
