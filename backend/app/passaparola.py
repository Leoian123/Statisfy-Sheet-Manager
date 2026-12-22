"""**Ciò che si sa da altri** (D591, D592, D593; D591-T, revisione 0147): raccontare, dare una notizia, gli archivi.

- **Raccontare** (`racconta`): da un ricordo di chi parla nasce un ricordo di chi ascolta, con il giorno che dichiara chi
  parla. Chiunque può mentire, cambiando nome, testo e giorno: chi ascolta non riceve nessun segno, il Master vede la
  catena (`origine_id`). Chi parla sa una cosa sola di chi ascolta: che l'ha sentita.
- **«Glielo dici»** (`notizia`): il Master dice una cosa, com'è adesso o come vuole lui. Non dà nessun permesso.
- **L'archivio** di un'organizzazione (`archivio`): ciò che i membri le raccontano. Chi ne fa parte ne scorre l'indice, e
  **leggere** una voce (`leggi`) è un fatto di gioco: diventa un ricordo suo, che tiene anche se poi esce. Chi è indietro
  nel tempo non trova ciò che vi sarà depositato dopo.

Niente qui cambia che cosa si vede adesso (app/visione.py). I ricordi li scrive app/ricordi.py. Nessuna funzione qui fa
`commit`.
"""
from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import engine as E
from . import fasce_vita, luoghi, png_nomi, presenti, ricordi, visione
from . import organizzazioni as OR
from . import portatore as PT
from . import portatore_motore as PM
from . import status_istanze as SI
from .accesso import per_id
from .models import Character, Npc, PngAlias, Possedimento, Regno, Ricordo, StatusIstanza, Voce

TESTO_MAX = 500
NOME_MAX = 250
_COLONNE_DI = ("di_portatore_id", *ricordi.DATI.values())


class RaccontoNonValido(ValueError):
    pass


def _organizzazioni(db: Session, p: Any) -> dict[int, Regno]:
    """Quelle di cui fa parte, di un PNG con qualunque personalità (D590)."""
    return {r.voce_id: r for x in (PT.tutte(p) if isinstance(p, Npc) else [p]) for r in OR.di(db, x, archiviate=False)}


def _chi(a: Any) -> dict:
    return {"regno_id": a.voce_id} if isinstance(a, Regno) else {"portatore_id": PT.corpo(a).portatore_id}


def _parole(nome: str, testo: str | None, ora: int | None) -> None:
    if not nome or len(nome) > NOME_MAX:
        raise RaccontoNonValido(f"Di chi o di che cosa si parla: da 1 a {NOME_MAX} caratteri.")
    if testo is not None and len(testo) > TESTO_MAX:
        raise RaccontoNonValido(f"Il racconto è lungo al massimo {TESTO_MAX} caratteri.")
    if ora is not None and ora < 0:
        raise RaccontoNonValido("Il giorno della notizia non è valido.")


# ---------------------------------------------------------------- raccontare

def racconta(db: Session, da: Any, ricordo_id: int, a: Any, *, nome: str | None = None, testo: str | None = None,
             ora: int | None = None) -> Ricordo:
    """`da` (un PG o un PNG) racconta un suo ricordo ad `a`: un PG, un PNG, o l'archivio di un'organizzazione di cui fa
    parte. `nome`, `testo`, `ora` = ciò che cambia raccontandolo."""
    r = per_id(db, Ricordo, ricordo_id)
    if r is None or r.portatore_id not in ricordi.suoi(da):
        raise RaccontoNonValido("Si racconta un ricordo proprio.")
    if (perche := ricordi.racconto_vietato(r)) is not None:
        raise RaccontoNonValido(perche)
    if isinstance(a, Regno):
        if a.voce_id not in _organizzazioni(db, da):
            raise RaccontoNonValido(f"Nell'archivio di {OR.nome_org(db, a.voce_id)} deposita solo chi ne fa parte.")
    elif not ricordi.ricorda(a):
        raise RaccontoNonValido("Si racconta a un PG, a un PNG o a un'organizzazione.")
    elif PT.corpo(a) is PT.corpo(da):
        raise RaccontoNonValido("Non ci si racconta le cose da soli.")
    nome = r.nome if nome is None else nome.strip()
    testo = testo.strip() if testo is not None else None
    _parole(nome, testo, ora)
    if testo is not None and testo != ricordi.testo(r.campo, r.valore):
        if not testo and r.campo:
            raise RaccontoNonValido("Scrivi che cosa gli racconti.")
        valore = {"testo": testo} if testo else {}
    else:
        valore = r.valore
    out = ricordi.saputo(
        db, _chi(a), ricordi.ALTRI, presenti.ora_di(db, da if isinstance(a, Regno) else a),
        di={c: getattr(r, c) for c in _COLONNE_DI}, campo=r.campo, grado=r.grado, nome=nome, valore=valore,
        ora=r.vista_fino if ora is None else ora, da_portatore_id=da.portatore_id, origine_id=r.id)
    if isinstance(da, Character):  # D473: raccontare è agire su chi ascolta, che può vivere più avanti
        presenti.tocca(db, da, [a if isinstance(a, Regno) else PT.corpo(a)])
    return out


