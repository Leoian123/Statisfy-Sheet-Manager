"""Editor del catalogo (Mondo → Statistiche, Risorse, Magia, Bestiario). Solo Master.

Il Master elenca, crea, modifica, archivia e riporta nel catalogo: le statistiche (codice, nome, Fede e Fortuna), le
risorse con la formula del massimo e le regole di rigenerazione per contesto (D9, D15, D28, D43), i contesti («Riposo»
compreso, D56), le sfere con i giudizi di compatibilità, i domini divini e gli dei (D3, D16, D41), le specie del
bestiario (D19). Gli status hanno il loro editor in routers/status.py, le abilità in routers/abilita.py.

- Tutto si indica per id: la statistica o la risorsa di un termine di formula, il contesto di una regola, il dominio
  di un dio, l'altra sfera di un giudizio. Nessun nome sta al posto di una voce.
- Nulla si cancella: si archivia. Una voce archiviata non si propone più; chi la usa la conserva.
- Ogni tabella è scritta solo dal suo servizio (app/statistiche.py, risorse.py, sfere.py, dei.py, creature.py): qui
  si traduce la richiesta e si conferma la transazione.
- Ogni risposta è la sezione intera del catalogo, più `id` = la voce appena creata o modificata.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import abilita, catalogo as voci, creature, dei, devozione, dotazioni, etichette, famigli, modificatori, regole, risorse, rules, sfere, statistiche, status
from .. import concessioni as CONC
from .. import da_completare as DC
from .. import statistiche_fonte as SF
from ..accesso import pg_esistente
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, User
from ..rotte import fai
from .. import in_blocco as IB
from .. import risposte as RISP

router = APIRouter(prefix="/api/catalogo", tags=["catalogo"], dependencies=[Depends(require_master)])

Nome = Field(min_length=1, max_length=120)
Testo = Field(None, max_length=4000)
Alias = Field(None, max_length=20)
ERRORI = (statistiche.StatisticaNonValida, risorse.RisorsaNonValida, sfere.SferaNonValida, dei.DioNonValido,
          creature.CreaturaNonValida, status.StatusNonValido, voci.VoceNonValida, devozione.DevozioneNonValida,
          famigli.FamiglioNonValido, CONC.ConcessioneNonValida, regole.RegolaNonValida, etichette.EtichettaNonValida)


class Corpo(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _campi(data: BaseModel, *, senza: tuple[str, ...] = ()) -> dict:
    """Solo i campi presenti nella richiesta: un campo presente e vuoto (`null`) svuota quel valore."""
    campi = {k: getattr(data, k) for k in data.model_fields_set if k not in senza}
    if "nome" in campi and campi["nome"] is None:
        raise HTTPException(422, "Il nome non può essere vuoto.")
    return campi


# ---------------------------------------------------------------- da completare (D360)

@router.get("/da-completare", responses=RISP.forma(RISP.CatalogoDaCompletareEsito))
def da_completare(db: Session = Depends(get_db)):
    """D360: l'elenco unico di ciò che aspetta il Master (app/da_completare.py): gli abbozzi di ogni tipo e le
    descrizioni che aspettano i loro pezzi (maledizioni D343, esemplari D349). {righe: [{tipo, tipo_nome, sottotipo,
    id, nome, motivo, pg_id}]}"""
    return {"righe": DC.elenco(db)}


# ---------------------------------------------------------------- modificatori (passo 8)

@router.get("/modificatori", responses=RISP.forma(RISP.VocabolarioMod))
def vocabolario_modificatori(db: Session = Depends(get_db)):
    """Ciò che serve all'editor dei modificatori di uno status o di una specializzazione: i tipi (`imposta`, `somma`,
    `aumenta`), i tipi di bersaglio, le derivate con i parametri della loro formula (vocabolario chiuso del
    programma) e, dal catalogo, statistiche, risorse e miracoli, da scegliere per id."""
    return modificatori.per_editor(db)


# ---------------------------------------------------------------- statistiche

class StatisticaIn(Corpo):
    """`flags` = fra `fede` e `fortuna`: una sola statistica può avere ciascuno."""
    codice: str = Field(min_length=1, max_length=10)
    nome: str = Nome
    descrizione: str | None = Testo
    flags: list[str] | None = Field(None, max_length=10)
    alias: list[str] | None = Alias


class StatisticaModifica(Corpo):
    codice: str | None = Field(None, min_length=1, max_length=10)
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo
    flags: list[str] | None = Field(None, max_length=10)
    alias: list[str] | None = Alias


def _statistiche(db: Session, **extra) -> dict:
    return {**extra, "statistiche": statistiche.definizioni(db),
            "flags": [{"key": f, "testo": voci.FLAGS[f]} for f in statistiche.FLAG]}


@router.get("/statistiche", responses=RISP.forma(RISP.SezStatistiche))
def elenco_statistiche(db: Session = Depends(get_db)):
    """Le statistiche del catalogo (prima le quattro di sistema, archiviate comprese) e i flag che possono avere."""
    return _statistiche(db)


@router.post("/statistiche", status_code=201, responses=RISP.forma(RISP.SezStatistiche, 201))
def crea_statistica(data: StatisticaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Nuova statistica emergente. Chi la riceve sulla scheda la riceve dalla scheda, come sempre."""
    s = fai(ERRORI, statistiche.crea, db, data.codice, data.nome, descrizione=data.descrizione, flags=data.flags or (),
             alias=data.alias or (), creata_da=user.id)
    db.commit()
    return _statistiche(db, id=s.voce_id)


@router.patch("/statistiche/{stat_id}", responses=RISP.forma(RISP.SezStatistiche))
def modifica_statistica(stat_id: int, data: StatisticaModifica, db: Session = Depends(get_db)):
    """Cambia nome, descrizione, flag e altri nomi: vale subito per tutte le schede. **Il codice non cambia** (422 se
    è diverso da quello che ha): è ciò che oggetti, titoli e razze scrivono ancora per indicare la statistica."""
    campi = _campi(data)
    if "codice" in campi and campi["codice"] is None:
        raise HTTPException(422, "Il codice non può essere vuoto.")
    fai(ERRORI, statistiche.modifica, db, stat_id, **campi)
    db.commit()
    return _statistiche(db, id=stat_id)


