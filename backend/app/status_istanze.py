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
- `Scorrere`: il tempo che passa per chi ha addosso un danno o una cura a turno (D48). Gli scatti avvengono uno per
  ogni turno trascorso, con lo stesso calcolo dello scontro (`engine.scatto_status`), nei momenti giusti rispetto
  alla rigenerazione: lo guida app/tempo.py;
- `combina`: l'esito accettato di una richiesta `combinazione_status` fuori da uno scontro;
- `assorbi` (il danno dato a mano dalla plancia consuma prima gli scudi, D52), `alla_morte` (D50), `dopo_riposo`
  (D56) e la chiusura di uno scontro (D51, `engine.fine_scontro` sulla copia dello scontro, poi `salva`).

**Chi tocca gli status (D55)**: le tre operazioni usate a mano sono solo del Master, e lo verificano le rotte
(routers/status.py). Un giocatore cambia gli status solo usando le abilità del suo PG: ciò che applica o toglie lo
decide la meccanica dell'abilità, nel motore. Ogni istanza ricorda la sua **origine**: `veicolo` (`mano` = il Master,
a mano; `abilita` = un'abilità usata; `sistema` = il programma, per una sua regola), per un'abilità del catalogo
l'istanza che l'ha causato e la sua definizione, per id (passo 7c: `origine_pg_abilita_id`, `origine_voce_id`; nessun
nome salvato), il PG che l'ha usata, e sempre l'utente che ha fatto la richiesta (`applicata_da`).

**Status nascosti (D53)**: `visibile_al_giocatore` lo decide il Master quando applica. Lo status agisce comunque;
`di` non lo dà a chi non è il Master, e nello stato di uno scontro l'istanza porta `nascosto`, così il motore sa
quali righe di registro sono solo per il Master.

Le etichette senza meccanica (un nome che non è nel catalogo, D4) non sono istanze: restano nello stato dello scontro.

**Anche la copia di un oggetto porta degli status (D661, D714, D715)**: `portatore.Copia`. Sono istanze come le altre e
passano dalle stesse funzioni: accumuli, soglia, regola di ramo, combinazioni, «alla scadenza applica». Due cose cambiano
perché una copia non è qualcuno: ciò che lo status concede va a chi ha, indossa o studia la copia (`_fonti_prima`,
`_fonti_cambiate`: lo stesso confronto di ogni fonte), e di uno status nascosto `occulta` dice quale Lettura basta per
accorgersene. Su una copia un danno a turno non ha una vita su cui agire.

**Status posseduti come tratto (passo 9, D6, D9).** Uno status che un titolo concede in modo `tratto` non ha una riga
qui: il personaggio lo ha finché possiede il titolo, e lo si legge ogni volta dalle concessioni
(`concessioni.status_di_tratto`). `di` lo mostra in coda, con `tratto` = da dove viene e senza id (non si modifica e
non si toglie: si perde con la fonte); `carica_su` lo porta nello stato di uno scontro, segnato `tratto`, perenne e
non dissolvibile; `sincronizza` non lo scrive mai sulle righe.

**Uno status è una fonte di concessioni (D81).** Uno status del catalogo può concedere abilità e altri status per
la sua durata, come un titolo o una classe. Chi lo «ha» è chi ne ha un'istanza addosso (`fonti_addosso`,
`portatori_con`: le funzioni con cui lo status si registra come fonte in app/concessioni.py); un derivato porta anche
le concessioni di ciò da cui deriva, come ne porta flag e modificatori. `applica` e `rimuovi` sono le sole vie per
cui uno status arriva o se ne va, e sono loro ad avvisare le concessioni (`_fonti_cambiate`): così vale allo stesso
modo a mano, in scontro, per il tempo che passa, alla morte, dopo il riposo. Solo PG e PNG: l'esemplare di una
creatura non ha abilità del catalogo (`pg_abilita` non lo prevede), quindi per lui uno status non concede nulla.

**Il blocco di un'abilità (D89).** Il Master può limitare un'abilità di un personaggio a un grado più basso del suo:
è uno status del catalogo applicato con `blocca`, con la sua durata, la cui istanza indica l'abilità per id
(`blocco_abilita_id`), il grado usabile (`blocco_grado`) e il moltiplicatore del progresso dei rami che ne discendono
(`blocco_rami`: 1 = nessun effetto, 0 = fermi). Finché lo status è addosso l'abilità si usa a quel grado
(`blocchi_di`, letto da app/pg_abilita.py); l'istanza personale non si tocca e le passive restano attive. Finito lo
status il blocco finisce con lui: nessuna conversione. Solo PG e PNG.

**Ciò che un'azione dà allo status che crea (D112)** è scritto nello status quando nasce: la sua intensità, già
cambiata dalle abilità passive di chi agisce (`engine.add_status`). L'istanza non ricorda con quali abilità passive
è nata: ricorda solo l'origine (l'abilità usata e chi l'ha usata), come sempre.

**Avviso alla scadenza (passo 9, D9).** Quando un'istanza a tempo finisce e la definizione dello status ha il flag
`avvisa_scadenza` (proprio o ereditato), il Master riceve un avviso (app/avvisi.py): fuori dagli scontri da
`passa_tempo` e da `Scorrere.salva`, in uno scontro da `avvisa_scadenze`, che legge ciò che il motore ha visto scadere
a fine turno (`stato["scaduti"]`). Nessun nome di status nel programma: decide il flag.

**Alla scadenza applica (D113 §6, D131).** Quando un'istanza scade **per durata** e la sua definizione dice
`alla_scadenza` = un'applicazione di status completa (app/applicazione.py), lo stesso portatore riceve quello status
così (durata dei tre tipi, stack, intensità, probabilità), applicato come ogni status, con il tempo passato oltre la
scadenza già tolto e **l'origine dello status scaduto**: `passa_tempo` e `Scorrere` usano lo stesso calcolo del motore
(`engine.alla_scadenza`). Togliere, dissolvere, combinare, la morte e il riposo non passano di qui.

**«Finché l'origine lo mantiene» (D124).** Il terzo tipo di durata: `finche_origine` sulla riga, `durata_s` vuoto. Si
sceglie quando lo status si applica (la meccanica, `Azione.finche_origine`; il Master a mano, indicando chi lo
mantiene). L'origine è chi l'ha causato (`usata_da_pg_id`, `usata_da_npc_id`, `usata_da_creatura_id`: D55 vale per ogni
portatore) con l'abilità (`origine_pg_abilita_id`, `origine_voce_id`). Il tempo non la fa scadere (`passa` la tratta
come un perenne). Si toglie da sola, con `rimuovi`, quando l'origine muore, perde l'abilità, smette di mantenerla o
non è più insieme al portatore (D126): lo decide `controlla_mantenuti`, che gira prima di ogni commit in cui è
cambiato qualcosa che può farla finire (un'abilità o un portatore tolti, un gruppo cambiato, un'azione di scontro:
`_dopo_flush`, `da_controllare`). Morte e riposo del portatore valgono come per gli altri status.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timezone

from sqlalchemy import event, inspect, select
from sqlalchemy.orm import Session

from .portatore import e_portatore, Portatore
from . import portatore as PT
from . import attori, avvisi, creature, memo, rules
from .applicazione import MAX_SECONDI, STACK_ISTANZA_MAX, STACK_MAX  # i limiti di un'istanza (D4: la forma dell'applicazione)
from . import engine as E
from . import pg_abilita as PA
from . import status as ST
from . import status_copia
from . import tipi_danno as TD
from .models import (_VEICOLI_STATUS, Appartenenza, Character, CreaturaIstanza, Npc, PgAbilita, PgRisorsa, Regno,
                     Scontro, Status, StatusIstanza, StatusIstanzaAggiunta, TrattoScatto, Voce)

log = logging.getLogger("statisfy.status")

VEICOLI = _VEICOLI_STATUS  # come uno status arriva addosso a qualcuno (D55): mano, abilita, sistema
_STESSO = object()  # «non cambiare questo campo»
OCCULTA_MAX = 1_000_000  # D714
_SOLO = "x"  # id del portatore nello stato di lavoro usato fuori dagli scontri


