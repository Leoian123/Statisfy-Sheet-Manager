"""**I terreni di caccia** (D707, D707-T; revisione 0172): i punti da cui nascono i mostri che infestano una zona.

Un terreno non è un luogo d'interesse (un possedimento, D293): ha un nome, una posizione sua e l'elenco di ciò che ci nasce,
cioè per ogni specie fra che livelli e ogni quanto se ne trova un esemplare. Può stare nella stessa casella di un luogo: la
miniera di cobalto resta una miniera, e intorno nascono i goblin minatori. Niente lega i due, tranne il punto della mappa.

- **Chi lo conosce** lo dice la visione (tipo di dato «terreno», partenza nulla): il Master lo rivela, o qualcuno lo racconta
  (un ricordo). Un giocatore manda a caccia il suo PG solo dove conosce.
- **Le prede vinte** (`TerrenoVinte`, D706): quante di una specie un PG ne ha vinte lì da quando gliene è apparsa una migliore.

- **Il branco** (`branco`, D710): con quali altre specie del terreno si presenta una preda, e quante. È il contratto con
  l'ecosistema, che verrà con la mappa.

Una casella è un quadrato di lato 1 della mappa. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math
import random
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, regole, ricordi, viaggi, visione
from .accesso import per_id
from .models import (Character, Creatura, Possedimento, PossedimentoPosizione, Ricordo, RoutinePasso, TerrenoBranco, TerrenoCaccia,
                     TerrenoSpecie, TerrenoVinte, Voce)

NOME_MAX = 120
TESTO_MAX = 4000
SPECIE_MAX = 50
LIVELLO_MAX = 9999
BRANCO_MAX = 20  # quante di una specie si presentano insieme, al più
OGNI_MAX = 30 * 86400  # una preda si trova almeno una volta al mese di gioco


class TerrenoNonValido(ValueError):
    pass


class NonTrovato(TerrenoNonValido):
    pass


class InUso(TerrenoNonValido):
    pass


def terreno(db: Session, tid) -> TerrenoCaccia:
    t = per_id(db, TerrenoCaccia, tid)
    if t is None:
        raise NonTrovato("Terreno di caccia non trovato.")
    return t


# ---------------------------------------------------------------- scrittura (il Master)

def _intero(v, minimo: int, massimo: int, cosa: str) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= massimo:
        raise TerrenoNonValido(f"{cosa} va da {minimo} a {massimo}.")
    return v


def _specie(db: Session, righe) -> list[TerrenoSpecie]:
    righe = list(righe or ())
    if len(righe) > SPECIE_MAX:
        raise TerrenoNonValido(f"In un terreno nascono al più {SPECIE_MAX} specie.")
    out, visti = [], set()
    for r in righe:
        c = per_id(db, Creatura, r.get("specie_id"))
        if c is None:
            raise TerrenoNonValido("Specie non trovata.")
        if c.voce_id in visti:
            raise TerrenoNonValido(f"«{c.voce.nome}» compare due volte.")
        visti.add(c.voce_id)
        da = _intero(r.get("livello_da"), 1, LIVELLO_MAX, f"«{c.voce.nome}»: il livello più basso")
        a = _intero(r.get("livello_a"), 1, LIVELLO_MAX, f"«{c.voce.nome}»: il livello più alto")
        if a < da:
            raise TerrenoNonValido(f"«{c.voce.nome}»: il livello più alto non sta sotto il più basso.")
        out.append(TerrenoSpecie(creatura_id=c.voce_id, livello_da=da, livello_a=a,
                                 ogni_s=_intero(r.get("ogni_s"), 1, OGNI_MAX, f"«{c.voce.nome}»: ogni quanti secondi se ne trova"),
                                 branco=_branco(db, c, r.get("branco"))))
    for s in out:
        for b in s.branco:
            if b.con_id not in visti:
                raise TerrenoNonValido(f"«{catalogo.nome(db, s.creatura_id)}» si presenta solo con specie che nascono in questo terreno.")
    return out


def _branco(db: Session, c: Creatura, righe) -> list[TerrenoBranco]:
    out, visti = [], set()
    for r in righe or ():
        con = r.get("specie_id")
        if isinstance(con, bool) or not isinstance(con, int) or con in visti:
            raise TerrenoNonValido(f"Con chi si presenta «{c.voce.nome}»: ogni specie una volta sola, per id.")
        visti.add(con)
        da = _intero(r.get("da"), 0, BRANCO_MAX, f"Con «{c.voce.nome}»: il numero più basso")
        a = _intero(r.get("a"), 1, BRANCO_MAX, f"Con «{c.voce.nome}»: il numero più alto")
        if a < da:
            raise TerrenoNonValido(f"Con «{c.voce.nome}»: il numero più alto non sta sotto il più basso.")
        out.append(TerrenoBranco(con_id=con, da=da, a=a))
    return out


def _posizione(db: Session, pos: dict | None) -> tuple[int | None, float | None, float | None]:
    if pos is None:
        return None, None, None
    v = per_id(db, Voce, pos.get("piano_id"))
    if v is None or v.tipo != "piano":
        raise TerrenoNonValido("Piano non trovato.")
    for k in ("x", "y"):
        if isinstance(pos.get(k), bool) or not isinstance(pos.get(k), (int, float)) or not math.isfinite(pos[k]):
            raise TerrenoNonValido(f"La coordinata {k} è un numero.")
    return v.id, float(pos["x"]), float(pos["y"])


def scrivi(db: Session, t: TerrenoCaccia | None, campi: dict) -> TerrenoCaccia:
    """Crea (`t` None) o cambia un terreno con i campi inviati: `nome`, `descrizione`, `posizione` ({piano_id, x, y} o
    vuota: non sta ancora sulla mappa), `specie` [{specie_id, livello_da, livello_a, ogni_s, branco: [{specie_id, da, a}]}]."""
    if t is None:
        t = TerrenoCaccia(descrizione="", creato_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        campi = {"nome": "", **campi}
    if "nome" in campi:
        nome = " ".join(str(campi["nome"] or "").split())
        if not 1 <= len(nome) <= NOME_MAX:
            raise TerrenoNonValido(f"Un terreno di caccia ha un nome, al più di {NOME_MAX} caratteri.")
        t.nome = nome
    if "descrizione" in campi:
        t.descrizione = str(campi["descrizione"] or "").strip()[:TESTO_MAX]
    if "posizione" in campi:
        t.piano_id, t.x, t.y = _posizione(db, campi["posizione"])
    if "specie" in campi:
        nuove = _specie(db, campi["specie"])
        t.specie.clear()
        db.flush()  # le righe di prima si tolgono prima delle nuove (la chiave è terreno e specie)
        t.specie.extend(nuove)
    db.add(t)
    db.flush()
    return t


def elimina(db: Session, t: TerrenoCaccia) -> None:
    """Un terreno in cui una routine caccia non si toglie: prima si cambia la routine."""
    if db.scalar(select(RoutinePasso.id).where(RoutinePasso.terreno_id == t.id).limit(1)) is not None:
        raise InUso(f"In «{t.nome}» caccia una routine: cambia prima la routine.")
    db.delete(t)
    db.flush()


# ---------------------------------------------------------------- lettura

def tutti(db: Session) -> list[TerrenoCaccia]:
    return list(db.scalars(select(TerrenoCaccia).order_by(TerrenoCaccia.nome, TerrenoCaccia.id)))


def conosciuti(db: Session, pg: Character) -> list[TerrenoCaccia]:
    """I terreni che il PG conosce: glieli mostra la visione, o qualcuno gliene ha parlato (D592)."""
    lettore = visione.Lettore(db, pg)
    detti = set(db.scalars(select(Ricordo.di_terreno_id).where(
        Ricordo.portatore_id.in_(ricordi.suoi(pg)), Ricordo.di_terreno_id.is_not(None), Ricordo.saputo.is_not(None),
        Ricordo.grado >= visione.ESATTO)))
    return [t for t in tutti(db) if t.id in detti or lettore.conosce(t)]


def _nella_casella(db: Session, t: TerrenoCaccia) -> list[Possedimento]:
    """I luoghi che adesso stanno nella stessa casella."""
    if t.piano_id is None:
        return []
    qui = (math.floor(t.x), math.floor(t.y))
    ids = {p.possedimento_id for p in db.scalars(select(PossedimentoPosizione).where(
        PossedimentoPosizione.piano_id == t.piano_id, PossedimentoPosizione.a_ora.is_(None)))
        if (math.floor(p.x), math.floor(p.y)) == qui}
    return [p for i in sorted(ids) if (p := db.get(Possedimento, i)) is not None]


def api(db: Session, t: TerrenoCaccia, pg: Character | None = None) -> dict:
    """Il terreno per il Master (`pg` None) o per chi lo conosce, che dei luoghi nella casella legge solo quelli di cui sa
    il punto esatto."""
    lettore = visione.Lettore(db, pg) if pg is not None else None
    return {"id": t.id, "nome": t.nome, "descrizione": t.descrizione,
            "posizione": None if t.piano_id is None else
            {"piano": {"id": t.piano_id, "nome": catalogo.nome(db, t.piano_id) or ""}, "x": t.x, "y": t.y},
            "nella_casella": [{"id": p.id, "nome": p.nome} for p in _nella_casella(db, t)
                              if lettore is None or lettore.grado(p, "dove") >= visione.ESATTO],
            "specie": [{"specie_id": s.creatura_id, "nome": catalogo.nome(db, s.creatura_id) or "", "livello_da": s.livello_da,
                        "livello_a": s.livello_a, "ogni_s": s.ogni_s,
                        "branco": [{"specie_id": b.con_id, "nome": catalogo.nome(db, b.con_id) or "", "da": b.da, "a": b.a}
                                   for b in s.branco]} for s in t.specie]}


# ---------------------------------------------------------------- il branco (D710): il contratto con l'ecosistema

def branco(db: Session, t: TerrenoCaccia, specie_id: int, caso: random.Random) -> list[tuple[Creatura, int]]:
    """**Chi si presenta quando si trova quella specie in quel terreno**: [(specie, livello)], per prima quella cercata.

    **Contratto (D710).** Oggi lo dicono le righe scritte dal Master (`TerrenoBranco`). Quando ci sarà l'ecosistema, con i
    terreni che si influenzano fra loro, sarà lui a rispondere: chi caccia chiede solo qui, e non cambia."""
    riga = t.riga(specie_id)
    chi = [riga] + [t.riga(b.con_id) for b in riga.branco for _ in range(caso.randint(b.da, b.a))]
    return [(db.get(Creatura, s.creatura_id), caso.randint(s.livello_da, s.livello_a)) for s in chi if s is not None]


# ---------------------------------------------------------------- il viaggio (D709): il contratto con la mappa

def viaggio(db: Session, t: TerrenoCaccia, da_id: int | None, rientro_id: int | None) -> dict[str, int | None]:
    """**Quanto ci vuole ad andare a caccia e a tornare** (D709): {andata_s, ritorno_s}, dalle distanze fra i luoghi (D510).
    `da_id` = il luogo in cui il PG è quando parte, `rientro_id` = quello in cui vuole essere quando ha finito.

    **Contratto: per ora nessuno la chiama.** Dove si trova un PG il programma non lo sa: lo dirà la mappa, e allora
    `recupero.vivi_blocco` toglierà dal blocco l'andata prima della prima preda e il ritorno alla fine. Un terreno non ha
    distanze sue: valgono quelle dei luoghi nella sua casella, la più breve. 0 se il luogo è lì; None se non si sa, e
    allora il viaggio non costa niente."""
    qui = [p.id for p in _nella_casella(db, t)]

    def secondi(luogo: int | None, *, andata: bool) -> int | None:
        if luogo in qui:
            return 0
        if luogo is None:
            return None
        ore = (viaggi.ore_minime(db, *((luogo, x) if andata else (x, luogo))) for x in qui)
        return min((round(h * 3600) for h in ore if h is not None), default=None)
    return {"andata_s": secondi(da_id, andata=True), "ritorno_s": secondi(rientro_id, andata=False)}


# ---------------------------------------------------------------- le prede vinte (D706)

def _vinte(db: Session, pg: Character, s: TerrenoSpecie) -> TerrenoVinte | None:
    return db.get(TerrenoVinte, (pg.id, s.terreno_id, s.creatura_id))


def probabilita_migliore(db: Session, pg: Character, s: TerrenoSpecie) -> float:
    """La probabilità, in %, che la prossima preda sia di una rarità in più."""
    r = _vinte(db, pg, s)
    return min(100.0, (r.quante if r is not None else 0) * regole.valore(db, "caccia_migliore_per_vinta"))


def segna_vinta(db: Session, pg: Character, s: TerrenoSpecie) -> None:
    r = _vinte(db, pg, s)
    if r is None:
        r = TerrenoVinte(pg_id=pg.id, terreno_id=s.terreno_id, creatura_id=s.creatura_id, quante=0)
        db.add(r)
    r.quante += 1
    db.flush()  # in un branco se ne vincono più d'una insieme


def azzera(db: Session, pg: Character, s: TerrenoSpecie) -> None:
    r = _vinte(db, pg, s)
    if r is not None:
        r.quante = 0
