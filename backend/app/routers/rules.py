from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session

from .. import classi, fonti_mondo, razze, regole, risorse, rules, statistiche, vocabolari
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user
from ..models import Character, User
from ..db import get_db
from ..schemas import PreviewIn

router = APIRouter(prefix="/api/rules", tags=["rules"])


@router.get("", responses=RISP.forma(RISP.RulesConfig))
def get_rules():
    # D524: i vocabolari chiusi del motore con i loro nomi, una fonte sola (app/vocabolari.py)
    return {**rules.rules_config(), "vocabolari": vocabolari.per_client()}


@router.post("/preview", responses=RISP.forma(RISP.PreviewResponse))  # calcolo non banale: solo utenti autenticati
def preview(data: PreviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if data.classe_id is not None:
        return _alla_nascita(db, data, user)
    if data.pg_id is not None:
        return _sulla_scheda(db, data, user)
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
        razze.alla_nascita(db, c, applicata_da=user.id)  # D538
        classi.dai(db, c, classe.voce_id, livello=1, applicata_da=user.id)
        classi.indossa_la_dotazione(db, c, classe.voce_id)
        fonti_mondo.alla_nascita(db, c, applicata_da=user.id)  # D527
        ri = rules_input(c)
        ri["magia"] = data.magia or ri.get("magia") or {}
        return {"totals": rules.totals(ri["stats"]), "derived": rules.derived(ri)}
    finally:
        sp.rollback()
        db.expunge_all()


def _sulla_scheda(db: Session, data: PreviewIn, user: User) -> dict:
    """**D504: l'anteprima del level up è la scheda intera del PG.** Si leggono i numeri del PG come la scheda (gli
    oggetti, gli status, i titoli, tutto ciò che lo modifica) e si cambiano solo i punti investiti che arrivano, per
    codice; il resto delle righe mandate non conta. Prima l'anteprima leggeva solo le righe del client e perdeva i
    bonus degli oggetti (l'Evasione dall'11% all'1,2% senza il Cuoio Morbido)."""
    from ..serialize import rules_input  # import locale: serialize usa i router dei personaggi
    c = pg_visibile(db, user, data.pg_id)
    investiti = {r.code: r.investiti for r in data.stats}
    ri = rules_input(c)
    for r in ri["stats"]:
        if r.get("code") in investiti:
            r["investiti"] = investiti[r["code"]]
    return {"totals": rules.totals(ri["stats"]), "derived": rules.derived(ri)}