class IstanzaNonValida(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- portatori

def chiave_di(p: Portatore) -> dict:
    """{"pg_id": 3}: il portatore come colonna e id, la forma usata nei contenuti delle richieste e nello stato."""
    return PT.campi(p)


def portatore(db: Session, chiave: dict) -> Portatore | None:
    """Il portatore indicato da {"pg_id": 3} (o npc_id, creatura_id); None se non esiste più."""
    return PT.da_campi(db, chiave)


def nome_di(p: Portatore) -> str:
    """Come si chiama chi si ha davanti: di un PNG la personalità in scena (D590)."""
    return nome_suo(p if isinstance(p, Npc) and p.corpo_id is not None else PT.volto(p))


def nome_suo(p: Portatore) -> str:
    """Il nome di questo portatore, chiunque sia in scena: per il passato e per chi è indicato per id (D590)."""
    return creature.nome_di(p) if isinstance(p, CreaturaIstanza) else p.name


def _righe(db: Session, p: Portatore) -> list[StatusIstanza]:
    """Le istanze addosso al portatore, per id: lette una volta per sessione finché nessuno scrive (app/memo.py,
    scelta 4453; la scheda le chiede quattro volte). Gli oggetti sono quelli della sessione, l'elenco è una copia."""
    if p.id is None or p.portatore_id is None:
        return []
    if not isinstance(p, (Character, PT.Copia)):  # D388: il tempo pigro, prima di leggere ciò che ha addosso
        from . import tempo  # import locale: tempo usa questo modulo
        tempo.vivi(db, p)
    return list(memo.di_sessione(db, ("status_istanze.righe", type(p).__name__, p.id), lambda: list(db.scalars(
        select(StatusIstanza).where(StatusIstanza.portatore_id == p.portatore_id).order_by(StatusIstanza.id))), copia=False))


# ---------------------------------------------------------------- le tre operazioni (le sole che scrivono)

def _durata(durata_s) -> int | None:
    if durata_s is None:
        return None
    if isinstance(durata_s, bool) or not isinstance(durata_s, int) or not 1 <= durata_s <= MAX_SECONDI:
        raise IstanzaNonValida("La durata è un numero intero di secondi da 1 in su (al massimo un anno), "
                               "oppure vuota per uno status perenne.")
    return durata_s


def _stack(stack, su_copia: bool = False) -> int:
    massimo = STACK_ISTANZA_MAX if su_copia else STACK_MAX
    if isinstance(stack, bool) or not isinstance(stack, int) or not 1 <= stack <= massimo:
        raise IstanzaNonValida(f"Gli stack sono un numero intero da 1 a {massimo}.")
    return stack


def _occulta(v) -> int | None:
    if v is not None and (isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= OCCULTA_MAX):
        raise IstanzaNonValida("Quanto è nascosto è un numero intero da 1 in su, oppure vuoto: non se ne accorge nessuno.")
    return v


def _valore(valore) -> float:
    v = rules.num(valore)
    if not -1e9 <= v <= 1e9:
        raise IstanzaNonValida("Intensità fuori scala.")
    return float(v)


def applica(db: Session, p: Portatore, status_id: int, *, durata_s: int | None = None, stack: int = 1,
            valore: float = 0, etichetta: str | None = None, chiave: str | None = None, polarita: str | None = None,
            tipo_danno_voce_id: int | None = None, statistica_id: int | None = None, origine_voce_id: int | None = None,
            applicata_da: int | None = None, visibile: bool = True, veicolo: str | None = None,
            origine_pg_abilita_id: int | None = None, usata_da_pg_id: int | None = None,
            blocco_abilita_id: int | None = None, blocco_grado: int | None = None,
            blocco_rami: float | None = None, eccezione_priorita: int | None = None,
            aggiunte: list[dict] | None = None, finche_origine: bool = False, usata_da_npc_id: int | None = None,
            usata_da_creatura_id: int | None = None, occulta: int | None = None) -> StatusIstanza:
    """**Applica**: mette addosso al portatore una nuova istanza dello status. `durata_s` vuoto = perenne.
    `visibile` falso = il giocatore non lo vede (D53); `occulta` (D714) = su una copia, la Lettura che basta a vederlo.
    L'origine (D55): `veicolo` dice come è arrivato (`mano`, `abilita`, `sistema`; vuoto = non registrato);
    `origine_pg_abilita_id` e `usata_da_pg_id` sono l'istanza dell'abilità usata e il PG che l'ha usata;
    `applicata_da` è l'utente che ha fatto la richiesta; `origine_voce_id` la voce del catalogo che l'ha causato, se
    ce n'è una (per un'abilità: la sua definizione).
    `blocco_*` (D89): l'istanza limita un'abilità del portatore a un grado usabile (vedi `blocca`, che li valida).
    `eccezione_priorita` (D122) e `aggiunte` (D120, [{status_id, valore}]): ciò che le passive di chi l'ha applicata
    le hanno dato alla nascita (li decide il motore, `engine.add_status`).
    `finche_origine` (D124): la durata è «finché l'origine lo mantiene» (`durata_s` non conta); l'origine è chi l'ha
    causato, uno dei tre `usata_da_*`, e serve: senza, lo status non ha chi lo mantiene.
    Non controlla le regole del gioco (stack che si sommano, soglia, combinazioni): quelle stanno in
    `applica_con_regole` e nel motore, che finiscono qui. Non controlla nemmeno chi chiama: lo fanno le rotte."""
    if not isinstance(status_id, int) or isinstance(status_id, bool) or db.get(Status, status_id) is None:
        raise IstanzaNonValida("Non è uno status del catalogo.")
    if polarita is not None and polarita not in ST.POLARITA:
        raise IstanzaNonValida(f"La polarità di uno status è una fra: {', '.join(ST.POLARITA)}.")
    if veicolo is not None and veicolo not in VEICOLI:
        raise IstanzaNonValida(f"L'origine di uno status è una fra: {', '.join(VEICOLI)}.")
    if finche_origine and usata_da_pg_id is None and usata_da_npc_id is None and usata_da_creatura_id is None:
        raise IstanzaNonValida("«Finché l'origine lo mantiene»: indica chi lo mantiene.")
    if finche_origine:
        durata_s = None
    prima = _fonti_prima(db, p)
    chi = {"portatore_id": attori.di_una_copia(db, p.ist)} if isinstance(p, PT.Copia) else chiave_di(p)
    r = StatusIstanza(**chi, occulta=_occulta(occulta) if not visibile else None, status_id=status_id, durata_s=_durata(durata_s), stack=_stack(stack, isinstance(p, PT.Copia)),
                      valore=_valore(valore), etichetta=(str(etichetta)[:120] or None) if etichetta else None,
                      chiave=(str(chiave)[:40] or None) if chiave else None, polarita=polarita,
                      tipo_danno_voce_id=tipo_danno_voce_id, statistica_id=statistica_id,
                      visibile_al_giocatore=bool(visibile),
                      origine_voce_id=origine_voce_id, applicata_da=applicata_da, applicata_at=_ora(),
                      veicolo=veicolo, origine_pg_abilita_id=origine_pg_abilita_id, usata_da_pg_id=usata_da_pg_id,
                      blocco_abilita_id=blocco_abilita_id,
                      blocco_grado=blocco_grado if blocco_abilita_id is not None else None,
                      blocco_rami=blocco_rami if blocco_abilita_id is not None else None,
                      eccezione_priorita=eccezione_priorita, finche_origine=bool(finche_origine),
                      usata_da_npc_id=usata_da_npc_id, usata_da_creatura_id=usata_da_creatura_id)
    for a in aggiunte or ():
        if db.get(Status, a.get("status_id")) is not None:
            r.aggiunte.append(StatusIstanzaAggiunta(status_id=a["status_id"], valore=_valore(a.get("valore") or 0)))
    db.add(r)
    db.flush()
    _fonti_cambiate(db, p, prima, applicata_da)
    return r


def abilita_immuni(db: Session, p: Portatore) -> list[dict]:
    """**Le abilità passive del portatore che lo rendono immune a degli status** (D4, D41), nella forma del motore
    (`uso.per_motore`, la stessa via di uno scontro: condizione d'uso e dato compresi). Le leggono chi applica senza il
    motore (`immune`: il blocco) e chi toglie lo status a chi è diventato immune (`togli_per_immunita`, D203); lo
    stato di lavoro fuori dagli scontri porta tutte le passive (`passive_di`, D202). Si leggono solo se il portatore
    ne possiede una (`ha_flag`)."""
    if not e_portatore(p) or not PA.ha_flag(db, p, E.IMMUNITA):
        return []
    from . import uso as USO  # import locale: uso usa questo modulo
    return [a for a in USO.per_motore(db, p) if E.IMMUNITA in ((a.get("comportamenti") or {}).get("flags") or ())]


def immune(db: Session, p: Portatore, status_id: int, tab: dict | None = None) -> bool:
    """Il portatore è immune a quello status, o a uno da cui deriva (D4, D41)? La stessa domanda del motore
    (`engine.immune_allo_status`), per chi applica senza il motore."""
    abilita = abilita_immuni(db, p)
    if not abilita:
        return False
    tab = tab or ST.per_scontro(db)
    return E.immune_allo_status({"catalogo_status": tab}, {"abilita": abilita}, status_id)


def regola_di_ramo(db: Session, p: Portatore, status_id: int, tab: dict | None = None) -> list[str] | None:
    """**La regola di ramo (D122) per chi applica senza passare dal motore** (una concessione non vincolata che consegna
    uno status, il blocco di un'abilità): la stessa funzione del motore, `status.regola_di_ramo`, sulle istanze che il
    portatore ha addosso. Se il nuovo status deve lasciare il posto ritorna None e non tocca nulla; altrimenti toglie
    con `rimuovi` le istanze che perdono e ne ritorna i nomi. Uno status posseduto come tratto non si toglie: se
    dovrebbe, è il nuovo a non applicarsi (come nel motore). Anche l'immunità (D4, D41): un portatore immune allo
    status non lo riceve, e ritorna None."""
    tab = tab or ST.per_scontro(db)
    if immune(db, p, status_id, tab):
        return None
    righe = {r.id: r for r in _righe(db, p)}
    addosso = [_per_motore(tab, r) for r in righe.values()] + [_tratto_per_motore(tab, t) for t in _tratti(db, p)]
    resta, via = ST.regola_di_ramo(tab, {"status_id": status_id}, addosso)
    if not resta or any(x.get("tratto") is not None for x in via):
        return None
    for x in via:
        rimuovi(db, righe[x["istanza"]])
    return [x["nome"] for x in via]


def rimuovi(db: Session, r: StatusIstanza, p: "Portatore | PT.Copia | None" = None) -> None:
    """**Rimuovi**: toglie l'istanza dal portatore. Se era l'ultima di quello status, ciò che lo status concedeva in
    modo vincolato smette di valere (D81). `p` = chi la porta, se chi chiama ce l'ha già."""
    p = p if p is not None else portatore_di(db, r)
    prima = _fonti_prima(db, p)
    db.delete(r)
    db.flush()
    _fonti_cambiate(db, p, prima, None)


def togli_ramo(db: Session, p: Portatore, status_id: int) -> list[str]:
    """Toglie dal portatore lo status indicato **e i suoi derivati** (come `status_rimuovi` nel motore, che nomina un
    ramo): ciò che fa una missione che toglie uno status (D342: la Purificazione toglie il ramo Maledizione). Ritorna
    i nomi delle istanze tolte. Gli status posseduti come tratto non si toccano: si perdono con la fonte."""
    catene = {d["id"]: d["catena"] for d in ST.definizioni(db)}
    via = [r for r in _righe(db, p) if status_id in catene.get(r.status_id, ())]
    nomi = [r.etichetta or _nome_di_voce(db, r.status_id) for r in via]
    for r in via:
        rimuovi(db, r)
    return nomi


# ---------------------------------------------------------------- il blocco di un'abilità (D89)

def blocca(db: Session, p: Portatore, rif, abilita_id: int, grado: int, *, rami: float = 1.0,
           durata_s: int | None = None, applicata_da: int | None = None, visibile: bool = True) -> StatusIstanza:
    """**Il Master limita un'abilità del portatore a un grado usabile** (D89): applica lo status `rif` (id o nome,
    dal catalogo) con la sua durata (`durata_s` vuoto = perenne), e l'istanza indica l'abilità per id, il grado a cui
    si usa finché lo status dura e `rami`, il moltiplicatore del progresso dei rami che ne discendono (da 0 a 1:
    1 = nessun effetto, 0 = fermi; lo decide il Master, nessuna formula).
    Non è una concessione: una concessione non abbassa mai un'abilità (D88). Non passa dalle regole degli stack:
    ogni blocco è un'istanza a sé, anche dello stesso status, perché riguarda un'abilità precisa.
    Il portatore deve conoscere l'abilità, che deve essere di un tipo con i gradi (incantesimo, miracolo, skill)."""
    sid = ST.risolvi(ST.per_scontro(db), rif)
    if sid is None:
        raise IstanzaNonValida(f"«{rif}» non è uno status del catalogo.")
    if db.get(Status, sid).voce.stato == "archiviata":
        raise IstanzaNonValida("Questo status è archiviato: non si applica più.")
    a = PA.definizione(db, abilita_id)
    if a is None or not PA.matura_progresso(a):
        raise IstanzaNonValida("Si limita un incantesimo, un miracolo o una skill del catalogo: le abilità che hanno "
                               "i gradi.")
    if PA.conosce(db, p, a.voce_id) is None:
        raise IstanzaNonValida(f"{p.name} non conosce «{a.voce.nome}»: non c'è nulla da limitare.")
    x = PA.x_di(a)
    if isinstance(grado, bool) or not isinstance(grado, int) or not 1 <= grado <= x:
        raise IstanzaNonValida(f"Il grado usabile va da 1 a {x} (il grado X di «{a.voce.nome}»).")
    if isinstance(rami, bool) or not isinstance(rami, (int, float)) or not 0 <= rami <= 1:
        raise IstanzaNonValida("Il progresso dei rami è un moltiplicatore da 0 (fermi) a 1 (nessun effetto).")
    if immune(db, p, sid):  # D4, D41: il blocco è uno status come gli altri
        raise IstanzaNonValida(f"{nome_di(p)} è immune a questo status: non lo riceve.")
    if regola_di_ramo(db, p, sid) is None:  # D122: il blocco è uno status come gli altri
        raise IstanzaNonValida("Questo status non si unisce a uno che il portatore ha già addosso (regola di ramo).")
    return applica(db, p, sid, durata_s=durata_s, applicata_da=applicata_da, visibile=visibile, veicolo="mano",
                   blocco_abilita_id=a.voce_id, blocco_grado=grado, blocco_rami=float(rami))


def blocchi_di(db: Session, p) -> list[dict]:
    """I blocchi che il portatore ha addosso adesso (D89), nell'ordine in cui sono arrivati:
    [{istanza_id, status_id, nome (dello status), abilita_id, grado, rami, visibile, durata_s}]. Nessuna riga, nessun
    blocco. Letti una volta per sessione finché nessuno scrive (app/memo.py): chi chiama riceve una copia."""
    if not e_portatore(p):
        return []
    return memo.di_sessione(db, ("status_istanze.blocchi", p.portatore_id), lambda: _blocchi_di(db, p))


def _blocchi_di(db: Session, p) -> list[dict]:
    righe = list(db.scalars(select(StatusIstanza).where(StatusIstanza.portatore_id == p.portatore_id,
                                                        StatusIstanza.blocco_abilita_id.is_not(None))
                            .order_by(StatusIstanza.id)))
    return [{"istanza_id": r.id, "status_id": r.status_id, "nome": r.etichetta or db.get(Status, r.status_id).voce.nome,
             "abilita_id": r.blocco_abilita_id, "grado": int(r.blocco_grado),
             "rami": 1.0 if r.blocco_rami is None else float(r.blocco_rami),
             "visibile": bool(r.visibile_al_giocatore), "durata_s": r.durata_s} for r in righe]


# ---------------------------------------------------------------- lo status come fonte di concessioni (D81)

def _fonti_ids(db: Session, p: Portatore, *, solo_visibili: bool = False) -> set[int]:
    """Gli status che il portatore ha addosso con una riga, ognuno con ciò da cui deriva (per id)."""
    ids = {r.status_id for r in _righe(db, p) if not solo_visibili or r.visibile_al_giocatore}
    if not ids:
        return set()
    genitori = ST.genitori(db)
    return {a for i in ids for a in ST.catena_di(genitori, i)}


def fonti_addosso(db: Session, p) -> list[dict]:
    """Gli status che il portatore ha addosso, come **fonti di concessioni**: [{voce_id, tipo, nome, acquisito_at}],
    uno per status (da quando ne ha la prima istanza), con gli status da cui derivano."""
    if not e_portatore(p):
        return []
    righe = _righe(db, p)
    if not righe:
        return []
    genitori = ST.genitori(db)
    quando: dict[int, str] = {}
    for r in righe:
        for a in ST.catena_di(genitori, r.status_id):
            quando.setdefault(a, r.applicata_at or "")
    nomi = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(list(quando)))).all())
    return [{"voce_id": i, "tipo": "status", "nome": nomi.get(i) or f"status {i}", "acquisito_at": q}
            for i, q in quando.items()]


def portatori_con(db: Session, status_id: int) -> list:
    """I portatori che hanno addosso quello status, o uno che ne deriva."""
    genitori = ST.genitori(db)
    ids = [i for i in genitori if status_id in ST.catena_di(genitori, i)]
    if not ids:
        return []
    return PT.detentori(db, StatusIstanza, StatusIstanza.status_id.in_(ids))


def fonti_nascoste(db: Session, p) -> set[int]:
    """Gli status che il portatore ha addosso **solo** con istanze nascoste al giocatore (D53), con ciò da cui
    derivano, e quelli su una sua copia che non tutti vedono (D714): come fonti di una concessione il giocatore non ne legge
    il nome."""
    if not e_portatore(p):
        return set()
    return (_fonti_ids(db, p) | status_copia.nascoste(db, p)) - _fonti_ids(db, p, solo_visibili=True)


def _concessioni():
    from . import concessioni  # import locale: concessioni usa questo modulo
    return concessioni


def _fonti_prima(db: Session, p) -> set[int] | dict | None:
    """Gli status-fonte che il portatore ha prima di una scrittura; None se non c'è nulla da seguire (non è un PG o
    un PNG, oppure nessuno status del catalogo concede qualcosa: il caso di sempre, che costa una lettura). Di una copia: ciò che detiene chi ce l'ha (D714)."""
    if isinstance(p, PT.Copia):
        chi = p.di_chi()
        return _concessioni().istantanea(db, chi) if chi is not None else None
    if not e_portatore(p):
        return None
    from . import concessioni  # import locale: concessioni usa questo modulo
    return _fonti_ids(db, p) if concessioni.ci_sono_fonti(db, "status") else None


def _fonti_cambiate(db: Session, p, prima: set[int] | dict | None, applicata_da: int | None) -> None:
    """Dopo `applica` o `rimuovi`: se il portatore ha uno status che prima non aveva, riceve ciò che quello status
    concede (le non vincolate consegnate una volta, le vincolate finché lo ha); se ne ha perso uno, le sue
    concessioni vincolate smettono di valere (D81)."""
    if prima is None:
        return
    concessioni = _concessioni()
    if isinstance(p, PT.Copia):
        p.note += concessioni.dopo_il_cambio(db, p.di_chi(), prima, applicata_da=applicata_da)
        return
    dopo = _fonti_ids(db, p)
    note: list[str] = []
    for sid in sorted(dopo - prima):
        note += concessioni.acquisita(db, p, sid, applicata_da=applicata_da)
    if prima - dopo and not dopo - prima:
        note += concessioni.persa(db, p)
    for n in note:
        log.info("Concessioni di uno status: %s", n)


