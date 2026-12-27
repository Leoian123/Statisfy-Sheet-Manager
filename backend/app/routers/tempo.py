"""Il tempo fuori dagli scontri (D15): il Master sceglie chi, per quanto e facendo cosa.

Passa da `tempo.avanza_tempo`, l'unica operazione che fa passare il tempo: le risorse si rigenerano secondo le regole
del contesto scelto (sul tempo trascorso, con i decimali: D38), le durate degli status e le ricariche scalano in
qualsiasi contesto (D39). Negli scontri il tempo passa a fine turno.
**Ogni portatore passa per la stessa via** (D15, D29, D125): PG, PNG ed esemplari di creature (un famiglio, un
alleato di passaggio del gruppo). La scelta propone i membri del gruppo (`gruppi.proposti_portatori`); il Master la
cambia.
Il «Riposo del gruppo» (routers/forge.py, D56) è la stessa cosa nel contesto del riposo: usa `portatori_di` e `racconta` di
qui per trovare i portatori, scrivere la riga nel registro di ogni PG e comporre la risposta.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import portatore as PT
from .. import gruppi, inneschi, presenti, risorse, rules, tempo
from .. import status_istanze as SI
from .. import studio_al_tavolo as SAT
from .. import risposte as RISP
from ..auth import require_master
from ..db import get_db
from ..models import Character
from ..serialize import bearer_input, maxes_of, resources_of

router = APIRouter(prefix="/api/tempo", tags=["tempo"], dependencies=[Depends(require_master)])

MAX_SECONDI = 366 * 24 * 3600  # un anno di gioco in una volta sola è già molto
MAX_PORTATORI = 200


class PortatoreIn(BaseModel):
    """Un portatore, come le rotte dei gruppi e degli status lo indicano: il tipo e l'id."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura"]
    id: int


class Portatori(BaseModel):
    """Per chi passa il tempo: `portatori` (PG, PNG, esemplari di creature) e/o `char_ids` (i soli PG, come prima)."""
    model_config = ConfigDict(extra="forbid")
    char_ids: list[int] | None = Field(None, max_length=MAX_PORTATORI)
    portatori: list[PortatoreIn] | None = Field(None, max_length=MAX_PORTATORI)

    def chiavi(self) -> list[tuple[str, int]]:
        """[(tipo, id)]: prima i PG di `char_ids`, poi `portatori`."""
        return [("pg", i) for i in self.char_ids or []] + [(x.tipo, x.id) for x in self.portatori or []]


class AvanzaIn(Portatori):
    """Almeno un portatore. `muove_orologio` (D268): falso = il tempo passa solo per i portatori scelti (uno che dorme
    mentre gli altri combattono) e l'orologio della campagna resta dov'è; vero (predefinito) = passa per il mondo."""
    secondi: int = Field(gt=0, le=MAX_SECONDI)
    contesto_id: int
    muove_orologio: bool = True

    @model_validator(mode="after")
    def _qualcuno(self):
        if not (self.char_ids or self.portatori):
            raise ValueError("indica per chi passa il tempo")
        return self


