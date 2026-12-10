"""**I tipi di legame della mappa** (D519, revisione 0129): voci del catalogo (`tipo_legame`), come il tipo di relazione
fra regni. Il nome è l'etichetta della freccia («Mentore di»), il tono ne dà il colore (`TONI`, vocabolario chiuso del
motore: una fonte sola, il CHECK di `models.TipoLegame`), l'ordine è il posto nell'elenco.

- Un tipo **nascosto** è una voce archiviata: non si sceglie per i legami nuovi, quelli che ci sono lo tengono.
- Nessun tipo è speciale (D112): tutti si rinominano, si nascondono e si uniscono a un altro. Le voci non si
  cancellano (app/catalogo.py): **unire** sposta legami e segreti su un altro tipo e archivia quello di prima.
- Almeno un tipo resta disponibile.
- I tipi di partenza sono il seme della revisione 0129 (`assicura_seed`).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalogo
from .models import _TONI_LEGAME, TipoLegame, Voce

TIPO = "tipo_legame"
TONI = _TONI_LEGAME
# Come il Master legge ogni tono nella finestra della mappa (il frontend le riceve, non le ricopia)
NOMI_TONO = {"positivo": "Positivo", "neutro": "Neutro", "teso": "Teso", "negativo": "Ostile"}
NOME_MAX = 30
TIPI_MAX = 40


class TipoNonValido(ValueError):
    pass


class TipoNonTrovato(LookupError):
    pass


def _revisione_0129():
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0129_tipi_di_legame.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0129_da_app", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> list[int]:
    """I tipi di partenza che mancano (seed di un DB nuovo, dopo il catalogo del seme che di solito li ha già)."""
    return _revisione_0129().semina(db.connection())


def tipi(db: Session) -> dict[int, dict]:
    """Tutti i tipi in ordine, archiviati compresi: {id: {id, nome, tono, archiviata, ordine}}."""
    righe = db.scalars(select(TipoLegame).join(Voce, Voce.id == TipoLegame.voce_id)
                       .order_by(TipoLegame.ordine, TipoLegame.voce_id))
    return {t.voce_id: {"id": t.voce_id, "nome": t.voce.nome, "tono": t.tono,
                        "archiviata": t.voce.stato == "archiviata", "ordine": t.ordine} for t in righe}


def toni_api() -> list[dict]:
    """I toni fra cui scegliere, con il nome da mostrare: [{tono, nome}]."""
    return [{"tono": t, "nome": NOMI_TONO.get(t, t)} for t in TONI]


def per_api(t: dict[int, dict]) -> list[dict]:
    return [{"id": x["id"], "nome": x["nome"], "tono": x["tono"], "archiviata": x["archiviata"]} for x in t.values()]


def ok(t: dict[int, dict], tid: int, gia: int | None = None) -> int:
    """Un tipo per un legame o un segreto: deve esistere e non essere archiviato (salvo che fosse già quello)."""
    if tid not in t or (t[tid]["archiviata"] and tid != gia):
        raise TipoNonValido("Tipo di legame sconosciuto o nascosto dal Master.")
    return tid


def _riga(db: Session, tid: int) -> TipoLegame:
    r = db.get(TipoLegame, tid)
    if r is None:
        raise TipoNonTrovato("Tipo di legame non trovato.")
    return r


def _nome(nome: str) -> str:
    nome = " ".join(str(nome or "").split())
    if not nome:
        raise TipoNonValido("Dai un nome al tipo di legame.")
    if len(nome) > NOME_MAX:
        raise TipoNonValido(f"Nome troppo lungo: al più {NOME_MAX} caratteri.")
    return nome


def _tono(tono: str) -> str:
    if tono not in TONI:
        raise TipoNonValido(f"Il tono è uno fra: {', '.join(TONI)}.")
    return tono


def _attivi(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(TipoLegame).join(Voce, Voce.id == TipoLegame.voce_id)
                     .where(Voce.stato != "archiviata")) or 0


def crea(db: Session, nome: str, tono: str = "neutro", creata_da: int | None = None) -> TipoLegame:
    """Un tipo nuovo, in coda all'elenco."""
    nome, tono = _nome(nome), _tono(tono)
    if (db.scalar(select(func.count()).select_from(TipoLegame)) or 0) >= TIPI_MAX:
        raise TipoNonValido(f"Al più {TIPI_MAX} tipi: unisci quelli che non usi.")
    try:
        v = catalogo.crea(db, TIPO, nome, creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida:
        raise TipoNonValido(f"C'è già un tipo «{nome}».") from None
    ultimo = db.scalar(select(func.max(TipoLegame.ordine)))
    r = TipoLegame(voce_id=v.id, tono=tono, ordine=0 if ultimo is None else ultimo + 1)
    db.add(r)
    db.flush()
    return r


def modifica(db: Session, tid: int, *, nome: str | None = None, tono: str | None = None,
             archiviata: bool | None = None, sposta: int | None = None) -> TipoLegame:
    """Rinomina, cambia il tono, nasconde o riattiva, sposta su (-1) o giù (+1) nell'elenco."""
    r = _riga(db, tid)
    if nome is not None:
        try:
            catalogo.rinomina(db, r.voce, _nome(nome))
        except catalogo.VoceNonValida:
            raise TipoNonValido(f"C'è già un tipo «{_nome(nome)}».") from None
    if tono is not None:
        r.tono = _tono(tono)
    if archiviata is not None and archiviata != (r.voce.stato == "archiviata"):
        if archiviata:
            if _attivi(db) <= 1:
                raise TipoNonValido("Almeno un tipo di legame deve restare disponibile.")
            catalogo.archivia(db, r.voce)
        else:
            catalogo.riattiva(db, r.voce)
    if sposta is not None:
        ordine = list(tipi(db))
        i = ordine.index(tid)
        j = i + sposta
        if 0 <= j < len(ordine):
            ordine[i], ordine[j] = ordine[j], ordine[i]
            for k, x in enumerate(ordine):
                db.get(TipoLegame, x).ordine = k
    db.flush()
    return r


def unisci(db: Session, tid: int, in_tid: int) -> TipoLegame:
    """Controlla l'unione di `tid` in `in_tid` e archivia `tid`. Spostare i legami e i segreti tocca a chi chiama
    (routers/legami_gestione.py), che conosce i doppioni della mappa."""
    r = _riga(db, tid)
    if in_tid == tid:
        raise TipoNonValido("Scegli un altro tipo in cui spostare i legami.")
    dest = _riga(db, in_tid)
    if dest.voce.stato == "archiviata":
        raise TipoNonValido("Il tipo in cui spostare i legami è nascosto: riattivalo prima.")
    if r.voce.stato != "archiviata":
        catalogo.archivia(db, r.voce)
    return r