def modifica(db: Session, r: StatusIstanza, *, durata_s=_STESSO, stack=_STESSO, valore=_STESSO, visibile=_STESSO,
             scatto_s=_STESSO, finche_origine=_STESSO, occulta=_STESSO) -> StatusIstanza:
    """**Modifica**: allunga, accorcia o rende perenne (`durata_s` vuoto) un'istanza, ne cambia gli stack o
    l'intensità, la mostra o la nasconde al giocatore (D53). Non tocca la definizione né le altre istanze (D4).
    `scatto_s` è il conto dei secondi dall'ultimo scatto di un danno a turno perenne (D48): lo scrive solo il tempo.
    **La durata è una sola fra tre (D124)**: dare `durata_s` (anche vuoto) toglie «finché l'origine lo mantiene»;
    `finche_origine` = vero la rimette (serve che l'istanza abbia un'origine: chi l'ha causata)."""
    if visibile is not _STESSO:
        r.visibile_al_giocatore = bool(visibile)
        r.occulta = None
    if occulta is not _STESSO and not r.visibile_al_giocatore:
        r.occulta = _occulta(occulta)
    if scatto_s is not _STESSO:
        r.scatto_s = max(0, int(scatto_s)) % rules.turno_secondi()
    if finche_origine is not _STESSO and finche_origine:
        if _chi_di(r) is None:
            raise IstanzaNonValida("«Finché l'origine lo mantiene»: questo status non ricorda chi l'ha causato.")
        r.finche_origine, r.durata_s = True, None
    elif durata_s is not _STESSO or finche_origine is not _STESSO:
        r.finche_origine = False
    if durata_s is not _STESSO and not r.finche_origine:
        r.durata_s = _durata(durata_s)
    if stack is not _STESSO:
        r.stack = _stack(stack, isinstance(portatore_di(db, r), PT.Copia))
    if valore is not _STESSO:
        r.valore = _valore(valore)
    db.flush()
    return r


def istanza(db: Session, istanza_id: int) -> StatusIstanza | None:
    return db.get(StatusIstanza, istanza_id)


# ---------------------------------------------------------------- l'origine come portatore (D55, D124)

ORIGINE = {"usata_da_pg_id": "pg_id", "usata_da_npc_id": "npc_id", "usata_da_creatura_id": "creatura_id"}


def _chi_di(r: StatusIstanza) -> dict | None:
    """Chi ha causato l'istanza, come portatore: {"pg_id": 3}, {"npc_id": 2}, {"creatura_id": 7}; None se non lo
    ricorda (il Master a mano, il programma, o il portatore non c'è più)."""
    return next(({k: getattr(r, c)} for c, k in ORIGINE.items() if getattr(r, c) is not None), None)


def _colonne_chi(chi: dict | None) -> dict:
    """{"pg_id": 3} → le tre colonne `usata_da_*`."""
    chi = chi or {}
    return {c: chi.get(k) for c, k in ORIGINE.items()}


def origine_di(db: Session, r: StatusIstanza) -> Portatore | None:
    """Il portatore che ha causato l'istanza (e che la mantiene, se la durata è «finché l'origine lo mantiene»)."""
    chi = _chi_di(r)
    return portatore(db, chi) if chi else None


def _mantenute_da(db: Session, p: Portatore) -> list[StatusIstanza]:
    """Le istanze «finché l'origine lo mantiene» di cui `p` è l'origine, su chiunque siano."""
    return list(db.scalars(select(StatusIstanza).where(StatusIstanza.finche_origine.is_(True),
                                                         StatusIstanza.usata_da_portatore_id == p.portatore_id)
                           .order_by(StatusIstanza.id)))


def portatore_di(db: Session, r: StatusIstanza) -> "Portatore | PT.Copia | None":
    return PT.con_status(db, r.portatore_id)


# ---------------------------------------------------------------- lettura

def di(db: Session, p: Portatore, *, nascosti: bool = False) -> list[dict]:
    """Gli status che il portatore ha addosso, come li mostra la scheda: [{id, status_id, nome, descrizione, polarita,
    durata_s (None = perenne), turni (la durata in turni di scontro, 0 = perenne), stack, valore, chiave,
    tipo_danno, origine_voce_id, applicata_at, visibile, flags, veicolo, origine_pg_abilita_id, origine_abilita,
    usata_da_pg_id, usata_da, blocco ({abilita_id, abilita, grado, rami} se l'istanza limita un'abilità, D89)}],
    nell'ordine in cui sono arrivati. In coda, gli status **posseduti come tratto** (passo 9): stessa forma, `id`
    vuoto e `tratto` = {concessione_id, fonte_id, fonte, fonte_tipo}; restano finché il portatore possiede la fonte. Gli ultimi cinque sono l'origine (D55): come è arrivato (`mano`, `abilita`,
    `sistema`; vuoto = non registrato) e, per un'abilità, l'istanza che l'ha causato, il nome della sua definizione
    (letto adesso dal catalogo, mai salvato) e il PG che l'ha usata (id e nome). `chiave` è ciò
    che si mostra (la statistica di combattimento modificata, il nome della statistica del catalogo indicata da
    `statistica_id`, o il nome del tipo di danno); `tipo_danno` è il
    riferimento del tipo di danno (D41), vuoto se lo status non ne riguarda uno; `flags` sono i comportamenti dello
    status, propri ed ereditati (uno scudo si riconosce da lì, mai dal nome). `aggiunte` (D120) = ciò che l'istanza
    porta in più, [{status_id, nome, valore, flags}]; `eccezione` (D122) = la priorità dell'eccezione «si unisce
    comunque» data alla nascita, o vuota.
    **Senza `nascosti` gli status che il giocatore non deve vedere non ci sono (D53)**: li chiede solo chi risponde
    al Master."""
    out = []
    righe = [r for r in _righe(db, p) if nascosti or r.visibile_al_giocatore]
    tipi = ST.tipi_danno(db) if any(r.tipo_danno_voce_id is not None for r in righe) else None
    flags = {d["id"]: d["flags"] for d in ST.definizioni(db)} if righe else {}
    defs = ST.definizioni_per_id(db)  # lette una volta per sessione (memo)
    for r in righe:
        d = db.get(Status, r.status_id)
        out.append({"id": r.id, "status_id": r.status_id, "nome": r.etichetta or d.voce.nome,
                    "descrizione": d.voce.descrizione or "", "polarita": r.polarita or d.polarita,
                    "durata_s": r.durata_s, "turni": ST.turni_di(r.durata_s), "stack": r.stack,
                    "valore": rules.clean(r.valore),
                    "chiave": TD.nome(tipi, TD.rif_voce(r.tipo_danno_voce_id)) if r.tipo_danno_voce_id is not None
                    else _nome_di_voce(db, r.statistica_id) if r.statistica_id is not None else r.chiave or "",
                    "statistica_id": r.statistica_id,
                    "tipo_danno": TD.da_colonne(r.chiave if r.chiave in TD.SISTEMA else None, r.tipo_danno_voce_id),
                    "origine_voce_id": r.origine_voce_id,
                    "applicata_at": r.applicata_at, "visibile": bool(r.visibile_al_giocatore),
                    "flags": list(flags.get(r.status_id, ())),
                    # D503: ciò che fa, in numeri («DEX −5»), dai modificatori del catalogo e dall'intensità
                    "effetti": ST.effetti_testi(defs.get(r.status_id), r.valore),
                    "veicolo": r.veicolo, "origine_pg_abilita_id": r.origine_pg_abilita_id,
                    "origine_abilita": _nome_abilita(db, r),
                    "usata_da_pg_id": r.usata_da_pg_id,
                    "usata_da": _nome_pg(db, r.usata_da_pg_id),
                    # D89: se l'istanza limita un'abilità, quale (per id, con il nome letto adesso) e come
                    "blocco": {"abilita_id": r.blocco_abilita_id, "abilita": _nome_di_voce(db, r.blocco_abilita_id),
                               "grado": r.blocco_grado,
                               "rami": 1 if r.blocco_rami is None else rules.clean(r.blocco_rami)}
                    if r.blocco_abilita_id is not None else None,
                    "aggiunte": [{"status_id": a.status_id, "nome": _nome_di_voce(db, a.status_id),
                                  "valore": rules.clean(a.valore), "flags": list(flags.get(a.status_id, ()))}
                                 for a in r.aggiunte],
                    "eccezione": r.eccezione_priorita,
                    # D124: la durata «finché l'origine lo mantiene», e chi la mantiene (per id, il nome letto adesso)
                    "finche_origine": bool(r.finche_origine), "origine": _origine_out(db, r)})
    tratti = _tratti(db, p)
    if tratti:
        flags = flags or {d["id"]: d["flags"] for d in ST.definizioni(db)}
    for t in tratti:
        d = db.get(Status, t["status_id"])
        out.append({"id": None, "status_id": t["status_id"], "nome": d.voce.nome, "descrizione": d.voce.descrizione or "",
                    "polarita": d.polarita, "durata_s": None, "turni": 0, "stack": t["stack"],
                    "valore": rules.clean(t["valore"]), "chiave": "", "statistica_id": None, "tipo_danno": None,
                    "origine_voce_id": t["fonte_id"], "applicata_at": t.get("acquisito_at") or "", "visibile": True,
                    "flags": list(flags.get(t["status_id"], ())), "veicolo": "sistema", "origine_pg_abilita_id": None,
                    "effetti": ST.effetti_testi(defs.get(t["status_id"]), t["valore"]),
                    "origine_abilita": None, "usata_da_pg_id": None, "usata_da": None, "blocco": None,
                    "aggiunte": [], "eccezione": None, "finche_origine": False, "origine": None,
                    "tratto": {k: t[k] for k in ("concessione_id", "fonte_id", "fonte", "fonte_tipo")}})
    return out


def _origine_out(db: Session, r: StatusIstanza) -> dict | None:
    """Chi ha causato l'istanza, come lo legge la scheda: {tipo (pg, npc, creatura), id, nome}; None se non lo
    ricorda."""
    chi = _chi_di(r)
    p = portatore(db, chi) if chi else None
    if p is None:
        return None
    p = (db.get(Npc, r.volto_id) if r.volto_id is not None else None) or p  # D590: la personalità di allora
    return {"tipo": PT.tipo_di(p), "id": p.id, "nome": p.name}


def _tratti(db: Session, p: Portatore) -> list[dict]:
    """Gli status che il portatore ha per una concessione **vincolata** che vale adesso (app/concessioni.py, D80):
    nessuna riga. Nelle risposte e nello stato di uno scontro restano sotto la chiave `tratto`."""
    if isinstance(p, PT.Copia):
        return []
    from . import concessioni  # import locale: concessioni usa questo modulo
    return concessioni.status_vincolati(db, p)


def con_flag_addosso(db: Session, p: Portatore, flag: str) -> bool:
    """Il portatore ha adesso uno status con quel flag (proprio o ereditato), addosso o per una concessione vincolata?"""
    ids = {d["id"] for d in ST.definizioni(db) if flag in d["flags"]}
    return bool(ids) and (any(r.status_id in ids for r in _righe(db, p)) or any(t["status_id"] in ids for t in _tratti(db, p)))


def _tratto_per_motore(tab: dict, t: dict) -> dict:
    """Uno status di tratto nella forma che il motore tiene nello stato: perenne, non dissolvibile, senza istanza."""
    d = ST.definizione(tab, t["status_id"])
    flags = d.get("flags") or ()
    return {"nome": d.get("nome") or f"status {t['status_id']}", "polarita": d.get("polarita") or "buono",
            "stack": t["stack"], "turni": 0, "valore": rules.clean(t["valore"]), "fonte": "", "stat": "",
            "mod": ST.mod_di(d), "dispellabile": False,
            "negativo": "valore_negativo" in flags, "status_id": t["status_id"], "durata_s": None,
            "origine": t["fonte_id"], "veicolo": "sistema", "tratto": t["concessione_id"]}


def _nome_di_voce(db: Session, voce_id: int) -> str:
    """Il nome di una voce del catalogo indicata per id (la statistica a cui uno status si riferisce)."""
    voce = db.get(Voce, voce_id)
    return voce.nome if voce is not None else ""


def _nome_voce(db: Session, voce_id: int | None) -> str | None:
    voce = db.get(Voce, voce_id) if voce_id is not None else None
    return voce.nome if voce is not None and voce.tipo == "abilita" else None


def _nome_abilita(db: Session, r: StatusIstanza) -> str | None:
    """Il nome dell'abilità da cui lo status è nato, letto adesso dal catalogo: quello della definizione dell'istanza
    che l'ha causato; se l'istanza non c'è più, quello della voce rimasta come origine (se è un'abilità)."""
    if r.veicolo != "abilita":
        return None
    ist = PA.istanza(db, r.origine_pg_abilita_id) if r.origine_pg_abilita_id is not None else None
    return _nome_voce(db, ist.abilita_id if ist is not None else r.origine_voce_id)


def _nome_pg(db: Session, pg_id: int | None) -> str | None:
    pg = db.get(Character, pg_id) if pg_id is not None else None
    return pg.name if pg is not None else None


# ---------------------------------------------------------------- fra le righe e lo stato del motore

