"""**Le voci che nascono con una richiesta** (D692, D6): un mestiere, un materiale, un'abilità che il catalogo non ha ancora.

Chi propone le nomina dentro la proposta (`nuove`) e le indica con un id provvisorio, negativo, che vale solo lì. Finché il
Master non accetta non esiste niente. Accettando, ognuna nasce nel catalogo e i riferimenti provvisori diventano quelli veri; se
una voce con quel nome c'è già (o ha quell'altro nome) vale quella, e non ne nasce una seconda.

Qui non c'è nessun elenco di mestieri: è un mestiere qualunque skill con cui si fa un pezzo (D643).
"""
from __future__ import annotations

import difflib
from typing import Callable, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB, catalogo, oggetti, pezzi as PZ
from .models import Voce

# che cosa si può nominare: {tipo: (tipo e sottotipo della voce, come si chiama)}
TIPI = {"skill": ("abilita", "skill", "Mestiere"), "passiva": ("abilita", "passiva", "Abilità passiva"),
        "attiva": ("abilita", "attiva", "Abilità attiva"), "oggetto": ("oggetto", "", "Oggetto")}
MAX, SOMIGLIA_MAX = 20, 20


class Somiglia(BaseModel):
    """Quanto un mestiere nuovo somiglia a uno che c'è già (D643, D664)."""
    model_config = ConfigDict(extra="forbid")
    abilita_id: int = Field(gt=0)
    legame: Literal[PZ.LEGAMI]


class VoceNuova(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int = Field(lt=0)
    tipo: Literal[tuple(TIPI)]
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str = Field("", max_length=4000)
    somiglia: list[Somiglia] = Field([], max_length=SOMIGLIA_MAX)

    @field_validator("nome")
    @classmethod
    def _nome(cls, v: str) -> str:
        v = " ".join(v.split())
        if not catalogo.norm(v):
            raise ValueError("dai un nome alla voce nuova")
        return v


def coerenti(nuove: list[VoceNuova], usati: list[tuple[int | None, tuple[str, ...]]]) -> list[VoceNuova]:
    """Le voci nuove che servono davvero. `usati` = gli id indicati nella proposta, ognuno con i tipi che lì vanno bene."""
    per = {v.id: v for v in nuove}
    if len(per) != len(nuove) or len({(v.tipo, catalogo.norm(v.nome)) for v in nuove}) != len(nuove):
        raise ValueError("la stessa voce nuova c'è due volte")
    servono = set()
    for i, tipi in usati:
        if i is None or i > 0:
            continue
        if i not in per or per[i].tipo not in tipi:
            raise ValueError("una voce nuova è indicata ma non è scritta, oppure lì non va bene")
        servono.add(i)
    for v in nuove:
        if v.somiglia and v.tipo != "skill":
            raise ValueError("solo un mestiere somiglia a un altro")
        if len({s.abilita_id for s in v.somiglia}) != len(v.somiglia):
            raise ValueError(f"«{v.nome}» somiglia due volte allo stesso mestiere")
    return [v for v in nuove if v.id in servono]


def gia_nel_catalogo(db: Session, nuove: list[VoceNuova]) -> dict[int, Voce]:
    """Quelle che il catalogo ha già con quel nome, anche fra gli altri nomi: {id provvisorio: la voce}."""
    trovate = {v.id: catalogo.trova(db, TIPI[v.tipo][0], v.nome, TIPI[v.tipo][1]) for v in nuove}
    return {i: x for i, x in trovate.items() if x is not None}


def archiviate(db: Session, nuove: list[VoceNuova]) -> list[str]:
    return [x.nome for x in gia_nel_catalogo(db, nuove).values() if x.stato == "archiviata"]


def simili(db: Session, v: VoceNuova, quante: int = 3) -> list[str]:
    """I nomi che somigliano, fra le voci di quel tipo: per non avere due voci per la stessa cosa."""
    tipo, sotto, _ = TIPI[v.tipo]
    n, segno = catalogo.norm(v.nome), catalogo.SEGNO_OPERA
    nomi = {norm: nome for norm, nome in db.execute(select(Voce.nome_norm, Voce.nome).where(
        Voce.tipo == tipo, Voce.sottotipo == sotto, Voce.stato != "archiviata", Voce.nome_norm.not_like(f"%{segno}%"),
        Voce.nome_norm != n).order_by(Voce.nome_norm))}
    parole = {p for p in n.split() if len(p) >= 4}
    vicini = [x for x in nomi if n in x or parole & set(x.split())]
    vicini += [x for x in difflib.get_close_matches(n, nomi, quante, 0.7) if x not in vicini]
    return [nomi[x] for x in vicini[:quante]]


def nascono(db: Session, nuove: list[VoceNuova], *, creata_da: int | None) -> tuple[dict[int, int], list[dict]]:
    """Ogni voce nuova nasce, oppure vale quella che c'è già: ({id provvisorio: id vero}, le nate [{id, nome, tipo}]).
    Le somiglianze si aggiungono a quelle che ci sono: una coppia già giudicata resta com'è."""
    gia, mappa, nate = gia_nel_catalogo(db, nuove), {}, []
    for v in nuove:
        if v.id in gia:
            mappa[v.id] = gia[v.id].id
            continue
        campi = {"descrizione": v.descrizione, "creata_da": creata_da, "abbozzo": not v.descrizione.strip() or v.tipo != "skill"}
        r = oggetti.crea(db, v.nome, **campi) if v.tipo == "oggetto" else AB.crea(db, v.tipo, v.nome, **campi)
        mappa[v.id] = r.voce_id
        nate.append({"id": r.voce_id, "nome": v.nome, "tipo": v.tipo})
    for v in nuove:
        PZ.aggiungi_compatibilita(db, mappa[v.id], [s.model_dump() for s in v.somiglia])
    return mappa, nate


def con_gli_id(contenuto: dict, trova: Callable[[int], int | None]) -> dict:
    """La proposta con gli id veri al posto dei provvisori. Dove `trova` non ne dà uno il riferimento si toglie: resta da
    controllare solo ciò che esiste già."""
    def uno(x):
        return trova(x) if isinstance(x, int) and x < 0 else x

    def righe(rr, campo):
        out = [{**r, campo: uno(r[campo])} if r.get(campo) is not None else r for r in rr]
        return [n for r, n in zip(rr, out) if r.get(campo) is None or n[campo] is not None]

    def pezzo(p):
        if p.get("pezzo_id") is not None:
            return p
        return {**p, "abilita_id": uno(p["abilita_id"]), "difetto_id": uno(p["difetto_id"]),
                "ausiliarie": [a for a in map(uno, p["ausiliarie"]) if a is not None],
                "effetti": righe(p["effetti"], "abilita_id"), "materiali": righe(p["materiali"], "oggetto_id")}
    return {**contenuto, "nuove": [], "oggetto_id": uno(contenuto["oggetto_id"]),
            "materiali": righe(contenuto["materiali"], "oggetto_id"), "pezzi": [pezzo(p) for p in contenuto["pezzi"]]}
