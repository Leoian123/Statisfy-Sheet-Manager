"""**Con che mezzi si lavora un pezzo** (D659, D696, D704): velocità, tenuta, stanchezza, difetto, sovrappiù e statistiche di chi lo
fa, letti **mentre usa l'abilità di quel pezzo**. Un martello che vale «usando Forgia» conta sulla lama e non sulla presa
di cuoio; una tecnica che vale «usando» la maestria di una promessa conta solo lì.

**Il luogo** (D704): finché si lavora in un posto valgono anche le abilità passive che quel posto, o il suo tipo, dà a chi ci si
trova. Si leggono soltanto: nessuno le riceve, e chi ha già quell'abilità non la conta due volte.
Qui non si scrive nulla.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from . import abilita as AB, calcolo, concessioni as CN, conti_lavoro as C, fonti_mondo, memo, modificatori as MOD, regole, rules, serialize
from .models import Abilita, Modificatore, PgAbilita, Voce
from .portatore import Portatore


@dataclass(frozen=True)
class Mezzi:
    velocita: float
    tenuta: float
    malus: float  # quanto toglie ogni punto di fatica oltre la giornata (A13)
    rischio: float  # la possibilità del difetto, da 0 a 100 (D647)
    peso: float  # quanto pesa ogni gradino oltre la fascia di chi userà l'oggetto (A21)
    stat: dict[int, float]


def in_uso(db: Session, p: dict) -> frozenset[int]:
    """Le abilità che si usano facendo quel pezzo: la sua, la sua maestria, e quelle da cui derivano."""
    return frozenset(a for x in (p["abilita_id"], p.get("maestria_id")) if x is not None for a in AB.catena(db, x))


def di(db: Session, chi: Portatore, p: dict, luogo_id: int | None = None) -> Mezzi:
    """I mezzi di chi lavora per quel pezzo, in quel luogo. Letti una volta finché nessuno scrive."""
    usa = in_uso(db, p)
    return memo.di_sessione(db, ("lavoro_mezzi", chi.portatore_id, usa, luogo_id), lambda: _di(db, chi, usa, luogo_id),
                            copia=False)


def _di(db: Session, chi: Portatore, usa: frozenset[int], luogo_id: int | None) -> Mezzi:
    ri = serialize.bearer_input(chi)
    mods = [*MOD.del_portatore(db, chi, in_uso=usa), *_del_luogo(db, chi, usa, luogo_id)]
    ri = rules.con_modificatori(ri, mods)
    derivate = {d["key"]: d for d in rules.derived_for(ri)}

    def vale(chiave: str) -> float:
        return float(rules.derivata_esito(derivate[chiave], ri)["valore"]) if chiave in derivate else 0.0
    peso = vale(rules.SOVRAPPIU_LAVORO) if rules.SOVRAPPIU_LAVORO in derivate else rules.regola("lavoro_difficolta_fascia")
    return Mezzi(vale(rules.VELOCITA_LAVORO), vale(rules.TENUTA_LAVORO), vale(rules.MALUS_STANCHEZZA),
                 max(0.0, min(100.0, vale(rules.RISCHIO_DIFETTO))), max(0.0, peso),
                 {int(r["stat_id"]): float(rules.stat_total(r)) for r in ri.get("stats") or [] if r.get("stat_id") is not None})


def _del_luogo(db: Session, chi: Portatore, usa: frozenset[int], luogo_id: int | None) -> list[dict]:
    if luogo_id is None:
        return []
    righe = fonti_mondo.di_chi_si_trova(db, luogo_id)
    if not righe:
        return []
    ha = set(db.scalars(select(PgAbilita.abilita_id).where(PgAbilita.portatore_id == chi.portatore_id)))
    uniche = {r["oggetto_id"]: r for r in righe if r["oggetto_id"] not in ha
              and CN.vale_per_grado(db, chi, r)}  # D703: un luogo può dare qualcosa solo a chi ha un certo grado
    return calcolo.nel_contesto(_righe_di(db, uniche.values()), usa)


def _righe_di(db: Session, concessioni_: Iterable[Mapping]) -> list[dict]:
    """Le righe delle abilità passive che quelle concessioni darebbero, senza che nessuno le abbia: per chi legge ciò che un luogo
    dà mentre ci si lavora (D704). Come `modificatori._da_abilita`: la condizione d'uso resta, e una riga senza valore vale l'intensità della
    concessione, o quella di partenza."""
    da = {c["oggetto_id"]: c for c in concessioni_ if c["oggetto_tipo"] == "abilita"
          and c["oggetto_sottotipo"] == MOD.ABILITA_CON_MODIFICATORI and not c["archiviato"]}
    if not da:
        return []
    usata = aliased(Voce)
    righe = db.execute(select(Modificatore, Abilita.vale_usando_id, usata.nome)
                       .join(Abilita, Abilita.voce_id == Modificatore.voce_id)
                       .outerjoin(usata, usata.id == Abilita.vale_usando_id)
                       .where(Modificatore.voce_id.in_(da)).order_by(Modificatore.id)).all()
    et, out = MOD._nomi_etichette(db, [r[0] for r in righe]), []
    for m, usando_id, usando_nome in righe:
        c, riga = da[m.voce_id], MOD._riga_calcolo(m, et)
        if m.valore is None:
            v = (c["parametri"] or {}).get("valore")
            riga["valore"] = calcolo.per_intensita(riga, regole.valore(db, regole.INTENSITA_PARTENZA) if v is None else v)
        out.append({**riga, "effetto": calcolo.PERMANENTE, "istanza_id": None, "ordine": ["", m.id],
                    "origine": {"tipo": "abilita", "id": m.voce_id, "nome": c["oggetto"], "voce_tipo": "abilita"},
                    "condizione": {"abilita_id": usando_id, "nome": usando_nome} if usando_id is not None else None})
    return out


def difficolta(db: Session, chi: Portatore, p: dict, gradino: float, fascia: float, luogo_id: int | None = None) -> float:
    """A3 e A21 per chi fa quel pezzo; quella scritta sul pezzo vale com'è."""
    if p["difficolta"] is not None:
        return p["difficolta"]
    return C.difficolta(gradino, fascia, di(db, chi, p, luogo_id).peso)