def _per_motore(tab: dict, r: StatusIstanza) -> dict:
    """Una riga nella forma che il motore tiene nello stato (engine.py, «Status»). `fonte` è vuota: chi l'ha causato
    è un combattente dello scontro in cui è nato, e fuori da quello non c'è più."""
    d = ST.definizione(tab, r.status_id)
    flags = d.get("flags") or ()
    st = {"nome": r.etichetta or d.get("nome") or f"status {r.status_id}",
          "polarita": r.polarita or d.get("polarita") or "cattivo", "stack": r.stack, "turni": 0,
          "valore": rules.clean(r.valore), "fonte": "",
          "stat": TD.rif_voce(r.statistica_id) if r.statistica_id is not None else TD.da_colonne(r.chiave, r.tipo_danno_voce_id) or "",
          "mod": ST.mod_di(d), "dispellabile": d.get("dispellabile", True),
          "negativo": "valore_negativo" in flags, "status_id": r.status_id, "durata_s": None, "istanza": r.id}
    ST.imposta_durata(st, r.durata_s)
    st.update(_origine_motore(r))
    if not r.visibile_al_giocatore:
        st["nascosto"] = True
        if r.occulta is not None:
            st["occulta"] = r.occulta
    if r.scatto_s:
        st["scatto_s"] = r.scatto_s
    if r.blocco_abilita_id is not None:  # D89: il blocco viaggia con l'istanza: se un «Annulla» la ricrea, resta
        st["blocco"] = {"abilita_id": r.blocco_abilita_id, "grado": r.blocco_grado, "rami": r.blocco_rami}
    if r.eccezione_priorita is not None:  # D122: l'eccezione data alla nascita da una passiva di chi l'ha applicata
        st["eccezione"] = r.eccezione_priorita
    if r.aggiunte:  # D120: ciò che l'istanza porta in più
        st["aggiunte"] = _aggiunte(tab, r)
    return st


def _origine_motore(r: StatusIstanza) -> dict:
    """L'origine di una riga (D55, D124) nella forma del motore (`status.CHIAVI_ORIGINE`): la voce che l'ha causata,
    il veicolo, l'abilità, chi l'ha usata, chi la mantiene."""
    st: dict = {}
    if r.origine_voce_id is not None:
        st["origine"] = r.origine_voce_id
    if r.veicolo:  # l'origine viaggia con l'istanza: se un «Annulla» la ricrea, resta quella (D55)
        st["veicolo"] = r.veicolo
    if r.veicolo == "abilita":  # da quale abilità: l'istanza, per id (la definizione è la sua)
        st["abilita"] = {"istanza": r.origine_pg_abilita_id, "voce": None}
    if r.usata_da_pg_id is not None:
        st["usata_da_pg"] = r.usata_da_pg_id
    elif _chi_di(r) is not None:  # D124: chi l'ha causato non è un PG
        st["usata_da"] = _chi_di(r)
    if r.finche_origine:  # D124: chi lo mantiene, come portatore (nello scontro, il combattente che lo è)
        st["finche_origine"] = {"chi": _chi_di(r) or {}}
    return st


def _aggiunte(tab: dict, r: StatusIstanza) -> list[dict]:
    """Gli effetti aggiunti di un'istanza salvata, nella forma del motore (`engine.aggiunta`)."""
    return [E.aggiunta(tab, a.status_id, rules.clean(a.valore)) for a in r.aggiunte]


def _aggiunte_di(st: dict) -> list[tuple]:
    """Gli effetti aggiunti di un'istanza dello stato, come si confrontano con le righe: [(status_id, valore)]."""
    return [(a.get("status_id"), float(rules.num(a.get("valore")))) for a in st.get("aggiunte") or []
            if a.get("status_id") is not None]


def _campi(tab: dict, st: dict, su_copia: bool = False) -> dict:
    """Ciò che di un'istanza dello stato si salva sulla riga."""
    d = ST.definizione(tab, st.get("status_id"))
    pol = st.get("polarita")
    durata = ST.durata_di(st)
    # A cosa si riferisce: un tipo di danno nato da una voce è una foreign key (D41), una statistica del catalogo
    # anche (`statistica_id`, passo 7c); il resto è vocabolario del motore (una statistica di combattimento)
    stat = str(st.get("stat") or "")
    con_tipo = bool(set(d.get("flags") or ()) & set(TD.FLAG_CON_TIPO))
    if stat and con_tipo:
        stat = TD.risolvi(tab.get("tipi_danno"), stat) or stat
    voce = TD.voce_di(stat)
    di_danno = voce is not None and (con_tipo or stat in ((tab.get("tipi_danno") or {}).get("tipi") or {}))
    tipo_voce = voce if di_danno else None
    statistica = voce if voce is not None and not di_danno else None
    mantenuto = bool(st.get("finche_origine")) and not st["finche_origine"].get("solo_scontro")
    return {"durata_s": min(MAX_SECONDI, durata) if durata and not mantenuto else None, "finche_origine": mantenuto,
            "stack": max(1, min(STACK_ISTANZA_MAX if su_copia else STACK_MAX, int(rules.num(st.get("stack")) or 1))),
            "valore": max(-1e9, min(1e9, float(rules.num(st.get("valore"))))),
            "etichetta": st.get("nome") if st.get("nome") and st.get("nome") != d.get("nome") else None,
            "chiave": (stat[:40] or None) if voce is None else None, "tipo_danno_voce_id": tipo_voce,
            "statistica_id": statistica,
            "polarita": pol if pol in ST.POLARITA and pol != d.get("polarita") else None,
            **_blocco_di(st),
            # D122: l'eccezione «si unisce comunque» data alla nascita
            **({"eccezione_priorita": int(st["eccezione"])} if st.get("eccezione") is not None else {})}


def _blocco_di(st: dict) -> dict:
    """Il blocco (D89) che un'istanza dello stato porta con sé, come colonne; vuoto se non ne porta."""
    b = st.get("blocco")
    if not isinstance(b, dict) or b.get("abilita_id") is None or b.get("grado") is None:
        return {}
    return {"blocco_abilita_id": int(b["abilita_id"]), "blocco_grado": int(b["grado"]),
            "blocco_rami": None if b.get("rami") is None else float(b["rami"])}


def carica_su(db: Session, p: Portatore, cb: dict, tab: dict) -> None:
    """Porta nello stato gli status che il portatore ha addosso adesso (le tabelle sono la verità): aggiorna quelli che
    lo stato conosce già, toglie quelli che fuori dallo scontro sono stati rimossi, aggiunge in coda quelli arrivati
    da fuori. Le etichette senza meccanica restano dove sono. Un'istanza che sulla tabella è uguale non viene
    toccata."""
    righe = {r.id: r for r in _righe(db, p)}
    visti: set[int] = set()
    nuovo = []
    for st in cb.get("status") or []:
        if st.get("tratto") is not None:  # i tratti si rileggono ogni volta dalle concessioni: vedi in fondo
            continue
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
        if bool(st.get("finche_origine")) != bool(r.finche_origine) \
                and not (st.get("finche_origine") or {}).get("solo_scontro"):  # D124: il Master ne ha cambiato la durata
            if r.finche_origine:
                st["finche_origine"] = {"chi": _chi_di(r) or {}}
            else:
                st.pop("finche_origine", None)
        if bool(st.get("nascosto")) == bool(r.visibile_al_giocatore):  # il Master lo ha mostrato o nascosto da fuori
            st.pop("nascosto", None) if r.visibile_al_giocatore else st.update(nascosto=True)
        if _aggiunte_di(st) != [(a.status_id, float(a.valore)) for a in r.aggiunte]:  # D120: ciò che ne resta
            st["aggiunte"] = _aggiunte(tab, r)
            if not st["aggiunte"]:
                st.pop("aggiunte")
        st.pop("specializzazioni", None)  # un dato di prima di D112, rimasto in uno scontro salvato: si ignora
        nuovo.append(st)
    nuovo += [_per_motore(tab, r) for i, r in righe.items() if i not in visti]
    nuovo += [_tratto_per_motore(tab, t) for t in _tratti(db, p)]  # chi ha perso la fonte non li ritrova
    cb["status"] = nuovo


def _origine(db: Session, st: dict, veicolo: str, fonti: dict | None) -> dict:
    """L'origine di un'istanza nuova, da ciò che il motore ha scritto sullo status (D55). Se nasce dagli effetti di
    un'abilità (`abilita` = {istanza, voce}) il veicolo è l'abilità, con l'istanza che l'ha causato, la sua
    definizione (`origine_voce_id`; se lo status nasce per soglia da un altro status, la voce è quello status e
    l'abilità resta nell'istanza) e il PG che l'ha usata: `fonte` è il combattente che l'ha causato, e `fonti` dice
    quali combattenti sono PG. Un'abilità che non è un'istanza del catalogo (l'attacco base, quella di una creatura) non ha id: resta
    solo il veicolo. Altrimenti vale il veicolo di chi salva: `mano` per ciò che il Master applica a mano, `sistema`
    per ciò che il programma fa da solo. Un'istanza che il motore aveva letto dalle tabelle porta già la sua origine
    e la conserva. Lo stato di uno scontro aperto prima del passo 7c può avere ancora un nome al posto degli id: non
    indica nessuna istanza."""
    ab = st.get("abilita")
    # chi l'ha causato, come portatore (D55, D124): scritto sull'istanza, altrimenti il combattente `fonte`
    if "usata_da_pg" in st:
        chi = {"pg_id": st["usata_da_pg"]} if st["usata_da_pg"] is not None else {}
    else:
        chi = st.get("usata_da") or (st.get("finche_origine") or {}).get("chi") or (fonti or {}).get(st.get("fonte")) or {}
    if ab:
        ist = PA.istanza(db, ab.get("istanza")) if isinstance(ab, dict) and ab.get("istanza") is not None else None
        # la voce che l'ha causato: lo status da cui nasce per soglia, se c'è (tre Gelo → Congelato: è il Gelo, e
        # l'abilità resta nell'istanza); altrimenti la definizione dell'abilità
        voce = st.get("origine") if st.get("origine") is not None else (ist.abilita_id if ist is not None else None)
        return {"veicolo": "abilita", "origine_pg_abilita_id": ist.id if ist is not None else None,
                "origine_voce_id": voce, **_colonne_chi(chi)}
    return {"veicolo": st.get("veicolo") if st.get("veicolo") in VEICOLI else veicolo,
            "origine_voce_id": st.get("origine"),
            **(_colonne_chi(chi) if st.get("finche_origine") or st.get("usata_da") else {})}


def sincronizza(db: Session, p: Portatore, lista: list[dict], tab: dict, applicata_da: int | None = None,
                veicolo: str = "sistema", fonti: dict | None = None) -> None:
    """Riporta sulle tabelle gli status che il motore ha lasciato addosso al portatore, con le tre operazioni: applica
    quelli nuovi (e ne scrive l'id nell'istanza dello stato), modifica quelli cambiati, rimuove quelli che non ci sono
    più. Un'istanza dello stato il cui id non è più di questo portatore (un «Annulla», un buff rubato) è nuova.
    `veicolo` e `fonti` servono a scrivere l'origine delle istanze nuove (`_origine`)."""
    righe = {r.id: r for r in _righe(db, p)}
    visti: set[int] = set()
    for st in lista:
        if st.get("status_id") is None:  # etichetta senza meccanica: non è un'istanza
            st.pop("istanza", None)
            continue
        if st.get("tratto") is not None:  # posseduto come tratto: non diventa mai una riga
            continue
        campi = _campi(tab, st, isinstance(p, PT.Copia))
        r = righe.get(st.get("istanza"))
        if r is not None and _tolta(r):  # tolta nel frattempo da ciò che un'altra è arrivata a fare (D81, D203)
            st.pop("istanza", None)
            visti.add(r.id)
            continue
        if r is None or r.id in visti or r.status_id != st["status_id"]:
            origine = _origine(db, st, veicolo, fonti)
            if campi["finche_origine"] and all(origine.get(c) is None for c in ORIGINE):
                # D124: lo mantiene chi non è un portatore salvato (un'evocazione): sulla riga è perenne, e lo
                # scontro lo segue da sé finché dura (`solo_scontro`); alla chiusura finisce (non ha un gruppo)
                campi["finche_origine"] = False
                st["finche_origine"]["solo_scontro"] = True
            r = applica(db, p, st["status_id"], **campi, applicata_da=applicata_da,
                        visibile=not st.get("nascosto"), occulta=st.get("occulta"), **origine,
                        aggiunte=[{"status_id": s, "valore": v} for s, v in _aggiunte_di(st)])
            st["istanza"] = r.id
        else:
            if (r.durata_s, r.stack, r.valore, bool(r.finche_origine)) != (
                    campi["durata_s"], campi["stack"], campi["valore"], campi["finche_origine"]):
                modifica(db, r, durata_s=campi["durata_s"], stack=campi["stack"], valore=campi["valore"],
                         finche_origine=campi["finche_origine"] and _chi_di(r) is not None)
            if _aggiunte_di(st) != [(a.status_id, float(a.valore)) for a in r.aggiunte]:
                _consuma_aggiunte(db, r, _aggiunte_di(st))
        visti.add(r.id)
    for i, r in righe.items():
        if i not in visti and not _tolta(r):
            rimuovi(db, r, p)


def _tolta(r: StatusIstanza) -> bool:
    """L'istanza è già stata tolta in questa transazione (da una concessione o da un'immunità arrivate mentre si
    riportava lo stato sulle tabelle)?"""
    from sqlalchemy import inspect as ispeziona
    stato = ispeziona(r)
    return stato.deleted or stato.was_deleted


def _consuma_aggiunte(db: Session, r: StatusIstanza, voluti: list[tuple]) -> None:
    """Gli effetti aggiunti di un'istanza diventano quelli rimasti nello stato (D120): uno scudo aggiunto assorbe e
    cala, uno esaurito o un salvavita che ha salvato se ne va. Non se ne aggiungono: si scrivono solo alla nascita."""
    resto = list(voluti)
    for a in list(r.aggiunte):
        q = next((x for x in resto if x[0] == a.status_id), None)
        if q is None:
            r.aggiunte.remove(a)
            continue
        resto.remove(q)
        if float(a.valore) != q[1]:
            a.valore = _valore(q[1])
    db.flush()


def carica(db: Session, state: dict) -> None:
    """Prima di un'azione di scontro: gli status di ogni combattente che è un portatore salvato, dalle tabelle."""
    tab = state.get("catalogo_status") or {}
    for cb in (state.get("combattenti") or {}).values():
        p = portatore(db, ST.portatore_di(cb))
        if p is not None:
            carica_su(db, p, cb, tab)


