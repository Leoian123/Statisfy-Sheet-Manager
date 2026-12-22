"""**Le strade: mezzi di viaggio e distanze fra possedimenti** (D510; revisione 0124).

- **Un mezzo di viaggio** (`mezzo_viaggio`) è un dato del mondo scritto dal Master: a piedi, a cavallo, in nave. Le
  distanze lo indicano per id. Le regole non hanno velocità.
- **Una distanza** (`distanza`) dice quante ore servono da un possedimento a un altro con un mezzo. È facoltativa.
- **Andata e ritorno** (D510, «Da confermare»): una riga vale anche al ritorno finché il Master non scrive la riga del
  ritorno, che allora vale lei (`ore_fra`). Così un percorso simmetrico si scrive una volta, e uno in salita o
  controcorrente si scrive due volte. Passare a righe sempre simmetriche o sempre orientate tocca solo questo modulo.
- **Sono dati da leggere e da proporre**: «Il tempo passa» con il viaggio propone le ore (`proposta`), che il Master
  cambia. Li legge anche il mercato (`mercato.riferimento`, D608), quando ci sono e senza pretenderli. Nessun controllo
  li lega a una mappa: la mappa futura (punto aperto) potrà incapsularli o sostituirli.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .models import Distanza, MezzoViaggio, Possedimento

ORE_MAX = 24 * 366  # un anno di viaggio
NOME_MAX, NOTA_MAX = 60, 200


class ViaggioNonValido(ValueError):
    """Una richiesta sui mezzi o sulle distanze fatta male (422; «… non trovato.» è un 404)."""


class Conflitto(ViaggioNonValido):
    """Un mezzo che le distanze usano ancora (409)."""


# ---------------------------------------------------------------- i mezzi

def _nome(v) -> str:
    n = " ".join(str(v or "").split())
    if not n:
        raise ViaggioNonValido("Il nome del mezzo è vuoto.")
    if len(n) > NOME_MAX:
        raise ViaggioNonValido(f"Il nome del mezzo è lungo al più {NOME_MAX} caratteri.")
    return n


def mezzi(db: Session) -> list[dict]:
    """I mezzi di viaggio, per nome: [{id, nome, distanze (quante righe lo usano)}]."""
    usi: dict[int, int] = {}
    for mid in db.scalars(select(Distanza.mezzo_id)):
        usi[mid] = usi.get(mid, 0) + 1
    tutti = sorted(db.scalars(select(MezzoViaggio)), key=lambda m: m.nome.casefold())
    return [{"id": m.id, "nome": m.nome, "distanze": usi.get(m.id, 0)} for m in tutti]


def _mezzo(db: Session, mid) -> MezzoViaggio:
    m = db.get(MezzoViaggio, mid) if isinstance(mid, int) and not isinstance(mid, bool) else None
    if m is None:
        raise ViaggioNonValido("Mezzo di viaggio non trovato.")
    return m


def _nome_libero(db: Session, nome: str, tranne: int | None = None) -> None:
    for m in db.scalars(select(MezzoViaggio)):
        if m.id != tranne and m.nome.casefold() == nome.casefold():
            raise ViaggioNonValido(f"C'è già il mezzo «{m.nome}».")


def crea_mezzo(db: Session, nome) -> MezzoViaggio:
    n = _nome(nome)
    _nome_libero(db, n)
    m = MezzoViaggio(nome=n)
    db.add(m)
    db.flush()
    return m


def rinomina_mezzo(db: Session, mid, nome) -> MezzoViaggio:
    m = _mezzo(db, mid)
    n = _nome(nome)
    _nome_libero(db, n, tranne=m.id)
    m.nome = n
    db.flush()
    return m


def elimina_mezzo(db: Session, mid) -> None:
    """Toglie un mezzo che nessuna distanza usa: le distanze non spariscono da sole (409)."""
    m = _mezzo(db, mid)
    n = db.scalar(select(Distanza.id).where(Distanza.mezzo_id == m.id).limit(1))
    if n is not None:
        raise Conflitto(f"«{m.nome}» è usato da qualche distanza: togli prima quelle.")
    db.delete(m)
    db.flush()


# ---------------------------------------------------------------- le distanze

def _possedimento(db: Session, pid) -> Possedimento:
    p = db.get(Possedimento, pid) if isinstance(pid, int) and not isinstance(pid, bool) else None
    if p is None:
        raise ViaggioNonValido("Possedimento non trovato.")
    return p


def _api(d: Distanza, nomi: dict[int, str], mezzi_: dict[int, str]) -> dict:
    return {"id": d.id, "da": {"id": d.da_id, "nome": nomi.get(d.da_id, "?")},
            "a": {"id": d.a_id, "nome": nomi.get(d.a_id, "?")},
            "mezzo": {"id": d.mezzo_id, "nome": mezzi_.get(d.mezzo_id, "?")}, "ore": d.ore, "nota": d.nota}


def distanze(db: Session, possedimento_id: int | None = None) -> list[dict]:
    """Le distanze scritte, o quelle che toccano un possedimento (all'andata o al ritorno): [{id, da {id, nome}, a,
    mezzo, ore, nota, ritorno}]. `ritorno` = le ore del ritorno: quelle della riga del ritorno se c'è, altrimenti le
    stesse (D510)."""
    q = select(Distanza).order_by(Distanza.id)
    if possedimento_id is not None:
        _possedimento(db, possedimento_id)
        q = q.where(or_(Distanza.da_id == possedimento_id, Distanza.a_id == possedimento_id))
    righe = list(db.scalars(q))
    ids = {x for d in righe for x in (d.da_id, d.a_id)}
    nomi = dict(db.execute(select(Possedimento.id, Possedimento.nome).where(Possedimento.id.in_(ids))).all()) if ids else {}
    mz = dict(db.execute(select(MezzoViaggio.id, MezzoViaggio.nome)).all())
    per_chiave = {(d.da_id, d.a_id, d.mezzo_id): d for d in righe}
    out = []
    for d in righe:
        inversa = per_chiave.get((d.a_id, d.da_id, d.mezzo_id))  # c'è sempre fra le righe, se è scritta
        out.append({**_api(d, nomi, mz), "ritorno": inversa.ore if inversa is not None else d.ore,
                    "ritorno_scritto": inversa is not None})
    return out


def _ore(v) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 < v <= ORE_MAX:
        raise ViaggioNonValido(f"Le ore sono un numero maggiore di zero (al più {ORE_MAX}).")
    return float(v)


def scrivi(db: Session, da_id, a_id, mezzo_id, ore, nota: str = "") -> Distanza:
    """Scrive (o riscrive) le ore da `da_id` ad `a_id` con il mezzo: una riga per luoghi e mezzo, in quel verso."""
    da, a, m = _possedimento(db, da_id), _possedimento(db, a_id), _mezzo(db, mezzo_id)
    if da.id == a.id:
        raise ViaggioNonValido("Partenza e arrivo sono lo stesso possedimento.")
    h = _ore(ore)
    testo = " ".join(str(nota or "").split())[:NOTA_MAX]
    d = db.scalar(select(Distanza).where(Distanza.da_id == da.id, Distanza.a_id == a.id, Distanza.mezzo_id == m.id))
    if d is None:
        d = Distanza(da_id=da.id, a_id=a.id, mezzo_id=m.id, ore=h, nota=testo)
        db.add(d)
    else:
        d.ore, d.nota = h, testo
    db.flush()
    return d


def elimina(db: Session, did) -> None:
    d = db.get(Distanza, did) if isinstance(did, int) and not isinstance(did, bool) else None
    if d is None:
        raise ViaggioNonValido("Distanza non trovata.")
    db.delete(d)
    db.flush()


def ore_fra(db: Session, da_id: int, a_id: int, mezzo_id: int) -> tuple[float, bool] | None:
    """Le ore da `da_id` ad `a_id` con il mezzo: (ore, diretta). La riga in quel verso, altrimenti quella del verso
    opposto (diretta falso); None se nessuna delle due c'è."""
    for x, y, diretta in ((da_id, a_id, True), (a_id, da_id, False)):
        d = db.scalar(select(Distanza).where(Distanza.da_id == x, Distanza.a_id == y, Distanza.mezzo_id == mezzo_id))
        if d is not None:
            return d.ore, diretta
    return None