def durata(secondi: int) -> str:
    """«90 secondi» → «1 min 30 s»: solo per il registro."""
    g, r = divmod(secondi, 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    parti = [f"{g} g" if g else "", f"{h} h" if h else "", f"{m} min" if m else "", f"{s} s" if s else ""]
    return " ".join(p for p in parti if p)


def tipo_di(p) -> str:
    return PT.tipo_di(p)


def portatore_out(p) -> dict:
    """{tipo, id, nome}: come la scelta mostra un portatore."""
    return {"tipo": tipo_di(p), "id": p.id, "nome": SI.nome_di(p)}


def portatori_di(db: Session, chiavi: list[tuple[str, int]]) -> list:
    """I portatori indicati da [(tipo, id)], senza doppioni e nell'ordine dato. Un portatore che non esiste è un 404."""
    out, visti = [], set()
    for tipo, pid in chiavi:
        if (tipo, pid) in visti:
            continue
        visti.add((tipo, pid))
        p = PT.corpo(PT.prendi(db, tipo, pid))
        if p is None:
            raise HTTPException(404, f"Personaggio {pid} non trovato." if tipo == "pg"
                                else f"{'PNG' if tipo == 'npc' else 'Creatura'} {pid} non trovat{'o' if tipo == 'npc' else 'a'}.")
        out.append(p)
    return out


def contesti_con_regole(db: Session) -> list[dict]:
    """I contesti non archiviati, ognuno con le regole di rigenerazione che vi valgono: [{risorsa, formula,
    ogni_secondi}] (solo da leggere). Li leggono anche i giocatori, per le routine (routers/routine.py)."""
    out = []
    for c in risorse.contesti(db):
        regole = [{"risorsa": d["codice"], "ogni_secondi": g["ogni"],
                   "formula": rules.formula_text_of(g["formula"]) or "0"}
                  for d in risorse.definizioni(db) for g in d["regen"] if g["contesto_id"] == c["id"]]
        out.append({**c, "rigenerazioni": regole})
    return out


@router.get("/contesti", responses=RISP.forma(RISP.TempoContestiEsito))
def contesti(db: Session = Depends(get_db)):
    """I contesti fra cui scegliere e la durata di un turno di scontro. Per ogni contesto, le regole di rigenerazione
    che vi valgono: [{risorsa, formula, ogni_secondi}] (solo da leggere).
    `riposo` = il contesto del «Riposo del gruppo» con la durata proposta (D56): {contesto_id, nome, secondi}, oppure
    vuoto se nessun contesto è quello del riposo. `portatori_proposti` = chi la scelta propone (D125: i membri del
    gruppo, PG, PNG ed esemplari di creature: [{tipo, id, nome}]), modificabili; `proposti` = gli id dei soli PG fra
    loro (come prima)."""
    out = contesti_con_regole(db)
    r = risorse.contesto_riposo(db)
    chi, origine = proposti_al_tavolo(db)
    return {"contesti": out, "turno_secondi": rules.turno_secondi(),
            "riposo": {"contesto_id": r["id"], "nome": r["nome"], "secondi": r["secondi"]} if r else None,
            "portatori_proposti": [portatore_out(p) for p in chi], "studiano": SAT.aperti(db),
            "proposti": [p.id for p in chi if isinstance(p, Character)], "proposti_origine": origine}


def proposti_al_tavolo(db: Session) -> tuple[list, str]:
    """**Chi «Il tempo passa» propone** (D510: «parte con i presenti al tavolo»), con da dove viene la scelta:
    - `sessione`: la sessione in corso dice chi è al tavolo (D406): i PG presenti, più PNG ed esemplari del gruppo
      (`gruppi.proposti_portatori`);
    - `conta`: la sessione non lo dice; i PG sono quelli del gruppo che contano nel tempo (D470: nella conta, fuori
      da un evento a cui non partecipano, non fermi), oppure, senza un gruppo con PG, tutti quelli che contano.
    Il Master aggiunge e toglie gli altri dalla finestra."""
    from .. import sessioni  # import locale, come in app/gruppi.py
    chi = gruppi.proposti_portatori(db)
    if sessioni.presenti(db) is not None:
        return chi, "sessione"
    elenco = presenti.presenti(db)
    contano = {x["pg"].id for x in elenco if x["conta"] and not x["fermo"]}
    if any(isinstance(p, Character) for p in chi):
        return [p for p in chi if not isinstance(p, Character) or p.id in contano], "conta"
    return [x["pg"] for x in elenco if x["pg"].id in contano] + chi, "conta"


def racconta(e: dict, intestazione: str, coda: list[str] | None = None, sempre: bool = False) -> dict:
    """Ciò che il tempo ha fatto a un portatore (`e` = il suo esito di `tempo.avanza_tempo`). Per un PG scrive una
    riga nel registro del combattimento, che legge anche il giocatore e quindi non nomina gli status nascosti (D53);
    ritorna la voce della risposta per il Master, che nomina tutto. La riga si scrive se una risorsa è cambiata, se
    uno status ha agito o è terminato, se un'abilità è tornata pronta, se c'è una `coda` (altre cose da dire) oppure
    `sempre`. PNG ed esemplari di creature non hanno quel registro: per loro c'è solo la risposta."""
    c = e["portatore"]
    regen = {k: g for k, g in e["rigenerazione"].items() if g["gain"]}
    scaduti = [x["nome"] for x in e["durata_status"]["scaduti"]]
    pronte = list(e["ricariche"]["pronte"])
    parti = [f"{g['label']} {rules.fmt_delta(g['gain'])}" for g in regen.values()] + SI.racconto(e["durata_status"])
    if pronte:
        parti.append("di nuovo pronte: " + ", ".join(pronte))
    parti += list(coda or [])
    if isinstance(c, Character) and (parti or sempre):
        combat = {"position": "Mischia", "turn": 1, "log": [], **(c.combat or {})}
        rules.add_log(combat, intestazione + (": " + ", ".join(parti) if parti else "") + ".")
        c.combat = combat
    ri = bearer_input(c)
    return {"tipo": tipo_di(c), "id": c.id, "name": SI.nome_di(c), "recuperato": {k: g["gain"] for k, g in regen.items()},
            "resources": resources_of(ri), "maxes": maxes_of(ri), "scaduti": scaduti, "pronte": pronte,
            "scatti": [{k: t[k] for k in ("nome", "scatti", "hp", "nascosto")}
                       for t in e["durata_status"]["scatti"] if t["hp"]],
            "a_terra": bool(e["durata_status"]["a_terra"]),
            # D214, pacchetto F: ciò che hanno fatto gli inneschi delle passive mentre il tempo passava (per il Master)
            "registro": list(e["durata_status"].get("registro") or [])}


@router.post("/avanza", responses=RISP.forma(RISP.TempoAvanzaNuovoEsito))
def avanza(data: AvanzaIn, db: Session = Depends(get_db)):
    """Fa passare `secondi` per i portatori scelti (PG, PNG, esemplari di creature), nel contesto scelto, e l'orologio
    della campagna avanza di altrettanto (D261: è il Master che fa passare il tempo del tavolo), a meno che il Master
    non scelga di farlo passare solo per loro (`muove_orologio` falso, D268). Ogni PG
    riceve una riga nel registro del combattimento se una risorsa è cambiata, se uno status ha agito o è terminato, o
    se un'abilità è tornata pronta.
    Ritorna, per ogni portatore ({tipo, id, name}), quanto ha recuperato (valori esatti, D38), le risorse di adesso, i
    nomi degli status scaduti (`scaduti`), ciò che hanno fatto i danni e le cure a turno (`scatti`: [{nome, scatti,
    hp, nascosto}] per ogni status che ha cambiato gli HP, D48), se gli HP sono arrivati a zero (`a_terra`) e le
    abilità o le cariche tornate pronte (`pronte`, D39, D166), e le righe di registro che hanno scritto gli inneschi
    delle passive (`registro`, D214). `inneschi` = gli inneschi (D358) scattati in questo passo, che aspettano il
    Master: [{id, azione, scatti, avviso}]. `fermi` = i PG scelti che non hanno vissuto il tempo perché fermi nel
    tempo (D471): [{tipo, id, nome}]. `secondi` = quanti ne sono passati davvero: meno di quelli chiesti se `fermata`
    (D719: ciò che un PG sta studiando l'ha colpito per la prima volta). Il presente di ogni PG che lo vive avanza di `secondi` (D469).
    La risposta è per il Master e nomina tutto; la riga nel registro del PG, che legge anche il giocatore, non nomina
    gli status nascosti (D53)."""
    if not any(c["id"] == data.contesto_id for c in risorse.contesti(db)):
        raise HTTPException(404, "Contesto non trovato.")
    chi = portatori_di(db, data.chiavi())
    nome = next(c["nome"] for c in risorse.contesti(db) if c["id"] == data.contesto_id)
    prima = inneschi.conta_scatti(db)  # D358: quali inneschi scattano in questo passo
    fe = presenti.fermi(db)  # D471: chi è fermo nel tempo non vive questo tempo
    fermi = [portatore_out(p) for p in chi if isinstance(p, Character) and p.id in fe]
    try:
        esiti, passati, fermata = SAT.passa(db, chi, data.secondi, data.contesto_id)  # D719: si ferma al primo danno di ciò che si studia
        # D261: è il tempo del tavolo; D268: il Master può farlo passare solo per chi ha scelto
        ora = tempo.avanza_orologio(db, passati) if data.muove_orologio else tempo.ora_di_gioco(db)
    except tempo.TempoNonValido as e:
        raise HTTPException(422, str(e)) from None
    out = [racconta(e, f"Passano {durata(passati)} ({nome})") for e in esiti]
    scattati = inneschi.nuovi_scatti(db, prima)
    db.commit()
    return {"secondi": passati, "fermata": fermata, "contesto": {"id": data.contesto_id, "nome": nome}, "personaggi": out,
            "ora_gioco": ora, "inneschi": scattati, "fermi": fermi}


@router.get("/orologio", responses=RISP.forma(RISP.Orologio))
def orologio(db: Session = Depends(get_db)):
    """L'orologio della campagna (D261): {ora_gioco (secondi di gioco dall'apertura dell'MMO, D269), calendario
    (D380: {secondi, testo, date}, `tempo.calendario`)}."""
    ora = tempo.ora_di_gioco(db)
    return {"ora_gioco": ora, "calendario": tempo.calendario(db, ora)}


class OrologioIn(BaseModel):
    """D269: l'ora a cui il Master regola l'orologio della campagna, in secondi dall'apertura dell'MMO.
    `anteprima` vero = non cambia nulla, dice solo quali scadenze l'ora nuova attraverserebbe."""
    model_config = ConfigDict(extra="forbid")
    ora_gioco: int = Field(ge=0, le=tempo.ORA_MAX)
    anteprima: bool = False


@router.put("/orologio", responses=RISP.forma(RISP.TempoOrologioScrittoEsito))
def regola_orologio(data: OrologioIn, db: Session = Depends(get_db)):
    """**Il Master regola l'orologio della campagna** (D269), avanti o indietro, senza far passare il tempo per
    nessuno (è una correzione dell'ora, non tempo vissuto: risorse, status e ricariche non si muovono).
    L'avviso dice le scadenze dei finali che il cambio attraversa (`scadenze`): andando avanti i finali aperti la cui
    ora arriva **scadono**; andando indietro i finali scaduti la cui ora torna nel futuro **si riaprono**. Solo i
    finali di partecipazioni aperte: un finale raggiunto o di una partecipazione chiusa dal Master resta com'è, in tutti
    e due i versi. Con `anteprima` non cambia nulla.
    Ritorna {ora_gioco, prima, calendario, anteprima, scadenze: [{effetto: scade|riapre, missione_id, missione,
    partecipazione_id, titolare, finale_id, finale, scade_a}], avviso: il testo per il Master (vuoto se nessuna)}."""
    from .. import missioni as MS  # import locale: le missioni caricano il tempo
    prima = tempo.ora_di_gioco(db)
    scadenze = MS.scadenze_attraversate(db, prima, data.ora_gioco)
    ora = prima
    if not data.anteprima:
        try:
            ora = tempo.imposta_orologio(db, data.ora_gioco, segue=True)  # D468: i presenti all'ora la seguono
        except tempo.TempoNonValido as e:
            raise HTTPException(422, str(e)) from None
        db.commit()
    return {"ora_gioco": ora, "prima": prima, "calendario": tempo.calendario(db, ora), "anteprima": data.anteprima,
            "scadenze": scadenze, "avviso": MS.avviso_scadenze(scadenze)}
