"""Status: tabelle `status` e `status_combinazione` (passo 6 della migrazione a entità, docs/migrazione/SCHEMA.md
§3.6; D4, D12). Le istanze addosso ai portatori (`status_istanza`) le legge e le scrive app/status_istanze.py.

È il solo modulo che legge e scrive le due tabelle. Al resto del programma dà:
- le **definizioni** degli status come semplici dict (`definizioni`), con i flag e i campi ereditati da quello da cui
  derivano;
- la **tabella per il motore** (`per_scontro`): il motore di combattimento non tocca il database, lavora su questa
  copia che sta nello stato dello scontro (come `codici_risorse` per le risorse);
- gli status nella forma che l'editor delle meccaniche riceve da sempre (`per_forgia`);
- le regole di combinazione e la richiesta di decisione `combinazione_status` (D12, D13);
- le **durate** (D15): si contano in secondi, in combattimento si mostrano in turni; `passa` è l'unica funzione che le
  fa scalare, usata sia dal motore a fine turno sia da `avanza_tempo` fuori dagli scontri.

Regole:
- **niente status liberi** (D4): uno status nasce solo con `crea`, un atto deliberato del Master. Nessun'altra via
  aggiunge una voce al catalogo, nemmeno un nome scritto in una meccanica. **D356**: il Master lo crea anche dall'editor
  delle meccaniche («+ Crea»), con il solo nome e la polarità: nasce **abbozzo** (`crea(abbozzo=True)`, D6) e
  diventa definito quando il Master lo cura nel suo editor (`modifica`);
- nel programma uno status si indica con il suo id. Il **nome** è solo ciò che le meccaniche salvate e le API
  scrivono: diventa un id in un punto solo, `risolvi`. Un nome che non è nel catalogo resta un'etichetta senza
  meccanica, come prima del passo 6, e non diventa mai una voce;
- un derivato è anche il suo genitore: la catena dei `parent_id` si risale con una sola funzione, `catena_di`;
- **lo status agisce in proprio (D113)**: ciò che succede da solo a chi lo porta sta sullo status. I comportamenti
  («salta il turno», «assorbe danni») sono flag della voce (app/catalogo.py), i numeri («−10% a ogni statistica»)
  righe di `modificatore` (app/modificatori.py); un derivato eredita gli uni e le altre. Uno status può **anche**
  concedere abilità (D81, D113 §1: «Campione degli Dei» concede «Smite»), con le regole di ogni concessione
  (app/concessioni.py): ciò che concede è del personaggio, non dello status, e non entra nella sua definizione. Il
  motore riceve la tabella con `flags` e `modificatori` di ogni status e non guarda mai il nome;
- il tipo di danno predefinito di uno status è un riferimento (D41, app/tipi_danno.py): un tipo di sistema oppure la
  voce da cui nasce. Uno status che indica se stesso è un tipo di danno (Veleno). Qui si compone anche la tabella di
  tutti i tipi di danno del catalogo (`tipi_danno`), che il motore riceve insieme agli status;
- **la regola di ramo (D122)**: niente categorie. Se due status possono stare insieme sullo stesso portatore lo
  decide il ramo da cui entrambi discendono (`unibile` del primo antenato comune; un capostipite che non dichiara
  nulla vale «no»), con la priorità e l'eccezione «si unisce comunque». È una funzione sola, `regola_di_ramo`, che il
  motore chiama ovunque uno status venga applicato. Uno status può avere più genitori (`status_genitore`): il primo
  è `parent_id`, gli altri si leggono con `genitori`.
"""
from __future__ import annotations

import logging
import random
from typing import Callable, Iterable, Mapping

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import applicazione as AP
from . import catalogo, decisioni, dei, etichette, memo, sfere
from . import modificatori as MOD
from . import tipi_danno as TD
from . import rules
from .models import (_POLARITA_STATUS, Status, StatusAllaScadenza, StatusCombinazione, StatusGenitore, Ticket, User,
                     VoceAlias)

log = logging.getLogger("statisfy.status")

POLARITA = _POLARITA_STATUS
TIPO_DECISIONE = "combinazione_status"
# ciò che di una riga di `modificatore` viaggia con la definizione nello stato di uno scontro
MOD_CAMPI = ("id", "bersaglio_tipo", "statistica_id", "risorsa_id", "derivata", "parametro", "abilita_id", "tipo", "valore",
             "fattore_intensita")  # D395: il fattore dell'intensità di una riga senza valore
# D122: la regola di ramo ha priorità 1; un capostipite che non dichiara la sua priorità ha 1
PRIORITA_REGOLA = 1
PRIORITA_RADICE = 1

# Ciò che l'editor delle meccaniche elenca e che il combattente porta sull'istanza (`mod`), nell'ordine mostrato da
# sempre: i **comportamenti** (`catalogo.COMPORTAMENTI`) e i due flag `si_rompe_*`, che dicono quando lo status finisce.
MODIFICATORI = (
    "salta_turno", "si_rompe_colpito", "si_rompe_agisce", "immobilizzato", "silenzio", "disarmo", "provocazione",
    "charme", "confuso", "non_bersagliabile", "invulnerabile", "marchio", "vulnerabilita", "resistenza", "anti_cura",
    "danno_bonus", "furto_vita", "riflesso", "scudo", "salvavita", "legame", "azioni_extra", "reazioni_extra",
    "lanci_doppi", "stat_mod", "non_ostile", "rivelato", "tick_danno", "tick_cura")
# Passo 8: «potenza dei miracoli» non è più un flag. Uno status agisce sulla potenza, su una statistica, su una derivata
# o sul massimo di una risorsa con le righe di `modificatore` (app/modificatori.py), che il motore riceve con la
# definizione (`modificatori`) e passa alla funzione unica di calcolo (app/calcolo.py).
# Flag di uno status che non sono modificatori: il motore li legge sulla definizione.
# `rimosso_dal_riposo` (D56): il riposo del gruppo toglie lo status. Nessuno status di partenza lo ha.
# `avvisa_scadenza` (passo 9, D9): quando un'istanza a tempo finisce il Master riceve un avviso (app/status_istanze.py).
# `non_dissolvibile` (D342, revisione 0073): un «dissolvi» generico non lo toglie; vale anche ereditato (la
# definizione ha `dispellabile` falso). `maledizione` (D341): lo status è una maledizione (app/maledizioni.py).
# `legame_permanente` (D344, revisione 0074): lo status lega un esemplare al PG che lo ha applicato (app/famigli.py).
# D391: `backlash_<fascia>` = lo status che il motore applica a chi lancia quando il backlash avviene, per fascia.
# `fermo_nel_tempo` (D471, revisione 0108): chi lo porta non vive tempo (app/presenti.py); lo status di base del flag
# è quello che il Master concede con un clic e che arriva da sé oltre lo scarto massimo.
# `privo_di_sensi` (D506, revisione 0121): lo status di base del flag è quello che il motore applica a chi, colpito
# «per stordire», arriva a 0 (engine.stordisce): resta vivo a 0 HP; alla chiusura parte «catturato».
FLAG_FASCE_BACKLASH = tuple(rules.FLAG_FASCIA + k for k in rules.BACKLASH_FASCE)
FLAG_INTERNI = ("invisibilita", "valore_negativo", "termina_con_scontro", "persiste_alla_morte", "malus_morte",
                "bonus_morte", "rimosso_dal_riposo", "avvisa_scadenza", "non_dissolvibile", "maledizione",
                "legame_permanente", "fermo_nel_tempo", "privo_di_sensi", *FLAG_FASCE_BACKLASH)
FLAG_STATUS = MODIFICATORI + FLAG_INTERNI
# I comportamenti (D112, D113): flag che dicono che cosa succede a chi porta lo status (o a chi possiede un'abilità
# passiva che ne porta uno). L'editor degli status li mostra a parte dagli altri flag (`flags[].modificatore`).
COMPORTAMENTI = catalogo.COMPORTAMENTI
# Gli status che il motore applica da solo (scudo, salvavita, legame, danno riflesso, rivela, modifica di una
# statistica) si trovano dal flag: è lo «status di base» di quel flag, cioè la prima definizione senza genitore che
# lo ha fra i suoi.
# `malus_morte` e `bonus_morte` (D50): i due status che la morte di un PG applica dopo la pulizia.
# D391: le fasce del backlash (`FLAG_FASCE_BACKLASH`): lo status di base del flag è quello che il lancio applica.
FLAG_DI_BASE = ("scudo", "salvavita", "legame", "riflesso", "rivelato", "stat_mod", "malus_morte", "bonus_morte",
                "fermo_nel_tempo", "privo_di_sensi", *FLAG_FASCE_BACKLASH)