def collegati(db: Session, possedimento_id: int) -> set[int]:
    """I possedimenti a cui una distanza scritta lega questo, in un verso o nell'altro."""
    return {x for r in db.execute(select(Distanza.da_id, Distanza.a_id).where(
        or_(Distanza.da_id == possedimento_id, Distanza.a_id == possedimento_id))) for x in r} - {possedimento_id}


def ore_minime(db: Session, da_id: int, a_id: int) -> float | None:
    """Le ore da `da_id` ad `a_id` con il mezzo più veloce fra quelli scritti; None se nessuna distanza li lega."""
    mezzi_ = db.scalars(select(Distanza.mezzo_id).where(or_(
        (Distanza.da_id == da_id) & (Distanza.a_id == a_id), (Distanza.da_id == a_id) & (Distanza.a_id == da_id)))
        .distinct())
    return min((t[0] for m in mezzi_ if (t := ore_fra(db, da_id, a_id, m)) is not None), default=None)


def proposta(db: Session, da_id, a_id, mezzo_id) -> dict:
    """**Le ore che «Il tempo passa» propone per un viaggio** (D510): {ore, secondi, diretta, da, a, mezzo}, oppure
    `ore` vuote se la distanza non è scritta. Solo una proposta: il Master la cambia prima di far passare il tempo."""
    da, a, m = _possedimento(db, da_id), _possedimento(db, a_id), _mezzo(db, mezzo_id)
    trovata = ore_fra(db, da.id, a.id, m.id) if da.id != a.id else None
    base = {"da": {"id": da.id, "nome": da.nome}, "a": {"id": a.id, "nome": a.nome},
            "mezzo": {"id": m.id, "nome": m.nome}}
    if trovata is None:
        return {**base, "ore": None, "secondi": None, "diretta": None}
    ore, diretta = trovata
    return {**base, "ore": ore, "secondi": int(round(ore * 3600)), "diretta": diretta}
