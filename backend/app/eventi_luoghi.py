"""**Un evento, mentre dura, concede anche ai luoghi** (D641, D641-T; risponde a D607 «ciò che il Master dichiara è un
fatto del mondo» e chiude la domanda 17).

Un evento che dura (app/eventi.py, D385) concede status e abilità ai portatori. Qui concede **ai luoghi** le due cose
che un luogo ha già:

- **una riga «cerca» o «produce»** (`InnescoMercato`), come quelle di un regno (D299): un oggetto o una categoria, con
  la sua percentuale (vuota = la regola del verso). Il prezzo la legge nel passo del valore (app/prezzi.py);
- **un modificatore di una misura** (`InnescoMisura`), come quelli di una forma di governo (D290): somma o aumenta in
  percentuale una misura che il luogo ha. Lo leggono il livello dei prezzi (app/prezzi.py, D618) e la taglia del
  mercato (app/mercato.py, D630).

**A quali luoghi** lo dice chi possiede l'evento (`tocca`), come per i portatori (D385): del mondo tutti; di
un'organizzazione quelli del suo regno; **di un luogo** quel luogo e ciò che contiene. L'evento di un PG non concede
ai luoghi.

**Nessuna riga si scrive quando l'orologio si muove**: se un evento dura si calcola dall'ora (`inneschi.dura_a`), nei due
versi. `ora` vuota = l'ora del mondo, l'orologio su cui i mercati si sommano (D566).

Questo modulo è **il solo punto** che legge e scrive le due tabelle. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import adesso, calcolo, catalogo, memo, regole
from . import inneschi as IN
from .models import (_TIPI_MODIFICATORE_MISURA, _VERSI_MERCATO, CategoriaOggetto, Innesco, InnescoMercato,
                     InnescoMisura, Oggetto, Possedimento, Voce)
from .valute import frazione

AZIONE = "evento"
VERSI: tuple[str, ...] = _VERSI_MERCATO
PRODUCE, CERCA = VERSI
TIPI: tuple[str, ...] = _TIPI_MODIFICATORE_MISURA
# la regola di ogni verso e il suo segno: «produce» è uno sconto, «cerca» un rincaro (le regole non sono negative)
REGOLA_DEL_VERSO = {PRODUCE: ("prezzo_produce", -1), CERCA: ("prezzo_cerca", 1)}
MAX_RIGHE = 50
PERCENTUALE_MAX = 1000
VALORE_MAX = 1_000_000_000
# oltre questi cambi dentro un solo intervallo di tempo non si taglia più: vale il giro di adesso (D630)
CONFINI_MAX = 2000


def _ora(db: Session, ora: int | None) -> int:
    return adesso.ora_di_gioco(db) if ora is None else int(ora)


# ---------------------------------------------------------------- quali eventi, quali luoghi

def _eventi(db: Session, tabella) -> list[Innesco]:
    """Gli eventi che hanno almeno una riga in quella tabella. Quasi sempre nessuno. Letti una volta per sessione
    finché nessuno scrive (app/memo.py)."""
    def leggi() -> list[Innesco]:
        ids = set(_righe(db, tabella))
        if not ids:
            return []
        return list(db.scalars(select(Innesco).where(Innesco.id.in_(ids), Innesco.azione == AZIONE)
                               .order_by(Innesco.id)))
    return list(memo.di_sessione(db, ("eventi_luoghi", tabella.__tablename__), leggi, copia=False))


def _righe(db: Session, tabella) -> dict[int, list]:
    """Le righe di quella tabella, {evento: [le sue, in ordine]}: una lettura sola per sessione finché nessuno scrive,
    invece di una per evento. Chi chiama non modifica gli elenchi."""
    def leggi() -> dict[int, list]:
        out: dict[int, list] = {}
        for r in db.scalars(select(tabella).order_by(tabella.id)):
            out.setdefault(r.innesco_id, []).append(r)
        return out
    return memo.di_sessione(db, ("eventi_luoghi_righe", tabella.__tablename__), leggi, copia=False)


def _sopra(db: Session, luogo: Possedimento) -> list[Possedimento]:
    """Il luogo e i suoi contenitori, dal più vicino."""
    out, visti, c = [], set(), luogo
    while c is not None and c.id not in visti:
        out.append(c)
        visti.add(c.id)
        c = db.get(Possedimento, c.contenitore_id) if c.contenitore_id else None
    return out


def tocca(db: Session, i: Innesco, luogo: Possedimento | None) -> bool:
    """**L'evento vale per quel luogo?** Di un luogo: per lui e per ciò che contiene. Di un'organizzazione: per i luoghi
    del suo regno (quello che li tiene, o che tiene il primo dei loro contenitori che ne ha uno). Del mondo: per tutti.
    Di un PG o di un vassallaggio: per nessuno."""
    if luogo is None:
        return False
    if i.possedimento_id is not None:
        return any(c.id == i.possedimento_id for c in _sopra(db, luogo))
    if i.regno_id is not None:
        return next((c.regno_id for c in _sopra(db, luogo) if c.regno_id is not None), None) == i.regno_id
    return i.pg_id is None and i.vassallaggio_id is None


def _dove(db: Session, i: Innesco) -> str:
    """Dove vale l'evento, per le righe del prezzo: «Lumengarde», «Valeria», «ovunque si»."""
    pt, pid = IN.proprietario(i)
    return "ovunque si" if pt == IN.MONDO else IN.nome_entita(db, pt, pid)


