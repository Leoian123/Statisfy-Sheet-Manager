"""Le abilità che un personaggio conosce (passo 7b della migrazione a entità, docs/migrazione/SCHEMA.md §4.3 e §4.4;
D1, D2, D10, D11, D20, D32, D59).

È il solo modulo che legge e scrive `pg_abilita` e `particolarita`.

- **L'istanza** (`pg_abilita`) dice «questo personaggio conosce quella definizione del catalogo» e porta solo i dati
  suoi: grado, percentuale, cicli chiusi, usi. Indica la definizione per id e non ne copia né il nome né la meccanica
  (D1). Il portatore è un PG o un PNG.
- **Più istanze della stessa abilità (D62).** Chiuso un ciclo l'istanza resta al grado X, padroneggiata per sempre:
  il grado di un'istanza non scende mai per effetto di un ciclo. Per aprire un ciclo nuovo il personaggio torna ai
  fondamentali (`riapprendi`): nasce un'altra istanza della stessa definizione, al grado I, accanto a quella di prima
  (stessa madre, se è un ramo). Ogni istanza ha il suo storico, il suo ramo e la sua specializzazione.
- **Un solo nodo padroneggiato (D100).** Per la stessa abilità il personaggio ha al massimo **un nodo padroneggiato**
  e le istanze ancora in apprendimento. Quando un'istanza sua arriva a X e il nodo c'è già, **si fonde** con lui
  (`riallinea`, chiamata da ogni funzione che scrive un grado): la sua riga resta, con `fuso_in_id` che indica il
  nodo, ed è un **percorso** del nodo. Così lo storico d'uso continua a indicare qualcosa di vero, la
  specializzazione resta sulla riga del ciclo da cui è nata, e ogni ramo ricorda il percorso da cui è nato
  (`parent_id`). **Il grado del nodo è la somma dei gradi dei suoi percorsi** (X + X = XX); le sue specializzazioni
  sono quelle di tutti i percorsi; i suoi rami sono quelli nati da qualunque percorso. La scheda mostra il nodo come una voce sola (`di`): i percorsi
  fusi non sono voci a sé. **Il grado dell'abilità** (`grado_abilita`) è il grado del nodo padroneggiato; se non
  c'è, quello dell'istanza più alta (sostituisce «la somma delle istanze a X» di D62: il numero è lo stesso, ora
  sta su un nodo). Un livello concesso (D81) non si fonde mai: è della fonte.
  Dove un progresso andrebbe su un nodo padroneggiato (un insight, un avanzamento oltre X: D92, D93) lo riceve
  l'istanza in apprendimento: la trova, o la fa nascere, `istanza_in_apprendimento`, il solo punto che lo decide.
- **L'albero** (D2): l'istanza di un ramo («Spada: Iaido») sta sotto quella della skill da cui la sua definizione
  deriva (`abilita.deriva_da_id`, D20). Vale sempre: `parent_id` è vuoto se e solo se la definizione non deriva da
  nulla, e la definizione di un ramo deriva dalla definizione della sua madre. Lo garantisce `dai`, che il padre lo
  trova da sé; il catalogo non lascia cambiare la derivazione di una skill che qualcuno conosce.
- **Le particolarità** (`particolarita`, D32) appartengono all'istanza. La `variante` cambia come il personaggio usa
  la sua versione dell'abilità: la sua meccanica **aggiunge e basta** (effetti, interazioni, rider ed etichette in
  più); ogni altro campo riscriverebbe la base ed è rifiutato (`aggiunta_valida`).
- **La specializzazione è una fonte (D112).** Nasce alla chiusura di un ciclo e **non contiene né effetti né
  modificatori**: indica un'abilità del catalogo, passiva o attiva (`particolarita.abilita_id`), e la concede al
  personaggio (`specializza`). Il personaggio ne ha l'istanza (`pg_abilita.particolarita_id`: esiste perché quella
  specializzazione gliela concede), che arriva alla scheda, al calcolo e al motore come ogni altra abilità sua.
  **Quando l'abilità agisce lo dice la sua condizione** (`abilita.vale_usando_id` e gli inneschi dei suoi effetti),
  non la specializzazione. Togliere la specializzazione toglie quell'istanza.
  **Due fonti, la stessa abilità**: vale la regola delle concessioni vincolate (app/concessioni.py, `allinea`). Di
  un'abilità passiva o attiva il personaggio ha **una sola istanza**, mai due (una passiva contata due volte darebbe
  due volte il suo bonus): se la ha già (di suo, da una concessione, da un'altra specializzazione) la
  specializzazione nasce lo stesso, chiude il ciclo e non crea una seconda istanza. Quando la fonte che teneva
  l'istanza se ne va, l'istanza passa a un'altra fonte che la concede ancora (`allinea_specializzazioni`,
  `concessioni.allinea`); sparisce solo quando non la concede più nessuno.
- **Livello concesso e progresso personale (D81).** Un'istanza con `concessione_id` è il **livello concesso** da una
  fonte in modo vincolato: il suo grado è quello della concessione, non raccoglie usi e il Master non lo alza. Il
  progresso del personaggio sta su un'**istanza personale** (senza `concessione_id`), che nasce allo 0% al primo uso
  dell'abilità concessa (`personale_di`, segnata `provvisoria`) e raccoglie lo storico. Finché la concessione vale
  l'abilità si usa al livello concesso, o al grado delle istanze personali se è più alto (`_grado_gruppo`). Quando
  l'accesso finisce (`togli_concessa`, `chiudi_provvisorie`: le chiama solo app/concessioni.py) nulla di personale
  si cancella, tranne l'istanza provvisoria ancora al grado I e allo 0% (D89: un contenitore vuoto), che se ne va
  con il suo storico; con un qualsiasi progresso dato dal Master resta.
  **Solo le abilità che maturano progresso** (`matura_progresso`: incantesimi, miracoli e skill, quelle con i cicli)
  hanno un'istanza personale accanto al livello concesso. Un'attiva o una passiva non ha né percentuale né cicli:
  di lei il personaggio ha una sola istanza, concessa oppure sua, mai due (una passiva contata due volte darebbe
  due volte il suo bonus), e l'uso resta sull'istanza che ha.
- **Il progresso si matura al grado a cui si agisce (D88, D89).** L'istanza personale è l'unico dato di progresso.
  Il Master **dà dei punti** (`avanza`), e i punti si scrivono sull'istanza moltiplicati per il cambio fra il grado a
  cui il personaggio agisce e il suo grado reale, ricalcolato a ogni grado raggiunto (app/progresso.py, la funzione
  unica; il rapporto fra i gradi è un dato: app/regole.py). Agisce sopra il suo grado in un **prestito** (il livello
  concesso è più alto del suo) e sotto in un **blocco** (uno status applicato dal Master che imposta il grado
  usabile: app/status_istanze.py, `blocca`). Fuori da prestito e blocco il cambio vale 1. Un blocco può anche
  rallentare o fermare il progresso dei rami che discendono dall'abilità (`blocco_rami`). Finché vale un prestito o
  un blocco la scheda mostra il grado a cui si agisce e non la barra personale (`barra_nascosta`), che torna
  visibile com'è quando finiscono: nessuna conversione finale. **Una concessione non abbassa mai un'abilità**
  (`_grado_gruppo`: vale il più alto fra il suo e quello concesso); la abbassa solo un blocco (`_agito`).
  Ricevere un'abilità che si ha già a un grado non inferiore è un **insight**: 100 punti maturati al grado ricevuto,
  con la stessa funzione (`insight_su`; chi lo decide e lo registra è app/insight.py).
- **Specializzazioni e varianti nascono solo sull'istanza personale (D89)**: sul livello concesso sono rifiutate, e
  un livello concesso non chiude cicli né apre rami.
- **L'abilità effettiva si calcola in lettura** (`di`): la meccanica della definizione più le aggiunte delle varianti.
  Non si salva mai. Le specializzazioni stanno accanto, ognuna con l'abilità che concede.

Invarianti verificati qui, ciascuno con un test (tests/test_passo7b.py):
- una skill non ha varianti (D1);
- una specializzazione nasce solo alla chiusura di un ciclo: grado ≥ X della definizione, X = 10 se non indicato
  (D2, D11). Nascendo chiude il ciclo: i cicli chiusi crescono di uno e **l'istanza resta al grado X** (D62). Un'istanza
  chiude un ciclo solo: la specializzazione successiva nasce su un'istanza nuova;
- la variante di un miracolo la concede solo un Master (D1: è il dio a donarla).

**Le letture del grado (D10, D62, D100, SCHEMA §4.7b)** sono funzioni separate, senza scorciatoie:
`grado_nodo(istanza)` (il grado di quella sola riga), `grado_abilita(istanza)` (il grado dell'abilità: quello del
nodo padroneggiato, cioè la somma dei suoi percorsi, altrimenti l'istanza più alta: D100), `grado_complessivo(radice)`
(l'abilità di base più ogni abilità che ne discende, ognuna una volta sola: D99), `padroneggiato(istanza)`. Nessuna
concede o vieta qualcosa da sola: le usano le regole solo dove D10 lo dice (la padronanza per combinare nodi).

Chi chiama: le rotte del Master (routers/pg_abilita.py), la Forgia quando assegna a un PG, e dal passo 7d gli
esecutori delle richieste `evoluzione`, `variante`, `specializzazione` e `miracolo` (stesse funzioni, con `ticket_id`).
Chi chiama: le rotte del Master (routers/pg_abilita.py), la Forgia quando assegna a un PG, e gli esecutori delle
richieste `evoluzione`, `variante`, `specializzazione` e `miracolo` (app/richieste_abilita.py: stesse funzioni, con
`ticket_id`). Qui si calcola anche la potenza di un miracolo per chi lo conosce (`potenza_di`, D16 e D27).
L'uso delle abilità (paradigma, storico, overcast) è in app/uso.py.
"""
from __future__ import annotations

import copy
import math
from datetime import datetime, timezone
from typing import Any, Callable, Iterable, Mapping

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .portatore import e_portatore, Portatore
from . import portatore as PT
from . import abilita as AB
from . import calcolo, catalogo, memo
from . import mech as MECH
from . import progresso as PR
from . import regole
from . import modificatori as MOD
from . import rules, statistiche, status
from .models import _TIPI_PARTICOLARITA, Abilita, Particolarita, PgAbilita, Ticket, User

TIPI_PARTICOLARITA = _TIPI_PARTICOLARITA
# Ciò che una particolarità può aggiungere alla meccanica di base. Tutti gli altri campi di `Mech` (tipo, costi,
# ricarica, usi, momento, azione, durata, tiro per colpire, rischio, fusione) sono della base e non si toccano.
CAMPI_AGGIUNTA = ("effetti", "interazioni", "rider", "etichette")
_CAMPI_BASE = {"tipo": "il tipo", "costi": "i costi", "cooldown": "la ricarica", "usi": "gli usi",
               "timing": "il momento d'uso", "azione": "il tipo di azione", "durata": "la durata",
               "tiro_colpire": "il tiro per colpire", "rischio": "il rischio", "fusione": "la fusione"}
CON_VARIANTI = ("incantesimo", "miracolo")           # D1: una skill non ne ha
CON_SPECIALIZZAZIONI = ("incantesimo", "miracolo", "skill")  # D2: i tre tipi che salgono di grado a cicli
CICLI_MAX = 999
MAX_CONTESTO = 2000
_STESSO = object()  # «non cambiare questo campo»
FONTE_NASCOSTA = "un effetto nascosto"  # D53: ciò che il giocatore legge al posto del nome di uno status nascosto
PUNTI_MAX = 10000.0  # il più grande avanzamento che il Master dà in una volta (cento gradi interi)
_PASSAGGI_MAX = 200  # quante istanze un solo avanzamento può attraversare oltre X (D93, D101): con PUNTI_MAX poco più di dieci


