"""Le schede dei PNG nel database (tabella `npcs`): nome, livello, ruolo e luogo nelle colonne, il resto in `scheda`
(D534: chi la legge passa da `serialize.scheda_di`, che li rimette).
Un solo posto per salvarle, usato dalla pagina Mondo → PNG e dal wizard PNG della Forgia."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from .. import memo, razze
from .. import portatore as PT
from ..models import Campaign, Npc, Possedimento


def partita(db: Session) -> str:
    """La partita della campagna (il suo id come testo, "1" senza campagna): la chiave dello stato di un PNG nella sua
    scheda (`scheda.stato[partita]`). Letta una volta per sessione (app/memo.py): l'id della campagna non cambia."""
    def calcola() -> str:
        c = db.scalar(select(Campaign).order_by(Campaign.id))
        return str(c.id) if c else "1"
    return memo.di_sessione(db, "png.partita", calcola, copia=False)


def vivo(db: Session, n: Npc) -> bool:
    """**Il PNG è vivo?** (D249) Morto se la sua scheda lo dice per la partita della campagna (Sistema_PNG §1). Il
    solo punto che lo legge: il committente di un finale (le missioni) e chi siede in un seggio (i regni)."""
    for x in PT.tutte(n):  # D590: il corpo è uno, e muore su qualunque delle sue schede lo si scriva
        st = ((x.scheda or {}).get("stato") or {}).get(partita(db)) if isinstance(x.scheda, dict) else None
        if isinstance(st, dict) and st.get("vivo", True) is False:
            return False
    return True


class PngNonValido(ValueError):
    pass


def _testo(s: dict, chiave: str, colonna: str, etichetta: str, valore=None) -> str:
    """B4 (mappa A001): un testo che non entra nella sua colonna è un errore, non si tronca in silenzio. Il limite è
    quello della colonna, in un punto solo (`models.Npc`)."""
    t = str((s.get(chiave) if valore is None else valore) or "")
    massimo = Npc.__table__.c[colonna].type.length
    if len(t) > massimo:
        raise PngNonValido(f"{etichetta} del PNG: al più {massimo} caratteri (sono {len(t)}).")
    return t


# ciò che di una scheda sta in una colonna: nella scheda salvata non si ripete (D534)
IN_COLONNA = ("nome", "livello", "ruolo", "luogo", "dettaglio", "db_id", "per_id")


def salva(db: Session, s: dict, n: Npc | None = None) -> Npc:
    resto = {k: v for k, v in s.items() if k not in IN_COLONNA}
    if n is None and resto.get("id"):
        # l'id stabile («alba-chiara/bram-ferraguto») non si ripete: due omonimi diventano …-2, …-3
        usati = {(x or {}).get("id") for x in db.scalars(select(Npc.scheda).where(Npc.scheda.is_not(None)))}
        base, k = resto["id"], 2
        while resto["id"] in usati:
            resto["id"] = f"{base}-{k}"
            k += 1
    if n is None:
        n = Npc(name=_testo(s, "nome", "name", "Il nome"), level=int(s.get("livello") or 1), history=[])
        db.add(n)
    else:
        n.name, PT.corpo(n).level = _testo(s, "nome", "name", "Il nome"), int(s.get("livello") or 1)
    db.flush()
    razza_e_pezzi(db, PT.corpo(n), s.get("razza"), s.get("per_id"))
    n.role = _testo(s, "ruolo", "role", "Il ruolo")
    n.place = _testo(s, "luogo", "place", "Il luogo", s.get("luogo") or (s.get("provenienza") or {}).get("luogo"))
    n.dettaglio = s.get("dettaglio") or "scheda"
    n.scheda = resto
    flag_modified(n, "scheda")
    return n


def razza_e_pezzi(db: Session, n: Npc, razza: str | None, per_id: dict | None) -> list[str]:
    """La razza del PNG e ciò che riceve dai preset da cui è nato. **Per id** (D515, P-4) quando la scheda viene dal
    catalogo del database (`per_id`: la razza, i preset, gli spunti pescati, le abilità; app/preset.py, `al_png`).
    Una scheda di prima ha solo la chiave della razza (passo 11): diventa una razza in un punto solo,
    `razze.per_preset`. Nella scheda resta la chiave, lo strato da cui il PNG è stato composto (D107). Ritorna gli
    avvisi."""
    from .. import preset
    rid = (per_id or {}).get("razza_id")
    r = razze.per_id(db, rid) if rid is not None else razze.per_preset(db, razza)
    if r is not None and n.razza_id != r.voce_id and r.voce.stato != "archiviata":
        razze.assegna(db, n, r.voce_id)
    return preset.al_png(db, n, per_id)


class LuogoNonValido(ValueError):
    pass


def colloca(db: Session, n: Npc, possedimento_id: int | None) -> Npc:
    """D496: il PNG sta in un possedimento (per id), o in nessuno (None: un viandante). D515: ciò che il luogo e il
    suo tipo concedono a chi ci vive arriva, quello del luogo di prima smette di valere se era vincolato."""
    from .. import fonti_mondo
    if possedimento_id is not None and db.get(Possedimento, possedimento_id) is None:
        raise LuogoNonValido("Possedimento non trovato.")
    if n.possedimento_id == possedimento_id:
        return n
    with fonti_mondo.cambio(db, n):
        n.possedimento_id = possedimento_id
        db.flush()
    return n


def nomi_usati(db: Session) -> set[str]:
    return set(db.scalars(select(Npc.name)))
