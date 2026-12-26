"""La sezione Economia (D609, D610, D620–D623; app/scambi.py). Comporre uno scambio e vederne l'anteprima passa
dalle offerte al prezzo (`/api/offerte`, D619); qui sta ciò che si legge e l'annullamento.

- `GET /api/economia/registro?pg_id=&limit=` → {scambi, movimenti}: il Master vede tutto (o solo ciò che tocca un
  PG), il giocatore ciò che tocca i suoi PG (D609). Ogni scambio dice se chi legge lo può annullare, e perché no.
- `POST /api/economia/scambi/{id}/annulla` → l'annullamento (uno scambio) e le note. 422 con il motivo se non è più
  l'ultimo di quel luogo e di quegli oggetti, 403 se chi chiede non decide per tutte e due le parti (D620).
- `GET /api/economia/merce?tipo=&id=&pg_id=` → ciò che una parte può dare in uno scambio, e la sua ricchezza per chi
  decide per lei. Il giocatore: tutto dei suoi PG; di un PNG che il suo PG (`pg_id`) conosce, la borsa (D622).
- `GET /api/economia/ricchezza?tipo=&id=` → il valore di ciò che un portatore ha (D610); il giocatore solo dei suoi PG.
- `GET /api/economia/guadagno?tipo=&id=` → le voci del guadagno di un portatore (D610), con gli scambi da cui vengono e
  il costo di ciò che ha; il giocatore solo dei suoi PG, il Master di tutti.
- `GET /api/economia/guadagno/punti?tipo=&id=` → per ogni abilità passiva che legge una voce del guadagno (D634): la
  forza che ne viene adesso e a quanto la voce deve arrivare per il punto dopo.
- `GET /api/economia/luoghi` → i luoghi fra cui il Master sceglie quello di uno scambio (D605).
- **Le scadenze** (D612, D624–D627; app/scadenze.py): i pagamenti che scattano sull'orologio.
  `GET /api/economia/scadenze?pg_id=` → {ora_gioco, scadenze}: il Master tutte (o quelle che toccano un PG), il
  giocatore quelle che toccano i suoi PG. Solo il Master: `POST /api/economia/scadenze` {testo, da, a, oggetto_id,
  quantita, residuo, ogni_s, prossima_ora | tra_s} (`da`, `a` = {tipo: pg | npc | creatura | luogo, id}; vuoto = il
  mondo), `PATCH /api/economia/scadenze/{id}` (i campi inviati; `attivo` la ferma e la riprende),
  `DELETE /api/economia/scadenze/{id}` (la chiude: ciò che ha pagato resta nel registro),
  `POST /api/economia/scadenze/{id}/registra` → {scadenza, scatti, pagamento}: passa ciò che si deve per gli scatti
  che aspettano; ciò che non passa diventa una richiesta (D624).
- `GET /api/economia/arretrati/{ticket_id}/opere` → solo il Master: le opere che chi paga può dare al posto dell'oggetto
  dovuto, da indicare accettando la richiesta con modifiche (D683).
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import catalogo, dopo_scambio, offerte as OF
from .. import inneschi as IN
from .. import png_nomi, prezzi, rotte, scambi, scambio_visto, visione
from .. import lettura_guadagno as LG
from .. import registro as RG
from .. import scadenze as SC
from .. import portatore as PT
from .. import risposte as RISP
from ..accesso import e_suo, ids_suoi, pg_visibile
from ..auth import current_user, require_master
from ..db import get_db
from ..errors import inviati
from ..models import Character, Npc, Possedimento, Scambio, Ticket, User
from .offerte import _errore, _png_visibili

router = APIRouter(prefix="/api/economia", tags=["economia"])
TipoParte = Literal["pg", "npc", "creatura"]


def _portatori(db: Session, pg_ids: list[int]) -> set[int]:
    return set(db.scalars(select(Character.portatore_id).where(Character.id.in_(pg_ids)))) if pg_ids else set()


def _maschera(db: Session, user: User, x, pg: Character | None, png: list):
    """D508: i nomi dei PNG come li conosce il PG del giocatore, anche dentro i testi."""
    if user.role == "master" or pg is None:
        return x
    return png_nomi.Nomi(db, pg).maschera(x, testi=png)


def _scambi_visti(db: Session, user: User, x: list[dict], pg: Character | None) -> list[dict]:
    """Gli scambi del registro come li legge chi chiede: il giocatore, con ciò che il suo PG conosce (D640)."""
    if user.role == "master" or not x:
        return x
    lettore = png_nomi.Nomi(db, pg).lettore or visione.Lettore(db)
    return [scambio_visto.scambio(db, user, lettore, s) for s in x]


def _png_di(db: Session, x: dict) -> list:
    ids = {p["id"] for s in x.get("scambi", [x]) for p in (s.get("agisce"), s.get("controparte"))
           if p is not None and p["tipo"] == "npc"}
    return [n for n in (db.get(Npc, i) for i in ids) if n is not None]


@router.get("/registro", responses=RISP.forma(RISP.Registro))
def registro(pg_id: int | None = Query(None), limit: int = Query(60, ge=1, le=200),
             user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg = pg_visibile(db, user, pg_id) if pg_id is not None else None
    if user.role == "master":
        portatori = {pg.portatore_id} if pg is not None else None
    else:
        suoi = ids_suoi(db, user)
        if pg is not None and pg.id not in suoi:
            raise HTTPException(404, "Personaggio non trovato.")
        portatori = _portatori(db, [pg.id] if pg is not None else suoi)
        pg = pg or (db.get(Character, suoi[0]) if suoi else None)
    out = scambi.registro_per(db, user, portatori, limite=limit)
    out["scambi"] = _scambi_visti(db, user, out["scambi"], pg)
    return _maschera(db, user, out, pg, _png_di(db, out))


def _scambio(db: Session, user: User, sid: int) -> Scambio:
    """Lo scambio, se chi chiede lo vede: il giocatore solo quelli dei suoi PG (D609)."""
    s = db.get(Scambio, sid)
    if s is not None and user.role != "master":
        suoi = _portatori(db, ids_suoi(db, user))
        if s.agisce_portatore_id not in suoi and s.controparte_portatore_id not in suoi:
            s = None
    if s is None:
        raise HTTPException(404, "Scambio non trovato.")
    return s


@router.post("/scambi/{sid}/annulla", responses=RISP.forma(RISP.AnnullamentoEsito))
def annulla(sid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _scambio(db, user, sid)
    try:
        nuovo, note = scambi.annulla(db, user, s)
    except OF.ERRORI as e:
        db.rollback()
        raise _errore(e) from None
    db.commit()
    x = scambi.scambio_out(db, user, nuovo)
    pg = next((p for p in (PT.entita(db, nuovo.agisce_portatore_id), PT.entita(db, nuovo.controparte_portatore_id))
               if isinstance(p, Character) and p.owner_id == user.id), None)
    x = _scambi_visti(db, user, [x], pg)[0]
    return _maschera(db, user, {"scambio": x, "note": note}, pg, _png_di(db, x))


def _parte(db: Session, tipo: str, ident: int) -> PT.Portatore:
    p = PT.prendi(db, tipo, ident)
    if p is None:
        raise HTTPException(404, "Non trovato.")
    return p


@router.get("/merce", responses=RISP.forma(RISP.Merce))
def merce(tipo: TipoParte, id: int, pg_id: int | None = Query(None), user: User = Depends(current_user),
          db: Session = Depends(get_db)):
    p = _parte(db, tipo, id)
    decide = OF._decide(user, p)
    if not decide:
        # D622: di un PNG che il suo PG conosce il giocatore vede la borsa; di nessun altro
        if not isinstance(p, Npc) or pg_id is None:
            raise HTTPException(404, "Non trovato.")
        pg = pg_visibile(db, user, pg_id)
        if not e_suo(user, pg) or p.id not in _png_visibili(db, user, pg.id):
            raise HTTPException(404, "Non trovato.")
    return {"voci": scambi.merce_di(db, p, tutto=decide),
            "ricchezza": scambi.ricchezza_out(db, p) if decide else None}


@router.get("/ricchezza", responses=RISP.forma(RISP.Ricchezza))
def ricchezza(tipo: TipoParte, id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = _parte(db, tipo, id)
    if not OF._decide(user, p):
        raise HTTPException(404, "Non trovato.")
    return scambi.ricchezza_out(db, p)


def _fatto(db: Session, p: PT.Portatore, f: dict) -> dict:
    """Un fatto del guadagno da leggere: con chi, che cosa si è mosso e perché."""
    mm, mio = f.pop("movimenti"), p.portatore_id
    s = db.get(Scambio, f["scambio_id"]) if f["scambio_id"] is not None else None
    ids = ([s.agisce_portatore_id, s.controparte_portatore_id] if s is not None
           else [mm[0].da_portatore_id, mm[0].a_portatore_id])
    altri = [x for x in (PT.entita(db, i) for i in ids if i is not None)
             if x is not None and PT.corpo(x).portatore_id != mio]
    return {**f, "causa_nome": RG.NOMI_CAUSE[mm[0].causa],
            "controparte": OF._parte_out(altri[0]) if altri else None,
            "cose": [{"oggetto_id": m.oggetto_id, "nome": catalogo.nome(db, m.oggetto_id) or "", "quantita": m.quantita,
                      "ricevuto": m.a_portatore_id == mio} for m in mm]}


@router.get("/guadagno", responses=RISP.forma(RISP.Guadagno))
def guadagno(tipo: TipoParte, id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = _parte(db, tipo, id)
    if not OF._decide(user, p):
        raise HTTPException(404, "Non trovato.")  # D609: i guadagni di un PNG li vede solo il Master
    out = LG.lettura(db, p)
    corpo = PT.corpo(p)
    out["fatti"] = [_fatto(db, corpo, f) for f in out["fatti"]]
    png = [db.get(Npc, i) for i in {f["controparte"]["id"] for f in out["fatti"]
                                    if f["controparte"] is not None and f["controparte"]["tipo"] == "npc"}]
    return _maschera(db, user, out, p if isinstance(p, Character) else None, png)


@router.get("/guadagno/punti", responses=RISP.forma(list[RISP.PuntoGuadagno]))
def punti_del_guadagno(tipo: TipoParte, id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """La forza che il guadagno dà a un portatore e quanto manca al prossimo punto; chi lo legge è chi legge il guadagno."""
    p = _parte(db, tipo, id)
    if not OF._decide(user, p):
        raise HTTPException(404, "Non trovato.")
    return dopo_scambio.punti(db, p)


@router.get("/luoghi", responses=RISP.forma(list[RISP.LuogoScambio]))
def luoghi(_: User = Depends(require_master), db: Session = Depends(get_db)):
    out = []
    for p in db.scalars(select(Possedimento).order_by(Possedimento.nome)):
        rid = prezzi.regno_del_luogo(db, p)
        out.append({"id": p.id, "nome": p.nome, "regno": catalogo.nome(db, rid) if rid is not None else None})
    return out


# ---------------------------------------------------------------- le scadenze (D612, D624–D627)

class ParteScadenzaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: SC.TipoParte
    id: int


class ScadenzaDati(BaseModel):
    model_config = ConfigDict(extra="forbid")
    testo: str | None = Field(None, max_length=IN.TESTO_MAX)
    da: ParteScadenzaIn | None = None  # vuoto = il mondo (D605)
    a: ParteScadenzaIn | None = None
    oggetto_id: int | None = None  # vuoto = monete, per un importo nella moneta di conto
    quantita: float | None = Field(None, gt=0, le=IN.VALORE_MAX)
    residuo: float | None = Field(None, ge=0, le=IN.VALORE_MAX)
    ogni_s: int | None = Field(None, ge=1)
    prossima_ora: int | None = Field(None, ge=0)


class ScadenzaIn(ScadenzaDati):
    quantita: float = Field(gt=0, le=IN.VALORE_MAX)
    tra_s: int | None = Field(None, ge=0)


class ScadenzaModifica(ScadenzaDati):
    attivo: bool | None = None


def _fai(db: Session, fn, *args, **kw):
    try:
        return rotte.fai((IN.InnescoNonValido, SC.NonPagato), fn, *args, conflitti=(IN.InnescoConflitto,), **kw)
    except Exception:
        db.rollback()
        raise


@router.get("/scadenze", responses=RISP.forma(RISP.Scadenze))
def scadenze(pg_id: int | None = Query(None), user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg = pg_visibile(db, user, pg_id) if pg_id is not None else None
    if user.role == "master":
        portatori = {pg.portatore_id} if pg is not None else None
    else:
        suoi = ids_suoi(db, user)
        if pg is not None and pg.id not in suoi:
            raise HTTPException(404, "Personaggio non trovato.")
        portatori = _portatori(db, [pg.id] if pg is not None else suoi)
        pg = pg or (db.get(Character, suoi[0]) if suoi else None)
    voci = [SC.scadenza_out(db, i) for i in SC.elenco_per(db, portatori)]
    return _maschera(db, user, {"ora_gioco": IN._adesso(db), "scadenze": voci}, pg, SC.png_di(db, voci))


@router.post("/scadenze", status_code=201, responses=RISP.forma(RISP.Scadenza, 201))
def crea_scadenza(data: ScadenzaIn, _: User = Depends(require_master), db: Session = Depends(get_db)):
    campi = data.model_dump()
    campi["testo"] = campi["testo"] or ""
    i = _fai(db, IN.crea, db, azione=SC.AZIONE, proprietario={"tipo": IN.MONDO}, **campi)
    db.commit()
    return SC.scadenza_out(db, i)


@router.patch("/scadenze/{iid}", responses=RISP.forma(RISP.Scadenza))
def modifica_scadenza(iid: int, data: ScadenzaModifica, _: User = Depends(require_master),
                      db: Session = Depends(get_db)):
    campi = inviati(data)
    if "quantita" in campi and campi["quantita"] is None:
        raise HTTPException(422, "Un pagamento dice quanto per volta.")
    _fai(db, SC.scadenza, db, iid)
    i = _fai(db, IN.modifica, db, iid, **campi)
    db.commit()
    return SC.scadenza_out(db, i)


@router.delete("/scadenze/{iid}", status_code=204)
def chiudi_scadenza(iid: int, _: User = Depends(require_master), db: Session = Depends(get_db)):
    _fai(db, SC.scadenza, db, iid)
    _fai(db, IN.elimina, db, iid)
    db.commit()


@router.post("/scadenze/{iid}/registra", responses=RISP.forma(RISP.ScadenzaRegistrata))
def registra_scadenza(iid: int, _: User = Depends(require_master), db: Session = Depends(get_db)):
    _fai(db, SC.scadenza, db, iid)
    out = _fai(db, IN.registra, db, iid)
    db.commit()
    return {"scadenza": SC.scadenza_out(db, IN.innesco(db, iid)), "scatti": out["scatti"],
            "pagamento": out["pagamento"]}


@router.get("/arretrati/{tid}/opere", responses=RISP.forma(list[RISP.OperaAlPosto]))
def opere_per_l_arretrato(tid: int, _: User = Depends(require_master), db: Session = Depends(get_db)):
    t = db.get(Ticket, tid)
    if t is None or t.decisione_tipo != SC.TIPO_DECISIONE:
        raise HTTPException(404, "Richiesta non trovata.")
    return SC.opere_per(db, t)
