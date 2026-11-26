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
  aggiunge una voce al catalogo, nemmeno un nome scritto in una meccanica;
- nel programma uno status si indica con il suo id. Il **nome** è solo ciò che le meccaniche salvate e le API
  scrivono: diventa un id in un punto solo, `risolvi`. Un nome che non è nel catalogo resta un'etichetta senza
  meccanica, come prima del passo 6, e non diventa mai una voce;
- un derivato è anche il suo genitore: la catena dei `parent_id` si risale con una sola funzione, `catena_di`;
- **uno status non porta né comportamenti né modificatori propri (D112, D82)**: ciò che cambia qualcosa per chi lo
  porta («salta il turno», «−10% a ogni statistica») sta su un'abilità passiva del catalogo, che lo status concede
  in modo vincolato (app/concessioni.py). Sullo status restano i flag che lo descrivono (`FLAG_PROPRI`: quando
  finisce, come si legge il suo valore). `definizioni` **ricompone** ciò che lo status dà, suo ed ereditato, dalle
  passive che concede (app/passive.py): il motore riceve la tabella di sempre, con `flags` e `modificatori`, e non
  guarda mai il nome;
- il tipo di danno predefinito di uno status è un riferimento (D41, app/tipi_danno.py): un tipo di sistema oppure la
  voce da cui nasce. Uno status che indica se stesso è un tipo di danno (Veleno). Qui si compone anche la tabella di
  tutti i tipi di danno del catalogo (`tipi_danno`), che il motore riceve insieme agli status.
