"""Istanze di status: tabella `status_istanza` (passo 6b della migrazione a entità, docs/migrazione/SCHEMA.md §4.6;
D4, D12, D15).

Uno status addosso a qualcuno è una riga collegata alla definizione del catalogo (`status_id`) e al **portatore**: un
PG, un PNG o l'esemplare di una creatura. Resta addosso anche fuori dagli scontri (D4).

È il solo modulo che legge e scrive la tabella. **Le vie di scrittura sono tre** (D4): `applica`, `rimuovi`,
`modifica`. Tutto il resto è scritto sopra queste:
- `applica_con_regole`: ciò che fa il Master quando dà uno status a qualcuno, in qualunque momento. Valgono le stesse
  regole di uno scontro (stack che si sommano, soglia, invisibilità e rivelato, combinazioni proposte al Master)
  perché le applica lo stesso codice: `engine.add_status`, su uno stato con il solo portatore;
- `carica` / `salva`: lo scontro lavora su una copia degli status dentro il suo stato (il motore non tocca il
  database). Prima di ogni azione la copia si rilegge dalle tabelle, che sono la verità; dopo, le differenze si
  riportano sulle tabelle con le tre operazioni, nella stessa transazione che salva lo scontro;
- `passa_tempo`: la reazione al tempo «durata degli status» (D15), registrata in app/tempo.py. Usa `status.passa`,
  la stessa funzione del motore a fine turno;
- `combina`: l'esito accettato di una richiesta `combinazione_status` fuori da uno scontro.

Le etichette senza meccanica (un nome che non è nel catalogo, D4) non sono istanze: restano nello stato dello scontro.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import creature, rules
from . import engine as E
from . import status as ST
from . import tipi_danno as TD
from .models import Character, CreaturaIstanza, Npc, Status, StatusIstanza

log = logging.getLogger("statisfy.status")

Portatore = Character | Npc | CreaturaIstanza
COLONNA = {Character: "pg_id", Npc: "npc_id", CreaturaIstanza: "creatura_id"}
MODELLO = {v: k for k, v in COLONNA.items()}
TIPI = {"pg": Character, "npc": Npc, "creatura": CreaturaIstanza}  # come le rotte indicano il tipo di portatore
MAX_SECONDI = 366 * 24 * 3600
STACK_MAX = 99
_STESSO = object()  # «non cambiare questo campo»
_SOLO = "x"  # id del portatore nello stato di lavoro usato fuori dagli scontri


class IstanzaNonValida(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- portatori

def chiave_di(p: Portatore) -> dict:
    """{"pg_id": 3}: il portatore come colonna e id, la forma usata nei contenuti delle richieste e nello stato."""
    return {COLONNA[type(p)]: p.id}


def portatore(db: Session, chiave: dict) -> Portatore | None:
    """Il portatore indicato da {"pg_id": 3} (o npc_id, creatura_id); None se non esiste più."""
    for col, pid in (chiave or {}).items():
        if col in MODELLO and isinstance(pid, int) and not isinstance(pid, bool):
            return db.get(MODELLO[col], pid)
    return None


def nome_di(p: Portatore) -> str:
    return creature.nome_di(p) if isinstance(p, CreaturaIstanza) else p.name


def _righe(db: Session, p: Portatore) -> list[StatusIstanza]:
    col = getattr(StatusIstanza, COLONNA[type(p)])
    return list(db.scalars(select(StatusIstanza).where(col == p.id).order_by(StatusIstanza.id)))


# ---------------------------------------------------------------- le tre operazioni (le sole che scrivono)

def _durata(durata_s) -> int | None:
    if durata_s is None:
        return None
    if isinstance(durata_s, bool) or not isinstance(durata_s, int) or not 1 <= durata_s <= MAX_SECONDI:
        raise IstanzaNonValida("La durata è un numero intero di secondi da 1 in su (al massimo un anno), "
                               "oppure vuota per uno status perenne.")
    return durata_s


def _stack(stack) -> int:
    if isinstance(stack, bool) or not isinstance(stack, int) or not 1 <= stack <= STACK_MAX:
        raise IstanzaNonValida(f"Gli stack sono un numero intero da 1 a {STACK_MAX}.")
    return stack


def _valore(valore) -> float:
    v = rules.num(valore)
    if not -1e9 <= v <= 1e9:
        raise IstanzaNonValida("Intensità fuori scala.")
    return float(v)


def applica(db: Session, p: Portatore, status_id: int, *, durata_s: int | None = None, stack: int = 1,
            valore: float = 0, etichetta: str | None = None, chiave: str | None = None, polarita: str | None = None,
            tipo_danno_voce_id: int | None = None, origine_voce_id: int | None = None,
            applicata_da: int | None = None) -> StatusIstanza:
    """**Applica**: mette addosso al portatore una nuova istanza dello status. `durata_s` vuoto = perenne.
    L'origine è facoltativa (D4): vuota = l'ha applicato il Master. Non controlla le regole del gioco (stack che si
    sommano, soglia, combinazioni): quelle stanno in `applica_con_regole` e nel motore, che finiscono qui."""
    if not isinstance(status_id, int) or isinstance(status_id, bool) or db.get(Status, status_id) is None:
        raise IstanzaNonValida("Non è uno status del catalogo.")
    if polarita is not None and polarita not in ST.POLARITA:
        raise IstanzaNonValida(f"La polarità di uno status è una fra: {', '.join(ST.POLARITA)}.")
    r = StatusIstanza(**chiave_di(p), status_id=status_id, durata_s=_durata(durata_s), stack=_stack(stack),
                      valore=_valore(valore), etichetta=(str(etichetta)[:120] or None) if etichetta else None,
                      chiave=(str(chiave)[:40] or None) if chiave else None, polarita=polarita,
                      tipo_danno_voce_id=tipo_danno_voce_id,
                      origine_voce_id=origine_voce_id, applicata_da=applicata_da, applicata_at=_ora())
    db.add(r)
    db.flush()
    return r


def rimuovi(db: Session, r: StatusIstanza) -> None:
    """**Rimuovi**: toglie l'istanza dal portatore."""
    db.delete(r)
    db.flush()