def _nome(i: Innesco) -> str:
    return i.testo or "Un evento"


# ---------------------------------------------------------------- «cerca» e «produce»

def righe_mercato(db: Session, luogo: Possedimento | None, o: Oggetto, categorie: set[int],
                  ora: int | None = None) -> list[dict]:
    """**Ciò che gli eventi fanno cercare o produrre in quel luogo, adesso**: i modificatori del calcolo del valore
    (app/prezzi.py), uno per evento e per verso: dell'oggetto se l'evento lo nomina, altrimenti di una sua categoria
    (`categorie`: le sue e quelle sopra). La percentuale è quella della riga, o la regola del verso."""
    if luogo is None:
        return []
    eventi = _eventi(db, InnescoMercato)
    if not eventi:
        return []
    ora = _ora(db, ora)
    out = []
    for i in eventi:
        if not IN.dura_a(i, ora) or not tocca(db, i, luogo):
            continue
        righe = _righe(db, InnescoMercato).get(i.id, [])
        for verso in VERSI:
            mie = [r for r in righe if r.verso == verso]
            m = next((r for r in mie if r.oggetto_id == o.voce_id), None) \
                or next((r for r in mie if r.categoria_id in categorie), None)
            if m is None:
                continue
            regola, segno = REGOLA_DEL_VERSO[verso]
            quanto = m.percentuale if m.percentuale is not None else regole.valore(db, regola)
            che = o.voce.nome if m.oggetto_id is not None else catalogo.nome(db, m.categoria_id)
            out.append({"tipo": "aumenta", "effetto": calcolo.IN_CORSO, "valore": segno * float(quanto),
                        "origine": {"tipo": "evento", "id": i.id,
                                    "nome": f"{_nome(i)}: {_dove(db, i)} {verso} «{che}»"}})
    return out


# ---------------------------------------------------------------- le misure

def modificatori(db: Session, luogo: Possedimento | None, misure: set[int] | None = None,
                 ora: int | None = None) -> dict[int, list[tuple[Innesco, InnescoMisura]]]:
    """**Ciò che gli eventi fanno alle misure di quel luogo, a quell'ora**: {misura: [(l'evento, la riga)]}, per gli
    eventi che durano e toccano il luogo. `misure` = solo quelle."""
    if luogo is None:
        return {}
    eventi = _eventi(db, InnescoMisura)
    if not eventi:
        return {}
    ora = _ora(db, ora)
    out: dict[int, list[tuple[Innesco, InnescoMisura]]] = {}
    for i in eventi:
        if not IN.dura_a(i, ora) or not tocca(db, i, luogo):
            continue
        for r in _righe(db, InnescoMisura).get(i.id, []):
            if misure is None or r.misura_id in misure:
                out.setdefault(r.misura_id, []).append((i, r))
    return out


def modificata(valore: Fraction, righe: list[tuple[Innesco, InnescoMisura]]) -> Fraction:
    """Il valore di una misura con i suoi modificatori: prima le somme, poi le percentuali, che si sommano fra loro
    (D17; lo stesso conto del dominio, `regni._dominio`)."""
    somma = sum((frazione(r.valore) for _, r in righe if r.tipo == "somma"), Fraction(0))
    aumenta = sum((frazione(r.valore) for _, r in righe if r.tipo == "aumenta"), Fraction(0))
    return (valore + somma) * (100 + aumenta) / 100


