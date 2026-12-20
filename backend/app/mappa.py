"""**I luoghi che un personaggio conosce** (D595): ciò che ne vede adesso, ciò che ne ha visto e ciò che gli hanno
raccontato, ognuno con la sua data.

Di ogni parte di un luogo vale ciò che vede adesso (app/luoghi.py), al suo presente; se non la vede, l'ultimo ricordo che
ne ha, e prima ancora quello di quando l'ha vista meglio. Un ricordo non si aggiorna e non dice se è ancora vero. Un racconto non sa di
quale luogo parlasse davvero (D591): sta con il luogo che chi ascolta conosce con quel nome, altrimenti è un luogo di cui
ha solo sentito dire.

**La mappa cresce** quando vede un luogo (`visto`: il Master dice che ci è passato, o glielo mostra) e quando un luogo che
vede cambia, o smette di vederlo (`_cambia`, `_lascia`, `fissa`): così chi perde di vista una città ricorda chi la teneva.
I ricordi li scrive app/ricordi.py. Non disegna nulla: la mappa come pagina è futura.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import luoghi, png_nomi, ricordi, testimoni, visione
from . import organizzazioni as OR
from . import portatore as PT
from .models import Possedimento, Regno, Ricordo

_ORDINE = {c: i for i, c in enumerate(luoghi.CAMPI)}


def _voce(campo: str, testo: str, ora: int, **altro: Any) -> dict:
    return {"campo": campo, "campo_nome": luoghi.NOMI[campo], "testo": testo, "ora": ora, "adesso": False, "saputo": None,
            "come": "", "da": None, **altro}


def di(db: Session, oss: Any) -> list[dict]:
    """I luoghi che `oss` (un PG o un PNG) conosce, per nome; quelli di cui ha solo sentito dire hanno `id` None."""
    oss = PT.corpo(oss)
    v = luoghi.Vista(db, oss)
    visti: dict[int, list[Ricordo]] = {}  # di ogni luogo, dal più recente
    detti: list[Ricordo] = []
    for r in db.scalars(select(Ricordo).where(Ricordo.portatore_id.in_(ricordi.suoi(oss)),
                                              Ricordo.di_possedimento_id.is_not(None)).order_by(Ricordo.id.desc())):
        if r.saputo is not None:
            detti.append(r)
        else:
            visti.setdefault(r.di_possedimento_id, []).append(r)

    out: list[dict] = []
    for p in db.scalars(select(Possedimento).order_by(Possedimento.id)):
        gradi, suoi = luoghi.gradi(v.lettore, p), visti.get(p.id, [])
        if not gradi and not suoi:
            continue
        voci = [_voce(c, t.get("testo", ""), v.ora, adesso=True) for c, (_, t) in v.letto(p, gradi).items()]
        meglio = dict(gradi)
        for r in suoi:
            if r.grado > meglio.get(r.campo, 0):
                meglio[r.campo] = r.grado
                voci.append(_voce(r.campo, ricordi.testo(r.campo, r.valore), r.vista_fino, come=ricordi.come(r)))
        nome = v.nome(p)
        if nome == png_nomi.SEGNAPOSTO:
            nome = next((r.nome for r in suoi if r.nome != png_nomi.SEGNAPOSTO), nome)
        out.append({"id": p.id, "nome": nome, "voci": voci})

    per_nome = {x["nome"]: x for x in out if x["nome"] != png_nomi.SEGNAPOSTO}
    for r in detti:
        x = per_nome.get(r.nome)
        if x is None:
            x = per_nome[r.nome] = {"id": None, "nome": r.nome, "voci": []}
            out.append(x)
        x["voci"].append(_voce(r.campo, ricordi.testo(r.campo, r.valore), r.ora, saputo=r.saputo, come=ricordi.come(r),
                               da=ricordi.chi_e(v.nomi, PT.entita(db, r.da_portatore_id))))
    for x in out:
        x["voci"].sort(key=lambda y: (_ORDINE[y["campo"]], not y["adesso"], y["saputo"] is not None, -y["ora"]))
    return sorted(out, key=lambda x: (x["id"] is None, x["nome"].lower(), x["id"] or 0))


def noti(db: Session, oss: Any) -> dict[int, str]:
    """I luoghi di cui `oss` sa il nome, {id: nome}: com'è se li vede adesso, altrimenti come se lo ricorda."""
    lettore = visione.Lettore(db, oss)
    out = dict(db.execute(select(Ricordo.di_possedimento_id, Ricordo.nome).where(
        Ricordo.portatore_id.in_(ricordi.suoi(oss)), Ricordo.saputo.is_(None), Ricordo.di_possedimento_id.is_not(None),
        Ricordo.nome != png_nomi.SEGNAPOSTO).order_by(Ricordo.id)).tuples().all())
    return out | {p.id: p.nome for p in db.scalars(select(Possedimento)) if lettore.grado(p) >= visione.ESISTE}


# ---------------------------------------------------------------- come la mappa cresce

def visto(db: Session, oss: Any, p: Possedimento, gradi: dict[str, int]) -> None:
    """`oss` vede il luogo, a quei gradi, com'è al suo presente: uno dei modi in cui la sua mappa cresce."""
    if ricordi.ricorda(oss) and gradi:
        oss = PT.corpo(oss)
        v = luoghi.Vista(db, oss)
        nome = p.nome if gradi.get("") else v.nome(p)
        ricordi.scrivi(db, [{"chi": oss.portatore_id, "col": "di_possedimento_id", "id": p.id, "campo": c, "grado": g,
                             "valore": x, "nome": nome, "ora": v.ora}
                            for c, (g, x) in v.letto(p, gradi).items()], ricordi.MASTER)


def _del_luogo(db: Session, oss: Any, p: Possedimento, parti: Iterable[str] = luoghi.CAMPI) -> None:
    """Ricorda ciò che del luogo vede adesso."""
    g = luoghi.gradi(visione.Lettore(db, oss), p)
    visto(db, oss, p, {c: g[c] for c in parti if c in g})


def mostrato(db: Session, oss: Any, p: Possedimento, campo: str) -> None:
    """Il Master gli ha rivelato quella parte del luogo: la ricorda com'è adesso."""
    if ricordi.ricorda(oss):
        _del_luogo(db, PT.corpo(oss), p, {campo})


def fissa(db: Session, oss: Any, dat: Any) -> None:
    """Prima che il Master cambi un permesso su un luogo: chi lo vedeva (di un'organizzazione, i membri) lo ricorda com'era."""
    if isinstance(dat, Possedimento):
        for x in OR.membri(db, oss) if isinstance(oss, Regno) else [oss]:
            if ricordi.ricorda(x):
                _del_luogo(db, PT.corpo(x), dat)


@contextmanager
def _cambia(db: Session, p: Possedimento, sparisce: bool):
    db.flush()
    chi = [(x, g) for x in luoghi.chi_puo_vederlo(db, p) if (g := luoghi.gradi(visione.Lettore(db, x), p))]
    if sparisce:
        for x, g in chi:
            visto(db, x, p, g)
    yield
    db.flush()
    if not sparisce:
        for x, g in chi:
            visto(db, x, p, g)


def _lascia(db: Session, chi: list, org: Regno) -> None:
    persone = [PT.corpo(x) for x in chi if ricordi.ricorda(x)]
    for p in luoghi.dell_organizzazione(db, org) if persone else []:
        for x in persone:
            _del_luogo(db, x, p)


testimoni.registra(_cambia, _lascia)
