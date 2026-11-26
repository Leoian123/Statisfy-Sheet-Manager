"""Ciò che un insieme di abilità passive dà a chi le ha: comportamenti e modificatori (D112, D82, D83).

Una fonte (uno status, un titolo, un talento, una classe, una razza, una specializzazione) non porta né comportamenti
né modificatori propri: concede abilità passive, e sono loro a portarli. Questo modulo risponde a una sola domanda,
**a partire dalle abilità e non da chi le concede**: «date queste abilità passive, quali comportamenti e quali righe
di modificatore danno?». Lo usa app/status.py per ricomporre ciò che uno status dà a chi lo porta (la tabella che il
motore riceve); vale allo stesso modo per le passive concesse da qualunque altra fonte.

- Un **comportamento** è un flag di `catalogo.COMPORTAMENTI` sulla voce dell'abilità passiva.
- Un **modificatore** è una riga di `modificatore` dell'abilità passiva (app/modificatori.py), con i nomi.
- La **condizione d'uso** (`abilita.vale_usando_id`) è dell'abilità: ogni sua riga la porta in `condizione`.
- Un'abilità che non è passiva non dà nulla da qui: un'attiva agisce quando la si usa.

Non decide **quanto** vale una riga senza valore né se una condizione d'uso è vera: l'intensità la dà chi concede
(l'istanza dello status, oppure `parametri.valore` della concessione) e la condizione la decide
`calcolo.nel_contesto`.
"""
from __future__ import annotations

from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from . import catalogo
from . import modificatori as MOD
from .models import Abilita, Voce

TIPO = MOD.ABILITA_CON_MODIFICATORI  # «passiva»: il solo tipo di abilità che agisce senza essere usato


def ricomponi(db: Session, abilita_ids: Iterable[int]) -> dict:
    """**Comportamenti e modificatori che un insieme di abilità passive dà**, in una lettura sola.

    `abilita_ids` = gli id (voce) delle abilità; quelle che non sono passive, o che non esistono, non danno nulla.
    Ritorna:
    - `flags`: i comportamenti (`catalogo.COMPORTAMENTI`) di tutte, una volta ciascuno, nell'ordine del vocabolario;
    - `modificatori`: le righe di tutte, nell'ordine in cui le abilità sono state indicate;
    - `per_abilita`: {id: {id, nome, archiviata, flags, condizione, modificatori}}, per chi deve sapere da quale
      abilità viene ogni cosa.
    Ogni riga è quella di `modificatori.di_voci` (id, bersaglio_tipo, statistica_id, risorsa_id, status_id, derivata,
    parametro, abilita_id, tipo, fonte, valore, i nomi, `testo`) con in più `passiva` ({id, nome}: l'abilità che la
    porta) e `condizione` ({abilita_id, nome} oppure None: la sua condizione d'uso). `valore` None = l'intensità la
    dà chi concede l'abilità."""
    ids = list(dict.fromkeys(i for i in abilita_ids if i is not None))
    vuoto = {"flags": [], "modificatori": [], "per_abilita": {}}
    if not ids:
        return vuoto
    usata = aliased(Voce)  # l'abilità della condizione d'uso, per il suo nome
    voci = {vid: (nome, stato, usando_id, usando_nome) for vid, nome, stato, usando_id, usando_nome in db.execute(
        select(Voce.id, Voce.nome, Voce.stato, Abilita.vale_usando_id, usata.nome)
        .join(Abilita, Abilita.voce_id == Voce.id).outerjoin(usata, usata.id == Abilita.vale_usando_id)
        .where(Voce.id.in_(ids), Abilita.sottotipo == TIPO))}
    if not voci:
        return vuoto
    flags = catalogo.flag_di(db, voci)
    righe = MOD.di_voci(db, list(voci))
    per_abilita: dict[int, dict] = {}
    for vid in ids:
        if vid not in voci:
            continue
        nome, stato, usando_id, usando_nome = voci[vid]
        condizione = ({"abilita_id": usando_id, "nome": usando_nome or f"abilità {usando_id}"}
                      if usando_id is not None else None)
        suoi = set(flags.get(vid, ()))
        per_abilita[vid] = {
            "id": vid, "nome": nome, "archiviata": stato == "archiviata", "condizione": condizione,
            "flags": [f for f in catalogo.COMPORTAMENTI if f in suoi],
            "modificatori": [{**r, "passiva": {"id": vid, "nome": nome}, "condizione": condizione}
                             for r in righe.get(vid, [])]}
    tutti = {f for a in per_abilita.values() for f in a["flags"]}
    return {"flags": [f for f in catalogo.COMPORTAMENTI if f in tutti],
            "modificatori": [r for a in per_abilita.values() for r in a["modificatori"]],
            "per_abilita": per_abilita}