# ---------------------------------------------------------------- «glielo dici»

def notizia(db: Session, a: Any, dat: Any, campo: str = "", grado: int = visione.ESATTO, *, da: Any = None,
            testo: str | None = None, ora: int | None = None) -> list[Ricordo]:
    """Il Master dice una cosa ad `a` (D592): senza `testo`, com'è adesso, a quel grado. `da` = chi gliela dice, se è
    qualcuno. Lascia solo il ricordo."""
    visione.controlla(dat, campo)
    if not (ricordi.ricorda(a) or isinstance(a, Regno)):
        raise RaccontoNonValido("Una notizia si dà a un PG, a un PNG o a un'organizzazione.")
    if not visione.ESISTE <= grado <= visione.INTERO:
        raise RaccontoNonValido("Una notizia dice almeno che la cosa esiste.")
    testo = (testo or "").strip() or None
    a = PT.corpo(a)
    di, nome, letto = _com_e(db, a, dat, campo, grado)
    if testo is not None:
        letto = {"status" if isinstance(dat, StatusIstanza) else campo: (grado, {"testo": testo})}
    _parole(nome, testo, ora)
    adesso = presenti.ora_di(db, a)
    return [ricordi.saputo(db, _chi(a), ricordi.ALTRI if da is not None else ricordi.MASTER, adesso, di=di, campo=c, grado=g,
                           nome=nome, valore=v, ora=adesso if ora is None else ora,
                           da_portatore_id=da.portatore_id if da is not None else None)
            for c, (g, v) in letto.items()]


def _com_e(db: Session, a: Any, dat: Any, campo: str, grado: int) -> tuple[dict, str, dict[str, tuple[int, dict]]]:
    """(di che cosa è, il nome, {campo: (grado, valore)}) di un dato com'è adesso, con i nomi che chi ascolta conosce; un
    nome che non conosce glielo dice la notizia."""
    nomi = png_nomi.Nomi(db, a)

    def chiama(p: Any) -> str:
        n = nomi(p) if isinstance(p, Npc) else SI.nome_di(p)
        return SI.nome_suo(p) if n == png_nomi.SEGNAPOSTO else n

    if isinstance(dat, visione.NARRATIVO) and grado < visione.MINIMO:  # D596: che c'è, non che cosa
        col, ident, frase = ricordi.esistenza(db, nomi, dat)
        return {col: ident}, frase, {"": (visione.ESISTE, {})}
    if isinstance(dat, Possedimento):  # D595: quella parte, e il nome
        v = luoghi.Vista(db, a)
        letto = v.letto(dat, {campo: grado})
        return {"di_possedimento_id": dat.id}, dat.nome, letto or {campo: (grado, {})}
    if isinstance(dat, visione.Identita):
        altre = ", ".join(chiama(x) for x in PT.tutte(dat.npc) if x is not dat.npc)
        return {"di_portatore_id": dat.npc.portatore_id}, chiama(dat.npc), {
            "": (visione.ESATTO, {"testo": f"È la stessa persona di {altre}."})}
    if isinstance(dat, PngAlias):
        n = db.get(Npc, dat.npc_id)
        return {"di_portatore_id": n.portatore_id}, chiama(n), {
            "": (visione.ESATTO, {"testo": f"Si fa chiamare anche {dat.nome}."})}
    if isinstance(dat, StatusIstanza):
        p = PT.volto(PT.entita(db, dat.portatore_id))
        voce = db.get(Voce, dat.status_id)
        return {"di_portatore_id": p.portatore_id}, chiama(p), {
            "status": (visione.ESATTO, {"righe": [{"id": dat.status_id, "nome": dat.etichetta or voce.nome}]})}
    if PT.e_portatore(dat):
        corpo = PT.corpo(dat)
        cb, _ = PM.carica(db, corpo, cid="x")
        vista = E.Vista({"x": {c: grado if campo in ("", c) else visione.NULLA for c in E.CAMPI_VISTA}},
                        soglia_grave=fasce_vita.per_motore(db))
        letto = {c: v for c, v in ricordi.letto(corpo, cb, vista).items() if v[1].get("righe") != [] or campo}
        return {"di_portatore_id": dat.portatore_id}, chiama(dat), letto or {campo: (grado, {})}
    rif = visione.chiave_api(db, dat, dato_=True)
    nome, nota = ricordi.narrativo(db, a, dat, rif["nome"])
    return {ricordi.DATI[rif["tipo"]]: rif["id"]}, nome, {"": (visione.ESATTO, {"testo": nota} if nota else {})}


