"""**Gli influssi** (D650, D723): ciò che chi lavora fa, porta o ha intorno può entrare nell'opera.

Un influsso è un dono (`abilita.dona_id`, D698) che non arriva sempre: la passiva dice con quale **possibilità**
(`dono_possibilita`), quante volte va usata una certa abilità mentre si lavora (`dono_volte`, sull'abilità di «Vale usando»),
quanto deve avere chi lavora in una statistica (`dono_statistica_id`, `dono_minimo`). Basta uno dei tre, e senza possibilità
arriva di sicuro. Chi porta la passiva non conta: la luna del calendario, il luogo in cui si lavora, uno status, la nascita, un talento.

- Si tira **alla fine di un lavoro fatto a mano**, una volta per passiva anche se la portano in due. Il bottone non ne ha.
- **Contano gli usi da quando si apre il lavoro a quando si finisce**, dovunque: i passaggi al banco e lo storico d'uso.
- **Il giocatore non ne sa niente**: `segreti_influssi.maschera` toglie quelle passive da ciò che legge. Il Master vede i tiri quando conferma, e
  decide quali valgono.
- Se il dono è solo punti a delle statistiche, i punti si sommano ai numeri dell'oggetto; altrimenti l'oggetto ha l'abilità.
Nessuna funzione fa `commit`.
"""
from __future__ import annotations

from collections import Counter
from typing import Callable, Iterable

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from . import abilita as AB, catalogo, concessioni, dati_comportamento as DC, fonti_mondo, lavoro_mezzi as MZ, passive_status as PS
from . import portatore as PT, status
from .models import Abilita, Lavoro, LavoroInflusso, Modificatore, PgAbilita, UsoAbilita, Voce
from .portatore import Portatore
from .segreti_influssi import E_INFLUSSO


# ---------------------------------------------------------------- il tiro

def _del_luogo(db: Session, chi: Portatore, luogo_id: int | None) -> list[int]:
    """Le abilità che il luogo del lavoro dà a chi ci si trova (D704): si leggono, nessuno le riceve."""
    if luogo_id is None:
        return []
    return [r["oggetto_id"] for r in fonti_mondo.di_chi_si_trova(db, luogo_id)
            if r["oggetto_tipo"] == "abilita" and concessioni.vale_per_grado(db, chi, r)]


def _di(db: Session, chi: Portatore, luogo_id: int | None) -> list[Abilita]:
    ha = select(PgAbilita.abilita_id).where(PgAbilita.portatore_id == chi.portatore_id)
    return list(db.scalars(select(Abilita).join(Voce, Voce.id == Abilita.voce_id)
                           .where(E_INFLUSSO, Abilita.dona_id.is_not(None), Voce.stato != "archiviata",
                                  or_(Abilita.voce_id.in_(ha), Abilita.voce_id.in_(_del_luogo(db, chi, luogo_id))))
                           .order_by(Abilita.voce_id)))


def _usi(db: Session, chi: Portatore, lavoro: Lavoro) -> Counter:
    """{abilità: quante volte `chi` l'ha usata da quando ha aperto il lavoro}, dallo storico d'uso. Un lavoro aperto prima della
    revisione 0182 non sa l'ora vera: vale quella di gioco."""
    da = UsoAbilita.at >= lavoro.created_at if lavoro.created_at else UsoAbilita.ora_gioco >= (lavoro.inizio_ora or 0)
    return Counter(dict(db.execute(select(PgAbilita.abilita_id, func.count()).join(UsoAbilita, UsoAbilita.istanza_id == PgAbilita.id)
                                   .where(PgAbilita.portatore_id == chi.portatore_id, da)
                                   .group_by(PgAbilita.abilita_id)).tuples().all()))