def modifica(db: Session, r: StatusIstanza, *, durata_s=_STESSO, stack=_STESSO, valore=_STESSO) -> StatusIstanza:
    """**Modifica**: allunga, accorcia o rende perenne (`durata_s` vuoto) un'istanza, ne cambia gli stack o
    l'intensità. Non tocca la definizione né le altre istanze (D4)."""
    if durata_s is not _STESSO:
        r.durata_s = _durata(durata_s)
    if stack is not _STESSO:
        r.stack = _stack(stack)
    if valore is not _STESSO:
        r.valore = _valore(valore)
    db.flush()
    return r


def istanza(db: Session, istanza_id: int) -> StatusIstanza | None:
    return db.get(StatusIstanza, istanza_id)


def portatore_di(db: Session, r: StatusIstanza) -> Portatore | None:
    return portatore(db, {c: getattr(r, c) for c in MODELLO if getattr(r, c) is not None})


# ---------------------------------------------------------------- lettura

def di(db: Session, p: Portatore) -> list[dict]:
    """Gli status che il portatore ha addosso, come li mostra la scheda: [{id, status_id, nome, descrizione, polarita,
    durata_s (None = perenne), turni (la durata in turni di scontro, 0 = perenne), stack, valore, chiave,
    tipo_danno, origine_voce_id, applicata_at}], nell'ordine in cui sono arrivati. `chiave` è ciò che si mostra (la
    statistica di combattimento modificata, o il nome del tipo di danno); `tipo_danno` è il riferimento del tipo di
    danno (D41), vuoto se lo status non ne riguarda uno."""
    out = []
    righe = _righe(db, p)
    tipi = ST.tipi_danno(db) if any(r.tipo_danno_voce_id is not None for r in righe) else None
    for r in righe:
        d = db.get(Status, r.status_id)
        out.append({"id": r.id, "status_id": r.status_id, "nome": r.etichetta or d.voce.nome,
                    "descrizione": d.voce.descrizione or "", "polarita": r.polarita or d.polarita,
                    "durata_s": r.durata_s, "turni": ST.turni_di(r.durata_s), "stack": r.stack,
                    "valore": rules.clean(r.valore),
                    "chiave": TD.nome(tipi, TD.rif_voce(r.tipo_danno_voce_id)) if r.tipo_danno_voce_id is not None else r.chiave or "",
                    "tipo_danno": TD.da_colonne(r.chiave if r.chiave in TD.SISTEMA else None, r.tipo_danno_voce_id),
                    "origine_voce_id": r.origine_voce_id,
                    "applicata_at": r.applicata_at})
    return out


