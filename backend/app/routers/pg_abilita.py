"""Le abilità dei personaggi (passo 7b; D1, D2, D20, D32). Solo Master.

Il Master dà a un PG o a un PNG un'abilità del catalogo, la toglie, ne corregge grado, percentuale e cicli chiusi,
apre un ramo, fa nascere una nuova istanza di un'abilità già conosciuta («torna ai fondamentali», D62) e aggiunge
direttamente una variante o una specializzazione (l'abilità che un ciclo chiuso concede, D112). Tutto passa da app/pg_abilita.py, il solo
punto che scrive le istanze e le particolarità: le stesse funzioni che dal passo 7d useranno le richieste di decisione.

Tutto si indica per id: il portatore, l'abilità del catalogo, l'istanza, la particolarità. Solo dentro la meccanica
di una particolarità si accettano ancora i nomi dei tipi di danno e degli status, come li scrive l'editor delle
meccaniche: diventano riferimenti in un punto solo (`abilita.mech_da_nomi`).

**Aprire un ramo** è dare al personaggio un'abilità che nel catalogo deriva da una che conosce già: l'istanza nasce
sotto quella della skill madre. Non c'è una rotta a parte.

Il giocatore non ha rotte qui: le abilità del suo PG gli arrivano con la scheda (`GET /api/characters/{id}`, campo
`abilita`). Le usa in scontro e da «Usa abilità» (routers/scontri.py, routers/ability_use.py), e da lì torna ai
fondamentali per il suo PG (`POST /api/characters/{id}/abilita/{istanza_id}/riapprendi`).

**Livello concesso e progresso personale (D81).** Un'abilità che una fonte concede in modo vincolato compare con il
livello concesso (`livello_concesso`) e, a parte, con il progresso del personaggio (`personale`). Il livello concesso
non si corregge da qui (si cambia nella concessione): grado e percentuale si alzano sull'istanza personale, che nasce
al primo uso oppure quando il Master la apre (`POST /istanze/{id}/personale`).

**Il progresso (D89).** `PATCH /istanze/{id}` resta la correzione a mano di grado e percentuale. Per **dare un
avanzamento** c'è `POST /istanze/{id}/avanza` con i punti percentuali: si scrivono sull'istanza personale con il
cambio fra il grado a cui il personaggio agisce e il suo grado reale (amplificati in un prestito, ridotti in un
blocco, moltiplicati per il progresso dei rami se discende da un'abilità bloccata). Varianti e specializzazioni
nascono solo sull'istanza personale: sul livello concesso sono rifiutate.

Passo 7c: lo **storico d'uso** di un'istanza (D2), l'uso registrato a mano dal Master (per un PNG, o per ciò che si
gioca a voce) e la correzione dell'overcast dopo il lancio (D30). Scrive tutto app/uso.py.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from .. import portatore as PT
from .. import modificatori as MOD
from .. import pg_abilita as PA
from .. import uso as USO
from .. import richieste_abilita as RA
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from .abilita import AbilitaIn

router = APIRouter(prefix="/api/abilita", tags=["abilita dei personaggi"], dependencies=[Depends(require_master)])

Tipo = Literal["pg", "npc", "creatura"]


class DaiIn(BaseModel):
    """`abilita_id` = l'abilità del catalogo. Se è un ramo di una skill che il personaggio conosce, si apre il ramo."""
    model_config = ConfigDict(extra="forbid")
    abilita_id: int
    grado: int = Field(1, ge=1, le=99)
    pct: float = Field(0, ge=0, le=100, allow_inf_nan=False)


class ImpostaIn(BaseModel):
    """Cambiano solo i campi presenti."""
    model_config = ConfigDict(extra="forbid")
    grado: int | None = Field(None, ge=1, le=99)
    pct: float | None = Field(None, ge=0, le=100, allow_inf_nan=False)
    cicli_chiusi: int | None = Field(None, ge=0, le=PA.CICLI_MAX)


class AvanzaIn(BaseModel):
    """`punti` = l'avanzamento che il Master dà, in punti percentuali (5 = «+5%»)."""
    model_config = ConfigDict(extra="forbid")
    punti: float = Field(gt=0, le=PA.PUNTI_MAX, allow_inf_nan=False)


