"""**La maestria in una promessa, e ciò che si dà ai propri oggetti** (D696, D698).

Sapere fare una promessa è una skill come le altre: `pezzo.maestria_id` la indica, il personaggio ne ha la sua istanza, il
Master ne alza il grado (D66) e al grado X si apre la richiesta di specializzazione (D139). Il grado divide il tempo e la fatica
di quel pezzo (app/lavoro.py). La skill nasce la prima volta che qualcuno riesce nel pezzo.

**Il dono** (`abilita.dona_id`) è l'abilità che una passiva dà agli oggetti di chi la possiede. Quando vale lo dice la
condizione d'uso della passiva (D112): vuota = in ogni opera; altrimenti solo nei pezzi fatti con quell'abilità, che può essere
una maestria o un mestiere. Chi chiude il ciclo di una maestria riceve una passiva così, la sua **firma** (`pg_abilita._firma`).
Un dono che non arriva sempre è un influsso, e non passa di qui (app/influssi.py, D723).
Nessuna funzione fa `commit`.
"""
from __future__ import annotations

from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB, status
from .models import Abilita, Pezzo, PgAbilita, Voce
from .portatore import Portatore


def _nome(pezzo: str) -> str:
    return f"Maestria: {pezzo}"


def assicura(db: Session, pezzo_id: int) -> int:
    """La skill della maestria in quel pezzo, che nasce se non c'è: nella categoria del suo mestiere."""
    r = db.get(Pezzo, pezzo_id)
    if r.maestria_id is None:
        a = AB.crea(db, "skill", AB.nome_libero(db, "skill", _nome(r.voce.nome)),
                    descrizione=f"Quanto si è pratici della promessa «{r.voce.nome}»: più il grado è alto, meno tempo e "
                                "fatica costa.", categoria_id=db.get(Abilita, r.abilita_id).categoria_id)
        r.maestria_id = a.voce_id
        db.flush()
    return r.maestria_id


def segue_il_nome(db: Session, r: Pezzo, prima: str) -> None:
    """Il pezzo ha cambiato nome: la maestria lo segue, se nessuno le ha dato un nome suo."""
    a = db.get(Abilita, r.maestria_id) if r.maestria_id is not None else None
    if a is not None and r.voce.nome != prima and a.voce.nome == _nome(prima)[:110]:
        AB.modifica(db, a.voce_id, nome=AB.nome_libero(db, "skill", _nome(r.voce.nome)))


def doni(db: Session, p: Portatore, usate: Iterable[int]) -> list[tuple[int, str]]:
    """[(abilità, nome)] che `p` dà a un oggetto in cui ha usato quelle abilità, loro madri comprese (D64)."""
    righe = db.execute(select(Abilita.dona_id, Abilita.vale_usando_id)
                       .join(PgAbilita, PgAbilita.abilita_id == Abilita.voce_id)
                       .where(PgAbilita.portatore_id == p.portatore_id, Abilita.dona_id.is_not(None),
                              *(getattr(Abilita, k).is_(None) for k in AB.INFLUSSO))  # D723: quelli si tirano
                       .order_by(PgAbilita.id)).all()
    if not righe:
        return []
    madri = AB.genitori(db)
    attive = {x for a in usate for x in (a, *status.catena_di(madri, a))}
    ids = dict.fromkeys(d for d, se in righe if se is None or se in attive)
    nomi = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(ids), Voce.stato != "archiviata")).all())
    return [(i, nomi[i]) for i in ids if i in nomi]