def misure_modificate(db: Session, luogo: Possedimento, valori: dict[int, Fraction],
                      ora: int | None = None) -> dict[int, Fraction]:
    """Le misure che il luogo ha (`valori`), come valgono a quell'ora con gli eventi. Una misura che il luogo non ha
    resta assente (D6): un evento non la fa nascere."""
    mods = modificatori(db, luogo, set(valori), ora) if valori else {}
    return {mid: modificata(v, mods[mid]) if mid in mods else v for mid, v in valori.items()}


def confini(db: Session, luogo: Possedimento, misure: set[int], da_ora: int, a_ora: int) -> list[int] | None:
    """**Le ore, dentro l'intervallo, in cui un evento che cambia quelle misure del luogo comincia o finisce**, in
    ordine. Vuota = dentro l'intervallo non cambia nulla. `None` = troppi cambi per contarli (`CONFINI_MAX`)."""
    if not misure or a_ora <= da_ora:
        return []
    eventi = [i for i in _eventi(db, InnescoMisura) if (i.durata_s or 0) > 0 and tocca(db, i, luogo)]
    if not eventi:
        return []
    out: set[int] = set()
    for i in eventi:
        if not db.scalar(select(InnescoMisura.id).where(InnescoMisura.innesco_id == i.id,
                                                        InnescoMisura.misura_id.in_(misure)).limit(1)):
            continue
        p, d, ogni = int(i.prossima_ora), int(i.durata_s), int(i.ogni_s or 0)
        if not ogni:
            volte = [p]
        else:
            primo, ultimo = (da_ora - p - d) // ogni, (a_ora - p) // ogni
            if ultimo - primo > CONFINI_MAX:
                return None
            volte = [p + k * ogni for k in range(primo, ultimo + 1)]
        for inizio in volte:
            out.update(t for t in (inizio, inizio + d) if da_ora < t < a_ora)
        if len(out) > CONFINI_MAX:
            return None
    return sorted(out)


def cambia(db: Session, i: Innesco, misure: set[int]) -> bool:
    """L'evento cambia una di quelle misure? (Il mercato lo chiede per le misure che fanno la taglia.)"""
    if i.id is None or i.azione != AZIONE or not misure:
        return False
    return db.scalar(select(InnescoMisura.id).where(InnescoMisura.innesco_id == i.id,
                                                    InnescoMisura.misura_id.in_(misure)).limit(1)) is not None


# ---------------------------------------------------------------- scrivere e leggere

class MercatoIn(BaseModel):
    """Una riga «cerca» o «produce»: un oggetto oppure una categoria; `percentuale` vuota = la regola del verso."""
    model_config = ConfigDict(extra="forbid")
    verso: Literal[*VERSI]
    oggetto_id: int | None = None
    categoria_id: int | None = None
    percentuale: float | None = Field(None, gt=0, le=PERCENTUALE_MAX)


class MisuraIn(BaseModel):
    """Un modificatore di una misura: somma, o aumenta in percentuale."""
    model_config = ConfigDict(extra="forbid")
    misura_id: int
    tipo: Literal[*TIPI]
    valore: float = Field(ge=-VALORE_MAX, le=VALORE_MAX)


class LuoghiIn(BaseModel):
    """Ciò che un evento concede ai luoghi mentre dura (D641): i due elenchi interi; uno assente non si tocca."""
    model_config = ConfigDict(extra="forbid")
    mercato: list[MercatoIn] | None = Field(None, max_length=MAX_RIGHE)
    misure: list[MisuraIn] | None = Field(None, max_length=MAX_RIGHE)


def _evento(db: Session, iid) -> Innesco:
    i = IN.innesco(db, iid)
    if i.azione != AZIONE:
        raise IN.InnescoNonValido("Concede solo un evento.")
    if i.pg_id is not None:
        raise IN.InnescoNonValido("L'evento di un PG non concede ai luoghi: lo fa un evento del mondo, di "
                                  "un'organizzazione o di un luogo.")
    return i


