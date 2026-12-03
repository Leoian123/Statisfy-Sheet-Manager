"""Le maledizioni (D340–D343, revisione 0073; docs/migrazione/REGOLE/maledizioni.md).

Una maledizione è uno **status** del ramo «Maledizione», che nasce dal Maleficium (il dominio senza dio, D340): niente
liste scritte sulla scheda. Il ramo lo dice il flag `maledizione`, che la radice porta e ogni derivato eredita (D119:
un pezzo, mai un nome nel codice); dalla radice ogni maledizione eredita anche `persiste_alla_morte` e
`non_dissolvibile`, nessuna durata suggerita e nessun `rimosso_dal_riposo` (D342). Si dà e si toglie come ogni status
(app/status_istanze.py): il Master a mano, un'abilità (`status_rimuovi` che nomina il ramo, oppure una maledizione
sola, D361: lo stesso pezzo, che toglie lo status indicato e i suoi derivati), una missione che toglie
(`missione_ricompensa.toglie`). Vale per ogni portatore: PG, PNG, esemplare (D362).

Questo modulo non scrive le istanze: legge quelle del ramo per la scheda (`di`) e semina il ramo su un DB nuovo
(`assicura_seed`, con la stessa funzione della revisione 0073).
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

from sqlalchemy.orm import Session

from . import concessioni, memo
from . import status as ST
from . import status_istanze as SI

FLAG = "maledizione"


def _revisione_0073():
    """La revisione 0073, che porta il seme (il Maleficium e «Maledizione») e la descrizione di D343: un dato solo per
    i DB nuovi e quelli migrati (come la 0071 per le scale della reputazione)."""
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0073_maledizioni.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0073", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> dict:
    """Il Maleficium e lo status «Maledizione» (D340–D342) su un DB che non li ha: quelli della revisione 0073.
    Ritorna {maleficium, maledizione} (gli id)."""
    db.flush()
    ids = _revisione_0073().semina(db.connection())
    memo.dimentica(db)
    return ids


def radice(db: Session) -> int | None:
    """Lo status radice del ramo: il primo senza genitore che porta il flag `maledizione`."""
    return next((d["id"] for d in ST.definizioni(db) if d["parent_id"] is None and FLAG in d["flags_propri"]), None)


def ramo(db: Session) -> set[int]:
    """Gli status che sono maledizioni: quelli con il flag `maledizione`, proprio o ereditato."""
    return {d["id"] for d in ST.definizioni(db) if FLAG in d["flags"]}


def di(db: Session, p, *, nascosti: bool = False) -> list[dict]:
    """Le maledizioni che il portatore ha addosso, come le mostra la tab Maledizioni: le righe di
    `status_istanze.di` (stessa forma, stessi permessi: senza `nascosti` quelle nascoste al giocatore non ci sono,
    D53) degli status del ramo, più `effetti` (ciò che fa ai numeri: le righe di modificatore, sue ed ereditate, da
    leggere) e `concede` (ciò che concede, suo ed ereditato, da leggere)."""
    righe = [r for r in SI.di(db, p, nascosti=nascosti) if r["status_id"] in ramo(db)] if p.id is not None else []
    if not righe:
        return []
    defs = {d["id"]: d for d in ST.definizioni(db)}
    catene = {r["status_id"]: defs[r["status_id"]]["catena"] for r in righe}
    conc = concessioni.di_fonti(db, {i for c in catene.values() for i in c})
    out = []
    for r in righe:
        d = defs[r["status_id"]]
        effetti = [m["testo"] for m in [*(d.get("modificatori_ereditati") or []), *(d.get("modificatori") or [])]]
        concede = [x["testo"] for i in reversed(catene[r["status_id"]]) for x in conc.get(i, [])]
        out.append({**r, "effetti": effetti, "concede": concede})
    return out


def semina_esempio(db: Session, righe: list[tuple]) -> None:
    """I dati di esempio (app/seed.py): ogni maledizione scritta nell'esempio ({name, desc, bonus, malus}) diventa uno
    status derivato da «Maledizione» (la descrizione di D343) e un'istanza addosso al PG, come la revisione 0073 fa
    sui dati veri."""
    rid = assicura_seed(db)["maledizione"]
    descrizione = _revisione_0073().descrizione
    for pg, scritte in righe:
        for m in scritte:
            sid = ST.id_di(db, m["name"])
            if sid is None:
                sid = ST.crea(db, m["name"], descrizione=descrizione(m), parent_id=rid).voce_id
            SI.applica(db, pg, sid, veicolo="mano")
    db.flush()
    memo.dimentica(db)
