"""Le missioni (D244–D284): tutte le rotte passano da app/missioni.py, l'unico che legge e scrive le tabelle.

Leggono tutti, ognuno ciò che conosce (D250): il Master tutto, il giocatore solo ciò che conosce il PG con cui guarda
(D371, D373: `?pg_id=`, senza il suo primo PG; niente unione; il resto non si manda affatto; D271: solo attraverso i PG, gli immortali). Scrive solo il Master (D246). Il giocatore propone
una missione con una richiesta (D254) e condivide una missione a cui ha accesso (D267, D274).

- `GET /api/missioni`, `GET /api/missioni/{id}`: le missioni (il Master: con partecipazioni, resoconti, chi conosce,
  concessioni, lo storico delle chiuse senza missione e l'ora dell'orologio; il giocatore: lo storico delle sue chiuse
  senza missione, scelta 3906); le offerte di condivisione. `?pg_id=` = ciò che conosce quel PG soltanto (la scheda
  del PG; il Master lo vede come il giocatore);
- `GET /api/missioni/destinatari`: a chi si può offrire una missione (i PG degli altri giocatori, i gruppi e i regni in
  un cui seggio siede un PG del giocatore, D274);
- `PUT /api/missioni/partecipazioni/{pid}/concessioni` (Master): ciò che concede una sola partecipazione (D273);
- `GET /api/missioni/voci` (Master): le voci del catalogo per allegati e ricompense, e ciò che si può concedere
  (scelta 3910);
- `GET /api/missioni/avvisi` (Master): finali scaduti, nessun finale aperto, committenti morti, missioni successive da
  confermare (D248, D249, D259);
- `POST /api/missioni`, `PATCH /api/missioni/{id}`, `DELETE /api/missioni/{id}`: la definizione, con gli allegati;
- `PUT /api/missioni/{id}/concessioni` (Master): ciò che concede finché è aperta (D253, D264);
- `POST /api/missioni/{id}/partecipazioni`: un titolare (PG o gruppo) prende la missione;
  `PATCH /api/missioni/partecipazioni/{pid}` (chi incassa), `DELETE …` (annulla), `POST …/chiudi` (con un finale, e le
  ricompense che arrivano, D262), `POST …/successiva` (la missione successiva: aprirla o scartarla, D259);
- `POST /api/missioni/partecipazioni/{pid}/condividi`, `GET /api/missioni/offerte`, `POST /api/missioni/offerte/{oid}`:
  le offerte fra giocatori (D267; a un gruppo decide il capogruppo, D278);
- `POST /api/missioni/partecipazioni/{pid}/report`: il titolare riferisce al PG committente (D279);
- `POST /api/missioni/{id}/prendi`: il giocatore prende da sé una missione che conosce (D280);
- `POST /api/missioni/{id}/offerte-png` (Master), `POST /api/missioni/offerte-png/{oid}`: la missione offerta a un PG
  da parte di un PNG (D509), accettata («Me la prendo»), rifiutata o ritirata;
- `POST /api/missioni/obiettivi`, `PATCH|DELETE /api/missioni/obiettivi/{oid}`: obiettivi del modello o di una
  partecipazione (spuntare, rivelare, contare);
- `POST /api/missioni/finali`, `PATCH|DELETE /api/missioni/finali/{fid}`: finali, con condizioni, committente,
  ricompense probabili, scadenza, missione successiva;
- `PUT /api/missioni/conoscenza`: un PG, o un gruppo, conosce o non conosce un elemento (D250, D266);
- `POST /api/missioni/proposte`: un giocatore propone una missione per un suo PG (D254); l'esito passa
  dall'unica rotta che applica una decisione, `POST /api/tickets/{id}/decisione`.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import concessioni as CN
from .. import decisioni, ricordi, tempo
from .. import missioni as MS
from .. import regni as RG
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from .journal import _clean_text
from .tickets import _CREATE_LOCK, _chars, _names, _out, check_limits

router = APIRouter(prefix="/api/missioni", tags=["missioni"])
master = [Depends(require_master)]


def _errore(e: Exception) -> HTTPException:
    if isinstance(e, MS.MissioneNonTrovata):
        return HTTPException(404, str(e))
    if isinstance(e, MS.MissioneInConflitto):
        return HTTPException(409, str(e))
    return HTTPException(422, str(e))


ERRORI = (MS.MissioneNonTrovata, MS.MissioneInConflitto, MS.MissioneNonValida)


@router.get("", responses=RISP.forma(RISP.ElencoMissioni))
def elenco(pg_id: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Le missioni che chi chiede conosce e le offerte di condivisione (D267) dei suoi PG, con l'ora dell'orologio
    della campagna (`ora_gioco`, D261: la stessa per tutti). Il Master riceve anche gli avvisi e le partecipazioni
    chiuse di missioni eliminate (`storico`, D263). Con `pg_id` (un PG di chi chiede; il Master: ognuno) solo ciò che
    conosce quel PG: le sue missioni, le sue offerte, la sua storia, come le vede il giocatore (passo 3)."""
    if pg_id is not None:
        try:
            pgs = [MS.pg_di(db, user, pg_id)]
        except ERRORI as e:
            raise _errore(e) from None
        return _maschera(db, user, pgs, {
            "missioni": MS.elenco(db, user, pgs), "offerte": MS.offerte(db, user, pgs),
            "offerte_png": MS.offerte_png(db, user, pgs),
            "storico": MS.storico_per_giocatore(db, user, pgs), "ora_gioco": tempo.ora_di_gioco(db)})
    out = {"missioni": MS.elenco(db, user), "offerte": MS.offerte(db, user),
           "offerte_png": MS.offerte_png(db, user), "ora_gioco": tempo.ora_di_gioco(db)}
    if user.role == "master":
        out["avvisi"] = MS.avvisi(db)
        out["storico"] = MS.storico(db)
    else:  # scelta 3906: il giocatore rilegge le sue chiuse senza missione, con ciò che conosceva
        out["storico"] = MS.storico_per_giocatore(db, user)
    return _maschera(db, user, None, out)


