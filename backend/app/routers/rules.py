from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from .. import classi, regole, risorse, rules, statistiche
from ..auth import current_user
from ..models import Character, User
from ..db import get_db
from ..schemas import PreviewIn

router = APIRouter(prefix="/api/rules", tags=["rules"])


@router.get("")
def get_rules():
    return rules.rules_config()


@router.post("/preview")  # calcolo non banale: solo utenti autenticati
def preview(data: PreviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if data.classe_id is not None:
        return _alla_nascita(db, data, user)
    # Le righe arrivano dal client con il solo codice: id e flag (Fortuna, Fede) si prendono dal catalogo
    # D398: `magia` = {nucleo}, il grado del nucleo magico come la scheda lo mostra; i numeri del divisore sono regole
    c = {"stats": statistiche.annota(db, [r.model_dump() for r in data.stats]), "magia": data.magia or {},
         "regole_magia": regole.magia(db)}
    c["risorse"] = risorse.per_scheda(db, c["stats"])  # le risorse che una scheda così possiede (massimi dai dati)
    c = rules.con_titoli_scritti(c)  # la colonna «Titoli» letta dalla scheda (passo 9, D21): un bonus fisso
    return {"totals": rules.totals(c["stats"]), "derived": rules.derived(c)}


def _alla_nascita(db: Session, data: PreviewIn, user: User) -> dict:
    """**D486: l'anteprima della creazione è il PG che nascerebbe.** Dentro una transazione annullata si crea il
    personaggio come la creazione (le statistiche scritte, la classe data al livello 1, la dotazione indossata, D485)
    e se ne leggono i numeri; poi si annulla tutto. Così l'anteprima non ripete le regole della nascita: le usa."""
    from ..serialize import rules_input  # import locale: serialize usa i router dei personaggi
    classe = classi.di_creazione(db, data.classe_id)
    if classe is None:
        raise HTTPException(422, "Classe inesistente.")
    sp = db.begin_nested()
    try:
        c = Character(owner_id=user.id, name="Anteprima", name_key=f"anteprima {user.id}", level=1, exp_pct=0,
                      pvp="Bianco", combat={"position": "Mischia", "turn": 1, "log": []}, death=None)
        db.add(c)
        statistiche.salva(db, c, [r.model_dump() for r in data.stats])
        db.flush()
        classi.dai(db, c, classe.voce_id, livello=1, applicata_da=user.id)
        classi.indossa_la_dotazione(db, c, classe.voce_id)
        ri = rules_input(c)
        ri["magia"] = data.magia or ri.get("magia") or {}
        return {"totals": rules.totals(ri["stats"]), "derived": rules.derived(ri)}
    finally:
        sp.rollback()
        db.expunge_all()