@router.post("/statistiche/{stat_id}/archivia", responses=RISP.forma(RISP.SezStatistiche))
def archivia_statistica(stat_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, statistiche.archivia, db, stat_id, True)
    db.commit()
    return _statistiche(db, id=stat_id)


@router.post("/statistiche/{stat_id}/ripristina", responses=RISP.forma(RISP.SezStatistiche))
def ripristina_statistica(stat_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, statistiche.archivia, db, stat_id, False)
    db.commit()
    return _statistiche(db, id=stat_id)


# ---------------------------------------------------------------- etichette (D368)

class EtichettaIn(Corpo):
    """Un'etichetta nuova: basta il nome. `abbozzo` (solo alla creazione): nata al volo dall'editor delle meccaniche,
    resta «da completare» finché il Master non la salva dal catalogo."""
    nome: str = Nome
    descrizione: str | None = Testo
    alias: list[str] | None = Alias
    abbozzo: bool = False


class EtichettaModifica(Corpo):
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo
    alias: list[str] | None = Alias


def _etichette(db: Session, **extra) -> dict:
    return {**extra, "etichette": etichette.definizioni(db)}


@router.get("/etichette", responses=RISP.forma(RISP.SezEtichette))
def elenco_etichette(db: Session = Depends(get_db)):
    """Le etichette del catalogo (D368), archiviate comprese: {etichette: [{id, nome, alias, descrizione, stato,
    abbozzo, archiviata}]}."""
    return _etichette(db)