# ---------------------------------------------------------------- l'archivio di un'organizzazione

def _archivio_di(db: Session, p: Any, org: Regno) -> None:
    if org.voce_id not in _organizzazioni(db, p):
        raise RaccontoNonValido(f"L'archivio di {OR.nome_org(db, org.voce_id)} lo legge solo chi ne fa parte.")


def _voci(db: Session, org: Regno, p: Any = None) -> list[Ricordo]:
    q = select(Ricordo).where(Ricordo.regno_id == org.voce_id)
    if p is not None:  # D592: chi è indietro non trova ciò che vi sarà depositato dopo
        q = q.where(Ricordo.saputo <= presenti.ora_di(db, p))
    return list(db.scalars(q.order_by(Ricordo.saputo.desc(), Ricordo.id.desc())))


def archivio(db: Session, org: Regno, p: Any = None) -> list[dict]:
    """L'indice dell'archivio come lo scorre `p`, che ne fa parte: il testo solo delle voci che ha già letto, o che ha
    depositato lui. `p` None = il Master, che legge tutto e vede la catena."""
    nomi = png_nomi.Nomi(db, p, master=p is None)
    if p is not None:
        _archivio_di(db, p, org)
        suoi = ricordi.suoi(p)
        lette = set(db.scalars(select(Ricordo.origine_id).where(Ricordo.portatore_id.in_(suoi),
                                                                Ricordo.fonte == ricordi.ARCHIVIO)))
        sue = set(suoi) | {x.portatore_id for x in (PT.tutte(p) if isinstance(p, Npc) else [p])}
    out = []
    for r in _voci(db, org, p):
        letta = p is None or r.id in lette or r.da_portatore_id in sue
        x = {"id": r.id, "nome": r.nome, "campo_nome": ricordi.campo_nome(db, r), "ora": r.ora, "saputo": r.saputo,
             "da": ricordi.chi_e(nomi, PT.entita(db, r.da_portatore_id)), "letta": letta,
             "testo": ricordi.testo(r.campo, r.valore) if letta else None}
        out.append({**x, "catena": ricordi.catena(db, r)} if p is None else x)
    return out


def leggi(db: Session, p: Any, org: Regno, voci: Iterable[int]) -> None:
    """`p` legge quelle voci: ognuna diventa un suo ricordo. Rileggerla non ne aggiunge un altro."""
    da_leggere = {x["id"] for x in archivio(db, org, p) if not x["letta"]}
    voci = set(voci)
    adesso = presenti.ora_di(db, p)
    for r in reversed(_voci(db, org, p)):
        if r.id in voci & da_leggere:
            ricordi.saputo(db, _chi(p), ricordi.ARCHIVIO, adesso, di={c: getattr(r, c) for c in _COLONNE_DI}, campo=r.campo,
                           grado=r.grado, nome=r.nome, valore=r.valore, ora=r.ora, da_portatore_id=r.da_portatore_id,
                           da_regno_id=org.voce_id, origine_id=r.id)


# ---------------------------------------------------------------- per il giocatore

def novita(db: Session, pg: Character) -> list[dict]:
    """Ciò che gli è stato detto, per le novità (app/novita.py): chi parla e di che cosa."""
    nomi = png_nomi.Nomi(db, pg)
    out = []
    for r in db.scalars(select(Ricordo).where(Ricordo.portatore_id == pg.portatore_id, Ricordo.saputo.is_not(None),
                                              Ricordo.fonte != ricordi.ARCHIVIO).order_by(Ricordo.id)):
        da = ricordi.chi_e(nomi, PT.entita(db, r.da_portatore_id))
        out.append({"id": r.id, "nome": f"{f'{da}: ' if da else ''}{r.nome}, {ricordi.campo_nome(db, r).lower()}"})
    return out
