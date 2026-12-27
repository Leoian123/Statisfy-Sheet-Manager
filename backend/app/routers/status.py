"""Catalogo degli status, regole di combinazione (passo 6a; D4, D12) e status addosso ai portatori (passo 6b; D4,
D15). Solo Master.

Editor del catalogo (Mondo → Status): il Master crea uno status, ne crea un derivato (che eredita flag e campi lasciati
vuoti), lo modifica, lo archivia e lo riporta nel catalogo. È l'unico posto in cui uno status nasce (D4): gli altri
editor lo scelgono dall'elenco, e l'editor delle meccaniche lo crea al volo come abbozzo (D356: `abbozzo` nel corpo
di `POST`, con nome e polarità; diventa definito quando il Master lo modifica). Tutto si indica per id (genitore, status in cui si trasforma, i due status e il
risultato di una combinazione); il tipo di danno è un riferimento (D41).
**Lo status agisce in proprio (D113)**: i comportamenti sono fra i suoi `flags`, i numeri sono i suoi `modificatori`.
**La regola di ramo (D122)**: niente categorie. `unibile` (sì, no, vuoto = ereditato), `priorita` (vuota = ereditata) ed
`eccezione_priorita` (l'eccezione «si unisce comunque», vuota = nessuna); `genitori_ids` = i genitori in più oltre
`parent_id`. Una combinazione può avere il risultato vuoto: accettata, i due status si tolgono e basta.
**Ciò che uno status concede (D81)**: `concessioni` nei corpi di `POST` e `PATCH`, come per titoli, talenti, classi e
razze (app/concessioni.py). Chi ha addosso lo status ha le concessioni vincolate finché dura; le non vincolate gli
vengono consegnate quando lo status arriva, e restano.
Le regole di combinazione si creano e si tolgono. Una regola non applica nulla: quando un portatore si trova addosso i
due status, il sistema apre una richiesta di decisione (`combinazione_status`) che il Master chiude da
`POST /api/tickets/{id}/decisione`.

Il Master può dare, togliere e modificare uno status su qualsiasi portatore (PG, PNG, esemplare di creatura), in
qualunque momento, dentro o fuori da uno scontro: `/portatori/{tipo}/{id}` e `/istanze/{id}`. Lo status si sceglie dal
catalogo. Sono le tre operazioni di app/status_istanze.py; se il portatore è in uno scontro in corso, lo scontro le
vede alla sua prossima azione. `GET /portatori/{tipo}/{id}/maledizioni` (D362): le sole maledizioni, come la tab
della scheda (con ciò che fanno e concedono), per la scheda del PNG e dell'esemplare.

**Il blocco di un'abilità (D89)**: lo stesso `POST /portatori/{tipo}/{id}` con `blocco` = {abilita_id, grado, rami}
applica lo status come limite di un'abilità del personaggio: finché dura, l'abilità si usa a quel grado. È
un'istanza a sé (non passa dalle regole degli stack) e si toglie come ogni altro status.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import portatore as PT
from .. import applicazione as AP
from .. import catalogo as voci
from .. import concessioni as CONC
from .. import maledizioni as MAL
from .. import modificatori as MOD
from .. import rules, status
from .. import tipi_danno as TD
from .. import status_istanze as SI
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, User

router = APIRouter(prefix="/api/status", tags=["status"], dependencies=[Depends(require_master)])


class RegolaIn(BaseModel):
    """Gli status si indicano con l'id oppure, come nelle meccaniche, con il nome: il nome diventa un id in un punto
    solo (`status.risolvi`). L'ordine dei primi due non conta."""
    model_config = ConfigDict(extra="forbid")
    status_a: int | str
    status_b: int | str
    risultato: int | str | None = None  # D122: vuoto = i due status si tolgono e non nasce nulla