# Valori di partenza del catalogo, per i DB di sviluppo e di test ricreati da zero: gli stessi che la revisione 0008
# scrive nei DB esistenti. È l'elenco che fino al passo 5 stava in status_catalog.py (STATUS), copiato com'era: qui è
# un dato di partenza, non un riferimento del programma. `mod` = i flag; `tipo` = il tipo di danno predefinito,
# scritto con il nome di sempre: diventa un riferimento alla nascita (D41: lo status stesso, una sfera, un tipo di sistema);
# `negativo` = il flag `valore_negativo`; `diventa` = il nome dello status in cui si trasforma alla soglia.
# Passo 6c-2: «Bagnato» (D42), i due status della morte (D50) e, in `SEED_DURATE` e `SEED_AGGIUNTE`, le durate
# suggerite (D47, valori provvisori che il Master corregge dall'editor) e i flag `termina_con_scontro` (D51) e
# `persiste_alla_morte` (D50): gli stessi che la revisione 0011 scrive nei DB esistenti.
SEED_STATUS = {
    # Danno nel tempo e cure nel tempo
    "Veleno": {"polarita": "cattivo", "stack_max": 10, "mod": {"tick_danno": True}, "tipo": "Veleno",
               "desc": "Danno a inizio turno per ogni stack."},
    "Bruciatura": {"polarita": "cattivo", "stack_max": 5, "mod": {"tick_danno": True}, "tipo": "Ignis",
                   "desc": "Danno da fuoco a inizio turno."},
    "Sanguinamento": {"polarita": "cattivo", "stack_max": 10, "mod": {"tick_danno": True}, "tipo": "fisico",
                      "desc": "Danno fisico a inizio turno."},
    "Rigenerazione": {"polarita": "buono", "stack_max": 5, "mod": {"tick_cura": True},
                      "desc": "Cura a inizio turno."},
    # Stack a soglia
    "Gelo": {"polarita": "cattivo", "stack_max": 3, "soglia": 3, "diventa": "Congelato", "desc": "A 3 stack: Congelato."},
    "Congelato": {"polarita": "cattivo", "mod": {"salta_turno": True}, "desc": "Salta il turno."},
    # Controllo
    "Stordito": {"polarita": "cattivo", "mod": {"salta_turno": True}, "desc": "Salta il turno."},
    "Sonno": {"polarita": "cattivo", "mod": {"salta_turno": True, "si_rompe_colpito": True},
              "desc": "Salta il turno; si sveglia se colpito."},
    "Immobilizzato": {"polarita": "cattivo", "mod": {"immobilizzato": True},
                      "desc": "Non si muove e non schiva, ma può agire."},
    "Silenzio": {"polarita": "cattivo", "mod": {"silenzio": True}, "desc": "Niente incantesimi né miracoli."},
    "Disarmato": {"polarita": "cattivo", "mod": {"disarmo": True}, "desc": "Niente attacchi con le armi."},
    "Provocato": {"polarita": "cattivo", "mod": {"provocazione": True}, "desc": "Deve colpire chi l'ha provocato."},
    "Charme": {"polarita": "cattivo", "mod": {"charme": True}, "desc": "Attacca i propri alleati."},
    "Confuso": {"polarita": "cattivo", "mod": {"confuso": True}, "desc": "Bersagli a caso."},
    "Invisibile": {"polarita": "buono", "mod": {"non_bersagliabile": True, "si_rompe_agisce": True},
                   "desc": "Non bersagliabile finché non agisce."},
    "Inafferrabile": {"polarita": "buono", "mod": {"non_bersagliabile": True}, "desc": "Non bersagliabile."},
    "Rivelato": {"polarita": "cattivo", "mod": {"rivelato": True}, "desc": "Non può diventare invisibile."},
    "Invulnerabile": {"polarita": "buono", "mod": {"invulnerabile": True}, "desc": "Nessun danno."},
    "Neutrale": {"polarita": "buono", "mod": {"non_ostile": True}, "desc": "Non attacca per primo."},
    # Modificatori del danno
    "Marchio": {"polarita": "cattivo", "mod": {"marchio": True}, "desc": "+valore% danni subiti."},
    "Vulnerabile": {"polarita": "cattivo", "mod": {"vulnerabilita": True}, "desc": "+valore% danni del tipo."},
    "Resistente": {"polarita": "buono", "mod": {"resistenza": True}, "desc": "−valore% danni del tipo."},
    "Ferita grave": {"polarita": "cattivo", "mod": {"anti_cura": True}, "desc": "Cure ricevute −valore%."},
    "Potenziato": {"polarita": "buono", "mod": {"danno_bonus": True}, "desc": "+valore% danni inflitti."},
    "Indebolito": {"polarita": "cattivo", "mod": {"danno_bonus": True}, "negativo": True,
                   "desc": "−valore% danni inflitti."},
    "Furto di vita": {"polarita": "buono", "mod": {"furto_vita": True}, "desc": "Cura del valore% del danno inflitto."},
    "Spine": {"polarita": "buono", "mod": {"riflesso": True}, "desc": "Restituisce il valore% del danno subito."},
    "Scudo": {"polarita": "buono", "mod": {"scudo": True}, "desc": "Assorbe danni."},
    "Salvavita": {"polarita": "buono", "mod": {"salvavita": True}, "desc": "Resta a 1 HP invece di morire."},
    "Legame": {"polarita": "buono", "mod": {"legame": True}, "desc": "Parte del danno passa a chi l'ha creato."},
    # Economia delle azioni
    "Azione extra": {"polarita": "buono", "mod": {"azioni_extra": True}, "desc": "+valore azioni principali."},
    "Reazione extra": {"polarita": "buono", "mod": {"reazioni_extra": True}, "desc": "+valore reazioni."},
    "Lancio doppio": {"polarita": "buono", "mod": {"lanci_doppi": True}, "desc": "Due incantesimi con un'azione."},
    # Generici
    "Modifica": {"polarita": "buono", "mod": {"stat_mod": True}, "desc": "Statistica modificata."},
    "Forma": {"polarita": "buono", "mod": {}, "desc": "Trasformazione o postura."},
    # Passo 6c-2
    "Bagnato": {"polarita": "cattivo", "mod": {}, "desc": "Fradicio. Nessun effetto proprio: conta per le combinazioni."},
    # D57 (passo 6c-3, revisione 0012): il malus non ha un limite di stack, una seconda morte lo somma
    "Debolezza post-mortem": {"polarita": "cattivo", "mod": {}, "dispellabile": False,
                              "desc": "−10% a tutte le statistiche."},
    "Slancio di rinascita": {"polarita": "buono", "mod": {}, "stack_max": 1, "dispellabile": False,
                             "desc": "+50% EXP."},
}
# Ciò che il motore riconosceva dal nome e che ora è un dato della definizione (D4): l'Invisibile che non si applica
# a chi è rivelato. D122: «Forma» dichiara `unibile` = no (le forme che ne derivano si escludono: arrivato il Drago,
# il Lupo si toglie), come la scrive la revisione 0042.
SEED_AGGIUNTE = {"Invisibile": {"flags": ["invisibilita"]}, "Forma": {"unibile": False},
                 # D51: hanno senso solo fra i due combattenti che li hanno creati
                 "Legame": {"flags": ["termina_con_scontro"]}, "Provocato": {"flags": ["termina_con_scontro"]},
                 # D50: la penalità e il bonus della morte; una seconda morte non li cancella
                 "Debolezza post-mortem": {"flags": ["malus_morte", "persiste_alla_morte"]},
                 "Slancio di rinascita": {"flags": ["bonus_morte", "persiste_alla_morte"]},
                 # D128: il danno riflesso ha un tipo. Valore di partenza (D26), come lo scrive la revisione 0044
                 "Spine": {"tipo": "fisico"}}
# D47: durate suggerite di partenza, in secondi (un turno di scontro = 6 s). Chi non compare non ne ha: resta finché
# non viene rimosso (Forma, Salvavita, Neutrale). Valori provvisori (D26).
_T = rules.TURNO_SECONDI_SEME  # i dati del seme sono in secondi: un turno di partenza (D461)
SEED_DURATE = {
    "Veleno": 3 * _T, "Bruciatura": 3 * _T, "Sanguinamento": 3 * _T, "Rigenerazione": 3 * _T,
    "Gelo": 3 * _T, "Congelato": 1 * _T,
    "Stordito": 1 * _T, "Sonno": 3 * _T, "Immobilizzato": 2 * _T, "Silenzio": 2 * _T, "Disarmato": 2 * _T,
    "Provocato": 2 * _T, "Charme": 2 * _T, "Confuso": 2 * _T,
    "Invisibile": 3 * _T, "Inafferrabile": 1 * _T, "Rivelato": 3 * _T, "Invulnerabile": 1 * _T,
    "Marchio": 3 * _T, "Vulnerabile": 3 * _T, "Resistente": 3 * _T, "Ferita grave": 3 * _T, "Potenziato": 3 * _T,
    "Indebolito": 3 * _T, "Furto di vita": 3 * _T, "Spine": 3 * _T, "Scudo": 3 * _T, "Legame": 3 * _T,
    "Azione extra": 1 * _T, "Reazione extra": 1 * _T, "Lancio doppio": 1 * _T,
    "Modifica": 3 * _T, "Bagnato": 5 * _T,
    "Debolezza post-mortem": 3600, "Slancio di rinascita": 1800,
}


class StatusNonValido(ValueError):
    pass


# ---------------------------------------------------------------- funzioni pure (usate anche dal motore)

def catena_di(genitori: Mapping, sid) -> list:
    """Lo status e i suoi antenati, dal più vicino: [lui, il genitore, il nonno…]. È l'unica funzione che risale i
    `parent_id` (D4): flag ereditati, «un derivato è anche il suo genitore», regole di combinazione passano tutti da
    qui. `genitori` = {id: id del genitore o None}. Uno status che non c'è non ha catena.
    **Più genitori (D99)**: il valore può essere anche un elenco di id (le abilità: una sintesi ha due genitori). Si
    risale per livelli, dal più vicino, e **un antenato comune a più rami compare una volta sola**. Con un solo
    genitore l'esito è quello di sempre."""
    out: list = []
    livello = [sid]
    while livello:
        dopo: list = []
        for cur in livello:
            if cur is None or cur not in genitori or cur in out:
                continue
            out.append(cur)
            g = genitori[cur]
            dopo += list(g) if isinstance(g, (list, tuple, set, frozenset)) else [g]
        livello = dopo
    return out


def risolvi(tab: Mapping, rif) -> int | None:
    """**L'unico punto in cui il nome di uno status diventa un id** (D4). `rif` è ciò che una meccanica o una API
    scrive: il nome (confrontato come ogni voce del catalogo: senza maiuscole, accenti e spazi doppi) o un alias,
    oppure già un id (anche scritto `voce:<id>`). `tab` è la tabella di `per_scontro`. None = non è uno status del catalogo."""
    if rif is None or isinstance(rif, bool):
        return None
    if isinstance(rif, int):
        return rif if str(rif) in (tab.get("def") or {}) else None
    if TD.voce_di(rif) is not None:  # `voce:<id>`: come lo scrivono le meccaniche del catalogo delle abilità (passo 7a)
        return TD.voce_di(rif) if str(TD.voce_di(rif)) in (tab.get("def") or {}) else None
    return (tab.get("nomi") or {}).get(catalogo.norm(rif))


def definizione(tab: Mapping, sid) -> dict:
    """La definizione di uno status nella tabella del motore; {} se non c'è (etichetta senza meccanica)."""
    return (tab.get("def") or {}).get(str(sid)) or {} if sid is not None else {}


def e_un(tab: Mapping, sid, antenato_id) -> bool:
    """Lo status `sid` è `antenato_id` o ne deriva?"""
    return antenato_id is not None and antenato_id in (definizione(tab, sid).get("catena") or ())


def immune(tab: Mapping, sid, immunita) -> bool:
    """**L'immunità a uno status (D4, D41)**: chi è immune agli status `immunita` (id) è immune a `sid` se `sid` è uno
    di loro o ne deriva. Segue la derivazione con la stessa funzione delle cure e delle regole (`e_un`), senza
    eccezioni: immune al Veleno è immune al «Veleno forte», non il contrario."""
    return any(e_un(tab, sid, i) for i in immunita or ())


def alternative(tab: Mapping, presente_id, arrivo_id) -> list[dict]:
    """Le regole di combinazione che valgono fra uno status già addosso e uno appena applicato (D12). L'ordine non
    conta, e una regola scritta per uno status vale anche per i suoi derivati."""
    ca = definizione(tab, presente_id).get("catena") or ()
    cb = definizione(tab, arrivo_id).get("catena") or ()
    return [r for r in tab.get("regole") or []
            if (r["a"] in ca and r["b"] in cb) or (r["a"] in cb and r["b"] in ca)]