# ---------------------------------------------------------------- fra le righe e lo stato del motore

def _per_motore(tab: dict, r: StatusIstanza) -> dict:
    """Una riga nella forma che il motore tiene nello stato (engine.py, «Status»). `fonte` è vuota: chi l'ha causato
    è un combattente dello scontro in cui è nato, e fuori da quello non c'è più."""
    d = ST.definizione(tab, r.status_id)
    flags = d.get("flags") or ()
    st = {"nome": r.etichetta or d.get("nome") or f"status {r.status_id}",
          "polarita": r.polarita or d.get("polarita") or "cattivo", "stack": r.stack, "turni": 0,
          "valore": rules.clean(r.valore), "stat": TD.da_colonne(r.chiave, r.tipo_danno_voce_id) or "", "fonte": "",
          "mod": {f: True for f in flags if f in ST.MODIFICATORI}, "dispellabile": d.get("dispellabile", True),
          "negativo": "valore_negativo" in flags, "status_id": r.status_id, "durata_s": None, "istanza": r.id}
    ST.imposta_durata(st, r.durata_s)
    if r.origine_voce_id is not None:
        st["origine"] = r.origine_voce_id
    return st


def _campi(tab: dict, st: dict) -> dict:
    """Ciò che di un'istanza dello stato si salva sulla riga."""
    d = ST.definizione(tab, st.get("status_id"))
    pol = st.get("polarita")
    durata = ST.durata_di(st)
    # A cosa si riferisce: un tipo di danno nato da una voce è una foreign key (D41), il resto è vocabolario del motore
    stat = str(st.get("stat") or "")
    if stat and set(d.get("flags") or ()) & set(TD.FLAG_CON_TIPO):
        stat = TD.risolvi(tab.get("tipi_danno"), stat) or stat
    tipo_voce = TD.voce_di(stat)
    return {"durata_s": min(MAX_SECONDI, durata) if durata else None,
            "stack": max(1, min(STACK_MAX, int(rules.num(st.get("stack")) or 1))),
            "valore": max(-1e9, min(1e9, float(rules.num(st.get("valore"))))),
            "etichetta": st.get("nome") if st.get("nome") and st.get("nome") != d.get("nome") else None,
            "chiave": (stat[:40] or None) if tipo_voce is None else None, "tipo_danno_voce_id": tipo_voce,
            "polarita": pol if pol in ST.POLARITA and pol != d.get("polarita") else None}