def _maschera(db: Session, user: User, pgs: list | None, out):
    """D489: per il giocatore (e per il Master che guarda con un PG) i regni nascosti che il PG con cui guarda non
    conosce sono «????» (ricompense di reputazione, requisiti, titolari). Il Master senza PG vede tutto."""
    if pgs is None:
        if user.role == "master":
            return out
        pgs = MS.pg_che_guarda(db, user)
    out = RG.maschera(out, RG.ignoti_a(db, pgs))
    # D508: il datore, il committente e ogni PNG con i nomi che il PG che guarda conosce
    from .. import png_nomi
    return png_nomi.Nomi(db, pgs[0]).maschera(out) if pgs else out


@router.get("/avvisi", dependencies=master, responses=RISP.forma(RISP.MissioniAvvisiEsito))
def avvisi(db: Session = Depends(get_db)):
    return {"avvisi": MS.avvisi(db)}


@router.get("/offerte", responses=RISP.forma(RISP.MissioniOfferteEsito))
def offerte(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Le offerte di condivisione (D267): il Master tutte, il giocatore quelle fatte o ricevute dai suoi PG."""
    return {"offerte": MS.offerte(db, user)}


@router.get("/destinatari", responses=RISP.forma(RISP.DestinatariMissione))
def destinatari(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D267, D274: a chi si può offrire una missione: i PG degli altri giocatori (`pg`: id, nome, giocatore) e i
    gruppi (`gruppi`: id, nome). Solo i nomi; il resto lo controlla `…/condividi`."""
    return MS.destinatari(db, user)


@router.get("/voci", dependencies=master, responses=RISP.forma(RISP.MissioniVociEsito))
def voci(db: Session = Depends(get_db)):
    """Scelta 3910: da dove l'editor delle missioni sceglie le voci del catalogo (allegati e ricompense), con ciò che
    il loro tipo dichiara (si dà, in più copie, dura), e ciò che una missione può concedere (D253: abilità e status,
    come per ogni fonte)."""
    return {"voci": MS.voci_per_editor(db), "concedibili": CN.per_editor(db)}


@router.get("/{mid}", responses=RISP.forma(RISP.Missione))
def dettaglio(mid: int, pg_id: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """La missione; con `pg_id` ciò che ne conosce quel PG (D371: si guarda con un PG; senza, il primo di chi
    chiede)."""
    try:
        pgs = [MS.pg_di(db, user, pg_id)] if pg_id is not None else None
        return _maschera(db, user, pgs, MS.dettaglio(db, user, mid, pgs))
    except ERRORI as e:
        raise _errore(e) from None


def _missione_out(db: Session, mid: int | None, **extra) -> dict:
    """La missione per il Master; se non c'è più (D263), solo `extra`."""
    if mid is None:
        return dict(extra)
    return {**MS.per_master(db, MS.missione(db, mid)), **extra}


@router.post("", status_code=201, dependencies=master, responses=RISP.forma(RISP.Missione, 201))
def crea(data: MS.MissioneIn, db: Session = Depends(get_db)):
    try:
        m = MS.crea(db, data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, m.id)


@router.patch("/{mid}", dependencies=master, responses=RISP.forma(RISP.Missione))
def modifica(mid: int, data: MS.MissioneModifica, db: Session = Depends(get_db)):
    try:
        MS.modifica(db, MS.missione(db, mid), data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.delete("/{mid}", status_code=204, dependencies=master)
def elimina(mid: int, db: Session = Depends(get_db)):
    try:
        MS.elimina(db, MS.missione(db, mid))
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()


@router.post("/{mid}/partecipazioni", status_code=201, dependencies=master,
             responses=RISP.forma(RISP.MissioniPartecipazioniNuovoEsito, 201))
def apri(mid: int, data: MS.AperturaIn, db: Session = Depends(get_db)):
    """Un titolare prende la missione: obiettivi e finali modello si copiano nella sua partecipazione."""
    try:
        p = MS.apri(db, MS.missione(db, mid), data.titolare, data.incassano)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid, partecipazione_id=p.id)


class PartecipazioneModifica(BaseModel):
    """Chi incassa (D251, solo per un gruppo): i membri all'apertura o alla chiusura; null = da scegliere."""
    model_config = ConfigDict(extra="forbid")
    incassano: Literal["apertura", "chiusura"] | None


@router.patch("/partecipazioni/{pid}", dependencies=master, responses=RISP.forma(RISP.Missione))
def modifica_partecipazione(pid: int, data: PartecipazioneModifica, db: Session = Depends(get_db)):
    try:
        p = MS.partecipazione(db, pid)
        MS.modifica_partecipazione(db, p, data.incassano)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, p.missione_id)


@router.delete("/partecipazioni/{pid}", dependencies=master, responses=RISP.forma(RISP.Missione))
def annulla(pid: int, db: Session = Depends(get_db)):
    try:
        p = MS.partecipazione(db, pid)
        mid = p.missione_id
        MS.annulla(db, p)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.post("/partecipazioni/{pid}/chiudi", dependencies=master, responses=RISP.forma(RISP.EsitoChiusura))
def chiudi(pid: int, data: MS.ChiusuraIn, db: Session = Depends(get_db)):
    """La partecipazione si chiude con un finale le cui condizioni sono spuntate (D247), con le ricompense vere (D252)
    che arrivano davvero (D262: `consegne`). `note` dice delle consegne e della missione successiva proposta
    (`successiva`: {id, titolo}, da confermare con `…/successiva`, D259). `reputazione` (D335, scelta 4281): i cambi di
    reputazione della chiusura, come nel resoconto ({verso, da, valore, a: [{pg, bersaglio, valore, fascia}], note})."""
    try:
        p = MS.partecipazione(db, pid)
        esito = MS.chiudi(db, p, data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, p.missione_id, **esito)


@router.post("/partecipazioni/{pid}/successiva", dependencies=master,
             responses=RISP.forma(RISP.MissioniPartecipazioniSuccessivaNuovoEsito))
def successiva(pid: int, data: MS.SuccessivaIn, db: Session = Depends(get_db)):
    """D259: il Master apre la missione successiva proposta dal finale raggiunto (per lo stesso titolare) o la scarta.
    Ritorna la missione successiva (con `partecipazione_id`, se aperta)."""
    try:
        p = MS.partecipazione(db, pid)
        nuova = MS._successiva_pendente(db, p)
        q = MS.successiva(db, p, data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, nuova.id, partecipazione_id=q.id if q is not None else None)


@router.put("/{mid}/concessioni", dependencies=master, responses=RISP.forma(RISP.ConNota))
def concessioni(mid: int, data: MS.ConcessioniIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D253, D264: ciò che la missione concede finché una partecipazione è aperta (le concessioni, sempre vincolate,
    e i bonus da cui nascono le passive). `note` dice che cosa è successo a chi la detiene già."""
    try:
        note = MS.imposta_concessioni(db, MS.missione(db, mid), data, applicata_da=user.id)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid, note=note)


@router.put("/partecipazioni/{pid}/concessioni", dependencies=master,
            responses=RISP.forma(RISP.MissioniPartecipazioniConcessioniScrittoEsito))
def concessioni_partecipazione(pid: int, data: MS.ConcessioniIn, user: User = Depends(current_user),
                               db: Session = Depends(get_db)):
    """D273: ciò che una sola partecipazione concede finché è aperta (per i suoi titolari soltanto), con le stesse
    righe e gli stessi bonus di `PUT /api/missioni/{id}/concessioni`. `note` dice che cosa è successo a chi la tiene."""
    try:
        p = MS.partecipazione(db, pid)
        note = MS.imposta_concessioni_partecipazione(db, p, data, applicata_da=user.id)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, p.missione_id, partecipazione_id=p.id, note=note)


@router.post("/partecipazioni/{pid}/condividi", status_code=201, responses=RISP.forma(RISP.OffertaMissione, 201))
def condividi(pid: int, data: MS.CondivisioneIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D267, D274: chi ha accesso alla missione (un PG titolare, membro del gruppo titolare o committente di un
    finale) la offre al PG di un altro giocatore o a un gruppo, con il suo progresso o da capo. Ritorna l'offerta."""
    try:
        o = MS.condividi(db, user, MS.partecipazione(db, pid), data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return MS._offerta_api(db, o)


@router.post("/partecipazioni/{pid}/report", status_code=201,
             responses=RISP.forma(RISP.MissioniPartecipazioniReportNuovoEsito, 201))
def report(pid: int, data: MS.ReportIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D279: il PG che tiene la partecipazione riferisce al PG committente di un suo finale (la fotografia degli
    obiettivi che conosce, adesso, e una nota). Ritorna la missione come la vede chi lo manda, con `report_id`."""
    try:
        p = MS.partecipazione(db, pid)
        r = MS.manda_report(db, user, p, data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return {**MS.dettaglio(db, user, p.missione_id), "report_id": r.id}


@router.post("/{mid}/prendi", status_code=201, responses=RISP.forma(RISP.MissioniPrendiNuovoEsito, 201))
def prendi(mid: int, data: MS.PresaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D280: il giocatore prende da sé una missione che conosce (una taglia affissa), per il suo PG o per il suo gruppo
    (D278: lo decide il capogruppo), entro i limiti della missione. Ritorna la missione come la vede lui, con
    `partecipazione_id`."""
    try:
        p = MS.prendi(db, user, MS.missione(db, mid), data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return {**MS.dettaglio(db, user, mid), "partecipazione_id": p.id}


@router.post("/{mid}/offerte-png", status_code=201, dependencies=master,
             responses=RISP.forma(RISP.MissioniOffertePngNuovoEsito, 201))
def offri_da_png(mid: int, data: MS.OffertaPngIn, db: Session = Depends(get_db)):
    """D509: il Master offre la missione a un PG da parte di un PNG (lo stato «offerta a»). Il PG la conosce finché è
    aperta e la trova fra le Offerte. Ritorna la missione per il Master, con `offerta_png_id`."""
    try:
        o = MS.offri_da_png(db, MS.missione(db, mid), data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid, offerta_png_id=o.id)


class DecisioneOffertaPngIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    esito: Literal["accetta", "rifiuta", "ritira"]
    per_gruppo: bool = False  # «accetta»: per il gruppo del PG, come «Me la prendo» (D278, D280)


@router.post("/offerte-png/{oid}", responses=RISP.forma(RISP.OffertaPng))
def decidi_offerta_png(oid: int, data: DecisioneOffertaPngIn, user: User = Depends(current_user),
                       db: Session = Depends(get_db)):
    """D509: il giocatore del PG accetta (la prende come «Me la prendo», D280, con i suoi limiti) o rifiuta (esce
    dalle sue Offerte, il Master vede il rifiuto); il Master ritira. Ritorna l'offerta."""
    try:
        o = MS._offerta_png(db, oid)
        if data.esito == "accetta":
            MS.accetta_offerta_png(db, user, o, data.per_gruppo)
        elif data.esito == "rifiuta":
            MS.rifiuta_offerta_png(db, user, o)
        else:
            MS.ritira_offerta_png(db, user, o)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return MS._offerta_png_api(db, o)


class DecisioneOffertaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    esito: Literal["accetta", "rifiuta", "ritira"]


@router.post("/offerte/{oid}", responses=RISP.forma(RISP.OffertaMissione))
def decidi_offerta(oid: int, data: DecisioneOffertaIn, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    """D267, D274: il giocatore del PG che riceve l'offerta (per un gruppo: un giocatore che vi ha un PG) la accetta
    (nasce la partecipazione) o la rifiuta; chi l'ha fatta la ritira. Il Master può tutto. Ritorna l'offerta."""
    try:
        o = MS._offerta(db, oid)
        {"accetta": MS.accetta_offerta, "rifiuta": MS.rifiuta_offerta, "ritira": MS.ritira_offerta}[data.esito](
            db, user, o)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return MS._offerta_api(db, o)


def _mid_di(db: Session, el) -> int:
    return el.missione_id if el.missione_id is not None else MS.partecipazione(db, el.partecipazione_id).missione_id


@router.post("/obiettivi", status_code=201, dependencies=master,
             responses=RISP.forma(RISP.MissioniObiettiviNuovoEsito, 201))
def aggiungi_obiettivo(data: MS.ObiettivoIn, db: Session = Depends(get_db)):
    try:
        o = MS.aggiungi_obiettivo(db, data)
        mid = _mid_di(db, o)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid, obiettivo_id=o.id)


@router.patch("/obiettivi/{oid}", dependencies=master, responses=RISP.forma(RISP.Missione))
def modifica_obiettivo(oid: int, data: MS.ObiettivoModifica, db: Session = Depends(get_db)):
    try:
        o = MS.modifica_obiettivo(db, MS.obiettivo(db, oid), data)
        mid = _mid_di(db, o)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.delete("/obiettivi/{oid}", dependencies=master, responses=RISP.forma(RISP.Missione))
def elimina_obiettivo(oid: int, db: Session = Depends(get_db)):
    try:
        o = MS.obiettivo(db, oid)
        mid = _mid_di(db, o)
        MS.elimina_obiettivo(db, o)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.post("/finali", status_code=201, dependencies=master,
             responses=RISP.forma(RISP.MissioniFinaliNuovoEsito, 201))
def aggiungi_finale(data: MS.FinaleIn, db: Session = Depends(get_db)):
    try:
        f = MS.aggiungi_finale(db, data)
        mid = _mid_di(db, f)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid, finale_id=f.id)


@router.patch("/finali/{fid}", dependencies=master, responses=RISP.forma(RISP.Missione))
def modifica_finale(fid: int, data: MS.FinaleModifica, db: Session = Depends(get_db)):
    try:
        f = MS.modifica_finale(db, MS.finale(db, fid), data)
        mid = _mid_di(db, f)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.delete("/finali/{fid}", dependencies=master, responses=RISP.forma(RISP.Missione))
def elimina_finale(fid: int, db: Session = Depends(get_db)):
    try:
        f = MS.finale(db, fid)
        mid = _mid_di(db, f)
        MS.elimina_finale(db, f)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.put("/conoscenza", dependencies=master, responses=RISP.forma(RISP.Missione))
def conoscenza(data: MS.ConoscenzaIn, db: Session = Depends(get_db)):
    """Il PG conosce (vero) o non conosce (falso) l'elemento; null = la regola di partenza (D250)."""
    try:
        oss, el = MS.imposta_conoscenza(db, data)
        if data.conosce:  # D587: il PG lo viene a sapere adesso
            ricordi.mostrato(db, oss, el)
        if data.missione_id is not None:
            mid = data.missione_id
        else:
            el = MS.obiettivo(db, data.obiettivo_id) if data.obiettivo_id is not None else MS.finale(db, data.finale_id)
            mid = _mid_di(db, el)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


class PropostaIn(MS.ContenutoMissione):
    motivazione: str = Field("", max_length=2000)


@router.post("/proposte", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def proponi(data: PropostaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Un giocatore propone una missione per un suo PG (D254): una richiesta di decisione `missione`."""
    contenuto = data.model_dump(mode="json", exclude={"motivazione"})
    with _CREATE_LOCK:
        if user.role != "master":
            check_limits(db, user)
        try:
            tk = MS.proponi(db, user, contenuto, _clean_text(data.motivazione).strip())
        except MS.NonPermesso:
            raise HTTPException(404, "Personaggio non trovato.") from None
        except (decisioni.DecisioneNonValida, MS.MissioneNonValida) as ex:
            raise HTTPException(422, str(ex)) from None
        db.commit()
        return _out(tk, _names(db), _chars(db), user)


class PassoFattoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    nota: str = Field("", max_length=2000)


@router.post("/obiettivi/{oid}/fatto", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def passo_fatto(oid: int, data: PassoFattoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D558: il giocatore dice fatto un passo della missione che il suo PG tiene: una richiesta di decisione
    `passo_missione`. Se il Master accetta, il passo si spunta."""
    with _CREATE_LOCK:
        if user.role != "master":
            check_limits(db, user)
        try:
            tk = MS.proponi_passo(db, user, oid, data.pg_id, _clean_text(data.nota).strip())
        except ERRORI as e:
            raise _errore(e) from None
        db.commit()
        return _out(tk, _names(db), _chars(db), user)