# ---------------------------------------------------------------- la regola di ramo (D122)

def antenati(tab: Mapping, sid) -> dict:
    """{id: distanza}: lo status (a distanza 0) e i suoi antenati, per ogni linea (più genitori), ognuno alla distanza
    più corta. Dalla tabella del motore (`genitori` di ogni definizione)."""
    out = {sid: 0}
    fronte, d = [sid], 0
    while fronte:
        d += 1
        dopo = []
        for x in fronte:
            for g in definizione(tab, x).get("genitori") or ():
                if g not in out:
                    out[g] = d
                    dopo.append(g)
        fronte = dopo
    return out


def comuni(tab: Mapping, a, b) -> list:
    """I primi antenati in comune di due status: quelli alla distanza totale più corta (più d'uno con più genitori).
    Uno status e un suo discendente hanno come antenato comune lo status stesso. Vuoto = nessun antenato comune."""
    da, db_ = antenati(tab, a), antenati(tab, b)
    c = {x: da[x] + db_[x] for x in da if x in db_}
    if not c:
        return []
    m = min(c.values())
    return [x for x in c if c[x] == m]


def eccezione_di(tab: Mapping, st: Mapping) -> int | None:
    """La priorità dell'eccezione «si unisce comunque» di un'istanza: quella dichiarata dallo status (propria o
    ereditata) e quella che le ha dato una passiva di chi l'ha applicata (`eccezione` sull'istanza); vale la più alta
    (numero più basso). None = nessuna eccezione."""
    v = [p for p in (definizione(tab, st.get("status_id")).get("eccezione"), st.get("eccezione")) if p is not None]
    return min(v) if v else None


def convivono(tab: Mapping, nuovo: Mapping, vecchio: Mapping) -> bool | None:
    """**Due istanze possono stare sullo stesso portatore?** (D122). None = è lo stesso status: non passa dalla regola
    di ramo, segue la logica degli stack. Senza antenati comuni convivono sempre. Altrimenti decide il valore di
    `unibile` dei primi antenati comuni (con più antenati alla stessa distanza vale «no» se anche uno solo lo dice),
    con la priorità della regola (1), contro le eccezioni «si unisce comunque» delle due istanze: vince la priorità
    più alta (numero più basso) e, a parità, «no»."""
    a, b = nuovo.get("status_id"), vecchio.get("status_id")
    if a is None or b is None:
        return True  # un'etichetta senza meccanica non è uno status del catalogo
    if a == b:
        return None
    nca = comuni(tab, a, b)
    if not nca:
        return True
    voci = [(PRIORITA_REGOLA, all(bool(definizione(tab, x).get("unibile")) for x in nca))]
    for ist in (nuovo, vecchio):
        p = eccezione_di(tab, ist)
        if p is not None:
            voci.append((p, True))
    migliore = min(p for p, _ in voci)
    return all(v for p, v in voci if p == migliore)


def chi_resta(tab: Mapping, nuovo_id, vecchio_id) -> str:
    """Fra due status che non possono convivere, quale resta: `nuovo` o `vecchio` (D122).
    1. Il derivato, se uno dei due discende dall'altro.
    2. Altrimenti quello con la priorità più alta (numero più basso).
    3. A parità, il nuovo arrivato."""
    if vecchio_id in antenati(tab, nuovo_id):
        return "nuovo"
    if nuovo_id in antenati(tab, vecchio_id):
        return "vecchio"
    pn = definizione(tab, nuovo_id).get("priorita", PRIORITA_RADICE)
    pv = definizione(tab, vecchio_id).get("priorita", PRIORITA_RADICE)
    return "vecchio" if pv < pn else "nuovo"


def regola_di_ramo(tab: Mapping, nuovo: Mapping, addosso: Iterable[Mapping]) -> tuple[bool, list]:
    """**La regola di ramo, in un punto solo** (D122): `nuovo` è l'istanza che sta arrivando, `addosso` quelle che il
    portatore ha già. Ritorna (il nuovo resta?, le istanze da togliere). Se anche uno solo degli status addosso che
    non convivono con il nuovo resta al suo posto, il nuovo non si applica e non si toglie nulla. Lo stesso status
    riapplicato non conta qui (stack). Chi chiama toglie le istanze con l'operazione di sempre (`rimuovi`)."""
    via = []
    for x in addosso:
        if convivono(tab, nuovo, x) is not False:
            continue
        if chi_resta(tab, nuovo.get("status_id"), x.get("status_id")) == "vecchio":
            return False, []
        via.append(x)
    return True, via


def _ramo(genitori: Mapping, dichiarati: Mapping) -> dict:
    """{id: (unibile, priorità, eccezione)} come valgono, con l'eredità di D122: un valore non dichiarato si eredita.
    `unibile`: con più genitori vale «no» se anche uno solo lo dice; un capostipite che non dichiara vale «no».
    Priorità: con più genitori la più alta (numero più basso); un capostipite che non la dichiara ha 1. Eccezione: la
    più alta fra quelle dei genitori, oppure nessuna. `dichiarati` = {id: (unibile, priorita, eccezione)} propri."""
    memo: dict = {}

    def val(sid, visti=()):
        if sid in memo:
            return memo[sid]
        u, p, e = dichiarati.get(sid, (None, None, None))
        madri = [g for g in genitori.get(sid) or () if g not in visti and g in dichiarati]
        su = [val(g, (*visti, sid)) for g in madri]
        out = (u if u is not None else (all(x[0] for x in su) if su else False),
               p if p is not None else (min(x[1] for x in su) if su else PRIORITA_RADICE),
               e if e is not None else min((x[2] for x in su if x[2] is not None), default=None))
        memo[sid] = out
        return out
    return {sid: val(sid) for sid in dichiarati}


# ---------------------------------------------------------------- durate (D15) e portatori