class StatusIn(BaseModel):
    """Uno status nuovo. Con `parent_id` è un derivato: eredita i flag, i modificatori e i campi lasciati vuoti, e per
    il motore è anche il suo genitore. `flags` = i flag propri (chiavi di `flags` nella risposta), comportamenti
    compresi (D113: lo status agisce in proprio). `modificatori` = le sue righe (una riga senza valore vale
    l'intensità dell'istanza). `diventa_id` = lo status in cui si trasforma raggiunta la `soglia` di stack.
    `durata_suggerita_s` in secondi; vuota = resta finché non viene rimosso. Tipo di danno predefinito:
    `danno_proprio` (lo status è lui stesso un tipo di danno, come Veleno) oppure `tipo_danno` = il **riferimento** di
    un tipo che esiste (`rif` di `tipi_danno` nella risposta: un tipo di sistema o `voce:<id>`). Un nome al posto del
    riferimento è rifiutato: l'editor lo sceglie da un elenco."""
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    polarita: Literal["buono", "cattivo", "neutro"] | None = None  # vuoto = del genitore, senza: neutro (D466)
    parent_id: int | None = None
    # D122: i genitori in più (oltre `parent_id`) e la regola di ramo
    genitori_ids: list[int] | None = Field(None, max_length=10)
    unibile: bool | None = None
    priorita: int | None = Field(None, ge=-1000, le=1000)
    eccezione_priorita: int | None = Field(None, ge=-1000, le=1000)
    flags: list[str] | None = Field(None, max_length=60)
    stack_max: int | None = Field(None, ge=1, le=SI.STACK_MAX)
    soglia: int | None = Field(None, ge=1, le=SI.STACK_MAX)
    diventa_id: int | None = None
    durata_suggerita_s: int | None = Field(None, ge=1, le=SI.MAX_SECONDI)
    # D124: chi lo applica si vede proporre «finché l'origine lo mantiene» (vuoto = ereditato)
    durata_suggerita_origine: bool | None = None
    dispellabile: bool | None = None
    tipo_danno: str | None = Field(None, max_length=40)
    danno_proprio: bool = False
    alias: list[str] | None = Field(None, max_length=20)
    # D113: le righe di `modificatore` dello status (i numeri che cambia a chi lo porta), tutte
    modificatori: list[MOD.RigaIn] | None = Field(None, max_length=MOD.MAX_RIGHE)
    # ciò che lo status concede a chi lo ha addosso (D81, D113 §1): [{id?, oggetto_id, vincolata, parametri,
    # limite_consegne}], tutte, con le regole di ogni concessione
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    # D113 §6, D131: quando un'istanza scade per durata, chi la portava riceve questa applicazione di status, la
    # forma di ogni veicolo (app/applicazione.py: status, durata dei tre tipi, stack, intensità, probabilità; vuoto =
    # niente, o ereditato)
    alla_scadenza: AP.Applicazione | None = None
    # D717: che cosa di chi lo porta mostra a chi l'ha messo, finché dura (vuoto = niente, o ereditato)
    mostra: list[status.CampoMostratoIn] | None = Field(None, max_length=20)
    # D356, D6: nato al volo dall'editor delle meccaniche («+ Crea», con nome e polarità): abbozzo, da completare nel
    # catalogo. Solo alla creazione: il Master che lo cura lo rende definito
    abbozzo: bool = False
    # D113, D118: campi tolti. Restano nel modello solo per rispondere 422 con la spiegazione (`_campi`)
    comportamenti: Any = None
    bonus: Any = None
    categoria: Any = None  # D122


class StatusModifica(StatusIn):
    """Cambiano solo i campi presenti nella richiesta; un campo presente e vuoto (`null`) torna a essere ereditato dal
    genitore (o resta indefinito)."""
    nome: str | None = Field(None, min_length=1, max_length=120)
    danno_proprio: bool | None = None


# D113, D118: `comportamenti` e `bonus` non si scrivono più, per nessuno
CAMPI_TOLTI = ("comportamenti", "bonus")
CAMPO_TOLTO = ("Lo status agisce in proprio (D113): scrivi il comportamento in `flags` e il numero in `modificatori`. "
               "Ciò che lo status concede si scrive in `concessioni`.")
# D122, D118: la categoria non c'è più, per nessuno
CATEGORIA_TOLTA = ("La categoria non c'è più (D122): se due status possono stare insieme lo decide il ramo da cui "
                   "discendono. Fai derivare gli status che si escludono da uno stesso status che dichiara "
                   "`unibile` = false (come «Forma»).")