class VarianteIn(BaseModel):
    """**La variante è una fonte** (D113): concede un'abilità del catalogo. Una sola fra `abilita_id` (un'abilità
    passiva o attiva del catalogo), `nuova` (quella da creare, con il corpo di `POST /api/abilita`) e `mech` (ciò che
    la variante **aggiunge** alla base: solo `effetti`, `interazioni`, `rider`, `etichette`; nasce l'abilità passiva
    `nome`, che vale usando questa abilità). `contesto_dio` solo per i miracoli."""
    model_config = ConfigDict(extra="forbid")
    mech: dict[str, Any] | None = None
    nome: str | None = Field(None, max_length=120)
    abilita_id: int | None = None
    nuova: AbilitaIn | None = None
    contesto_dio: str | None = Field(None, max_length=PA.MAX_CONTESTO)

    @model_validator(mode="after")
    def _una_sola(self):
        if sum(x is not None for x in (self.mech, self.abilita_id, self.nuova)) != 1:
            raise ValueError("indica l'abilità del catalogo (abilita_id), quella da creare (nuova) oppure ciò che la "
                             "variante aggiunge (mech): una sola")
        return self


class SpecializzazioneIn(BaseModel):
    """**Che cosa la specializzazione concede** (D112): `abilita_id` = un'abilità passiva o attiva del catalogo,
    oppure `nuova` = quella da creare adesso, **con lo stesso corpo di `POST /api/abilita`** (tipo `passiva` o
    `attiva`, nome, descrizione, mech, modificatori, vale_usando_id, flags…). Una delle due. `contesto_dio` solo per
    i miracoli."""
    model_config = ConfigDict(extra="forbid")
    abilita_id: int | None = None
    nuova: AbilitaIn | None = None
    contesto_dio: str | None = Field(None, max_length=PA.MAX_CONTESTO)

    @model_validator(mode="after")
    def _una_sola(self):
        if (self.abilita_id is None) == (self.nuova is None):
            raise ValueError("indica l'abilità del catalogo (abilita_id) oppure quella da creare (nuova)")
        return self


class ParticolaritaModifica(BaseModel):
    """Solo per una variante: `mech` e `contesto_dio` (`null` lo svuota). Una specializzazione non si corregge: si
    toglie."""
    model_config = ConfigDict(extra="forbid")
    mech: dict[str, Any] | None = None
    contesto_dio: str | None = Field(None, max_length=PA.MAX_CONTESTO)


class UsoIn(BaseModel):
    """Un uso registrato a mano: `nodi` = il paradigma (D10), vuoto = predefinito; `esito` = ciò che è successo."""
    model_config = ConfigDict(extra="forbid")
    nodi: list[int] = Field(default_factory=list, max_length=USO.MAX_NODI)
    esito: str = Field("", max_length=USO.MAX_ESITO)


class OvercastIn(BaseModel):
    """La correzione del Master di un uso: l'overcast (D30) e/o se il backlash è avvenuto (D391: vero, falso, o
    null = non si sa). Un campo non mandato non cambia."""
    model_config = ConfigDict(extra="forbid")
    overcast: bool | None = None
    backlash_avvenuto: bool | None = None
    # D438: il livello richiesto di un uso improvvisato, corretto dal Master dopo il lancio (rifà scarto e backlash)
    livello_lancio: int | None = Field(None, ge=1, le=10000)


def _portatore(db: Session, tipo: str, pid: int):
    p = PT.corpo(PT.prendi(db, tipo, pid))
    if p is None:
        raise HTTPException(404, "Personaggio non trovato.")
    return p


def _istanza(db: Session, iid: int):
    r = PA.istanza(db, iid)
    p = PA.portatore_di(db, r) if r is not None else None
    if r is None or p is None:
        raise HTTPException(404, "Il personaggio non conosce questa abilità.")
    return r, p


def _particolarita(db: Session, pid: int):
    part = PA.particolarita(db, pid)
    if part is None:
        raise HTTPException(404, "Particolarità non trovata.")
    r = PA.istanza_di(db, part)
    return part, r, PA.portatore_di(db, r)