@router.post("/etichette", status_code=201, responses=RISP.forma(RISP.SezEtichette, 201))
def crea_etichetta(data: EtichettaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = fai(ERRORI, etichette.crea, db, data.nome, descrizione=data.descrizione, alias=data.alias or (),
            creata_da=user.id, abbozzo=data.abbozzo)
    db.commit()
    return _etichette(db, id=e.id)


@router.patch("/etichette/{etichetta_id}", responses=RISP.forma(RISP.SezEtichette))
def modifica_etichetta(etichetta_id: int, data: EtichettaModifica, db: Session = Depends(get_db)):
    """Nome, descrizione, altri nomi. Le meccaniche la indicano per id: la seguono. Un abbozzo diventa definito; il
    nome di prima resta un altro nome."""
    fai(ERRORI, etichette.modifica, db, etichetta_id, **_campi(data))
    db.commit()
    return _etichette(db, id=etichetta_id)


# ---------------------------------------------------------------- dotazioni (D527)

class DotazioneIn(Corpo):
    nome: str = Nome
    descrizione: str | None = Testo


class DotazioneModifica(Corpo):
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo


def _dotazioni(db: Session, **extra) -> dict:
    return {**extra, "dotazioni": dotazioni.definizioni(db)}


@router.get("/dotazioni", responses=RISP.forma(RISP.SezDotazioni))
def elenco_dotazioni(db: Session = Depends(get_db)):
    """D527: ciò che ogni PG ha dalla nascita, archiviate comprese: {dotazioni: [{id, nome, descrizione, stato, abbozzo,
    archiviata}]}. Le concessioni: `/api/fonti/dotazione/{id}/concessioni`."""
    return _dotazioni(db)


@router.post("/dotazioni", status_code=201, responses=RISP.forma(RISP.SezDotazioni, 201))
def crea_dotazione(data: DotazioneIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = fai(ERRORI, dotazioni.crea, db, data.nome, descrizione=data.descrizione, creata_da=user.id)
    db.commit()
    return _dotazioni(db, id=d.id)


@router.patch("/dotazioni/{dotazione_id}", responses=RISP.forma(RISP.SezDotazioni))
def modifica_dotazione(dotazione_id: int, data: DotazioneModifica, db: Session = Depends(get_db)):
    fai(ERRORI, dotazioni.modifica, db, dotazione_id, **_campi(data))
    db.commit()
    return _dotazioni(db, id=dotazione_id)


@router.post("/dotazioni/{dotazione_id}/archivia", responses=RISP.forma(RISP.SezDotazioni))
def archivia_dotazione(dotazione_id: int, db: Session = Depends(get_db)):
    note = fai(ERRORI, dotazioni.archivia, db, dotazione_id, True)
    db.commit()
    return _dotazioni(db, id=dotazione_id, note=note)


@router.post("/dotazioni/{dotazione_id}/ripristina", responses=RISP.forma(RISP.SezDotazioni))
def riattiva_dotazione(dotazione_id: int, db: Session = Depends(get_db)):
    note = fai(ERRORI, dotazioni.archivia, db, dotazione_id, False)
    db.commit()
    return _dotazioni(db, id=dotazione_id, note=note)


# ---------------------------------------------------------------- le etichette che una voce porta (D477)

class PortateIn(Corpo):
    etichette_ids: list[int] = Field(default_factory=list)


@router.get("/etichette/portate/{voce_id}")
def etichette_portate(voce_id: int, db: Session = Depends(get_db)):
    """D477: le etichette che una voce del catalogo porta (una specie, una razza, uno status): {voce_id, etichette:
    [id]}. Un bonus «contro» un'etichetta vale contro chi la porta."""
    return {"voce_id": voce_id, "etichette": etichette.portate(db, [voce_id]).get(voce_id, [])}


@router.put("/etichette/portate/{voce_id}")
def imposta_etichette_portate(voce_id: int, data: PortateIn, db: Session = Depends(get_db)):
    """D477: le etichette che la voce porta diventano queste (per id; vuoto = nessuna)."""
    ids = fai(ERRORI, etichette.imposta_portate, db, voce_id, data.etichette_ids)
    db.commit()
    return {"voce_id": voce_id, "etichette": ids}


@router.post("/etichette/{etichetta_id}/archivia", responses=RISP.forma(RISP.SezEtichette))
def archivia_etichetta(etichetta_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, etichette.archivia, db, etichetta_id, True)
    db.commit()
    return _etichette(db, id=etichetta_id)


@router.post("/etichette/{etichetta_id}/ripristina", responses=RISP.forma(RISP.SezEtichette))
def ripristina_etichetta(etichetta_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, etichette.archivia, db, etichetta_id, False)
    db.commit()
    return _etichette(db, id=etichetta_id)


# ---------------------------------------------------------------- risorse, formule, contesti

class Termine(Corpo):
    """Un termine di formula: una statistica **oppure** il massimo di una risorsa, per id. Vale
    `riferimento × moltiplicatore / divisore`."""
    statistica_id: int | None = None
    risorsa_max_id: int | None = None
    moltiplicatore: float = Field(1, ge=-1e6, le=1e6, allow_inf_nan=False)
    divisore: float = Field(1, ge=-1e6, le=1e6, allow_inf_nan=False)


class FormulaIn(Corpo):
    """`base + Σ termini` (D9, D28). Senza termini è un numero fisso (le cariche di D43)."""
    base: float = Field(0, ge=-1e9, le=1e9, allow_inf_nan=False)
    termini: list[Termine] = Field(default_factory=list, max_length=12)
    fonte: str | None = Field(None, max_length=80)

    def righe(self) -> list[dict]:
        return [t.model_dump() for t in self.termini]


Aspetto = Literal["barra", "tacche"]
Colore = Field(None, max_length=20)


class RisorsaIn(Corpo):
    """`max` = la formula del massimo. `segue_statistica`: la possiede chi ha la statistica emergente della formula
    (come il KI, D37); senza, la possiede chi la riceve dal Master."""
    codice: str = Field(min_length=1, max_length=10)
    nome: str = Nome
    descrizione: str | None = Testo
    colore: str | None = Colore
    aspetto: Aspetto = "barra"
    segue_statistica: bool = False
    alias: list[str] | None = Alias
    max: FormulaIn = Field(default_factory=FormulaIn)


class RisorsaModifica(Corpo):
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo
    colore: str | None = Colore
    aspetto: Aspetto | None = None
    segue_statistica: bool | None = None
    alias: list[str] | None = Alias
    max: FormulaIn | None = None


class RigenerazioneIn(FormulaIn):
    """La regola della risorsa in un contesto: `formula` ogni `ogni_secondi`. Può essere negativa: la risorsa si
    disperde (D43). `mostra` = compare fra i valori derivati della scheda, con `etichetta` e `unita`."""
    ogni_secondi: int = Field(gt=0, le=366 * 24 * 3600)
    mostra: bool = False
    etichetta: str | None = Field(None, max_length=120)
    unita: str | None = Field(None, max_length=40)


class ContestoIn(Corpo):
    """`turno_scontro`: è il contesto che il motore usa a fine turno (uno solo). `riposo_secondi`: è il contesto del
    «Riposo del gruppo», con la durata proposta (uno solo; D56)."""
    nome: str = Nome
    descrizione: str | None = Testo
    alias: list[str] | None = Alias
    turno_scontro: bool = False
    riposo_secondi: int | None = Field(None, gt=0, le=risorse.RIPOSO_MAX_SECONDI)


class ContestoModifica(Corpo):
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo
    alias: list[str] | None = Alias
    turno_scontro: bool | None = None
    riposo_secondi: int | None = Field(None, gt=0, le=risorse.RIPOSO_MAX_SECONDI)


def _risorse(db: Session, **extra) -> dict:
    """La sezione delle risorse: le risorse con formule e regole, i contesti, le statistiche fra cui scegliere i
    termini e, per ogni PG, le risorse del catalogo (non di sistema) che possiede."""
    defs = risorse.per_editor(db)
    chars = list(db.scalars(select(Character).order_by(Character.name)).unique())
    extra_ids = {d["id"] for d in defs if not d["di_sistema"]}
    return {**extra, "risorse": defs, "contesti": risorse.contesti_tutti(db),
            "statistiche": [{k: s[k] for k in ("id", "codice", "nome", "di_sistema", "archiviata")}
                            for s in statistiche.definizioni(db)],
            "personaggi": [{"id": c.id, "nome": c.name,
                            "risorse": sorted(r["id"] for r in risorse.possedute(c, statistiche.righe(c))
                                              if r["id"] in extra_ids)} for c in chars],
            "aspetti": list(risorse.ASPETTI), "turno_secondi": rules.turno_secondi()}


def _risorsa(db: Session, risorsa_id: int):
    return fai(ERRORI, risorse.trova, db, risorsa_id)


@router.get("/risorse", responses=RISP.forma(RISP.SezRisorse))
def elenco_risorse(db: Session = Depends(get_db)):
    """Risorse, contesti, statistiche per i termini delle formule e chi possiede le risorse del catalogo."""
    return _risorse(db)


@router.post("/risorse", status_code=201, responses=RISP.forma(RISP.SezRisorse, 201))
def crea_risorsa(data: RisorsaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = fai(ERRORI, risorse.crea, db, data.codice, data.nome, base=data.max.base, termini=data.max.righe(),
             colore=data.colore or "", descrizione=(data.descrizione or "").strip() or None, fonte=data.max.fonte,
             segue_statistica=data.segue_statistica, aspetto=data.aspetto, creata_da=user.id)
    fai(ERRORI, risorse.modifica, db, r.voce_id, alias=data.alias or ())
    db.commit()
    return _risorse(db, id=r.voce_id)


@router.patch("/risorse/{risorsa_id}", responses=RISP.forma(RISP.SezRisorse))
def modifica_risorsa(risorsa_id: int, data: RisorsaModifica, db: Session = Depends(get_db)):
    """Cambia nome, descrizione, colore, aspetto, «segue la statistica», altri nomi e la formula del massimo. Il
    codice non cambia: è la chiave con cui le meccaniche salvate indicano la risorsa."""
    campi = _campi(data, senza=("max",))
    for k in ("aspetto", "segue_statistica"):
        if k in campi and campi[k] is None:
            raise HTTPException(422, f"«{k}» non può essere vuoto.")
    r = fai(ERRORI, risorse.modifica, db, risorsa_id, **campi)
    if data.max is not None:
        fai(ERRORI, risorse.imposta_formula_max, db, r, data.max.base, data.max.righe(), data.max.fonte)
    db.commit()
    return _risorse(db, id=risorsa_id)


@router.post("/risorse/{risorsa_id}/archivia", responses=RISP.forma(RISP.SezRisorse))
def archivia_risorsa(risorsa_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, risorse.archivia, db, risorsa_id, True)
    db.commit()
    return _risorse(db, id=risorsa_id)


@router.post("/risorse/{risorsa_id}/ripristina", responses=RISP.forma(RISP.SezRisorse))
def ripristina_risorsa(risorsa_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, risorse.archivia, db, risorsa_id, False)
    db.commit()
    return _risorse(db, id=risorsa_id)


@router.put("/risorse/{risorsa_id}/rigenerazioni/{contesto_id}", responses=RISP.forma(RISP.SezRisorse))
def imposta_rigenerazione(risorsa_id: int, contesto_id: int, data: RigenerazioneIn, db: Session = Depends(get_db)):
    """Crea o sostituisce la regola di rigenerazione della risorsa in quel contesto (una sola per contesto)."""
    r = _risorsa(db, risorsa_id)
    fai(ERRORI, risorse.trova_contesto, db, contesto_id)
    gia = next((g for g in r.rigenerazioni if g.contesto_id == contesto_id), None)
    chiave = None
    if data.mostra:  # la chiave non la scrive il Master: resta quella che c'è, oppure ne nasce una
        chiave = gia.chiave if gia is not None and gia.chiave else risorse.chiave_nuova(db, r, contesto_id)
    fai(ERRORI, risorse.imposta_rigenerazione, db, r, contesto_id, base=data.base, termini=data.righe(),
         ogni_secondi=data.ogni_secondi, chiave=chiave, etichetta=(data.etichetta or "").strip() or None,
         unita=(data.unita or "").strip(), fonte=data.fonte)
    db.commit()
    return _risorse(db, id=risorsa_id)


@router.delete("/risorse/{risorsa_id}/rigenerazioni/{contesto_id}", responses=RISP.forma(RISP.SezRisorse))
def togli_rigenerazione(risorsa_id: int, contesto_id: int, db: Session = Depends(get_db)):
    """Senza una regola per un contesto, in quel contesto la risorsa non si rigenera (D26)."""
    r = _risorsa(db, risorsa_id)
    if not any(g.contesto_id == contesto_id for g in r.rigenerazioni):
        raise HTTPException(404, "Regola di rigenerazione non trovata.")
    risorse.togli_rigenerazione(db, r, contesto_id)
    db.commit()
    return _risorse(db, id=risorsa_id)


@router.put("/risorse/{risorsa_id}/personaggi/{pg_id}", responses=RISP.forma(RISP.SezRisorse))
def assegna_risorsa(risorsa_id: int, pg_id: int, db: Session = Depends(get_db)):
    """Dà la risorsa a un PG (D9: una risorsa del catalogo si possiede se è stata assegnata). Parte dal massimo. Se la
    risorsa segue una statistica, il PG riceve anche quella, a zero (D37)."""
    r, c = _risorsa(db, risorsa_id), pg_esistente(db, pg_id)
    if r.di_sistema:
        raise HTTPException(422, f"{r.codice} è una risorsa di sistema: la hanno tutti.")
    if r.voce.stato == "archiviata":
        raise HTTPException(422, "Una risorsa archiviata non si assegna: riportala prima nel catalogo.")
    if not any(x["id"] == risorsa_id for x in risorse.possedute(c, statistiche.righe(c))):
        fai(ERRORI, risorse.assegna, db, c, risorsa_id)
    db.commit()
    return _risorse(db, id=risorsa_id)


@router.delete("/risorse/{risorsa_id}/personaggi/{pg_id}", responses=RISP.forma(RISP.SezRisorse))
def togli_risorsa(risorsa_id: int, pg_id: int, db: Session = Depends(get_db)):
    """Toglie la risorsa a un PG. Se la risorsa segue una statistica, si toglie anche quella (D37)."""
    r, c = _risorsa(db, risorsa_id), pg_esistente(db, pg_id)
    fai(ERRORI, risorse.togli, db, c, r.voce_id)
    db.commit()
    return _risorse(db, id=risorsa_id)


@router.post("/contesti", status_code=201, responses=RISP.forma(RISP.SezRisorse, 201))
def crea_contesto(data: ContestoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = fai(ERRORI, risorse.crea_contesto, db, data.nome, turno_scontro=data.turno_scontro, riposo_secondi=data.riposo_secondi,
             descrizione=(data.descrizione or "").strip() or None, creata_da=user.id)
    fai(ERRORI, risorse.modifica_contesto, db, c.voce_id, alias=data.alias or ())
    db.commit()
    return _risorse(db, id=c.voce_id)


@router.patch("/contesti/{contesto_id}", responses=RISP.forma(RISP.SezRisorse))
def modifica_contesto(contesto_id: int, data: ContestoModifica, db: Session = Depends(get_db)):
    """`turno_scontro` vero sposta qui il ruolo di contesto del turno; `riposo_secondi` con un numero sposta qui
    quello del riposo, vuoto (`null`) lo toglie."""
    campi = _campi(data)
    if "turno_scontro" in campi and campi["turno_scontro"] is None:
        raise HTTPException(422, "«turno_scontro» è vero o falso.")
    fai(ERRORI, risorse.modifica_contesto, db, contesto_id, **campi)
    db.commit()
    return _risorse(db, id=contesto_id)


@router.post("/contesti/{contesto_id}/archivia", responses=RISP.forma(RISP.SezRisorse))
def archivia_contesto(contesto_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, risorse.archivia_contesto, db, contesto_id, True)
    db.commit()
    return _risorse(db, id=contesto_id)


@router.post("/contesti/{contesto_id}/ripristina", responses=RISP.forma(RISP.SezRisorse))
def ripristina_contesto(contesto_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, risorse.archivia_contesto, db, contesto_id, False)
    db.commit()
    return _risorse(db, id=contesto_id)


# ---------------------------------------------------------------- sfere, domini divini, dei

Giudizio = Literal["S", "N", "W", "D"]


class SferaIn(Corpo):
    """`codice` = ciò che la Forgia mostra sui pulsanti e che le abilità salvano («Vis»): non cambia più. `campo` =
    ciò che la sfera governa. `giudizi` = {id dell'altra sfera: giudizio}; per le altre vale `compat_predefinita`."""
    codice: str = Field(min_length=1, max_length=40, pattern=r"^\S+$")
    nome: str | None = Field(None, min_length=1, max_length=120)
    elemento: str | None = Field(None, max_length=40)
    campo: str | None = Testo
    compat_predefinita: Giudizio = "N"
    nota_compat: str | None = Testo
    metamagia_nome: str | None = Field(None, max_length=80)
    metamagia_testo: str | None = Testo
    pura: bool = False
    note_gradi: str | None = Testo
    alias: list[str] | None = Alias
    giudizi: dict[int, Giudizio | None] | None = None


class SferaModifica(Corpo):
    nome: str | None = Field(None, min_length=1, max_length=120)
    elemento: str | None = Field(None, max_length=40)
    campo: str | None = Testo
    compat_predefinita: Giudizio | None = None
    nota_compat: str | None = Testo
    metamagia_nome: str | None = Field(None, max_length=80)
    metamagia_testo: str | None = Testo
    pura: bool | None = None
    note_gradi: str | None = Testo
    alias: list[str] | None = Alias
    giudizi: dict[int, Giudizio | None] | None = None


class DominioModifica(Corpo):
    """`genitore_id` = il dominio da cui deriva (D152), per id; `null` = da nessuno."""
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo
    alias: list[str] | None = Alias
    genitore_id: int | None = None


Voti = Field(None, max_length=30)
TRATTI = ("statistiche", "concessioni", "bonus", "modificatori")  # D137: ciò che il dio dà, lo scrive app/devozione.py


class DioIn(Corpo):
    """Il dio nasce con il suo dominio (D152): `dominio` = il suo nome, obbligatorio (D158, D475), `dominio_genitore_id`
    = il dominio da cui deriva, per id (non indicato: quello di Luxor, «Luce»; `null`: da nessuno). `ambito` = ciò su
    cui regna. `affini` = le nature di miracolo del suo dominio (chiavi di `nature` nella risposta). `voti` = elenco di
    testi.
    **Ciò che il dio dà** (D137: il dio è una fonte, come una classe), come per titoli, talenti, classi e razze:
    `statistiche` = le statistiche che dà [{statistica_id, valore, vincolata}] (D113 §3, l'elenco intero);
    `concessioni` = [{id?, oggetto_id, vincolata, parametri, limite_consegne}] (l'elenco intero); `bonus` = [{nome?,
    vincolata, modificatori}]: ogni bonus diventa una passiva concessa, e si aggiunge (D82). `modificatori` è
    rifiutato se non è vuoto: un dio non porta modificatori diretti."""
    nome: str = Nome
    dominio: str | None = Field(None, max_length=120)
    dominio_genitore_id: int | None = None
    epiteto: str | None = Field(None, max_length=120)
    tono: str | None = Testo
    ambito: str | None = Testo
    voti: list[str] | None = Voti
    affini: list[str] | None = Field(None, max_length=20)
    alias: list[str] | None = Alias
    statistiche: list[SF.RigaIn] | None = Field(None, max_length=SF.MAX_RIGHE)
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    bonus: list[CONC.BonusIn] | None = Field(None, max_length=CONC.MAX_BONUS)
    modificatori: list | None = None


class DioModifica(Corpo):
    nome: str | None = Field(None, min_length=1, max_length=120)
    dominio_id: int | None = None
    # D475: ogni dio ha il suo dominio; un nome qui è rifiutato (si rinomina con i domini)
    dominio: str | None = Field(None, max_length=120)
    dominio_genitore_id: int | None = None
    epiteto: str | None = Field(None, max_length=120)
    tono: str | None = Testo
    ambito: str | None = Testo
    voti: list[str] | None = Voti
    affini: list[str] | None = Field(None, max_length=20)
    alias: list[str] | None = Alias
    statistiche: list[SF.RigaIn] | None = Field(None, max_length=SF.MAX_RIGHE)
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    bonus: list[CONC.BonusIn] | None = Field(None, max_length=CONC.MAX_BONUS)
    modificatori: list | None = None


def _magia(db: Session, **extra) -> dict:
    # D137: ogni dio con ciò che dà (statistiche, concessioni) e chi gli è devoto; ciò che l'editor può concedere
    # D157: da quale dominio deriva un dio nuovo se il Master non lo cambia (l'editor lo mostra già scelto)
    return {**extra, "sfere": sfere.per_editor(db), "domini": dei.domini_editor(db),
            "dominio_di_partenza": dei.dominio_di_partenza(db),
            "dei": devozione.con_tratti(db, dei.per_editor(db)), **devozione.per_editor(db),
            "giudizi": [{"key": k, "nome": v["name"], "tono": v["tone"]} for k, v in rules.COMPAT_LEVELS.items()],
            "nature": [{"key": n["key"], "nome": n["name"], "testo": n["text"]} for n in rules.MIRACLE_NATURES]}


def _non_vuoti(campi: dict, *chiavi: str) -> dict:
    for k in chiavi:
        if k in campi and campi[k] is None:
            raise HTTPException(422, f"«{k}» non può essere vuoto.")
    return campi


@router.get("/magia", responses=RISP.forma(RISP.SezMagia))
def elenco_magia(db: Session = Depends(get_db)):
    """Sfere (con i giudizi di compatibilità), domini divini e dei, archiviati compresi; più i nomi dei giudizi e le
    nature di miracolo fra cui scegliere."""
    return _magia(db)


@router.post("/sfere", status_code=201, responses=RISP.forma(RISP.SezMagia, 201))
def crea_sfera(data: SferaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Nuova sfera. È subito un tipo di danno (D41) e riceve la sua skill di conoscenza (D3: una per sfera)."""
    fai(ERRORI, status.nome_tipo_danno_libero, db, [data.codice, data.nome or ""])
    metamagia = (data.metamagia_nome.strip(), (data.metamagia_testo or "").strip()) \
        if (data.metamagia_nome or "").strip() else None
    s = fai(ERRORI, sfere.crea, db, data.codice, nome=data.nome, elemento=data.elemento or "",
             campo=(data.campo or "").strip() or None, compat_predefinita=data.compat_predefinita,
             nota_compat=(data.nota_compat or "").strip() or None, metamagia=metamagia, pura=data.pura,
             creata_da=user.id)
    fai(ERRORI, sfere.modifica, db, s.voce_id, note_gradi=data.note_gradi, alias=data.alias or (), giudizi=data.giudizi or {})
    try:
        abilita.assicura_conoscenze(db)
    except abilita.AbilitaNonValida as ex:
        raise HTTPException(422, f"Conoscenza della sfera: {ex}") from None
    db.commit()
    return _magia(db, id=s.voce_id)


@router.patch("/sfere/{sfera_id}", responses=RISP.forma(RISP.SezMagia))
def modifica_sfera(sfera_id: int, data: SferaModifica, db: Session = Depends(get_db)):
    """Il codice non cambia. Un giudizio vuoto (`null`) torna al giudizio predefinito della sfera."""
    campi = _non_vuoti(_campi(data), "compat_predefinita", "pura")
    if campi.get("nome"):
        fai(ERRORI, status.nome_tipo_danno_libero, db, [campi["nome"]], tranne=sfera_id)
    if "giudizi" in campi and campi["giudizi"] is None:
        campi["giudizi"] = {}
    fai(ERRORI, sfere.modifica, db, sfera_id, **campi)
    db.commit()
    return _magia(db, id=sfera_id)


@router.post("/sfere/{sfera_id}/archivia", responses=RISP.forma(RISP.SezMagia))
def archivia_sfera(sfera_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, sfere.archivia, db, sfera_id, True)
    db.commit()
    return _magia(db, id=sfera_id)


@router.post("/sfere/{sfera_id}/ripristina", responses=RISP.forma(RISP.SezMagia))
def ripristina_sfera(sfera_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, sfere.archivia, db, sfera_id, False)
    db.commit()
    return _magia(db, id=sfera_id)


class DominioIn(Corpo):
    """D340: un dominio senza dio (il Maleficium). `genitore_id` vuoto = è una radice."""
    nome: str = Nome
    descrizione: str | None = Testo
    alias: list[str] | None = Alias
    genitore_id: int | None = None


@router.post("/domini", status_code=201, responses=RISP.forma(RISP.CatalogoDominiNuovoEsito, 201))
def crea_dominio(data: DominioIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Un dominio senza dio (D340): avere un dio è un pezzo che a un dominio può mancare. È subito un tipo di danno
    (D41). I domini dei nuovi dei nascono con il loro dio (`POST /dei`)."""
    fai(ERRORI, status.nome_tipo_danno_libero, db, [data.nome, *(data.alias or [])])
    d = fai(ERRORI, dei.crea_dominio, db, data.nome, descrizione=data.descrizione, alias=data.alias or (),
            genitore_id=data.genitore_id, creata_da=user.id)
    db.commit()
    return _magia(db, id=d.voce_id)


@router.patch("/domini/{dominio_id}", responses=RISP.forma(RISP.SezMagia))
def modifica_dominio(dominio_id: int, data: DominioModifica, db: Session = Depends(get_db)):
    """Un dominio nasce con il suo dio (`POST /dei`, D152) o senza (`POST /domini`, D340): qui si rinomina, si descrive e si sceglie da quale dominio
    deriva (`genitore_id`). Il danno di un dominio derivato è anche danno del genitore (D41)."""
    campi = _campi(data)
    nomi = ([campi["nome"]] if campi.get("nome") else []) + list(campi.get("alias") or [])
    if nomi:
        fai(ERRORI, status.nome_tipo_danno_libero, db, nomi, tranne=dominio_id)
    fai(ERRORI, dei.modifica_dominio, db, dominio_id, **campi)
    db.commit()
    return _magia(db, id=dominio_id)


@router.post("/domini/{dominio_id}/archivia", responses=RISP.forma(RISP.SezMagia))
def archivia_dominio(dominio_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, dei.archivia_dominio, db, dominio_id, True)
    db.commit()
    return _magia(db, id=dominio_id)


@router.post("/domini/{dominio_id}/ripristina", responses=RISP.forma(RISP.SezMagia))
def ripristina_dominio(dominio_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, dei.archivia_dominio, db, dominio_id, False)
    db.commit()
    return _magia(db, id=dominio_id)


@router.post("/dei", status_code=201, responses=RISP.forma(RISP.SezMagia, 201))
def crea_dio(data: DioIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    affini = fai(ERRORI, dei.nature, data.affini or [])
    if (data.dominio or "").strip():
        fai(ERRORI, status.nome_tipo_danno_libero, db, [data.dominio])
    genitore = {"dominio_genitore_id": data.dominio_genitore_id} if "dominio_genitore_id" in data.model_fields_set else {}
    g = fai(ERRORI, dei.crea, db, dei.chiave_nuova(db, data.nome), data.nome, dominio=data.dominio or "", **genitore,
             epiteto=data.epiteto or "", tono=data.tono or "", ambito=(data.ambito or "").strip() or None,
             voti=data.voti or [], affini=affini, creata_da=user.id)
    fai(ERRORI, dei.modifica, db, g.voce_id, alias=data.alias or ())
    note = fai(ERRORI, devozione.tratti, db, g.voce_id, creata_da=user.id, **_tratti_dio(data))
    db.commit()
    return _magia(db, id=g.voce_id, note=note)


def _tratti_dio(data: BaseModel) -> dict:
    """Ciò che il dio dà, dai campi presenti nella richiesta (D137), nella forma di `devozione.tratti`."""
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    if campi.get("modificatori"):
        raise HTTPException(422, f"{CONC.SENZA_MODIFICATORI} {SF.AIUTO_BONUS}")
    out: dict = {}
    if "statistiche" in campi:
        out["statistiche"] = SF.righe_di(campi["statistiche"]) or []
    if "concessioni" in campi:
        out["concessioni_"] = CONC.righe_di(campi["concessioni"]) or []
    if "bonus" in campi:
        out["bonus"] = CONC.bonus_di(campi["bonus"]) or []
    return out


@router.patch("/dei/{dio_id}", responses=RISP.forma(RISP.SezMagia))
def modifica_dio(dio_id: int, data: DioModifica, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il dominio è del dio e non si toglie né si scambia (D152, D141): `dominio_id` diverso dal suo è rifiutato; si
    rinomina e si sposta nell'albero con `PATCH /domini/{id}`. Cambiando il
    nome, quello di prima resta fra gli altri nomi. Ciò che il dio dà (`statistiche`, `concessioni`, `bonus`, D137)
    vale subito per tutti i suoi devoti (D135): le note dicono che cosa è stato consegnato."""
    tratti = _tratti_dio(data)
    if (data.dominio or "").strip():
        fai(ERRORI, status.nome_tipo_danno_libero, db, [data.dominio])
    fai(ERRORI, dei.modifica, db, dio_id, creata_da=user.id, **_non_vuoti(_campi(data, senza=TRATTI), "dominio_id"))
    note = fai(ERRORI, devozione.tratti, db, dio_id, creata_da=user.id, **tratti)
    db.commit()
    return _magia(db, id=dio_id, note=note)


@router.post("/dei/{dio_id}/archivia", responses=RISP.forma(RISP.SezMagia))
def archivia_dio(dio_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, dei.archivia, db, dio_id, True)
    db.commit()
    return _magia(db, id=dio_id)


@router.post("/dei/{dio_id}/ripristina", responses=RISP.forma(RISP.SezMagia))
def ripristina_dio(dio_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, dei.archivia, db, dio_id, False)
    db.commit()
    return _magia(db, id=dio_id)


# ---------------------------------------------------------------- bestiario

class StatisticaSpecieIn(Corpo):
    """D345: una statistica della specie, il valore al livello di riferimento e la crescita per livello."""
    statistica_id: int
    base: float = Field(0, ge=0, le=famigli.VALORE_MAX, allow_inf_nan=False)
    crescita: float = Field(0, ge=-famigli.VALORE_MAX, le=famigli.VALORE_MAX, allow_inf_nan=False)


class MossaIn(Corpo):
    """D706: quanto la specie preferisce una sua mossa (0 = nessuna preferenza)."""
    abilita_id: int
    priorita: int = Field(ge=0, le=creature.PRIORITA_MAX)


class CreaturaIn(Corpo):
    """La specie: bastano id e nome (D6). `livello_base` e `rarita` vuoti = non ancora definiti. `rarita` = la chiave
    di una rarità (`rarita[].chiave` nella risposta, passo 9). D344–D346 (revisione 0074): `statistiche` al livello di
    riferimento (il livello di base; vuoto = 1) con la crescita, `cavalcabile`, `concessioni` (le abilità che la
    specie dà ai suoi esemplari, come per ogni fonte)."""
    nome: str = Nome
    descrizione: str | None = Testo
    livello_base: int | None = Field(None, ge=0, le=creature.LIVELLO_MAX)
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome
    taglia: str | None = Field(None, max_length=20)  # D407: Fragile, Normale, Robusta; vuota = non definita
    alias: list[str] | None = Alias
    statistiche: list[StatisticaSpecieIn] | None = Field(None, max_length=famigli.STATISTICHE_MAX)
    cavalcabile: bool | None = None
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    fugge_sotto_pct: int | None = Field(None, ge=1, le=99)  # D706; vuota = combatte fino alla fine
    mosse: list[MossaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    # D368: nata al volo dall'editor delle meccaniche (la specie di un'evocazione) nasce abbozzo (D6); solo alla creazione
    abbozzo: bool = False


class CreaturaModifica(Corpo):
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo
    livello_base: int | None = Field(None, ge=0, le=creature.LIVELLO_MAX)
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome
    taglia: str | None = Field(None, max_length=20)
    alias: list[str] | None = Alias
    statistiche: list[StatisticaSpecieIn] | None = Field(None, max_length=famigli.STATISTICHE_MAX)
    cavalcabile: bool | None = None
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    fugge_sotto_pct: int | None = Field(None, ge=1, le=99)
    mosse: list[MossaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)


class CrescitaIn(Corpo):
    """D345: il moltiplicatore della crescita di una rarità."""
    valore: float = Field(gt=0, le=100, allow_inf_nan=False)


def _bestiario(db: Session, **extra) -> dict:
    """D344–D346: ogni specie porta anche le sue statistiche (con la crescita), se si cavalca e le sue concessioni;
    la sezione porta le statistiche del catalogo fra cui scegliere, ciò che si può concedere e la crescita per rarità
    (D345)."""
    defs = creature.definizioni(db)
    ids = [d["id"] for d in defs]
    stat = famigli.statistiche_specie(db, ids)
    conc = CONC.di_fonti(db, ids)
    return {**extra, "creature": [{**d, "statistiche": stat.get(d["id"], []), "concessioni": conc.get(d["id"], [])}
                                  for d in defs],
            "rarita": rules.rarita_vocabolario(), "taglie": [x["v"] for x in rules.sizes()], "crescita": [{"chiave": k, "valore": v} for k, v in regole.tutte_crescite(db).items()],
            "statistiche": [{"id": s["id"], "codice": s["codice"], "nome": s["nome"], "archiviata": s["archiviata"]}
                            for s in statistiche.definizioni(db)],
            "concedibili": CONC.per_editor(db)}


PEZZI_SPECIE = ("statistiche", "cavalcabile", "concessioni", "mosse")


def _pezzi_della_specie(db: Session, creatura_id: int, campi: dict, user_id: int | None) -> list[str]:
    """Statistiche, «cavalcabile» e concessioni della specie (D344–D346), se la richiesta li porta."""
    note: list[str] = []
    if campi.get("statistiche") is not None:
        fai(ERRORI, famigli.imposta_statistiche, db, creatura_id, [s.model_dump() for s in campi["statistiche"]])
    if campi.get("cavalcabile") is not None:
        fai(ERRORI, famigli.imposta_cavalcabile, db, creatura_id, campi["cavalcabile"])
    if campi.get("concessioni") is not None:
        note += fai(ERRORI, CONC.imposta, db, creatura_id, CONC.righe_di(campi["concessioni"]) or [],
                    applicata_da=user_id)
    if campi.get("mosse") is not None:  # D706
        fai(ERRORI, creature.imposta_mosse, db, creatura_id, [m.model_dump() for m in campi["mosse"]])
    return note


@router.get("/creature", responses=RISP.forma(RISP.SezBestiario))
def elenco_creature(db: Session = Depends(get_db)):
    """Le specie del bestiario, archiviate comprese. Un `abbozzo` è nato da un nome scritto in un incontro."""
    return _bestiario(db)


@router.post("/creature", status_code=201, responses=RISP.forma(RISP.SezBestiario, 201))
def crea_creatura(data: CreaturaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = fai(ERRORI, creature.crea, db, data.nome, descrizione=data.descrizione, livello_base=data.livello_base,
             rarita=data.rarita, taglia=data.taglia, alias=data.alias or (), creata_da=user.id, abbozzo=data.abbozzo,
             fugge_sotto_pct=data.fugge_sotto_pct)
    note = _pezzi_della_specie(db, c.voce_id, {k: getattr(data, k) for k in PEZZI_SPECIE},
                               user.id)
    db.commit()
    return _bestiario(db, id=c.voce_id, note=note)


@router.patch("/creature/{creatura_id}", responses=RISP.forma(RISP.SezBestiario))
def modifica_creatura(creatura_id: int, data: CreaturaModifica, user: User = Depends(current_user),
                      db: Session = Depends(get_db)):
    """Gli esemplari seguono la specie: la indicano per id. Un abbozzo modificato diventa una voce definita. Le
    statistiche, la crescita e le abilità concesse valgono subito per ogni esemplare (D345, D346)."""
    pezzi = PEZZI_SPECIE
    fai(ERRORI, creature.modifica, db, creatura_id, **_campi(data, senza=pezzi))
    note = _pezzi_della_specie(db, creatura_id, {k: getattr(data, k) for k in pezzi if k in data.model_fields_set},
                               user.id)
    db.commit()
    return _bestiario(db, id=creatura_id, note=note)


@router.put("/creature/crescita/{rarita}", responses=RISP.forma(RISP.SezBestiario))
def imposta_crescita(rarita: str, data: CrescitaIn, db: Session = Depends(get_db), user: User = Depends(require_master)):
    """D345: il moltiplicatore della crescita per livello delle specie di quella rarità (una regola del Master). D420:
    vale per ogni rarità del catalogo, anche una aggiunta dal Master; il cambio lascia la sua traccia (D419)."""
    if not regole.esiste(db, regole.PREFISSO_CRESCITA + rarita):
        raise HTTPException(404, "Rarità non trovata.")
    fai(ERRORI, regole.imposta, db, regole.PREFISSO_CRESCITA + rarita, data.valore, user.id)
    db.commit()
    return _bestiario(db)


@router.post("/creature/{creatura_id}/archivia", responses=RISP.forma(RISP.SezBestiario))
def archivia_creatura(creatura_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, creature.archivia, db, creatura_id, True)
    db.commit()
    return _bestiario(db, id=creatura_id)


@router.post("/creature/{creatura_id}/ripristina", responses=RISP.forma(RISP.SezBestiario))
def ripristina_creatura(creatura_id: int, db: Session = Depends(get_db)):
    fai(ERRORI, creature.archivia, db, creatura_id, False)
    db.commit()
    return _bestiario(db, id=creatura_id)


# ---------------------------------------------------------------- D495: più voci insieme

class VociInBlocco(BaseModel):
    """Le voci scelte (per id della voce, di qualunque tipo) e `campi = {archiviata: sì/no}`."""
    model_config = ConfigDict(extra="forbid")
    ids: list[int] = Field(..., min_length=1, max_length=IB.MAX)
    campi: dict


@router.patch("/in-blocco", responses=RISP.forma(RISP.CatalogoInBloccoModificaEsito))
def voci_in_blocco(data: VociInBlocco, db: Session = Depends(get_db)):
    """D495: archivia (o riporta nel catalogo) più voci insieme, con le regole di ogni tipo; tutto o niente.
    → {cambiati, nomi, testo}."""
    out = fai(IB.InBloccoNonValido, IB.voci, db, data.ids, data.campi)
    db.commit()
    return out