def _catalogo(db: Session, **extra) -> dict:
    defs = status.definizioni(db)
    nome = {d["id"]: d["nome"] for d in defs}
    tab = status.per_scontro(db)
    tipi = tab["tipi_danno"]
    conc = CONC.di_fonti(db, [d["id"] for d in defs])
    return {
        **extra,
        # `flags` = i flag dello status, comportamenti compresi, propri ed ereditati (D113: lo status agisce in
        # proprio); `modificatori` = le sue righe, `modificatori_ereditati` = quelle degli status da cui deriva
        # (`da_id`). `concessioni` = ciò che lo status concede di suo; `concessioni_ereditate` = quelle degli status da
        # cui deriva (`da_id`), che chi lo ha addosso riceve allo stesso modo (D81)
        "status": [{**{k: d[k] for k in ("id", "nome", "descrizione", "parent_id", "genitori_ids", "polarita",
                                         "unibile", "priorita", "eccezione_priorita",
                                         "durata_suggerita_s", "durata_suggerita_origine", "stack_max", "soglia", "diventa_id", "dispellabile",
                                         "tipo_danno", "flags", "alias", "propri", "archiviata", "alla_scadenza", "mostra",
                                         "modificatori", "modificatori_ereditati", "abbozzo")},
                    "concessioni": conc.get(d["id"], []),
                    "concessioni_ereditate": [{**r, "da_id": a} for a in reversed(d["catena"][1:])
                                              for r in conc.get(a, [])]}
                   for d in defs],
        "concedibili": CONC.per_editor(db),
        "stati_concessione": list(CONC.stati_di("status")),
        "turno_secondi": rules.turno_secondi(),
        "combinazioni": [{**r, "a_nome": nome.get(r["a"]), "b_nome": nome.get(r["b"]),
                          "risultato_nome": nome.get(r["risultato"])} for r in status.regole(db)],
        # ciò che serve all'editor del catalogo: i flag fra cui scegliere (`modificatore` vero = è un
        # **comportamento**, ciò che lo status fa a chi lo porta; falso = quando finisce e le altre regole), i tipi
        # di danno, e quale status il motore usa quando applica da solo l'effetto di un comportamento (`basi`:
        # scudo, salvavita…). D122: la priorità della regola di ramo, con cui si confronta un'eccezione
        "flags": [{"key": f, "testo": voci.FLAGS[f], "modificatore": f in status.COMPORTAMENTI}
                  for f in status.FLAG_STATUS],
        "tipi_danno": [{"rif": r, "nome": tipi["tipi"][r]["nome"], "origine": tipi["tipi"][r]["origine"],
                        "archiviata": tipi["tipi"][r]["archiviata"]} for r in tipi["ordine"]],
        "basi": dict(tab["base"]), "priorita_regola": status.PRIORITA_REGOLA,
    }


def _campi(data: BaseModel) -> dict:
    """I campi presenti nella richiesta. Il tipo di danno deve essere un riferimento (un tipo di sistema o
    `voce:<id>`): il nome di una sfera o di un dominio non si accetta, anche se esiste. `comportamenti` e `bonus`
    sono campi tolti: 422 per tutti, con la spiegazione (D113, D118)."""
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    if any(k in campi for k in CAMPI_TOLTI):
        raise HTTPException(422, CAMPO_TOLTO)
    if "categoria" in campi:
        raise HTTPException(422, CATEGORIA_TOLTA)
    tipo = campi.get("tipo_danno")
    if tipo is not None and tipo not in TD.SISTEMA and TD.voce_di(tipo) is None:
        raise HTTPException(422, "Il tipo di danno si indica con il suo riferimento (uno dei tipi di danno elencati "
                                 "nella risposta, campo `rif`), non con il nome.")
    if "modificatori" in campi:
        campi["modificatori"] = MOD.righe_di(campi["modificatori"])
    if "concessioni" in campi:
        campi["concessioni"] = CONC.righe_di(campi["concessioni"]) or []
    if campi.get("alla_scadenza") is not None:
        campi["alla_scadenza"] = campi["alla_scadenza"].model_dump()
    return campi


_NIENTE = object()  # campo non presente nella richiesta


def _errore(ex: Exception) -> HTTPException:
    return HTTPException(404 if str(ex).startswith("Status: non è") else 422, str(ex))


@router.get("", responses=RISP.forma(RISP.SezStatus))
def catalogo(db: Session = Depends(get_db)):
    """Gli status del catalogo (con i flag ereditati da quello da cui derivano) e le regole di combinazione."""
    return _catalogo(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.SezStatusConNuovo, 201))