def _conosciute(db: Session, p, **extra) -> dict:
    # queste rotte sono del Master: legge anche il nome di uno status nascosto nella spiegazione di una potenza
    return {**extra, "portatore": {**PA.chiave_di(p), "nome": p.name}, "abilita": PA.di(db, p, nascosti=True)}


def _in_attesa(db: Session, r) -> int | None:
    t = RA.specializzazione_in_attesa(db, r)
    return t.id if t is not None else None


def _nata(db: Session, r, prima: int | None):
    """La richiesta di specializzazione nata adesso per l'istanza (D139: la apre app/pg_abilita.py, qualunque sia la
    via), o None se c'era già o non è il momento."""
    t = RA.specializzazione_in_attesa(db, r)
    return t if t is not None and t.id != prima else None


@router.get("/portatori/{tipo}/{pid}", responses=RISP.forma(RISP.Conosciute))
def conosciute(tipo: Tipo, pid: int, db: Session = Depends(get_db)):
    """Le abilità che il personaggio conosce: l'albero, con l'abilità effettiva di ogni nodo (base più particolarità)."""
    return _conosciute(db, _portatore(db, tipo, pid))


@router.post("/portatori/{tipo}/{pid}", status_code=201, responses=RISP.forma(RISP.Conosciute, 201))
def dai(tipo: Tipo, pid: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Dà al personaggio un'abilità del catalogo. Se è un ramo, lo apre sotto la skill madre: `avvisi` dice se di
    norma non sarebbe ancora il momento (un'informazione: il ramo si apre lo stesso)."""
    p = _portatore(db, tipo, pid)
    try:
        r = PA.dai(db, p, data.abilita_id, grado=data.grado, pct=data.pct)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    avvisi = PA.avvisi(db, r)
    richiesta = RA.specializzazione_in_attesa(db, r)  # data già al grado X: la richiesta è nata (D139)
    db.commit()
    return _conosciute(db, p, id=r.id, avvisi=avvisi, **({"richiesta_id": richiesta.id} if richiesta else {}))


@router.patch("/istanze/{iid}", responses=RISP.forma(RISP.Conosciute))
def imposta(iid: int, data: ImpostaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Corregge a mano grado, percentuale e cicli chiusi."""
    r, p = _istanza(db, iid)
    campi = {k: getattr(data, k) for k in data.model_fields_set if getattr(data, k) is not None}
    if not campi:
        raise HTTPException(422, "Niente da modificare.")
    prima = _in_attesa(db, r)
    try:
        PA.imposta(db, r, **campi)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    richiesta = _nata(db, r, prima)  # arrivata al grado X: la richiesta di specializzazione è nata (D2, D139)
    db.commit()
    return _conosciute(db, p, id=r.id, **({"richiesta_id": richiesta.id} if richiesta else {}))


@router.post("/istanze/{iid}/avanza", responses=RISP.forma(RISP.Conosciute))
def avanza(iid: int, data: AvanzaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Dà un avanzamento** all'abilità (D89): i punti si scrivono sull'istanza personale moltiplicati per il cambio
    fra il grado a cui il personaggio agisce e il suo grado reale, ricalcolato a ogni grado raggiunto. Indicando il
    livello concesso vale la sua istanza personale, che nasce se manca. `avanzamento` dice che cosa è successo,
    `avvisi` ciò che il Master deve sapere (un ramo fermo per un blocco: nulla è stato scritto).
    **Oltre il 100% del grado X (D93)** nulla si perde: i punti in eccesso passano all'istanza che il personaggio sta
    riapprendendo, o a una nuova (`avanzamento.flusso`), e `avvisi` dice dove sono finiti."""
    r, p = _istanza(db, iid)
    try:
        sua = PA.personale_di(db, r, crea=True)
        prima = _in_attesa(db, sua)
        esito = PA.avanza(db, sua, data.punti)  # D139: chi arriva a X, anche col progresso oltre X, apre la sua richiesta
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    richiesta = _nata(db, sua, prima)  # arrivata al grado X: la richiesta di specializzazione è nata (D2, D139)
    db.commit()
    return _conosciute(db, p, id=sua.id, avanzamento=esito, avvisi=esito["avvisi"],
                       **({"richiesta_id": richiesta.id} if richiesta else {}))


@router.post("/istanze/{iid}/personale", responses=RISP.forma(RISP.Conosciute))
def personale(iid: int, db: Session = Depends(get_db)):
    """**L'istanza personale di un'abilità concessa** (D81): quella su cui il Master alza il progresso del
    personaggio. Se non c'è ancora (l'abilità non è mai stata usata) nasce adesso, allo 0%, come al primo uso.
    `id` nella risposta è l'istanza personale; indicando un'istanza che è già del personaggio torna lei."""
    r, p = _istanza(db, iid)
    sua = PA.personale_di(db, r, crea=True)
    db.commit()
    return _conosciute(db, p, id=sua.id)


@router.post("/istanze/{iid}/riapprendi", status_code=201, responses=RISP.forma(RISP.Conosciute, 201))
def riapprendi(iid: int, db: Session = Depends(get_db)):
    """**Torna ai fondamentali** (D62): nasce una nuova istanza della stessa abilità, al grado I, accanto a quella
    indicata, che resta com'è. Senza limiti. Per un PG lo fa anche il suo giocatore, dalla scheda."""
    r, p = _istanza(db, iid)
    try:
        nuova = PA.riapprendi(db, r)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _conosciute(db, p, id=nuova.id)


@router.delete("/istanze/{iid}", responses=RISP.forma(RISP.Conosciute))
def rimuovi(iid: int, rami: bool = False, db: Session = Depends(get_db)):
    """Toglie l'abilità al personaggio, con le sue particolarità. Se ha dei rami serve `?rami=true`, che toglie
    anche quelli. La definizione del catalogo resta."""
    r, p = _istanza(db, iid)
    try:
        tolte = PA.rimuovi(db, r, con_rami=rami)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(409, str(ex)) from None
    db.commit()
    return _conosciute(db, p, tolte=tolte)


@router.get("/istanze/{iid}/usi", responses=RISP.forma(RISP.StoricoUsi))
def usi(iid: int, limite: int = 50, db: Session = Depends(get_db)):
    """Lo storico d'uso dell'istanza (D2), dal più recente, e gli alberi fra cui si sceglie il paradigma: è il
    materiale su cui il Master costruisce la specializzazione."""
    r, p = _istanza(db, iid)
    return {"istanza_id": r.id, "usi": USO.storico(db, r, limite), "paradigma": USO.alberi(db, p, r),
            "complessivo": PA.grado_complessivo(db, PA.radice_di(db, r)), "padroneggiata": PA.padroneggiato(db, r)}


@router.post("/istanze/{iid}/usi", status_code=201, responses=RISP.forma(RISP.EsitoUsoRegistrato, 201))
def registra_uso(iid: int, data: UsoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master registra a mano un uso dell'istanza (un PNG, o un'abilità giocata a voce): vale il paradigma scelto,
    l'overcast si calcola come a ogni lancio, l'istanza conta un uso in più. Non passa dal motore di combattimento."""
    r, p = _istanza(db, iid)
    try:
        par = USO.paradigma(db, p, r, data.nodi)
    except USO.UsoNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    u = USO.registra(db, r, par, esito=data.esito.strip() or None, usata_da=user.id)
    db.commit()
    return {"uso": USO.uso_out(db, u), "note": par["note"]}


@router.patch("/usi/{uid}", responses=RISP.forma(RISP.AbilitaUsiModificaEsito))
def correggi_overcast(uid: int, data: OvercastIn, db: Session = Depends(get_db)):
    """Il Master toglie o rimette l'overcast di un uso dopo il lancio (D30; D391: lo scarto di quell'uso vale 0 e il
    backlash si ricalcola) e dice se il backlash è avvenuto (D391). Ciò che il programma aveva calcolato resta."""
    u = USO.uso(db, uid)
    if u is None:
        raise HTTPException(404, "Uso non trovato.")
    if data.livello_lancio is not None:
        try:
            USO.correggi_livello(db, u, data.livello_lancio)
        except USO.UsoNonValido as ex:
            raise HTTPException(422, str(ex)) from None
    if "overcast" in data.model_fields_set and data.overcast is not None:
        USO.correggi_overcast(db, u, data.overcast)
    if "backlash_avvenuto" in data.model_fields_set:
        try:
            USO.correggi_backlash(db, u, data.backlash_avvenuto)
        except USO.UsoNonValido as ex:
            raise HTTPException(422, str(ex)) from None
    db.commit()
    return {"uso": USO.uso_out(db, u)}


@router.post("/istanze/{iid}/varianti", status_code=201, responses=RISP.forma(RISP.Conosciute, 201))
def aggiungi_variante(iid: int, data: VarianteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master concede direttamente una variante (incantesimi e miracoli; una skill non ne ha). La variante concede
    un'abilità del catalogo (D113): la risposta porta `id` (la variante) e `abilita_id` (l'abilità concessa; vuota
    solo nel caso che resta scritto sull'istanza)."""
    r, p = _istanza(db, iid)
    try:
        part = PA.aggiungi_variante(db, r, data.mech, concessa_da=user, contesto_dio=data.contesto_dio,
                                    abilita_id=data.abilita_id, nuova=data.nuova.model_dump() if data.nuova else None,
                                    nome=data.nome)
    except PA.IstanzaNonValida as ex:
        db.rollback()  # l'abilità appena creata non resta nel catalogo se la variante non nasce
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return {**_conosciute(db, p, id=part.id), "abilita_id": part.abilita_id}


@router.post("/istanze/{iid}/specializzazioni", status_code=201, responses=RISP.forma(RISP.Conosciute, 201))
def specializza(iid: int, data: SpecializzazioneIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master assegna la specializzazione di fine ciclo (D112): **l'abilità che il personaggio riceve**, scelta
    dal catalogo (`abilita_id`) oppure creata adesso e concessa nello stesso gesto (`nuova`). Serve il grado X, e il
    ciclo si chiude (i cicli chiusi crescono di uno; l'istanza resta al grado X, D62). Un'istanza chiude un ciclo
    solo. La risposta porta `id` (la specializzazione) e `abilita_id` (l'abilità concessa)."""
    r, p = _istanza(db, iid)
    try:
        if data.nuova is not None:
            part = PA.specializza_con_nuova(db, r, data.nuova.model_dump(), concessa_da=user,
                                            contesto_dio=data.contesto_dio)
        else:
            part = PA.specializza(db, r, data.abilita_id, concessa_da=user, contesto_dio=data.contesto_dio)
    except PA.IstanzaNonValida as ex:
        db.rollback()  # l'abilità appena creata non resta nel catalogo se la specializzazione non nasce
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return {**_conosciute(db, p, id=part.id), "abilita_id": part.abilita_id}


@router.patch("/particolarita/{pid}", responses=RISP.forma(RISP.Conosciute))
def modifica_particolarita(pid: int, data: ParticolaritaModifica, db: Session = Depends(get_db)):
    """Corregge una **variante**: ciò che aggiunge (`mech`) o la nota sul dio (`contesto_dio: null` la svuota). Una
    specializzazione non si corregge: si toglie (ciò che fa è l'abilità che concede, che si corregge nel catalogo)."""
    part, _r, p = _particolarita(db, pid)
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    if campi.get("mech", ...) is None:
        raise HTTPException(422, "Una variante ha sempre la sua meccanica: per toglierla, elimina la variante.")
    if not campi:
        raise HTTPException(422, "Niente da modificare.")
    try:
        PA.modifica_particolarita(db, part, **campi)
    except PA.IstanzaNonValida as ex:
        db.rollback()
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _conosciute(db, p, id=part.id)


@router.delete("/particolarita/{pid}", responses=RISP.forma(RISP.Conosciute))
def rimuovi_particolarita(pid: int, db: Session = Depends(get_db)):
    """Toglie una variante o una specializzazione. Grado e cicli chiusi restano come sono. Con una specializzazione
    se ne va l'abilità che concedeva, se il personaggio la aveva solo per lei (D112)."""
    part, _r, p = _particolarita(db, pid)
    PA.rimuovi_particolarita(db, part)
    db.commit()
    return _conosciute(db, p)