"""
from __future__ import annotations

import logging
from typing import Iterable, Mapping

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, decisioni, dei, passive, sfere
from . import modificatori as MOD
from . import tipi_danno as TD
from .rules import TURNO_SECONDI
from .models import _POLARITA_STATUS, Status, StatusCombinazione, Ticket, User, Voce, VoceAlias, VoceFlag

log = logging.getLogger("statisfy.status")

POLARITA = _POLARITA_STATUS
TIPO_DECISIONE = "combinazione_status"
# ciò che di una riga di `modificatore` viaggia con la definizione nello stato di uno scontro
MOD_CAMPI = ("id", "bersaglio_tipo", "statistica_id", "risorsa_id", "derivata", "parametro", "abilita_id", "tipo", "valore")
PASSIVA = MOD.ABILITA_CON_MODIFICATORI  # il tipo di abilità che uno status concede per agire su chi lo porta
CATEGORIA_FORMA = "forma"  # una trasformazione toglie quella di prima: il motore lo riconosce dalla categoria

# Ciò che l'editor delle meccaniche elenca e che il combattente porta sull'istanza (`mod`), nell'ordine mostrato da
# sempre. Dopo D112 sono di due specie: i **comportamenti** (`catalogo.COMPORTAMENTI`), che stanno sulle abilità
# passive concesse dallo status, e i due flag `si_rompe_*`, che dicono quando lo status finisce e restano suoi.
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
FLAG_INTERNI = ("invisibilita", "valore_negativo", "termina_con_scontro", "persiste_alla_morte", "malus_morte",
                "bonus_morte", "rimosso_dal_riposo", "avvisa_scadenza")
FLAG_STATUS = MODIFICATORI + FLAG_INTERNI
COMPORTAMENTI = catalogo.COMPORTAMENTI
# D112: i flag che stanno **sullo status** (quelli che l'editor del catalogo mette e toglie): dicono quando finisce
# e come si legge. Tutto il resto di `FLAG_STATUS` è un comportamento, e sta su un'abilità passiva concessa.
FLAG_PROPRI = tuple(f for f in FLAG_STATUS if f not in COMPORTAMENTI)
COMPORTAMENTO_IN_FLAG = ("«{flag}» è un comportamento: non sta sullo status ma su un'abilità passiva che lo status "
                         "concede (D112). Indicalo in «comportamenti»: lo status concede la passiva che lo porta.")
SENZA_MODIFICATORI = ("Uno status è una fonte: non porta modificatori diretti (D82, D112). Un bonus è un'abilità "
                      "passiva che porta il modificatore, concessa dallo status. Scrivilo in «bonus»: nasce la passiva "
                      "e la concessione che la dà a chi porta lo status.")

# D112: le abilità passive di partenza, una per comportamento. I nomi sono proposte (D26): il Master li cambia da
# Mondo → Abilità. Il programma cerca la passiva dal flag che porta, mai da questo nome. Se il nome è già di uno
# status o di un'altra abilità, nasce con « (passiva)» in coda (`nome_passiva_libero`). Gli stessi nomi li scrive la
# revisione 0033 nei DB esistenti (contratto provato da un test).
SEED_PASSIVE = {
    "salta_turno": "Turno saltato", "immobilizzato": "Movimento bloccato", "silenzio": "Voce spezzata",
    "disarmo": "Mani vuote", "provocazione": "Bersaglio obbligato", "charme": "Volontà piegata",
    "confuso": "Bersagli a caso", "non_bersagliabile": "Non bersagliabile", "invulnerabile": "Nessun danno",
    "non_ostile": "Non attacca per primo", "rivelato": "Sempre visibile", "marchio": "Danni subiti aumentati",
    "vulnerabilita": "Debolezza a un tipo di danno", "resistenza": "Resistenza a un tipo di danno",
    "anti_cura": "Cure ridotte", "danno_bonus": "Danni inflitti modificati", "furto_vita": "Furto di vita",
    "riflesso": "Danno riflesso", "scudo": "Assorbimento dei danni", "salvavita": "Ultimo respiro",
    "legame": "Danno condiviso", "azioni_extra": "Azione principale in più", "reazioni_extra": "Reazione in più",
    "lanci_doppi": "Due incantesimi con un'azione", "tick_danno": "Danno a ogni turno",
    "tick_cura": "Cura a ogni turno", "stat_mod": "Statistica modificata"}
SUFFISSO_PASSIVA = "passiva"  # «Furto di vita (passiva)»: il nome proposto è già di uno status o di un'abilità
# Gli status che il motore applica da solo (scudo, salvavita, legame, danno riflesso, rivela, modifica di una
# statistica) si trovano dal flag: è lo «status di base» di quel flag, cioè la prima definizione senza genitore che
# lo ha fra i suoi.
# `malus_morte` e `bonus_morte` (D50): i due status che la morte di un PG applica dopo la pulizia.
FLAG_DI_BASE = ("scudo", "salvavita", "legame", "riflesso", "rivelato", "stat_mod", "malus_morte", "bonus_morte")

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
# a chi è rivelato, e «Forma: …» come categoria.
SEED_AGGIUNTE = {"Invisibile": {"flags": ["invisibilita"]}, "Forma": {"categoria": CATEGORIA_FORMA},
                 # D51: hanno senso solo fra i due combattenti che li hanno creati
                 "Legame": {"flags": ["termina_con_scontro"]}, "Provocato": {"flags": ["termina_con_scontro"]},
                 # D50: la penalità e il bonus della morte; una seconda morte non li cancella
                 "Debolezza post-mortem": {"flags": ["malus_morte", "persiste_alla_morte"]},
                 "Slancio di rinascita": {"flags": ["bonus_morte", "persiste_alla_morte"]}}
# D47: durate suggerite di partenza, in secondi (un turno di scontro = 6 s). Chi non compare non ne ha: resta finché
# non viene rimosso (Forma, Salvavita, Neutrale). Valori provvisori (D26).
_T = TURNO_SECONDI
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


def alternative(tab: Mapping, presente_id, arrivo_id) -> list[dict]:
    """Le regole di combinazione che valgono fra uno status già addosso e uno appena applicato (D12). L'ordine non
    conta, e una regola scritta per uno status vale anche per i suoi derivati."""
    ca = definizione(tab, presente_id).get("catena") or ()
    cb = definizione(tab, arrivo_id).get("catena") or ()
    return [r for r in tab.get("regole") or []
            if (r["a"] in ca and r["b"] in cb) or (r["a"] in cb and r["b"] in ca)]


# ---------------------------------------------------------------- durate (D15) e portatori

def turni_di(durata_s) -> int:
    """Come si mostra una durata in combattimento: turni = secondi / 6, per eccesso (8 secondi sono ancora due fine
    turno). 0 = perenne, finché non viene rimosso."""
    return 0 if not durata_s else max(1, -(-int(durata_s) // TURNO_SECONDI))


def durata_di(st: Mapping) -> int | None:
    """I secondi che restano a un'istanza nello stato di uno scontro; None = perenne. Un'istanza scritta prima del
    passo 6b ha solo i turni."""
    if "durata_s" in st:
        return int(st["durata_s"]) if st["durata_s"] else None
    return int(st.get("turni") or 0) * TURNO_SECONDI or None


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


def alla_scadenza(tab: Mapping, scadute: Iterable[Mapping], rimaste: Iterable[Mapping] = ()) -> list[dict]:
    """**«Alla scadenza applica» (D113 §6), un solo calcolo per lo scontro e per il tempo fuori dagli scontri.**
    `scadute` = le istanze appena uscite da `passa` (con `status_id`, `oltre` e, se c'è, `nascosto`); `rimaste` =
    quelle che il portatore ha ancora addosso. La definizione di uno status nella tabella del motore può dire
    `alla_scadenza` = {status_id, secondi}: lo stesso portatore riceve quello status con quella durata.
    Ritorna [{status_id, secondi, da (lo status scaduto), nascosto}] da applicare **come ogni status** (chi chiama usa
    `engine.add_status`: stack massimi, durata più lunga fra due, combinazioni).
    **Il tempo oltre la scadenza** passa anche sul nuovo status: nasce con `secondi − oltre`. Se quel tempo basta a
    farlo scadere a sua volta, non si applica e scatta il suo «alla scadenza», con il tempo che avanza ancora: due giorni
    saltati con «All In» addosso danno All In → Sfortuna → nulla. Ma se il portatore ha ancora addosso quello status
    (`rimaste`), il nuovo si somma a quello (vince la durata più lunga) e non scade: la catena si ferma lì.
    Al più `MAX_SCADENZE` passaggi per chiamata; oltre, il registro del server lo dice e il resto non si applica.
    Scatta solo per ciò che scade per durata: chi toglie uno status a mano, lo dissolve, lo rompe o lo combina non
    passa di qui."""
    addosso = {st.get("status_id") for st in rimaste}
    coda = [(st.get("status_id"), max(0, int(st.get("oltre") or 0)), bool(st.get("nascosto"))) for st in scadute]
    out: list[dict] = []
    passaggi = 0
    while coda:
        sid, oltre, nascosto = coda.pop(0)
        dopo = definizione(tab, sid).get("alla_scadenza") or {}
        nuovo, secondi = dopo.get("status_id"), int(dopo.get("secondi") or 0)
        if nuovo is None or secondi < 1 or not definizione(tab, nuovo):
            continue
        passaggi += 1
        if passaggi > MAX_SCADENZE:
            log.warning("«Alla scadenza applica»: più di %s passaggi in una volta (status %s → %s): il resto non si "
                        "applica. Fai passare il tempo in più volte.", MAX_SCADENZE, sid, nuovo)
            break
        resta = secondi - oltre
        if resta > 0 or nuovo in addosso:
            out.append({"status_id": nuovo, "secondi": max(1, resta), "da": sid, "nascosto": nascosto})
        else:  # nasce e scade nello stesso tempo: passa al suo «alla scadenza», con ciò che avanza
            coda.append((nuovo, -resta, nascosto))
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


def condizioni_di(d: Mapping) -> dict[str, list[int]]:
    """I comportamenti che la definizione `d` (di `definizioni`) dà **solo con una condizione d'uso** (D112):
    {flag: [id delle abilità indicate dalle condizioni]}. Un comportamento è qui solo se **ogni** passiva concessa
    che lo porta ha una condizione d'uso; basta una che lo porta senza, e vale sempre."""
    per_flag: dict[str, list] = {}
    for c in d.get("comportamenti") or ():
        per_flag.setdefault(c["flag"], []).append((c.get("condizione") or {}).get("abilita_id"))
    return {f: sorted(set(ids)) for f, ids in per_flag.items() if all(i is not None for i in ids)}


def mod_di(d: Mapping) -> dict:
    """**`mod` di un'istanza di status**, dalla sua definizione nella tabella del motore (`tabella`): {flag: True}
    per ciò che vale sempre, {flag: [id delle abilità]} per un comportamento che lo status dà solo con una condizione
    d'uso (D112: «usando una di quelle abilità o un suo discendente»). È l'unico punto che lo compone: lo usano il
    motore quando applica uno status e chi porta nello stato le istanze salvate (app/status_istanze.py)."""
    condizioni = d.get("condizioni") or {}
    return {f: (list(condizioni[f]) if condizioni.get(f) else True) for f in d.get("flags") or () if f in MODIFICATORI}


def tabella(defs: Iterable[dict], regole: Iterable[dict] = (), tipi_danno: dict | None = None) -> dict:
    """Ciò che il motore sa degli status, in una forma che si salva nello stato dello scontro (solo JSON):
    def{"<id>": definizione con flag ereditati e catena}, nomi{nome o alias in forma di confronto: id},
    base{flag: id dello status di base}, forma (id dello status di base della categoria `forma`), regole[],
    tipi_danno (la tabella dei tipi di danno di app/tipi_danno.py, D41: viaggia insieme agli status perché il motore
    la riceve negli stessi punti). In ogni definizione `tipo` è il riferimento del tipo di danno predefinito."""
    defs = list(defs)
    tab: dict = {"def": {}, "nomi": {}, "base": {}, "forma": None, "regole": [dict(r) for r in regole],
                 "tipi_danno": tipi_danno if tipi_danno is not None else TD.tabella(status=defs)}
    for d in defs:
        tab["def"][str(d["id"])] = {
            "id": d["id"], "nome": d["nome"], "polarita": d["polarita"], "stack_max": d["stack_max"],
            "soglia": d["soglia"], "diventa_id": d["diventa_id"], "dispellabile": d["dispellabile"],
            "durata_suggerita_s": d.get("durata_suggerita_s"),
            "tipo": d["tipo_danno"] or "", "categoria": d["categoria"], "flags": list(d["flags"]),
            "catena": list(d["catena"]),
            # D112 (pacchetto E): i comportamenti che lo status dà **solo con una condizione d'uso**: {flag: [id
            # delle abilità «usando …»]}. Un comportamento che almeno una passiva concessa porta senza condizione
            # non è qui: vale sempre. `mod_di` lo scrive sull'istanza, e il motore lo legge da lì (`engine.porta`)
            "condizioni": condizioni_di(d),
            # le righe di `modificatore` delle passive che lo status concede, ereditate e proprie, ridotte a ciò che
            # serve al calcolo (passo 8, D112). Il motore le applica a chi porta lo status; una riga la cui passiva
            # ha una condizione d'uso («usando X») la porta in `condizione` ({abilita_id, nome}), e il motore la
            # applica solo mentre chi porta lo status agisce così (`engine.vivi_con`)
            "modificatori": [{**{k: r.get(k) for k in MOD_CAMPI},
                              **({"condizione": dict(r["condizione"])} if r.get("condizione") else {})}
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
    forma = next((d for d in radici if d["categoria"] == CATEGORIA_FORMA), None)
    tab["forma"] = forma["id"] if forma else None
    return tab


# ---------------------------------------------------------------- lettura

def _tutti(db: Session) -> list[Status]:
    return list(db.scalars(select(Status).order_by(Status.voce_id)))


def genitori(db: Session) -> dict[int, int | None]:
    """{id dello status: id di quello da cui deriva, o None}: ciò che serve a `catena_di`."""
    return dict(db.execute(select(Status.voce_id, Status.parent_id)).all())


def definizioni(db: Session) -> list[dict]:
    """Tutti gli status del catalogo come dict, nell'ordine del catalogo, archiviati compresi (chi ne ha uno addosso
    lo conserva). Un derivato eredita dal genitore i flag, ciò che il genitore concede e i campi che lascia vuoti
    (categoria, durata suggerita, stack massimi, soglia, tipo di danno); polarità e «dissolvibile» sono sempre i suoi.
    `catena` = lui e i suoi antenati. `tipo_danno` è un riferimento (app/tipi_danno.py): un tipo di sistema oppure
    `voce:<id>`.
    **Ciò che lo status dà a chi lo porta è ricomposto dalle abilità passive che concede in modo vincolato (D112)**,
    sue e degli status da cui deriva (`passive.ricomponi`):
    - `flags` = tutto ciò che il motore legge, come sempre: i flag dello status (suoi ed ereditati) più i
      comportamenti delle passive concesse; `flags_propri` = solo i flag scritti su di lui (`FLAG_PROPRI`);
    - `comportamenti` = [{flag, key (lo stesso), testo, abilita_id, abilita (nome), concessione_id, da_id,
      condizione}], in sola lettura: `da_id` = lo status che concede la passiva (lui o un antenato); `condizione` =
      la condizione d'uso della passiva ({abilita_id, nome} oppure None);
    - `modificatori` = le righe delle passive che concede lui, `modificatori_ereditati` = quelle degli antenati
      (`da_id`), in sola lettura. Ogni riga porta `passiva` ({id, nome}), `concessione_id` e `condizione`."""
    from . import concessioni  # import locale: concessioni usa questo modulo
    tutti = _tutti(db)
    per_id = {s.voce_id: s for s in tutti}
    genitori = {s.voce_id: s.parent_id for s in tutti}
    propri = catalogo.flag_di(db, per_id)
    alias: dict[int, list[str]] = {}
    if per_id:
        for vid, testo in db.execute(select(VoceAlias.voce_id, VoceAlias.testo).where(VoceAlias.voce_id.in_(list(per_id)))
                                     .order_by(VoceAlias.id)):
            alias.setdefault(vid, []).append(testo)
    # le passive che ogni status concede in modo vincolato: sono loro a portare comportamenti e modificatori
    concesse = {sid: [c for c in righe if c["vincolata"] and c["oggetto_tipo"] == "abilita"
                      and c["oggetto_sottotipo"] == PASSIVA]
                for sid, righe in concessioni.di_fonti(db, list(per_id)).items()}
    parti = passive.ricomponi(db, [c["oggetto_id"] for righe in concesse.values() for c in righe])["per_abilita"]

    def date_da(sid: int) -> tuple[list[dict], list[dict]]:
        comportamenti, mods = [], []
        for c in concesse.get(sid, ()):
            a = parti.get(c["oggetto_id"])
            if a is None:
                continue
            comportamenti += [{"flag": f, "key": f, "testo": catalogo.FLAGS[f], "abilita_id": a["id"], "abilita": a["nome"],
                               "concessione_id": c["id"], "da_id": sid, "condizione": a["condizione"]}
                              for f in a["flags"]]
            mods += [{**r, "concessione_id": c["id"]} for r in a["modificatori"]]
        return comportamenti, mods
    dati = {sid: date_da(sid) for sid in per_id}
    out = []
    for s in tutti:
        catena = catena_di(genitori, s.voce_id)
        antenati = [per_id[i] for i in catena]

        def ereditato(campo: str):
            return next((getattr(a, campo) for a in antenati if getattr(a, campo) is not None), None)
        con_soglia = next((a for a in antenati if a.soglia is not None), None)
        con_tipo = next((a for a in antenati if a.tipo_danno_sistema is not None or a.tipo_danno_voce_id is not None), None)
        # dal genitore più lontano allo status: prima ciò che si eredita, poi il proprio
        comportamenti = [c for a in reversed(catena) for c in dati[a][0]]
        out.append({
            "id": s.voce_id, "nome": s.voce.nome, "descrizione": s.voce.descrizione, "parent_id": s.parent_id,
            "catena": catena, "categoria": ereditato("categoria"), "polarita": s.polarita,
            "durata_suggerita_s": ereditato("durata_suggerita_s"), "stack_max": ereditato("stack_max"),
            "soglia": con_soglia.soglia if con_soglia else None,
            "diventa_id": con_soglia.diventa_id if con_soglia else None,
            "dispellabile": bool(s.dispellabile),
            "tipo_danno": TD.da_colonne(con_tipo.tipo_danno_sistema, con_tipo.tipo_danno_voce_id) if con_tipo else None,
            "flags": sorted({f for i in catena for f in propri.get(i, ())} | {c["flag"] for c in comportamenti}),
            "flags_propri": list(propri.get(s.voce_id, ())), "alias": alias.get(s.voce_id, []),
            "comportamenti": comportamenti,
            # i modificatori (passo 8, D112): quelli delle passive che concede lui, e quelli che eredita dal genitore
            # più lontano al più vicino. Un derivato li porta tutti, come porta i comportamenti
            "modificatori": list(dati[s.voce_id][1]),
            "modificatori_ereditati": [{**r, "da_id": a} for a in reversed(catena[1:]) for r in dati[a][1]],
            # ciò che lo status dice di suo, senza eredità: è quello che l'editor del catalogo modifica
            "propri": {"categoria": s.categoria, "durata_suggerita_s": s.durata_suggerita_s, "stack_max": s.stack_max,
                       "soglia": s.soglia, "diventa_id": s.diventa_id,
                       "tipo_danno": TD.da_colonne(s.tipo_danno_sistema, s.tipo_danno_voce_id)},
            "archiviata": s.voce.stato == "archiviata"})
    return out


def flag_di(db: Session, status_id: int) -> list[str]:
    """I flag di uno status, compresi quelli che eredita."""
    return next((d["flags"] for d in definizioni(db) if d["id"] == status_id), [])


def ha_flag(db: Session, status_id: int, flag: str) -> bool:
    if flag not in catalogo.FLAGS:
        raise StatusNonValido(f"Flag sconosciuto: {flag}.")
    return flag in flag_di(db, status_id)


def deriva_da(db: Session, status_id: int, antenato_id: int) -> bool:
    """Lo status è `antenato_id` o ne deriva (a qualunque distanza)?"""
    return antenato_id in catena_di({s.voce_id: s.parent_id for s in _tutti(db)}, status_id)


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
    return tabella(defs, regole(db), TD.tabella(sfere.definizioni(db), dei.domini(db), defs))


def id_di(db: Session, nome) -> int | None:
    """Id dello status con quel nome o alias, per chi non ha già la tabella (API). Passa da `risolvi`."""
    return risolvi(per_scontro(db), nome)


def per_forgia(db: Session) -> dict:
    """Ciò che `GET /api/forge/meta` dice degli status, nella forma di sempre: gli status che si possono scegliere
    (per nome, con polarità, stack, soglia, modificatori, tipo di danno, descrizione) e i modificatori con il loro
    testo."""
    defs = definizioni(db)
    nome = {d["id"]: d["nome"] for d in defs}
    tipi = tipi_danno(db)
    out = {}
    for d in defs:
        if d["archiviata"]:
            continue
        e: dict = {"polarita": d["polarita"]}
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
        out[d["nome"]] = e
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
         parent_id: int | None = None, categoria: str | None = None, flags: Iterable[str] = (),
         stack_max: int | None = None, soglia: int | None = None, diventa_id: int | None = None,
         durata_suggerita_s: int | None = None, dispellabile: bool | None = None, tipo_danno: str | None = None,
         danno_proprio: bool = False, alias: Iterable[str] = (), creata_da: int | None = None,
         modificatori: Iterable[Mapping] | None = None, comportamenti: Iterable[str] = (),
         bonus: Iterable[Mapping] | None = None) -> Status:
    """Nuovo status del catalogo (voce + status): l'unico modo in cui uno status nasce (D4).
    Con `parent_id` è un derivato: eredita i flag, ciò che il genitore concede e i campi lasciati vuoti; `flags` sono
    quelli in più, fra i soli flag dello status (`FLAG_PROPRI`). Polarità e
    «dissolvibile» non indicati sono quelli del genitore (senza genitore: la polarità va indicata).
    **Ciò che lo status fa a chi lo porta sono abilità passive concesse (D112)**, con i due gesti rapidi:
    `comportamenti` = i comportamenti che dà (`concedi_comportamenti`), `bonus` = [{nome?, descrizione?,
    modificatori}] (`aggiungi_bonus`). `modificatori` non vuoti sono rifiutati, con la spiegazione (D82).
    Il tipo di danno predefinito (D41) è un riferimento: `tipo_danno` = un tipo che esiste già (il suo riferimento o
    il suo nome: un tipo di sistema, una sfera, un dominio divino, un altro status); `danno_proprio` = lo status
    infligge un danno suo e diventa lui stesso un tipo di danno, come Veleno."""
    genitore = _esiste(db, parent_id, "Genitore") if parent_id is not None else None
    polarita = polarita or (genitore.polarita if genitore else None)
    if polarita not in POLARITA:
        raise StatusNonValido(f"La polarità di uno status è una fra: {', '.join(POLARITA)}.")
    flags = _flag_propri(flags)
    comportamenti = _comportamenti(comportamenti)
    if modificatori:
        raise StatusNonValido(SENZA_MODIFICATORI)
    for campo, v in (("Gli stack massimi", stack_max), ("La soglia", soglia), ("La durata suggerita", durata_suggerita_s)):
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
            raise StatusNonValido(f"{campo}: un numero intero da 1 in su, oppure vuoto.")
    if diventa_id is not None:
        _esiste(db, diventa_id, "Lo status in cui si trasforma")
        if soglia is None:
            raise StatusNonValido("Per trasformarsi in un altro status serve la soglia di stack.")
    categoria = _categoria(categoria)
    sistema, tipo_voce = None, None
    if str(tipo_danno or "").strip():
        if danno_proprio:
            raise StatusNonValido("Il tipo di danno è lo status stesso oppure un tipo che esiste già, non entrambi.")
        sistema, tipo_voce = _tipo_danno(db, tipo_danno)
    if danno_proprio:
        nome_tipo_danno_libero(db, [nome, *alias])
    try:
        voce = catalogo.crea(db, "status", nome, descrizione=descrizione, creata_da=creata_da, stato="definita")
        catalogo.imposta_alias(db, voce, alias or ())
    except catalogo.VoceNonValida as e:
        raise StatusNonValido(str(e)) from None
    s = Status(voce_id=voce.id, parent_id=parent_id, categoria=categoria, polarita=polarita,
               durata_suggerita_s=durata_suggerita_s, stack_max=stack_max, soglia=soglia, diventa_id=diventa_id,
               dispellabile=(genitore.dispellabile if genitore else True) if dispellabile is None else bool(dispellabile),
               tipo_danno_sistema=sistema, tipo_danno_voce_id=voce.id if danno_proprio else tipo_voce, voce=voce)
    db.add(s)
    db.flush()
    for f in flags:
        catalogo.imposta_flag(db, voce, f)
    if comportamenti:
        concedi_comportamenti(db, s.voce_id, comportamenti, creata_da=creata_da)
    if bonus:
        aggiungi_bonus(db, s.voce_id, bonus, creata_da=creata_da)
    return s


# ---------------------------------------------------------------- ciò che lo status dà: passive concesse (D112)

def _flag_propri(flags) -> list[str]:
    """I flag scritti su uno status, controllati: solo quelli che lo descrivono (`FLAG_PROPRI`). Un comportamento
    è rifiutato con la spiegazione: sta su un'abilità passiva concessa."""
    if isinstance(flags, str) or not all(isinstance(f, str) for f in flags or ()):
        raise StatusNonValido("Flag: un elenco di nomi.")
    voluti = list(dict.fromkeys(flags or ()))
    for f in voluti:
        if f in COMPORTAMENTI:
            raise StatusNonValido(COMPORTAMENTO_IN_FLAG.format(flag=f))
        if f not in FLAG_PROPRI:
            raise StatusNonValido(f"«{f}» non è un flag degli status.")
    return voluti


def _comportamenti(flags) -> list[str]:
    if isinstance(flags, str) or not all(isinstance(f, str) for f in flags or ()):
        raise StatusNonValido("Comportamenti: un elenco di nomi.")
    voluti = list(dict.fromkeys(flags or ()))
    for f in voluti:
        if f not in COMPORTAMENTI:
            raise StatusNonValido(f"«{f}» non è un comportamento. Valgono: {', '.join(COMPORTAMENTI)}.")
    return voluti


def nome_passiva_libero(db: Session, proposto: str) -> str:
    """Il nome con cui nasce una passiva di partenza: quello proposto; se è già il nome (o un altro nome) di uno
    status o di un'abilità, «Nome (passiva)», poi «Nome (passiva 2)»… La revisione 0033 fa lo stesso."""
    def preso(nome: str) -> bool:
        n = catalogo.norm(nome)
        tipi = Voce.tipo.in_(("status", "abilita"))
        return (db.scalar(select(Voce.id).where(tipi, Voce.nome_norm == n).limit(1)) is not None
                or db.scalar(select(VoceAlias.id).join(Voce, Voce.id == VoceAlias.voce_id)
                             .where(tipi, VoceAlias.testo_norm == n).limit(1)) is not None)
    base = str(proposto)[:catalogo.NOME_MAX - 14]
    candidato, i = base, 1
    while preso(candidato):
        candidato = f"{base} ({SUFFISSO_PASSIVA})" if i == 1 else f"{base} ({SUFFISSO_PASSIVA} {i})"
        i += 1
    return candidato


def passive_dei_comportamenti(db: Session) -> dict[str, dict]:
    """{comportamento: {id, nome, archiviata}}: per ogni comportamento, **l'abilità passiva che lo status concede con
    il gesto «aggiungi un comportamento»**. È la più vecchia passiva non archiviata che porta quel flag (archiviata,
    se non ce n'è un'altra); chi non compare non ha ancora una passiva, e nasce al primo uso (`SEED_PASSIVE`)."""
    out: dict[str, dict] = {}
    q = (select(VoceFlag.flag, Voce.id, Voce.nome, Voce.stato).join(Voce, Voce.id == VoceFlag.voce_id)
         .where(VoceFlag.flag.in_(COMPORTAMENTI), Voce.tipo == "abilita", Voce.sottotipo == PASSIVA).order_by(Voce.id))
    for flag, vid, nome, stato in db.execute(q):
        gia = out.get(flag)
        if gia is None or (gia["archiviata"] and stato != "archiviata"):
            out[flag] = {"id": vid, "nome": nome, "archiviata": stato == "archiviata"}
    return out


def passiva_del_comportamento(db: Session, flag: str, *, creata_da: int | None = None) -> int:
    """L'id dell'abilità passiva che porta quel comportamento: quella che c'è (`passive_dei_comportamenti`),
    altrimenti nasce adesso con il nome di partenza. Una per comportamento, non una per status."""
    from . import abilita as AB  # import locale: le abilità usano questo modulo
    if flag not in COMPORTAMENTI:
        raise StatusNonValido(f"«{flag}» non è un comportamento.")
    gia = passive_dei_comportamenti(db).get(flag)
    if gia is not None:
        return gia["id"]
    try:
        a = AB.crea(db, PASSIVA, nome_passiva_libero(db, SEED_PASSIVE[flag]), descrizione=f"{catalogo.FLAGS[flag]}.",
                    flags=[flag], creata_da=creata_da)
    except AB.AbilitaNonValida as e:
        raise StatusNonValido(str(e)) from None
    return a.voce_id


def concedi_comportamenti(db: Session, status_id: int, flags, *, creata_da: int | None = None) -> list[str]:
    """**Il gesto «aggiungi un comportamento» (D112)**: lo status concede, in modo vincolato, l'abilità passiva che
    porta ciascuno dei comportamenti indicati (`passiva_del_comportamento`). Aggiunge soltanto: un comportamento che
    lo status dà già, di suo o perché lo eredita, resta com'è; per toglierlo si toglie la concessione. È una comodità:
    nel modello esiste solo la concessione, che dopo si vede e si modifica fra le abilità concesse. Ritorna le note."""
    from . import concessioni  # import locale: concessioni usa questo modulo
    s = _esiste(db, status_id, "Status")
    voluti = _comportamenti(flags)
    if not voluti:
        return []
    d = next(x for x in definizioni(db) if x["id"] == s.voce_id)
    mancano = [f for f in voluti if f not in d["flags"]]
    if not mancano:
        return []
    attuali = concessioni.di_fonti(db, [s.voce_id]).get(s.voce_id, [])
    righe = [{k: c[k] for k in ("id", "oggetto_id", "vincolata", "parametri", "limite_consegne")} for c in attuali]
    gia = {c["oggetto_id"] for c in attuali}
    for f in mancano:
        pid = passiva_del_comportamento(db, f, creata_da=creata_da)
        if pid not in gia:
            gia.add(pid)
            righe.append({"oggetto_id": pid, "vincolata": True, "parametri": None})
    try:
        return concessioni.imposta(db, s.voce, righe, applicata_da=creata_da)
    except concessioni.ConcessioneNonValida as e:
        raise StatusNonValido(str(e)) from None


def aggiungi_bonus(db: Session, status_id: int, bonus, *, creata_da: int | None = None) -> list[str]:
    """**Il gesto «aggiungi un bonus» (D82, D112)**: per ogni voce di `bonus` = [{nome?, descrizione?, vincolata?,
    modificatori}] nasce un'abilità passiva che porta quei modificatori e la concessione che la dà a chi porta lo
    status (app/concessioni.py). Per uno status la concessione nasce **vincolata** se non è detto altrimenti: il
    bonus vale finché lo status è addosso. Una riga senza valore vale l'intensità dell'istanza. Ritorna le note."""
    from . import concessioni  # import locale: concessioni usa questo modulo
    s = _esiste(db, status_id, "Status")
    try:
        return concessioni.aggiungi_bonus(db, s.voce, bonus, creata_da=creata_da)
    except concessioni.ConcessioneNonValida as e:
        raise StatusNonValido(str(e)) from None


# ---------------------------------------------------------------- editor del catalogo (Mondo → Status)

# Le categorie che il motore conosce: status della stessa categoria si escludono a vicenda. Come i flag, una categoria
# senza codice che la legge non farebbe nulla: l'elenco cresce insieme al motore.
CATEGORIE = {CATEGORIA_FORMA: "Forma: una trasformazione o postura toglie quella di prima (D46)"}
_MANCA = object()  # in `modifica`: campo non indicato


def _categoria(categoria) -> str | None:
    c = str(categoria or "").strip().lower() or None
    if c is not None and c not in CATEGORIE:
        raise StatusNonValido(f"«{c}» non è una categoria di status. Valgono: {', '.join(CATEGORIE)}, oppure nessuna.")
    return c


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


def _intero(v, cosa: str) -> int | None:
    if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
        raise StatusNonValido(f"{cosa}: un numero intero da 1 in su, oppure vuoto.")
    return v


def modifica(db: Session, status_id: int, *, nome=_MANCA, descrizione=_MANCA, polarita=_MANCA, parent_id=_MANCA,
             categoria=_MANCA, flags=_MANCA, stack_max=_MANCA, soglia=_MANCA, diventa_id=_MANCA,
             durata_suggerita_s=_MANCA, dispellabile=_MANCA, tipo_danno=_MANCA, danno_proprio=_MANCA,
             alias=_MANCA, modificatori=_MANCA, comportamenti=_MANCA, bonus=_MANCA,
             creata_da: int | None = None) -> Status:
    """Cambia la definizione di uno status: vale subito per chi lo ha addosso e per i suoi derivati (le istanze
    indicano la definizione per id; D4). Cambiano solo i campi indicati; un campo vuoto torna a essere ereditato dal
    genitore. `flags` = i flag propri, fra quelli dello status (`FLAG_PROPRI`; quelli ereditati non si tolgono qui:
    si toglie la derivazione). Un comportamento in `flags` è rifiutato: sta su una passiva concessa (D112).
    `comportamenti` e `bonus` sono i due gesti rapidi, e **aggiungono** (`concedi_comportamenti`, `aggiungi_bonus`):
    ciò che lo status concede si toglie dalle sue concessioni. `modificatori` non vuoti sono rifiutati (D82).
    Cambiando il nome, quello di prima resta fra gli altri nomi: le abilità scritte sulle schede lo ritrovano."""
    s = _esiste(db, status_id, "Status")
    if modificatori is not _MANCA and modificatori:
        raise StatusNonValido(SENZA_MODIFICATORI)
    if flags is not _MANCA:
        flags = _flag_propri(flags or ())
    if comportamenti is not _MANCA:
        comportamenti = _comportamenti(comportamenti or ())
    try:
        if alias is not _MANCA:
            catalogo.imposta_alias(db, s.voce, alias or ())
        if nome is not _MANCA:
            prima = s.voce.nome
            catalogo.rinomina(db, s.voce, nome)
            if catalogo.norm(prima) != s.voce.nome_norm:
                catalogo.aggiungi_alias(db, s.voce, prima)
        if flags is not _MANCA:
            catalogo.imposta_flags(db, s.voce, flags, FLAG_PROPRI)
    except catalogo.VoceNonValida as e:
        raise StatusNonValido(str(e)) from None
    if descrizione is not _MANCA:
        catalogo.descrivi(db, s.voce, descrizione)
    if polarita is not _MANCA:
        if polarita not in POLARITA:
            raise StatusNonValido(f"La polarità di uno status è una fra: {', '.join(POLARITA)}.")
        s.polarita = polarita
    if parent_id is not _MANCA:
        if parent_id is not None:
            _esiste(db, parent_id, "Genitore")
            genitori = {x.voce_id: x.parent_id for x in _tutti(db)}
            genitori[s.voce_id] = parent_id
            if s.voce_id in catena_di(genitori, parent_id):
                raise StatusNonValido("Uno status non può derivare da se stesso, nemmeno passando da altri status.")
        s.parent_id = parent_id
    if categoria is not _MANCA:
        s.categoria = _categoria(categoria)
    if stack_max is not _MANCA:
        s.stack_max = _intero(stack_max, "Gli stack massimi")
    if soglia is not _MANCA:
        s.soglia = _intero(soglia, "La soglia")
    if durata_suggerita_s is not _MANCA:
        s.durata_suggerita_s = _intero(durata_suggerita_s, "La durata suggerita")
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
    db.flush()
    if comportamenti is not _MANCA and comportamenti:
        concedi_comportamenti(db, s.voce_id, comportamenti, creata_da=creata_da)
    if bonus is not _MANCA and bonus:
        aggiungi_bonus(db, s.voce_id, bonus, creata_da=creata_da)
    return s


def imposta_concessioni(db: Session, status_id: int, righe, *, applicata_da: int | None = None) -> list[str]:
    """**Ciò che lo status concede a chi lo ha addosso** (D81) diventa esattamente `righe`, come le manda l'editor
    delle concessioni: [{id?, oggetto_id, vincolata, parametri}]. Le scrive il loro servizio (app/concessioni.py), che
    le fa valere subito per chi ha lo status. Fra queste ci sono le abilità passive che portano i suoi comportamenti e
    i suoi modificatori (D112): toglierne una toglie allo status ciò che quella passiva dava. Ritorna le note per il
    Master."""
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


def crea_regola(db: Session, status_a_id: int, status_b_id: int, risultato_id: int, *,
                creata_da: int | None = None) -> StatusCombinazione:
    """Nuova regola di combinazione (D12): chi ha addosso i due status può vederli diventare `risultato_id`. L'ordine
    dei due non conta. La stessa regola non si scrive due volte."""
    a = _esiste(db, status_a_id, "Primo status").voce_id
    b = _esiste(db, status_b_id, "Secondo status").voce_id
    _esiste(db, risultato_id, "Risultato")
    if a == b:
        raise StatusNonValido("Una combinazione riguarda due status diversi: per lo stesso status c'è la soglia di stack.")
    a, b = min(a, b), max(a, b)
    if db.scalar(select(StatusCombinazione).where(StatusCombinazione.status_a_id == a, StatusCombinazione.status_b_id == b,
                                                  StatusCombinazione.risultato_id == risultato_id)) is not None:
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
    stesso (Veleno) diventa `danno_proprio`. `flags` = tutto ciò che il motore legge per quello status, come lo
    ricompone `definizioni`: `assicura_seed` lo divide fra i flag dello status e i comportamenti concessi (D112)."""
    out = []
    for nome, d in SEED_STATUS.items():
        extra = SEED_AGGIUNTE.get(nome, {})
        flags = list(d.get("mod") or {}) + (["valore_negativo"] if d.get("negativo") else []) + list(extra.get("flags", ()))
        out.append({"nome": nome, "descrizione": d["desc"], "polarita": d["polarita"], "stack_max": d.get("stack_max"),
                    "soglia": d.get("soglia"), "diventa": d.get("diventa"), "flags": flags,
                    "tipo_danno": d.get("tipo") if d.get("tipo") != nome else None,
                    "danno_proprio": d.get("tipo") == nome, "categoria": extra.get("categoria"),
                    "dispellabile": d.get("dispellabile", True), "durata_suggerita_s": SEED_DURATE.get(nome)})
    return out


def assicura_seed(db: Session) -> None:
    """Gli status di partenza, creati se il catalogo non ne ha (DB di sviluppo o di test appena svuotato). Ogni
    comportamento è un'abilità passiva che lo status concede in modo vincolato (D112): le passive nascono qui, una
    per comportamento, con i nomi di `SEED_PASSIVE`. La revisione 0033 scrive lo stesso catalogo nei DB esistenti."""
    if _tutti(db):
        return
    righe = seed_righe()
    nati = {}
    for r in righe:
        campi = {k: v for k, v in r.items() if k not in ("diventa", "flags")}
        nati[r["nome"]] = crea(db, **campi, flags=[f for f in r["flags"] if f not in COMPORTAMENTI],
                               comportamenti=[f for f in r["flags"] if f in COMPORTAMENTI])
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
    risultato_id: int


class ContenutoCombinazione(BaseModel):
    """Contenuto di una richiesta `combinazione_status`, con soli id.
    Il portatore è uno fra `pg_id`, `npc_id` e `creatura_id` (l'esemplare). `scontro_id` + `combattente_id` dicono in
    quale scontro è stata riconosciuta, e sono l'unico riferimento per un'evocazione, che vive solo nello scontro.
    `presente_id` e `risultato_id` sono la combinazione scelta: già compilati se l'alternativa è una sola, vuoti se
    sono più di una (il decisore accetta «con modifiche» indicando quale). `durata_s` = durata del risultato in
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
    nome = lambda sid: definizione(tab, sid).get("nome") or f"status {sid}"  # noqa: E731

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
                     "risultato_id": alt[0]["risultato_id"] if len(alt) == 1 else None}
        if any(chiave(c) == chiave(contenuto) for c in aperte):
            continue
        chi = cb.get("nome") or p["combattente"]
        righe = [f"{nome(a['presente_id'])} + {nome(p['in_arrivo'])} → {nome(a['risultato_id'])}" for a in alt]
        tk = decisioni.proponi(
            db, TIPO_DECISIONE, contenuto, autore_tipo="sistema", autore_id=master.id,
            titolo=f"Combinazione di status su {chi}: {righe[0]}" + (f" (+{len(righe) - 1})" if len(righe) > 1 else ""),
            testo=f"{chi} ha addosso status che si possono combinare:\n" + "\n".join(f"- {r}" for r in righe)
                  + "\nAccettando, i due status si tolgono e si applica il risultato."
                  + (" Lo scontro intanto prosegue." if scontro_id is not None else ""))
        aperte.append(contenuto)
        fatte.append(tk)
    return fatte