def crea(data: StatusIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Crea uno status nel catalogo: l'unico modo in cui uno status nasce (D4)."""
    campi = _campi(data)
    concede = campi.pop("concessioni", None)
    try:
        s = status.crea(db, data.nome, creata_da=user.id,
                        **{k: v for k, v in campi.items() if k != "nome" and v is not None})
        note = status.imposta_concessioni(db, s.voce_id, concede, applicata_da=user.id) if concede else []
    except status.StatusNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _catalogo(db, id=s.voce_id, note=note)


@router.patch("/{status_id}", responses=RISP.forma(RISP.SezStatus))
def modifica_status(status_id: int, data: StatusModifica, user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    """Cambia la definizione: vale subito per chi lo ha addosso e per i derivati. Cambiando il nome, quello di prima
    resta fra gli altri nomi (le abilità scritte sulle schede lo ritrovano). `concessioni` (tutte): chi ha addosso lo
    status riceve subito le nuove e perde le vincolate tolte (D81); `note` dice ciò che è successo."""
    campi = _campi(data)
    for k in ("nome", "polarita", "dispellabile", "danno_proprio"):
        if k in campi and campi[k] is None:
            raise HTTPException(422, f"«{k}» non può essere vuoto.")
    concede = campi.pop("concessioni", _NIENTE)
    campi.pop("abbozzo", None)  # solo alla creazione (D356): curato dal Master, lo status diventa definito
    try:
        status.modifica(db, status_id, **campi)
        note = status.imposta_concessioni(db, status_id, concede, applicata_da=user.id) if concede is not _NIENTE else []
    except status.StatusNonValido as ex:
        raise _errore(ex) from None
    db.commit()
    return _catalogo(db, id=status_id, note=note)


@router.post("/{status_id}/archivia", responses=RISP.forma(RISP.SezStatus))
def archivia(status_id: int, db: Session = Depends(get_db)):
    """Uno status archiviato non si propone più; chi lo ha addosso lo conserva. Nulla si cancella."""
    return _stato(db, status_id, True)


@router.post("/{status_id}/ripristina", responses=RISP.forma(RISP.SezStatus))
def ripristina(status_id: int, db: Session = Depends(get_db)):
    return _stato(db, status_id, False)


def _stato(db: Session, status_id: int, archiviata: bool) -> dict:
    try:
        status.archivia(db, status_id, archiviata)
    except status.StatusNonValido as ex:
        raise _errore(ex) from None
    db.commit()
    return _catalogo(db, id=status_id)


@router.post("/combinazioni", status_code=201, responses=RISP.forma(RISP.SezStatus, 201))
def crea_combinazione(data: RegolaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    tab = status.per_scontro(db)
    ids = []
    for campo, rif in (("Primo status", data.status_a), ("Secondo status", data.status_b), ("Risultato", data.risultato)):
        if rif is None and campo == "Risultato":  # D122: nessun risultato, i due si annullano
            ids.append(None)
            continue
        sid = status.risolvi(tab, rif)
        if sid is None:
            raise HTTPException(422, f"{campo}: «{rif}» non è uno status del catalogo.")
        ids.append(sid)
    try:
        status.crea_regola(db, ids[0], ids[1], ids[2], creata_da=user.id)
    except status.StatusNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _catalogo(db)


@router.delete("/combinazioni/{regola_id}", responses=RISP.forma(RISP.SezStatus))
def elimina_combinazione(regola_id: int, db: Session = Depends(get_db)):
    if not status.elimina_regola(db, regola_id):
        raise HTTPException(404, "Regola di combinazione non trovata.")
    db.commit()
    return _catalogo(db)


# ---------------------------------------------------------------- status addosso ai portatori (passo 6b)

Tipo = Literal["pg", "npc", "creatura"]


class BloccoIn(BaseModel):
    """Il blocco di un'abilità (D89): `abilita_id` = l'abilità del catalogo che il personaggio conosce; `grado` = il
    grado a cui la usa finché lo status dura; `rami` = moltiplicatore del progresso dei rami che ne discendono
    (1 = nessun effetto, 0 = fermi)."""
    model_config = ConfigDict(extra="forbid")
    abilita_id: int
    grado: int = Field(ge=1, le=99)
    rami: float = Field(1, ge=0, le=1, allow_inf_nan=False)


class OrigineIn(BaseModel):
    """Chi mantiene uno status (D124): un portatore."""
    model_config = ConfigDict(extra="forbid")
    tipo: Tipo
    id: int


class ApplicaIn(AP.CampiApplicazione):
    """`status` = id oppure nome dello status del catalogo. Durata: `durata_s` in secondi, oppure `perenne`; senza
    nessuno dei due vale la durata suggerita dello status e, se non ne ha, resta finché non viene rimosso.
    `visibile` falso = il giocatore non lo vede (D53): lo status agisce comunque.
    `blocco` (D89): lo status limita un'abilità del personaggio a un grado usabile.
    `origine` (D124): la durata è «finché l'origine lo mantiene», e l'origine è questo portatore ({tipo, id}: anche
    chi riceve lo status); `durata_s` e `perenne` allora non si indicano.
    Durata, stack e intensità sono i campi di ogni applicazione di status (D4, `applicazione.CampiApplicazione`)."""
    blocco: BloccoIn | None = None
    origine: OrigineIn | None = None
    status: int | str
    chiave: str = Field("", max_length=40)
    visibile: bool = True


class ModificaIn(BaseModel):
    """Solo i campi indicati cambiano. `perenne` toglie la scadenza; `durata_s` la imposta (allunga o accorcia);
    `visibile` mostra o nasconde lo status al giocatore (D53). `finche_origine` (D124) = la durata torna «finché
    l'origine lo mantiene» (l'istanza deve ricordare chi l'ha causata); `durata_s` o `perenne` la tolgono."""
    model_config = ConfigDict(extra="forbid")
    durata_s: int | None = Field(None, ge=1, le=SI.MAX_SECONDI)
    perenne: bool = False
    finche_origine: bool = False
    stack: int | None = Field(None, ge=1, le=SI.STACK_MAX)
    valore: float | None = Field(None, ge=-1e9, le=1e9, allow_inf_nan=False)
    visibile: bool | None = None


def _portatore(db: Session, tipo: str, pid: int):
    p = PT.corpo(PT.prendi(db, tipo, pid))
    if p is None:
        raise HTTPException(404, "Portatore non trovato.")
    return p


def _addosso(db: Session, p) -> dict:
    # queste rotte sono solo del Master: riceve anche gli status nascosti al giocatore (D53)
    return {"portatore": {**SI.chiave_di(p), "nome": SI.nome_di(p)}, "status": SI.di(db, p, nascosti=True),
            "turno_secondi": rules.turno_secondi()}


def _annota(p, righe: list[str]) -> None:
    """Su un PG ciò che il Master fa agli status va nel registro del combattimento, come ogni altra cosa che gli
    succede. Il registro lo legge anche il giocatore: ciò che riguarda uno status nascosto non ci va (D53)."""
    if isinstance(p, Character) and righe:
        combat = {"position": "Mischia", "turn": 1, "log": [], **(p.combat or {})}
        for r in righe:
            rules.add_log(combat, r[:200])
        p.combat = combat


@router.get("/portatori/{tipo}/{pid}", responses=RISP.forma(RISP.Addosso))
def addosso(tipo: Tipo, pid: int, db: Session = Depends(get_db)):
    """Gli status che il portatore ha addosso adesso."""
    return _addosso(db, _portatore(db, tipo, pid))


@router.get("/portatori/{tipo}/{pid}/maledizioni", responses=RISP.forma(RISP.StatusPortatoriMaledizioniEsito))
def maledizioni_addosso(tipo: Tipo, pid: int, db: Session = Depends(get_db)):
    """D362: le maledizioni che il portatore (PG, PNG, esemplare) ha addosso, nella forma della tab «Maledizioni»
    della scheda (`maledizioni.di`), anche quelle nascoste al giocatore: la rotta è del Master."""
    return {"maledizioni": MAL.di(db, _portatore(db, tipo, pid), nascosti=True)}


@router.post("/portatori/{tipo}/{pid}", status_code=201, responses=RISP.forma(RISP.Addosso, 201))
def applica(tipo: Tipo, pid: int, data: ApplicaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Dà uno status del catalogo al portatore (D4). Se una regola di combinazione corrisponde, lo status si applica
    comunque e nasce una richiesta `combinazione_status` (D12): `richieste` ne elenca gli id."""
    p = _portatore(db, tipo, pid)
    esito = applica_a(db, p, data, user.id)
    db.commit()
    return {**_addosso(db, p), "registro": esito["registro"], "richieste": esito["richieste"]}


def applica_a(db: Session, p, data: ApplicaIn, utente: int | None) -> dict:
    """Il cuore di «dare uno status» (D4), senza salvare: la rotta qui sopra e la plancia dello scontro (D502) passano
    di qui, con le stesse regole. Ritorna {registro, registro_pubblico, richieste}; un errore è un 422."""
    if data.perenne and data.durata_s is not None:
        raise HTTPException(422, "Indica la durata oppure «perenne», non entrambi.")
    durata = data.durata_s
    if durata is None and not data.perenne:
        sid = status.id_di(db, data.status)
        durata = next((d["durata_suggerita_s"] for d in status.definizioni(db) if d["id"] == sid), None)
    if data.blocco is not None:  # D89: il limite di un'abilità, un'istanza a sé
        try:
            r = SI.blocca(db, p, data.status, data.blocco.abilita_id, data.blocco.grado, rami=data.blocco.rami,
                          durata_s=durata, applicata_da=utente, visibile=data.visibile)
        except SI.IstanzaNonValida as ex:
            raise HTTPException(422, str(ex)) from None
        riga = next(x for x in SI.di(db, p, nascosti=True) if x["id"] == r.id)
        testo = f"{riga['nome']}: «{riga['blocco']['abilita']}» limitata al grado {riga['blocco']['grado']}."
        if data.visibile:
            _annota(p, [f"Master: {testo}"])
        return {"registro": [testo], "registro_pubblico": [testo] if data.visibile else [], "richieste": []}
    origine = None
    if data.origine is not None:  # D124: «finché l'origine lo mantiene»
        if data.durata_s is not None or data.perenne or data.blocco is not None:
            raise HTTPException(422, "«Finché l'origine lo mantiene» è una durata: non si indica insieme ai secondi, a "
                                     "«perenne» o a un blocco.")
        origine = _portatore(db, data.origine.tipo, data.origine.id)
        durata = None
    try:
        esito = SI.applica_con_regole(db, p, data.status, durata_s=durata, stack=data.stack, valore=data.valore,
                                      chiave=data.chiave, applicata_da=utente, visibile=data.visibile,
                                      origine=origine)
    except SI.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    _annota(p, [f"Master: {r}" for r in esito["registro_pubblico"]])
    return {"registro": esito["registro"], "registro_pubblico": esito["registro_pubblico"],
            "richieste": esito["richieste"]}


def _istanza(db: Session, iid: int):
    r = SI.istanza(db, iid)
    p = SI.portatore_di(db, r) if r is not None else None
    if r is None or p is None:
        raise HTTPException(404, "Status non trovato.")
    return r, p


@router.patch("/istanze/{iid}", responses=RISP.forma(RISP.Addosso))
def modifica(iid: int, data: ModificaIn, db: Session = Depends(get_db)):
    """Allunga, accorcia o rende perenne uno status addosso a qualcuno, o ne cambia stack e intensità (D4)."""
    r, p = _istanza(db, iid)
    if data.perenne and data.durata_s is not None:
        raise HTTPException(422, "Indica la durata oppure «perenne», non entrambi.")
    if data.finche_origine and (data.perenne or data.durata_s is not None):
        raise HTTPException(422, "Indica una durata sola: i secondi, «perenne» o «finché l'origine lo mantiene».")
    campi: dict = {}
    if data.finche_origine:
        campi["finche_origine"] = True
    elif data.perenne:
        campi["durata_s"] = None
    elif data.durata_s is not None:
        campi["durata_s"] = data.durata_s
    if data.stack is not None:
        campi["stack"] = data.stack
    if data.valore is not None:
        campi["valore"] = data.valore
    if data.visibile is not None:
        campi["visibile"] = data.visibile
    if not campi:
        raise HTTPException(422, "Niente da modificare.")
    nome = next(x["nome"] for x in SI.di(db, p, nascosti=True) if x["id"] == r.id)
    try:
        SI.modifica(db, r, **campi)
    except SI.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    if r.visibile_al_giocatore:
        _annota(p, [f"Master: {nome} modificato."])
    db.commit()
    return _addosso(db, p)


@router.delete("/istanze/{iid}", responses=RISP.forma(RISP.Addosso))
def rimuovi(iid: int, db: Session = Depends(get_db)):
    """Toglie uno status da chi lo porta (D4)."""
    r, p = _istanza(db, iid)
    nome = next(x["nome"] for x in SI.di(db, p, nascosti=True) if x["id"] == r.id)
    visibile = r.visibile_al_giocatore
    SI.rimuovi(db, r)
    if visibile:
        _annota(p, [f"Master: {nome} rimosso."])
    db.commit()
    return _addosso(db, p)