def salva(db: Session, state: dict, applicata_da: int | None = None) -> None:
    """Dopo un'azione di scontro: gli status di ogni combattente che è un portatore salvato, sulle tabelle. Chi non è
    un portatore (un'evocazione) tiene i suoi nello stato. `applicata_da` = l'utente che ha agito. Uno status nuovo
    che non viene da un'abilità (D55) lo ha messo il programma: veicolo `sistema`.
    D203: se ciò che è arrivato (uno status che concede l'immunità) rende immune un portatore a uno status che ha già,
    quello si toglie qui e lo stato si rilegge dalle tabelle."""
    tab = state.get("catalogo_status") or {}
    # quali combattenti sono portatori salvati: serve a scrivere chi ha usato l'abilità da cui nasce uno status (D55;
    # D124: anche un PNG o una creatura)
    fonti = {cid: ST.portatore_di(cb) for cid, cb in (state.get("combattenti") or {}).items()}
    fonti = {cid: chi for cid, chi in fonti.items() if chi}
    da_controllare(db)  # D124, D126: chi è inerme o è uscito non mantiene più nulla, nemmeno su chi è fuori
    salvati = []
    for cb in (state.get("combattenti") or {}).values():
        p = portatore(db, ST.portatore_di(cb))
        if p is None:
            for st in cb.get("status") or []:
                st.pop("istanza", None)
            continue
        sincronizza(db, p, cb.setdefault("status", []), tab, applicata_da, fonti=fonti)
        salvati.append((p, cb))
    for p, cb in salvati:  # D203: dopo che tutti sono sulle tabelle
        if togli_per_immunita(db, p):
            carica_su(db, p, cb, tab)


# ---------------------------------------------------------------- fuori dagli scontri

def passive_di(db: Session, p: Portatore) -> list[dict]:
    """**Le abilità passive del portatore, nella forma del motore** (D202): le stesse che un combattente porta in uno
    scontro (`uso.per_motore`, con la condizione d'uso, il dato dei comportamenti e l'intensità della fonte). Fuori
    da uno scontro lo stato di lavoro le porta tutte, così agiscono come in scontro: immunità, resistenze,
    vulnerabilità, scudi, invulnerabilità, anti-cura, salvavita e ogni altro comportamento. Di ogni
    portatore (D522)."""
    if not e_portatore(p):
        return []
    from . import uso as USO  # import locale: uso usa questo modulo
    return [a for a in USO.per_motore(db, p) if a.get("tipo_abilita") == "passiva"]


def spese_su(db: Session, p: Portatore, cb: dict) -> None:
    """**Lo scudo che le passive del portatore hanno già speso entra nello stato** (`passive_spese`, come il motore lo
    tiene): fuori dagli scontri (D215) e quando il portatore entra in uno scontro (D219: lo scudo è uno solo, e uno
    scontro comincia con quello che resta). Si legge da app/ricariche.py, il solo modulo che lo scrive."""
    if not e_portatore(p):
        return
    from . import ricariche, uso as USO  # import locale: si leggono solo qui
    cb["passive_spese"] = {USO.chiave_uso(a): {"scudo": q} for a, q in ricariche.spese(db, p).items()}


def scrivi_spese_da(db: Session, p: Portatore, cb: dict) -> None:
    """**Ciò che le passive del combattente hanno speso torna sul portatore** (D215, D219), con la funzione delle
    ricariche (`ricariche.scrivi_spese`): per ogni abilità passiva del combattente, lo scudo assorbito in parte che lo
    stato ricorda; 0 = intero (esaurito è stato un uso, o la sua ricarica è finita). Solo se lo stato lo ha letto
    (`spese_su`): un combattente che non lo conosce non lo riscrive."""
    if "passive_spese" not in cb or not e_portatore(p):
        return
    from . import ricariche, uso as USO  # import locale: si legge solo qui
    spese = {aid: 0.0 for aid in (ab.get("abilita_id") for ab in cb.get("abilita") or []
                                  if ab.get("tipo_abilita") == "passiva") if aid is not None}
    for k, v in (cb.get("passive_spese") or {}).items():
        aid = USO.abilita_di_chiave(k)
        if aid is not None:
            spese[aid] = rules.num((v or {}).get("scudo"))
    ricariche.scrivi_spese(db, p, spese)


def _stato_di(db: Session, p: Portatore, tab: dict) -> tuple[dict, dict, object]:
    """Uno stato di lavoro con il solo portatore, **come lo porta uno scontro** (D202, D214; pacchetto F, al posto
    della scelta 3553): ciò che serve a `engine.add_status`, a `engine.scatto_status` e agli inneschi per applicare le
    loro regole fuori da uno scontro, come in uno scontro. Lo carica il nucleo (app/portatore_motore.py, `FUORI`):
    - **Le risorse** che il portatore possiede, con i valori di adesso (HP, MP, SP e le altre): un innesco le cambia
      tutte, e chi chiude il lavoro le riscrive (il nucleo, `salva`; app/tempo.py per il tempo che passa).
    - **Le statistiche di combattimento** dalla funzione unica (`rules.valori_scheda`, come uno scontro): una formula
      che legge una statistica di chi agisce la legge come in scontro. Un esemplare di creatura non ha statistiche
      (D205): la legge come un combattente senza scheda.
    - **Tutte le abilità passive** (D202), con le ricariche che scorrono e lo scudo già speso (D215).
    - **I suoi status, anche quelli che ha come tratto** (D48, D202, D217): scattano e agiscono come in scontro;
      `sincronizza` non li scrive mai sulle righe.
    Fuori da uno scontro «inerme» è solo avere 0 HP: il combattente resta vivo (chi guida il tempo lo segue).
    Ritorna (stato, combattente, `Caricato` del nucleo: chi chiude il lavoro lo passa a `portatore_motore.salva`)."""
    from . import portatore_motore as PM  # import locale: il nucleo usa questo modulo
    cb, c = PM.carica(db, p, cid=_SOLO, pezzi=PM.FUORI, tab=tab)
    state = PM.stato(db, [cb])
    state["catalogo_status"] = tab
    return state, cb, c


def valori_di(cb: dict) -> dict:
    """Le risorse che il combattente possiede, con la chiave delle API ({"hp": …, "ki": …}) e il valore esatto."""
    out = {}
    for e in (cb.get("risorse") or {}).values():
        box, att, _ = E.dove(cb, e)
        out[str(e["codice"]).lower()] = rules.clean(rules.num(box.get(att)))
    return out


def _metti_valori(cb: dict, valori: dict) -> None:
    """Le risorse del combattente diventano `valori` ({chiave API: valore}); quelle non indicate restano."""
    for e in (cb.get("risorse") or {}).values():
        k = str(e["codice"]).lower()
        if valori.get(k) is not None:
            box, att, _ = E.dove(cb, e)
            box[att] = rules.num(valori[k])


def _scatti_dei_tratti(db: Session, p: Portatore) -> dict[int, int]:
    """{status: secondi dall'ultimo scatto} degli status che il portatore ha come tratto (`tratto_scatto`)."""
    if not e_portatore(p):
        return {}
    return {r.status_id: int(r.scatto_s) for r in db.scalars(select(TrattoScatto)
                                                             .where(TrattoScatto.portatore_id == p.portatore_id))}


def _scrivi_scatti_dei_tratti(db: Session, p: Portatore, scatti: dict[int, int]) -> None:
    """I secondi dall'ultimo scatto dei tratti a scatti del portatore (D48): {status: secondi}; 0 = nessuna riga. Gli
    status che `scatti` non nomina non si toccano."""
    if not e_portatore(p):
        return
    righe = {r.status_id: r for r in db.scalars(select(TrattoScatto)
                                                .where(TrattoScatto.portatore_id == p.portatore_id))}
    for sid, s in scatti.items():
        s = int(s or 0) % rules.turno_secondi()
        r = righe.get(sid)
        if s <= 0:
            if r is not None:
                db.delete(r)
        elif r is None:
            db.add(TrattoScatto(portatore_id=p.portatore_id, status_id=sid, scatto_s=s))
        elif r.scatto_s != s:
            r.scatto_s = s
    db.flush()


# Quante righe di registro degli inneschi tornano a chi fa passare il tempo, per portatore: oltre, una riga le conta.
MAX_RIGHE_INNESCHI = 100


def righe_inneschi(righe: list[dict]) -> dict:
    """Le righe del registro che gli inneschi hanno scritto fuori da uno scontro (D214), per chi fa passare il tempo:
    {registro: per il Master, registro_pubblico: per il giocatore, senza le righe che nominano uno status nascosto
    (D53)}. Oltre `MAX_RIGHE_INNESCHI` righe, l'ultima dice quante ne mancano."""
    out = {}
    for chiave, master in (("registro", True), ("registro_pubblico", False)):
        testi = [r["t"] for r in E.per_chi(righe, master)]
        if len(testi) > MAX_RIGHE_INNESCHI:
            testi = testi[:MAX_RIGHE_INNESCHI] + [f"… e altre {len(testi) - MAX_RIGHE_INNESCHI} righe."]
        out[chiave] = testi
    return out


def _esito(db: Session, p: Portatore, state: dict, caricato, applicata_da: int | None, veicolo: str) -> dict:
    """`registro` = cosa è successo, per il Master; `registro_pubblico` = ciò che può leggere anche il giocatore
    (senza le righe che nominano uno status nascosto, D53). Ciò che il lavoro ha cambiato torna sul portatore con il
    nucleo (`portatore_motore.salva`): status, risorse che un innesco ha cambiato (pacchetto F), usi delle passive e
    scudo speso; lo status appena arrivato può aver reso immune il portatore a uno che ha già (D203)."""
    from . import portatore_motore as PM  # import locale: il nucleo usa questo modulo
    esito = PM.salva(db, state, [caricato], utente=applicata_da, veicolo=veicolo)
    righe = state.get("registro") or []
    return {"registro": [r["t"] for r in E.per_chi(righe, True)],
            "registro_pubblico": [r["t"] for r in E.per_chi(righe, False)],
            "richieste": esito["richieste"], "status": di(db, p, nascosti=True)}


def applica_con_regole(db: Session, p: Portatore, rif, *, durata_s: int | None = None, stack: int = 1,
                       valore: float = 0, chiave: str = "", applicata_da: int | None = None,
                       visibile: bool | None = None, veicolo: str = "mano", origine: Portatore | None = None,
                       origine_voce_id: int | None = None, occulta: int | None = None) -> dict:
    """Il Master dà uno status a un portatore, in qualunque momento (D4). `rif` = id o nome dello status: va scelto dal
    catalogo, un nome che non c'è viene rifiutato. `durata_s` vuoto = perenne.
    È l'operazione «a mano», che le rotte riservano al Master (D55): l'origine scritta è `mano`. Il programma la usa
    anche per ciò che applica da solo con le stesse regole (i due status della morte): allora `veicolo` è `sistema`.
    Valgono le regole di uno scontro: se lo ha già gli stack si sommano e resta la durata più lunga, alla soglia si
    trasforma, chi è rivelato non diventa invisibile, e una combinazione riconosciuta apre una richiesta al Master
    (D12) senza bloccare nulla. `visibile` falso = il giocatore non lo vede (D53), vuoto = come dice lo status (D717); se si somma a uno che ha già, resta
    com'era quello. Ritorna {registro: cosa è successo, registro_pubblico, richieste: id delle richieste aperte,
    status}.
    **`origine` (D124)**: la durata è «finché l'origine lo mantiene», e `origine` è chi lo mantiene (un portatore:
    anche lo stesso `p`); `durata_s` non conta. Deve essere insieme a `p` (D126: lo stesso gruppo, o lo stesso
    scontro), altrimenti lo status finirebbe subito.
    **`origine_voce_id`**: la voce del catalogo che lo causa, se non è il Master (la fonte di una concessione che lo
    consegna, D202: lo stesso percorso di uno scontro). Nel risultato `applicato` dice se è arrivato addosso."""
    tab = ST.per_scontro(db)
    sid = ST.risolvi(tab, rif)
    if sid is None:
        raise IstanzaNonValida(f"«{rif}» non è uno status del catalogo.")
    if db.get(Status, sid).voce.stato == "archiviata":
        raise IstanzaNonValida("Questo status è archiviato: non si applica più.")
    _durata(durata_s), _stack(stack, isinstance(p, PT.Copia)), _valore(valore), _occulta(occulta)
    state, cb, caricato = _stato_di(db, p, tab)
    if isinstance(p, PT.Copia):
        cb["occulta"] = occulta if visibile is False else 0
    src = cb
    if origine is not None:
        from . import gruppi  # import locale: gruppi usa questo modulo
        if not gruppi.insieme(db, p, origine):
            raise IstanzaNonValida(f"{nome_di(origine)} non è insieme a {nome_di(p)} (né nello stesso gruppo né nello "
                                   "stesso scontro): non può mantenere uno status su di lui.")
        if chiave_di(origine) != chiave_di(p):
            src = {"id": "origine", "nome": nome_di(origine), "lato": "alleati", "vivo": True,
                   "portatore": chiave_di(origine), "status": [], "mantenuti": [], "storico": []}
            state["combattenti"]["origine"] = src
    ctx = E.Ctx(state, None, None)
    st = E.add_status(ctx, src, cb, sid, stack, valore=rules.clean(_valore(valore)),
                      stat_key=str(chiave or "")[:40], durata_s=durata_s or 0, nascosto=None if visibile is None else not visibile,
                      finche_origine=origine is not None, origine=origine_voce_id)
    E.drain(ctx)  # D214: gli inneschi delle passive, come in scontro
    return {**_esito(db, p, state, caricato, applicata_da, veicolo), "applicato": st is not None}


