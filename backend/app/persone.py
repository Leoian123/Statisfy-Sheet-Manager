"""**Le persone dopo il tavolo** (D508, revisione 0125): la sorte di un PNG, dove si trova, l'esemplare che diventa PNG.

- **La sorte** (in custodia, in arresto, fuggito) è uno status del catalogo dato al PNG come ogni altro status
  (`/api/status/portatori/npc/{id}`): il programma semina i tre status senza effetti (gli effetti sono quelli che lo
  status dichiara, e il Master li aggiunge nel catalogo: D112, D113). Il luogo è **«Si trova a»** (`si_trova_id`, un
  possedimento per id, facoltativo), separato da «Vive a» (`possedimento_id`, D496).
- **La promozione** (`promuovi`): il Master fa di un esemplare di creatura un PNG, con tutto ciò che ha. Nome e
  livello; le statistiche della specie al suo livello (se la specie ne ha: altrimenti il PNG, come l'esemplare, ha i
  numeri della scala del suo livello, D233); le abilità (quelle della specie diventano sue); le ferite, gli status,
  gli oggetti, le ricariche, i membri delle organizzazioni, le visioni: ogni riga che indicava l'esemplare indica il
  PNG (`_ripunta`, letto dallo schema: ogni colonna verso `portatore`). La
  specie diventa la razza se una razza ha il suo nome; resta comunque scritta (`specie_id`). L'esemplare resta come
  storia dell'incontro, fuori dal tavolo (non vivo, con la nota), e da lì in poi c'è solo il PNG.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import importlib.util
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import UniqueConstraint, delete, select, update
from sqlalchemy.orm import Session

from . import portatore as PT
from . import memo, razze
from .models import Base, CreaturaIstanza, Npc, PgAbilita, PgStatistica, Possedimento, Visione


class PromozioneNonValida(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _revisione_0125():
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0125_persone_dopo_tavolo.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0125", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> dict:
    """I tre status della sorte di una persona (revisione 0125) su un DB che non li ha."""
    db.flush()
    out = _revisione_0125().semina(db.connection(), dal_seed=True)
    memo.dimentica(db)
    return out


def status_della_sorte(db: Session) -> list[int]:
    """Gli id dei tre status seminati, se ci sono (per i test e per chi li propone)."""
    from . import catalogo
    out = []
    for nome, _ in _revisione_0125().STATUS_SORTE:
        v = catalogo.trova(db, "status", nome)
        if v is not None:
            out.append(v.id)
    return out


# ---------------------------------------------------------------- «Si trova a»

def trova_a(db: Session, n: Npc, possedimento_id: int | None) -> Npc:
    """D508: il PNG si trova adesso in un possedimento (per id), o in nessuno noto (None)."""
    if possedimento_id is not None and db.get(Possedimento, possedimento_id) is None:
        raise PromozioneNonValida("Possedimento non trovato.")
    if n.si_trova_id == possedimento_id:
        return n
    from . import fonti_mondo  # D515: ciò che il luogo concede a chi ci si trova
    with fonti_mondo.cambio(db, n):
        n.si_trova_id = possedimento_id
        db.flush()
    return n


def si_trova_breve(db: Session, n: Npc) -> dict | None:
    if n.si_trova_id is None:
        return None
    p = db.get(Possedimento, n.si_trova_id)
    return {"id": p.id, "nome": p.nome} if p else None


# ---------------------------------------------------------------- la promozione

def _colonne_del_portatore() -> list[tuple[str, str]]:
    """[(tabella, colonna)] di ogni colonna che indica un portatore, dallo schema; non quelle delle tabelle dei
    portatori stessi. Ciò che indica l'esemplare in altro modo (la ricompensa che ricorda da chi viene) è storia."""
    suoi = {m.__tablename__ for m in PT.CLASSI}
    return [(t.name, c.name) for t in Base.metadata.sorted_tables if t.name not in suoi
            for c in t.columns if any(fk.column.table.name == "portatore" for fk in c.foreign_keys)]


def _uno_per_portatore(t, colonna: str) -> bool:
    """La tabella tiene una riga sola per portatore su quella colonna (unica da sola)."""
    if t.c[colonna].unique:
        return True
    return any(isinstance(c, UniqueConstraint) and [x.name for x in c.columns] == [colonna] for c in t.constraints)