def imposta(db: Session, iid, dati: LuoghiIn) -> Innesco:
    """**Ciò che l'evento concede ai luoghi mentre dura**: vale subito, se l'evento dura adesso. Chi lo chiama da
    fuori passa da `mercato.evento_ai_luoghi`, che rifà la pressione se cambia la taglia di un mercato."""
    i = _evento(db, iid)
    if dati.mercato is not None:
        nuove, viste = [], set()
        for r in dati.mercato:
            if (r.oggetto_id is None) == (r.categoria_id is None):
                raise IN.InnescoNonValido("Una riga dice un oggetto oppure una categoria.")
            if r.oggetto_id is not None and db.get(Oggetto, r.oggetto_id) is None:
                raise IN.InnescoNonValido(f"Oggetto non trovato: {r.oggetto_id}.")
            if r.categoria_id is not None and db.get(CategoriaOggetto, r.categoria_id) is None:
                raise IN.InnescoNonValido(f"Categoria non trovata: {r.categoria_id}.")
            k = (r.verso, r.oggetto_id, r.categoria_id)
            if k in viste:
                raise IN.InnescoNonValido(f"La stessa voce è scritta due volte in «{r.verso}».")
            viste.add(k)
            nuove.append(InnescoMercato(innesco_id=i.id, verso=r.verso, oggetto_id=r.oggetto_id,
                                        categoria_id=r.categoria_id, percentuale=r.percentuale))
        db.execute(delete(InnescoMercato).where(InnescoMercato.innesco_id == i.id))
        db.add_all(nuove)
    if dati.misure is not None:
        nuove, viste = [], set()
        for r in dati.misure:
            v = db.get(Voce, r.misura_id)
            if v is None or v.tipo != "misura":
                raise IN.InnescoNonValido(f"Misura non trovata: {r.misura_id}.")
            if (r.misura_id, r.tipo) in viste:
                raise IN.InnescoNonValido(f"«{v.nome}» ha già un modificatore «{r.tipo}».")
            viste.add((r.misura_id, r.tipo))
            nuove.append(InnescoMisura(innesco_id=i.id, misura_id=r.misura_id, tipo=r.tipo, valore=float(r.valore)))
        db.execute(delete(InnescoMisura).where(InnescoMisura.innesco_id == i.id))
        db.add_all(nuove)
    db.flush()
    return i


def api(db: Session, i: Innesco) -> dict:
    """{mercato: [{id, verso, oggetto {id, nome} | None, categoria {id, nome} | None, percentuale, vale}], misure:
    [{id, misura {id, nome}, tipo, valore}]}. `vale` = la percentuale che conta, con il segno (la sua o la regola)."""
    if i.id is None:
        return {"mercato": [], "misure": []}

    def breve(vid):
        return {"id": vid, "nome": catalogo.nome(db, vid) or ""} if vid is not None else None
    mercato = []
    for r in db.scalars(select(InnescoMercato).where(InnescoMercato.innesco_id == i.id).order_by(InnescoMercato.id)):
        regola, segno = REGOLA_DEL_VERSO[r.verso]
        quanto = r.percentuale if r.percentuale is not None else regole.valore(db, regola)
        mercato.append({"id": r.id, "verso": r.verso, "oggetto": breve(r.oggetto_id), "categoria": breve(r.categoria_id),
                        "percentuale": r.percentuale, "vale": segno * float(quanto)})
    misure = [{"id": r.id, "misura": breve(r.misura_id), "tipo": r.tipo, "valore": r.valore}
              for r in db.scalars(select(InnescoMisura).where(InnescoMisura.innesco_id == i.id).order_by(InnescoMisura.id))]
    return {"mercato": mercato, "misure": misure}


def nomi_nascosti(db: Session, testi: list[str], conosce) -> set[str]:
    """I nomi degli eventi che concedono ai luoghi, sono citati in quei testi e chi guarda non conosce (`conosce(i)`):
    le righe del prezzo li tacciono (D640)."""
    out = set()
    for i in {x.id: x for x in [*_eventi(db, InnescoMercato), *_eventi(db, InnescoMisura)]}.values():
        if i.testo and any(i.testo in t for t in testi) and not conosce(i):
            out.add(i.testo)
    return out


IN.aggiungi_extra(AZIONE, lambda db, i: {"ai_luoghi": api(db, i)})