class IstanzaNonValida(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- portatori e letture di base

def chiave_di(p: Portatore) -> dict:
    """{"pg_id": 3}, {"npc_id": 7} oppure {"creatura_id": 5}: il portatore come colonna e id."""
    return PT.campi(p)


def _righe(db: Session, p: Portatore) -> list[PgAbilita]:
    """Le istanze di abilità del portatore, per id: lette una volta per sessione finché nessuno scrive (app/memo.py,
    scelta 4453). Gli oggetti sono quelli della sessione, l'elenco è una copia."""
    if p.id is None:
        return []
    return list(memo.di_sessione(db, ("pg_abilita.righe", type(p).__name__, p.id), lambda: list(db.scalars(
        select(PgAbilita).where(PgAbilita.portatore_id == p.portatore_id).order_by(PgAbilita.id))), copia=False))


def istanza(db: Session, istanza_id: int) -> PgAbilita | None:
    return db.get(PgAbilita, istanza_id)


def portatore_di(db: Session, r: PgAbilita) -> Portatore | None:
    return PT.entita(db, r.portatore_id)


def istanze_di(db: Session, p: Portatore, abilita_id: int) -> list[PgAbilita]:
    """Tutte le istanze con cui il portatore conosce quella definizione, dalla più vecchia (D62: possono essere più
    d'una)."""
    return list(db.scalars(select(PgAbilita).where(PgAbilita.portatore_id == p.portatore_id,
                                                   PgAbilita.abilita_id == abilita_id).order_by(PgAbilita.id)))


def conosce(db: Session, p: Portatore, abilita_id: int) -> PgAbilita | None:
    """Il portatore conosce quella definizione? La sua istanza più vecchia; None se non la conosce. Chi deve agire su
    un'istanza precisa la indica per id: questa serve a sapere **se** la conosce."""
    return next(iter(istanze_di(db, p, abilita_id)), None)


def ha_flag(db: Session, p: Portatore, flag: str) -> bool:
    """Il portatore **possiede un'abilità che porta quel flag** (D83)? È la sola domanda che il programma fa su un
    flag di comportamento di un'abilità: conta ogni istanza che ha adesso, sua o concessa, da qualunque fonte. Non
    chiede mai da dove viene: se l'abilità era vincolata a una fonte che non ha più, l'istanza non c'è più
    (`concessioni.allinea`), e la risposta cambia da sé."""
    if p.id is None:
        return False
    flags = catalogo.flag_di(db, {r.abilita_id for r in _righe(db, p)})
    return any(flag in f for f in flags.values())


# ---------------------------------------------------------------- il nodo padroneggiato e i suoi percorsi (D100)

def nodo_di(db: Session, r: PgAbilita) -> PgAbilita:
    """**Il nodo a cui la riga appartiene** (D100): lei stessa, oppure il nodo padroneggiato con cui si è fusa. Chi
    riceve l'id di un'istanza (un'azione, una richiesta, una schermata rimasta indietro) passa di qui per sapere quale
    voce dell'albero è."""
    if r.fuso_in_id is None:
        return r
    return db.get(PgAbilita, r.fuso_in_id) or r


def percorsi(db: Session, r: PgAbilita) -> list[PgAbilita]:
    """**I percorsi del nodo** di `r` (D100): il nodo per primo, poi le istanze che si sono fuse con lui, dalla più
    vecchia. Per un'istanza in apprendimento è lei sola. Ogni percorso tiene il suo storico, la sua specializzazione e i rami
    nati da lui."""
    n = nodo_di(db, r)
    if not memo.in_sospeso(db):
        return [n, *_indice(db, n.portatore_id, "fuso_in_id").get(n.id, ())]
    return [n, *db.scalars(select(PgAbilita).where(PgAbilita.fuso_in_id == n.id).order_by(PgAbilita.id))]


def voci(db: Session, p: Portatore, abilita_id: int) -> list[PgAbilita]:
    """Le **voci** con cui il portatore ha quell'abilità, dalla più vecchia: il nodo padroneggiato, le istanze in
    apprendimento e l'eventuale livello concesso. I percorsi fusi in un nodo non sono voci a sé (D100)."""
    return [r for r in istanze_di(db, p, abilita_id) if r.fuso_in_id is None]


def nodo_padroneggiato(db: Session, p: Portatore, abilita_id: int) -> PgAbilita | None:
    """**Il nodo padroneggiato** di quell'abilità (D100): l'istanza **del personaggio** al grado X con cui le altre a
    X si sono fuse. Ce n'è al massimo uno (`riallinea`); None se non ha ancora padroneggiato l'abilità di suo."""
    a = AB.per_id(db, abilita_id)
    if a is None:
        return None
    x = x_di(a)
    return next((r for r in personali(db, p, abilita_id) if r.fuso_in_id is None and r.grado >= x), None)


def istanza_in_apprendimento(db: Session, p: Portatore, abilita_id: int, crea: bool = True) -> PgAbilita | None:
    """**L'istanza che riceve il progresso quando l'abilità è già padroneggiata** (D92, D93, D100): un insight o un
    avanzamento oltre X non vanno sul nodo, che resta a X. È il solo punto che lo decide (lo chiamano app/insight.py
    e `avanza`):
    - l'istanza **del personaggio** di quell'abilità sotto X; se ne ha più d'una la più alta (grado, poi
      percentuale; a parità la più recente);
    - se non ne ha e c'è `crea`: nasce adesso al grado I e allo 0%, accanto al nodo padroneggiato (`riapprendi`,
      D62: non ha una destinazione decisa, è il percorso a fare la skill). Se il personaggio non ha nessuna istanza
      sua (la ha solo per una concessione) nasce la sua istanza personale (D81, provvisoria);
    - senza `crea` e senza un'istanza sotto X: None.
    Un'abilità che non matura progresso (attiva, passiva) non ne ha: None."""
    a = AB.per_id(db, abilita_id)
    if a is None or not matura_progresso(a):
        return None
    x = x_di(a)
    aperte = [r for r in personali(db, p, a.voce_id) if r.grado < x]
    if aperte:
        return max(aperte, key=lambda r: (int(r.grado), float(r.pct), r.id))
    if not crea:
        return None
    nodo = nodo_padroneggiato(db, p, a.voce_id)
    return riapprendi(db, nodo) if nodo is not None else _nuova_personale(db, p, a.voce_id)


def riallinea(db: Session, p: Portatore, abilita_id: int, *, appena: PgAbilita | None = None) -> PgAbilita | None:
    """**Tiene vero «al massimo un nodo padroneggiato per abilità»** (D100). Va chiamata dopo ogni scrittura del
    grado di un'istanza del personaggio (lo fanno le funzioni di questo modulo: `dai`, `imposta`, `avanza`,
    `insight_su`, `sale_a`, `ricevi_separata`, `oltre_x`, `riporta`, `lega_concessione`, `rimuovi`); chi un giorno scrivesse un grado da
    un'altra parte deve chiamarla. È idempotente:
    - fra le istanze **del personaggio** a X, il nodo è quello che lo è già (le altre lo indicano, oppure era a X
      prima di `appena`, l'istanza il cui grado è appena stato scritto), altrimenti la più vecchia; ogni altra a X
      **si fonde** con lui (`fuso_in_id`). Così il nodo non cambia quando un'istanza lo raggiunge;
    - un'istanza scesa sotto X (una correzione del Master, un insight annullato) torna in apprendimento; se era il
      nodo, il nodo diventa il più vecchio dei percorsi rimasti a X.
    Nulla si sposta: storico, particolarità e rami restano sulla riga del loro percorso. Il livello concesso non
    entra. Ritorna il nodo padroneggiato, o None se nessuna istanza sua è a X."""
    a = AB.per_id(db, abilita_id)
    if a is None or p is None or not matura_progresso(a):
        return None
    x = x_di(a)
    mie = personali(db, p, a.voce_id)
    a_x = [r for r in mie if r.grado >= x]
    indicati = {r.fuso_in_id for r in mie if r.fuso_in_id is not None}
    nodo = (next((r for r in a_x if r.id in indicati), None)
            or next((r for r in a_x if r.fuso_in_id is None and (appena is None or r.id != appena.id)), None)
            or next(iter(a_x), None))
    cambiato = False
    if nodo is not None and nodo.fuso_in_id is not None:
        nodo.fuso_in_id = None
        cambiato = True
        db.flush()
    for r in mie:
        voluto = nodo.id if nodo is not None and r is not nodo and r.grado >= x else None
        if r.fuso_in_id != voluto:
            r.fuso_in_id = voluto
            cambiato = True
    if cambiato:
        db.flush()
    return nodo


def _riallinea_di(db: Session, r: PgAbilita, *, sotto: bool = True) -> None:
    """Dopo una scrittura del grado di `r`: la riallinea al nodo padroneggiato (D100) e dice a chi si è registrato
    se l'istanza è al grado X (D139) o sotto (D154). `sotto=False` solo per una scrittura di passaggio, che sarà
    subito riscritta (`riporta(..., tolto=False)`): lo stato di mezzo non chiude nulla."""
    riallinea(db, portatore_di(db, r), r.abilita_id, appena=r)
    _arrivata(db, r)
    if sotto:
        _sotto_x(db, r)


# D139: chi deve sapere che un'istanza del personaggio è al grado X dopo una scrittura del suo grado. Lo registra
# app/richieste_abilita.py (apre la richiesta di specializzazione): questo modulo non conosce le richieste.
_AL_GRADO_X: list[Callable[[Session, PgAbilita], Any]] = []


def quando_arriva_a_x(fn: Callable[[Session, PgAbilita], Any]) -> Callable[[Session, PgAbilita], Any]:
    """Registra `fn(db, istanza)`, chiamata dopo ogni scrittura del grado di un'istanza del personaggio che la lascia
    al grado X, **qualunque sia la via** (D139): il Master (`dai`, `imposta`, `avanza`), un insight (`insight_su`),
    una salita (`sale_a`), il progresso oltre X (`oltre_x`), un'istanza tenuta separata (`ricevi_separata`), un livello
    concesso che diventa del personaggio (`lega_concessione`). Un livello concesso non chiude cicli (D89): per lui non
    si chiama. `fn` deve essere idempotente: lo stesso stato può arrivarle più volte."""
    _AL_GRADO_X.append(fn)
    return fn


def _arrivata(db: Session, r: PgAbilita) -> None:
    if r.concessione_id is not None or r.particolarita_id is not None or not _AL_GRADO_X:
        return
    a = AB.per_id(db, r.abilita_id)
    if a is None or a.sottotipo not in CON_SPECIALIZZAZIONI or int(r.grado) < x_di(a):
        return
    for fn in list(_AL_GRADO_X):
        fn(db, r)


# D150, D154: chi deve sapere che un'istanza del personaggio è sotto il grado X dopo una scrittura del suo grado. Lo
# registra app/richieste_abilita.py (chiude la richiesta di specializzazione in attesa per lei).
_SOTTO_X: list[Callable[[Session, PgAbilita], Any]] = []


def quando_torna_sotto_x(fn: Callable[[Session, PgAbilita], Any]) -> Callable[[Session, PgAbilita], Any]:
    """Registra `fn(db, istanza)`, chiamata dopo ogni scrittura del grado di un'istanza del personaggio che la lascia
    sotto il grado X, **qualunque sia la via** (D154, che estende D150): un insight tolto o cambiato (app/insight.py),
    il Master che abbassa il grado a mano (`imposta`), ogni altra scrittura che passa da `_riallinea_di`. Si chiama
    anche quando l'istanza era già sotto X: `fn` deve essere idempotente e non fare nulla se non ha nulla da chiudere."""
    _SOTTO_X.append(fn)
    return fn


def _sotto_x(db: Session, r: PgAbilita) -> None:
    if r.concessione_id is not None or r.particolarita_id is not None or not _SOTTO_X:
        return
    a = AB.per_id(db, r.abilita_id)
    if a is None or a.sottotipo not in CON_SPECIALIZZAZIONI or int(r.grado) >= x_di(a):
        return
    for fn in list(_SOTTO_X):
        fn(db, r)


def insight_tolto(db: Session, r: PgAbilita) -> None:
    """Un insight su `r` è stato cambiato (solo app/insight.py, alla fine della riscrittura): se `r` è ora sotto X lo
    dice a chi si è registrato con `quando_torna_sotto_x` (D150, D154)."""
    _sotto_x(db, r)


def gruppo(db: Session, r: PgAbilita) -> list[PgAbilita]:
    """Le istanze della stessa abilità dello stesso portatore, `r` compresa, dalla più vecchia (D62). Un'istanza
    vincolata a una fonte (D80: il livello concesso) e quelle del personaggio stanno insieme (D81): come contano per
    il grado lo dice `_grado_gruppo`."""
    if not memo.in_sospeso(db):
        return list(_indice(db, r.portatore_id, "abilita_id").get(r.abilita_id, ()))
    return list(db.scalars(select(PgAbilita).where(PgAbilita.portatore_id == r.portatore_id,
                                                   PgAbilita.abilita_id == r.abilita_id).order_by(PgAbilita.id)))


def _indice(db: Session, portatore_id: int, campo: str) -> dict[int | None, list[PgAbilita]]:
    """Le istanze del portatore raggruppate per una loro colonna (`abilita_id`, `parent_id`, `fuso_in_id`), ogni gruppo
    per id: lette una volta per sessione finché nessuno scrive (app/memo.py). Da non modificare, e da
    non chiedere con modifiche in sospeso (lì ogni chiamata rileggerebbe tutte le righe del portatore)."""
    def calcola() -> dict[int | None, list[PgAbilita]]:
        out: dict[int | None, list[PgAbilita]] = {}
        for r in db.scalars(select(PgAbilita).where(PgAbilita.portatore_id == portatore_id).order_by(PgAbilita.id)):
            out.setdefault(getattr(r, campo), []).append(r)
        return out
    return memo.di_sessione(db, ("pg_abilita.indice", portatore_id, campo), calcola, copia=False)


def di_tratto(db: Session, p: Portatore) -> list[PgAbilita]:
    """Le istanze che il portatore ha **perché una fonte gliele concede come tratto** (`concessione_id`, passo 9).
    Le chiede app/concessioni.py, il solo che decide quando nascono e quando spariscono."""
    return [r for r in _righe(db, p) if r.concessione_id is not None]


def personali(db: Session, p: Portatore, abilita_id: int) -> list[PgAbilita]:
    """Le istanze **del personaggio** di quella abilità (senza `concessione_id` e senza `particolarita_id`: nessuna
    fonte le tiene in vita), dalla più vecchia: il suo progresso (D81), comprese quelle provvisorie."""
    return [r for r in istanze_di(db, p, abilita_id) if r.concessione_id is None and r.particolarita_id is None]


def da_specializzazione(db: Session, p: Portatore, abilita_id: int) -> PgAbilita | None:
    """L'istanza con cui il portatore ha quell'abilità **perché una sua specializzazione gliela concede** (D112);
    None se non ne ha una così."""
    return next((r for r in istanze_di(db, p, abilita_id) if r.particolarita_id is not None), None)


def concessa(db: Session, p: Portatore, abilita_id: int) -> PgAbilita | None:
    """L'istanza con cui il portatore ha quell'abilità **per una concessione vincolata** (il livello concesso, D81);
    None se nessuna fonte gliela concede adesso. Ce n'è al massimo una per abilità (`concessioni.allinea`)."""
    return next((r for r in istanze_di(db, p, abilita_id) if r.concessione_id is not None), None)


def posto(db: Session, r: PgAbilita) -> tuple[int, int]:
    """(quante voci, quale è questa da 1) fra quelle che si contano insieme a `r` (D62, D100): il nodo padroneggiato
    e le istanze in apprendimento della stessa abilità. Il livello concesso (D81) non è un'istanza del ciclo del
    personaggio: sta a sé, (1, 1)."""
    if r.concessione_id is not None:
        return 1, 1
    # D100: i percorsi fusi in un nodo non sono voci a sé; un percorso sta al posto del suo nodo
    mie = [g.id for g in gruppo(db, r) if g.concessione_id is None and g.fuso_in_id is None]
    return len(mie), mie.index(nodo_di(db, r).id) + 1


def matura_progresso(a: Abilita) -> bool:
    """Su quell'abilità un personaggio matura un progresso suo (D81)? Solo i tipi che salgono di grado a cicli:
    incantesimi, miracoli e skill. È l'unico punto che lo decide."""
    return a.sottotipo in CON_SPECIALIZZAZIONI


def senza_progresso(r: PgAbilita) -> bool:
    """L'istanza non contiene nulla (D89, che corregge la soglia dell'1% di D81): è al grado I, allo 0% e senza cicli
    chiusi. Un qualsiasi progresso dato dal Master, anche sotto l'1%, è progresso. È l'unico punto che lo decide."""
    return int(r.grado) <= 1 and float(r.pct) <= 0 and int(r.cicli_chiusi) == 0


def lega_concessione(db: Session, r: PgAbilita, concessione_id: int | None) -> None:
    """Un'istanza vincolata passa a un'altra concessione che vale per il portatore (due titoli concedono la stessa
    abilità e ne perde uno); con `None` diventa del personaggio (la concessione non è più vincolata: D80).
    Solo app/concessioni.py."""
    r.concessione_id = concessione_id
    db.flush()
    if concessione_id is None:  # ora è del personaggio: se è a X entra nel suo nodo padroneggiato (D100)
        _riallinea_di(db, r)


def quanti_conoscono(db: Session, abilita_id: int) -> int:
    """Quanti personaggi conoscono quella definizione (lo chiede il catalogo prima di spostare un ramo)."""
    return db.scalar(select(func.count()).select_from(PgAbilita).where(PgAbilita.abilita_id == abilita_id)) or 0


def particolarita(db: Session, particolarita_id: int) -> Particolarita | None:
    return db.get(Particolarita, particolarita_id)


def istanza_di(db: Session, part: Particolarita) -> PgAbilita:
    return db.get(PgAbilita, part.istanza_id)


def x_di(a: Abilita) -> int:
    """Il grado X che chiude un ciclo di quell'abilità: quello della definizione, 10 se non ne indica uno (D11)."""
    return a.voce.x_ciclo or AB.x_predefinito()


def definizione(db: Session, abilita_id) -> Abilita | None:
    """La definizione del catalogo con quell'id; None se non è un'abilità."""
    return AB.per_id(db, abilita_id)


def _definizione(db: Session, abilita_id) -> Abilita:
    a = AB.per_id(db, abilita_id) if isinstance(abilita_id, int) and not isinstance(abilita_id, bool) else None
    if a is None:
        raise IstanzaNonValida("Non è un'abilità del catalogo.")
    return a


def _figli(db: Session, r: PgAbilita) -> list[PgAbilita]:
    return list(db.scalars(select(PgAbilita).where(PgAbilita.parent_id == r.id).order_by(PgAbilita.id)))


def _particolarita_di(db: Session, ids: Iterable[int]) -> list[Particolarita]:
    ids = list(ids)
    if not ids:
        return []
    return list(db.scalars(select(Particolarita).where(Particolarita.istanza_id.in_(ids)).order_by(Particolarita.id)))


# ---------------------------------------------------------------- meccanica: base più aggiunte

def _unisci(base: Mapping | None, aggiunte: Iterable[Mapping], tipo_abilita: str) -> dict | None:
    """La meccanica di base con in coda ciò che le aggiunte portano. La base non cambia: i suoi campi restano i suoi e
    i suoi elenchi restano all'inizio, nell'ordine in cui sono. None = nessuna meccanica (né base né aggiunte)."""
    aggiunte = [a for a in aggiunte if a]
    if base is None and not aggiunte:
        return None
    out = copy.deepcopy(dict(base)) if base is not None else {"v": 1, "tipo": AB.tipo_mech(tipo_abilita)}
    for a in aggiunte:
        for campo in CAMPI_AGGIUNTA:
            out[campo] = [*(out.get(campo) or []), *copy.deepcopy(list(a.get(campo) or []))]
    return out


def effettiva(base: Mapping | None, varianti: Iterable[Mapping], tipo_abilita: str) -> dict | None:
    """**L'abilità effettiva** (D1): la meccanica della definizione più le aggiunte delle varianti dell'istanza, nella
    forma completa di `Mech`. Si calcola ogni volta, non si salva. Se l'insieme non è più una meccanica valida (la
    base è cambiata nel catalogo e ora, con le aggiunte, supera un limite) torna l'unione così com'è."""
    unita = _unisci(base, varianti, tipo_abilita)
    if unita is None:
        return None
    m, _ = MECH.parse(unita)
    return MECH.dump(m) if m is not None else unita


def _passiva(aggiunta: Mapping) -> dict:
    """Ciò che una variante aggiunge come meccanica a sé, per descriverlo: una passiva con quei soli elenchi."""
    return {"v": 1, "tipo": "passiva", **{c: copy.deepcopy(list(aggiunta.get(c) or [])) for c in CAMPI_AGGIUNTA}}


VUOTA = {"v": 1, **{c: [] for c in CAMPI_AGGIUNTA}}  # la meccanica di una specializzazione: non ne ha (D112)


def aggiunta_valida(db: Session, a: Abilita, grezza: Any, tipo: str = "variante") -> dict:
    """La meccanica di una **variante** come si salva: {v, effetti, interazioni, rider, etichette}, con tipi di danno
    e status scritti come riferimenti. **È il validatore che rifiuta ogni campo che riscriverebbe la base** (D1): una
    variante può solo aggiungere. `grezza` è ciò che arriva da una richiesta (nomi o riferimenti); i nomi diventano
    riferimenti nel punto unico che lo fa (`abilita.mech_da_nomi`). Una variante si valida insieme alla base: è
    l'abilità intera, con l'aggiunta, a dover essere una meccanica valida.
    Una specializzazione non ha una meccanica sua (D112): concede un'abilità del catalogo."""
    if tipo != "variante":
        raise IstanzaNonValida("Una specializzazione non ha effetti propri: concede un'abilità del catalogo, passiva o "
                               "attiva. Scegli l'abilità, oppure creala adesso.")
    if not isinstance(grezza, Mapping):
        raise IstanzaNonValida("Meccanica della variante: un oggetto con ciò che aggiunge alla base.")
    vietati = [k for k in grezza if k != "v" and k not in CAMPI_AGGIUNTA]
    if vietati:
        cosa = ", ".join(_CAMPI_BASE.get(k, f"«{k}»") for k in vietati)
        raise IstanzaNonValida(f"Una variante aggiunge alla base e non la riscrive (D1): non può indicare {cosa}. "
                               "Può aggiungere effetti, interazioni, rider ed etichette.")
    if grezza.get("v", 1) != 1:
        raise IstanzaNonValida("Meccanica della variante: versione sconosciuta.")
    agg: dict[str, list] = {}
    for campo in CAMPI_AGGIUNTA:
        v = grezza.get(campo)
        if v is not None and not isinstance(v, (list, tuple)):
            raise IstanzaNonValida(f"Meccanica della variante: «{campo}» è un elenco.")
        agg[campo] = list(v or [])
    if not any(agg.values()):
        raise IstanzaNonValida("La variante non aggiunge nulla: indica almeno un effetto.")
    try:
        base = a.mech
        intera = AB.mech_da_nomi(db, _unisci(base, [agg], a.sottotipo), a.sottotipo)
        gia = {c: len((base or {}).get(c) or []) for c in CAMPI_AGGIUNTA}
    except AB.AbilitaNonValida as e:
        raise IstanzaNonValida(str(e)) from None
    return {"v": 1, **{c: list((intera or {}).get(c) or [])[gia[c]:] for c in CAMPI_AGGIUNTA}}


# ---------------------------------------------------------------- lettura: l'abilità effettiva

def testo_aggiunta(tab: Mapping, mech: Mapping) -> str:
    """Ciò che una particolarità aggiunge, da leggere: gli effetti con i nomi e le etichette. `tab` = `status.per_scontro`."""
    testo = AB.descrivi(tab, _passiva(mech))
    etichette = [str(e) for e in mech.get("etichette") or []]
    if etichette:
        # D368: le etichette sono riferimenti; si leggono con il nome (con `AB.tabella`; senza, il riferimento)
        testo = (testo + " " if testo else "") + "Etichette: " + ", ".join("#" + AB.nome_etichetta(tab, e) for e in etichette) + "."
    return testo


def figli(db: Session, r: PgAbilita) -> list[PgAbilita]:
    """I rami aperti direttamente sotto quell'istanza."""
    return _figli(db, r)


def _particolarita_out(tab: Mapping, part: Particolarita, nomi_utenti: Mapping[int, str],
                       concessa: Mapping | None = None, *, percorso_n: int = 1,
                       ciclo_nodo: int | None = None) -> dict:
    """Una particolarità come la mostra la scheda. Una **specializzazione** (D112) dice l'abilità che concede:
    `abilita_id`, `abilita` ({id, nome, tipo, testo, descrizione, archiviata, mech_testo, vale_usando_id, vale_usando,
    modificatori}: letta adesso dal catalogo; `testo` = ciò che fa, da leggere), `concessa_istanza_id` (l'istanza con cui il personaggio ha
    quell'abilità; vuoto se non la ha più) e `tiene_istanza` (quell'istanza esiste perché questa specializzazione la
    concede: un'abilità che aveva già resta com'era). `mech_testo` e `modificatori` sono quelli dell'abilità
    concessa, per chi mostra la specializzazione in una riga; `mech` è sempre vuota."""
    concessa = concessa or {}
    ab = concessa.get("abilita")
    # D113: una variante che concede un'abilità si legge con il testo di quell'abilità, come la specializzazione
    testo = testo_aggiunta(tab, part.mech) if part.abilita_id is None else (ab or {}).get("mech_testo") or ""
    return {"id": part.id, "tipo": part.tipo, "mech": part.mech,
            # D100: il percorso (la riga dell'istanza) da cui la particolarità è nata, e quale ciclo del nodo è
            "percorso_id": part.istanza_id, "percorso_n": percorso_n,
            "ciclo_nodo": part.ciclo if ciclo_nodo is None else ciclo_nodo,
            "mech_testo": testo, "mech_versione": part.mech_versione, "grado_nascita": part.grado_nascita,
            "ciclo": part.ciclo, "concessa_da": part.concessa_da, "concessa_da_nome": nomi_utenti.get(part.concessa_da),
            "contesto_dio": part.contesto_dio, "ticket_id": part.ticket_id,
            "abilita_id": part.abilita_id, "abilita": dict(ab) if ab else None,
            "concessa_istanza_id": concessa.get("istanza_id"), "tiene_istanza": bool(concessa.get("tiene")),
            "modificatori": list((ab or {}).get("modificatori") or [])}


def di(db: Session, p: Portatore, *, nascosti: bool = False) -> list[dict]:
    """Le abilità che il portatore conosce, come le mostra la scheda: **l'abilità effettiva**, calcolata adesso dalla
    definizione del catalogo e dalle particolarità dell'istanza. Un elenco già ordinato come un albero: ogni radice
    (in ordine alfabetico) seguita dai suoi rami; `profondita` dice quanto è annidata (0 = radice).
    [{id (dell'istanza), abilita_id, parent_id, profondita,
      concessione_id (solo se l'istanza è **vincolata**: il personaggio la ha finché vale la concessione di una fonte,
      e la perde con lei; D80) e concessa_da ({concessione_id, fonte_id, fonte, fonte_tipo, vincolata}: la fonte da
      cui viene, calcolata adesso; c'è anche per un'abilità sua che una fonte che detiene gli ha consegnato),
      nome, tipo, descrizione, archiviata, categoria_id, categoria, sfere [codici], dio, sfera (se è la conoscenza di
      una sfera), deriva_da_id, deriva_catena (lei e le skill da cui deriva, per id: D64) — tutti letti dalla
      definizione, mai salvati sull'istanza;
      x (il grado che chiude il ciclo), grado (di questa riga: mai sopra X), pct, cicli_chiusi, acquisita_at,
      usi (di tutti i suoi percorsi);
      **D100, il nodo e i suoi percorsi**: un nodo padroneggiato con cui altre istanze si sono fuse è **una voce
      sola** (i percorsi fusi non compaiono nell'elenco): grado_nodo (la somma dei gradi dei suoi percorsi: X + X =
      XX; per ogni altra voce è `grado`), percorsi ([{id, n, grado, pct, cicli_chiusi, usi, acquisita_at,
      ciclo_chiuso, rami}]: le righe che lo compongono, il nodo per primo; una sola per chi non è fuso), chiudi_id
      (l'id del percorso a X che deve ancora chiudere il suo ciclo: è lì che nasce la specializzazione; vuoto se
      nessuno), evolve_id (l'id del percorso che ha un ramo da aprire: è lui che propone l'evoluzione; vuoto se
      nessuno), nato_da_id (per un ramo: l'id del percorso della madre da cui è nato; `parent_id` è il nodo di quel
      percorso);
      istanze (quante **voci** sue di questa abilità ha il portatore: il nodo e le istanze in apprendimento, D62,
      D100), istanza_n (quale è questa, da 1: la più vecchia); il livello concesso non si conta fra le sue (per lui
      1 e 1);
      provvisoria (D81: istanza personale nata al primo uso di un'abilità concessa; finché è senza progresso se ne
      va con la concessione), livello_concesso (il grado a cui una fonte gli concede adesso questa abilità; vuoto se
      nessuna), concessa_id (su un'istanza sua: l'id dell'istanza del livello concesso, se c'è), personale (solo
      sul livello concesso: {id, grado, pct, usi, provvisoria, istanze} del suo progresso, l'istanza personale più
      recente; vuoto finché non l'ha mai usata);
      grado_abilita (il grado con cui l'abilità si usa, **quello a cui il personaggio agisce**: D62 sulle sue
      istanze — il grado del nodo padroneggiato, altrimenti la più alta (D100) —, mai sotto il livello concesso (D81, D88) e mai
      sopra il grado usabile di un blocco, D89), grado_proprio (il grado delle sole istanze sue, senza concessioni né
      blocchi; 0 se non ne ha), prestito (D89: il livello concesso è sopra il suo grado), blocco (D89: {grado,
      rami, status_id, status, istanza_id, attivo} dello status che limita questa abilità; `attivo` = il grado
      usabile è sotto quello che avrebbe; senza `nascosti` uno status nascosto non dice né nome né id),
      progresso_rami (D89: il moltiplicatore del progresso che un blocco su un'abilità da cui questa discende impone
      a questo ramo, da 0 a meno di 1; vuoto = nessun effetto), barra_nascosta (D89: su un'istanza sua, finché vale
      un prestito o un blocco la scheda mostra il grado a cui si agisce e non la barra personale), a_x (questa
      istanza è al grado X), ciclo_chiuso (ogni suo percorso ha già chiuso il suo ciclo: ha la sua specializzazione);
      padroneggiata (D10, D62: l'abilità ha almeno un'istanza al grado X), radice_id (la radice del suo albero),
      complessivo (solo sulle radici: il grado complessivo, D10 e D62: il grado dell'abilità di base più quello di
      ogni abilità che ne discende, contata una volta sola anche se discende per due genitori, D99), sfere_ids e
      dio_id (le sfere e il dio della definizione, per id), livello_lancio, efficacia (dalla
      definizione), vale_usando_id e vale_usando ({id, nome}: la condizione d'uso di un'abilità passiva, D112),
      modificatori (solo un'abilità passiva: le sue righe, con i nomi);
      potenza (solo i miracoli con i numeri definiti: {a, b, c, fede, grado, valore, modificatori?} — la potenza
      `(1 + c × (grado − 1)) × (a + b × Fede)` (D67) con la Fede **di questo portatore**, letta dal flag `fede`, il
      grado dell'abilità (D62) e i modificatori che ha sulla potenza di quel miracolo (abilità passive, status…: la
      funzione unica, D27; una riga con una condizione d'uso vale se è vera usando quel miracolo, D112); `modificatori` li spiega, e senza `nascosti` non dice il nome di uno status nascosto);
      puo_evolvere (solo le skill: questa istanza ha chiuso il ciclo, o lo sta chiudendo, senza ancora il suo ramo);
      mech (base più varianti, com'è salvata: riferimenti), mech_testo,
      mech_base (c'è una meccanica nella definizione?),
      varianti [{id, tipo, mech, mech_testo, mech_versione, grado_nascita, ciclo, concessa_da,
                 concessa_da_nome, contesto_dio, ticket_id, percorso_id, percorso_n (da quale percorso del
                 nodo nasce, D100), ciclo_nodo (quale ciclo del nodo ha chiuso: i cicli dei percorsi in fila)}],
      specializzazioni [stessa forma, quelle di tutti i percorsi del nodo; `mech` è vuota e in più c'è l'abilità
                 concessa (D112): abilita_id, abilita {id, nome, tipo, descrizione, archiviata, mech_testo,
                 vale_usando_id, vale_usando, modificatori}, concessa_istanza_id, tiene_istanza; `mech_testo` e
                 `modificatori` sono quelli dell'abilità concessa],
      particolarita_id (D112: l'istanza esiste perché quella specializzazione concede l'abilità; `concessa_da`
      dice quale: fonte_tipo `specializzazione`)}].
    Chi non conosce nulla costa una sola lettura."""
    righe = _righe(db, p)
    if not righe:
        return []
    tab = AB.tabella(db)
    defs = {d["id"]: d for d in AB.definizioni(db, tab=tab, solo={r.abilita_id for r in righe})}
    parts: dict[int, list[Particolarita]] = {}
    for part in _particolarita_di(db, [r.id for r in righe]):
        parts.setdefault(part.istanza_id, []).append(part)
    utenti = {c for ps in parts.values() for c in (x.concessa_da for x in ps)}
    nomi_utenti = {u.id: u.display_name for u in db.scalars(select(User).where(User.id.in_(utenti)))} if utenti else {}
    figli: dict[int | None, list[PgAbilita]] = {}
    ids = {r.id for r in righe}
    # D112: l'abilità che ogni specializzazione concede, letta adesso dal catalogo, e l'istanza con cui il
    # personaggio la ha (di una passiva o di un'attiva ne ha una sola)
    concesse_ids = {x.abilita_id for ps in parts.values() for x in ps if x.abilita_id is not None}
    defs_concesse = {d["id"]: d for d in AB.definizioni(db, tab=tab, solo=concesse_ids)} if concesse_ids else {}
    mods_concesse = MOD.di_voci(db, concesse_ids) if concesse_ids else {}
    tenute_da = {r.abilita_id: r for r in reversed(righe)}
    # le righe di modificatore delle abilità passive che conosce, con i nomi (per mostrarle sulla scheda)
    passive_ids = {i for i, d in defs.items() if d["tipo"] == "passiva"}
    mods_passive = MOD.di_voci(db, passive_ids) if passive_ids else {}

    def concessa_out(part: Particolarita) -> dict | None:
        d = defs_concesse.get(part.abilita_id)
        if d is None:
            return None
        ist = tenute_da.get(part.abilita_id)
        return {"abilita": {**{k: d[k] for k in ("id", "nome", "tipo", "descrizione", "archiviata", "mech_testo",
                                                 "vale_usando_id", "vale_usando")},
                            "testo": d["mech_testo"], "modificatori": mods_concesse.get(d["id"], [])},
                "istanza_id": ist.id if ist is not None else None,
                "tiene": ist is not None and ist.particolarita_id == part.id}
    miracoli = any(d["potenza_a"] is not None or d["potenza_b"] is not None for d in defs.values())  # D526
    mods = MOD.del_portatore(db, p) if miracoli else []
    fede = fede_di(db, p, mods) if miracoli else 0.0
    from . import concessioni  # import locale: concessioni usa questo modulo
    fonti = concessioni.provenienza(db, p, righe)  # da quale fonte viene ogni istanza, calcolato adesso (D80, D82)
    per_id = {r.id: r for r in righe}
    # D100: un percorso fuso sta nel suo nodo. `nodo_id` = la voce dell'albero a cui ogni riga appartiene;
    # `fusi` = i percorsi di ogni voce, lei per prima
    nodo_id = {r.id: (r.fuso_in_id if r.fuso_in_id in per_id else r.id) for r in righe}
    fusi: dict[int, list[PgAbilita]] = {}
    for r in righe:
        if nodo_id[r.id] == r.id:
            fusi.setdefault(r.id, []).insert(0, r)
        else:
            fusi.setdefault(nodo_id[r.id], []).append(r)
    visibili = [r for r in righe if nodo_id[r.id] == r.id]
    for r in visibili:  # il genitore nell'albero è il nodo del percorso da cui il ramo è nato
        figli.setdefault(nodo_id.get(r.parent_id) if r.parent_id in ids else None, []).append(r)
    for lista in figli.values():
        lista.sort(key=lambda r: (catalogo.norm(defs[r.abilita_id]["nome"]), r.id))
    out: list[dict] = []
    stessa: dict[int, list[PgAbilita]] = {}  # D62: le istanze di ogni abilità, dalla più vecchia
    for r in righe:
        stessa.setdefault(r.abilita_id, []).append(r)
    x_def = {i: d["x_ciclo"] or AB.x_predefinito() for i, d in defs.items()}
    # D89: tre letture distinte. Il grado delle sole istanze sue; quello che avrebbe con il livello concesso (D81,
    # D88: mai più basso del suo); quello a cui agisce, che solo un blocco può abbassare
    proprio = {i: _grado_proprio(rs, x_def[i]) for i, rs in stessa.items()}
    senza_blocco = {i: _grado_gruppo(rs, x_def[i]) for i, rs in stessa.items()}
    blocchi = _blocchi(db, p)
    grado_ab = {i: _agito(g, blocchi.get(i)) for i, g in senza_blocco.items()}
    # D81: il livello concesso e le istanze del personaggio sono due cose; D62 conta solo le seconde. D100: fra le
    # sue si contano le voci (il nodo e le istanze in apprendimento), non i percorsi fusi
    mie = {i: [g for g in rs if g.concessione_id is None and nodo_id[g.id] == g.id] for i, rs in stessa.items()}
    data = {i: next((g for g in rs if g.concessione_id is not None), None) for i, rs in stessa.items()}
    # D53: il nome di uno status nascosto lo legge solo il Master, anche come fonte di un'abilità
    if not nascosti and any(f["fonte_tipo"] == "status" for f in fonti.values()):
        from . import status_istanze
        celate = status_istanze.fonti_nascoste(db, p)
        fonti = {i: ({"concessione_id": f["concessione_id"], "fonte_id": None, "fonte": FONTE_NASCOSTA,
                      "fonte_tipo": f["fonte_tipo"], "vincolata": f["vincolata"], "nascosta": True}
                     if f["fonte_tipo"] == "status" and f["fonte_id"] in celate else f) for i, f in fonti.items()}
    # i rami nati da ogni percorso, riga per riga (anche un ramo poi fuso in un altro: il suo percorso lo ha aperto)
    rami_per_riga: dict[int, int] = {}
    for r in righe:
        if r.parent_id in ids:
            rami_per_riga[r.parent_id] = rami_per_riga.get(r.parent_id, 0) + 1

    def personale_out(r: PgAbilita) -> dict | None:
        sue = mie[r.abilita_id]
        if r.concessione_id is None or not sue:
            return None
        g = sue[-1]
        return {"id": g.id, "grado": g.grado, "pct": _pulito(g.pct),
                "usi": sum(s.usi for s in stessa[r.abilita_id] if s.concessione_id is None),
                "provvisoria": bool(g.provvisoria), "istanze": len(sue)}

    def complessivo(r: PgAbilita) -> int:
        # quanto si è studiata la disciplina: lei e ogni abilità che ne discende, ognuna una volta sola anche se
        # discende per due genitori (D99). Un blocco non lo cambia (D89: l'istanza personale non si tocca)
        return sum(g for i, g in senza_blocco.items() if r.abilita_id in defs[i]["deriva_catena"])

    def blocco_out(abilita_id: int) -> dict | None:
        b = blocchi.get(abilita_id)
        if b is None:
            return None
        celato = not nascosti and not b["visibile"]  # D53: il giocatore non legge il nome di uno status nascosto
        return {"grado": b["grado"], "rami": _pulito(b["rami"]), "status_id": None if celato else b["status_id"],
                "status": FONTE_NASCOSTA if celato else b["nome"], "istanza_id": None if celato else b["istanza_id"],
                "attivo": b["grado"] < senza_blocco[abilita_id]}

    def rami_di(catena: list[int]) -> float | None:
        m = min((blocchi[a]["rami"] for a in catena[1:] if a in blocchi), default=1.0)
        return _pulito(m) if m < 1 else None

    def radice(r: PgAbilita) -> PgAbilita:
        while r.parent_id in per_id:
            r = per_id[r.parent_id]
        return per_id[nodo_id[r.id]]

    def scendi(padre: int | None, profondita: int) -> None:
        for r in figli.get(padre, []):
            d = defs[r.abilita_id]
            x = x_def[r.abilita_id]
            suoi = fusi[r.id]  # i percorsi della voce: lei per prima (D100)
            # le particolarità di tutti i percorsi, ognuna con il percorso e il ciclo del nodo da cui è nata
            sue: list[tuple[Particolarita, int, int]] = []
            prima = 0
            for n, g in enumerate(suoi, 1):
                sue += [(part, n, prima + part.ciclo) for part in parts.get(g.id, [])]
                prima += max(int(g.cicli_chiusi), 1 if g.grado >= x else 0)
            # D113: una variante che concede un'abilità non scrive più sulla base; aggiunge solo quella che resta
            # sull'istanza (`resta_sull_istanza`)
            mech = effettiva(d["mech"], [part.mech for part, _, _ in sue
                                          if part.tipo == "variante" and part.abilita_id is None], d["tipo"])
            pot = None
            if d["tipo"] == "miracolo":  # anche ciò che una variante aggiunge fa danno del dominio del dio (D41)
                mech = AB.mech_di_miracolo(mech, d["dominio_id"])
            if d["potenza_a"] is not None or d["potenza_b"] is not None:
                pot = AB.potenza(d, fede, _mods_potenza(mods, r.abilita_id, d["deriva_catena"]),
                                 grado=grado_ab[r.abilita_id], master=nascosti)
            mio = r.concessione_id is None
            aperti = [g for g in suoi if mio and g.grado >= x and not _ciclo_chiuso(g, x)]
            con_rami = [g for g in suoi if mio and rami_liberi(g, x, rami_per_riga.get(g.id, 0)) > 0]
            out.append({
                "id": r.id, "abilita_id": r.abilita_id, "parent_id": nodo_id.get(r.parent_id) if r.parent_id in ids else r.parent_id,
                "nato_da_id": r.parent_id, "profondita": profondita,
                "concessione_id": r.concessione_id, "particolarita_id": r.particolarita_id,
                "concessa_da": fonti.get(r.id),
                "nome": d["nome"], "tipo": d["tipo"], "descrizione": d["descrizione"], "archiviata": d["archiviata"],
                "categoria_id": d["categoria_id"], "categoria": d["categoria"],
                "sfere": [s["codice"] for s in d["sfere"]], "dio": d["dio"], "sfera": d["sfera"],
                "deriva_da_id": d["deriva_da_id"], "deriva_catena": list(d["deriva_catena"]),
                "genitori_ids": list(d["genitori_ids"]),
                "x": x, "grado": r.grado, "pct": _pulito(r.pct),
                "grado_nodo": sum(int(g.grado) for g in suoi),
                "percorsi": [{"id": g.id, "n": n, "grado": g.grado, "pct": _pulito(g.pct),
                              "cicli_chiusi": g.cicli_chiusi, "usi": g.usi, "acquisita_at": g.acquisita_at,
                              "ciclo_chiuso": _ciclo_chiuso(g, x), "rami": rami_per_riga.get(g.id, 0)}
                             for n, g in enumerate(suoi, 1)],
                "chiudi_id": aperti[0].id if aperti else None, "evolve_id": con_rami[0].id if con_rami else None,
                "cicli_chiusi": r.cicli_chiusi, "usi": sum(g.usi for g in suoi), "acquisita_at": r.acquisita_at,
                "istanze": len(mie[r.abilita_id]) if r.concessione_id is None else 1,
                "istanza_n": mie[r.abilita_id].index(r) + 1 if r.concessione_id is None else 1,
                # D81: il livello concesso (di una fonte) e il progresso personale (del personaggio), distinti
                "provvisoria": bool(r.provvisoria),
                "livello_concesso": data[r.abilita_id].grado if data[r.abilita_id] is not None else None,
                "concessa_id": data[r.abilita_id].id if data[r.abilita_id] is not None and r.concessione_id is None else None,
                "personale": personale_out(r),
                "grado_abilita": grado_ab[r.abilita_id], "grado_proprio": proprio[r.abilita_id],
                "prestito": data[r.abilita_id] is not None and data[r.abilita_id].grado > proprio[r.abilita_id],
                "blocco": blocco_out(r.abilita_id), "progresso_rami": rami_di(d["deriva_catena"]),
                "barra_nascosta": r.concessione_id is None and (
                    (data[r.abilita_id] is not None and data[r.abilita_id].grado > proprio[r.abilita_id])
                    or (r.abilita_id in blocchi and blocchi[r.abilita_id]["grado"] < senza_blocco[r.abilita_id])),
                "a_x": r.grado >= x, "ciclo_chiuso": all(_ciclo_chiuso(g, x) for g in suoi),
                "padroneggiata": any(g.grado >= x for g in stessa[r.abilita_id]), "radice_id": radice(r).id,
                "complessivo": complessivo(r) if profondita == 0 else None,
                "sfere_ids": [s["id"] for s in d["sfere"]], "dio_id": d["dio_id"], "livello_lancio": d["livello_lancio"],
                "efficacia": d["efficacia"],
                # D112: la condizione d'uso di un'abilità passiva (vuota = vale sempre)
                "vale_usando_id": d["vale_usando_id"], "vale_usando": d["vale_usando"],
                **({"modificatori": mods_passive.get(r.abilita_id, [])} if d["tipo"] == "passiva" else {}),
                **({"potenza": pot} if pot else {}),
                # D89: un livello concesso non chiude cicli, quindi non apre rami
                **({"puo_evolvere": bool(con_rami)} if d["tipo"] == "skill" else {}),
                "mech": mech, "mech_testo": AB.descrivi(tab, mech),
                "mech_base": d["mech"] is not None,
                "varianti": [_particolarita_out(tab, part, nomi_utenti, concessa_out(part), percorso_n=n,
                                                ciclo_nodo=c)
                             for part, n, c in sue if part.tipo == "variante"],
                "specializzazioni": [_particolarita_out(tab, part, nomi_utenti, concessa_out(part), percorso_n=n,
                                                        ciclo_nodo=c)
                                     for part, n, c in sue if part.tipo == "specializzazione"]})
            scendi(r.id, profondita + 1)
    scendi(None, 0)
    # D53, D113 (scelta 2380 corretta): un'abilità avuta per uno status nascosto si vede, passiva o attiva, senza il
    # nome dello status (`fonti` lo sostituisce con FONTE_NASCOSTA): una regola per ogni tipo di abilità
    _costo_pagato(db, p, out)
    return out


def _costo_pagato(db: Session, p: Portatore, voci: list[dict]) -> None:
    """D418 (TRIZ T2 delle prove al tavolo del 05/12): la scheda mostra **ciò che si paga davvero** lanciando un
    incantesimo: il costo in Mana al lancio della meccanica (già con le regole di oggi, D418), pagato sul grado
    (D395: il livello richiesto fermo al grado più basso fra le sfere, `rules.livello_del_costo`). `costo_pagato`
    c'è solo sugli incantesimi con un livello e un costo in Mana; `livello_costo` dice su quale livello si paga."""
    incantesimi = [v for v in voci if v["tipo"] == "incantesimo" and v.get("livello_lancio")]
    if not incantesimi:
        return
    from . import uso as USO  # import locale: uso dipende da questo modulo
    mana = AB._rif_mana(db)
    gradi = USO.gradi_sfere(db, p)
    for v in incantesimi:
        k = AB._costo_mana(v.get("mech"), mana)
        if k is None:
            continue
        livello = rules.livello_del_costo(v["livello_lancio"], [(gradi.get(c) or {}).get("grado", 0)
                                                                 for c in v["sfere"] if c])
        v["livello_costo"] = livello
        v["costo_pagato"] = rules.costo_sul_grado(k.get("valore"),
                                                  rules.fattore_del_costo(v["livello_lancio"], livello))


def fede_di(db: Session, p: Portatore, mods: list[dict] | None = None) -> float:
    """La Fede del portatore: il totale della sua statistica con il flag `fede` (D16), 0 se non ce l'ha. Mai per
    nome. È un totale come gli altri (D140): passa dalla funzione unica con i modificatori del portatore (`mods`,
    letti qui se non sono indicati): chi ha addosso «−10% a tutte le statistiche» ha anche meno Fede. Dalla revisione
    0049 gli oggetti non hanno ancora una via per dare Fede: torna con il pacchetto B, come per ogni altra fonte."""
    mods = MOD.del_portatore(db, p) if mods is None else mods
    scheda = {"stats": statistiche.del_portatore(db, p)}
    return rules.char_fede(rules.con_modificatori(scheda, mods)["stats"])


def statistiche_di(db: Session, p: Portatore, mods: list[dict] | None = None) -> dict[str, float]:
    """{id della statistica (testo): totale} del portatore, con i suoi modificatori, come la Fede (`fede_di`): ciò che
    il motore legge per una formula che cita una statistica di chi usa (D193). Un portatore senza statistiche (un
    esemplare di creatura) non ne ha."""
    if not e_portatore(p):
        return {}
    mods = MOD.del_portatore(db, p) if mods is None else mods
    righe = rules.con_modificatori({"stats": statistiche.del_portatore(db, p)}, mods)["stats"]
    return {str(r["stat_id"]): rules.clean(rules.stat_total(r)) for r in righe if r.get("stat_id") is not None}


def _mods_potenza(mods: Iterable[Mapping] | None, abilita_id: int, in_uso: Iterable[int]) -> list[dict]:
    """I modificatori sulla potenza di un miracolo che il portatore conosce: quelli che valgono per tutti i miracoli e
    quelli che indicano lui. **La potenza si legge invocando quel miracolo** (D112): una riga con una condizione
    d'uso vale se è vera con `in_uso` = il miracolo e le abilità da cui deriva (`calcolo.nel_contesto`); se non lo è
    resta nell'elenco con il motivo, e la spiegazione la mostra fra gli scartati."""
    return calcolo.per_potenza(calcolo.nel_contesto(mods, in_uso), abilita_id)


def potenza_di(db: Session, r: PgAbilita) -> dict | None:
    """La potenza dell'abilità di quell'istanza, con la Fede di chi lo conosce, il grado dell'abilità (D62, D67) e i
    suoi modificatori sulla potenza: {a, b, c, fede, grado, valore, modificatori?}. None se la
    definizione non ha i numeri."""
    a = AB.per_id(db, r.abilita_id)
    if a is None or (a.potenza_a is None and a.potenza_b is None):
        return None
    p = portatore_di(db, r)
    mods = MOD.del_portatore(db, p)
    return AB.potenza(a, fede_di(db, p, mods), _mods_potenza(mods, r.abilita_id, AB.catena(db, r.abilita_id)),
                      grado=grado_abilita(db, r))


def potenza_per_motore(db: Session, p: Portatore, conosciute: list[dict]) -> dict[int, dict]:
    """{id dell'istanza: {a, b, c, fede, mods}} per i miracoli fra le abilità `conosciute` (l'uscita di `di`): ciò
    che il motore di combattimento riceve in `ab["potenza"]`. Il grado non è qui: è quello con cui il miracolo viene
    usato, e il motore lo legge dall'abilità (D67). La Fede è già quella modificata; `mods` sono i modificatori
    sulla potenza **che lo scontro non ricalcola da solo** (le abilità passive): quelli degli status li legge il
    motore dallo stato, dal vivo, e li passa insieme a questi alla funzione unica (engine.potenza_effetto). Una riga
    con una condizione d'uso si legge usando quel miracolo (`_mods_potenza`)."""
    miracoli = [x for x in conosciute if x.get("potenza")]
    if not miracoli:
        return {}
    fissi = calcolo.senza_vivi(MOD.del_portatore(db, p))
    return {x["id"]: {"a": x["potenza"]["a"], "b": x["potenza"]["b"], "c": x["potenza"]["c"], "fede": x["potenza"]["fede"],
                      "mods": [m for m in _mods_potenza(fissi, x["abilita_id"], x["deriva_catena"]) if not m.get("tace")]}
            for x in miracoli}


def _ciclo_chiuso(r: PgAbilita, x: int) -> bool:
    """L'istanza ha già chiuso il suo ciclo (D62): è al grado X e ha un ciclo chiuso. Da lì non cambia più: la
    specializzazione e il ramo successivi nascono su un'istanza nuova (`riapprendi`)."""
    return r.grado >= x and r.cicli_chiusi > 0


def ciclo_chiuso(db: Session, r: PgAbilita) -> bool:
    """Quell'istanza ha già chiuso il suo ciclo (D62)?"""
    return _ciclo_chiuso(r, x_di(AB.per_id(db, r.abilita_id)))


def rami_liberi(r: PgAbilita, x: int, rami: int) -> int:
    """Quanti rami l'istanza può ancora aprire (D2, D62): **uno per ciclo**, alla chiusura, e un'istanza chiude un
    ciclo solo (poi resta a X). Conta il ciclo chiuso, o quello che si sta chiudendo se è al grado X, meno i rami che
    ha già. Per un altro ramo si torna ai fondamentali: una nuova istanza, che chiuderà il suo ciclo.
    (Un'istanza di prima di D62 può avere più cicli chiusi: valgono tutti.)"""
    return max(0, max(r.cicli_chiusi, 1 if r.grado >= x else 0) - rami)


def _pulito(v: float) -> float | int:
    return int(v) if float(v).is_integer() else round(float(v), 2)


# ---------------------------------------------------------------- le letture del grado (D10, D62, SCHEMA §4.7b)

def grado_nodo(r: PgAbilita) -> int:
    """**Il grado di un'istanza**: il suo, e basta. Serve dove conta quella sola istanza (chiudere il suo ciclo);
    il grado con cui un'abilità si usa è `grado_abilita`."""
    return int(r.grado)


def _grado_proprio(righe: Iterable[PgAbilita], x: int) -> int:
    """Il grado di un'abilità dalle **sole istanze del personaggio** (D100, che sostituisce la somma di D62): **il
    grado del nodo padroneggiato**, cioè la somma dei gradi dei suoi percorsi (X + X = XX); se non c'è un nodo
    padroneggiato, quello dell'istanza più alta; 0 se non ne ha. È l'unico punto che lo calcola."""
    mie = [r for r in righe if r.concessione_id is None]
    nodo = next((r for r in mie if r.fuso_in_id is None and r.grado >= x), None)
    if nodo is not None:
        return int(nodo.grado) + sum(int(r.grado) for r in mie if r.fuso_in_id == nodo.id)
    return max((int(r.grado) for r in mie), default=0)


def _grado_gruppo(righe: Iterable[PgAbilita], x: int) -> int:
    """Il grado di un'abilità dalle sue istanze, **senza i blocchi**. È l'unico punto che lo calcola.
    - **Le istanze del personaggio (D62)**: `_grado_proprio`.
    - **Il livello concesso (D81)**: un'istanza vincolata a una fonte non è un ciclo del personaggio e non entra nella
      somma. Finché la concessione vale l'abilità si usa al livello concesso; **una concessione non abbassa mai
      un'abilità (D88)**: se il personaggio da sé è arrivato più in alto vale il suo. Quindi: il più alto fra il
      livello concesso e il grado delle istanze personali."""
    righe = list(righe)
    return max([_grado_proprio(righe, x), *(int(r.grado) for r in righe if r.concessione_id is not None)])


def _blocchi(db: Session, p) -> dict[int, dict]:
    """{id dell'abilità: il blocco che vale} per il portatore (D89): {grado, rami, status_id, nome, istanza_id,
    visibile}. Chi ha addosso gli status lo sa app/status_istanze.py. Due blocchi sulla stessa abilità: vale il grado
    più basso (e di quello si dice lo status) e il moltiplicatore dei rami più basso."""
    from . import status_istanze  # import locale: status_istanze usa questo modulo
    out: dict[int, dict] = {}
    for b in status_istanze.blocchi_di(db, p):
        gia = out.get(b["abilita_id"])
        if gia is None:
            out[b["abilita_id"]] = dict(b)
        else:
            rami = min(gia["rami"], b["rami"])
            if b["grado"] < gia["grado"]:
                out[b["abilita_id"]] = gia = dict(b)
            gia["rami"] = rami
    return out


def _agito(grado: int, blocco: Mapping | None) -> int:
    """**Il grado a cui il personaggio agisce** (D89): quello che avrebbe (`_grado_gruppo`), limitato dal grado
    usabile di un blocco. Un blocco limita e basta: non alza mai."""
    return min(int(grado), int(blocco["grado"])) if blocco else int(grado)


def _grado_senza_blocco(db: Session, r: PgAbilita) -> int:
    return _grado_gruppo(gruppo(db, r), x_di(AB.per_id(db, r.abilita_id)))


def grado_abilita(db: Session, r: PgAbilita) -> int:
    """**Il grado di un'abilità** (D100, che sostituisce la somma di D62): quello del suo **nodo padroneggiato**, la
    somma dei percorsi che si sono fusi in lui; se non c'è, quello dell'istanza più alta. I rami non entrano: sono
    altre abilità. Vale per ogni tipo (due «Dardo Arcano» a X sono un nodo Dardo Arcano 20).
    È il grado con cui l'abilità si usa quando il giocatore sceglie quel nodo come paradigma (D10): mai sotto il
    livello concesso (D81, D88) e mai sopra il grado usabile di un blocco (D89)."""
    return _agito(_grado_senza_blocco(db, r), _blocchi(db, portatore_di(db, r)).get(r.abilita_id))


def grado_con_flag(db: Session, p: Portatore | None, flag: str) -> int:
    """**Il grado dell'abilità del portatore che porta quel flag** (D398: il nucleo magico, `nucleo_magico`): il più
    alto fra le sue istanze di abilità con il flag (`grado_abilita`: sua, concessa da una fonte come un talento,
    con i blocchi); 0 se non ne ha. Il programma chiede il flag, mai il nome."""
    if p is None or p.id is None:
        return 0
    righe = [r for r in _righe(db, p) if r.fuso_in_id is None]
    flags = catalogo.flag_di(db, {r.abilita_id for r in righe})
    return max((grado_abilita(db, r) for r in righe if flag in flags.get(r.abilita_id, ())), default=0)


def padroneggiato(db: Session, r: PgAbilita) -> bool:
    """**La padronanza** (D10, D62): l'abilità ha almeno un'istanza al grado X della sua definizione (X = 10 se la
    definizione non ne indica uno, D11). Chiuso un ciclo l'istanza resta a X, quindi chi ha padroneggiato un'abilità
    la padroneggia per sempre, anche mentre la riapprende con un'istanza nuova. È l'unica condizione usata dalle
    regole per combinare nodi. Nessun altro punto del programma decide la padronanza. «Arrivare a X chiude un
    ciclo» (D2) è un confronto a parte, in `specializza`: lì conta il grado di quella sola istanza."""
    x = x_di(AB.per_id(db, r.abilita_id))
    return any(g.grado >= x for g in gruppo(db, r))


def antenati_padroneggiati(db: Session, r: PgAbilita) -> list[PgAbilita]:
    """**Gli antenati padroneggiati del nodo** nell'albero del personaggio (D428), dal più vicino: si risale
    `parent_id` (il percorso da cui il ramo è nato) e di ogni riga vale il suo nodo (D100). Solo quelli al grado X:
    un antenato non padroneggiato non presta nulla. Ogni nodo una volta sola."""
    out: list[PgAbilita] = []
    x = nodo_di(db, r)
    visti = {x.id}
    while x.parent_id is not None:
        madre = istanza(db, x.parent_id)
        if madre is None:
            break
        madre = nodo_di(db, madre)
        if madre.id in visti:
            break
        visti.add(madre.id)
        if padroneggiato(db, madre):
            out.append(madre)
        x = madre
    return out


def grado_ereditato(db: Session, r: PgAbilita) -> int:
    """**Il grado che il nodo eredita** (D428): la somma dei gradi dei suoi antenati padroneggiati (`grado_abilita`:
    un nodo fuso XX vale 20, D100). 0 se non ne ha."""
    return sum(grado_abilita(db, m) for m in antenati_padroneggiati(db, r))


def grado_agito_nodo(db: Session, r: PgAbilita) -> int:
    """**Il grado con cui si agisce usando quel nodo** (D428, corregge D396; vale per ogni albero, skill e sfere): la
    somma dei gradi dei nodi padroneggiati lungo la catena degli antenati, il nodo compreso solo quando è anch'esso
    al grado X. Un nodo sotto X agisce con il grado che eredita (un prestito, D89) e il suo non si aggiunge; senza
    antenati padroneggiati agisce con il suo. Spada X + Iaido I → X; Spada X + Iaido X → XX; Spada XX + Iaido IV →
    XX. I rami fratelli non si sommano fra loro: ognuno ha la sua catena."""
    proprio = grado_abilita(db, r)
    ereditato = grado_ereditato(db, r)
    return ereditato + proprio if padroneggiato(db, r) else max(proprio, ereditato)


def radice_di(db: Session, r: PgAbilita) -> PgAbilita:
    """La radice dell'albero a cui il nodo appartiene (lui stesso, se non è un ramo): si risale `parent_id`, il
    percorso da cui ogni ramo è nato, e della riga a cui si arriva vale il suo nodo (D100)."""
    visti = {r.id}
    while r.parent_id is not None:
        madre = db.get(PgAbilita, r.parent_id)
        if madre is None or madre.id in visti:
            break
        visti.add(madre.id)
        r = madre
    return nodo_di(db, r)


def figli_del_nodo(db: Session, r: PgAbilita) -> list[PgAbilita]:
    """I rami che stanno sotto il nodo di `r` nell'albero: quelli nati da **qualunque suo percorso** (D100), come
    voci (non i loro percorsi fusi), dal più vecchio."""
    ids = [g.id for g in percorsi(db, r)]
    if not memo.in_sospeso(db):
        nati = _indice(db, r.portatore_id, "parent_id")
        return sorted((x for i in ids for x in nati.get(i, ()) if x.fuso_in_id is None), key=lambda x: x.id)
    return list(db.scalars(select(PgAbilita).where(PgAbilita.parent_id.in_(ids), PgAbilita.fuso_in_id.is_(None))
                           .order_by(PgAbilita.id)))


def grado_complessivo(db: Session, radice: PgAbilita) -> int:
    """**Il grado complessivo** (ampiezza, D10 e D62): il grado dell'abilità di base (`grado_abilita`: il suo nodo, o
    l'istanza più alta) più il grado di ogni abilità che ne discende e che il personaggio conosce, a qualsiasi
    profondità. **Si ragiona per definizione**: un'abilità che discende dalla radice per due genitori (una sintesi,
    D99) si conta una volta sola. Può superare X senza limite; misura quanto si è studiata la disciplina. Non è mai
    un criterio di accesso a qualcosa: si mostra e basta."""
    p = portatore_di(db, radice)
    madri = AB.genitori(db)
    per_def: dict[int, PgAbilita] = {}
    for n in _righe(db, p):
        if n.abilita_id not in per_def and radice.abilita_id in status.catena_di(madri, n.abilita_id):
            per_def[n.abilita_id] = n
    # un blocco limita il grado a cui si agisce, non quanto si è studiato (D89): qui non entra
    return sum(_grado_senza_blocco(db, n) for n in per_def.values())


def segna_uso(db: Session, r: PgAbilita, quante: int = 1) -> None:
    """Un uso in più (o in meno, se un'azione viene annullata) dell'istanza: lo chiama solo app/uso.py, che scrive
    lo storico."""
    r.usi = max(0, int(r.usi) + quante)
    db.flush()


# ---------------------------------------------------------------- scrittura: l'istanza

def _grado(grado, x: int) -> int:
    if isinstance(grado, bool) or not isinstance(grado, int) or not 1 <= grado <= x:
        raise IstanzaNonValida(f"Il grado va da 1 a {x} (il grado X di questa abilità).")
    return grado


def _pct(pct) -> float:
    if isinstance(pct, bool) or not isinstance(pct, (int, float)) or not math.isfinite(pct) or not 0 <= pct <= 100:
        raise IstanzaNonValida("La percentuale va da 0 a 100.")
    return float(pct)


def _voci_sue(mie: Iterable[PgAbilita]) -> list[PgAbilita]:
    """Fra le istanze del personaggio, le voci: il nodo e quelle in apprendimento, senza i percorsi fusi (D100)."""
    return [r for r in mie if r.fuso_in_id is None]


def _nuova_personale(db: Session, p: Portatore, abilita_id: int) -> PgAbilita:
    """L'istanza personale più recente di quell'abilità (una voce: mai un percorso fuso, D100); se non c'è nasce adesso, **provvisoria**, al grado I e allo
    0% (D81). Se l'abilità è un ramo sta sotto l'istanza personale della skill madre, che nasce allo stesso modo se
    manca: un'istanza del personaggio non resta appesa a un livello concesso, che può sparire."""
    mie = _voci_sue(personali(db, p, abilita_id))
    if mie:
        return mie[-1]
    a = AB.per_id(db, abilita_id)
    madre = _nuova_personale(db, p, a.deriva_da_id) if a.deriva_da_id is not None else None
    r = PgAbilita(**chiave_di(p), abilita_id=a.voce_id, parent_id=madre.id if madre is not None else None, grado=1,
                  pct=0.0, acquisita_at=_ora(), provvisoria=True)
    db.add(r)
    db.flush()
    return r


def personale_di(db: Session, r: PgAbilita, *, crea: bool = False) -> PgAbilita | None:
    """**L'istanza personale** dell'abilità di `r` (D81): `r` stessa se è del personaggio; se `r` è il livello
    concesso, la sua istanza personale più recente (è lei che raccoglie lo storico e il progresso). Con `crea`, se
    non c'è nasce adesso allo 0%, provvisoria: è ciò che succede **al primo uso** di un'abilità concessa (app/uso.py)
    e quando il Master vuole alzarne il progresso prima che sia stata usata.
    Un'abilità che non matura progresso (`matura_progresso`) non ha un'istanza personale: torna `r`."""
    if r.concessione_id is None or not matura_progresso(AB.per_id(db, r.abilita_id)):
        return r  # un'attiva o una passiva concessa non ha un'istanza personale: l'uso resta su di lei
    p = portatore_di(db, r)
    mie = _voci_sue(personali(db, p, r.abilita_id))  # D100: l'istanza in apprendimento se c'è, altrimenti il nodo
    if mie:
        return mie[-1]
    return _nuova_personale(db, p, r.abilita_id) if crea else None


def livello_concesso(db: Session, r: PgAbilita, grado: int) -> None:
    """Il grado di un'istanza vincolata è quello scritto nella sua concessione (D81: il livello concesso è della
    fonte), entro il grado X della definizione. Solo app/concessioni.py."""
    grado = max(1, min(int(grado), x_di(AB.per_id(db, r.abilita_id))))
    if r.grado != grado or r.pct:
        r.grado, r.pct = grado, 0.0
        db.flush()


def togli_concessa(db: Session, r: PgAbilita) -> list[int]:
    """**L'accesso concesso finisce** (D81): si toglie l'istanza vincolata `r`, con le sue particolarità. Nulla del
    personaggio sparisce con lei: un ramo **suo** aperto sotto il livello concesso passa sotto la sua istanza
    personale della skill madre (che nasce provvisoria se manca); un ramo a sua volta concesso se ne va con la madre
    (se la sua concessione vale ancora, `concessioni.allinea` lo fa rinascere dove può). Ritorna gli id tolti.
    Solo app/concessioni.py; dopo chiama `chiudi_provvisorie`."""
    if r.concessione_id is None:
        raise IstanzaNonValida("Non è un'abilità concessa da una fonte.")
    p = portatore_di(db, r)
    tolte: list[int] = []
    for f in _figli(db, r):
        if f.concessione_id is not None:
            tolte += togli_concessa(db, f)
        else:
            f.parent_id = _nuova_personale(db, p, r.abilita_id).id
    db.flush()
    for part in _particolarita_di(db, [r.id]):
        db.delete(part)
    db.flush()
    db.delete(r)
    db.flush()
    allinea_specializzazioni(db, p)  # D112: se una specializzazione concede la stessa abilità, ora la tiene lei
    return [*tolte, r.id]


def chiudi_provvisorie(db: Session, p: Portatore) -> list[int]:
    """**Che cosa resta del progresso quando l'accesso concesso finisce** (D81). Per ogni istanza provvisoria del
    portatore la cui abilità nessuna fonte gli concede più:
    - se non ha maturato nulla (`senza_progresso`), non regge rami e non ha particolarità, si toglie **con il suo
      storico d'uso**;
    - altrimenti resta al personaggio com'è, con il suo storico, e non è più provvisoria: è sua.
    Un'istanza provvisoria la cui abilità è ancora concessa non si tocca. Ritorna gli id tolti.
    Solo app/concessioni.py (`allinea`), dopo aver tolto e creato le istanze vincolate."""
    tolte: list[int] = []
    while True:
        righe = _righe(db, p)
        ancora = {r.abilita_id for r in righe if r.concessione_id is not None}
        aperte = {r.id for r in righe if r.provvisoria and r.concessione_id is None and r.abilita_id not in ancora}
        if not aperte:
            return tolte
        figli: dict[int, list[int]] = {}
        for r in righe:
            if r.parent_id is not None:
                figli.setdefault(r.parent_id, []).append(r.id)
        con_particolarita = {x.istanza_id for x in _particolarita_di(db, aperte)}
        fatte = 0
        for r in righe:
            if r.id not in aperte or any(f in aperte for f in figli.get(r.id, [])):
                continue  # prima i rami: una madre provvisoria aspetta di sapere se le resta qualcosa sotto
            if senza_progresso(r) and not figli.get(r.id) and r.id not in con_particolarita:
                db.delete(r)  # lo storico (uso_abilita, uso_nodo) e la ricarica vanno via con lei: ON DELETE CASCADE
                tolte.append(r.id)
            else:
                r.provvisoria = False
            fatte += 1
        db.flush()
        if not fatte:
            return tolte


def _senza_crescita(a, *, grado=1, pct=0, cicli_chiusi=0) -> None:
    """Abilità passive e attive non hanno grado, percentuale né cicli (D2, D87): chi prova a darglieli riceve un errore."""
    if a.sottotipo not in CON_SPECIALIZZAZIONI and (grado not in (None, 1) or pct or cicli_chiusi):
        raise IstanzaNonValida(f"«{a.voce.nome}» non ha gradi: crescono solo incantesimi, miracoli e skill.")


def dai(db: Session, p: Portatore, abilita_id: int, *, grado: int = 1, pct: float = 0,
        concessione_id: int | None = None, madre_id: int | None = None) -> PgAbilita:
    """**Dà** al portatore un'abilità del catalogo che non conosce: nasce la sua istanza, al grado I se non indicato.
    (Un'altra istanza di un'abilità che conosce già nasce con `riapprendi`, D62.)
    **«Conoscere» riguarda le istanze del personaggio (D81)**: chi ha un'abilità solo perché una fonte gliela concede
    può riceverla anche come sua (nasce la sua istanza personale, accanto al livello concesso). Se di suo ha solo
    l'istanza provvisoria nata al primo uso, darla la conferma: non è più provvisoria, e sale al grado e alla
    percentuale indicati se sono più alti. Un'abilità che non matura progresso (attiva, passiva) non si sdoppia:
    darla a chi la ha per una concessione fa diventare sua l'istanza che ha già.
    Se la definizione è un ramo (deriva da un'altra skill, D20) l'istanza nasce **sotto quella della skill madre**:
    è così che si apre un ramo dell'albero del personaggio (D2). Il personaggio deve già conoscere la madre; se ne
    ha più istanze (D62) il ramo nasce sotto quella indicata da `madre_id` (l'istanza che chiude il ciclo: lo sa
    l'evoluzione), altrimenti sotto la più vecchia che ha ancora un ramo da aprire, o in mancanza sotto l'ultima.
    Non controlla chi chiama (lo fanno le rotte) né il grado della madre: quando aprire un ramo lo decide il Master;
    `avvisi` dice se di norma non sarebbe ancora il momento.
    `concessione_id` (solo app/concessioni.py): l'istanza nasce come **tratto** di una fonte che il portatore possiede
    e vive finché la possiede."""
    a = _definizione(db, abilita_id)
    _senza_crescita(a, grado=grado, pct=pct)
    nome = a.voce.nome
    if a.voce.stato == "archiviata":
        raise IstanzaNonValida(f"«{nome}» è archiviata: riportala nel catalogo prima di darla a qualcuno.")
    sue = istanze_di(db, p, a.voce_id)
    if concessione_id is not None:
        if any(r.concessione_id is not None for r in sue):
            raise IstanzaNonValida(f"{p.name} ha già «{nome}» da una concessione.")
    else:
        mie = [r for r in sue if r.concessione_id is None and r.particolarita_id is None]
        if any(not r.provvisoria for r in mie):
            raise IstanzaNonValida(f"{p.name} conosce già «{nome}».")
        if mie:  # solo l'istanza nata al primo uso di un'abilità concessa: darla è confermarla (D81)
            r = mie[-1]
            voluto = (_grado(grado, x_di(a)), _pct(pct))
            if voluto > (r.grado, r.pct):
                r.grado, r.pct = voluto
            r.provvisoria = False
            db.flush()
            riallinea(db, p, a.voce_id)
            _arrivata(db, r)  # D139: data, o confermata, già al grado X
            return r
        if sue and not matura_progresso(a):  # la ha solo perché una fonte gliela concede (una concessione o una
            r = sue[0]                        # specializzazione, D112), e di lei si ha una sola istanza: diventa sua
            r.concessione_id = None
            r.particolarita_id = None
            db.flush()
            return r
    madre = None
    if a.deriva_da_id is not None:
        madri = istanze_di(db, p, a.deriva_da_id)
        # un ramo del personaggio sta di preferenza sotto un'istanza sua, uno concesso sotto quella concessa (D81)
        madri = [m for m in madri if (m.concessione_id is None) == (concessione_id is None)] or madri
        if not madri:
            origine = AB.per_id(db, a.deriva_da_id).voce.nome
            raise IstanzaNonValida(f"«{nome}» è un ramo di «{origine}»: {p.name} deve prima conoscere «{origine}».")
        if madre_id is not None:
            madre = next((m for m in madri if m.id == madre_id), None)
            if madre is None:
                raise IstanzaNonValida(f"L'istanza indicata non è la skill da cui «{nome}» deriva.")
        else:
            x_madre = x_di(AB.per_id(db, a.deriva_da_id))
            madre = next((m for m in madri if rami_liberi(m, x_madre, len(_figli(db, m))) > 0), madri[-1])
    elif madre_id is not None:
        raise IstanzaNonValida(f"«{nome}» non è un ramo: non nasce sotto un'altra skill.")
    r = PgAbilita(**chiave_di(p), abilita_id=a.voce_id, parent_id=madre.id if madre is not None else None,
                  grado=_grado(grado, x_di(a)), pct=_pct(pct), acquisita_at=_ora(), concessione_id=concessione_id)
    db.add(r)
    db.flush()
    if concessione_id is None:
        riallinea(db, p, a.voce_id)
        _arrivata(db, r)  # D139: data già al grado X
        _cambiate(db, p, {a.voce_id})
    return r


def riapprendi(db: Session, r: PgAbilita) -> PgAbilita:
    """**Tornare ai fondamentali** (D62): nasce una **nuova istanza** della stessa abilità, al grado I e allo 0%,
    accanto a `r` (stesso portatore, stessa madre se è un ramo). L'istanza di prima resta com'è, con ciò che ha
    prodotto. La nuova avanza uno a uno e non dà nulla finché non arriva a X (D94); lì si fonde con il nodo
    padroneggiato (D100). Non ha una destinazione decisa in anticipo: ramo e passiva nasceranno alla sua chiusura,
    dal suo solo storico d'uso. Nessun limite e nessuna penalità: non serve che `r` sia a X.
    Solo un'istanza propria si riapprende: una **vincolata** a una fonte (`concessione_id`, D80) non è un ciclo del
    personaggio. Un'abilità ricevuta in modo non vincolato è sua, e si riapprende come ogni altra."""
    a = AB.per_id(db, r.abilita_id)
    if r.concessione_id is not None:
        raise IstanzaNonValida(f"«{a.voce.nome}» è concessa da una fonte, vincolata: non è un ciclo del personaggio, non si "
                               "riapprende.")
    if a.sottotipo not in CON_SPECIALIZZAZIONI:
        raise IstanzaNonValida("Solo incantesimi, miracoli e skill hanno cicli: solo quelli si riapprendono.")
    nuova = PgAbilita(pg_id=r.pg_id, npc_id=r.npc_id, creatura_id=r.creatura_id, abilita_id=r.abilita_id, parent_id=r.parent_id, grado=1, pct=0.0,
                      acquisita_at=_ora())
    db.add(nuova)
    db.flush()
    return nuova


def ricevi_separata(db: Session, r: PgAbilita, grado: int) -> PgAbilita:
    """**Ricevuta più in alto e tenuta separata** (D103): accanto a `r`, l'istanza che il personaggio aveva già e
    che resta com'è, nasce un'**istanza distinta** della stessa abilità **al grado consegnato, allo 0%** (stesso
    portatore, stessa madre se è un ramo). È sua: non è vincolata a nessuna fonte. Da qui le due seguono le regole
    di sempre: all'uso vale la più alta, avanzano uno a uno (D94), e si fondono quando sono tutte e due a X (D100);
    se nasce già a X è lei il nodo padroneggiato, o si fonde con quello che c'è. Solo app/insight.py (`separa`),
    che decide quando."""
    a = AB.per_id(db, r.abilita_id)
    nuova = riapprendi(db, r)
    nuova.grado, nuova.pct = _grado(int(grado), x_di(a)), 0.0
    db.flush()
    _riallinea_di(db, nuova)  # D100
    return nuova


def oltre_x(db: Session, portatore: Portatore, abilita_id: int, punti: float, *, grado: int | None = None) -> tuple[list[dict], float]:
    """**Il progresso destinato a un'istanza che è già a X passa al percorso successivo** (D92, D93, D101): i `punti`
    si scrivono sull'istanza in apprendimento (`istanza_in_apprendimento`, che nasce se manca). Due casi, e li
    distingue `grado`:
    - **senza `grado`: progresso assegnato dal Master** (D101). Passa **uno a uno**, come ogni progresso dato a chi
      riapprende (D94): chi lo riceve avanza come se il Master lo avesse dato a lui (`stato_progresso`: il cambio
      c'è solo se su di lui vale un prestito o un blocco). Dare i punti al nodo padroneggiato o all'istanza in
      apprendimento dà lo stesso risultato;
    - **con `grado`: un insight** (D92), che è il valore di una concessione ricevuta e non progresso assegnato:
      `punti` maturati a quel grado, con la funzione unica del cambio rispetto al grado di chi li riceve,
      ricalcolato a ogni grado.
    Chi li riceve e arriva a X **si fonde con il nodo padroneggiato** (D100, `riallinea`); se arriva a X, 100%, ciò
    che resta prosegue allo stesso modo, su un nuovo percorso accanto al nodo. Nulla si perde. Ritorna (i passaggi,
    i punti rimasti senza posto: sempre 0, salvo un numero di passaggi fuori misura): [{istanza_id, nata, punti
    (assegnati, o al grado indicato), grado_prima, pct_prima, grado, pct}]."""
    a = _definizione(db, abilita_id)
    x = x_di(a)
    g = None if grado is None else max(1, min(int(grado), x))
    rapporto = regole.rapporto_gradi(db)
    resto, flusso = float(punti), []
    for _ in range(_PASSAGGI_MAX):
        if resto <= 0:
            break
        nata = istanza_in_apprendimento(db, portatore, a.voce_id, crea=False) is None
        r = istanza_in_apprendimento(db, portatore, a.voce_id, crea=True)
        prima = (int(r.grado), float(r.pct))
        agito = stato_progresso(db, r)["agito"] if g is None else (lambda _g: g)  # D101: uno a uno | D92: il cambio
        es = PR.avanza(r.grado, r.pct, resto, x=x, rapporto=rapporto, agito=agito)
        r.grado, r.pct = es.grado, es.pct
        if r.provvisoria:
            r.provvisoria = False  # contiene un progresso: è sua (D89)
        db.flush()
        _riallinea_di(db, r)  # D100: arrivata a X si fonde con il nodo; ciò che resta va a un nuovo percorso
        flusso.append({"istanza_id": r.id, "nata": nata, "punti": round(resto - es.avanzo, 4),
                       "grado_prima": prima[0], "pct_prima": _pulito(prima[1]), "grado": int(r.grado), "pct": _pulito(r.pct)})
        resto = es.avanzo
    return flusso, max(0.0, resto)


def avvisi(db: Session, r: PgAbilita) -> list[str]:
    """Ciò che il Master è bene sappia dopo aver dato un'abilità. Sono informazioni, non blocchi (D10, D13): un ramo si
    apre di norma alla chiusura di un ciclo della skill madre, uno per ciclo (D2)."""
    if r.parent_id is None:
        return []
    madre = db.get(PgAbilita, r.parent_id)
    def_madre = AB.per_id(db, madre.abilita_id)
    rami = len(_figli(db, madre))
    if rami_liberi(madre, x_di(def_madre), rami - 1) > 0:  # il ramo appena aperto aveva il suo ciclo
        return []
    nome = def_madre.voce.nome
    return [f"«{nome}» è al grado {madre.grado} con {madre.cicli_chiusi} cicl{'o chiuso' if madre.cicli_chiusi == 1 else 'i chiusi'} "
            f"e ora ha {rami} ram{'o' if rami == 1 else 'i'}: di norma un ramo si apre quando la skill madre chiude un "
            f"ciclo (grado {x_di(def_madre)}). Il ramo è stato aperto lo stesso."]


def rimuovi(db: Session, r: PgAbilita, *, con_rami: bool = False, di_tratto: bool = False) -> list[int]:
    """**Toglie** l'abilità al portatore, con le sue particolarità. Se l'istanza ha dei rami li toglie solo con
    `con_rami`: un ramo non resta senza la skill da cui nasce. Ritorna gli id delle istanze tolte.
    La definizione del catalogo non si tocca.
    Un'istanza che è un **tratto** (`concessione_id`) non si toglie a mano: sparisce quando il personaggio perde la
    fonte che la concede. Solo app/concessioni.py passa `di_tratto`."""
    if r.concessione_id is not None and not di_tratto:
        from . import concessioni  # import locale: concessioni usa questo modulo
        fonte = (concessioni.fonti_di(db, [r.concessione_id]).get(r.concessione_id) or {}).get("fonte") or "una fonte"
        raise IstanzaNonValida(f"Questa abilità è concessa da «{fonte}»: si perde togliendo quello, non da qui.")
    if r.particolarita_id is not None and not di_tratto:  # D112: la specializzazione è una fonte come le altre
        fonte = (fonti_specializzazione(db, [r.particolarita_id]).get(r.particolarita_id) or {}).get("fonte")
        raise IstanzaNonValida(f"Questa abilità è concessa da una specializzazione ({fonte or 'di un ciclo chiuso'}): "
                               "si perde togliendo la specializzazione, non da qui.")
    # D100: togliere un nodo padroneggiato toglie tutti i suoi percorsi (è una voce sola); togliere un percorso
    # fuso toglie lui solo. Le istanze in apprendimento della stessa abilità non si toccano
    base = percorsi(db, r) if r.fuso_in_id is None else [r]
    tutte, coda = list(base), list(base)
    while coda:
        for f in _figli(db, coda.pop()):
            if all(f.id != x.id for x in tutte):
                tutte.append(f)
                coda.append(f)
    rami_ids = {x.id for x in tutte} - {x.id for x in base}
    # i rami si contano come voci: un ramo fuso in un altro ramo che se ne va con lui non è «un ramo in più»
    n = len([x for x in tutte if x.id in rami_ids and x.fuso_in_id not in rami_ids])
    if n and not con_rami:
        raise IstanzaNonValida(f"Ha 1 ramo che ne deriva: toglilo prima, oppure conferma di togliere anche quello." if n == 1
                               else f"Ha {n} rami che ne derivano: toglili prima, oppure conferma di togliere anche quelli.")
    ids = [x.id for x in tutte]
    p = portatore_di(db, r)
    # un percorso che resta mentre il suo nodo se ne va non sparisce con lui: torna libero, e `riallinea` gli dà un nodo
    orfani = list(db.scalars(select(PgAbilita).where(PgAbilita.fuso_in_id.in_(ids), PgAbilita.id.not_in(ids))))
    toccate = {x.abilita_id for x in tutte}
    for o in orfani:
        o.fuso_in_id = None
    for x in tutte:  # e chi se ne va non resta agganciato a un nodo che sta per sparire prima di lui
        x.fuso_in_id = None
    db.flush()
    finita = False  # D112: con una specializzazione se ne va l'istanza dell'abilità che lei teneva in vita
    for part in _particolarita_di(db, ids):
        finita = _togli_particolarita(db, part) or finita
    for x in reversed(tutte):  # prima i rami più lontani, poi chi li regge
        db.delete(x)
        db.flush()
    for aid in toccate:
        riallinea(db, p, aid)
    if finita and not di_tratto:
        _fonte_finita(db, p)  # ciò che un'altra fonte concede ancora rinasce da quella
    else:
        allinea_specializzazioni(db, p)  # un'abilità tolta che una specializzazione concede la tiene ora lei
    if not di_tratto:
        _cambiate(db, p, toccate)
    return ids


# D386: chi deve sapere che il Master ha dato o tolto a mano abilità a un portatore (non per una concessione: quelle
# le segue app/concessioni.py). Lo registra app/eventi.py: una passiva «estende ai pet» cambia ciò che i pet ricevono.
_CAMBIATE: list[Callable[[Session, Any, set[int]], Any]] = []


def quando_cambiano(fn: Callable[[Session, Any, set[int]], Any]) -> Callable[[Session, Any, set[int]], Any]:
    """Registra `fn(db, portatore, abilita_ids)`, chiamata dopo che il Master ha dato o tolto abilità a mano."""
    if fn not in _CAMBIATE:
        _CAMBIATE.append(fn)
    return fn


def _cambiate(db: Session, p, ids: set[int]) -> None:
    for fn in list(_CAMBIATE):
        fn(db, p, ids)


def imposta(db: Session, r: PgAbilita, *, grado=_STESSO, pct=_STESSO, cicli_chiusi=_STESSO) -> PgAbilita:
    """Il Master corregge a mano grado, percentuale e cicli chiusi di un'istanza (di una riga: per un nodo fuso,
    del percorso indicato): cambiano solo i campi indicati. Il grado di una riga va da 1 a X.
    I cicli chiusi non scendono sotto quello dell'ultima specializzazione che l'istanza ha.
    **Solo un'istanza del personaggio (D81)**: il livello concesso è della fonte e si cambia nella concessione; il
    progresso si alza sull'istanza personale (`personale_di`)."""
    a = AB.per_id(db, r.abilita_id)
    if r.concessione_id is not None:
        raise IstanzaNonValida(f"«{a.voce.nome}» qui è il livello concesso da una fonte: si cambia nella concessione. Il "
                               "progresso del personaggio si alza sulla sua istanza personale.")
    _senza_crescita(a, **{k: v for k, v in (("grado", grado), ("pct", pct), ("cicli_chiusi", cicli_chiusi))
                          if v is not _STESSO})
    if grado is not _STESSO:
        r.grado = _grado(grado, x_di(a))
    if pct is not _STESSO:
        r.pct = _pct(pct)
    if cicli_chiusi is not _STESSO:
        if isinstance(cicli_chiusi, bool) or not isinstance(cicli_chiusi, int) or not 0 <= cicli_chiusi <= CICLI_MAX:
            raise IstanzaNonValida(f"I cicli chiusi sono un numero intero da 0 a {CICLI_MAX}.")
        ultimo = max((x.ciclo for x in _particolarita_di(db, [r.id]) if x.tipo == "specializzazione"), default=0)
        if cicli_chiusi < ultimo:
            raise IstanzaNonValida(f"Ha la specializzazione del ciclo {ultimo}: i cicli chiusi non possono essere meno "
                                   f"di {ultimo}. Togli prima la specializzazione.")
        r.cicli_chiusi = cicli_chiusi
    db.flush()
    if grado is not _STESSO:  # D100: arrivata a X si fonde con il nodo padroneggiato; scesa sotto X torna in apprendimento
        _riallinea_di(db, r)
    return r


# ---------------------------------------------------------------- il progresso: avanzamento, prestito, blocco, insight

def _rami_bloccati(db: Session, a: Abilita, blocchi: Mapping[int, Mapping]) -> tuple[float, Mapping | None, int | None]:
    """(moltiplicatore, blocco, id dell'abilità bloccata) per il progresso di un **ramo** (D89): il più basso fra i
    `rami` dei blocchi sulle abilità da cui `a` discende, a qualsiasi profondità. (1, None, None) = nessun effetto."""
    m, da, su = 1.0, None, None
    if blocchi and a.deriva_da_id is not None:
        for antenata in AB.catena(db, a.voce_id)[1:]:
            b = blocchi.get(antenata)
            if b is not None and b["rami"] < m:
                m, da, su = float(b["rami"]), b, antenata
    return m, da, su


def stato_progresso(db: Session, r: PgAbilita) -> dict:
    """Come matura adesso il progresso di quell'istanza del personaggio (D89): {x, altri (il grado delle sue altre
    istanze della stessa abilità, D62), concesso (il livello concesso, 0 se nessuno), blocco (quello che vale
    sull'abilità, o None), rami (il moltiplicatore che un blocco impone a questo ramo), rami_da, rami_su,
    agito (funzione: il grado a cui agisce quando l'istanza è al grado g)}.
    **Il grado a cui agisce, per il cambio**: il livello concesso se è sopra ciò che il personaggio ha da sé (il
    prestito), altrimenti il grado di questa istanza; poi il blocco lo limita. **Le altre istanze sue non contano
    come grado a cui agisce (D94)**: chi riapprende un'abilità che ha già a X matura sulla nuova istanza uno a uno,
    come la prima volta. Il cambio c'è solo quando agisce a un grado non suo: un prestito o un blocco."""
    a = AB.per_id(db, r.abilita_id)
    x = x_di(a)
    righe = gruppo(db, r)
    altri = _grado_proprio([g for g in righe if g.id != r.id], x)
    concesso = max((int(g.grado) for g in righe if g.concessione_id is not None), default=0)
    blocchi = _blocchi(db, portatore_di(db, r))
    blocco = blocchi.get(r.abilita_id)
    rami, da, su = _rami_bloccati(db, a, blocchi)
    # D521 (precisa D89 e D428): un ramo agisce al grado che eredita dagli antenati padroneggiati
    # (`grado_agito_nodo`), ma il suo progresso si calcola sul grado del ramo: l'ereditarietà non è un prestito
    # per il cambio dei pesi

    def agito(g: int) -> int:
        base = concesso if concesso > max(g, altri) else g
        return _agito(base, blocco)
    return {"x": x, "altri": altri, "concesso": concesso, "blocco": blocco, "rami": rami, "rami_da": da, "rami_su": su,
            "agito": agito}


def _n(v: float) -> str:
    return str(_pulito(v)).replace(".", ",")


def avanza(db: Session, r: PgAbilita, punti) -> dict:
    """**Il Master dà un avanzamento** a un'istanza del personaggio (D89): `punti` percentuali, come li assegna al
    tavolo. Si scrivono sull'istanza moltiplicati per il cambio fra il grado a cui il personaggio agisce e il suo
    grado reale, **ricalcolato a ogni grado raggiunto** (`progresso.avanza`):
    - in un **prestito** (livello concesso sopra il suo) il progresso è amplificato;
    - in un **blocco** (grado usabile sotto il suo) è ridotto;
    - altrimenti vale com'è: superato il 100% passa al grado dopo.
    Se l'abilità è un **ramo** di un'abilità bloccata, prima i punti si moltiplicano per `blocco_rami`: con 0
    l'avanzamento non produce nulla e `avvisi` lo dice al Master.
    **Oltre il 100% del grado X il progresso passa al percorso successivo (D93), uno a uno (D101)**: l'istanza resta
    a X, 100% («oltre X» è oltre il 100% di questa riga: di un nodo fuso ogni riga va da I a X, D100), e i punti
    assegnati che non ha usato vanno all'istanza in apprendimento della stessa abilità, o a una nuova (`oltre_x`),
    **senza cambio dei pesi**: chi li riceve avanza come se il Master li avesse dati a lui. Vale sia per
    l'avanzamento che porta l'istanza a X sia per i punti dati a un'istanza già piena. `flusso` dice dove sono
    finiti e `avvisi` lo dice al Master, che può correggere. Il livello concesso non avanza: si indica l'istanza
    personale.
    **Riapprendere matura uno a uno (D94)**: il cambio c'è solo in un prestito o in un blocco (`stato_progresso`);
    avere già la stessa abilità a X non amplifica nulla.
    Ritorna {istanza_id, punti, moltiplicatore, grado_prima, pct_prima, grado, pct, avanzo (sempre 0: nulla resta
    fuori), flusso [{istanza_id, nata, punti, grado_prima, pct_prima, grado, pct}], agito (il grado a cui agiva
    all'inizio), passi [{grado, agito, cambio, punti, pct}], avvisi [testi per il Master]}.
    (`imposta` resta la correzione a mano di grado e percentuale, senza cambio.)"""
    a = AB.per_id(db, r.abilita_id)
    nome = a.voce.nome
    if r.concessione_id is not None:
        raise IstanzaNonValida(f"«{nome}» qui è il livello concesso da una fonte: il progresso si dà all'istanza "
                               "personale del personaggio.")
    if not matura_progresso(a):
        raise IstanzaNonValida("Solo incantesimi, miracoli e skill maturano progresso.")
    if isinstance(punti, bool) or not isinstance(punti, (int, float)) or not math.isfinite(punti) or not 0 < punti <= PUNTI_MAX:
        raise IstanzaNonValida(f"L'avanzamento è un numero di punti percentuali sopra 0 (al massimo {int(PUNTI_MAX)}).")
    st = stato_progresso(db, r)
    prima = (int(r.grado), float(r.pct))
    avvisi: list[str] = []
    flusso: list[dict] = []
    dati = float(punti) * st["rami"]
    if st["rami"] < 1:
        madre = AB.per_id(db, st["rami_su"]).voce.nome
        if dati <= 0:
            avvisi.append(f"«{nome}» discende da «{madre}», bloccata da «{st['rami_da']['nome']}» con i rami fermi: "
                          f"l'avanzamento di {_n(punti)}% non produce nulla. Nulla è stato scritto.")
        else:
            avvisi.append(f"«{nome}» discende da «{madre}», bloccata da «{st['rami_da']['nome']}»: il progresso dei "
                          f"rami vale {_n(st['rami'] * 100)}%, {_n(punti)}% dati valgono {_n(dati)}%.")
    if dati > 0:
        rapporto = regole.rapporto_gradi(db)
        es = PR.avanza(r.grado, r.pct, dati, x=st["x"], rapporto=rapporto, agito=st["agito"])
        r.grado, r.pct = es.grado, es.pct
        db.flush()
        _riallinea_di(db, r)  # D100: arrivata a X si fonde con il nodo padroneggiato della stessa abilità
        passi, avanzo = es.passi, es.avanzo
        if avanzo > 0:
            # D93, D101: oltre il 100% del grado X nulla si perde, e passa uno a uno. I punti assegnati che
            # l'istanza a X non ha usato vanno all'istanza in apprendimento, o a una nuova, come dati a lei
            flusso, avanzo = oltre_x(db, portatore_di(db, r), r.abilita_id, avanzo)
            for f in flusso:
                avvisi.append(f"«{nome}» è al grado {st['x']}, 100%: {_n(f['punti'])} punti in eccesso sono passati "
                              + ("a una nuova istanza" if f["nata"] else "all'istanza che sta riapprendendo")
                              + f" (dal grado {f['grado_prima']}, {_n(f['pct_prima'])}% al grado {f['grado']}, "
                              f"{_n(f['pct'])}%). Se non va bene, correggila a mano.")
            if avanzo > 0:
                avvisi.append(f"{_n(avanzo)} punti oltre il grado {st['x']} non hanno trovato posto: non sono stati dati, "
                              "decidi tu che cosa farne.")
    else:
        passi, avanzo = [], 0.0
    return {"istanza_id": r.id, "punti": _pulito(punti), "moltiplicatore": _pulito(st["rami"]),
            "grado_prima": prima[0], "pct_prima": _pulito(prima[1]), "grado": int(r.grado), "pct": _pulito(r.pct),
            "avanzo": _pulito(avanzo), "flusso": flusso, "agito": st["agito"](prima[0]),
            "passi": [{**x, "cambio": round(x["cambio"], 4), "punti": round(x["punti"], 4), "pct": _pulito(x["pct"])}
                      for x in passi],
            "avvisi": avvisi}


def tenute(db: Session, p: Portatore, abilita_id: int) -> list[PgAbilita]:
    """Le istanze con cui il personaggio **ha già** quell'abilità di suo (D88): le sue, tranne il contenitore vuoto
    nato dal prestito (provvisoria, grado I, 0%), che non è ancora nulla. Sono righe: i percorsi fusi in un nodo
    ci sono tutti (D100); chi cerca dove mettere un progresso usa `istanza_in_apprendimento`."""
    return [r for r in personali(db, p, abilita_id) if not (r.provvisoria and senza_progresso(r))]


def grado_proprio(db: Session, p: Portatore, abilita_id: int) -> int:
    """Il grado che il personaggio ha in quell'abilità **per conto suo** (D62, senza concessioni né blocchi); 0 se
    non la ha."""
    a = AB.per_id(db, abilita_id)
    return _grado_proprio(tenute(db, p, abilita_id), x_di(a)) if a is not None else 0


def insight_su(db: Session, r: PgAbilita, grado_concesso: int, punti: float | None = None) -> PR.Avanzamento:
    """**Scrive un insight** (D88) sull'istanza personale `r`: `punti` (100 = un grado intero; vuoto = la
    regola `insight_punti`) maturati al grado ricevuto, con la funzione unica del cambio. Stesso grado → un grado;
    grado più basso → sempre meno. È l'unica eccezione alla regola per cui la percentuale la alza solo il Master
    (D66). Solo app/insight.py, che decide quando e lo registra."""
    a = AB.per_id(db, r.abilita_id)
    if r.concessione_id is not None or not matura_progresso(a):
        raise IstanzaNonValida("Un insight avanza solo l'istanza personale di un incantesimo, un miracolo o una skill.")
    if punti is None:
        punti = regole.valore(db, "insight_punti")
    g = max(1, int(grado_concesso))
    es = PR.avanza(r.grado, r.pct, punti, x=x_di(a), rapporto=regole.rapporto_gradi(db), agito=lambda _g: g)
    r.grado, r.pct = es.grado, es.pct
    db.flush()
    _riallinea_di(db, r)  # D100
    return es


def sale_a(db: Session, r: PgAbilita, grado: int, punti: float | None = None) -> PR.Avanzamento:
    """**Consegnata più in alto: si sale, e il proprio percorso diventa insight** (D91). L'istanza personale `r`, che
    è sotto il grado consegnato, va a quel grado allo 0%; poi ciò che aveva vale come avanzamento: `punti` maturati
    al suo grado di prima (senza indicarli: `progresso.punti_del_percorso`, il grado intero più la percentuale già
    maturata), con la funzione unica del cambio. Spada II 0% consegnata al V → V, 24,4%. Se così arriva a X e c'è
    già un nodo padroneggiato si fonde con lui (D100). Solo app/insight.py."""
    a = AB.per_id(db, r.abilita_id)
    if r.concessione_id is not None or not matura_progresso(a):
        raise IstanzaNonValida("Un insight avanza solo l'istanza personale di un incantesimo, un miracolo o una skill.")
    x = x_di(a)
    prima = (int(r.grado), float(r.pct))
    g = max(prima[0], min(int(grado), x))
    dati = PR.punti_del_percorso(prima[1]) if punti is None else float(punti)
    es = PR.avanza(g, 0.0, dati, x=x, rapporto=regole.rapporto_gradi(db), agito=lambda _g: prima[0])
    r.grado, r.pct = es.grado, es.pct
    if r.provvisoria:
        r.provvisoria = False  # la consegna la conferma: è sua
    db.flush()
    _riallinea_di(db, r)  # D100: salita a X si fonde con il nodo padroneggiato, se c'è
    return es


def riporta(db: Session, r: PgAbilita, grado: int, pct: float, *, tolto: bool = True) -> None:
    """Riporta un'istanza personale al grado e alla percentuale che aveva prima di un insight annullato. Solo
    app/insight.py. `tolto` = l'insight è tolto davvero (D150, D154: se l'istanza torna sotto X lo si dice a chi si è
    registrato con `quando_torna_sotto_x`); `False` quando lo si toglie solo per riscriverlo subito
    (`insight.modifica`), che lo dice alla fine."""
    r.grado, r.pct = _grado(int(grado), x_di(AB.per_id(db, r.abilita_id))), _pct(float(pct))
    db.flush()
    _riallinea_di(db, r, sotto=tolto)  # D100: se l'insight l'aveva portata a X e fusa, torna in apprendimento


# ---------------------------------------------------------------- scrittura: le particolarità

def _solo_personale(db: Session, r: PgAbilita, cosa: str) -> None:
    """D89: specializzazioni e varianti nascono solo sull'istanza personale. Sul livello concesso sono rifiutate:
    è della fonte, se ne va con lei, e non chiude cicli."""
    if r.concessione_id is not None:
        nome = AB.per_id(db, r.abilita_id).voce.nome
        raise IstanzaNonValida(f"«{nome}» qui è il livello concesso da una fonte: {cosa} nasce solo sull'istanza "
                               "personale del personaggio, che resta sua. Un livello concesso non chiude cicli.")


def _concedente(concessa_da) -> User:
    if not isinstance(concessa_da, User) or concessa_da.id is None:
        raise IstanzaNonValida("Una particolarità registra sempre chi l'ha concessa.")
    return concessa_da


def _contesto(a: Abilita, contesto_dio) -> str | None:
    testo = str(contesto_dio or "").strip()
    if not testo:
        return None
    if a.sottotipo != "miracolo":
        raise IstanzaNonValida("Il rapporto con il dio si annota solo sui miracoli.")
    if len(testo) > MAX_CONTESTO:
        raise IstanzaNonValida(f"Il rapporto con il dio: al massimo {MAX_CONTESTO} caratteri.")
    return testo


def _ticket(db: Session, ticket_id) -> int | None:
    if ticket_id is None:
        return None
    if isinstance(ticket_id, bool) or not isinstance(ticket_id, int) or db.get(Ticket, ticket_id) is None:
        raise IstanzaNonValida("La richiesta indicata non esiste.")
    return ticket_id


def _tipi_della_variante(db: Session, a: Abilita, m: Mapping | None) -> dict | None:
    """**Il tipo di danno di ciò che la variante di un miracolo aggiunge** (D200): si sceglie scrivendo la variante, fra
    i tipi ammessi dal dio del miracolo, e resta quello; un danno che non ne indica uno prende il dominio del dio,
    come nel miracolo (`abilita.mech_di_miracolo_da_salvare`). Per un incantesimo la meccanica resta com'è."""
    if a.sottotipo != "miracolo" or not m:
        return dict(m) if m else m
    from . import dei  # import locale: dei usa i servizi che usano questo modulo
    g = dei.per_id(db, a.dio_id)
    try:
        return AB.mech_di_miracolo_da_salvare(dict(m), g.dominio_id if g is not None else None, status.tipi_danno(db))
    except AB.AbilitaNonValida as e:
        raise IstanzaNonValida(str(e)) from None


def _nome_variante(db: Session, a: Abilita, p: Portatore, nome: str | None) -> str:
    """Il nome dell'abilità che la variante concede (D113: «con un nome suo»). Senza un nome scelto: «‹Abilità›:
    variante di ‹personaggio›», con un numero se c'è già."""
    nome = " ".join(str(nome or "").split())
    if nome:
        if AB.per_nome(db, "passiva", nome) is not None:
            raise IstanzaNonValida(f"Nel catalogo c'è già l'abilità passiva «{nome}»: scegli un altro nome, oppure "
                                   "concedi quella.")
        return nome[:catalogo.NOME_MAX]
    base = f"{a.voce.nome}: variante di {p.name}"[:catalogo.NOME_MAX - 6]
    for n in range(1, 1000):
        prova = base if n == 1 else f"{base} ({n})"
        if AB.per_nome(db, "passiva", prova) is None:
            return prova
    raise IstanzaNonValida("Nessun nome libero per la variante: indicane uno.")


def aggiungi_variante(db: Session, r: PgAbilita, mech: Any = None, *, concessa_da: User, contesto_dio: str | None = None,
                      ticket_id: int | None = None, abilita_id: int | None = None, nuova: Mapping | None = None,
                      nome: str | None = None) -> Particolarita:
    """Nuova **variante** dell'istanza: cambia come il personaggio usa l'abilità, prima che il ciclo si chiuda (D32).
    Una skill non ne ha; quella di un miracolo la concede solo un Master (D1). `concessa_da` è l'utente che la
    concede; `ticket_id` la richiesta approvata da cui nasce (passo 7d). Registra il grado e il ciclo in corso.
    **La variante è una fonte** (D113), come la specializzazione: concede un'abilità del catalogo, che si può dare
    anche ad altri personaggi. Una sola fra:
    - `abilita_id`: un'abilità passiva o attiva del catalogo (`concedibile`);
    - `nuova`: l'abilità da creare adesso, nella forma di «crea e concedi» della specializzazione (`nuova_valida`);
    - `mech`: ciò che la variante aggiunge alla base (effetti, interazioni, rider, etichette: `aggiunta_valida`, che
      rifiuta ogni campo che riscriverebbe la base, D1). Nasce l'abilità passiva `nome` (vuoto: «‹Abilità›: variante
      di ‹personaggio›») con quella meccanica e la condizione «usando quest'abilità o un suo discendente»: agisce
      quando agiva l'aggiunta. Anche la variante di un miracolo: l'effetto che aggiunge può usare la potenza del
      miracolo in uso (D199), e il suo tipo di danno si sceglie qui fra quelli ammessi dal dio (D200,
      `_tipi_della_variante`).
    Il personaggio riceve l'istanza dell'abilità concessa (`allinea_specializzazioni`)."""
    a = AB.per_id(db, r.abilita_id)
    chi = _concedente(concessa_da)
    _solo_personale(db, r, "una variante")
    if a.sottotipo == "skill":
        raise IstanzaNonValida("Una skill non ha varianti: sotto il grado X è uguale per tutti (D1). "
                               "Si distingue con i rami e con le specializzazioni.")
    if a.sottotipo not in CON_VARIANTI:
        raise IstanzaNonValida("Solo incantesimi e miracoli hanno varianti.")
    if a.sottotipo == "miracolo" and chi.role != "master":
        raise IstanzaNonValida("La variante di un miracolo la dona il dio: può concederla solo il Master.")
    if sum(x is not None for x in (abilita_id, nuova, mech)) != 1:
        raise IstanzaNonValida("La variante concede un'abilità: indica quella del catalogo, oppure quella da creare, "
                               "oppure ciò che aggiunge alla base (una cosa sola).")
    contesto = _contesto(a, contesto_dio)
    tk = _ticket(db, ticket_id)
    p = portatore_di(db, r)
    sua = copy.deepcopy(VUOTA)
    if abilita_id is not None:
        concessa = concedibile(db, abilita_id)
    elif nuova is not None:
        concessa = nuova_abilita(db, nuova, creata_da=chi.id)
    else:
        agg = aggiunta_valida(db, a, mech, "variante")
        passiva = _tipi_della_variante(db, a, _passiva(agg))
        try:
            concessa = AB.crea(db, "passiva", _nome_variante(db, a, p, nome), mech=passiva,
                               vale_usando_id=a.voce_id, creata_da=chi.id,
                               descrizione=f"Variante di «{a.voce.nome}» (D113): vale usando quell'abilità o un "
                                           "suo discendente.")
        except AB.AbilitaNonValida as e:
            raise IstanzaNonValida(str(e)) from None
    part = Particolarita(istanza_id=r.id, tipo="variante", mech=sua, mech_versione=AB.MECH_VERSIONE,
                         concessa_da=chi.id, grado_nascita=r.grado, ciclo=r.cicli_chiusi + 1, contesto_dio=contesto,
                         ticket_id=tk, abilita_id=concessa.voce_id if concessa is not None else None)
    db.add(part)
    db.flush()
    if concessa is not None:
        allinea_specializzazioni(db, p)
    return part


CONCESSE_DA_SPECIALIZZAZIONE = ("passiva", "attiva")  # D112: «un'abilità passiva o attiva di riferimento»
# D396: anche **un nodo dell'albero** dell'abilità che chiude il ciclo (la teoria magica di una sfera al Grado X, D392):
# una skill che deriva da lei, con i suoi gradi I–X. Si consegna una volta, come ramo del personaggio sotto l'istanza
# che chiude il ciclo, e resta sua
NODO_DELL_ALBERO = "skill"


def _puo_chiudere(db: Session, r: PgAbilita) -> Abilita:
    """L'istanza può chiudere adesso il suo ciclo (D2, D11, D62, D89)? Ritorna la sua definizione, o dice perché no."""
    a = AB.per_id(db, r.abilita_id)
    if a.sottotipo not in CON_SPECIALIZZAZIONI:
        raise IstanzaNonValida("Solo incantesimi, miracoli e skill hanno cicli e specializzazioni.")
    _solo_personale(db, r, "una specializzazione")
    x = x_di(a)
    if r.grado < x:
        raise IstanzaNonValida(f"Una specializzazione nasce solo alla chiusura di un ciclo: «{a.voce.nome}» è al grado "
                               f"{r.grado}, il ciclo si chiude al grado {x}.")
    if r.cicli_chiusi >= CICLI_MAX:
        raise IstanzaNonValida(f"«{a.voce.nome}» ha già chiuso {CICLI_MAX} cicli.")
    if _ciclo_chiuso(r, x):
        raise IstanzaNonValida(f"Questa istanza di «{a.voce.nome}» ha già chiuso il suo ciclo e ha la sua "
                               f"specializzazione: resta al grado {x}. Per un nuovo ciclo il personaggio torna ai "
                               "fondamentali (una nuova istanza).")
    return a


def concedibile(db: Session, abilita_id, *, ramo_di: Abilita | None = None) -> Abilita:
    """L'abilità del catalogo che una specializzazione può concedere (D112): **un'abilità passiva o un'abilità
    attiva**, non archiviata, oppure (D396) **un nodo dell'albero dell'abilità che chiude il ciclo** (`ramo_di`): una
    skill che deriva da lei, come «Aqua: Flusso» da Aqua (la teoria magica, D392). È l'unico controllo sull'abilità:
    che cosa fa e quando agisce lo dice lei (effetti, modificatori, costo, usi, inneschi, condizione d'uso), e nulla è
    rifiutato «perché è una specializzazione»: anche un'abilità che cambia il tetto di critico e blocco (D116)."""
    a = _definizione(db, abilita_id)
    nodo = a.sottotipo == NODO_DELL_ALBERO and ramo_di is not None and a.deriva_da_id == ramo_di.voce_id
    if a.sottotipo not in CONCESSE_DA_SPECIALIZZAZIONE and not nodo:
        dove = f" o un ramo di «{ramo_di.voce.nome}» (una skill che ne deriva)" if ramo_di is not None else ""
        raise IstanzaNonValida(f"Una specializzazione concede un'abilità passiva o un'abilità attiva del catalogo{dove}: "
                               f"«{a.voce.nome}» è {AB.NOMI_TIPI.get(a.sottotipo, a.sottotipo).lower()}"
                               + (" e non deriva da lei." if a.sottotipo == NODO_DELL_ALBERO and ramo_di is not None
                                  else "."))
    if a.voce.stato == "archiviata":
        raise IstanzaNonValida(f"«{a.voce.nome}» è archiviata: riportala nel catalogo prima di concederla.")
    return a


def fonti_specializzazione(db: Session, particolarita_ids: Iterable[int]) -> dict[int, dict]:
    """{id della specializzazione: da dove viene l'abilità che concede}, nella forma di `concessioni.provenienza`
    (D112: la specializzazione è una fonte): {concessione_id (vuoto), fonte_id (vuoto: non è una voce del catalogo),
    fonte («Specializzazione di Dardo Arcano, ciclo 1»), fonte_tipo `specializzazione`, vincolata (vero),
    particolarita_id, nodo_abilita_id, nodo_istanza_id, ciclo}."""
    ids = [i for i in particolarita_ids if i is not None]
    if not ids:
        return {}
    from .models import Voce
    q = (select(Particolarita.id, Particolarita.tipo, Particolarita.ciclo, PgAbilita.id, PgAbilita.abilita_id, Voce.nome)
         .join(PgAbilita, PgAbilita.id == Particolarita.istanza_id).join(Voce, Voce.id == PgAbilita.abilita_id)
         .where(Particolarita.id.in_(ids)))
    # D113: anche la variante è una fonte, con la stessa forma
    return {pid: {"concessione_id": None, "fonte_id": None,
                  "fonte": f"Specializzazione di {nome}, ciclo {ciclo}" if tipo == "specializzazione"
                  else f"Variante di {nome}",
                  "fonte_tipo": tipo, "vincolata": True, "particolarita_id": pid,
                  "nodo_abilita_id": aid, "nodo_istanza_id": iid, "ciclo": ciclo}
            for pid, tipo, ciclo, iid, aid, nome in db.execute(q)}


def specializzazioni_di(db: Session, p: Portatore) -> list[Particolarita]:
    """Le particolarità del portatore che concedono un'abilità del catalogo (di tutte le sue istanze), dalla più
    vecchia: le specializzazioni (D112) e le varianti (D113). Sono fonti, con la stessa regola."""
    return [x for x in _particolarita_di(db, [r.id for r in _righe(db, p)]) if x.abilita_id is not None]


def allinea_specializzazioni(db: Session, p: Portatore) -> list[PgAbilita]:
    """**Il solo punto che crea le istanze concesse da una specializzazione** (`pg_abilita.particolarita_id`, D112).
    È la regola delle concessioni vincolate (`concessioni.allinea`), per questa fonte:
    - un'abilità concessa da una specializzazione che il portatore **non ha** nasce come istanza tenuta da quella
      specializzazione, al grado I (un'abilità passiva o attiva non ha gradi);
    - un'abilità che **ha già** (di suo, per una concessione, per un'altra specializzazione) non nasce una seconda
      volta: di una passiva o di un'attiva si ha una sola istanza. Due fonti, la stessa abilità: l'istanza è una, e
      la tiene la fonte più vecchia;
    - un'istanza tenuta da una specializzazione che non concede quell'abilità si toglie.
    È idempotente. Va chiamata quando una specializzazione nasce o sparisce, e quando un'istanza di
    un'abilità passiva o attiva se ne va (un'altra fonte che la teneva è finita). Ritorna le istanze nate."""
    if p is None:
        return []
    spec = specializzazioni_di(db, p)
    volute = {x.id: x.abilita_id for x in spec}
    for r in _righe(db, p):
        if r.particolarita_id is not None and volute.get(r.particolarita_id) != r.abilita_id:
            db.delete(r)
    db.flush()
    nate: list[PgAbilita] = []
    for x in spec:
        if x.abilita_id is None or istanze_di(db, p, x.abilita_id):
            continue
        a = AB.per_id(db, x.abilita_id)
        if a is not None and matura_progresso(a):  # D396: un nodo dell'albero si consegna una volta (`specializza`)
            continue
        r = PgAbilita(**chiave_di(p), abilita_id=x.abilita_id, grado=1, pct=0.0, acquisita_at=_ora(),
                      particolarita_id=x.id)
        db.add(r)
        db.flush()
        nate.append(r)
    return nate


def _fonte_finita(db: Session, p: Portatore) -> None:
    """Una fonte che teneva in vita un'istanza è finita (una specializzazione tolta): se un'altra fonte
    concede ancora quell'abilità, l'istanza rinasce da lei. Prima le concessioni vincolate del catalogo
    (`concessioni.allinea`), poi le altre specializzazioni."""
    from . import concessioni  # import locale: concessioni usa questo modulo
    concessioni.allinea(db, p)
    allinea_specializzazioni(db, p)


def _togli_particolarita(db: Session, part: Particolarita) -> bool:
    """Toglie la riga di una particolarità. Con una specializzazione se ne va **l'istanza che lei teneva in vita**
    (D112). Ritorna vero se un'istanza è stata tolta: chi chiama fa poi rinascere ciò che un'altra fonte concede
    ancora (`_fonte_finita`)."""
    tenute = list(db.scalars(select(PgAbilita).where(PgAbilita.particolarita_id == part.id)))
    for x in tenute:
        db.delete(x)
    db.flush()
    db.delete(part)
    db.flush()
    return bool(tenute)


def _firma(db: Session, p: Portatore, maestria: Abilita, dono: Abilita, *, creata_da: int | None) -> Abilita:
    """D698: la passiva che mette `dono` in ogni oggetto in cui `p` usa quella maestria."""
    return AB.crea(db, "passiva", AB.nome_libero(db, "passiva", f"Firma di {p.name}: {dono.voce.nome}"),
                   descrizione=f"Gli oggetti in cui {p.name} usa «{maestria.voce.nome}» hanno «{dono.voce.nome}».",
                   vale_usando_id=maestria.voce_id, dona_id=dono.voce_id, creata_da=creata_da)


def specializza(db: Session, r: PgAbilita, abilita_id: int, *, concessa_da: User, contesto_dio: str | None = None,
                ticket_id: int | None = None) -> Particolarita:
    """Nuova **specializzazione** (D2, D32, D112): alla chiusura di un ciclo il personaggio riceve **un'abilità del
    catalogo**, passiva o attiva (`abilita_id`). La specializzazione è la fonte che la concede: non contiene né
    effetti né modificatori. Vale solo con l'istanza al grado X della sua definizione o oltre (X = 10 se non
    indicato, D11). **Nascendo chiude il ciclo**: i cicli chiusi crescono di uno e **l'istanza resta al grado X**,
    padroneggiata per sempre (D62). Un'istanza chiude un ciclo solo: per la specializzazione successiva si torna ai
    fondamentali (`riapprendi`). Registra il grado a cui è nata e il ciclo che ha chiuso.
    **La maestria in una promessa (D698)**: ciò che si sceglie passa agli oggetti: al personaggio va la sua firma
    (`_firma`), la passiva che lo mette in ogni opera con quella promessa.
    Il personaggio riceve l'istanza dell'abilità concessa (`allinea_specializzazioni`). **Se la ha già non nasce una
    seconda volta**, come per ogni altra fonte: la specializzazione nasce lo stesso e il ciclo si chiude.
    **Un nodo dell'albero (D396)**: se l'abilità concessa è una skill che deriva da quella del ciclo (la teoria magica
    di una sfera, D392), nasce **una volta**, come ramo del personaggio sotto l'istanza che chiude il ciclo, al grado I
    (`dai`, come un'evoluzione accettata): ha i suoi gradi e vale come il ramo di quel ciclo (un ramo per ciclo, D2).
    D429 (l'autore, 05/12, corregge 5151): se la specializzazione si toglie, il nodo va via con lei
    (`rimuovi_particolarita`)."""
    a = _puo_chiudere(db, r)
    chi = _concedente(concessa_da)
    p = portatore_di(db, r)
    data = concedibile(db, abilita_id, ramo_di=a)
    nodo = matura_progresso(data)  # D396: un nodo dell'albero, con i suoi gradi
    if not nodo and data.dona_id is None and AB.promessa_di(db, a.voce_id) is not None:
        data = _firma(db, p, a, data, creata_da=chi.id)  # D698: è dell'opera, non di chi la fa
    gia = data.voce_id in {x.abilita_id for x in specializzazioni_di(db, p)}  # D527: un altro ciclo l'ha già data
    if nodo and not gia and rami_liberi(r, x_di(a), len(_figli(db, r))) <= 0:
        raise IstanzaNonValida(f"Questa istanza di «{a.voce.nome}» ha già aperto il suo ramo in questo ciclo: un ramo "
                               "per ciclo (D2). La specializzazione può concedere un'abilità passiva o attiva.")
    part = Particolarita(istanza_id=r.id, tipo="specializzazione", mech=copy.deepcopy(VUOTA),
                         mech_versione=AB.MECH_VERSIONE, concessa_da=chi.id, grado_nascita=r.grado,
                         ciclo=r.cicli_chiusi + 1, contesto_dio=_contesto(a, contesto_dio),
                         ticket_id=_ticket(db, ticket_id), abilita_id=data.voce_id)
    db.add(part)
    db.flush()
    r.cicli_chiusi += 1  # D62: il grado non torna a I e la percentuale non si azzera
    db.flush()
    if nodo and not personali(db, p, data.voce_id):
        # D396: il nodo nasce sotto l'istanza che chiude il ciclo, al grado I, ed è del personaggio: sale con i suoi
        # gradi come ogni ramo (il Master concede gli avanzamenti, D392)
        dai(db, p, data.voce_id, madre_id=r.id)
    allinea_specializzazioni(db, p)
    if gia:
        # D527: ciò che la seconda chiusura non può dare due volte diventa un insight (D88): un grado intero sul ramo
        # concesso o, se è un'abilità senza gradi, sul percorso nuovo dell'abilità che ha chiuso il ciclo
        from . import insight  # import locale: insight usa questo modulo
        insight.ricevuta(db, p, concessione_id=None, abilita_id=data.voce_id if nodo else a.voce_id, grado=1,
                         fonte=f"la chiusura di un ciclo di «{a.voce.nome}»")
    return part


# oltre a tipo, nome, mech, modificatori. D121: `dati` (il dato dei comportamenti); D120, D122: `aggiunte`, `eccezioni`
CAMPI_NUOVA = ("descrizione", "alias", "flags", "efficacia", "vale_usando_id", "dati", "aggiunte", "eccezioni", "rarita_id",
               "dona_id", *AB.INFLUSSO)


def nuova_valida(db: Session, nuova: Any, *, ramo_di: Abilita | None = None) -> dict:
    """I dati di un'abilità **da creare alla chiusura di un ciclo** (D112, «crea e concedi»), controllati senza
    scrivere nulla. È **lo stesso corpo con cui si crea un'abilità dal catalogo** (`POST /api/abilita`): {tipo
    (`passiva` o `attiva`), nome, descrizione, mech (riferimenti), modificatori [righe], vale_usando_id, flags,
    alias, efficacia}; i campi che sono di altri tipi di abilità (dio, sfere, potenza…), se arrivano vuoti, si
    ignorano. Serve alle richieste, che li tengono nel contenuto finché il Master non decide. I controlli veri li fa
    il catalogo quando l'abilità nasce (`nuova_abilita`); qui si anticipano quelli che si possono dire subito: il
    tipo, il nome libero, la meccanica, le righe.
    **D396**: con `ramo_di` (l'abilità che chiude il ciclo) il tipo può essere anche `skill`: un nodo del suo albero,
    che deriva da lei (la teoria magica di una sfera, D392). Una skill non porta righe, flag né condizione d'uso."""
    if not isinstance(nuova, Mapping):
        raise IstanzaNonValida("L'abilità da creare: un oggetto con nome, tipo e ciò che fa.")
    tipo = nuova.get("tipo") or "passiva"
    nodo = tipo == NODO_DELL_ALBERO and ramo_di is not None
    if tipo not in CONCESSE_DA_SPECIALIZZAZIONE and not nodo:
        raise IstanzaNonValida("Una specializzazione concede un'abilità passiva o un'abilità attiva: il tipo è "
                               "«passiva» oppure «attiva»" + (", oppure «skill» (un nodo dell'albero)." if ramo_di is not None
                                                             else "."))
    if nodo and (nuova.get("modificatori") or nuova.get("flags") or nuova.get("vale_usando_id") is not None
                 or nuova.get("dati") or nuova.get("aggiunte") or nuova.get("eccezioni")):
        raise IstanzaNonValida("Un nodo dell'albero è una skill: non porta modificatori, comportamenti né una "
                               "condizione d'uso (li porta un'abilità passiva).")
    nome = str(nuova.get("nome") or "").strip()
    if len(nome) < 2:
        raise IstanzaNonValida("L'abilità da creare ha bisogno di un nome.")
    if AB.per_nome(db, tipo, nome) is not None:
        raise IstanzaNonValida(f"Nel catalogo c'è già «{nome}»: se è l'abilità giusta sceglila dall'elenco, altrimenti "
                               "cambia nome.")
    usando = nuova.get("vale_usando_id")
    if usando is not None:
        if tipo != "passiva":
            raise IstanzaNonValida("La condizione «vale usando» è solo di un'abilità passiva.")
        u = AB.per_id(db, usando) if isinstance(usando, int) and not isinstance(usando, bool) else None
        if u is None:
            raise IstanzaNonValida("«Vale usando»: l'abilità indicata non è nel catalogo.")
        if u.sottotipo == "passiva":
            raise IstanzaNonValida(f"«Vale usando»: «{u.voce.nome}» è un'abilità passiva, e una passiva non si usa.")
    try:
        mech = AB.mech_da_nomi(db, nuova.get("mech"), tipo)
        righe = MOD.valide_per_nuova(db, nuova.get("modificatori"), tipo)
        AB.valida_passiva_status(db, tipo, nuova.get("flags"), nuova.get("dati"), nuova.get("aggiunte"),
                                 nuova.get("eccezioni"))  # D121: un comportamento non arriva senza il suo dato
    except (AB.AbilitaNonValida, MOD.ModificatoreNonValido) as e:
        raise IstanzaNonValida(str(e)) from None
    return {**{k: nuova[k] for k in CAMPI_NUOVA if nuova.get(k) is not None},
            "nome": nome, "descrizione": str(nuova.get("descrizione") or ""), "tipo": tipo, "mech": mech,
            "modificatori": righe, "vale_usando_id": usando,
            **({"deriva_da_id": ramo_di.voce_id, "categoria_id": ramo_di.categoria_id} if nodo else {})}


def nuova_abilita(db: Session, nuova: Mapping, *, creata_da: int | None = None,
                  ramo_di: Abilita | None = None) -> Abilita:
    """Crea nel catalogo l'abilità descritta da `nuova` (la forma di `nuova_valida`), con i suoi modificatori, come
    la crea `POST /api/abilita`. È un'abilità del catalogo come ogni altra: da qui in poi si corregge da Mondo →
    Abilità. Con `ramo_di` può essere un nodo del suo albero (D396): una skill che deriva da lei, nella sua categoria."""
    dati = nuova_valida(db, nuova, ramo_di=ramo_di)
    try:
        a = AB.crea(db, dati["tipo"], dati["nome"], mech=dati["mech"], creata_da=creata_da,
                    **{k: dati[k] for k in (*CAMPI_NUOVA, "deriva_da_id", "categoria_id") if dati.get(k) is not None})
        if dati["modificatori"]:
            MOD.imposta_di_voce(db, a.voce_id, [{k: v for k, v in m.items() if k != "id"} for m in dati["modificatori"]])
    except (AB.AbilitaNonValida, MOD.ModificatoreNonValido) as e:
        raise IstanzaNonValida(str(e)) from None
    return a


def specializza_con_nuova(db: Session, r: PgAbilita, nuova: Mapping, *, concessa_da: User,
                          contesto_dio: str | None = None, ticket_id: int | None = None) -> Particolarita:
    """**Crea e concedi, in un gesto** (D112): l'abilità nasce nel catalogo (`nuova_abilita`) e la specializzazione
    la concede (`specializza`), nella stessa transazione. Se il ciclo non si può chiudere non nasce nulla."""
    madre = _puo_chiudere(db, r)
    chi = _concedente(concessa_da)
    if nuova.get("vale_usando_id") == madre.voce_id and nuova.get("dona_id") is None \
            and AB.promessa_di(db, madre.voce_id) is not None:
        nuova = {**nuova, "vale_usando_id": None}  # D698: vale per chi porta l'oggetto, che quella maestria non la usa
    a = nuova_abilita(db, nuova, creata_da=chi.id, ramo_di=madre)
    return specializza(db, r, a.voce_id, concessa_da=concessa_da, contesto_dio=contesto_dio, ticket_id=ticket_id)


def modifica_particolarita(db: Session, part: Particolarita, *, mech=_STESSO, contesto_dio=_STESSO) -> Particolarita:
    """Corregge una **variante**: ciò che aggiunge (`mech`) e la nota sul dio. Tipo, grado e ciclo di nascita e chi
    l'ha concessa non cambiano: sono la sua storia.
    **Una specializzazione non si corregge: si toglie** (`rimuovi_particolarita`) e, se serve, si rifà. Ciò che fa è
    l'abilità che concede, e quella si corregge nel catalogo."""
    if part.tipo == "variante" and part.abilita_id is not None and mech is not _STESSO:
        raise IstanzaNonValida("Questa variante concede un'abilità del catalogo (D113): ciò che fa si corregge da Mondo → "
                               "Abilità; per concederne un'altra, togli la variante.")
    if part.tipo != "variante":
        raise IstanzaNonValida("Una specializzazione non si corregge: non ha effetti propri, concede un'abilità del "
                               "catalogo. L'abilità si corregge da Mondo → Abilità; per concederne un'altra, togli la "
                               "specializzazione.")
    a = AB.per_id(db, istanza_di(db, part).abilita_id)
    if mech is not _STESSO:
        part.mech = aggiunta_valida(db, a, mech, part.tipo)
        part.mech_versione = AB.MECH_VERSIONE
    if contesto_dio is not _STESSO:
        part.contesto_dio = _contesto(a, contesto_dio)
    db.flush()
    return part


def nodo_della_specializzazione(db: Session, part: Particolarita) -> list[PgAbilita]:
    """**Il nodo che la specializzazione ha fatto nascere** (D396, D429): un'abilità che matura progresso, concessa da
    una specializzazione, è l'istanza personale di quell'abilità che sta sotto l'istanza che ha chiuso il ciclo (un
    percorso della stessa voce, D100). Le istanze di quella abilità altrove nell'albero non sono sue."""
    if part.tipo != "specializzazione" or part.abilita_id is None:
        return []
    a = db.get(Abilita, part.abilita_id)
    if a is None or not matura_progresso(a):
        return []
    madre = istanza_di(db, part)
    madri = {x.id for x in percorsi(db, madre)} | {madre.id}
    return list(db.scalars(select(PgAbilita).where(PgAbilita.parent_id.in_(madri),
                                                   PgAbilita.abilita_id == part.abilita_id,
                                                   PgAbilita.concessione_id.is_(None),
                                                   PgAbilita.particolarita_id.is_(None)).order_by(PgAbilita.id)))


def rimuovi_particolarita(db: Session, part: Particolarita) -> None:
    """Toglie una particolarità. Grado e cicli chiusi dell'istanza restano come sono: li corregge il Master, se serve.
    Con una specializzazione se ne va l'istanza dell'abilità che lei teneva in vita (D112); se un'altra fonte la
    concede ancora, rinasce da quella. **D429 (l'autore, 05/12)**: se la specializzazione aveva fatto nascere un nodo
    dell'albero (`nodo_della_specializzazione`), il nodo va via con lei, con i suoi rami."""
    p = portatore_di(db, istanza_di(db, part))
    nodi = nodo_della_specializzazione(db, part)
    tolta = _togli_particolarita(db, part)
    for n in nodi:
        if db.get(PgAbilita, n.id) is not None:
            rimuovi(db, n, con_rami=True)
    if tolta or nodi:
        _fonte_finita(db, p)
