from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from .. import regole, risorse, rules, statistiche
from ..auth import current_user
from ..db import get_db
from ..schemas import PreviewIn

router = APIRouter(prefix="/api/rules", tags=["rules"])


@router.get("")
def get_rules():
    return rules.rules_config()


@router.post("/preview", dependencies=[Depends(current_user)])  # calcolo non banale: solo utenti autenticati
def preview(data: PreviewIn, db: Session = Depends(get_db)):
    # Le righe arrivano dal client con il solo codice: id e flag (Fortuna, Fede) si prendono dal catalogo
    # D398: `magia` = {nucleo}, il grado del nucleo magico come la scheda lo mostra; i numeri del divisore sono regole
    c = {"stats": statistiche.annota(db, [r.model_dump() for r in data.stats]), "magia": data.magia or {},
         "regole_magia": regole.magia(db)}
    c["risorse"] = risorse.per_scheda(db, c["stats"])  # le risorse che una scheda così possiede (massimi dai dati)
    c = rules.con_titoli_scritti(c)  # la colonna «Titoli» letta dalla scheda (passo 9, D21): un bonus fisso
    return {"totals": rules.totals(c["stats"]), "derived": rules.derived(c)}