def combina(db: Session, p: Portatore, presente_id: int, in_arrivo_id: int, risultato_id: int | None, *,
            durata_s: int, valore: float = 0, applicata_da: int | None = None) -> dict:
    """Esegue fuori da uno scontro una combinazione accettata (D12): toglie i due status e applica il risultato
    (`durata_s` 0 = perenne; risultato vuoto = i due si tolgono e basta, D122). Se il portatore non li ha più
    entrambi solleva `IstanzaNonValida` e non cambia nulla."""
    tab = ST.per_scontro(db)
    state, cb, caricato = _stato_di(db, p, tab)
    if isinstance(p, PT.Copia):
        cb["occulta"] = _la_piu_occulta([r for r in _righe(db, p) if r.status_id in (presente_id, in_arrivo_id)])
    try:
        E.combina(state, _SOLO, presente_id, in_arrivo_id, risultato_id, durata_s=durata_s, valore=rules.clean(valore))
    except E.EngineError as ex:
        raise IstanzaNonValida(str(ex)) from None
    return _esito(db, p, state, caricato, applicata_da, "sistema")  # una regola del gioco accettata dal Master (D12)


def _la_piu_occulta(righe: list[StatusIstanza]) -> int | None:
    """Quanto è nascosto ciò che nasce da quegli status su una copia: quanto il più nascosto (0 = lo vedono tutti)."""
    valori = [0 if r.visibile_al_giocatore else r.occulta for r in righe]
    return None if None in valori else max(valori, default=0)


def passa_tempo(db: Session, p: Portatore, secondi: int) -> dict:
    """Reazione al tempo «durata degli status» (D15): passano `secondi` per il portatore, in qualsiasi contesto. Gli
    status a tempo perdono i secondi e a zero scadono (si rimuovono); i perenni restano.
    Ritorna {scaduti: [{id, status_id, nome, nascosto}], rimasti: quanti ne restano, scatti: [], registro,
    registro_pubblico, solo se ce ne sono} (chi ha un danno o una cura a turno passa da `Scorrere`, che dà la stessa forma; `registro` =
    ciò che hanno fatto gli inneschi, `righe_inneschi`). Ogni scadenza va nel registro del server, e uno status con il
    flag `avvisa_scadenza` avvisa il Master (`_avvisa`)."""
    righe = _righe(db, p)
    lista = [{"durata_s": r.durata_s, "riga": r, "status_id": r.status_id, "nascosto": not r.visibile_al_giocatore,
              "occulta": _la_piu_occulta([r])}
             for r in righe]
    rimaste, scadute = ST.passa(lista, secondi)
    for st in rimaste:
        if st["durata_s"] != st["riga"].durata_s:
            modifica(db, st["riga"], durata_s=st["durata_s"])
    out = []
    for st in scadute:
        r = st["riga"]
        out.append({"id": r.id, "status_id": r.status_id, "nome": r.etichetta or db.get(Status, r.status_id).voce.nome,
                    "nascosto": not r.visibile_al_giocatore})
        st.update(_origine_motore(r))  # D131: lo status che arriva al suo posto ha la sua origine
        rimuovi(db, r)
    if out:
        log.info("Status scaduti su %s (%s): %s", nome_di(p), ", ".join(f"{k} {v}" for k, v in chiave_di(p).items()),
                 ", ".join(f"{x['nome']} (status {x['status_id']})" for x in out))
        _avvisa(db, p, out)
    inneschi: list[dict] = []
    # di una copia uno per volta: ciò che nasce è nascosto quanto lo status da cui viene (D714)
    gruppi_ = [[x] for x in scadute] if isinstance(p, PT.Copia) else [scadute] if scadute else []
    applicati = [y for g in gruppi_ for y in _alla_scadenza(db, p, g, rimaste, inneschi=inneschi)]
    return {"scaduti": out, "rimasti": len(_righe(db, p)) if applicati else len(rimaste), "scatti": [], "a_terra": False,
            **({"applicati": applicati} if applicati else {}), **(righe_inneschi(inneschi) if inneschi else {})}


def _alla_scadenza(db: Session, p: Portatore, scadute: list[dict], rimaste: list[dict],
                   tab: dict | None = None, inneschi: list[dict] | None = None) -> list[dict]:
    """**«Alla scadenza applica» (D113 §6, D131) fuori dagli scontri**: le applicazioni che le definizioni delle
    istanze appena scadute indicano arrivano sul portatore con lo stesso calcolo del motore (`engine.alla_scadenza`)
    su uno stato di lavoro (stack, durata più lunga fra due, soglia, combinazioni proposte al Master), poi sulle righe
    con le tre operazioni. L'origine è quella dello status scaduto (le `scadute` la portano: `_origine_motore`); se lo
    status scaduto non ne ricorda una, il veicolo è `sistema`. Ritorna [{status_id, nome, durata_s, finche_origine,
    stack, valore, da, nascosto}] di ciò che è stato applicato. `inneschi` riceve le righe di registro che gli
    inneschi delle passive hanno scritto (D214)."""
    tab = tab if tab is not None else ST.per_scontro(db)
    if not any(ST.definizione(tab, x.get("status_id")).get("alla_scadenza") for x in scadute):
        return []  # nulla da applicare: nessuno stato di lavoro
    state, cb, caricato = _stato_di(db, p, tab)
    if isinstance(p, PT.Copia):
        cb["occulta"] = scadute[0].get("occulta")
    ctx = E.Ctx(state, None, None)
    out = E.alla_scadenza(ctx, cb, scadute)
    n = len(state["registro"])
    E.drain(ctx)  # D214: gli inneschi delle passive, come in scontro
    if inneschi is not None:
        inneschi += state["registro"][n:]
    if not out:
        return []
    _esito(db, p, state, caricato, None, "sistema")
    log.info("Alla scadenza su %s (%s): %s", nome_di(p), ", ".join(f"{k} {v}" for k, v in chiave_di(p).items()),
             ", ".join(f"{x['nome']} (status {x['status_id']}, {x['durata_s']} s, da {x['da']})" for x in out))
    return out


# ---------------------------------------------------------------- avviso alla scadenza (D9)

FLAG_AVVISO = "avvisa_scadenza"


def _avvisa(db: Session, p: Portatore | None, scaduti: list[dict], nome: str | None = None) -> list:
    """Per ogni status scaduto la cui definizione ha il flag `avvisa_scadenza` (proprio o ereditato) apre un avviso per
    il Master: lo status è terminato, la conseguenza la decide lui (D9). `scaduti` = [{status_id, nome}]."""
    ids = {x.get("status_id") for x in scaduti if x.get("status_id") is not None}
    if not ids:
        return []
    con_flag = {d["id"] for d in ST.definizioni(db) if d["id"] in ids and FLAG_AVVISO in d["flags"]}
    chi = nome or (nome_di(p) if p is not None else "un combattente")
    out = []
    for x in scaduti:
        if x.get("status_id") in con_flag:
            out.append(avvisi.avvisa_master(
                db, f"«{x['nome']}» è terminato su {chi}",
                f"Lo status «{x['nome']}» che {chi} aveva addosso è scaduto. Il programma non calcola nessuna "
                "conseguenza: decidila tu, poi chiudi questo avviso.",
                char_id=p.id if isinstance(p, Character) else None))
    return [t for t in out if t is not None]


def avvisa_scadenze(db: Session, state: dict) -> list:
    """Dopo un'azione di scontro: gli status che il motore ha visto scadere a fine turno (`stato["scaduti"]`, che viene
    svuotato) avvisano il Master se la loro definizione lo chiede. Vale per ogni combattente, portatore salvato o no."""
    pendenti = state.pop("scaduti", None) or []
    out = []
    for x in pendenti:
        cb = (state.get("combattenti") or {}).get(x.get("combattente")) or {}
        out += _avvisa(db, portatore(db, ST.portatore_di(cb)), [x], nome=cb.get("nome"))
    return out


# ---------------------------------------------------------------- danni e cure a turno fuori dagli scontri (D48)

def _a_scatti(st: dict) -> bool:
    mod = st.get("mod") or {}
    return bool(mod.get("tick_danno") or mod.get("tick_cura")) \
        and rules.num(st.get("valore")) * max(1, int(st.get("stack") or 1)) > 0


def _prossimo_scatto(st: dict) -> int | None:
    """Fra quanti secondi scatta il danno o la cura a turno di un'istanza; None se non è uno status a scatti.
    Uno status a tempo scatta una volta per ogni turno che gli resta (3 turni rimasti = 3 scatti, l'ultimo quando
    scade): i momenti si contano dalla durata rimasta, quindi non dipendono da come il tempo viene diviso. Uno
    perenne scatta ogni turno, contando i secondi dall'ultimo scatto (`scatto_s`)."""
    if not _a_scatti(st):
        return None
    d = ST.durata_di(st)
    if d is None:
        return rules.turno_secondi() - int(st.get("scatto_s") or 0) % rules.turno_secondi()
    return d - rules.turno_secondi() * (ST.turni_di(d) - 1)


TICK = ("tick_danno", "tick_cura")


def _con_passive_a_turno(db: Session, p: Portatore) -> bool:
    return e_portatore(p) and any(PA.ha_flag(db, p, f) for f in TICK)


def passive_a_turno(db: Session, p: Portatore, abilita: list[dict] | None = None) -> list[dict]:
    """**I danni e le cure a turno delle abilità passive del portatore, fuori dagli scontri** (D198, estende D48):
    ognuna nella forma di uno status perenne (`engine.come_status`, la stessa che il motore usa a inizio turno), con
    l'intensità con cui la fonte concede la passiva e il tipo del suo dato (D121, D127). Una passiva non scade: scatta
    ogni 6 secondi finché il portatore la ha, contando i secondi dall'ultimo scatto sulla sua istanza
    (`pg_abilita.scatto_s`). Una passiva con una condizione d'uso vale solo durante un'azione (D112): qui no.
    `abilita` = le passive del portatore già lette (`passive_di`), per non rileggerle."""
    if not _con_passive_a_turno(db, p):
        return []
    out = []
    for ab in abilita if abilita is not None else passive_di(db, p):
        if not any(f in ((ab.get("comportamenti") or {}).get("flags") or ()) for f in TICK):
            continue
        x = E.come_status({"abilita": [ab]}, ab)
        if x is None or not any((x.get("mod") or {}).get(f) for f in TICK):
            continue
        r = db.get(PgAbilita, ab["istanza_id"])
        out.append({**x, "pg_abilita_id": ab["istanza_id"], "scatto_s": int(r.scatto_s or 0) if r is not None else 0})
    return out


