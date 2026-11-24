"""Creature: tabelle `creatura` (la voce del bestiario) e `creatura_istanza` (il singolo esemplare), passo 6b della
migrazione a entità (docs/migrazione/SCHEMA.md §4.6b; D6, D19; scelta tecnica 14).

È il solo modulo che legge e scrive le due tabelle.
- Una **specie** è una voce del catalogo di tipo `creatura`: bastano id e nome (D6). Nasce quando il Master la nomina
  per la prima volta, cioè quando una creatura con quel nome entra in uno scontro: `trova_o_crea` è **l'unico punto**
  in cui il nome libero scritto nella riga di un incontro diventa un id. Prima di creare cerca fra nomi e alias.
- Un **esemplare** è un portatore come un PG: i suoi PV stanno in `pg_risorsa` (app/risorse.py) e i suoi status in
  `status_istanza` (app/status_istanze.py), con `creatura_id`. Nasce quando entra in uno scontro.
Le evocazioni non passano di qui: il loro nome viene dalla meccanica e diventano creature al passo 7.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo
from .models import Creatura, CreaturaIstanza

NOME_PREDEFINITO = "Creatura"


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def trova_o_crea(db: Session, nome: str, *, creata_da: int | None = None) -> Creatura:
    """La specie con quel nome (o alias); se non c'è nasce come abbozzo, con un solo gesto (D6). Livello di base e
    rarità restano vuoti, cioè «non ancora definiti»: quelli scritti nella riga dell'incontro sono dell'esemplare."""
    nome = re.sub(r"\s+", " ", str(nome or "")).strip()[:catalogo.NOME_MAX] or NOME_PREDEFINITO
    voce = catalogo.trova(db, "creatura", nome)
    if voce is None:
        voce = catalogo.crea(db, "creatura", nome, creata_da=creata_da)
    c = db.get(Creatura, voce.id)
    if c is None:
        c = Creatura(voce_id=voce.id, voce=voce)
        db.add(c)
        db.flush()
    return c


def nuovo_esemplare(db: Session, creatura: Creatura, *, nome: str | None = None, livello: int = 0,
                    scontro_id: int | None = None) -> CreaturaIstanza:
    """Un esemplare della specie. `nome` = come si mostra («Lupo A»); vuoto = il nome della specie."""
    e = CreaturaIstanza(creatura_id=creatura.voce_id, nome=(str(nome).strip()[:80] or None) if nome else None,
                        livello=max(0, int(livello or 0)), scontro_id=scontro_id, viva=True, created_at=_ora(),
                        creatura=creatura)
    db.add(e)
    db.flush()
    return e


def esemplare(db: Session, esemplare_id) -> CreaturaIstanza | None:
    return db.get(CreaturaIstanza, esemplare_id) if isinstance(esemplare_id, int) and not isinstance(esemplare_id, bool) else None


def nome_di(e: CreaturaIstanza) -> str:
    return e.nome or e.creatura.voce.nome


def dello_scontro(db: Session, scontro_id: int) -> list[CreaturaIstanza]:
    return list(db.scalars(select(CreaturaIstanza).where(CreaturaIstanza.scontro_id == scontro_id)
                           .order_by(CreaturaIstanza.id)))


def entra_in_scontro(db: Session, esemplare_ids: list[int], scontro_id: int) -> None:
    """Lega allo scontro gli esemplari nati prima che lo scontro avesse un id."""
    for i in esemplare_ids:
        e = esemplare(db, i)
        if e is not None and e.scontro_id is None:
            e.scontro_id = scontro_id
    db.flush()


def segna(e: CreaturaIstanza, viva: bool) -> None:
    if bool(e.viva) != bool(viva):
        e.viva = bool(viva)


def togli_estranei(db: Session, scontro_id: int, presenti: set[int]) -> int:
    """Toglie gli esemplari dello scontro che non sono più fra i suoi combattenti (un «Annulla» dopo aver aggiunto
    creature). Con loro spariscono PV e status (ON DELETE CASCADE). Ritorna quanti."""
    via = [e for e in dello_scontro(db, scontro_id) if e.id not in presenti]
    for e in via:
        db.delete(e)
    if via:
        db.flush()
    return len(via)