def _ripunta(db: Session, e: CreaturaIstanza, n: Npc) -> None:
    """Ogni riga che indica l'esemplare indica il PNG. Un'istruzione per colonna (i vincoli fra righe della stessa
    tabella, come la madre di un'istanza di abilità, valgono a fine istruzione). Le visioni riscrivono la loro chiave."""
    for tab, col in _colonne_del_portatore():
        t = Base.metadata.tables[tab]
        sua = t.c[col] == e.portatore_id
        if _uno_per_portatore(t, col) and db.execute(select(t.c[col]).where(sua).limit(1)).first():
            # una riga sola per portatore (il tempo vissuto): vale quella dell'esemplare
            db.execute(delete(t).where(t.c[col] == n.portatore_id))
        db.execute(update(t).where(sua).values({col: n.portatore_id}))
    db.flush()
    db.expire_all()  # le righe già lette in sessione indicano ancora l'esemplare
    memo.dimentica(db)
    from . import visione as V  # import locale: la visione legge i portatori
    for v in db.scalars(select(Visione).where((Visione.portatore_id == n.portatore_id)
                                               | (Visione.di_portatore_id == n.portatore_id))):
        oss = V._portatore_di(db, v, V._COL_OSS)
        dat = V._portatore_di(db, v, V._COL_DATO)
        if oss is not None and dat is not None:
            v.chiave = V.chiave_di(oss, dat, v.campo, v.fonte)
    db.flush()


def _statistiche(db: Session, e: CreaturaIstanza, n: Npc) -> int:
    """Le statistiche della specie al livello dell'esemplare diventano le righe del PNG (nella colonna «iniziale»),
    dopo quelle che l'esemplare aveva di suo (D522): una che aveva da entrambe le somma.
    Senza statistiche della specie nessuna riga: il PNG ha i numeri della scala del suo livello (D233), come
    l'esemplare. Ritorna quante."""
    from . import famigli
    righe = famigli.statistiche_esemplare(db, e)
    sue = {r.statistica_id: r for r in db.scalars(select(PgStatistica)
                                                  .where(PgStatistica.portatore_id == n.portatore_id))}
    for i, r in enumerate(righe, start=len(sue)):
        if r["stat_id"] in sue:
            sue[r["stat_id"]].iniziale += float(r["iniziale"])
            continue
        db.add(PgStatistica(portatore_id=n.portatore_id, statistica_id=r["stat_id"], ordine=i, iniziale=float(r["iniziale"]),
                            creazione=0, investiti=0, levelup=0, altro=0, note=None))
    db.flush()
    return len(righe)


def promuovi(db: Session, e: CreaturaIstanza, *, nome: str | None = None) -> tuple[Npc, list[str]]:
    """**L'esemplare diventa un PNG** (D508), con tutto ciò che ha. Ritorna (il PNG, le note per il Master)."""
    if e is None:
        raise PromozioneNonValida("Esemplare non trovato.")
    if e.descrizione and e.descrizione.startswith(NOTA_PROMOSSO):
        raise PromozioneNonValida("Questo esemplare è già diventato un PNG.")
    specie = e.creatura
    nome = " ".join(str(nome or e.name or "").split())[:100] or specie.voce.nome
    n = Npc(name=nome, level=int(e.livello or 0), place="", role="", dettaglio="completa", scheda=None,
            specie_id=specie.voce_id, history=[])
    db.add(n)
    db.flush()
    note = [f"{nome} è un PNG (dall'esemplare della specie «{specie.voce.nome}»)."]
    _ripunta(db, e, n)
    k = _statistiche(db, e, n)
    # le abilità della specie (istanze vincolate alla specie, D400) diventano del PNG: la specie non è sua
    for r in db.scalars(select(PgAbilita).where(PgAbilita.portatore_id == n.portatore_id, PgAbilita.concessione_id.is_not(None))):
        r.concessione_id = None
    db.flush()
    memo.dimentica(db)
    if k:  # con le statistiche il massimo è della formula, come per ogni PNG: quello scritto dallo scontro non vale
        from . import risorse
        from .models import PgRisorsa
        db.execute(update(PgRisorsa).where(PgRisorsa.portatore_id == n.portatore_id).values(massimo=None))
        db.expire_all()
        risorse.allinea(n)
        note.append(f"Le statistiche della specie al livello {n.level}: {k}.")
    else:
        note.append("La specie non ha statistiche: i numeri sono quelli della scala del suo livello, come prima.")
    r = razze.per_nome(db, specie.voce.nome)
    if r is not None:
        note += razze.assegna(db, n, r.voce_id)
        note.append(f"La razza è «{r.voce.nome}».")
    else:
        note.append(f"Nessuna razza si chiama «{specie.voce.nome}»: resta scritta la specie.")
    # l'esemplare resta come storia dell'incontro (D235), fuori dal tavolo
    e.viva = False
    e.scontro_id = None
    prima = e.descrizione
    e.descrizione = f"{NOTA_PROMOSSO} {nome} (PNG {n.id})." + (" " + prima if prima else "")
    db.flush()
    memo.dimentica(db)
    return n, note


NOTA_PROMOSSO = "Promosso a PNG (D508):"