class Scorrere:
    """Il tempo che passa per un portatore che ha addosso un danno o una cura a turno (D48, D39).
    Lavora su una copia degli status, nella forma del motore, e fa scattare ogni status con `engine.scatto_status`:
    lo stesso calcolo dell'inizio turno in uno scontro (valore × stack, resistenze, scudi, anti-cura). Chi guida
    (`tempo.avanza_tempo`) fa passare il tempo un pezzo alla volta, fino al prossimo scatto, e fra un pezzo e l'altro
    applica la rigenerazione: così 18 secondi in una volta danno lo stesso risultato di 6 secondi per tre volte.
    Alla fine `salva` riporta tutto sulle righe con le tre operazioni.
    Lo stato di lavoro porta tutte le risorse del portatore (pacchetto F): chi guida gliele passa a ogni pezzo e le
    riceve indietro, con ciò che gli scatti e gli inneschi hanno cambiato (HP, MP, SP e le altre). Scattano anche gli
    status che il portatore ha come tratto; i loro secondi dall'ultimo scatto si salvano in `tratto_scatto`."""

    def __init__(self, db: Session, p: Portatore):
        self.db, self.p = db, p
        self.tab = ST.per_scontro(db)
        self.state, self.cb, self.caricato = _stato_di(db, p, self.tab)
        self.scaduti: list[dict] = []
        self.applicati: list[dict] = []  # ciò che «alla scadenza applica» ha messo addosso (D113 §6)
        self.totali: dict[int, dict] = {}  # id dell'istanza → {nome, nascosto, status_id, scatti, hp}
        self.a_terra = False
        self.inneschi: list[dict] = []  # D214: le righe di registro che gli inneschi hanno scritto
        # D198: i danni e le cure a turno delle abilità passive del portatore, nella forma di uno status perenne
        self.passive = passive_a_turno(db, p, self.cb["abilita"])

    def a_scatti(self) -> bool:
        return any(_a_scatti(st) for st in [*self.cb["status"], *self.passive])

    def prossimo(self) -> int | None:
        """Fra quanti secondi c'è il prossimo scatto; None se non ne restano."""
        tempi = [t for t in (_prossimo_scatto(st) for st in [*self.cb["status"], *self.passive]) if t is not None]
        return min(tempi) if tempi else None

    def durata_minima(self) -> int | None:
        """La durata più corta fra gli status a tempo: finché non passa, l'elenco degli status non cambia da solo."""
        durate = [d for d in (ST.durata_di(st) for st in self.cb["status"]) if d is not None]
        return min(durate) if durate else None

    def impronta(self) -> tuple:
        """Ciò che degli status può cambiare con uno scatto (non la durata): serve a riconoscere una situazione ferma."""
        return (tuple((st.get("istanza"), st.get("stack"), st.get("valore")) for st in self.cb["status"]),
                repr(sorted((self.cb.get("passive_spese") or {}).items())),  # D215: lo scudo di una passiva che cala
                repr(sorted((self.cb.get("contatori") or {}).items())))

    def passa(self, secondi: int, valori: dict) -> dict:
        """Passano `secondi`, non oltre il prossimo scatto. Nell'ordine: scade ciò che finisce prima, scattano gli
        status il cui momento è arrivato (uno status che scade proprio ora vale ancora per questo scatto, come in uno
        scontro dove le durate scalano a fine turno), poi le durate scalano. `valori` = le risorse del portatore
        adesso ({chiave API: valore}; senza i punti vita gli scatti non hanno su cosa agire). Ritorna le risorse dopo,
        con ciò che scatti e inneschi hanno cambiato."""
        cb = self.cb
        _metti_valori(cb, valori)
        hp = valori.get(E.CAMPI_SISTEMA["HP"])
        scattano = [st for st in [*cb["status"], *self.passive] if _prossimo_scatto(st) == secondi]
        if scattano:
            prima = [st for st in cb["status"] if (ST.durata_di(st) or secondi) < secondi]
            for st in prima:  # scade prima dello scatto: il tempo che avanza oltre la scadenza (D113 §6)
                st["oltre"] = secondi - ST.durata_di(st)
            if prima:
                self.scaduti += prima
                E.remove_status(cb, lambda x: any(x is v for v in prima))
            if hp is not None:
                ctx = E.Ctx(self.state, None, None)
                for st in scattano:
                    cb["vivo"] = cb["hp"] > 0
                    if not cb["vivo"] or not any(st is x for x in [*cb["status"], *self.passive]):
                        continue
                    era = cb["hp"]
                    E.scatto_status(ctx, cb, st)
                    t = self.totali.setdefault(id(st), {"id": st.get("istanza"), "status_id": st.get("status_id"),
                                                        "nome": st["nome"], "nascosto": bool(st.get("nascosto")),
                                                        "scatti": 0, "hp": 0.0})
                    t["scatti"] += 1
                    t["hp"] += cb["hp"] - era
                    if era > 0 and cb["hp"] <= 0:
                        self.a_terra = True
                # D214: gli inneschi delle passive del portatore (colpito, soglia di vita…), come alla fine degli
                # scatti di inizio turno in uno scontro (`engine.start_turn`)
                era = cb["hp"]
                cb["vivo"] = era > 0
                self._drain(ctx)
                if era > 0 and cb["hp"] <= 0:
                    self.a_terra = True
                cb["vivo"] = True  # fuori da uno scontro «inerme» è solo avere 0 HP: lo stato di lavoro non lo ricorda
        self.salta(secondi)
        if scattano and prima:  # dopo `salta`: il nuovo status perde solo il tempo passato dopo la scadenza
            self._alla_scadenza(prima)
        return {**valori, **valori_di(cb)}

    def _drain(self, ctx) -> None:
        """Gli inneschi delle passive (D214), come in scontro; le righe che scrivono tornano a chi fa passare il tempo.
        Il resto del registro di lavoro non serve: si svuota."""
        reg = self.state["registro"]
        n = len(reg)
        E.drain(ctx)
        self.inneschi += reg[n:]
        del reg[:]

    def salta(self, secondi: int) -> None:
        """Le durate scalano di `secondi` senza scatti (chi guida sa che in questo tempo non cambia nulla)."""
        cb = self.cb
        for st in [*cb["status"], *self.passive]:  # D198: una passiva non scade, scatta come uno status perenne
            if _a_scatti(st) and ST.durata_di(st) is None:
                st["scatto_s"] = (int(st.get("scatto_s") or 0) + secondi) % rules.turno_secondi()
        cb["status"], scaduti = ST.passa(cb["status"], secondi)
        self.scaduti += scaduti
        if scaduti:
            self._alla_scadenza(scaduti)

    def _alla_scadenza(self, scaduti: list[dict]) -> None:
        """«Alla scadenza applica» (D113 §6) sullo stato di lavoro: lo stesso calcolo del motore e di `passa_tempo`
        (`status.alla_scadenza`), applicato con `engine.add_status`; `salva` lo riporta sulle righe."""
        ctx = E.Ctx(self.state, None, None)
        self.applicati += E.alla_scadenza(ctx, self.cb, scaduti)
        self._drain(ctx)  # D214

    def salva(self) -> dict:
        """Riporta sulle righe ciò che il tempo ha cambiato. Ritorna {scaduti: [{id, status_id, nome, nascosto}],
        rimasti, scatti: [{id, status_id, nome, nascosto, scatti, hp}] (quante volte è scattato ogni status e di
        quanto ha cambiato gli HP in tutto), a_terra: gli HP sono arrivati a zero, registro e registro_pubblico: ciò che
        hanno fatto gli inneschi (`righe_inneschi`)}."""
        from . import portatore_motore as PM  # import locale: il nucleo usa questo modulo
        db, p = self.db, self.p
        # il nucleo: status, usi delle passive (lo scudo esaurito, il salvavita che salva: D202), scudo speso, secondi
        # dei tratti a scatti (D48), ciò che «alla scadenza» ha riconosciuto (D12). Le risorse le ha già scritte chi
        # guida il tempo (app/tempo.py) con gli stessi valori: non cambiano
        PM.salva(db, self.state, [self.caricato])
        righe = {r.id: r for r in _righe(db, p)}
        for st in self.cb["status"]:
            r = righe.get(st.get("istanza"))
            if r is not None and r.scatto_s != int(st.get("scatto_s") or 0):
                modifica(db, r, scatto_s=int(st.get("scatto_s") or 0))
        for x in self.passive:  # D198: i secondi dall'ultimo scatto della passiva, sulla sua istanza
            r = db.get(PgAbilita, x["pg_abilita_id"])
            if r is not None and int(r.scatto_s or 0) != int(x.get("scatto_s") or 0):
                r.scatto_s = int(x.get("scatto_s") or 0) % rules.turno_secondi()
        db.flush()
        scaduti = [{"id": st.get("istanza"), "status_id": st.get("status_id"), "nome": st["nome"],
                    "nascosto": bool(st.get("nascosto"))} for st in self.scaduti]
        if scaduti:
            log.info("Status scaduti su %s (%s): %s", nome_di(p), ", ".join(f"{k} {v}" for k, v in chiave_di(p).items()),
                     ", ".join(f"{x['nome']} (status {x['status_id']})" for x in scaduti))
            _avvisa(db, p, scaduti)
        return {"scaduti": scaduti, "rimasti": len(self.cb["status"]),
                "scatti": [{**t, "hp": rules.clean(t["hp"])} for t in self.totali.values()], "a_terra": self.a_terra,
                **({"applicati": list(self.applicati)} if self.applicati else {}),
                **(righe_inneschi(self.inneschi) if self.inneschi else {})}


def scorrere(db: Session, p: Portatore) -> Scorrere | None:
    """Lo stato di lavoro per far passare il tempo a chi ha addosso un danno o una cura a turno; None se non ne ha
    (allora le durate scalano e basta: `passa_tempo`). D198: anche chi possiede un'abilità passiva con un danno o una
    cura a turno; pacchetto F: anche chi ha come tratto uno status con un danno o una cura a turno."""
    if not _righe(db, p) and not _con_passive_a_turno(db, p) and not _tratti(db, p):
        return None
    sc = Scorrere(db, p)
    return sc if sc.a_scatti() else None


def prossimi_danni(db: Session, p: Portatore, da: Callable[[int | None], bool]) -> dict[int, int]:
    """{status: fra quanti secondi} dei danni a turno addosso al portatore la cui origine (una voce del catalogo) è fra quelle di
    `da` (D719)."""
    out: dict[int, int] = {}
    for st in _stato_di(db, p, ST.per_scontro(db))[1]["status"]:
        s = _prossimo_scatto(st) if (st.get("mod") or {}).get("tick_danno") and da(st.get("origine")) else None
        if s is not None:
            out[st["status_id"]] = min(s, out.get(st["status_id"], s))
    return out


def racconto(esito: dict, tutti: bool = False) -> list[str]:
    """Ciò che il tempo ha fatto agli status di un portatore, in parti di frase per il registro: gli HP tolti o dati
    da ogni status a scatti, «inerme», gli status terminati. Senza `tutti` è la forma per il giocatore (D53): uno
    status nascosto non viene nominato, i suoi HP si sommano sotto «altro» e la sua fine non si scrive."""
    parti = []
    altro = 0.0
    for t in esito.get("scatti") or []:
        if not t["hp"]:
            continue
        if t["nascosto"] and not tutti:
            altro += t["hp"]
        else:
            parti.append(f"{t['nome']} {rules.fmt_delta(t['hp'])} HP")
    if altro:
        parti.append(f"altro {rules.fmt_delta(altro)} HP")
    if esito.get("a_terra"):
        parti.append("HP a zero")
    finiti = [x["nome"] for x in esito.get("scaduti") or [] if tutti or not x.get("nascosto")]
    if finiti:
        parti.append("status terminati: " + ", ".join(finiti))
    arrivati = [x["nome"] for x in esito.get("applicati") or [] if tutti or not x.get("nascosto")]
    if arrivati:  # D113 §6: ciò che uno status scaduto applica da sé
        parti.append("alla scadenza: " + ", ".join(arrivati))
    return parti


# ---------------------------------------------------------------- plancia: danno dato a mano, morte

def alla_morte(db: Session, p: Portatore) -> list[dict]:
    """D50: alla morte il portatore perde gli status che ha addosso, tranne quelli con il flag `persiste_alla_morte`
    (proprio o ereditato). Vale per benefici e dannosi. Con `rimuovi`. Ritorna [{nome, nascosto}] di quelli persi.
    D124: chi muore smette anche di mantenere gli status che manteneva, su di sé e sugli altri (`rimuovi`)."""
    persi_altrove = 0
    for r in _mantenute_da(db, p):
        persi_altrove += 1
        rimuovi(db, r)
    if persi_altrove:
        log.info("D124: %s muore e smette di mantenere %s status.", nome_di(p), persi_altrove)
    righe = _righe(db, p)
    if not righe:
        return []
    restano = {d["id"] for d in ST.definizioni(db) if "persiste_alla_morte" in d["flags"]}
    persi = []
    for r in righe:
        if r.status_id in restano:
            continue
        persi.append({"nome": r.etichetta or db.get(Status, r.status_id).voce.nome, "nascosto": not r.visibile_al_giocatore})
        rimuovi(db, r)
    return persi


def dopo_riposo(db: Session, p: Portatore) -> list[dict]:
    """D56: dopo un riposo il portatore perde gli status la cui definizione ha il flag `rimosso_dal_riposo` (proprio
    o ereditato). Tutti gli altri restano: se dovevano finire, li ha già fatti scadere il tempo passato riposando.
    Con `rimuovi`. Ritorna [{nome, nascosto}] di quelli tolti."""
    righe = _righe(db, p)
    if not righe:
        return []
    via = {d["id"] for d in ST.definizioni(db) if "rimosso_dal_riposo" in d["flags"]}
    tolti = []
    for r in righe:
        if r.status_id not in via:
            continue
        tolti.append({"nome": r.etichetta or db.get(Status, r.status_id).voce.nome, "nascosto": not r.visibile_al_giocatore})
        rimuovi(db, r)
    return tolti


def di_base(db: Session, flag: str) -> dict | None:
    """La definizione dello status che il programma applica da solo per un suo compito, trovata dal flag (lo status
    di base di quel flag: app/status.py, `FLAG_DI_BASE`). None se il catalogo non ne ha."""
    sid = (ST.per_scontro(db).get("base") or {}).get(flag)
    return next((d for d in ST.definizioni(db) if d["id"] == sid), None) if sid is not None else None


# ---------------------------------------------------------------- D124, D126: chi mantiene che cosa

CHIAVE_CONTROLLO = "statisfy_controlla_mantenuti"
# Ciò che, tolto o cambiato, può far finire uno status «finché l'origine lo mantiene»: un'abilità (l'origine la perde),
# un portatore (l'origine non c'è più), un gruppo (non sono più insieme)
_TOCCANO = (PgAbilita, Character, Npc, CreaturaIstanza, Regno, Appartenenza)  # D332: il gruppo è un'organizzazione


def da_controllare(db: Session) -> None:
    """Segna che prima del commit vanno controllati gli status mantenuti (`controlla_mantenuti`)."""
    db.info[CHIAVE_CONTROLLO] = True


def scontro_attivo(db: Session) -> dict | None:
    """Lo stato dello scontro in corso (uno solo alla volta), o None."""
    s = db.scalar(select(Scontro).where(Scontro.active.is_(True)).order_by(Scontro.id.desc()))
    return (s.state or {}) if s is not None else None


def in_scontro(stato: dict | None, p: Portatore | None) -> dict | None:
    """Il combattente che il portatore è nello scontro `stato`; None se non ci è."""
    if not stato or p is None:
        return None
    k = chiave_di(p)
    return next((c for c in (stato.get("combattenti") or {}).values() if ST.portatore_di(c) == k), None)


def _abilita_di(db: Session, r: StatusIstanza) -> int | None:
    """La definizione dell'abilità da cui l'istanza nasce, per id (dall'istanza dell'abilità, se c'è ancora)."""
    ist = PA.istanza(db, r.origine_pg_abilita_id) if r.origine_pg_abilita_id is not None else None
    return ist.abilita_id if ist is not None else r.origine_voce_id


def raggiunto_da(db: Session, p: Portatore | None, abilita_id: int | None) -> bool:
    """**La portata (D192)**: l'abilità `abilita_id` raggiunge il portatore ovunque si trovi? Sì se possiede
    un'abilità passiva con il comportamento «portata» che la indica, per id, lei o una da cui deriva (D64: indicare
    «Invoca» comprende le sue specializzazioni). La porta il bersaglio, da qualunque fonte (D112). Una passiva con una
    condizione d'uso vale solo durante un'azione (D112): fuori da lì non dà portata."""
    from . import abilita as AB, catalogo, dati_comportamento as DC  # import locale: si leggono solo qui
    if abilita_id is None or not e_portatore(p):
        return False
    righe = PA._righe(db, p)
    flags = catalogo.flag_di(db, {r.abilita_id for r in righe})
    con = [a for a, f in flags.items() if catalogo.PORTATA in f
           and (AB.per_id(db, a) is not None and AB.per_id(db, a).vale_usando_id is None)]
    if not con:
        return False
    dati = DC.di(db, con)
    indicate = {e["abilita_id"] for a in con for e in (dati.get(a) or {}).get(catalogo.PORTATA) or []}
    return bool(indicate & set(AB.catena(db, abilita_id)))