def carica_su(db: Session, p: Portatore, cb: dict, tab: dict) -> None:
    """Porta nello stato gli status che il portatore ha addosso adesso (le tabelle sono la verità): aggiorna quelli che
    lo stato conosce già, toglie quelli che fuori dallo scontro sono stati rimossi, aggiunge in coda quelli arrivati
    da fuori. Le etichette senza meccanica restano dove sono. Un'istanza che sulla tabella è uguale non viene
    toccata."""
    righe = {r.id: r for r in _righe(db, p)}
    visti: set[int] = set()
    nuovo = []
    for st in cb.get("status") or []:
        i = st.get("istanza")
        if i is None:
            nuovo.append(st)
            continue
        r = righe.get(i)
        if r is None or i in visti or r.status_id != st.get("status_id"):
            continue
        visti.add(i)
        if int(rules.num(st.get("stack"))) != r.stack:
            st["stack"] = r.stack
        if rules.num(st.get("valore")) != r.valore:
            st["valore"] = rules.clean(r.valore)
        if ST.durata_di(st) != r.durata_s:
            ST.imposta_durata(st, r.durata_s)
        nuovo.append(st)
    nuovo += [_per_motore(tab, r) for i, r in righe.items() if i not in visti]
    cb["status"] = nuovo


def sincronizza(db: Session, p: Portatore, lista: list[dict], tab: dict, applicata_da: int | None = None) -> None:
    """Riporta sulle tabelle gli status che il motore ha lasciato addosso al portatore, con le tre operazioni: applica
    quelli nuovi (e ne scrive l'id nell'istanza dello stato), modifica quelli cambiati, rimuove quelli che non ci sono
    più. Un'istanza dello stato il cui id non è più di questo portatore (un «Annulla», un buff rubato) è nuova."""
    righe = {r.id: r for r in _righe(db, p)}
    visti: set[int] = set()
    for st in lista:
        if st.get("status_id") is None:  # etichetta senza meccanica: non è un'istanza
            st.pop("istanza", None)
            continue
        campi = _campi(tab, st)
        r = righe.get(st.get("istanza"))
        if r is None or r.id in visti or r.status_id != st["status_id"]:
            r = applica(db, p, st["status_id"], **campi, origine_voce_id=st.get("origine"), applicata_da=applicata_da)
            st["istanza"] = r.id
        elif (r.durata_s, r.stack, r.valore) != (campi["durata_s"], campi["stack"], campi["valore"]):
            modifica(db, r, durata_s=campi["durata_s"], stack=campi["stack"], valore=campi["valore"])
        visti.add(r.id)
    for i, r in righe.items():
        if i not in visti:
            rimuovi(db, r)


def carica(db: Session, state: dict) -> None:
    """Prima di un'azione di scontro: gli status di ogni combattente che è un portatore salvato, dalle tabelle."""
    tab = state.get("catalogo_status") or {}
    for cb in (state.get("combattenti") or {}).values():
        p = portatore(db, ST.portatore_di(cb))
        if p is not None:
            carica_su(db, p, cb, tab)


def salva(db: Session, state: dict, applicata_da: int | None = None) -> None:
    """Dopo un'azione di scontro: gli status di ogni combattente che è un portatore salvato, sulle tabelle. Chi non è
    un portatore (un'evocazione) tiene i suoi nello stato."""
    tab = state.get("catalogo_status") or {}
    for cb in (state.get("combattenti") or {}).values():
        p = portatore(db, ST.portatore_di(cb))
        if p is None:
            for st in cb.get("status") or []:
                st.pop("istanza", None)
            continue
        sincronizza(db, p, cb.setdefault("status", []), tab, applicata_da)


# ---------------------------------------------------------------- fuori dagli scontri

def _stato_di(db: Session, p: Portatore, tab: dict) -> tuple[dict, dict]:
    """Uno stato di lavoro con il solo portatore e i suoi status: ciò che serve a `engine.add_status` per applicare le
    sue regole fuori da uno scontro."""
    cb = {"id": _SOLO, "nome": nome_di(p), "lato": "alleati", "vivo": True, "portatore": chiave_di(p),
          "status": [_per_motore(tab, r) for r in _righe(db, p)], "mantenuti": [], "storico": []}
    return {"round": 1, "combattenti": {_SOLO: cb}, "catalogo_status": tab, "registro": [], "in_attesa": []}, cb


