"""Catalogo delle abilità e categorie delle skill (passo 7a; D1, D3, D16, D20, D34, D41, D60). Solo Master.

Il Master elenca, crea, modifica, archivia e riporta nel catalogo le definizioni di base (incantesimi, miracoli,
skill, passive e attive dei titoli) e cura l'elenco delle categorie delle skill. Una modifica vale subito per tutti
quelli che conoscono l'abilità; nulla si cancella.

Tutto si indica per id: dio, sfere, categoria, skill da cui un ramo deriva. Solo dentro la meccanica (`mech`) si
accettano ancora i nomi dei tipi di danno e degli status, come li scrive l'editor delle meccaniche: diventano
riferimenti in un punto solo (`abilita.mech_da_nomi`) e così si salvano.
Dare un'abilità del catalogo a un personaggio arriva con il passo 7b.
Passo 9 (D9, D17): una **passiva** porta righe di modificatore (`modificatori`, come gli status; fonte `passiva`),
che valgono per chi la conosce. È così che la passiva «Re dei Giochi» porta il divisore del Bonus Fortuna a 50. Le
righe le scrive app/modificatori.py, che rifiuta i modificatori su ogni altro tipo di abilità.
D112: una **passiva** può avere una condizione d'uso, `vale_usando_id` («vale usando quell'abilità o un suo
discendente»; vuoto = nessuna). Ogni abilità torna con `vale_usando_id` e `vale_usando` ({id, nome} oppure null).
D121: una **passiva** con un comportamento che chiede un dato (resistenza, vulnerabilità, statistica modificata) lo
porta in `dati` = {comportamento: [elemento]}: `{"tipo_danno": riferimento}` (oppure `"*"`, ogni tipo di danno: solo
per la resistenza), `{"statistica_id": id}` o `{"derivata": chiave}`. Senza il dato non si salva (422).
D120: `aggiunte` = [{status_id, aggiunge_status_id, valore}] («quando applica X, l'istanza porta anche ciò che fa Y»).
D122: `eccezioni` = [{status_id, priorita}] («gli status X che applica si uniscono comunque»).
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import abilita, conti_lavoro, dei, forge, rules, sfere, statistiche, status
from .. import catalogo as catalogo_voci
from .. import dati_comportamento as DC
from .. import modificatori as MOD
from .. import passive_status as PS
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/abilita", tags=["abilita"], dependencies=[Depends(require_master)])

Tipo = Literal["incantesimo", "miracolo", "skill", "passiva", "attiva"]


class AbilitaIn(BaseModel):
    """`mech` = la meccanica come la scrive l'editor (app/mech.py); vuota = non ancora definita. `sfere` = id delle
    sfere di un incantesimo; `dio_id`, `potenza_a`, `potenza_b`, `potenza_c` solo per un miracolo (D67: la potenza è
    `(1 + c × (grado − 1)) × (a + b × Fede)`; `c` vuoto vale 1, 0 = il grado non conta); `sfera_id` (la skill è la
    conoscenza di quella sfera), `deriva_da_id` (è un ramo di quella skill) e `categoria_id` solo per una skill.
    `x_ciclo` vuoto = 10."""
    model_config = ConfigDict(extra="forbid")
    tipo: Tipo
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    mech: dict[str, Any] | None = None
    dio_id: int | None = None
    potenza_a: float | None = Field(None, ge=-1e9, le=1e9, allow_inf_nan=False)
    potenza_b: float | None = Field(None, ge=-1e9, le=1e9, allow_inf_nan=False)
    potenza_c: float | None = Field(None, ge=0, le=1e6, allow_inf_nan=False)
    sfere: list[int] | None = None
    sfera_id: int | None = None
    deriva_da_id: int | None = None
    categoria_id: int | None = None
    x_ciclo: int | None = Field(None, ge=1, le=99)
    alias: list[str] | None = Field(None, max_length=20)
    livello_lancio: int | None = Field(None, ge=1, le=10_000)  # il tetto è la regola (B2 del 05/12); solo incantesimi; vuoto = non stimato (nessun overcast)
    efficacia: int | None = Field(None, ge=1, le=999)  # vuota = vale il grado con cui l'abilità viene usata
    # solo una passiva (passo 9): ciò che cambia ai numeri di chi la conosce
    modificatori: list[MOD.RigaIn] | None = Field(None, max_length=MOD.MAX_RIGHE)
    # solo una passiva (D83): i flag di comportamento, fra quelli delle abilità (`flag` nel catalogo)
    flags: list[str] | None = Field(None, max_length=10)
    # solo una passiva (D112): la condizione d'uso, «vale usando quell'abilità o un suo discendente»; vuoto = nessuna
    vale_usando_id: int | None = None
    rarita_id: int | None = None  # D697: a quale rarità vale quando un pezzo la dà a un'opera
    dona_id: int | None = None  # solo una passiva (D698): l'abilità che dà agli oggetti che si creano
    # D723: quando il dono non arriva sempre
    dono_possibilita: float | None = Field(None, gt=0, le=100, allow_inf_nan=False)
    dono_volte: int | None = Field(None, ge=1, le=10_000)
    dono_statistica_id: int | None = None
    dono_minimo: float | None = Field(None, gt=0, le=1e9, allow_inf_nan=False)
    # solo una passiva: il dato dei comportamenti (D121), gli effetti aggiunti (D120), le eccezioni (D122)
    dati: dict[str, list[dict[str, Any]]] | None = None
    aggiunte: list[dict[str, Any]] | None = Field(None, max_length=20)
    eccezioni: list[dict[str, Any]] | None = Field(None, max_length=20)
    # D6: nata da un nome scritto al volo (una concessione, la Forgia): abbozzo, da completare. Solo alla creazione.
    abbozzo: bool = False


class AbilitaModifica(BaseModel):
    """Cambiano solo i campi presenti nella richiesta; un campo presente e vuoto (`null`) svuota quel valore.
    Il tipo non si cambia."""
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    mech: dict[str, Any] | None = None
    dio_id: int | None = None
    potenza_a: float | None = Field(None, ge=-1e9, le=1e9, allow_inf_nan=False)
    potenza_b: float | None = Field(None, ge=-1e9, le=1e9, allow_inf_nan=False)
    potenza_c: float | None = Field(None, ge=0, le=1e6, allow_inf_nan=False)
    sfere: list[int] | None = None
    sfera_id: int | None = None
    deriva_da_id: int | None = None
    categoria_id: int | None = None
    x_ciclo: int | None = Field(None, ge=1, le=99)
    alias: list[str] | None = Field(None, max_length=20)
    livello_lancio: int | None = Field(None, ge=1, le=10_000)
    efficacia: int | None = Field(None, ge=1, le=999)
    modificatori: list[MOD.RigaIn] | None = Field(None, max_length=MOD.MAX_RIGHE)
    flags: list[str] | None = Field(None, max_length=10)
    # solo una passiva (D112): la condizione d'uso, «vale usando quell'abilità o un suo discendente»; vuoto = nessuna
    vale_usando_id: int | None = None
    rarita_id: int | None = None  # D697: a quale rarità vale quando un pezzo la dà a un'opera
    dona_id: int | None = None  # solo una passiva (D698): l'abilità che dà agli oggetti che si creano
    # D723: quando il dono non arriva sempre
    dono_possibilita: float | None = Field(None, gt=0, le=100, allow_inf_nan=False)
    dono_volte: int | None = Field(None, ge=1, le=10_000)
    dono_statistica_id: int | None = None
    dono_minimo: float | None = Field(None, gt=0, le=1e9, allow_inf_nan=False)
    dati: dict[str, list[dict[str, Any]]] | None = None
    aggiunte: list[dict[str, Any]] | None = Field(None, max_length=20)
    eccezioni: list[dict[str, Any]] | None = Field(None, max_length=20)
    # solo una skill che è un ramo (D99): i genitori in più, oltre a `deriva_da_id`; diventano quelli indicati
    genitori_ids: list[int] | None = Field(None, max_length=20)


class NuovaIn(AbilitaIn):
    """La creazione dal catalogo: in più, i genitori di una skill oltre al primo (D99)."""
    genitori_ids: list[int] | None = Field(None, max_length=20)


class CategoriaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    alias: list[str] | None = Field(None, max_length=20)


class CategoriaModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    alias: list[str] | None = Field(None, max_length=20)
    primo_grado: str | None = Field(None, max_length=4000)  # D535: come si ottiene il Grado I


def _catalogo(db: Session, **extra) -> dict:
    defs = abilita.definizioni(db)
    tipi = status.tipi_danno(db)
    mods = MOD.di_voci(db, [d["id"] for d in defs if d["tipo"] == MOD.ABILITA_CON_MODIFICATORI])
    return {
        **extra,
        "abilita": [{**d, "modificatori": mods.get(d["id"], [])} for d in defs],
        "categorie": abilita.categorie(db),
        "tipi": [{"key": t, "nome": abilita.NOMI_TIPI[t]} for t in abilita.TIPI],
        "sfere": [{"id": s["id"], "codice": s["key"], "nome": s["it"], "archiviata": s["archiviata"]}
                  for s in sfere.definizioni(db)],
        "dei": [{"id": g["id"], "nome": g["name"], "dominio": g["domain"], "archiviata": g["archiviata"]}
                for g in dei.definizioni(db)],
        "rarita": [{"id": r["id"], "nome": r["nome"]} for r in conti_lavoro.scala()],  # D697: quanto vale in un'opera
        "x_predefinito": abilita.x_predefinito(),
        # i flag che un editor può mettere su una passiva (D83); quelli di un altro tipo (D398: il nucleo magico) no
        "flag": [{"v": f, "nome": catalogo_voci.FLAGS[f]} for f in abilita.FLAG if f not in abilita.FLAG_DI_TIPO],
        # D121: quale dato chiede ogni comportamento (`tipo_danno`, `statistica`; null = solo l'istanza di uno status
        # lo sa: una passiva non lo porta) e fra che cosa si sceglie
        "dati_richiesti": dict(DC.RICHIESTI), "ogni_tipo": {"rif": "*", "per": list(DC.CON_OGNI_TIPO)},
        # D127: i comportamenti che infliggono danno chiedono un tipo di danno solo
        "un_solo": list(DC.UN_SOLO),
        "tipi_danno": [{"rif": r, "nome": tipi["tipi"][r]["nome"], "origine": tipi["tipi"][r]["origine"],
                        "archiviata": tipi["tipi"][r]["archiviata"]} for r in tipi["ordine"]],
        "statistiche": [{"id": s["id"], "nome": s["nome"], "archiviata": s["archiviata"]}
                        for s in statistiche.definizioni(db)],
        "derivate": [{"key": k, "nome": v["label"]} for k, v in rules.derivate_vocabolario().items()],
        # D372: percepire e celare scelgono un campo della visione ("" = tutto) e un grado
        "campi_visione": [{"v": k, "nome": n} for k, n in DC.NOMI_CAMPI_VISIONE.items()],
        "gradi_visione": [{"v": i, "nome": n} for i, n in enumerate(DC.GRADI_VISIONE)],
        # D120, D122: gli status fra cui scegliere effetti aggiunti ed eccezioni. D132: `concede` = lo status concede
        # abilità (sue o ereditate); come effetto aggiunto non le trasmette, e l'editor lo dice con `avviso_aggiunta`
        "status": PS.per_editor(db), "avviso_aggiunta": PS.AVVISO_CONCESSIONI,
        # D121, «Migrazione»: le abilità con un comportamento senza il suo dato (non agiscono)
        "senza_dato": DC.senza_dato(db),
        # D67: ciò che l'editor propone per `c`, e per quali gradi e quali Fedi mostrare l'anteprima della potenza
        "potenza_c_predefinita": rules.potenza_c(),
        "anteprima_potenza": {"gradi": list(forge.GRADI_ANTEPRIMA), "fedi": list(forge.FEDE_ANTEPRIMA)},
    }


def _campi(data: BaseModel) -> dict:
    """Solo i campi presenti nella richiesta (a parte i modificatori, che scrive app/modificatori.py, e i genitori in
    più, `abilita.imposta_genitori`)."""
    campi = {k: getattr(data, k) for k in data.model_fields_set if k not in ("modificatori", "genitori_ids")}
    if "nome" in campi and campi["nome"] is None:
        raise HTTPException(422, "Il nome non può essere vuoto.")
    return campi


def _errore(ex: Exception) -> HTTPException:
    testo = str(ex)
    return HTTPException(404 if testo in ("Abilità non trovata.", "Categoria non trovata.") else 422, testo)


def _modificatori(db: Session, abilita_id: int, data: BaseModel) -> None:
    if "modificatori" in data.model_fields_set:
        MOD.imposta_di_voce(db, abilita_id, MOD.righe_di(data.modificatori) or [])


@router.get("", responses=RISP.forma(RISP.CatalogoAbilita))
def catalogo(db: Session = Depends(get_db)):
    """Tutte le abilità del catalogo (archiviate comprese), le categorie delle skill e ciò che serve all'editor:
    i tipi di abilità, le sfere e gli dei fra cui scegliere."""
    return _catalogo(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.CatalogoAbilita, 201))
def crea(data: NuovaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        a = abilita.crea(db, data.tipo, data.nome, creata_da=user.id,
                         **{k: v for k, v in _campi(data).items() if k not in ("tipo", "nome") and v is not None})
        _modificatori(db, a.voce_id, data)
        if data.genitori_ids:
            abilita.imposta_genitori(db, a.voce_id, data.genitori_ids)
    except (abilita.AbilitaNonValida, MOD.ModificatoreNonValido) as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _catalogo(db, id=a.voce_id)


# Le categorie stanno prima di `/{abilita_id}`: un percorso fisso non deve essere letto come un id.

@router.post("/categorie", status_code=201, responses=RISP.forma(RISP.CatalogoAbilita, 201))
def crea_categoria(data: CategoriaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        c = abilita.crea_categoria(db, data.nome, descrizione=data.descrizione, alias=data.alias or (), creata_da=user.id)
    except abilita.AbilitaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _catalogo(db, id=c.voce_id)


@router.patch("/categorie/{categoria_id}", responses=RISP.forma(RISP.CatalogoAbilita))
def modifica_categoria(categoria_id: int, data: CategoriaModifica, db: Session = Depends(get_db)):
    try:
        abilita.modifica_categoria(db, categoria_id, **_campi(data))
    except abilita.AbilitaNonValida as ex:
        raise _errore(ex) from None
    db.commit()
    return _catalogo(db, id=categoria_id)


@router.post("/categorie/{categoria_id}/archivia", responses=RISP.forma(RISP.CatalogoAbilita))
def archivia_categoria(categoria_id: int, db: Session = Depends(get_db)):
    """Una categoria archiviata non si propone più; le skill che la usano la conservano."""
    return _stato_categoria(db, categoria_id, True)


@router.post("/categorie/{categoria_id}/ripristina", responses=RISP.forma(RISP.CatalogoAbilita))
def ripristina_categoria(categoria_id: int, db: Session = Depends(get_db)):
    return _stato_categoria(db, categoria_id, False)


def _stato_categoria(db: Session, categoria_id: int, archiviata: bool) -> dict:
    try:
        abilita.archivia_categoria(db, categoria_id, archiviata)
    except abilita.AbilitaNonValida as ex:
        raise _errore(ex) from None
    db.commit()
    return _catalogo(db, id=categoria_id)


@router.patch("/{abilita_id}", responses=RISP.forma(RISP.CatalogoAbilita))
def modifica(abilita_id: int, data: AbilitaModifica, db: Session = Depends(get_db)):
    """Cambia la definizione: vale subito per tutti quelli che la conoscono (D1)."""
    try:
        genitori = data.genitori_ids if "genitori_ids" in data.model_fields_set else None
        if genitori is not None:  # si tolgono prima: il primo genitore nuovo può essere uno di quelli in più di adesso
            abilita.imposta_genitori(db, abilita_id, [])
        abilita.modifica(db, abilita_id, **_campi(data))
        if genitori:
            abilita.imposta_genitori(db, abilita_id, genitori)
        _modificatori(db, abilita_id, data)
    except abilita.AbilitaNonValida as ex:
        raise _errore(ex) from None
    except MOD.ModificatoreNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _catalogo(db, id=abilita_id)


@router.post("/{abilita_id}/archivia", responses=RISP.forma(RISP.CatalogoAbilita))
def archivia(abilita_id: int, db: Session = Depends(get_db)):
    """Un'abilità archiviata non si propone più; chi la conosce la conserva. Nulla si cancella."""
    return _stato(db, abilita_id, True)


@router.post("/{abilita_id}/ripristina", responses=RISP.forma(RISP.CatalogoAbilita))
def ripristina(abilita_id: int, db: Session = Depends(get_db)):
    return _stato(db, abilita_id, False)


def _stato(db: Session, abilita_id: int, archiviata: bool) -> dict:
    try:
        abilita.archivia(db, abilita_id, archiviata)
    except abilita.AbilitaNonValida as ex:
        raise _errore(ex) from None
    db.commit()
    return _catalogo(db, id=abilita_id)