def perche_finisce(db: Session, r: StatusIstanza, stato: dict | None) -> str | None:
    """**Perché uno status «finché l'origine lo mantiene» non è più mantenuto** (D124), oppure None se lo è ancora:
    l'origine non c'è più o è morta (un esemplare non vivo, un combattente inerme nello scontro in corso), ha perso
    l'abilità che lo mantiene, oppure non è più insieme al portatore (D126, `gruppi.insieme`)."""
    from . import gruppi  # import locale: gruppi usa questo modulo
    chi_porta = portatore_di(db, r)
    if isinstance(chi_porta, PT.Copia):  # insieme a una copia è chi è insieme a chi ce l'ha
        chi_porta = chi_porta.di_chi()
    if chi_porta is None:
        return None
    origine = origine_di(db, r)
    if origine is None:
        return "chi lo manteneva non c'è più"
    nome = nome_di(origine)
    if isinstance(origine, CreaturaIstanza) and not origine.viva:
        return f"{nome} è morto"
    cb = in_scontro(stato, origine)
    if cb is not None and not cb.get("vivo", True):
        return f"{nome} è inerme"
    if r.veicolo == "abilita" and e_portatore(origine) and r.origine_pg_abilita_id is None \
            and r.origine_voce_id is not None:
        voce = db.get(Voce, r.origine_voce_id)
        if voce is not None and voce.tipo == "abilita" and PA.conosce(db, origine, voce.id) is None:
            return f"{nome} non ha più «{voce.nome}»"
    if not gruppi.insieme(db, chi_porta, origine, stato) and not raggiunto_da(db, chi_porta, _abilita_di(db, r)):
        # D192: uno nello scontro e l'altro no non sono insieme; la portata del portatore tiene ciò che lo raggiunge
        return f"{nome} non è più insieme a {nome_di(chi_porta)}"
    return None


def controlla_mantenuti(db: Session) -> list[dict]:
    """**Toglie, con `rimuovi`, gli status «finché l'origine lo mantiene» che nessuno mantiene più** (D124): vale
    dentro e fuori dagli scontri. Ritorna [{id, nome, portatore, perche}] di quelli tolti; ogni fine va nel registro
    del server e, su un PG, nel registro del combattimento (se lo status è visibile al giocatore)."""
    righe = list(db.scalars(select(StatusIstanza).where(StatusIstanza.finche_origine.is_(True))
                            .order_by(StatusIstanza.id).execution_options(populate_existing=True)))
    if not righe:
        return []
    stato = scontro_attivo(db)
    out = []
    for r in righe:
        perche = perche_finisce(db, r, stato)
        if perche is None:
            continue
        p = portatore_di(db, r)
        nome = r.etichetta or db.get(Status, r.status_id).voce.nome
        out.append({"id": r.id, "nome": nome, "portatore": nome_di(p), "perche": perche})
        if isinstance(p, Character) and r.visibile_al_giocatore:
            combat = {"position": "Mischia", "turn": 1, "log": [], **(p.combat or {})}
            rules.add_log(combat, f"{nome} finisce: {perche}."[:200])
            p.combat = combat
        rimuovi(db, r)
    for x in out:
        log.info("D124: «%s» finisce su %s (istanza %s): %s.", x["nome"], x["portatore"], x["id"], x["perche"])
    return out


def _da_passiva(db: Session, abilita_id: int) -> bool:
    """L'abilità del catalogo con quell'id è un'abilità passiva (D190)?"""
    voce = db.get(Voce, abilita_id)
    return voce is not None and voce.tipo == "abilita" and voce.sottotipo == "passiva"


def smetti_di_mantenere(db: Session, origine: Portatore, abilita_id: int | None = None) -> list[dict]:
    """**L'origine smette volontariamente di mantenere** gli status che mantiene (D124), su di sé e sugli altri;
    `abilita_id` = solo quelli nati da quell'abilità (la definizione, per id). Con `rimuovi`. Ritorna
    [{id, nome, portatore}] di quelli tolti.
    **D190**: smettere vale per ciò che mantiene un'abilità attiva. Ciò che applica un'abilità passiva (un'aura) non si
    smette: si toglie negli altri casi di D124 o a mano dal Master. Indicare una passiva è un errore; senza indicare
    l'abilità, ciò che applicano le passive resta."""
    if abilita_id is not None and _da_passiva(db, abilita_id):
        raise IstanzaNonValida("Ciò che applica un'abilità passiva non si smette (D190): finisce se chi lo mantiene "
                               "muore, perde l'abilità o non è più insieme a chi lo porta, oppure lo toglie il Master.")
    out = []
    for r in _mantenute_da(db, origine):
        aid = _abilita_di(db, r)
        if abilita_id is not None and aid != abilita_id:
            continue
        if aid is not None and _da_passiva(db, aid):
            continue
        p = portatore_di(db, r)
        out.append({"id": r.id, "nome": r.etichetta or db.get(Status, r.status_id).voce.nome, "portatore": nome_di(p)})
        rimuovi(db, r)
    return out


# ---------------------------------------------------------------- D203: diventare immuni toglie lo status

CHIAVE_IMMUNI = "statisfy_immuni"  # i portatori le cui abilità sono cambiate; TUTTI = il catalogo è cambiato
TUTTI = "tutti"


def togli_per_immunita(db: Session, p: Portatore) -> list[dict]:
    """**Chi diventa immune a uno status se lo vede togliere, con i suoi derivati** (D203, D4, D41), con `rimuovi`. Vale
    qualunque sia la fonte dell'immunità (una passiva nuova, uno status che la concede, un oggetto indossato…): conta
    solo che adesso il portatore possiede un'abilità passiva con l'immunità, e che vale fuori da un'azione (una
    passiva con una condizione d'uso vale solo usando, D112, D213). La domanda è la stessa del motore
    (`engine.immune_allo_status`). Uno status posseduto come tratto non ha una riga e non si toglie: si perde con la
    sua fonte. Ritorna [{id, nome}] di quelli tolti."""
    abilita = abilita_immuni(db, p)
    if not abilita:
        return []
    tab = ST.per_scontro(db)
    stato, cb = {"catalogo_status": tab}, {"abilita": abilita}
    out = []
    for i in [r.id for r in _righe(db, p) if E.immune_allo_status(stato, cb, r.status_id)]:
        r = db.get(StatusIstanza, i)
        if r is None or r not in db or r in db.deleted:  # già tolto da ciò che è stato tolto prima (D81)
            continue
        nome = r.etichetta or db.get(Status, r.status_id).voce.nome
        out.append({"id": r.id, "nome": nome})
        if isinstance(p, Character) and r.visibile_al_giocatore:
            combat = {"position": "Mischia", "turn": 1, "log": [], **(p.combat or {})}
            rules.add_log(combat, f"{nome} finisce: {p.name} ora è immune."[:200])
            p.combat = combat
        rimuovi(db, r)
    for x in out:
        log.info("D203: «%s» tolto da %s (istanza %s): è diventato immune.", x["nome"], nome_di(p), x["id"])
    return out


def _immuni_da_controllare(db: Session) -> list:
    """I portatori da guardare per D203: quelli segnati da `_dopo_flush`; se è cambiato il catalogo, tutti quelli che
    hanno uno status addosso."""
    segnati = db.info.pop(CHIAVE_IMMUNI, None) or set()
    if TUTTI in segnati:
        segnati = set(db.scalars(select(StatusIstanza.portatore_id).distinct()))
    return [p for p in (PT.entita(db, pid) for pid in sorted(segnati)) if p is not None]


def _segna_immuni(session: Session) -> None:
    """**Il solo punto in cui si osserva che le abilità di un portatore sono cambiate** (D203): un'istanza di abilità
    nuova (imparata, concessa da una fonte, da uno status, da un oggetto indossato: `concessioni.allinea` e
    `pg_abilita.dai` finiscono tutte qui) segna il suo portatore; una definizione cambiata (il dato o il flag
    dell'immunità, la condizione d'uso) segna tutti."""
    from . import dati_comportamento as DC  # import locale: il dato dei comportamenti è suo
    from .models import Abilita
    segnati = session.info.setdefault(CHIAVE_IMMUNI, set())
    for o in session.new:
        if isinstance(o, PgAbilita):  # D346: anche l'esemplare di una creatura conosce abilità sue
            segnati.add(o.portatore_id)
    if DC.toccano([*session.new, *session.dirty, *session.deleted], E.IMMUNITA) \
            or any(isinstance(o, Abilita) for o in session.dirty):
        segnati.add(TUTTI)
    if not segnati:
        session.info.pop(CHIAVE_IMMUNI, None)


# ---------------------------------------------------------------- D527: le aure fuori dagli scontri

CHIAVE_AURE = "statisfy_aure"  # i portatori il cui gruppo riapplica le sue aure; TUTTI = ogni gruppo


def _segna_aure(session: Session) -> None:
    """**Il solo punto in cui si osserva che un'aura può ricominciare** (D527): un'abilità passiva nuova (imparata o
    concessa), una risorsa che risale da zero (chi era inerme si rialza), uno scontro che si chiude, chi entra
    in un gruppo. Chi perde l'aura o se ne va lo vede `controlla_mantenuti`."""
    segnati = session.info.setdefault(CHIAVE_AURE, set())
    for o in session.new:
        if isinstance(o, PgAbilita) and _da_passiva(session, o.abilita_id):
            segnati.add(o.portatore_id)
        elif isinstance(o, Appartenenza):
            segnati.add(o.portatore_id)
    for o in session.dirty:
        if isinstance(o, PgRisorsa):
            h = inspect(o).attrs.attuale.history
            if h.deleted and h.deleted[0] is not None and h.deleted[0] <= 0 and (o.attuale is None or o.attuale > 0):
                segnati.add(o.portatore_id)
        elif isinstance(o, Scontro) and inspect(o).attrs.active.history.has_changes() and not o.active:
            segnati.add(TUTTI)
    if not segnati:
        session.info.pop(CHIAVE_AURE, None)


def _riapplica_aure(db: Session) -> None:
    """Le aure dei gruppi segnati si riapplicano da sole (D527), con `gruppi.allinea`, che non somma ciò che c'è già.
    Un gruppo con un membro nello scontro aperto no: lì le applica il motore."""
    segnati = db.info.pop(CHIAVE_AURE, None)
    if not segnati:
        return
    from . import gruppi  # import locale: gruppi usa questo modulo
    if TUTTI in segnati:
        scelti = gruppi.tutti(db)
    else:
        portatori = [p for p in (PT.entita(db, pid) for pid in sorted(segnati)) if p is not None]
        scelti = list({g.voce_id: g for p in portatori for g in gruppi.gruppi_del_corpo(db, p)[:1 if not isinstance(p, Npc) else None]}.values())
    stato = scontro_attivo(db)
    for g in scelti:
        if stato is None or not any(in_scontro(stato, p) for p in gruppi.membri(db, g)):
            gruppi.allinea(db, g)
    db.info.pop(CHIAVE_AURE, None)  # ciò che le aure stesse hanno dato non le fa ripartire


@event.listens_for(Session, "after_flush")
def _dopo_flush(session: Session, _ctx) -> None:
    """Un'abilità, un portatore o un gruppo tolti, un membro aggiunto: prima del commit si controlla chi mantiene che
    cosa (D124, D126). Un'abilità nuova o una definizione cambiata: prima del commit si controlla chi è diventato
    immune a uno status che ha addosso (D203)."""
    if any(isinstance(o, _TOCCANO) for o in session.deleted) or any(isinstance(o, Appartenenza) for o in session.new):
        session.info[CHIAVE_CONTROLLO] = True
    _segna_immuni(session)
    _segna_aure(session)


@event.listens_for(Session, "before_commit")
def _prima_del_commit(session: Session) -> None:
    """Prima di ogni commit segnato (`da_controllare`, `_dopo_flush`): `controlla_mantenuti` e, per chi ha abilità
    nuove, `togli_per_immunita` (D203), finché togliere uno status non fa finire altro (uno status che concedeva
    un'abilità, D81). Al più cinque giri."""
    if session.new or session.dirty or session.deleted:
        session.flush()  # ciò che non è ancora scritto passa da `_dopo_flush` prima di decidere
    for _ in range(5):
        if not any(session.info.get(k) for k in (CHIAVE_CONTROLLO, CHIAVE_IMMUNI, CHIAVE_AURE)):
            return
        session.flush()
        if session.info.pop(CHIAVE_CONTROLLO, None):
            controlla_mantenuti(session)
        for p in _immuni_da_controllare(session):
            togli_per_immunita(session, p)
        _riapplica_aure(session)
        session.flush()


# ---------------------------------------------------------------- «Annulla» e le copie degli oggetti (D228, D715)

_DELLA_RIGA = [c.key for c in StatusIstanza.__table__.columns if c.key not in ("id", "portatore_id")]


def fotografa(db: Session, p: "Portatore | PT.Copia") -> list[dict]:
    """Le istanze che porta, com'è ogni colonna adesso: per rimetterle con `ripristina`."""
    return [{"id": r.id, **{k: getattr(r, k) for k in _DELLA_RIGA},
             "aggiunte": [{"status_id": a.status_id, "valore": a.valore} for a in r.aggiunte]} for r in _righe(db, p)]


def ripristina(db: Session, p: PT.Copia, foto: list[dict]) -> None:
    """Gli status di una copia tornano come nella foto. Le concessioni le riallinea chi chiama (`oggetti.ripristina`)."""
    voluti = {x["id"]: x for x in foto}
    ci_sono = {r.id: r for r in _righe(db, p)}
    for i, r in ci_sono.items():
        if i not in voluti:
            db.delete(r)
    for i, x in voluti.items():
        campi = {k: x[k] for k in _DELLA_RIGA}
        r = ci_sono.get(i)
        if r is None:
            r = StatusIstanza(portatore_id=attori.di_una_copia(db, p.ist))
            if db.get(StatusIstanza, i) is None:
                r.id = i
            db.add(r)
        for k, v in campi.items():
            if getattr(r, k) != v:
                setattr(r, k, v)
        if [(a.status_id, a.valore) for a in r.aggiunte] != [(a["status_id"], a["valore"]) for a in x["aggiunte"]]:
            r.aggiunte[:] = [StatusIstanzaAggiunta(**a) for a in x["aggiunte"]]
    db.flush()