def _esito(db: Session, p: Portatore, state: dict, tab: dict, applicata_da: int | None) -> dict:
    sincronizza(db, p, state["combattenti"][_SOLO]["status"], tab, applicata_da)
    richieste = ST.proponi_combinazioni(db, None, state)
    return {"registro": [r["t"] for r in state.get("registro") or []], "richieste": [t.id for t in richieste],
            "status": di(db, p)}


def applica_con_regole(db: Session, p: Portatore, rif, *, durata_s: int | None = None, stack: int = 1,
                       valore: float = 0, chiave: str = "", applicata_da: int | None = None) -> dict:
    """Il Master dà uno status a un portatore, in qualunque momento (D4). `rif` = id o nome dello status: va scelto dal
    catalogo, un nome che non c'è viene rifiutato. `durata_s` vuoto = perenne.
    Valgono le regole di uno scontro: se lo ha già gli stack si sommano e resta la durata più lunga, alla soglia si
    trasforma, chi è rivelato non diventa invisibile, e una combinazione riconosciuta apre una richiesta al Master
    (D12) senza bloccare nulla. Ritorna {registro: cosa è successo, richieste: id delle richieste aperte, status}."""
    tab = ST.per_scontro(db)
    sid = ST.risolvi(tab, rif)
    if sid is None:
        raise IstanzaNonValida(f"«{rif}» non è uno status del catalogo.")
    if db.get(Status, sid).voce.stato == "archiviata":
        raise IstanzaNonValida("Questo status è archiviato: non si applica più.")
    _durata(durata_s), _stack(stack), _valore(valore)
    state, cb = _stato_di(db, p, tab)
    E.add_status(E.Ctx(state, None, None), cb, cb, sid, stack, valore=rules.clean(_valore(valore)),
                 stat_key=str(chiave or "")[:40], durata_s=durata_s or 0)
    return _esito(db, p, state, tab, applicata_da)


def combina(db: Session, p: Portatore, presente_id: int, in_arrivo_id: int, risultato_id: int, *,
            durata_s: int, valore: float = 0, applicata_da: int | None = None) -> dict:
    """Esegue fuori da uno scontro una combinazione accettata (D12): toglie i due status e applica il risultato
    (`durata_s` 0 = perenne). Se il portatore non li ha più entrambi solleva `IstanzaNonValida` e non cambia nulla."""
    tab = ST.per_scontro(db)
    state, _ = _stato_di(db, p, tab)
    try:
        E.combina(state, _SOLO, presente_id, in_arrivo_id, risultato_id, durata_s=durata_s, valore=rules.clean(valore))
    except E.EngineError as ex:
        raise IstanzaNonValida(str(ex)) from None
    return _esito(db, p, state, tab, applicata_da)


def passa_tempo(db: Session, p: Portatore, secondi: int) -> dict:
    """Reazione al tempo «durata degli status» (D15): passano `secondi` per il portatore, in qualsiasi contesto. Gli
    status a tempo perdono i secondi e a zero scadono (si rimuovono); i perenni restano.
    Ritorna {scaduti: [{id, status_id, nome}], rimasti: quanti ne restano}. Ogni scadenza va nel registro del server:
    è il punto da cui, più avanti, uno status potrà avvisare il Master quando finisce."""
    righe = _righe(db, p)
    lista = [{"durata_s": r.durata_s, "riga": r} for r in righe]
    rimaste, scadute = ST.passa(lista, secondi)
    for st in rimaste:
        if st["durata_s"] != st["riga"].durata_s:
            modifica(db, st["riga"], durata_s=st["durata_s"])
    out = []
    for st in scadute:
        r = st["riga"]
        out.append({"id": r.id, "status_id": r.status_id, "nome": r.etichetta or db.get(Status, r.status_id).voce.nome})
        rimuovi(db, r)
    if out:
        log.info("Status scaduti su %s (%s): %s", nome_di(p), ", ".join(f"{k} {v}" for k, v in chiave_di(p).items()),
                 ", ".join(f"{x['nome']} (status {x['status_id']})" for x in out))
    return {"scaduti": out, "rimasti": len(rimaste)}
