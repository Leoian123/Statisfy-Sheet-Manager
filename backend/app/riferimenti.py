"""**Un nome al posto di un id, solo alla soglia dell'API** (D426; scelte tecniche 5400–5419).

Le voci si indicano per id e si salvano per id, sempre. Per comodità di chi scrive a mano (un Master, un domani un
LLM che agisce solo scrivendo dati) la creazione unica delle voci (`POST /api/catalogo/voci`, routers/voci.py) accetta
al posto di un id **il nome o un altro nome** della voce: questo modulo lo traduce in id **prima** che la richiesta
arrivi al servizio che la scrive. Nessun nome arriva mai a una tabella.

- Quale tipo di voce indica un campo lo dice `CAMPI` (un vocabolario del programma, come i campi delle richieste).
- Un nome che indica una sola voce diventa il suo id. Nessuna voce: 422 con le voci simili. Più voci (lo stesso nome
  in due tipi, o in due sottotipi delle abilità): 422 che le elenca con il loro id, perché il Master scelga.
- Un intero resta com'è: è già un id, e lo controlla il servizio.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import catalogo
from .models import Voce, VoceAlias


class RiferimentoNonValido(ValueError):
    pass


# Il campo di una richiesta → i tipi di voce che può indicare. `None` = il tipo stesso della voce che si crea (il
# genitore di una classe è una classe, quello di uno status uno status).
_CONCEDIBILI = ("abilita", "status", "oggetto")  # ciò che una fonte concede (concessioni.per_editor)
CAMPI: dict[str, tuple[str, ...] | None] = {
    "oggetto_id": _CONCEDIBILI,
    "statistica_id": ("statistica",), "dono_statistica_id": ("statistica",),
    "risorsa_id": ("risorsa",), "risorsa_max_id": ("risorsa",),
    "abilita_id": ("abilita",), "deriva_da_id": ("abilita",), "vale_usando_id": ("abilita",),
    "variante_di_id": ("abilita",), "dona_id": ("abilita",), "maestria_id": ("abilita",),
    "status_id": ("status",), "aggiunge_status_id": ("status",),
    "sfera_id": ("sfera",), "sfere": ("sfera",),
    "dio_id": ("dio",),
    "categoria_id": ("categoria_skill",), "categorie": ("categoria_oggetto",),
    "genitore_id": ("dominio",), "dominio_genitore_id": ("dominio",),
    "parent_id": None, "genitori_ids": None, "diventa_id": ("status",),
}


# I campi che indicano una rarità (D464): per id, alla soglia anche per chiave o per nome
CAMPI_RARITA = ("rarita", "rarita_id")


def _testo(t: tuple[str, ...]) -> str:
    return ", ".join(t)


def _simili(db: Session, valore: str, tipi: tuple[str, ...]) -> list[Voce]:
    """Fino a cinque voci di quei tipi che somigliano al testo: per il testo intero, poi per le sue parole."""
    out: dict[int, Voce] = {}
    for t in [valore, *sorted((p for p in valore.split() if len(p) >= 4), key=len, reverse=True)]:
        for v in catalogo.cerca(db, t, limite=20):
            if v.tipo in tipi:
                out.setdefault(v.id, v)
    return list(out.values())[:5]


def risolvi(db: Session, valore: Any, tipi: tuple[str, ...], campo: str = "") -> Any:
    """L'id della voce che `valore` indica fra i `tipi`. Un intero (o un valore che non è un testo) passa com'è."""
    if not isinstance(valore, str):
        return valore
    n = catalogo.norm(valore)
    if not n:
        raise RiferimentoNonValido(f"{campo or 'Riferimento'}: un nome vuoto non indica nessuna voce.")
    alias = select(VoceAlias.voce_id).where(VoceAlias.testo_norm == n)
    trovate = list(db.scalars(select(Voce).where(Voce.tipo.in_(tipi), or_(Voce.nome_norm == n, Voce.id.in_(alias)))
                              .order_by(Voce.id)))
    attive = [v for v in trovate if v.stato != "archiviata"] or trovate
    if len(attive) == 1:
        return attive[0].id
    dove = f"{campo}: " if campo else ""
    if not attive:
        simili = _simili(db, valore, tipi)
        altro = (" Forse: " + "; ".join(f"«{v.nome}» (id {v.id})" for v in simili) + ".") if simili else ""
        raise RiferimentoNonValido(f"{dove}«{valore}» non è nel catalogo ({_testo(tipi)}).{altro}")
    elenco = "; ".join(f"«{v.nome}» ({v.tipo}{'/' + v.sottotipo if v.sottotipo else ''}, id {v.id})" for v in attive)
    raise RiferimentoNonValido(f"{dove}«{valore}» indica più voci: {elenco}. Indica l'id.")


def risolvi_corpo(db: Session, corpo: Any, tipo_proprio: str) -> Any:
    """Una copia del corpo di una richiesta con ogni nome dei campi di `CAMPI` tradotto in id, a ogni profondità
    (le concessioni, i requisiti, i modificatori di un bonus, l'uso di un oggetto). `tipo_proprio` = il tipo di voce
    che si crea (per `parent_id`)."""
    if isinstance(corpo, list):
        return [risolvi_corpo(db, x, tipo_proprio) for x in corpo]
    if not isinstance(corpo, dict):
        return corpo
    out: dict = {}
    for k, v in corpo.items():
        if k == "mech":  # la meccanica ha il suo traduttore dei nomi (abilita.mech_da_nomi)
            out[k] = v
        elif k in CAMPI_RARITA and tipo_proprio != "rarita":  # D464: la rarità per id
            out[k] = rarita(db, v, k)
        elif k in CAMPI:
            tipi = CAMPI[k] or (tipo_proprio,)
            out[k] = [risolvi(db, x, tipi, k) for x in v] if isinstance(v, list) else risolvi(db, v, tipi, k)
        else:
            out[k] = risolvi_corpo(db, v, tipo_proprio)
    return out


def rarita(db: Session, valore: Any, campo: str = "rarita") -> int | None:
    """**L'id di una rarità** (D3, D464): le colonne `rarita_id` la indicano per id. Alla soglia vale anche la chiave
    («non_comune») o il nome («Non comune», senza maiuscole né accenti), come per le voci (D426). Vuoto = None. Una
    rarità che non c'è è un errore che elenca la scala."""
    from .models import Rarita  # import locale: come gli altri riferimenti, solo dentro la funzione
    if valore is None or (isinstance(valore, str) and not valore.strip()):
        return None
    if isinstance(valore, bool):
        raise RiferimentoNonValido(f"{campo}: una rarità è un id, una chiave o un nome.")
    scala = list(db.scalars(select(Rarita).order_by(Rarita.ordine, Rarita.id)))
    if isinstance(valore, int):
        trovate = [r for r in scala if r.id == valore]
    elif isinstance(valore, str):
        n = catalogo.norm(valore)
        trovate = [r for r in scala if r.chiave == valore.strip()] or \
            [r for r in scala if n in (catalogo.norm(r.nome), catalogo.norm(r.chiave.replace("_", " ")))]
    else:
        raise RiferimentoNonValido(f"{campo}: una rarità è un id, una chiave o un nome.")
    if len(trovate) == 1:
        return trovate[0].id
    elenco = ", ".join(f"{r.nome} ({r.chiave}, id {r.id})" for r in scala)
    raise RiferimentoNonValido(f"{campo}: «{valore}» non è una rarità. Valgono: {elenco}.")


def slot(db: Session, valore: Any) -> int:
    """**L'id di uno slot** (D163, D534): alla soglia vale anche la chiave («manoPrincipale») o il nome («Mano
    principale»). Uno slot che non c'è è un errore che elenca quelli del catalogo."""
    from .models import Slot  # import locale: come gli altri riferimenti, solo dentro la funzione
    tutti = list(db.scalars(select(Slot).order_by(Slot.ordine, Slot.voce_id)))
    if isinstance(valore, int) and not isinstance(valore, bool):
        trovati = [s for s in tutti if s.voce_id == valore]
    else:
        testo = str(valore).strip()
        trovati = [s for s in tutti if s.chiave == testo] or [s for s in tutti if s.voce.nome_norm == catalogo.norm(testo)]
    if len(trovati) == 1:
        return trovati[0].voce_id
    raise RiferimentoNonValido(f"Slot sconosciuto: {valore}. Valgono: {', '.join(s.chiave for s in tutti)}.")