def turni_di(durata_s) -> int:
    """Come si mostra una durata in combattimento: turni = secondi / la durata del turno (D461), per eccesso (8 secondi sono ancora due fine
    turno). 0 = perenne, finché non viene rimosso."""
    return 0 if not durata_s else max(1, -(-int(durata_s) // rules.turno_secondi()))


def durata_leggibile(durata_s) -> str:
    """**Una sola unità per chi legge** (D503): una durata di status come la dice la plancia (`durataStatus` del
    client): in turni finché sono pochi (sotto i 2 minuti), poi in minuti, ore, giorni. «600 turni» diventa «60 min».
    Vuota = perenne."""
    s = int(durata_s or 0)
    if s <= 0:
        return "finché non viene rimosso"
    if s < 120:
        n = turni_di(s)
        return f"{n} {'turno' if n == 1 else 'turni'}"
    if s < 7200:
        return f"{round(s / 60)} min"
    if s < 172800:
        return f"{rules.fmt_dec(round(s / 360) / 10, 1)} ore"
    return f"{rules.fmt_dec(round(s / 8640) / 10, 1)} giorni"


def effetti_testi(defn: Mapping | None, valore=0) -> list[str]:
    """**Che cosa fa lo status, in numeri** (D503): le righe dei suoi modificatori, ereditati compresi
    («DEX −5», «Furtività +15»), come si leggono sulla scheda. Una riga che vale l'intensità dell'istanza
    (senza valore nel catalogo) si legge con il `valore` di chi lo porta, se ne ha uno."""
    from . import calcolo  # import locale, come altrove: calcolo è un modulo di base
    out = []
    for r in [*((defn or {}).get("modificatori_ereditati") or []), *((defn or {}).get("modificatori") or [])]:
        if r.get("valore") is None and rules.num(valore):
            out.append(MOD.testo({**r, "valore": rules.clean(calcolo.fattore_intensita(r) * rules.num(valore))}))
        else:
            out.append(r.get("testo") or MOD.testo(r))
    return list(dict.fromkeys(t for t in out if t))


def definizioni_per_id(db: Session) -> dict[int, dict]:
    """Le definizioni del catalogo per id (lette una volta per sessione: `definizioni`)."""
    return {d["id"]: d for d in definizioni(db)}


def durata_di(st: Mapping) -> int | None:
    """I secondi che restano a un'istanza nello stato di uno scontro; None = perenne. Un'istanza scritta prima del
    passo 6b ha solo i turni."""
    if "durata_s" in st:
        return int(st["durata_s"]) if st["durata_s"] else None
    return int(st.get("turni") or 0) * rules.turno_secondi() or None


def imposta_durata(st: dict, durata_s) -> None:
    """Scrive la durata di un'istanza: i secondi sono il dato, i turni ciò che si mostra."""
    st["durata_s"] = int(durata_s) if durata_s else None
    st["turni"] = turni_di(st["durata_s"])


def passa(istanze: Iterable[dict], secondi: int) -> tuple[list[dict], list[dict]]:
    """**L'unico punto in cui la durata di uno status scala** (D15): passano `secondi` per chi porta queste istanze.
    Quelle a tempo perdono i secondi e a zero scadono; le perenni restano. Ritorna (rimaste, scadute).
    La usano il motore a fine turno (6 secondi) e `avanza_tempo` in ogni altro contesto.
    Ogni scaduta porta `oltre` = i secondi passati dopo la sua scadenza (D113 §6: «alla scadenza applica» li toglie
    allo status che arriva, `alla_scadenza`)."""
    rimaste, scadute = [], []
    for st in istanze:
        d = durata_di(st)
        if d is not None:
            d -= secondi
            if d <= 0:
                st["oltre"] = -d
                scadute.append(st)
                continue
            imposta_durata(st, d)
        rimaste.append(st)
    return rimaste, scadute


# Quanti passaggi «alla scadenza applica» al più in una chiamata: una catena con durate minuscole (A → B → A…) non
# gira all'infinito quando salta molto tempo in una volta (piano di D113 §8.2)
MAX_SCADENZE = 100


# Ciò che di un'istanza scaduta dice la sua origine (D55, D124), come lo tiene il motore: lo status che arriva per
# «alla scadenza applica» ha la stessa origine (D131)
CHIAVI_ORIGINE = ("fonte", "abilita", "origine", "veicolo", "usata_da_pg", "usata_da", "finche_origine")


def origine_di(st: Mapping) -> dict:
    """L'origine di un'istanza (le `CHIAVI_ORIGINE` che porta), da passare allo status che ne prende il posto."""
    return {k: st[k] for k in CHIAVI_ORIGINE if k in st}


def ha_origine(o: Mapping) -> bool:
    """C'è qualcuno, fra chi ha causato l'istanza, che può mantenere lo status che ne prende il posto (D124, D131)?"""
    return bool(o.get("usata_da") or o.get("usata_da_pg") is not None or o.get("fonte")
                or (o.get("finche_origine") or {}).get("chi") or (o.get("finche_origine") or {}).get("cb"))


def alla_scadenza(tab: Mapping, scadute: Iterable[Mapping], rimaste: Iterable[Mapping] = (),
                  riesce: Callable[[int, int, float], bool] | None = None) -> list[dict]:
    """**«Alla scadenza applica» (D113 §6, D131), un solo calcolo per lo scontro e per il tempo fuori dagli scontri.**
    `scadute` = le istanze appena uscite da `passa` (con `status_id`, `oltre`, se c'è `nascosto`, e la loro origine:
    `CHIAVI_ORIGINE`); `rimaste` = quelle che il portatore ha ancora addosso. La definizione di uno status nella
    tabella del motore può dire `alla_scadenza` = un'applicazione di status completa (D4, app/applicazione.py:
    {status_id, durata_s, perenne, finche_origine, stack, valore, probabilita}): lo stesso portatore riceve
    quello status così.
    Ritorna [{status_id, secondi (vuoto = perenne o mantenuto), finche_origine, stack, valore, da (lo status scaduto),
    nascosto, origine (quella dello status scaduto, `origine_di`)}] da applicare **come ogni status** (chi chiama usa
    `engine.add_status`: stack massimi, durata più lunga fra due, combinazioni).
    **La durata** è quella dell'applicazione; senza, la durata suggerita dello status che arriva (`applicazione.durata`).
    **La probabilità** sotto il 100% si tira con `riesce(da, status, probabilità)` (il motore: `Ctx.check`); senza
    `riesce`, a caso. Se non riesce, non arriva nulla.
    **Il tempo oltre la scadenza** passa anche sul nuovo status a tempo: nasce con `secondi − oltre`. Se quel tempo
    basta a farlo scadere a sua volta, non si applica e scatta il suo «alla scadenza», con il tempo che avanza ancora e
    la stessa origine: due giorni saltati con «All In» addosso danno All In → Sfortuna → nulla. Ma se il portatore ha
    ancora addosso quello status (`rimaste`), il nuovo si somma a quello (vince la durata più lunga) e non scade: la
    catena si ferma lì. Uno status perenne o mantenuto non scade: la catena si ferma.
    Al più `MAX_SCADENZE` passaggi per chiamata; oltre, il registro del server lo dice e il resto non si applica.
    Scatta solo per ciò che scade per durata: chi toglie uno status a mano, lo dissolve, lo rompe o lo combina non
    passa di qui."""
    addosso = {st.get("status_id") for st in rimaste}
    coda = [(st.get("status_id"), max(0, int(st.get("oltre") or 0)), bool(st.get("nascosto")), origine_di(st))
            for st in scadute]
    out: list[dict] = []
    passaggi = 0
    while coda:
        sid, oltre, nascosto, origine = coda.pop(0)
        dopo = definizione(tab, sid).get("alla_scadenza") or {}
        nuovo = dopo.get("status_id")
        if nuovo is None or not definizione(tab, nuovo):
            continue
        suggerita = definizione(tab, nuovo).get("durata_suggerita_s")
        secondi, mantenuto = AP.durata(dopo, suggerita)
        if mantenuto and not ha_origine(origine):  # D527: nessuno che lo mantenga, vale la durata suggerita
            secondi, mantenuto = AP.durata({}, suggerita)
        passaggi += 1
        if passaggi > MAX_SCADENZE:
            log.warning("«Alla scadenza applica»: più di %s passaggi in una volta (status %s → %s): il resto non si "
                        "applica. Fai passare il tempo in più volte.", MAX_SCADENZE, sid, nuovo)
            break
        p = float(dopo.get("probabilita") if dopo.get("probabilita") is not None else 100)
        if p < 100 and not (riesce(sid, nuovo, p) if riesce is not None else random.uniform(0, 100) < p):
            continue
        resta = None if secondi is None else secondi - oltre
        if resta is None or resta > 0 or nuovo in addosso:
            out.append({"status_id": nuovo, "secondi": None if resta is None else max(1, resta),
                        "finche_origine": mantenuto, "stack": int(dopo.get("stack") or 1),
                        "valore": float(dopo.get("valore") or 0), "da": sid, "nascosto": nascosto, "origine": origine})
        else:  # nasce e scade nello stesso tempo: passa al suo «alla scadenza», con ciò che avanza
            coda.append((nuovo, -resta, nascosto, origine))
    return out


def portatore_di(cb: Mapping) -> dict:
    """Chi porta gli status di un combattente, come colonna e id: {"pg_id": 3}, {"npc_id": 2}, {"creatura_id": 7}.
    Vuoto = nessun portatore salvato (un'evocazione: i suoi status restano nello stato dello scontro)."""
    if cb.get("portatore"):
        return dict(cb["portatore"])
    rif = str(cb.get("rif") or "")
    if rif.startswith("pg:") and rif[3:].isdigit():
        return {"pg_id": int(rif[3:])}
    if cb.get("creatura_id") is not None:
        return {"creatura_id": int(cb["creatura_id"])}
    return {}


def mod_di(d: Mapping) -> dict:
    """**`mod` di un'istanza di status**, dalla sua definizione nella tabella del motore (`tabella`): {flag: True} per
    ogni comportamento (e `si_rompe_*`) che lo status porta, suo o ereditato. Un comportamento di uno status non ha
    una condizione d'uso (D113: è dello status, non di un'abilità). È l'unico punto che lo compone: lo usano il
    motore quando applica uno status e chi porta nello stato le istanze salvate (app/status_istanze.py)."""
    return {f: True for f in d.get("flags") or () if f in MODIFICATORI}


def tabella(defs: Iterable[dict], regole: Iterable[dict] = (), tipi_danno: dict | None = None) -> dict:
    """Ciò che il motore sa degli status, in una forma che si salva nello stato dello scontro (solo JSON):
    def{"<id>": definizione con flag ereditati e catena}, nomi{nome o alias in forma di confronto: id},
    base{flag: id dello status di base}, regole[],
    tipi_danno (la tabella dei tipi di danno di app/tipi_danno.py, D41: viaggia insieme agli status perché il motore
    la riceve negli stessi punti). In ogni definizione `tipo` è il riferimento del tipo di danno predefinito.
    D122: in ogni definizione `genitori` (i genitori diretti, per id), `unibile`, `priorita` ed `eccezione` come
    valgono (ereditati): ciò che serve alla regola di ramo (`regola_di_ramo`)."""
    defs = list(defs)
    tab: dict = {"def": {}, "nomi": {}, "base": {}, "regole": [dict(r) for r in regole],
                 "tipi_danno": tipi_danno if tipi_danno is not None else TD.tabella(status=defs)}
    for d in defs:
        tab["def"][str(d["id"])] = {
            "id": d["id"], "nome": d["nome"], "polarita": d["polarita"], "stack_max": d["stack_max"],
            "soglia": d["soglia"], "diventa_id": d["diventa_id"], "dispellabile": d["dispellabile"],
            "durata_suggerita_s": d.get("durata_suggerita_s"),
            "durata_suggerita_origine": bool(d.get("durata_suggerita_origine")),
            "tipo": d["tipo_danno"] or "", "flags": list(d["flags"]),
            "catena": list(d["catena"]),
            # D113 §6, D131: un'applicazione di status completa (app/applicazione.py) oppure None (letta da
            # `alla_scadenza`)
            "alla_scadenza": ({k: d["alla_scadenza"][k] for k in CAMPI_SCADENZA} if d.get("alla_scadenza") else None),
            # D122: la regola di ramo
            "genitori": list(d.get("genitori_ids") or ([d["parent_id"]] if d.get("parent_id") is not None else [])),
            "unibile": bool(d.get("unibile")), "priorita": d.get("priorita", PRIORITA_RADICE),
            "eccezione": d.get("eccezione_priorita"),
            # le righe di `modificatore` dello status, ereditate e proprie, ridotte a ciò che serve al calcolo (passo
            # 8, D113): il motore le applica a chi porta lo status, con l'intensità e gli stack dell'istanza
            "modificatori": [{k: r.get(k) for k in MOD_CAMPI}
                             for r in [*(d.get("modificatori_ereditati") or []), *(d.get("modificatori") or [])]]}
    for d in defs:  # prima i nomi, poi gli alias: un alias non copre mai il nome di un altro status
        tab["nomi"].setdefault(catalogo.norm(d["nome"]), d["id"])
    for d in defs:
        for a in d.get("alias") or ():
            tab["nomi"].setdefault(catalogo.norm(a), d["id"])
    radici = sorted((d for d in defs if d["parent_id"] is None), key=lambda d: (d["archiviata"], d["id"]))
    for flag in FLAG_DI_BASE:
        d = next((d for d in radici if flag in d["flags"]), None)
        if d is not None:
            tab["base"][flag] = d["id"]
    return tab


# ---------------------------------------------------------------- lettura

def _tutti(db: Session) -> list[Status]:
    return list(db.scalars(select(Status).order_by(Status.voce_id)))


def genitori(db: Session) -> dict[int, list[int]]:
    """{id dello status: i suoi genitori}: prima `parent_id` (il primo genitore), poi gli altri (`status_genitore`,
    D122), per id. Chi non deriva da nulla ha un elenco vuoto. È ciò che serve a `catena_di`, e l'unico punto che
    mette insieme le due fonti (come `abilita.genitori` per le abilità, D99)."""
    return memo.di_catalogo(db, "status.genitori", lambda: _genitori(db))


def _genitori(db: Session) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {vid: ([madre] if madre is not None else [])
                                 for vid, madre in db.execute(select(Status.voce_id, Status.parent_id))}
    for vid, g in db.execute(select(StatusGenitore.status_id, StatusGenitore.genitore_id)
                             .order_by(StatusGenitore.status_id, StatusGenitore.genitore_id)):
        if vid in out and g not in out[vid]:
            out[vid].append(g)
    return out


def definizioni(db: Session) -> list[dict]:
    """Tutti gli status del catalogo come dict, nell'ordine del catalogo, archiviati compresi (chi ne ha uno addosso
    lo conserva). Un derivato eredita dal genitore i flag, i modificatori e i campi che lascia vuoti (durata
    suggerita, stack massimi, soglia, tipo di danno, «alla scadenza applica»); polarità e «dissolvibile» sono sempre
    i suoi, ma il flag `non_dissolvibile` (D342), anche ereditato, rende `dispellabile` falso. `alla_scadenza` = l'applicazione di status completa (D131: {status_id, nome, durata_s, perenne,
    finche_origine, stack, valore, probabilita}) oppure None (D113 §6: si eredita intera).
    `catena` = lui e i suoi antenati, di ogni linea (più genitori, D122: un campo vuoto si eredita dal più vicino, e
    fra due alla stessa distanza dal primo genitore). `genitori_ids` = i genitori diretti (il primo è `parent_id`).
    **La regola di ramo (D122)**: `unibile`, `priorita` ed `eccezione_priorita` come valgono, con l'eredità (`_ramo`);
    quelli dichiarati sono in `propri`. `tipo_danno` è un riferimento (app/tipi_danno.py): un tipo di sistema oppure
    `voce:<id>`.
    **Ciò che lo status fa da sé a chi lo porta (D113)**:
    - `flags` = i suoi flag e quelli che eredita, comportamenti compresi (`FLAG_STATUS`); `flags_propri` = i soli
      flag scritti su di lui (per chi scrive il catalogo: il seed, i test; l'API non lo manda);
    - `modificatori` = le sue righe di `modificatore` (con i nomi: `modificatori.di_voci`), `modificatori_ereditati` =
      quelle degli antenati, dal più lontano (`da_id`).
    Ciò che lo status **concede** (D81) non è qui: è delle concessioni (app/concessioni.py).
    Letti una volta per sessione finché nessuno scrive (app/memo.py, D3950): tutti ricevono lo stesso elenco, **da
    non modificare** (chi lo usa ne copia ciò che gli serve, come `tabella`)."""
    return memo.di_catalogo(db, "status.definizioni", lambda: _definizioni(db), copia=False)


def _definizioni(db: Session) -> list[dict]:
    tutti = _tutti(db)
    per_id = {s.voce_id: s for s in tutti}
    madri = {k: v for k, v in genitori(db).items() if k in per_id}
    ramo = _ramo(madri, {s.voce_id: (s.unibile, s.priorita, s.eccezione_priorita) for s in tutti})
    propri = catalogo.flag_di(db, per_id)
    alias: dict[int, list[str]] = {}
    if per_id:
        for vid, testo in db.execute(select(VoceAlias.voce_id, VoceAlias.testo).where(VoceAlias.voce_id.in_(list(per_id)))
                                     .order_by(VoceAlias.id)):
            alias.setdefault(vid, []).append(testo)
    mods = MOD.di_voci(db, list(per_id))
    scadenze = {r.status_id: r for r in db.scalars(select(StatusAllaScadenza))}
    out = []
    for s in tutti:
        catena = catena_di(madri, s.voce_id)
        antenati = [per_id[i] for i in catena]

        def ereditato(campo: str):
            return next((getattr(a, campo) for a in antenati if getattr(a, campo) is not None), None)
        con_soglia = next((a for a in antenati if a.soglia is not None), None)
        con_tipo = next((a for a in antenati if a.tipo_danno_sistema is not None or a.tipo_danno_voce_id is not None), None)
        con_scadenza = next((scadenze[a.voce_id] for a in antenati if a.voce_id in scadenze), None)
        out.append({
            "id": s.voce_id, "nome": s.voce.nome, "descrizione": s.voce.descrizione, "parent_id": s.parent_id,
            "catena": catena, "genitori_ids": list(madri.get(s.voce_id) or []), "polarita": s.polarita,
            "unibile": ramo[s.voce_id][0], "priorita": ramo[s.voce_id][1], "eccezione_priorita": ramo[s.voce_id][2],
            "durata_suggerita_s": ereditato("durata_suggerita_s"), "stack_max": ereditato("stack_max"),
            # D124: la durata suggerita è «finché l'origine lo mantiene» (vale più dei secondi)
            "durata_suggerita_origine": bool(ereditato("durata_suggerita_origine")),
            "soglia": con_soglia.soglia if con_soglia else None,
            "diventa_id": con_soglia.diventa_id if con_soglia else None,
            # D342: «dissolvibile» è suo, ma il flag `non_dissolvibile` (anche ereditato) lo spegne
            "dispellabile": bool(s.dispellabile) and not any("non_dissolvibile" in propri.get(i, ()) for i in catena),
            "alla_scadenza": _scadenza(con_scadenza, per_id),
            "tipo_danno": TD.da_colonne(con_tipo.tipo_danno_sistema, con_tipo.tipo_danno_voce_id) if con_tipo else None,
            "flags": sorted({f for i in catena for f in propri.get(i, ())}),
            "flags_propri": list(propri.get(s.voce_id, ())), "alias": alias.get(s.voce_id, []),
            # i modificatori (passo 8, D113): i suoi, che l'editor modifica, e quelli che eredita dal genitore più
            # lontano al più vicino. Un derivato li porta tutti, come porta i flag
            "modificatori": list(mods.get(s.voce_id, [])),
            "modificatori_ereditati": [{**r, "da_id": a} for a in reversed(catena[1:]) for r in mods.get(a, [])],
            # ciò che lo status dice di suo, senza eredità: è quello che l'editor del catalogo modifica
            "propri": {"durata_suggerita_s": s.durata_suggerita_s, "durata_suggerita_origine": s.durata_suggerita_origine,
                       "stack_max": s.stack_max,
                       "soglia": s.soglia, "diventa_id": s.diventa_id, "alla_scadenza": _scadenza(scadenze.get(s.voce_id), per_id),
                       "unibile": s.unibile, "priorita": s.priorita, "eccezione_priorita": s.eccezione_priorita,
                       "tipo_danno": TD.da_colonne(s.tipo_danno_sistema, s.tipo_danno_voce_id)},
            "archiviata": s.voce.stato == "archiviata",
            # D356, D6: nato al volo dall'editor delle meccaniche, da completare nel catalogo
            "abbozzo": s.voce.stato == "abbozzo"})
    return out


# I campi dell'applicazione di «alla scadenza applica», come li ricevono il motore e l'API (D131)
CAMPI_SCADENZA = ("status_id", "durata_s", "perenne", "finche_origine", "stack", "valore", "probabilita")


def _scadenza(r: StatusAllaScadenza | None, per_id: Mapping) -> dict | None:
    """«Alla scadenza applica» (D113 §6, D131) di uno status: l'applicazione completa con il nome dello status che
    arriva, oppure None."""
    if r is None:
        return None
    dopo = per_id.get(r.applica_status_id)
    return {"status_id": r.applica_status_id, "nome": dopo.voce.nome if dopo else None, "durata_s": r.durata_s,
            "perenne": bool(r.perenne), "finche_origine": bool(r.finche_origine), "stack": r.stack,
            "valore": float(r.valore), "probabilita": float(r.probabilita)}


def flag_di(db: Session, status_id: int) -> list[str]:
    """I flag di uno status, compresi quelli che eredita."""
    return next((d["flags"] for d in definizioni(db) if d["id"] == status_id), [])


def ha_flag(db: Session, status_id: int, flag: str) -> bool:
    if flag not in catalogo.FLAGS:
        raise StatusNonValido(f"Flag sconosciuto: {flag}.")
    return flag in flag_di(db, status_id)


def deriva_da(db: Session, status_id: int, antenato_id: int) -> bool:
    """Lo status è `antenato_id` o ne deriva (a qualunque distanza)?"""
    return antenato_id in catena_di(genitori(db), status_id)


def regole(db: Session) -> list[dict]:
    """Le regole di combinazione: {id, a, b, risultato} con gli id degli status (a < b)."""
    return [{"id": r.id, "a": r.status_a_id, "b": r.status_b_id, "risultato": r.risultato_id}
            for r in db.scalars(select(StatusCombinazione).order_by(StatusCombinazione.id))]


def tipi_danno(db: Session) -> dict:
    """La tabella di tutti i tipi di danno del catalogo (D41): i tre di sistema, le sfere, i domini divini e gli
    status che infliggono un danno proprio. È l'unica fonte: la usano il motore, l'editor delle meccaniche, il
    simulatore e l'uso di un'abilità dalla scheda."""
    return TD.tabella(sfere.definizioni(db), dei.domini(db), definizioni(db))


def per_scontro(db: Session) -> dict:
    """La tabella degli status per il motore, letta una volta e messa nello stato dello scontro, con i tipi di danno."""
    defs = definizioni(db)
    out = tabella(defs, regole(db), TD.tabella(sfere.definizioni(db), dei.domini(db), defs))
    # D368: le etichette del catalogo per nome, perché il motore riconosca quelle che scrive da sé con il nome
    out["etichette"] = etichette.per_scontro(db)
    # D477: le etichette che porta chi ha addosso uno status (con le ereditate), per i bonus contro un'etichetta
    out["etichette_status"] = etichette.di_status_per_scontro(db)
    return out


def id_di(db: Session, nome) -> int | None:
    """Id dello status con quel nome o alias, per chi non ha già la tabella (API). Passa da `risolvi`."""
    return risolvi(per_scontro(db), nome)


def per_forgia(db: Session) -> dict:
    """Ciò che `GET /api/forge/meta` dice degli status: gli status che si possono scegliere, **per id** (D1, D4: la
    chiave è l'id scritto come testo; il nome e gli altri nomi servono solo a mostrare e a cercare), con polarità,
    stack, soglia, modificatori, tipo di danno, descrizione, e i modificatori con il loro testo. `abbozzo` (D356):
    nato al volo dall'editor delle meccaniche."""
    defs = definizioni(db)
    nome = {d["id"]: d["nome"] for d in defs}
    tipi = tipi_danno(db)
    out = {}
    for d in defs:
        if d["archiviata"]:
            continue
        e: dict = {"id": d["id"], "nome": d["nome"], "polarita": d["polarita"]}
        if d["alias"]:
            e["alias"] = list(d["alias"])
        if d.get("abbozzo"):
            e["abbozzo"] = True
        if d["stack_max"] is not None:
            e["stack_max"] = d["stack_max"]
        if d["soglia"] is not None:
            e["soglia"] = d["soglia"]
            if d["diventa_id"] in nome:
                e["diventa"] = nome[d["diventa_id"]]
        e["mod"] = {f: True for f in d["flags"] if f in MODIFICATORI}
        if d["tipo_danno"]:
            e["tipo"] = TD.nome(tipi, d["tipo_danno"])  # il nome di sempre: l'editor lo scrive nella meccanica
        if "valore_negativo" in d["flags"]:
            e["negativo"] = True
        e["desc"] = d["descrizione"] or ""
        out[str(d["id"])] = e
    return {"status": out, "modifiers": {f: catalogo.FLAGS[f] for f in MODIFICATORI}}


def nomi_liberi(db: Session, nomi: Iterable[str]) -> list[str]:
    """Fra i nomi di status scritti in una meccanica, quelli che non sono nel catalogo. Non sono un errore: restano
    etichette senza meccanica, come prima (D4: l'autore decide caso per caso). Si annotano nel registro del server."""
    tab = per_scontro(db)
    liberi = list(dict.fromkeys(n for n in nomi if str(n).strip() and risolvi(tab, n) is None))
    if liberi:
        log.warning("Status non nel catalogo usati come etichette senza meccanica: %s", ", ".join(liberi))
    return liberi


# ---------------------------------------------------------------- scrittura

def _esiste(db: Session, status_id, cosa: str) -> Status:
    s = db.get(Status, status_id) if isinstance(status_id, int) and not isinstance(status_id, bool) else None
    if s is None:
        raise StatusNonValido(f"{cosa}: non è uno status del catalogo.")
    return s


def crea(db: Session, nome: str, *, descrizione: str | None = None, polarita: str | None = None,
         parent_id: int | None = None, genitori_ids: Iterable[int] = (), flags: Iterable[str] = (),
         stack_max: int | None = None, soglia: int | None = None, diventa_id: int | None = None,
         durata_suggerita_s: int | None = None, dispellabile: bool | None = None, tipo_danno: str | None = None,
         danno_proprio: bool = False, alias: Iterable[str] = (), creata_da: int | None = None,
         unibile: bool | None = None, priorita: int | None = None, eccezione_priorita: int | None = None,
         modificatori: Iterable[Mapping] | None = None, alla_scadenza: Mapping | None = None,
         durata_suggerita_origine: bool | None = None, abbozzo: bool = False) -> Status:
    """Nuovo status del catalogo (voce + status): l'unico modo in cui uno status nasce (D4). `abbozzo` (D356, D6): nato
    al volo dall'editor delle meccaniche, con nome e polarità; resta fra i «da completare» finché il Master lo cura.
    `durata_suggerita_origine` (D124): chi lo applica si vede proporre «finché l'origine lo mantiene».
    Con `parent_id` è un derivato: eredita i flag, i modificatori e i campi lasciati vuoti; `flags` sono quelli in
    più, fra tutti i flag degli status (`FLAG_STATUS`: comportamenti compresi). Polarità e «dissolvibile» non
    indicati sono quelli del genitore (senza genitore: la polarità va indicata).
    **Lo status agisce in proprio (D113)**: i comportamenti sono fra i suoi `flags`, i numeri sono i suoi
    `modificatori` (le righe che scrive app/modificatori.py; una riga senza valore vale l'intensità dell'istanza).
    Ciò che concede si scrive con `imposta_concessioni`.
    Il tipo di danno predefinito (D41) è un riferimento: `tipo_danno` = un tipo che esiste già (il suo riferimento o
    il suo nome: un tipo di sistema, una sfera, un dominio divino, un altro status); `danno_proprio` = lo status
    infligge un danno suo e diventa lui stesso un tipo di danno, come Veleno.
    `alla_scadenza` = un'applicazione di status completa (D113 §6, D131; app/applicazione.py: {status_id, durata_s,
    perenne, finche_origine, stack, valore, probabilita}): quando un'istanza scade per durata, chi la portava riceve
    quello status così.
    **La regola di ramo (D122)**: `genitori_ids` = i genitori in più oltre `parent_id` (`status_genitore`);
    `unibile`, `priorita` ed `eccezione_priorita` vuoti = non dichiarati (si ereditano)."""
    genitore = _esiste(db, parent_id, "Genitore") if parent_id is not None else None
    scadenza = _alla_scadenza(db, alla_scadenza)
    polarita = polarita or (genitore.polarita if genitore else "neutro")  # D466: senza polarità né genitore
    if polarita not in POLARITA:
        raise StatusNonValido(f"La polarità di uno status è una fra: {', '.join(POLARITA)}.")
    flags = _flags(flags)
    for campo, v in (("Gli stack massimi", stack_max), ("La soglia", soglia), ("La durata suggerita", durata_suggerita_s)):
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
            raise StatusNonValido(f"{campo}: un numero intero da 1 in su, oppure vuoto.")
    if diventa_id is not None:
        _esiste(db, diventa_id, "Lo status in cui si trasforma")
        if soglia is None:
            raise StatusNonValido("Per trasformarsi in un altro status serve la soglia di stack.")
    unibile, priorita, eccezione_priorita = _ramo_dichiarato(unibile, priorita, eccezione_priorita)
    sistema, tipo_voce = None, None
    if str(tipo_danno or "").strip():
        if danno_proprio:
            raise StatusNonValido("Il tipo di danno è lo status stesso oppure un tipo che esiste già, non entrambi.")
        sistema, tipo_voce = _tipo_danno(db, tipo_danno)
    if danno_proprio:
        nome_tipo_danno_libero(db, [nome, *alias])
    try:
        voce = catalogo.crea(db, "status", nome, descrizione=descrizione, creata_da=creata_da,
                             stato="abbozzo" if abbozzo else "definita")
        catalogo.imposta_alias(db, voce, alias or ())
    except catalogo.VoceNonValida as e:
        raise StatusNonValido(str(e)) from None
    s = Status(voce_id=voce.id, parent_id=parent_id, unibile=unibile, priorita=priorita,
               eccezione_priorita=eccezione_priorita, polarita=polarita,
               durata_suggerita_s=durata_suggerita_s, stack_max=stack_max, soglia=soglia, diventa_id=diventa_id,
               durata_suggerita_origine=durata_suggerita_origine,
               dispellabile=(genitore.dispellabile if genitore else True) if dispellabile is None else bool(dispellabile),
               tipo_danno_sistema=sistema, tipo_danno_voce_id=voce.id if danno_proprio else tipo_voce, voce=voce)
    db.add(s)
    db.flush()
    _scrivi_scadenza(db, s.voce_id, scadenza)
    for f in flags:
        catalogo.imposta_flag(db, voce, f)
    if modificatori:
        _modificatori(db, voce, modificatori)
    if genitori_ids:
        imposta_genitori(db, s.voce_id, genitori_ids)
    danno_con_tipo(db, s.voce_id)
    return s


def danno_con_tipo(db: Session, status_id: int) -> None:
    """**Nessun danno senza tipo** (D127, D128): uno status che infligge danno (danno a turno, danno riflesso:
    `tipi_danno.FLAG_DANNO`, suoi o ereditati) dichiara il tipo di danno, suo o ereditato. Si controllano lo status e i
    suoi derivati, che ne ereditano flag e tipo: togliere il tipo a un genitore non lascia un derivato senza."""
    db.flush()
    for d in definizioni(db):
        if status_id not in d["catena"] or d["tipo_danno"]:
            continue
        chiede = [f for f in TD.FLAG_DANNO if f in d["flags"]]
        if chiede:
            raise StatusNonValido(f"«{d['nome']}» infligge danno ({', '.join(catalogo.FLAGS.get(f, f) for f in chiede)}): "
                                  "scegli il tipo di danno (D127), una sfera, un dominio, uno status, oppure fisico, "
                                  "magico o puro.")


def _ramo_dichiarato(unibile, priorita, eccezione) -> tuple:
    """I tre dati della regola di ramo (D122), controllati: `unibile` sì/no/vuoto, le due priorità interi o vuote."""
    if unibile is not None and not isinstance(unibile, bool):
        raise StatusNonValido("«Unibile»: sì, no, oppure vuoto (si eredita).")
    for cosa, v in (("La priorità", priorita), ("La priorità dell'eccezione", eccezione)):
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or not -1000 <= v <= 1000):
            raise StatusNonValido(f"{cosa}: un numero intero (più basso = precedenza più alta), oppure vuoto.")
    return unibile, priorita, eccezione


def altri_genitori(db: Session, status_id: int) -> list[int]:
    """I genitori in più di uno status (D122), per id: quelli oltre `parent_id`."""
    return list(db.scalars(select(StatusGenitore.genitore_id).where(StatusGenitore.status_id == status_id)
                           .order_by(StatusGenitore.genitore_id)))


def imposta_genitori(db: Session, status_id: int, genitori_ids: Iterable[int]) -> list[int]:
    """**I genitori in più di uno status diventano quelli indicati** (D122, come `abilita.imposta_genitori` di D99:
    «Ustione da freddo» deriva da «Assiderato» e da «Scottato»). Il primo genitore resta `parent_id`. Regole:
    - si aggiungono a un derivato: prima il primo genitore;
    - mai sé stesso, mai il primo genitore due volte, mai un suo discendente (nessun ciclo, per nessuna linea).
    Ritorna gli id salvati."""
    s = _esiste(db, status_id, "Status")
    if isinstance(genitori_ids, (str, bytes)) or not isinstance(genitori_ids, Iterable):
        raise StatusNonValido("Genitori: un elenco di id di status.")
    voluti = list(dict.fromkeys(genitori_ids))
    if any(isinstance(g, bool) or not isinstance(g, int) for g in voluti):
        raise StatusNonValido("Genitori: un elenco di id di status.")
    if voluti:
        if s.parent_id is None:
            raise StatusNonValido("Un genitore in più si aggiunge a un derivato: indica prima da quale status deriva.")
        tutti = genitori(db)
        sotto = {x for x in tutti if x != s.voce_id and s.voce_id in catena_di(tutti, x)}
        for g in voluti:
            madre = _esiste(db, g, "Genitore")
            if g == s.voce_id or g in sotto:
                raise StatusNonValido("Uno status non può derivare da se stesso, nemmeno passando da altri status.")
            if g == s.parent_id:
                raise StatusNonValido(f"«{madre.voce.nome}» è già lo status da cui deriva: non si indica due volte.")
    attuali = {r.genitore_id: r for r in db.scalars(select(StatusGenitore).where(StatusGenitore.status_id == s.voce_id))}
    for g, riga in attuali.items():
        if g not in voluti:
            db.delete(riga)
    for g in voluti:
        if g not in attuali:
            db.add(StatusGenitore(status_id=s.voce_id, genitore_id=g))
    db.flush()
    return voluti


def _flags(flags) -> list[str]:
    """I flag scritti su uno status, controllati: uno qualunque di `FLAG_STATUS` (D113: i comportamenti compresi)."""
    if isinstance(flags, str) or not all(isinstance(f, str) for f in flags or ()):
        raise StatusNonValido("Flag: un elenco di nomi.")
    voluti = list(dict.fromkeys(flags or ()))
    for f in voluti:
        if f not in FLAG_STATUS:
            raise StatusNonValido(f"«{f}» non è un flag degli status.")
    return voluti


def _modificatori(db: Session, voce, righe) -> None:
    """I modificatori dello status diventano quelli indicati: li scrive il loro servizio (app/modificatori.py)."""
    try:
        MOD.imposta_di_voce(db, voce, righe)
    except MOD.ModificatoreNonValido as e:
        raise StatusNonValido(str(e)) from None


# ---------------------------------------------------------------- editor del catalogo (Mondo → Status)

# D122: niente categorie. Se due status si escludono lo decide il ramo da cui discendono (`regola_di_ramo`).
_MANCA = object()  # in `modifica`: campo non indicato


def _tipo_danno(db: Session, tipo_danno) -> tuple[str | None, int | None]:
    """Le due colonne del tipo di danno indicato per riferimento o per nome (un tipo che esiste già)."""
    rif = TD.risolvi(tipi_danno(db), tipo_danno)
    if rif is None:
        raise StatusNonValido(f"«{tipo_danno}» non è un tipo di danno: scegli un tipo di sistema, una sfera, "
                              "un dominio divino o uno status che infligge danno.")
    return TD.a_colonne(rif)


def nome_tipo_danno_libero(db: Session, nomi: Iterable[str], *, tranne: int | None = None) -> None:
    """Un tipo di danno (una sfera, un dominio divino, uno status che infligge un danno suo) non può chiamarsi come
    un altro che c'è già: le meccaniche salvate che scrivono quel nome finirebbero per indicare quello sbagliato.
    `tranne` = la voce che sta prendendo il nome (il suo nome di prima non conta). Lo chiamano anche gli editor delle
    sfere e dei domini: la tabella di tutti i tipi di danno si compone qui."""
    tab = tipi_danno(db)
    for n in nomi:
        rif = TD.risolvi(tab, n) if catalogo.norm(n) else None
        if rif is not None and (tranne is None or TD.voce_di(rif) != tranne):
            tipo = tab["tipi"][rif]
            raise StatusNonValido(f"«{n}» è già un tipo di danno ({tipo['nome']}, {tipo['origine']}): scegli un altro nome.")


def _alla_scadenza(db: Session, v) -> dict | None:
    """«Alla scadenza applica» (D113 §6, D131), controllato con la forma di ogni applicazione (`Applicazione`): il
    dict validato, oppure None se vuoto. Lo status indicato esiste (può essere lo status stesso: D119, il sistema non
    limita i pezzi; una catena che gira la ferma `MAX_SCADENZE`)."""
    if v is None:
        return None
    if isinstance(v, BaseModel):
        v = v.model_dump()
    if not isinstance(v, Mapping):
        raise StatusNonValido("Alla scadenza applica: un'applicazione di status, oppure niente.")
    try:
        a = AP.Applicazione.model_validate(dict(v))
    except ValidationError as e:
        raise StatusNonValido("Alla scadenza applica: " + "; ".join(
            f"{'.'.join(str(x) for x in err['loc']) or 'durata'}: {err['msg']}" for err in e.errors())) from None
    _esiste(db, a.status_id, "Alla scadenza applica")
    return a.model_dump()


def _scrivi_scadenza(db: Session, status_id: int, a: dict | None) -> None:
    """Scrive (o toglie, con None) la riga di «alla scadenza applica» di uno status (D131)."""
    r = db.get(StatusAllaScadenza, status_id)
    if a is None:
        if r is not None:
            db.delete(r)
            db.flush()
        return
    campi = {"applica_status_id": a["status_id"], **{k: a[k] for k in CAMPI_SCADENZA if k != "status_id"}}
    if r is None:
        db.add(StatusAllaScadenza(status_id=status_id, **campi))
    else:
        for k, x in campi.items():
            setattr(r, k, x)
    db.flush()


def _intero(v, cosa: str) -> int | None:
    if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
        raise StatusNonValido(f"{cosa}: un numero intero da 1 in su, oppure vuoto.")
    return v


def modifica(db: Session, status_id: int, *, nome=_MANCA, descrizione=_MANCA, polarita=_MANCA, parent_id=_MANCA,
             genitori_ids=_MANCA, flags=_MANCA, stack_max=_MANCA, soglia=_MANCA, diventa_id=_MANCA,
             durata_suggerita_s=_MANCA, dispellabile=_MANCA, tipo_danno=_MANCA, danno_proprio=_MANCA,
             alias=_MANCA, modificatori=_MANCA, alla_scadenza=_MANCA, unibile=_MANCA, priorita=_MANCA,
             eccezione_priorita=_MANCA, durata_suggerita_origine=_MANCA) -> Status:
    """Cambia la definizione di uno status: vale subito per chi lo ha addosso e per i suoi derivati (le istanze
    indicano la definizione per id; D4). Cambiano solo i campi indicati; un campo vuoto torna a essere ereditato dal
    genitore. `flags` = i flag propri, comportamenti compresi (D113; quelli ereditati non si tolgono qui: si toglie
    la derivazione). `modificatori` = le sue righe, tutte (quelle ereditate sono del genitore). D122: `genitori_ids` =
    i genitori in più (tutti); `unibile`, `priorita`, `eccezione_priorita` vuoti = si ereditano.
    Cambiando il nome, quello di prima resta fra gli altri nomi: le abilità scritte sulle schede lo ritrovano."""
    s = _esiste(db, status_id, "Status")
    catalogo.definisci(db, s.voce)  # D6, D356: un abbozzo curato dal Master diventa una voce definita
    if flags is not _MANCA:
        flags = _flags(flags or ())
    if modificatori is not _MANCA:  # i suoi modificatori (quelli ereditati sono del genitore)
        _modificatori(db, s.voce, modificatori or [])
    try:
        if alias is not _MANCA:
            catalogo.imposta_alias(db, s.voce, alias or ())
        if nome is not _MANCA:
            prima = s.voce.nome
            catalogo.rinomina(db, s.voce, nome)
            if catalogo.norm(prima) != s.voce.nome_norm:
                catalogo.aggiungi_alias(db, s.voce, prima)
        if flags is not _MANCA:
            catalogo.imposta_flags(db, s.voce, flags, FLAG_STATUS)
    except catalogo.VoceNonValida as e:
        raise StatusNonValido(str(e)) from None
    if descrizione is not _MANCA:
        catalogo.descrivi(db, s.voce, descrizione)
    if polarita is not _MANCA:
        if polarita not in POLARITA:
            raise StatusNonValido(f"La polarità di uno status è una fra: {', '.join(POLARITA)}.")
        s.polarita = polarita
    if parent_id is not _MANCA:
        altri = list(genitori_ids) if genitori_ids is not _MANCA and genitori_ids else (
            [] if genitori_ids is not _MANCA else altri_genitori(db, s.voce_id))
        if parent_id is not None:
            _esiste(db, parent_id, "Genitore")
            tutti = genitori(db)
            tutti[s.voce_id] = [parent_id, *(g for g in altri if g != parent_id)]
            if s.voce_id in catena_di(tutti, parent_id):
                raise StatusNonValido("Uno status non può derivare da se stesso, nemmeno passando da altri status.")
            if parent_id in altri and genitori_ids is _MANCA:
                raise StatusNonValido("Quello status è già fra i suoi genitori in più: toglilo da lì prima.")
        elif altri:
            raise StatusNonValido("Uno status senza un primo genitore non ne ha altri: togli prima i genitori in più.")
        s.parent_id = parent_id
        db.flush()
    if genitori_ids is not _MANCA:
        imposta_genitori(db, s.voce_id, genitori_ids or [])
    if unibile is not _MANCA or priorita is not _MANCA or eccezione_priorita is not _MANCA:
        s.unibile, s.priorita, s.eccezione_priorita = _ramo_dichiarato(
            s.unibile if unibile is _MANCA else unibile, s.priorita if priorita is _MANCA else priorita,
            s.eccezione_priorita if eccezione_priorita is _MANCA else eccezione_priorita)
    if stack_max is not _MANCA:
        s.stack_max = _intero(stack_max, "Gli stack massimi")
    if soglia is not _MANCA:
        s.soglia = _intero(soglia, "La soglia")
    if durata_suggerita_s is not _MANCA:
        s.durata_suggerita_s = _intero(durata_suggerita_s, "La durata suggerita")
    if durata_suggerita_origine is not _MANCA:  # D124; vuoto = ereditato
        s.durata_suggerita_origine = None if durata_suggerita_origine is None else bool(durata_suggerita_origine)
    if diventa_id is not _MANCA:
        if diventa_id is not None:
            _esiste(db, diventa_id, "Lo status in cui si trasforma")
        s.diventa_id = diventa_id
    if s.diventa_id is not None:
        if s.diventa_id == s.voce_id:
            raise StatusNonValido("Uno status non si trasforma in se stesso.")
        if s.soglia is None:
            raise StatusNonValido("Per trasformarsi in un altro status serve la soglia di stack.")
    if dispellabile is not _MANCA:
        s.dispellabile = bool(dispellabile)
    if alla_scadenza is not _MANCA:  # D113 §6; vuoto = torna a essere ereditato
        _scrivi_scadenza(db, s.voce_id, _alla_scadenza(db, alla_scadenza))
    era_proprio = s.tipo_danno_voce_id == s.voce_id
    if tipo_danno is not _MANCA or danno_proprio is not _MANCA:
        proprio = bool(danno_proprio) if danno_proprio is not _MANCA else False
        testo = str(tipo_danno or "").strip() if tipo_danno is not _MANCA else ""
        colonne = _tipo_danno(db, testo) if testo else (None, None)
        if colonne[1] == s.voce_id:  # indicato per riferimento: è lo status stesso
            proprio, testo = True, ""
        if proprio and testo:
            raise StatusNonValido("Il tipo di danno è lo status stesso oppure un tipo che esiste già, non entrambi.")
        if proprio:
            s.tipo_danno_sistema, s.tipo_danno_voce_id = None, s.voce_id
        elif tipo_danno is not _MANCA or era_proprio:
            if era_proprio:
                altro = next((x for x in _tutti(db) if x.tipo_danno_voce_id == s.voce_id and x.voce_id != s.voce_id), None)
                if altro is not None:
                    raise StatusNonValido(f"«{altro.voce.nome}» infligge il danno di questo status: finché è così, "
                                          "questo status resta un tipo di danno.")
            s.tipo_danno_sistema, s.tipo_danno_voce_id = colonne
    if s.tipo_danno_voce_id == s.voce_id:
        db.flush()
        if not era_proprio or nome is not _MANCA or alias is not _MANCA:
            nome_tipo_danno_libero(db, [s.voce.nome, *catalogo.alias_di(db, [s.voce_id]).get(s.voce_id, [])],
                                   tranne=s.voce_id)
    danno_con_tipo(db, s.voce_id)
    return s


def imposta_concessioni(db: Session, status_id: int, righe, *, applicata_da: int | None = None) -> list[str]:
    """**Ciò che lo status concede a chi lo ha addosso** (D81, D113 §1) diventa esattamente `righe`, come le manda
    l'editor delle concessioni: [{id?, oggetto_id, vincolata, parametri, limite_consegne}]. Le scrive il loro servizio
    (app/concessioni.py), con le regole di ogni concessione (vincolata o no, limite di consegne, progresso maturato),
    e le fa valere subito per chi ha lo status. Ciò che lo status fa da sé sta nei suoi flag e nei suoi modificatori.
    Ritorna le note per il Master."""
    from . import concessioni  # import locale: concessioni usa i servizi che usano questo modulo
    s = _esiste(db, status_id, "Status")
    try:
        return concessioni.imposta(db, s.voce, righe or [], applicata_da=applicata_da)
    except concessioni.ConcessioneNonValida as e:
        raise StatusNonValido(str(e)) from None


def archivia(db: Session, status_id: int, archiviata: bool = True) -> Status:
    """Uno status archiviato non si propone più (editor delle meccaniche, «Applica status»); chi lo ha addosso lo
    conserva, i suoi derivati restano suoi derivati e le meccaniche che lo indicano continuano a funzionare."""
    s = _esiste(db, status_id, "Status")
    catalogo.imposta_stato(db, s.voce, archiviata)
    return s


def crea_regola(db: Session, status_a_id: int, status_b_id: int, risultato_id: int | None, *,
                creata_da: int | None = None) -> StatusCombinazione:
    """Nuova regola di combinazione (D12): chi ha addosso i due status può vederli diventare `risultato_id`. L'ordine
    dei due non conta. La stessa regola non si scrive due volte. **Risultato vuoto (D122)**: accettata, i due status
    si tolgono e non nasce nulla («si annullano»)."""
    a = _esiste(db, status_a_id, "Primo status").voce_id
    b = _esiste(db, status_b_id, "Secondo status").voce_id
    if risultato_id is not None:
        _esiste(db, risultato_id, "Risultato")
    if a == b:
        raise StatusNonValido("Una combinazione riguarda due status diversi: per lo stesso status c'è la soglia di stack.")
    a, b = min(a, b), max(a, b)
    uguale = StatusCombinazione.risultato_id.is_(None) if risultato_id is None \
        else StatusCombinazione.risultato_id == risultato_id
    if db.scalar(select(StatusCombinazione).where(StatusCombinazione.status_a_id == a, StatusCombinazione.status_b_id == b,
                                                  uguale)) is not None:
        raise StatusNonValido("Questa regola di combinazione esiste già.")
    r = StatusCombinazione(status_a_id=a, status_b_id=b, risultato_id=risultato_id, creata_da=creata_da)
    db.add(r)
    db.flush()
    return r


def elimina_regola(db: Session, regola_id: int) -> bool:
    """Toglie una regola di combinazione. Le richieste già aperte restano: hanno con sé tutto ciò che serve."""
    r = db.get(StatusCombinazione, regola_id)
    if r is None:
        return False
    db.delete(r)
    db.flush()
    return True


def seed_righe() -> list[dict]:
    """I valori di partenza, status per status, nella forma che `crea` riceve (più `diventa`, il nome dello status in
    cui si trasforma), con le durate suggerite di `SEED_DURATE` (D47). Il tipo di danno che porta il nome dello status
    stesso (Veleno) diventa `danno_proprio`. `flags` = tutti i flag dello status, comportamenti compresi (D113)."""
    out = []
    for nome, d in SEED_STATUS.items():
        extra = SEED_AGGIUNTE.get(nome, {})
        flags = list(d.get("mod") or {}) + (["valore_negativo"] if d.get("negativo") else []) + list(extra.get("flags", ()))
        tipo = extra.get("tipo", d.get("tipo"))  # D128: il tipo di «Spine» arriva dopo la 0008
        out.append({"nome": nome, "descrizione": d["desc"], "polarita": d["polarita"], "stack_max": d.get("stack_max"),
                    "soglia": d.get("soglia"), "diventa": d.get("diventa"), "flags": flags,
                    "tipo_danno": tipo if tipo != nome else None,
                    "danno_proprio": tipo == nome, "unibile": extra.get("unibile"),
                    "dispellabile": d.get("dispellabile", True), "durata_suggerita_s": SEED_DURATE.get(nome)})
    return out


def assicura_seed(db: Session) -> None:
    """Gli status di partenza, creati se il catalogo non ne ha (DB di sviluppo o di test appena svuotato), con i loro
    comportamenti fra i flag (D113). Le revisioni fino alla 0036 scrivono lo stesso catalogo nei DB esistenti."""
    if _tutti(db):
        return
    righe = seed_righe()
    nati = {r["nome"]: crea(db, **{k: v for k, v in r.items() if k != "diventa"}) for r in righe}
    for r in righe:
        if r["diventa"]:
            nati[r["nome"]].diventa_id = nati[r["diventa"]].voce_id
    db.flush()


# ---------------------------------------------------------------- richiesta di decisione (D12, D13)

class Alternativa(BaseModel):
    """Una combinazione possibile: lo status già addosso che si combina con quello in arrivo, e ciò che diventano."""
    model_config = ConfigDict(extra="forbid")
    regola_id: int
    presente_id: int
    risultato_id: int | None = None  # D122: vuoto = i due status si tolgono e non nasce nulla


class ContenutoCombinazione(BaseModel):
    """Contenuto di una richiesta `combinazione_status`, con soli id.
    Il portatore è uno fra `pg_id`, `npc_id` e `creatura_id` (l'esemplare). `scontro_id` + `combattente_id` dicono in
    quale scontro è stata riconosciuta, e sono l'unico riferimento per un'evocazione, che vive solo nello scontro.
    `presente_id` e `risultato_id` sono la combinazione scelta: già compilati se l'alternativa è una sola, vuoti se
    sono più di una (il decisore accetta «con modifiche» indicando quale). `regola_id` = la regola scelta: dice anche
    quando il risultato è vuoto (D122: i due status si tolgono e non nasce nulla). `durata_s` = durata del risultato in
    secondi (vuoto: la durata suggerita dello status, altrimenti un turno; 0 = finché non viene rimosso);
    `valore` = la sua intensità."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int | None = None
    npc_id: int | None = None
    creatura_id: int | None = None
    scontro_id: int | None = None
    combattente_id: str | None = Field(None, min_length=1, max_length=40)
    in_arrivo_id: int
    alternative: list[Alternativa] = Field(min_length=1, max_length=20)
    presente_id: int | None = None
    risultato_id: int | None = None
    regola_id: int | None = None
    durata_s: int | None = Field(None, ge=0, le=366 * 24 * 3600)
    valore: float = Field(0, ge=-1e9, le=1e9, allow_inf_nan=False)

    @model_validator(mode="after")
    def _un_portatore(self):
        quanti = sum(x is not None for x in (self.pg_id, self.npc_id, self.creatura_id))
        if quanti > 1:
            raise ValueError("Il portatore è uno solo fra pg_id, npc_id e creatura_id.")
        if quanti == 0 and (self.scontro_id is None or self.combattente_id is None):
            raise ValueError("Serve un portatore (pg_id, npc_id o creatura_id) oppure il combattente di uno scontro.")
        return self

    def scelta(self) -> tuple[int, int | None] | None:
        """La combinazione scelta: (presente_id, risultato_id; vuoto = nulla, D122), oppure None se non è detta.
        `presente_id` con `risultato_id`, come sempre; con il risultato vuoto decide `regola_id` (l'alternativa di
        quella regola)."""
        if self.presente_id is not None and self.risultato_id is not None:
            return self.presente_id, self.risultato_id
        if self.regola_id is not None:
            a = next((a for a in self.alternative if a.regola_id == self.regola_id), None)
            return (a.presente_id, a.risultato_id) if a is not None else None
        return None

    def portatore(self) -> dict:
        return {k: v for k, v in (("pg_id", self.pg_id), ("npc_id", self.npc_id), ("creatura_id", self.creatura_id))
                if v is not None}


def proponi_combinazioni(db: Session, scontro_id: int | None, stato: dict) -> list[Ticket]:
    """Trasforma in richieste di decisione le combinazioni che il motore ha riconosciuto durante l'ultima applicazione
    (`stato["combinazioni"]`, che viene svuotato): in uno scontro, oppure fuori (`scontro_id` None) quando uno status
    arriva dal Master. Una richiesta per applicazione, con tutte le alternative; non blocca nulla: lo status è già
    stato applicato. Una richiesta identica ancora aperta non si ripete."""
    pendenti = stato.pop("combinazioni", None) or []
    if not pendenti:
        return []
    tab = stato.get("catalogo_status") or {}
    master = db.scalar(select(User).where(User.role == "master").order_by(User.id))
    if master is None:  # nessuno a cui chiedere
        return []
    aperte = [t.contenuto or {} for t in db.scalars(select(Ticket).where(
        Ticket.decisione_tipo == TIPO_DECISIONE, Ticket.status.in_(decisioni.APERTE)))]
    nome = lambda sid: "nulla" if sid is None else definizione(tab, sid).get("nome") or f"status {sid}"  # noqa: E731

    def chiave(c: dict):
        chi = tuple(c.get(k) for k in ("pg_id", "npc_id", "creatura_id"))
        return (chi if any(x is not None for x in chi) else (c.get("scontro_id"), c.get("combattente_id")),
                c.get("in_arrivo_id"), c.get("alternative"))
    fatte = []
    for p in pendenti:
        alt = [{"regola_id": a["regola_id"], "presente_id": a["presente_id"], "risultato_id": a["risultato_id"]}
               for a in p["alternative"]]
        cb = (stato.get("combattenti") or {}).get(p["combattente"]) or {}
        dove = {"scontro_id": scontro_id, "combattente_id": p["combattente"]} if scontro_id is not None else {}
        contenuto = {**portatore_di(cb), **dove, "in_arrivo_id": p["in_arrivo"],
                     "alternative": alt, "presente_id": alt[0]["presente_id"] if len(alt) == 1 else None,
                     "risultato_id": alt[0]["risultato_id"] if len(alt) == 1 else None,
                     # D122: con il risultato vuoto la scelta la dice la regola
                     **({"regola_id": alt[0]["regola_id"]} if len(alt) == 1 and alt[0]["risultato_id"] is None
                        else {})}
        if any(chiave(c) == chiave(contenuto) for c in aperte):
            continue
        chi = cb.get("nome") or p["combattente"]
        righe = [f"{nome(a['presente_id'])} + {nome(p['in_arrivo'])} → {nome(a['risultato_id'])}" for a in alt]
        tk = decisioni.proponi(
            db, TIPO_DECISIONE, contenuto, autore_tipo="sistema", autore_id=master.id,
            titolo=f"Combinazione di status su {chi}: {righe[0]}" + (f" (+{len(righe) - 1})" if len(righe) > 1 else ""),
            testo=f"{chi} ha addosso status che si possono combinare:\n" + "\n".join(f"- {r}" for r in righe)
                  + "\nAccettando, i due status si tolgono e si applica il risultato (se è «nulla», non nasce niente)."
                  + (" Lo scontro intanto prosegue." if scontro_id is not None else ""))
        aperte.append(contenuto)
        fatte.append(tk)
    return fatte