def tira(db: Session, lavoro: Lavoro, fatti: Iterable[tuple[Portatore, dict, int]], caso: Callable[[], float]) -> None:
    """`fatti` = (chi, pezzo, passaggi) di ogni pezzo finito a mano. Un tiro per ogni influsso di cui qualcuno ha le condizioni."""
    per: dict[int, tuple[Portatore, list[tuple[dict, int]]]] = {}
    for chi, p, n in fatti:
        per.setdefault(chi.portatore_id, (chi, []))[1].append((p, n))
    visti: set[int] = set()
    madri = None
    for chi, pezzi in per.values():
        for a in _di(db, chi, lavoro.possedimento_id):
            if a.voce_id in visti:
                continue
            if a.vale_usando_id is not None:
                madri = AB.genitori(db) if madri is None else madri
                volte = sum(n for p, n in pezzi if a.vale_usando_id in MZ.in_uso(db, p))
                if a.dono_volte is None:
                    if not any(a.vale_usando_id in MZ.in_uso(db, p) for p, _ in pezzi):
                        continue
                else:
                    volte += sum(n for x, n in _usi(db, chi, lavoro).items()
                                 if a.vale_usando_id in status.catena_di(madri, x))
                    if volte < a.dono_volte:
                        continue
            if a.dono_statistica_id is not None and max(
                    MZ.di(db, chi, p, lavoro.possedimento_id).stat.get(a.dono_statistica_id, 0.0) for p, _ in pezzi) < a.dono_minimo:
                continue
            visti.add(a.voce_id)
            possibilita, tiro = 100.0 if a.dono_possibilita is None else a.dono_possibilita, 100 * caso()
            db.add(LavoroInflusso(lavoro_id=lavoro.id, passiva_id=a.voce_id, dona_id=a.dona_id, portatore_id=chi.portatore_id,
                                  possibilita=possibilita, tiro=tiro, vale=possibilita >= 100 or tiro < possibilita))
    db.flush()


def azzera(db: Session, lavoro: Lavoro) -> None:
    db.execute(delete(LavoroInflusso).where(LavoroInflusso.lavoro_id == lavoro.id))


# ---------------------------------------------------------------- l'ultima parola del Master, e l'opera

def _righe(db: Session, lavoro: Lavoro) -> list[LavoroInflusso]:
    return list(db.scalars(select(LavoroInflusso).where(LavoroInflusso.lavoro_id == lavoro.id).order_by(LavoroInflusso.passiva_id)))


def per_master(db: Session, lavoro: Lavoro) -> list[dict]:
    """[{passiva_id, nome, dona, chi, possibilita, tiro, vale}]: che cosa è entrato nel lavoro, e che cosa per poco no."""
    righe = _righe(db, lavoro)
    nomi = catalogo.nomi(db)
    return [{"passiva_id": r.passiva_id, "nome": nomi.get(r.passiva_id, "?"), "dona": nomi.get(r.dona_id, "?"),
             "chi": (p.name if r.portatore_id is not None and (p := PT.entita(db, r.portatore_id)) is not None else None),
             "possibilita": r.possibilita, "tiro": round(r.tiro, 2), "vale": r.vale} for r in righe]


def scegli(db: Session, lavoro: Lavoro, valgono: Iterable[int]) -> bool:
    """Il Master dice quali valgono; falso se ne indica uno che in questo lavoro non c'è."""
    righe, voluti = _righe(db, lavoro), set(valgono)
    for r in righe:
        r.vale = r.passiva_id in voluti
    db.flush()
    return voluti <= {r.passiva_id for r in righe}


def nell_opera(db: Session, lavoro: Lavoro) -> tuple[dict[int, float], list[int]]:
    """(punti alle statistiche, abilità) degli influssi che valgono."""
    stat: dict[int, float] = {}
    abil: list[int] = []
    for d in dict.fromkeys(r.dona_id for r in _righe(db, lavoro) if r.vale):
        numeri = _solo_numeri(db, d)
        if numeri is None:
            abil.append(d)
        for s, v in (numeri or {}).items():
            stat[s] = stat.get(s, 0) + v
    return stat, abil


def _solo_numeri(db: Session, abilita_id: int) -> dict[int, float] | None:
    """{statistica: punti} se quell'abilità non fa altro che sommare punti fissi a delle statistiche; altrimenti vuoto."""
    a = db.get(Abilita, abilita_id)
    if a.sottotipo != "passiva" or a.mech or a.vale_usando_id is not None or a.dona_id is not None \
            or catalogo.flag_di(db, [abilita_id]).get(abilita_id) or DC.di(db, [abilita_id]).get(abilita_id) \
            or any((PS.di(db, [abilita_id]).get(abilita_id) or {}).values()):
        return None
    out: dict[int, float] = {}
    for m in db.scalars(select(Modificatore).where(Modificatore.voce_id == abilita_id)):
        if m.bersaglio_tipo != "statistica" or m.tipo != "somma" or m.valore is None or m.contro_etichetta_id is not None:
            return None
        out[m.statistica_id] = out.get(m.statistica_id, 0) + m.valore
    return out or None
