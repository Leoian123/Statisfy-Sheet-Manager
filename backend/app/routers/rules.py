from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from .. import classi, risorse, rules, statistiche
from ..auth import current_user
from ..db import get_db
from ..schemas import PreviewIn
from .characters import starting_inventory  # stessa logica della creazione del PG

router = APIRouter(prefix="/api/rules", tags=["rules"])


@router.get("")
def get_rules():
    return rules.rules_config()


@router.post("/preview", dependencies=[Depends(current_user)])  # calcolo non banale: solo utenti autenticati
def preview(data: PreviewIn, db: Session = Depends(get_db)):
    # Le righe arrivano dal client con il solo codice: id e flag (Fortuna, Fede) si prendono dal catalogo
    c = {"stats": statistiche.annota(db, [r.model_dump() for r in data.stats]), "item_bonus": data.item_bonus or {},
         "equip": data.equip or {}, "magia": data.magia or {}}
    c["risorse"] = risorse.per_scheda(db, c["stats"])  # le risorse che una scheda così possiede (massimi dai dati)
    c = rules.con_titoli_scritti(c)  # la colonna «Titoli» letta dalla scheda (passo 9, D21): un bonus fisso
    inventory = data.inventory
    if data.classe_id is not None:
        classe = classi.di_creazione(db, data.classe_id)  # per id, fra quelle che si scelgono alla creazione
        if classe is None:
            raise HTTPException(422, "Classe inesistente.")
        inventory = [*(inventory or []), *starting_inventory(classe.equip_iniziale, c["stats"], 1)]
    if inventory is not None:
        c = rules.apply_equipment({**c, "inventory": inventory})
    return {"totals": rules.totals(c["stats"]), "derived": rules.derived(c)}
