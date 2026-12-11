"""Regole STATISFY (porting di mockup/rules.js). Funzioni pure, nessun accesso al DB."""
from __future__ import annotations

import copy
import math
import re
from datetime import datetime, timezone
from typing import Any, Callable

from . import calcolo, derivate as DV, quadro
from .mech import CD_SECONDI, CD_UNITS, CD_UNO, STAT_COMBATTIMENTO

BASE_STATS = ["STR", "DEX", "VIT", "INT"]
STAT_NAMES = {"STR": "Forza", "DEX": "Destrezza", "VIT": "Vitalità", "INT": "Intelligenza"}

SOURCES = [
    {"key": "iniziale", "label": "Iniziale", "help": "Valore di partenza della statistica (10 per le base)."},
    {"key": "creazione", "label": "Creazione", "help": "Punti bonus assegnati alla creazione del personaggio (anche negativi)."},
    {"key": "investiti", "label": "Investiti", "help": "Punti liberi distribuiti dal giocatore ai level up."},
    {"key": "levelup", "label": "Level up", "help": "+1 automatico a ogni statistica per ogni livello guadagnato."},
    {"key": "altro", "label": "Altro", "help": "Talenti, maledizioni, oggetti o decisioni del Master."},
    {"key": "titoli", "label": "Titoli",
     "help": "Bonus fissi dei titoli posseduti: calcolato dal server dai titoli del catalogo, non si inserisce a mano."},
    {"key": "oggetti", "label": "Oggetti",
     "help": "Bonus fissi degli oggetti che porta (indossati o posseduti, come dice ciascuno): calcolato dal server "
             "dagli oggetti del catalogo, non si inserisce a mano."},
]
# Colonne calcolate dal server, in lettura: «Titoli» dai titoli posseduti (passo 9, D21), «Oggetti» dagli oggetti che
# il portatore ha (pacchetto B degli oggetti, D164). Non sono addendi: sono la parte dei modificatori che viene da lì.
COMPUTED_SOURCES = {"oggetti", "titoli"}
# Colonne inseribili: tutte le altre
STORED_SOURCE_KEYS = [s["key"] for s in SOURCES if s["key"] not in COMPUTED_SOURCES]
SOURCE_KEYS = [s["key"] for s in SOURCES]

# La lunghezza del nome di un personaggio: un limite tecnico del modulo, non una regola del gioco
NOME_MIN, NOME_MAX = 3, 15


def regola(chiave: str) -> float:
    """Il valore di una regola (tabella `regola`, D26) nel quadro della richiesta (app/quadro.py); fuori da una
    richiesta, il suo valore di partenza."""
    return quadro.regola(chiave)


def _intero(v: float) -> int | float:
    return clean(v)


def creation() -> dict:
    """I numeri della creazione (D410): valore di partenza delle statistiche base, punti bonus da distribuire, minimo
    di una statistica (regole `creazione_*`), più i limiti del nome."""
    return {"base": _intero(regola("creazione_valore_base")), "bonus_points": _intero(regola("creazione_punti_bonus")),
            "min": _intero(regola("creazione_minimo")), "name_min": NOME_MIN, "name_max": NOME_MAX}


def level_up() -> dict:
    """I numeri del level up (D410): +N a ogni statistica, punti liberi per livello, un talento ogni N livelli
    (regole `livello_*`)."""
    return {"auto_per_level": _intero(regola("livello_aumento_automatico")),
            "free_per_level": _intero(regola("livello_punti_liberi")),
            "talent_every": max(1, int(regola("livello_talento_ogni"))),
            # B1 della serata del 05/12: un giocatore sale di livello solo con l'EXP che basta (il Master sempre)
            "exp_per_level": EXP_PER_LIVELLO}


# Durata di un turno di scontro, in secondi (D15): la regola `turno_secondi` (D461, revisione 0106). Il valore di
# partenza serve solo ai dati del seme scritti in secondi (le durate suggerite degli status, «All In»): sono dati, e
# restano quelli scritti anche se il Master cambia la regola.
TURNO_SECONDI_SEME = 6


def turno_secondi() -> int:
    """Quanti secondi di tempo di gioco dura un turno di scontro (regola `turno_secondi`, D461; 6 nel seme)."""
    return max(1, int(regola("turno_secondi")))

GRADES = ["Assoluto Novizio", "Novizio", "Praticante", "Amatore", "Dilettante", "Specializzando",
          "Abile", "Esperto", "Professionista", "Maestro"]
ROMAN = ["—", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

# ---------- Rarità (passo 9; D18; D413: un catalogo, revisione 0101) ----------
# La scala è la tabella `rarita` (app/models.py `Rarita`), letta dal quadro della richiesta: chiave stabile (ciò che si
# salva e che il programma confronta), nome mostrato, ordine, e i numeri che la rarità porta (danno base delle armi,
# moltiplicatore delle creature, ultimo livello per cui è la rarità tipica dell'arma). Qui solo le funzioni che la
# leggono.

def _rarita_norm(testo: str) -> str:
    return "".join(ch for ch in testo.lower() if not ch.isspace() and ch != "_")


# I dati che non sono ancora entità (oggetti, missioni, talenti e titoli scritti sulle schede, creature degli
# incontri salvati prima di D68) hanno la rarità scritta con il nome di prima, «Non Comune» compreso: `rarity_scale`
# e `rarities` servono a loro. Si toglie quando anche quelli avranno la chiave. Chi deve *riconoscere* una rarità usa
# `rarita_chiave`, mai il confronto con questi nomi.
_NOMI_DI_PRIMA = {"non_comune": "Non Comune"}
_INDICE: tuple = (None, {})


def scala_rarita() -> list[dict]:
    """Le righe della scala, in ordine: {id?, chiave, nome, ordine, arma_base_min, arma_base_max, molt_creatura,
    fino_al_livello}. Nessuno le modifica."""
    return quadro.attuale()["rarita"]


def _per_testo() -> dict[str, str]:
    global _INDICE
    righe = scala_rarita()
    if _INDICE[0] is not righe:
        _INDICE = (righe, {_rarita_norm(t): r["chiave"] for r in righe for t in (r["chiave"], r["nome"])})
    return _INDICE[1]


def rarita_chiavi() -> tuple[str, ...]:
    """Le chiavi della scala, dalla più comune."""
    return tuple(r["chiave"] for r in scala_rarita())


def rarita_chiave(v: Any) -> str | None:
    """**L'unico punto che riconosce una rarità**: dalla chiave (`non_comune`) o dal nome scritto in un dato di prima
    (`Non Comune`, `Non comune`), senza badare a maiuscole e spazi. None se non è una rarità."""
    return _per_testo().get(_rarita_norm(v)) if isinstance(v, str) else None


def rarita_nome(chiave: str | None) -> str:
    """Il nome mostrato di una rarità, dalla chiave; vuoto se la chiave manca o non è nella scala."""
    return next((r["nome"] for r in scala_rarita() if r["chiave"] == (chiave or "")), "")


def rarita_grado(v: Any) -> int:
    """La posizione nella scala, da 1 (la più comune); 0 se non è una rarità."""
    k = rarita_chiave(v)
    return rarita_chiavi().index(k) + 1 if k else 0


def rarita_vocabolario() -> list[dict]:
    """La scala come la ricevono gli editor: [{chiave, nome, grado}]."""
    return [{"chiave": r["chiave"], "nome": r["nome"], "grado": i + 1} for i, r in enumerate(scala_rarita())]


def rarity_scale() -> list[dict]:
    """La scala con i dati di regole, nella forma di prima: [{key, name (il nome di prima), grade, weapon_base [min,
    max | None], creature_mult}]."""
    return [{"key": r["chiave"], "name": _NOMI_DI_PRIMA.get(r["chiave"], r["nome"]), "grade": i + 1,
             "weapon_base": [clean(num(r["arma_base_min"])),
                             None if r.get("arma_base_max") is None else clean(num(r["arma_base_max"]))],
             "creature_mult": clean(num(r["molt_creatura"]))} for i, r in enumerate(scala_rarita())]


def rarities() -> list[str]:
    """I nomi della scala come li scrivono i dati di prima («Non Comune»)."""
    return [r["name"] for r in rarity_scale()]


# D462 (revisione 0106): le tabelle di nomi sono dati (app/tabelle_nomi.py), lette dal quadro della richiesta. Le
# funzioni qui sotto le danno nella forma di prima: [{…}] in ordine, una copia.
def power_ranks() -> list[dict]:
    """I gradi di potere dal livello: [{min, name}] (tabella `gradi_di_potere`)."""
    return quadro.tabella("gradi_di_potere")


def drop_kinds() -> list[dict]:
    """I profili del bottino: [{name, text, up, same, down}] (tabella `profili_bottino`)."""
    return quadro.tabella("profili_bottino")


def metamagic() -> list[dict]:
    """Le metamagie: [{key, name, en, lv, text}] (tabella `metamagie`)."""
    return quadro.tabella("metamagie")


def magic_zones() -> list[dict]:
    """Le zone magiche: [{key, name, plus?, minus?}] (tabella `zone_magiche`)."""
    return quadro.tabella("zone_magiche")


def ley_lines() -> list[dict]:
    """Le linee di potere: [{v, name, surge}] (tabella `linee_di_potere`)."""
    return quadro.tabella("linee_di_potere")


def favor_scale() -> list[dict]:
    """La scala del favore divino: [{v, name}] (tabella `scala_del_favore`)."""
    return quadro.tabella("scala_del_favore")


# Le posizioni in combattimento: un vocabolario del motore, una fonte sola (D524). Le prime tre sono l'asse della
# distanza, in ordine: «sposta» (spingi, attira) muove il bersaglio lungo `DISTANZE`; le altre non sono distanze.
POSITIONS = ["Mischia", "Media distanza", "Lunga distanza", "Elevato", "Coperto"]
DISTANZE = POSITIONS[:3]

# Le quattro classi di partenza. Dal passo 11 sono i **dati iniziali** del catalogo delle classi (D6), non più
# l'autorità su cosa esiste: da qui li prende il seed (app/classi.py `SEED`: nome, equipaggiamento iniziale e, nella
# descrizione, l'abilità iniziale); creazione, Forgia e ogni altra parte del programma leggono il catalogo.
CLASSES = [
    {"id": "guerriero", "name": "Guerriero", "skill": "Attacco Possente", "skill_text": "+50% danno fisico",
     "cost": "15 SP", "cooldown": 3,
     "equip": [{"name": "Spada di Ferro", "type": "Arma", "equip_type": "unaMano", "weapon_base": 20, "req": {"STR": 15},
                "weight": 3, "stats_text": "Una mano · Base 20"},
               {"name": "Armatura di Cuoio Rinforzato", "type": "Armatura", "equip_type": "corazza",
                "bonus": {"difesa": 5}, "weight": 5, "stats_text": ""},
               {"name": "Scudo di Legno", "type": "Scudo", "equip_type": "scudo", "bonus": {"blocco": 20},
                "weight": 4, "stats_text": "Blocco 20%"}]},
    {"id": "mago", "name": "Mago", "skill": "Dardo arcano", "skill_text": "Colpisce sempre",
     "cost": "20 MP", "cooldown": 1,
     "equip": [{"name": "Bastone di Frassino", "type": "Arma", "equip_type": "dueMani", "weapon_base": 18,
                "req": {"INT": 15}, "weight": 3, "stats_text": "Due mani · Base 18 · +10% Mana"},
               {"name": "Vesti di Stoffa", "type": "Armatura", "equip_type": "corazza", "bonus": {"difesaMagica": 2},
                "weight": 2, "stats_text": "+3 Regen Mana"},
               {"name": "Grimorio Basilare", "type": "Libro", "equip_type": None, "weight": 1,
                "stats_text": "Dardo arcano + 2 slot liberi"}]},
    {"id": "ladro", "name": "Ladro", "skill": "Colpo Furtivo", "skill_text": "+100% critico se non visto",
     "cost": "10 SP", "cooldown": 2,
     "equip": [{"name": "Daga Affilata", "type": "Arma", "equip_type": "unaMano", "weapon_base": 15,
                "bonus": {"critico": 5}, "req": {"DEX": 15}, "weight": 1, "stats_text": "Una mano · Base 15 · +5% Critico"},
               {"name": "Armatura di Cuoio Morbido", "type": "Armatura", "equip_type": "corazza",
                "bonus": {"evasione": 10}, "weight": 4, "stats_text": "+10% Evasione"},
               {"name": "Kit da Scasso", "type": "Strumento", "equip_type": None, "weight": 1,
                "stats_text": "Grimaldelli e lime"}]},
    {"id": "chierico", "name": "Chierico", "skill": "Cura Minore", "skill_text": "Ripristina 40–60 HP",
     "cost": "25 MP", "cooldown": 1,
     "equip": [{"name": "Mazza Benedetta", "type": "Arma", "equip_type": "unaMano", "weapon_base": 20,
                "req": {"STR": 12}, "weight": 3, "stats_text": "Una mano · Base 20 · +10% vs non-morti"},
               {"name": "Vesti Sacre", "type": "Armatura", "equip_type": "corazza", "bonus": {"difesaMagica": 5},
                "weight": 2, "stats_text": ""},
               {"name": "Simbolo Sacro", "type": "Accessorio", "equip_type": "tenuto", "weight": 0.5,
                "stats_text": "Tenuto in mano secondaria · Focus divino"}]},
]

# D289, D291 (revisione 0067): i regni non sono più un elenco del programma: sono entità del catalogo (app/regni.py).


def js_round(x: float) -> int:
    """Math.round di JavaScript (mezzo verso +infinito)."""
    return int(math.floor(x + 0.5))


def num(v: Any) -> float:
    """Numero finito o 0: NaN, ±infinito e interi troppo grandi per un float non entrano nei calcoli
    (né nelle risposte JSON, dove farebbero fallire la serializzazione)."""
    try:
        n = float(v)
    except (TypeError, ValueError, OverflowError):
        return 0
    return n if math.isfinite(n) else 0


def clean(n: float) -> float | int:
    """Restituisce int se il valore è intero, altrimenti float arrotondato a 10 decimali."""
    n = round(n, 10)
    return int(n) if float(n).is_integer() else n


# Le colonne proprie della riga fanno la base. Titoli e oggetti sono modificatori veri (passo 9; oggetti pacchetto B,
# D164): le colonne «Titoli» e «Oggetti» si calcolano da loro e non si sommano una seconda volta.
COLONNE_BASE = [k for k in SOURCE_KEYS if k not in COMPUTED_SOURCES]
ORIGINE_TITOLO = "titolo"  # `origine.fonte_tipo` dei modificatori di una passiva che viene da un titolo posseduto
ORIGINE_OGGETTO = "oggetto"  # lo stesso, per un oggetto che il portatore ha (D164)


def _colonna_di(mods: list[dict] | None, fonte_tipo: str) -> float | int:
    return clean(sum(num(m.get("valore")) for m in mods or []
                     if m.get("tipo") == "somma" and (m.get("origine") or {}).get("fonte_tipo") == fonte_tipo))


def titoli_di(mods: list[dict] | None) -> float | int:
    """La colonna «Titoli» di una statistica (D21): la somma dei bonus fissi (`somma`) che le passive concesse dai
    titoli posseduti danno a quella statistica (D82: un bonus è una passiva concessa). Si calcola in lettura dai
    modificatori del portatore e non si salva. Un titolo che imposta un valore o dà una percentuale non sta in una
    colonna: si legge nella spiegazione del totale."""
    return _colonna_di(mods, ORIGINE_TITOLO)


def oggetti_di(mods: list[dict] | None) -> float | int:
    """La colonna «Oggetti» di una statistica (pacchetto B, D164), come la colonna «Titoli»: la somma dei bonus fissi
    che gli oggetti del portatore danno a quella statistica, con le loro righe «Statistiche che dà» e le passive che
    concedono, nello stato in cui valgono (indossati, posseduti). Si calcola in lettura e non si salva."""
    return _colonna_di(mods, ORIGINE_OGGETTO)


def con_titoli_scritti(c: dict) -> dict:
    """Per l'anteprima (`POST /api/rules/preview`), che lavora su righe mandate dal client senza un personaggio: la
    colonna «Titoli» che il client manda è quella che ha letto dalla scheda, già calcolata dai titoli posseduti
    (D21). Entra come un bonus fisso `somma` di quella statistica, così l'anteprima di un level up dà i numeri della
    scheda. Sulla scheda vera la colonna non si legge mai da ciò che arriva: si calcola."""
    mods = [{"bersaglio_tipo": "statistica", "statistica_id": r["stat_id"], "tipo": "somma", "effetto": calcolo.PERMANENTE,
             "valore": float(num(r.get("titoli"))), "istanza_id": None, "ordine": ["", i],
             "origine": {"tipo": "voce", "id": None, "nome": "Titoli", "fonte_tipo": ORIGINE_TITOLO}}
            for i, r in enumerate(c.get("stats") or []) if num(r.get("titoli")) and r.get("stat_id") is not None]
    return con_modificatori(c, mods)


def stat_esito(row: dict) -> dict:
    """Il totale di una statistica, dalla **funzione unica** (app/calcolo.py; D17, D25): la base sono le colonne
    proprie della riga; poi i modificatori che il portatore ha su quella statistica (`row["mods"]`, messi da
    `con_modificatori`: titoli, oggetti, status, specializzazioni…).
    Le colonne «Titoli» e «Oggetti» **non sono addendi**: sono la parte di quei modificatori che viene dai titoli
    posseduti e dagli oggetti (`titoli_di`, `oggetti_di`), mostrata a parte (D21, D164)."""
    base = sum(num(row.get(k)) for k in COLONNE_BASE)
    return calcolo.calcola(base, list(row.get("mods") or []))


def stat_total(row: dict) -> float | int:
    return clean(stat_esito(row)["valore"])


def stat_spiegazione(row: dict) -> dict | None:
    """`explain` del totale di una statistica: None se nessun modificatore la tocca."""
    return calcolo.spiega(stat_esito(row)) if row.get("mods") else None


def con_modificatori(c: dict, mods: list[dict] | None) -> dict:
    """La scheda `c` con i modificatori del suo portatore (app/modificatori.del_portatore): `c["modificatori"]` è
    l'elenco intero, e ogni riga di statistica porta in `mods` quelli che la riguardano. Da qui in poi ogni totale,
    derivata, massimo e potenza calcolati su `c` ne tengono conto. Senza modificatori `c` torna com'è."""
    if not mods:
        return c
    stats = []
    for r in c.get("stats") or []:
        suoi = calcolo.per_statistica(mods, r.get("stat_id"))
        stats.append({**r, "mods": suoi, "titoli": titoli_di(suoi), "oggetti": oggetti_di(suoi)})
    return {**c, "modificatori": list(mods), "stats": stats}


def totals(stats: list[dict]) -> dict[str, float | int]:
    return {row["code"]: stat_total(row) for row in stats}


def _magia_divisore() -> dict[str, float]:
    """D398: i numeri del divisore magico quando chi calcola non li ha letti dalle regole: quelli del quadro."""
    return {k: regola(f"magia_divisore_{k}") for k in ("base", "passo", "minimo")}


def magic(c: dict) -> dict:
    """Ciò che la scheda mostra della magia (D398): {nucleo} = il grado del nucleo magico, la skill del catalogo con il
    flag `nucleo_magico` (letto da app/serialize.py). Non si scrive più a mano."""
    return {"nucleo": int(num((c.get("magia") or {}).get("nucleo")))}


def magic_divisor(c: dict, gradi_in_piu: float = 0) -> float:
    """Il divisore del moltiplicatore magico (D398): base − passo × (gradi del nucleo magico + `gradi_in_piu`, i gradi
    che un modificatore aggiunge: un talento affine), mai sotto il minimo. Base, passo e minimo sono regole (D26),
    in `c["regole_magia"]`; senza, i valori di partenza."""
    r = {**_magia_divisore(), **(c.get("regole_magia") or {})}
    gradi = num(magic(c)["nucleo"]) + num(gradi_in_piu)
    return clean(max(num(r["minimo"]), num(r["base"]) - num(r["passo"]) * gradi))


def _f(v: float) -> str:
    """Formatta un numero come String(n) in JS."""
    v = clean(v)
    return str(v)


class T(dict):
    def __missing__(self, key):  # stat assenti valgono 0
        return 0


# ---------- Il contributo di una statistica (D113 §5) ----------
# Ogni formula legge le statistiche **per termini**: «DEX / 20», «STR × 2», «VIT / 10». Il valore di un termine è il
# **contributo** di quella statistica nella formula:
#     contributo = valore della statistica × moltiplicatore del termine × fattore / divisore
# - `fattore` parte da 1, `divisore` dal divisore che la formula dà a quel termine;
# - li cambiano i modificatori con bersaglio `contributo` (`statistica_id`, `parametro` = `fattore` o `divisore`), con
#   la funzione unica (D17 come la riscrive D113): valgono **in ogni formula che legge quella statistica**, per ogni
#   statistica e ogni valore derivato, scritto in codice o come dato (massimi e rigenerazioni delle risorse);
# - un divisore portato a 0 dà contributo 0, non un errore (`_div`). Nessun tetto e nessun minimo (D113 §5).

def _num_rif(rif: Any) -> bool:
    return isinstance(rif, int) and not isinstance(rif, bool)


class Contributi:
    """Il lettore dei termini di una formula (D113 §5). Si chiama come `k(rif, divisore=1, molt=1)`: `rif` è un codice
    di sistema («DEX»: le quattro statistiche di sistema, D6), il flag di una statistica emergente («fortuna») oppure
    l'id di una statistica (le formule-dato). Restituisce il contributo di quella statistica e **registra il termine**
    in `termini`: {statistica_id, codice, valore, molt, divisore_formula, fattore, divisore, contributo, esiti}
    (`esiti` = {fattore, divisore}: gli esiti della funzione unica sui due parametri). `testo(…)` dà lo stesso termine
    da leggere («139 / 20», «1510×2 / 100»), senza registrarlo. Una statistica che il personaggio non ha vale 0."""

    def __init__(self, c: dict, t: dict | None = None):
        self.c = c
        self.t = T(totals(c.get("stats") or [])) if t is None else t
        self.termini: list[dict] = []
        self._esiti: dict[tuple, dict] = {}

    def _riga(self, rif: Any) -> tuple[dict | None, float]:
        stats = self.c.get("stats") or []
        if _num_rif(rif):
            r = emergent(stats, stat_id=rif)
            return r, (stat_total(r) if r else 0)
        if rif in BASE_STATS:
            r = next((x for x in stats if x.get("code") == rif), None)
            return r, self.t[rif]
        r = emergent(stats, flag=rif)
        return r, (stat_total(r) if r else 0)

    def _parametro(self, sid: int | None, parametro: str, base: float) -> dict:
        chiave = (sid, parametro, base)
        if chiave not in self._esiti:
            self._esiti[chiave] = calcolo.calcola(base, calcolo.per_contributo(_mods(self.c), sid, parametro))
        return self._esiti[chiave]

    def parti(self, rif: Any, divisore: Any = 1, molt: Any = 1) -> dict:
        """Il termine, calcolato, senza registrarlo."""
        r, valore = self._riga(rif)
        sid = r.get("stat_id") if r else None
        div_formula = num(divisore) if divisore is not None else 1
        e_f = self._parametro(sid, "fattore", 1)
        e_d = self._parametro(sid, "divisore", div_formula)
        fattore, div = e_f["valore"], e_d["valore"]
        return {"statistica_id": sid, "codice": (r.get("code") if r else None) or (rif if isinstance(rif, str) else None),
                "valore": valore, "molt": num(molt), "divisore_formula": div_formula, "fattore": fattore, "divisore": div,
                "contributo": _div(num(valore) * num(molt) * fattore, div), "esiti": {"fattore": e_f, "divisore": e_d}}

    def __call__(self, rif: Any, divisore: Any = 1, molt: Any = 1) -> float:
        p = self.parti(rif, divisore, molt)
        self.termini.append(p)
        return p["contributo"]

    def testo(self, rif: Any, divisore: Any = 1, molt: Any = 1, sep: str = " / ") -> str:
        """Il termine da leggere: il valore, «×moltiplicatore», «×fattore» se non è 1, «/ divisore» se non è 1 (`sep`:
        come la formula scrive la divisione, «/» o « / »)."""
        p = self.parti(rif, divisore, molt)
        s = _f(p["valore"])
        if p["molt"] != 1:
            s += f"×{_f(p['molt'])}"
        if p["fattore"] != 1:
            s += f"×{_f(p['fattore'])}"
        if p["divisore"] != 1:
            s += f"{sep}{_f(p['divisore'])}"
        return s

    def esiti(self) -> list[dict]:
        """Gli esiti dei parametri dei contributi registrati che qualche modificatore ha toccato, uno per statistica
        e parametro: entrano nella spiegazione della derivata (D17)."""
        out, visti = [], set()
        for p in self.termini:
            for nome, e in p["esiti"].items():
                if (p["statistica_id"], nome) in visti or not (e["applicati"] or e["scartati"]):
                    continue
                visti.add((p["statistica_id"], nome))
                out.append(e)
        return out


def _esito_contributo(e: dict) -> dict:
    """L'esito di un parametro del contributo nella forma delle risposte: base, valore, e che cosa lo ha cambiato o
    no, **senza nomi** (D53: uno status nascosto al giocatore agisce sui numeri, ma il suo nome lo legge solo il
    Master; i nomi stanno nella spiegazione della derivata, che le risposte filtrano per chi legge)."""
    def voce(m: dict) -> dict:
        return {"effetto": calcolo.testo_effetto(m), "effetto_tipo": m.get("effetto") or calcolo.PERMANENTE,
                **({"motivo": str(m["motivo"]).split(":")[0]} if m.get("motivo") else {})}
    return {"base": clean(e["base"]), "valore": clean(e["valore"]), "applicati": [voce(m) for m in e["applicati"]],
            "scartati": [voce(m) for m in e["scartati"]]}


def contributi_out(termini: list[dict]) -> list[dict]:
    """I termini di una formula nella forma delle risposte (`derived[].contributi`)."""
    return [{"statistica_id": p["statistica_id"], "codice": p["codice"], "valore": clean(num(p["valore"])),
             "molt": clean(p["molt"]), "divisore_formula": clean(p["divisore_formula"]), "fattore": clean(p["fattore"]),
             "divisore": clean(p["divisore"]), "contributo": clean(p["contributo"]),
             "esiti": {k: _esito_contributo(e) for k, e in p["esiti"].items()}} for p in termini]


# Massimi e rigenerazioni delle risorse (HP, MP, SP, KI…) non sono più formule Python: vengono dai dati delle risorse
# che la scheda possiede (`c["risorse"]`, preparato da app/risorse.py; passo 4, D9). I tre «posti» qui sotto dicono solo
# dove compaiono nell'elenco, che resta nell'ordine di sempre.
# Ogni formula legge le statistiche con `k` (`Contributi`, D113 §5): `calc(k, c[, p])` dà il numero, `explain(k, c[, p])`
# lo stesso calcolo da leggere (`k.testo`).
# D171: il parametro «dell'armatura» delle formule di Difesa e Difesa magica (`armatura`: difesa dell'armatura, difesa
# magica dell'armatura) e di Blocco (`scudo`: blocco dello scudo). Vale 0 se nessuna fonte lo dà: un'armatura o uno
# scudo lo dà con una passiva concessa che fa `somma` sul parametro.
PARAMETRO_ARMATURA, PARAMETRO_SCUDO = "armatura", "scudo"


PARAMETRO_TETTO = "tetto"


# ---------- Le derivate come dati (D412, revisione 0101) ----------
# Ogni derivata è una riga del catalogo `derivata` (app/models.py `Derivata`), letta dal quadro della richiesta: la
# formula è un albero di espressione (app/derivate.py), valutato e scritto da leggere da lì. Qui le righe diventano le
# voci che il resto di questo modulo calcola: {key, label, fmt, src, params, tetto?, only_flag?, calc, formula_for,
# explain, note?}. Fra loro, nei loro «posti», i massimi e le rigenerazioni delle risorse (dati anche loro, passo 4).
#
# **Il tetto (D69, D116).** Una derivata con `tetto` (critico e blocco nel seme, 75) lo applica come **ultimo passo**
# del calcolo: è il parametro `tetto` di quella derivata. Solo un modificatore che punta a quel parametro lo cambia
# (`imposta`, `somma`, `aumenta`, con le precedenze di D17). **Chi lo porta non conta (D116)**: un'abilità passiva
# concessa da qualunque fonte, uno status. Riservarlo ai talenti è un'indicazione di design del Master, non una
# regola del codice: l'editor avvisa.

class _KPigro:
    """Il lettore dei contributi creato solo se serve (la formula da leggere di solito non lo usa)."""

    def __init__(self, c: dict):
        self._c, self._k = c, None

    def _vero(self) -> "Contributi":
        if self._k is None:
            self._k = Contributi(self._c)
        return self._k

    def __call__(self, *a, **kw):
        return self._vero()(*a, **kw)

    def parti(self, *a, **kw):
        return self._vero().parti(*a, **kw)

    def testo(self, *a, **kw):
        return self._vero().testo(*a, **kw)


def _codice_di(c: dict, rif: Any) -> str:
    """Il codice mostrato nella formula per un riferimento dell'albero: un codice di sistema com'è, un flag con il
    codice della statistica che lo porta, un id con il codice della riga."""
    if isinstance(rif, dict):
        return _code(c, rif.get("flag") or "")
    if _num_rif(rif):
        r = emergent(c.get("stats"), stat_id=rif)
        return str((r or {}).get("code") or "")
    return str(rif)


def _lettore(k: Any, c: dict, p: dict) -> DV.Lettore:
    return DV.Lettore(k, c, p, ha_flag=_has_flag, codice=_codice_di, divisore_magico=magic_divisor, f=_f, num=num)


def _valori_nota(c: dict) -> dict[str, str]:
    r = {**_magia_divisore(), **(c.get("regole_magia") or {})}
    return {"magia_base": _f(r["base"]), "magia_passo": _f(r["passo"]), "magia_minimo": _f(r["minimo"]),
            "nucleo": str(magic(c)["nucleo"])}


def _da_riga(r: dict) -> dict:
    f = r["formula"]

    def calc(k, c, p):
        v = DV.valuta(f, _lettore(k, c, p))
        return v if v is not None else 0

    def formula_for(c, p):
        if r.get("testo") is not None:
            return r["testo"]
        return (DV.testo(f, _lettore(_KPigro(c), c, p), spiegazione=False) or "0") + (r.get("coda_formula") or "")

    def spiega(k, c, p):
        return (DV.testo(f, _lettore(k, c, p), spiegazione=True) or "0") + (r.get("coda_spiegazione") or "")
    d = {"key": r["chiave"], "label": r["nome"], "fmt": r["formato"], "src": r.get("fonte") or "Regole",
         "params": dict(r.get("parametri") or {}), "calc": calc, "formula_for": formula_for, "explain": spiega}
    if r.get("tetto") is not None:
        d["tetto"] = clean(num(r["tetto"]))
    if r.get("solo_flag"):
        d["only_flag"] = r["solo_flag"]
    if r.get("nota") is not None:
        d["note"] = lambda c: DV.nota(r["nota"], _valori_nota(c))
    return d


_DERIVATE_FATTE: tuple = (None, [])


def derived_defs() -> list[dict]:
    """Tutte le voci della scheda nell'ordine: i posti delle risorse e le derivate del catalogo (D412)."""
    global _DERIVATE_FATTE
    righe = quadro.attuale()["derivate"]
    if _DERIVATE_FATTE[0] is not righe:
        voci = [_da_riga(r) for r in righe]
        prima = [d for d, r in zip(voci, righe) if r.get("prima_delle_rigenerazioni")]
        dopo = [d for d, r in zip(voci, righe) if not r.get("prima_delle_rigenerazioni")]
        _DERIVATE_FATTE = (righe, [{"slot": "risorse_sistema"}, *prima, {"slot": "regen_sistema"}, *dopo,
                                   {"slot": "risorse_catalogo"}])
    return _DERIVATE_FATTE[1]


def derived_keys() -> list[str]:
    """Le chiavi delle derivate del catalogo (quelle delle risorse sono a parte)."""
    return [d["key"] for d in derived_defs() if "key" in d]


def derivate_vocabolario() -> dict[str, dict]:
    """**Il vocabolario dei bersagli `derivata` di un modificatore** (SCHEMA §3.8): le derivate del catalogo, ciascuna
    con i parametri che la sua formula dichiara (più `tetto`, se ne ha uno) e il loro valore di partenza. Un
    modificatore indica la chiave e, se vuole cambiare un parametro invece del valore finale, il nome del parametro.
    Aggiungere una derivata o un parametro è scrivere il catalogo (D412)."""
    return {d["key"]: {"label": d["label"],
                       "parametri": {**(d.get("params") or {}),
                                     **({PARAMETRO_TETTO: d["tetto"]} if d.get("tetto") is not None else {})}}
            for d in derived_defs() if "key" in d}


def _div(a: float, b: float) -> float:
    """Divisione per un parametro che un modificatore può cambiare: un divisore portato a zero dà 0, non un errore."""
    b = num(b)
    return num(a) / b if b else 0.0


def _mods(c: dict) -> list[dict]:
    return c.get("modificatori") or []


def parametri(d: dict, c: dict) -> tuple[dict, list[dict]]:
    """I parametri della formula di una derivata **già modificati** (SCHEMA §3.8): ognuno parte dal valore dichiarato
    e passa dalla funzione unica con i modificatori che lo riguardano. Ritorna ({nome: valore}, [esiti del calcolo])."""
    valori, esiti = {}, []
    for nome, predefinito in (d.get("params") or {}).items():
        mods = calcolo.per_derivata(_mods(c), d["key"], nome) if "key" in d else []
        if mods:
            e = calcolo.calcola(predefinito, mods)
            valori[nome] = e["valore"]
            esiti.append(e)
        else:
            valori[nome] = predefinito
    return valori, esiti


def _calc(d: dict, k: Contributi, c: dict, p: dict) -> float:
    return d["calc"](k, c, p) if "params" in d else d["calc"](k, c)


def derivata_esito(d: dict, c: dict, t: dict | None = None) -> dict:
    """Il valore di una derivata, dalla **funzione unica**: la formula (che legge i parametri già modificati e i
    **contributi** delle statistiche, D113 §5) dà la base; poi i
    modificatori sul valore finale. **Il tetto** delle derivate che ne hanno uno (critico, blocco) è l'ultimo passo
    (D69): ciò che eccede si perde.
    Ritorna {base (la formula, entro il tetto: ciò che si mostra), grezza (la formula non tagliata: da lì parte il
    calcolo), bonus, valore, parametri, esito (del valore finale), esiti_parametri (dei parametri della formula, del
    tetto e dei contributi toccati da un modificatore), contributi (i termini della formula: `Contributi.termini`),
    tetto (None per le derivate senza tetto; altrimenti `tetto_esito`, con `tagliato` e `prima` = il valore prima del
    taglio)}."""
    k = Contributi(c, t)
    p, esiti_p = parametri(d, c)
    tetto = tetto_esito(d, c)
    limite = tetto["valore"] if tetto is not None else None
    grezza = _calc(d, k, c, p)
    esiti_p = [*esiti_p, *k.esiti()]
    base = _cap(limite, grezza)  # la base che si mostra: la formula, entro il tetto
    bonus = 0  # pacchetto B degli oggetti: ciò che un oggetto dà è un modificatore come gli altri (D164)
    mods = d["mods"](c) if "mods" in d else calcolo.per_derivata(_mods(c), d["key"])
    # il calcolo parte dalla formula non tagliata: il tetto è un passo solo, l'ultimo (D69)
    esito = calcolo.calcola(grezza, mods)
    if tetto is not None:
        tetto = {**tetto, "prima": esito["valore"], "tagliato": esito["valore"] > limite}
        if tetto["esito"] is not None:
            esiti_p = [*esiti_p, tetto["esito"]]
    return {"base": base, "grezza": grezza, "bonus": bonus, "valore": _cap(limite, esito["valore"]), "parametri": p,
            "esito": esito, "esiti_parametri": esiti_p, "contributi": k.termini, "tetto": tetto}


def tetto_esito(d: dict, c: dict) -> dict | None:
    """**Il tetto di una derivata** (D69, D116), dalla funzione unica: parte dal valore dichiarato (75) e lo cambiano
    **tutti** i modificatori sul parametro `tetto`, da qualunque origine: un'abilità passiva concessa da qualunque
    fonte, uno status. Chi lo porta non conta (D116).
    None se la derivata non ha un tetto. Altrimenti {predefinito, valore, cambiato_da [{id, nome, passiva, origine}:
    chi lo ha cambiato: `passiva` = l'abilità (o lo status) che porta la riga, `nome`/`id` = la fonte che la concede,
    se c'è], esito (del calcolo, None se nessun modificatore lo riguarda)}. Uno status nascosto al giocatore (D53)
    compare senza nome, `nascosto`: il nome lo legge il Master nella spiegazione della derivata."""
    if d.get("tetto") is None:
        return None
    predefinito = d["tetto"]
    mods = calcolo.per_derivata(_mods(c), d["key"], PARAMETRO_TETTO)
    if not mods:
        return {"predefinito": predefinito, "valore": predefinito, "cambiato_da": [], "esito": None}
    esito = calcolo.calcola(predefinito, mods)
    da, visti = [], set()
    for m in esito["applicati"]:
        o = m.get("origine") or {}
        chiave = (o.get("tipo"), o.get("id"), o.get("fonte_id"))
        if chiave in visti:
            continue
        visti.add(chiave)
        if o.get("nascosto"):
            da.append({"id": None, "nome": None, "passiva": None, "origine": o.get("tipo"), "nascosto": True})
        else:
            da.append({"id": None if o.get("fonte_nascosta") else o.get("fonte_id"),
                       "nome": None if o.get("fonte_nascosta") else o.get("fonte_nome"),
                       "passiva": o.get("nome"), "origine": o.get("tipo")})
    return {"predefinito": predefinito, "valore": esito["valore"], "cambiato_da": da, "esito": esito}


def tetti(mods: list[dict] | None = None) -> dict[str, float]:
    """**Il tetto di ogni derivata che ne ha uno** (D69: critico e blocco), {chiave: tetto}, con i modificatori `mods`
    sul parametro `tetto`, dalla stessa funzione di una scheda (`tetto_esito`). È la via di ogni combattente che non
    arriva da una scheda di PG (un PNG, una creatura, un'evocazione): parte dal valore dichiarato (75) e lo cambiano
    solo le righe sul parametro, come per chiunque (D116)."""
    out = {}
    for d in derived_defs():
        e = tetto_esito(d, {"modificatori": list(mods or [])}) if "key" in d else None
        if e is not None:
            out[d["key"]] = e["valore"]
    return out


def emergent(stats: list[dict] | None, *, flag: str | None = None, stat_id: int | None = None) -> dict | None:
    """L'unico modo in cui una formula cerca una statistica emergente (D6): per flag del catalogo («fortuna», «fede»)
    o per id, mai per codice o per nome. Ritorna la riga della scheda, oppure None se il personaggio non ce l'ha:
    l'assenza è normale e chi chiama la gestisce. Le righe portano `stat_id` e `flags` (app/statistiche.py)."""
    for r in stats or []:
        if flag is not None and flag in (r.get("flags") or ()):
            return r
        if stat_id is not None and r.get("stat_id") == stat_id:
            return r
    return None


def emergent_total(c: dict, *, flag: str | None = None, stat_id: int | None = None) -> float | int:
    """Totale della statistica emergente cercata; 0 se il personaggio non ce l'ha."""
    row = emergent(c.get("stats"), flag=flag, stat_id=stat_id)
    return stat_total(row) if row else 0


def _has_flag(c: dict, flag: str) -> bool:
    return emergent(c.get("stats"), flag=flag) is not None


def _code(c: dict, flag: str) -> str:
    """Codice mostrato nelle formule per la statistica con quel flag (solo testo: il codice è modificabile)."""
    row = emergent(c.get("stats"), flag=flag)
    return str(row.get("code") or "") if row else ""


# ---------- Risorse: formule come dato (passo 4, D9, D28) ----------
# Una risorsa posseduta è un dict preparato da app/risorse.py:
#   {id, code (chiave nelle API, minuscola), codice, name, colore, aspetto, di_sistema, note, segue[stat_id], attuale,
#    max: FORMULA, regen: [{id, contesto_id, ogni, chiave, etichetta, unita, formula: FORMULA}]}
#   FORMULA = {base, fonte, termini: [{stat_id | risorsa_id, ref (codice mostrato), molt, div}]}
# Qui le si legge soltanto, per id: nessun accesso al database.

def formula_value(f: dict, c: dict, res_max: Callable[[int], float] | None = None,
                  k: Contributi | None = None) -> float:
    """L'unica valutazione di una formula-dato: base + Σ termini. Un termine è il massimo di una risorsa (`res_max`,
    D28) × moltiplicatore / divisore, oppure il **contributo** di una statistica (per id) con il moltiplicatore e il
    divisore del termine (`Contributi`, D113 §5: i modificatori del contributo valgono anche qui). `k` = il lettore
    dei termini da usare (registra i contributi); senza, se ne usa uno nuovo. Statistica o risorsa assente = 0."""
    k = Contributi(c) if k is None else k
    v = num(f.get("base"))
    for t in f.get("termini") or []:
        if t.get("risorsa_id") is not None:
            ref = res_max(t["risorsa_id"]) if res_max else 0
            v += num(ref) * num(t.get("molt")) / (num(t.get("div")) or 1)
        elif t.get("stat_id") is not None:
            v += k(t["stat_id"], num(t.get("div")) or 1, num(t.get("molt")))
    return v


def formula_text_of(f: dict, val: Callable[[dict], str] | None = None,
                    div_di: Callable[[dict], float] | None = None) -> str:
    """Testo di una formula-dato: «100 + VIT×15», «50 + (STR+DEX)×5», «VIT / 30». I termini vicini con lo stesso
    moltiplicatore e divisore si raggruppano. Con `val` ogni riferimento è sostituito dal suo valore (spiegazione);
    con `div_di` il divisore di un termine è quello che vale adesso (il divisore del contributo, D113 §5)."""
    groups: list[tuple[tuple[float, float], list[str]]] = []
    for t in f.get("termini") or []:
        ref = val(t) if val else (f"{t.get('ref')} max" if t.get("risorsa_id") is not None else str(t.get("ref")))
        key = (num(t.get("molt")), (div_di(t) if div_di else num(t.get("div"))) or 1)
        if groups and groups[-1][0] == key:
            groups[-1][1].append(ref)
        else:
            groups.append((key, [ref]))
    parts = [_f(num(f.get("base")))] if num(f.get("base")) or not groups else []
    for (m, d), refs in groups:
        s = refs[0] if len(refs) == 1 else f"({'+'.join(refs)})"
        if m != 1:
            s += f"×{_f(m)}"
        if d != 1:
            s += f" / {_f(d)}"
        parts.append(s)
    return " + ".join(parts)


def owned_resources(defs: list[dict], stats: list[dict] | None, righe: dict[int, Any] | None = None, *,
                    sistema: bool = True) -> list[dict]:
    """Le risorse che una scheda possiede, fra le definizioni del catalogo `defs`, ciascuna con il suo valore
    `attuale` (None = mai toccata: vale il massimo).
    - Le risorse di sistema ci sono sempre (`sistema=False` per un portatore che non è un PG: conta solo ciò che ha).
    - Una risorsa che segue una statistica (flag `segue_statistica`) c'è per chi ha quella statistica, come oggi il KI.
    - Ogni altra risorsa del catalogo c'è per chi ne ha la riga (`righe` = {id della risorsa: valore attuale})."""
    righe = righe or {}
    ha = {r.get("stat_id") for r in stats or []}
    out = []
    for d in defs:
        if d.get("segue"):
            sua = any(s in ha for s in d["segue"])
        else:
            sua = bool(sistema and d.get("di_sistema")) or d["id"] in righe
        if sua:
            out.append({**d, "attuale": righe.get(d["id"])})
    return out


def resource_max_fn(c: dict) -> Callable[[int], float]:
    """Funzione «massimo finale della risorsa con questo id» per la scheda `c`: formula più i modificatori sul
    massimo (anche quelli di un oggetto, D164). Una risorsa che la scheda non possiede vale 0; lo stesso un
    riferimento circolare (rifiutato già al salvataggio)."""
    owned = {r["id"]: r for r in c.get("risorse") or []}
    contributi = Contributi(c)
    fatte: dict[int, float] = {}
    in_corso: set[int] = set()

    def mx(rid: int) -> float:
        if rid in fatte:
            return fatte[rid]
        r = owned.get(rid)
        if r is None or rid in in_corso:
            return 0
        in_corso.add(rid)
        # la funzione unica: formula → modificatori sul massimo di questa risorsa
        fatte[rid] = clean(calcolo.calcola(formula_value(r["max"], c, mx, contributi),
                                           calcolo.per_risorsa(_mods(c), rid))["valore"])
        in_corso.discard(rid)
        return fatte[rid]
    return mx


def resource_maxes(c: dict) -> dict[str, float | int]:
    """Massimi delle risorse possedute, con la chiave delle API: {"hp": …, "mp": …, "sp": …, "ki"?: …}."""
    mx = resource_max_fn(c)
    return {r["code"]: mx(r["id"]) for r in c.get("risorse") or []}


def resource_values(c: dict) -> dict[str, float | int]:
    """Valori attuali delle risorse possedute, con la chiave delle API. Una risorsa mai toccata vale il massimo.
    **Mai oltre il massimo di adesso** (passo 8): un massimo può scendere mentre il valore salvato resta com'era (uno
    status che toglie Vitalità, una specializzazione tolta), e allora si legge entro il nuovo massimo, com'è sempre
    stato togliendo un oggetto. Ciò che si legge è ciò che si può spendere, e ciò che la prossima scrittura salva."""
    mx = resource_max_fn(c)
    return {r["code"]: clean(min(num(r["attuale"]), num(mx(r["id"])))) if r.get("attuale") is not None else mx(r["id"])
            for r in c.get("risorse") or []}


def regen_per_tick(c: dict, g: dict, res_max: Callable[[int], float] | None = None,
                   risorsa_id: int | None = None) -> float:
    """Quanto rende una regola di rigenerazione a ogni scatto: la sua formula (il bonus scritto a mano degli oggetti
    non c'è più, D161; un oggetto agisce con le abilità che concede, D164), passata dalla funzione unica con i
    modificatori della rigenerazione di quella risorsa (D476: «+3 Regen Mana» = 3 in più a ogni scatto, a turno o al
    minuto come la regola del contesto)."""
    base = formula_value(g["formula"], c, res_max or resource_max_fn(c))
    mods = calcolo.per_rigenerazione(_mods(c), risorsa_id) if risorsa_id is not None else []
    return calcolo.calcola(base, mods)["valore"] if mods else base


def regen_gain(per_tick: float, ogni: float, secondi: float) -> float:
    """Rigenerazione in `secondi` (D38): calcolata sul tempo trascorso, non a scatti. Una regola «`per_tick` ogni
    `ogni` secondi» è un ritmo: rende `per_tick × secondi / ogni`, con i decimali, anche per una frazione di scatto.
    Così il risultato non dipende da come il tempo viene diviso (60 minuti in una volta = un minuto per 60 volte).
    Può essere negativa: una risorsa che si disperde (D43)."""
    ogni = num(ogni)
    if ogni <= 0:
        return 0.0
    return num(per_tick) * num(secondi) / ogni


def regen_step(cur: float, top: float, delta: float) -> tuple[float, float]:
    """Applica una rigenerazione `delta` a una risorsa che vale `cur` su un massimo `top`: mai oltre il massimo, mai
    sotto zero (D43). Chi è già oltre il massimo non recupera (ma una rigenerazione negativa lo fa scendere). Ritorna (quanto è cambiata, nuovo
    valore), esatti: si arrotonda solo quando si mostra (D38). È l'unico calcolo, per la scheda e per lo scontro."""
    cur, top, delta = num(cur), num(top), num(delta)
    if delta >= 0:
        gain = max(0.0, min(top - cur, delta))
    else:
        gain = -min(max(cur, 0.0), -delta)
    return gain, cur + gain


def regenerate(c: dict, secondi: float, contesto_id: int | None, values: dict[str, float] | None = None) -> dict:
    """Passo di rigenerazione di una scheda (D15, D38): per ogni risorsa posseduta con una regola nel contesto dato,
    quanto cambia in `secondi`, mai oltre il massimo né sotto zero. Ritorna {chiave API: {gain, value, label}}
    nell'ordine delle risorse, con i valori esatti; senza una regola per il contesto la risorsa non compare.
    `values` = valori attuali da cui partire."""
    mx = resource_max_fn(c)
    values = values if values is not None else resource_values(c)
    out: dict[str, dict] = {}
    if contesto_id is None:
        return out
    for r in c.get("risorse") or []:
        g = next((x for x in r.get("regen") or [] if x["contesto_id"] == contesto_id), None)
        if g is None:
            continue
        top = num(mx(r["id"]))
        gain, value = regen_step(values.get(r["code"], top), top,
                                 regen_gain(regen_per_tick(c, g, mx, r["id"]), g["ogni"], secondi))
        out[r["code"]] = {"gain": clean(gain), "value": clean(value), "label": r["codice"]}
    return out


def _resource_derived(c: dict) -> dict[str, list[dict]]:
    """Le derivate che vengono dalle risorse possedute, nella stessa forma delle voci di `derived_defs`, divise per posto."""
    mx = resource_max_fn(c)

    def val(k: Contributi, t: dict) -> str:
        if t.get("risorsa_id") is not None:
            return _f(mx(t["risorsa_id"]))
        p = k.parti(t.get("stat_id"), num(t.get("div")) or 1, num(t.get("molt")))
        return _f(p["valore"]) + (f"×{_f(p['fattore'])}" if p["fattore"] != 1 else "")

    def div_di(k: Contributi, t: dict) -> float:
        if t.get("risorsa_id") is not None or t.get("stat_id") is None:
            return num(t.get("div"))
        return k.parti(t["stat_id"], num(t.get("div")) or 1, num(t.get("molt")))["divisore"]

    def voce(key: str, label: str, fmt: str, f: dict, coda: str = "", note: str | None = None,
             risorsa_id: int | None = None, regen_di: int | None = None) -> dict:
        # i modificatori di un massimo sono quelli della risorsa (per id); di una rigenerazione, quelli della
        # rigenerazione della risorsa (D476)
        d = {"key": key, "label": label, "fmt": fmt, "src": f.get("fonte") or "Regole",
             "calc": lambda k, c2, f=f: formula_value(f, c2, mx, k),
             "mods": (lambda c2, rid=regen_di: calcolo.per_rigenerazione(_mods(c2), rid)) if regen_di is not None
             else (lambda c2, rid=risorsa_id: calcolo.per_risorsa(_mods(c2), rid)),
             "formula": formula_text_of(f) + coda,
             "explain": lambda k, c2, f=f: formula_text_of(f, lambda t: val(k, t), lambda t: div_di(k, t)) + coda}
        if note:
            d["note"] = lambda c2, note=note: note
        return d
    out: dict[str, list[dict]] = {"risorse_sistema": [], "regen_sistema": [], "risorse_catalogo": []}
    for r in c.get("risorse") or []:
        label = f"{r['codice']} max" if r["name"] == r["codice"] else f"{r['name']} ({r['codice']}) max"
        massimo = voce(r["code"], label, "int", r["max"], note=r.get("note"), risorsa_id=r["id"])
        regen = [voce(g["chiave"], g.get("etichetta") or f"Regen {r['codice']}", "permin" if g["ogni"] == 60 else "dec",
                      g["formula"], f" {g['unita']}" if g.get("unita") else "", regen_di=r["id"])
                 for g in r.get("regen") or [] if g.get("chiave")]
        if r.get("di_sistema"):
            out["risorse_sistema"].append(massimo)
            out["regen_sistema"] += regen
        else:
            out["risorse_catalogo"] += [massimo, *regen]
    return out


def derived_catalog(defs: list[dict]) -> list[dict]:
    """Tutte le derivate che una scheda può avere, nell'ordine della scheda: [{key, label}]. `defs` = definizioni
    delle risorse del catalogo, da cui vengono massimi e rigenerazioni."""
    ris = _resource_derived({"risorse": defs})
    out: list[dict] = []
    for d in derived_defs():
        out += [{"key": x["key"], "label": x["label"]} for x in (ris[d["slot"]] if "slot" in d else [d])]
    return out


def resource_derived_labels(defs: list[dict]) -> dict[str, str]:
    """{chiave: etichetta} delle derivate che vengono dalle risorse `defs`: massimi e rigenerazioni mostrate.
    Sono le chiavi su cui possono agire i bonus degli oggetti."""
    return {d["key"]: d["label"] for gruppo in _resource_derived({"risorse": defs}).values() for d in gruppo}


def derived_for(c: dict) -> list[dict]:
    """Derivate che valgono per questa scheda: quelle legate a una statistica emergente solo se ce l'ha (`only_flag`),
    quelle delle risorse (massimi e rigenerazioni) dai dati delle risorse possedute."""
    out: list[dict] = []
    ris: dict[str, list[dict]] | None = None
    for d in derived_defs():
        if "slot" in d:
            ris = _resource_derived(c) if ris is None else ris
            out += ris[d["slot"]]
        elif not d.get("only_flag") or _has_flag(c, d["only_flag"]):
            out.append(d)
    return out


def _cap(limite: float | None, v: float) -> float:
    return min(limite, v) if limite is not None else v


def _tetto_out(t: dict | None) -> dict | None:
    """Il tetto nella forma delle risposte: {predefinito, valore, tagliato, prima (il valore prima del taglio),
    cambiato_da [{id, nome, passiva}]}."""
    if t is None:
        return None
    return {"predefinito": clean(t["predefinito"]), "valore": clean(t["valore"]), "tagliato": bool(t.get("tagliato")),
            "prima": clean(t.get("prima") or 0), "cambiato_da": list(t["cambiato_da"])}


def derived_values(c: dict) -> dict[str, float]:
    """Valore base di ogni derivata (senza bonus oggetti, con tetto). c = {stats, equip?, magia?}."""
    t = T(totals(c.get("stats") or []))
    return {d["key"]: clean(derivata_esito(d, c, t)["base"]) for d in derived_for(c)}


def formula_text(d: dict, c: dict, p: dict | None = None) -> str:
    if "formula_for" not in d:
        return d["formula"]
    if "params" in d:
        return d["formula_for"](c, parametri(d, c)[0] if p is None else p)
    return d["formula_for"](c)


def explain(d: dict, c: dict, p: dict | None = None) -> str:
    """Il calcolo della formula da leggere, con i valori e i **contributi** di adesso (D113 §5: «1510×2 / 100»).
    Ogni derivata ha la sua `explain`, scritta con `k.testo`."""
    k = Contributi(c)
    if "params" in d:
        return d["explain"](k, c, parametri(d, c)[0] if p is None else p)
    return d["explain"](k, c)


def derived(c: dict) -> list[dict]:
    """Lista Derived completa per la risposta API."""
    t = T(totals(c.get("stats") or []))
    out = []
    for d in derived_for(c):
        e = derivata_esito(d, c, t)
        riga = {
            "key": d["key"], "label": d["label"], "fmt": d["fmt"],
            "base": clean(e["base"]), "bonus": clean(e["bonus"]), "value": clean(e["valore"]),
            "formula": formula_text(d, c, e["parametri"]), "explain": explain(d, c, e["parametri"]),
            "src": d["src"], "note": d["note"](c) if "note" in d else None,
            # `cap` = il tetto che vale adesso per questo personaggio (D69); `tetto` dice se ha tagliato e chi lo ha cambiato
            "cap": clean(e["tetto"]["valore"]) if e["tetto"] is not None else None, "disputed": False,
            # D113 §5: i termini della formula, ciascuno con il contributo della sua statistica
            "contributi": contributi_out(e["contributi"]),
        }
        if e["tetto"] is not None:
            riga["tetto"] = _tetto_out(e["tetto"])
        # `explain` dei modificatori (D17): applicati e scartati, sui parametri della formula e sul valore finale.
        # C'è solo quando un modificatore tocca la derivata: senza, la riga è quella di sempre
        sp = calcolo.spiega(*e["esiti_parametri"], e["esito"], valore=e["valore"])
        if sp:
            riga["modificatori"] = sp
        out.append(riga)
    return out


def derived_combat(c: dict, chiavi: tuple[str, ...]) -> dict[str, dict]:
    """Per lo scontro: di ogni derivata richiesta {valore (com'è sulla scheda), base, mods (ciò che il calcolo ha
    usato oltre la base: bonus degli oggetti e modificatori)}. Il motore ricalcola dal vivo con gli status che cambiano
    durante lo scontro (engine.stat), con la stessa funzione unica."""
    t = T(totals(c.get("stats") or []))
    out = {}
    for d in derived_for(c):
        if d["key"] in chiavi:
            e = derivata_esito(d, c, t)
            # la base è la formula non tagliata: il motore ricalcola da lì e applica il tetto per ultimo (D69)
            out[d["key"]] = {"valore": clean(e["valore"]), "base": clean(e["grezza"]),
                             "mods": [*e["esito"]["applicati"], *e["esito"]["scartati"]],
                             "tetto": clean(e["tetto"]["valore"]) if e["tetto"] is not None else None}
    return out


# D117: anche il Bonus Fortuna, che il motore somma al tiro per colpire e al tiro del critico di chi agisce (0 per chi
# non ha la Fortuna: la derivata non c'è)
STAT_SCONTRO = (*STAT_COMBATTIMENTO, "bonusFortuna")


def valori_scheda(ri: dict) -> tuple[dict, dict, dict]:
    """Le statistiche di combattimento di un portatore (PG o PNG) **dalla funzione unica** (passo 8), come lo scontro le
    riceve e come le porta lo stato di lavoro fuori dagli scontri (app/status_istanze.py, pacchetto F):
    (`stat` = il valore di ognuna, `calcolo` = {chiave: {base, mods}} per quelle che hanno già dei modificatori,
    `tetti` = {chiave: tetto} per critico e blocco: il tetto che vale per questo personaggio, D69, che il motore
    applica per ultimo anche a ciò che gli status aggiungono dal vivo).
    Si calcolano senza ciò che gli status fanno al valore finale di una derivata: quello lo aggiunge il motore dal
    vivo, leggendo gli status nello stato (engine.stat), così non conta due volte e cambia appena uno status arriva
    o scade. Ciò che gli status fanno alle statistiche (STR, VIT…), ai parametri e ai massimi è già qui dentro.
    `calcolo` c'è anche per un valore che il tetto ha tagliato (base ≠ valore): il motore somma il Bonus Fortuna al
    critico **prima** del tetto (D117, D69), quindi gli serve il valore non tagliato."""
    fermi = {**ri, "modificatori": calcolo.senza_vivi(ri.get("modificatori"))}
    d = derived_combat(fermi, STAT_SCONTRO)
    stat_vals = {k: num((d.get(k) or {}).get("valore")) for k in STAT_SCONTRO}
    stat_vals["moltFis"] = stat_vals["moltFis"] or 1
    stat_vals["moltMag"] = stat_vals["moltMag"] or 1
    return (stat_vals, {k: {"base": v["base"], "mods": v["mods"]} for k, v in d.items()
                        if v["mods"] or num(v["base"]) != num(v["valore"])},
            {k: v["tetto"] for k, v in d.items() if v.get("tetto") is not None})


def free_points_total(level: int) -> int:
    return (level - 1) * level_up()["free_per_level"]


def free_points(level: int, stats: list[dict]) -> dict:
    total = free_points_total(level)
    used = int(sum(num(r.get("investiti")) for r in stats))
    # Dopo una morte il livello scende ma i punti investiti restano: il residuo non va sotto zero.
    return {"total": total, "used": used, "left": max(0, total - used)}


def next_talent_level(level: int) -> int:
    e = level_up()["talent_every"]
    return (level // e + 1) * e


def death_penalty(level: int, exp_pct: float, hubris: bool) -> dict:
    """La morte (D410: i numeri sono regole): fino al livello `morte_livello_protetto` non si perde nulla; sopra si
    perdono `morte_livelli_persi` livelli, `morte_livelli_persi_tracotanza` con la tracotanza."""
    if level <= regola("morte_livello_protetto"):
        return {"level": level, "exp_pct": exp_pct, "protected": True, "lost": 0}
    lost = clean(regola("morte_livelli_persi_tracotanza") if hubris else regola("morte_livelli_persi"))
    pos = max(1, level + exp_pct / 100 - lost)
    new_level = math.floor(pos)
    new_exp = js_round((pos - new_level) * 100)
    # il malus e il bonus della morte sono due status del catalogo (D50): li applica routers/combat.py
    return {"level": new_level, "exp_pct": new_exp, "lost": lost, "protected": False}


def power_rank(level: int) -> str:
    for r in reversed(power_ranks()):
        if level >= r["min"]:
            return r["name"]
    return power_ranks()[0]["name"]


def rarity_key(r: str | None) -> str:
    return re.sub(r"\s+", "", str(r or "").lower()).strip()


# ---------- Slot (D6, D9: vocabolario chiuso del motore; D163) ----------
# Dove si indossa un oggetto. Le chiavi sono quelle del vincolo del database (`models._SLOT`, un test le confronta);
# qui stanno il nome mostrato e il lato del manichino. Quali slot occupa un oggetto lo dice la sua definizione
# (`oggetto_slot`, app/oggetti.py): un elenco di alternative, ciascuna un insieme di slot (scelta 3010).
SLOTS = [
    {"key": "testa", "label": "Testa", "side": "left"},
    {"key": "collo", "label": "Collo", "side": "left"},
    {"key": "spalle", "label": "Spalle", "side": "left"},
    {"key": "mantello", "label": "Mantello", "side": "left"},
    {"key": "torso", "label": "Torso", "side": "left"},
    {"key": "polsi", "label": "Polsi", "side": "left"},
    {"key": "mani", "label": "Mani", "side": "right"},
    {"key": "cintura", "label": "Cintura", "side": "right"},
    {"key": "gambe", "label": "Gambe", "side": "right"},
    {"key": "piedi", "label": "Piedi", "side": "right"},
    {"key": "anello1", "label": "Anello", "side": "right"},
    {"key": "anello2", "label": "Anello", "side": "right"},
    {"key": "ninnolo1", "label": "Ninnolo", "side": "bottom"},
    {"key": "ninnolo2", "label": "Ninnolo", "side": "bottom"},
    {"key": "manoPrincipale", "label": "Mano principale", "side": "bottom"},
    {"key": "manoSecondaria", "label": "Mano secondaria", "side": "bottom"},
]
SLOT_KEYS = [s["key"] for s in SLOTS]
SLOT_LABELS = {s["key"]: s["label"] for s in SLOTS}
# Le tre chiavi dei valori «equip» delle formule di prima (Difesa, Difesa magica, Blocco), che il pacchetto B degli
# oggetti ha tolto dalle formule (scelta 3140; D171 le ha sostituite con i parametri `armatura` e `scudo`): restano
# chiavi riservate per i codici delle risorse (app/risorse.py).
EQUIP_FORMULA_KEYS = ["difesa", "difesaMagica", "blocco"]


# Le liste della scheda con un id stabile per elemento (D35, passo 0b) non ci sono più: l'ultima, i famigli, è
# diventata esemplari legati (D344, revisione 0074; app/famigli.py). Prima di lei inventario (revisione 0049), quest
# (0060), reputazione (0071) e maledizioni (0073) erano diventati entità.


def rules_config() -> dict:
    return {
        "creation": creation(),
        "level": level_up(),
        "sources": [dict(s) for s in SOURCES],
        "grades": list(GRADES),
        "rarities": [{"name": r["name"], "key": rarity_key(r["name"]), "chiave": r["key"], "grade": r["grade"],
                      "weapon_base": list(r["weapon_base"]), "creature_mult": r["creature_mult"]} for r in rarity_scale()],
        "rarita": rarita_vocabolario(),
        "positions": list(POSITIONS),
        "power_ranks": power_ranks(),
        "slots": [dict(s) for s in SLOTS],
    }


# ---------- Forgia del Master (porting di mockup/screens/wizards-*.js, decisioni del 20/11/2026) ----------
# Regole e numeri dei wizard di creazione: skill, classi, razze, titoli, PNG, incontri, incantesimi, miracoli.
# Funzioni pure su dict; la logica dei wizard (validazione per passo, anteprima, salvataggio) è in forge.py.


# Skill (Progressione, Sezioni 3–4). Deciso: ogni skill ha i suoi valori per Grado, scelti nel wizard (uno per Grado).
SKILL_TYPES = ["Combat", "Craft", "Utility", "Gathering", "Defense", "Knowledge", "Language", "Social", "Classe"]
SKILL_GRADES = 10
GRADE1_RULE = {
    "Combat": "Al primo uso vero in combattimento.",
    "Craft": "Dopo un lavoro completo fatto sotto la guida di un PNG che pratica il mestiere.",
    "Gathering": "Dopo un lavoro completo fatto sotto la guida di un PNG che pratica il mestiere.",
}
ACQUIRE = [
    {"v": "Level up", "l": "Level up (abilità di classe ogni 5 livelli)"},
    {"v": "Libro", "l": "Libro (tomi rari)"},
    {"v": "Quest training", "l": "Quest training con un PNG Maestro"},
    {"v": "Titolo", "l": "Inclusa in un titolo"},
    {"v": "Sviluppo organico", "l": "Sviluppo organico (rarissimo)"},
]


def linear_grades(v1: float) -> list[float]:
    """«Lineare dal I»: il valore del Grado I moltiplicato per il Grado."""
    return [clean(num(v1) * (i + 1)) for i in range(SKILL_GRADES)]


def weapon_grade_rows() -> list[dict]:
    """Le righe per grado che la Forgia propone a una skill d'arma (Progressione, Sezione 4): regole
    `skill_arma_precisione` e `skill_arma_danno` (D528)."""
    return [{"what": "Precisione", "unit": "%", "vals": linear_grades(regola("skill_arma_precisione"))},
            {"what": "Danno", "unit": "%", "vals": linear_grades(regola("skill_arma_danno"))}]


def grade_text(rows: list[dict], g: int) -> str:
    """Testo di una skill al Grado g (1–10): «+4% Precisione, +2% Danno»."""
    out = []
    for r in rows or []:
        vals = r.get("vals") or []
        v = num(vals[g - 1]) if len(vals) >= g else 0
        what = str(r.get("what") or "").strip()
        if not what or v == 0:
            continue
        unit = "%" if r.get("unit", "%") == "%" else f" {r.get('unit')}"
        out.append(f"{'+' if v > 0 else ''}{fmt_n(v)}{unit} {what}")
    return ", ".join(out)


# Classi
CLASS_TYPES = [{"v": "base", "l": "Base", "sub": "scelta alla creazione"},
               {"v": "avanzata", "l": "Avanzata", "sub": "si sblocca giocando"},
               {"v": "produzione", "l": "Di produzione", "sub": "mestiere, si sblocca giocando"}]
CLASS_LABEL = {"base": "Classe base", "avanzata": "Classe avanzata", "produzione": "Classe di produzione"}
def talent_levels() -> list[int]:
    """I livelli a cui una classe dà un talento, come li propone la Forgia: i primi quattro multipli della regola
    `livello_talento_ogni` (D410; 5, 10, 15, 20 nel seme)."""
    e = level_up()["talent_every"]
    return [e * i for i in range(1, 5)]

# Razze (Ambientazione, Razze e popolazioni). Deciso: statistiche e talenti razziali liberi, senza limiti fissi.
RACE_TEMPLATES = [
    {"name": "Elfi di Eldermoor", "origin": "Eldermoor", "desc": "Longevi, custodi della magia naturale, legati all'Albero Mondo; saggi ma distaccati dalle faccende dei mortali."},
    {"name": "Nani delle Montagne", "origin": "Montagne", "desc": "Artigiani della forgia dalla resistenza leggendaria, in clan patriarcali fondati sull'onore.", "rel": [{"race": "Umani", "rel": "Alleati"}]},
    {"name": "Dragonborn dei Vulcani", "origin": "Regioni vulcaniche", "desc": "Discendenti dei draghi, in tribù dove il potere magico fa la gerarchia; respirano l'elemento del loro lignaggio."},
    {"name": "Drow", "origin": "Profondità", "desc": "Elfi corrotti dall'oscurità, esiliati nelle caverne: una società crudele e raffinata."},
    {"name": "Svirfneblin", "origin": "Profondità", "desc": "Gnomi delle profondità, minatori che comunicano con vibrazioni nella roccia."},
    {"name": "Duergar", "origin": "Profondità", "desc": "Nani grigi con poteri psionici, forgiano metalli impossibili alla luce dei funghi."},
    {"name": "Halfling", "origin": "Eldermoor", "desc": ""},
    {"name": "Elementali minori", "origin": "Qadesh", "desc": ""},
]
RACE_ORIGINS_EXTRA = ["Montagne", "Regioni vulcaniche", "Profondità", "Altro"]
RELATIONS = ["Alleati", "Cordiali", "Neutrali", "Diffidenti", "Ostili"]
RACE_PREVIEW_KEYS = ["hp", "mp", "sp", "evasione", "precisione", "carico"]


def race_level1_stats(mods: dict, catalog: dict | None = None) -> list[dict]:
    """PG di livello 1 della razza: statistiche base 10 e modificatori razziali nella colonna «Altro».
    `catalog` = {codice: {stat_id, name, flags}} delle statistiche del catalogo (statistiche.mappa): così l'anteprima
    riconosce Fortuna e Fede dal flag come una scheda vera."""
    codes = list(dict.fromkeys([*BASE_STATS, *mods.keys()]))
    cat = catalog or {}
    return [{"code": k, "name": cat.get(k, {}).get("name") or STAT_NAMES.get(k, k),
             "kind": "base" if k in BASE_STATS else "avanzata",
             "iniziale": creation()["base"] if k in BASE_STATS else 0, "creazione": 0, "investiti": 0, "levelup": 0,
             "altro": num(mods.get(k)), "titoli": 0,
             "stat_id": cat.get(k, {}).get("stat_id"), "flags": list(cat.get(k, {}).get("flags") or [])} for k in codes]


# Titoli (Sistema Status Sociale, Sezione 1). Deciso: l'evoluzione sostituisce il titolo precedente e ne toglie i bonus.
TITLE_ACQ = {"Comune": "Impegno normale", "Non Comune": "Dedizione specifica", "Raro": "Imprese notevoli",
             "Epico": "Gesta che cambiano il mondo", "Leggendario": "Solo 1–2 per server",
             "Mitico": "Trascende la mortalità", "Divino": "Intervento diretto di una divinità"}
TITLE_EX = {"Comune": "Primo Sangue: +2 STR, +1 VIT, +5% critici vs umanoidi", "Raro": "Ammazzadraghi: +10 STR/VIT, +5 tutte",
            "Epico": "Salvatore di Regni: +15 tutte", "Leggendario": "Primo tra i Mortali: +25 tutte, regen raddoppiata"}
TITLE_EFFECTS = ["nessuno", "passivo", "attivo"]


def expand_title_bonus(rows: list[dict]) -> dict:
    """Bonus di un titolo: "ALL" vale per le 4 statistiche base, codici ripetuti si sommano."""
    out: dict[str, float] = {}
    for r in rows or []:
        v = num(r.get("val"))
        code = str(r.get("code") or "")
        if not code or not v:
            continue
        for k in (BASE_STATS if code == "ALL" else [code]):
            out[k] = clean(out.get(k, 0) + v)
    return out


# PNG (Sistema PNG)
TRUST_LEVELS = ["Scarso", "Neutrale", "Buono", "Eccellente"]

# Creature (Combat, "Creature" e "Taglia"): Danno = (base + L×passo) × rarità; Vita = (base + L×passo) × rarità ×
# taglia. I numeri sono regole (D410: `creatura_*`, `taglia_*`); le taglie sono il vocabolario chiuso del database
# (models._TAGLIE, revisione 0100).
from .models import _TAGLIE as TAGLIE  # noqa: E402  (una fonte sola: il CHECK del database, B4)


def sizes() -> list[dict]:
    """Le taglie con il loro moltiplicatore della vita: [{v, m}] (regole `taglia_fragile`…)."""
    return [{"v": t, "m": clean(regola(f"taglia_{t.lower()}"))} for t in TAGLIE]
ENVIRONMENTS = ["Foresta", "Montagna", "Grotta o dungeon", "Città", "Deserto", "Ghiacci", "Mare o costa", "Palude",
                "Sottosuolo", "Rovine", "Piano oscuro"]


def rarity_info(name: str | None) -> dict:
    """I dati di regole di una rarità, riconosciuta con `rarita_chiave` (chiave o nome); la prima se non lo è."""
    k = rarita_chiave(name)
    scala = rarity_scale()
    return next((r for r in scala if r["key"] == k), scala[0])


def size_mult(size: str | None) -> float:
    return next((s["m"] for s in sizes() if s["v"] == size), 1)


def creature(level: Any, rarity: str | None, size: str | None = "Normale") -> dict:
    r = rarity_info(rarity)
    m = size_mult(size)
    lv = max(0, int(num(level)))
    db, dp = clean(regola("creatura_danno_base")), clean(regola("creatura_danno_per_livello"))
    vb, vp = clean(regola("creatura_vita_base")), clean(regola("creatura_vita_per_livello"))
    return {"dmg": clean((db + lv * dp) * r["creature_mult"]), "hp": clean((vb + lv * vp) * r["creature_mult"] * m),
            "dmg_formula": f"({_f(db)} + {lv}×{_f(dp)}) × {r['creature_mult']}",
            "hp_formula": f"({_f(vb)} + {lv}×{_f(vp)}) × {r['creature_mult']} × {fmt_it(m)}"}


def arma_della_scala(dmg: Any) -> list[float]:
    """L'arma di chi non ha statistiche, dal danno della scala: [danno × `scala_arma_min`, danno × `scala_arma_max`]
    (D410). La usano la scala del livello e le creature che entrano in uno scontro (B3 del 05/12)."""
    return [js_round(num(dmg) * regola("scala_arma_min")), js_round(num(dmg) * regola("scala_arma_max"))]


def scala_del_livello(level: Any) -> dict:
    """**I numeri di chi non ha statistiche (D233)**: quelli di una creatura della scala del suo livello, con la rarità
    del livello e taglia normale. Vita e danno come una riga dell'incontro (`creature`); precisione, evasione, critico
    e iniziativa come una creatura entrata in uno scontro."""
    lv = max(0, int(num(level)))
    c = creature(lv, rarity_for_level(lv), "Normale")
    r = regola
    return {"hp": c["hp"], "arma": arma_della_scala(c["dmg"]),
            "stat_vals": {"precisione": clean(r("scala_precisione")),
                          "evasione": min(clean(r("scala_evasione_massima")),
                                          clean(r("scala_evasione_base")) + lv / _div1(r("scala_evasione_divisore"))),
                          "critico": clean(r("scala_critico")),
                          "iniziativa": clean(r("scala_iniziativa_base")) + lv / _div1(r("scala_iniziativa_divisore"))}}


def _div1(v: float) -> float | int:
    """Un divisore di regola: mai 0."""
    return clean(v) if v else 1


def fmt_it(x: float) -> str:
    """Numero all'italiana con al massimo 2 decimali (1,5)."""
    v = clean(round(num(x), 2))
    return str(v).replace(".", ",")


# Esperienza (Progressione, Sezione 2): pari livello 2%, ±1 punto per livello di differenza, 0–10%; bersagli inermi la
# metà; dal livello 10 metà, dal 50 un quarto. I numeri sono regole (D408, app/regole.py `exp`): chi non le passa
# legge quelle del quadro. Deciso: la rarità della creatura moltiplica l'EXP per grado³.
_CHIAVI_EXP = ("pari_livello", "per_livello", "minimo", "massimo", "inermi_fattore", "scalino1_livello",
               "scalino1_fattore", "scalino2_livello", "scalino2_fattore", "fuggiti_fattore")


def _regole_exp(regole: dict | None) -> dict:
    return {**{k: regola(f"exp_{k}") for k in _CHIAVI_EXP}, **(regole or {})}


def fattore_scalino(pg_level: Any, regole: dict | None = None) -> float:
    """Quanto vale un guadagno di EXP per un PG di quel livello (gli scalini, Progressione §2): 1, poi i due fattori."""
    r = _regole_exp(regole)
    pl = num(pg_level)
    return (r["scalino2_fattore"] if pl >= r["scalino2_livello"] else r["scalino1_fattore"]
            if pl >= r["scalino1_livello"] else 1)


def exp_gain(pg_level: Any, c_level: Any, regole: dict | None = None, *, inerme: bool = False,
             fuggito: bool = False) -> dict:
    r = _regole_exp(regole)
    base = max(r["minimo"], min(r["massimo"], r["pari_livello"] + r["per_livello"] * (num(c_level) - num(pg_level))))
    if inerme:
        base *= r["inermi_fattore"]
    if fuggito:  # D430: chi fugge dà una parte dell'EXP
        base *= r["fuggiti_fattore"]
    factor = fattore_scalino(pg_level, r)
    return {"base": clean(round(base, 6)), "factor": clean(factor), "pct": clean(round(base * factor, 6))}


def exp_for(pg_level: Any, creatures: list[dict], regole: dict | None = None) -> dict:
    """EXP (in % del livello) che un PG di quel livello prende da un incontro intero. Una riga con `inerme` vero è un
    bersaglio inerme o inattivo (la metà, D408); una con `fuggito` vero un nemico fuggito (D430)."""
    tot = 0.0
    parts = []
    for c in creatures:
        n = max(0, int(num(c.get("count"))))
        if not n:
            continue
        g = exp_gain(pg_level, c.get("level"), regole, inerme=bool(c.get("inerme")), fuggito=bool(c.get("fuggito")))
        rm = rarity_info(c.get("rarity"))["creature_mult"]
        tot += g["pct"] * rm * n
        parts.append(f"{n}× {str(c.get('name') or 'creatura').strip()}: {fmt_it(g['base'])}%"
                     + (" (inerme)" if c.get("inerme") else "")
                     + (" (fuggito)" if c.get("fuggito") else "")
                     + (f" × {fmt_it(g['factor'])}" if g["factor"] < 1 else "")
                     + (f" × {rm} ({rarity_info(c.get('rarity'))['name']})" if rm > 1 else ""))
    return {"pct": clean(round(tot, 6)), "parts": parts}


EXP_PER_LIVELLO = 100  # Progressione §2: «Ogni livello vale 100%» (la scala dell'EXP, non un numero di regola)


def avanzo_al_livello(avanzo: Any, da_livello: Any, regole: dict | None = None) -> float:
    """**L'avanzo di EXP ricontestualizzato al livello nuovo** (D431, l'autore 05/12): l'EXP oltre il 100% era
    guadagnata con il fattore dello scalino del livello di prima; al livello dopo vale quanto varrebbe lo stesso
    guadagno lì (avanzo / fattore di prima × fattore di dopo). Uguale finché i due livelli stanno nello stesso scalino."""
    r = _regole_exp(regole)
    prima, dopo = fattore_scalino(da_livello, r), fattore_scalino(num(da_livello) + 1, r)
    return num(avanzo) / prima * dopo if prima else num(avanzo)


def gain_exp(level: int, exp_pct: Any, pct: Any, regole: dict | None = None) -> dict:
    """Aggiunge EXP (in %): ogni 100% è un livello. **L'avanzo resta** (D431), ricontestualizzato a ogni livello salito
    (`avanzo_al_livello`). {level, exp_pct, ups}"""
    exp = num(exp_pct) + num(pct)
    ups = 0
    while exp >= EXP_PER_LIVELLO:
        exp = avanzo_al_livello(exp - EXP_PER_LIVELLO, level + ups, regole)
        ups += 1
    return {"level": level + ups, "exp_pct": clean(round(exp, 2)), "ups": ups}


EXP_MODES = ["intera", "divisa"]


def exp_share(full_by_pc: dict, mode: str) -> dict:
    """«Intera»: ogni PG prende la sua EXP; «divisa»: la sua EXP diviso il numero di PG che partecipano."""
    n = max(1, len(full_by_pc))
    return {k: clean(round(v / n if mode == "divisa" else v, 6)) for k, v in full_by_pc.items()}


# Difficoltà (deciso: la decide il Master; il wizard mostra una stima di riferimento, proposta):
# (ΣVita creature × Danno atteso creature) / (ΣVita gruppo × Danno atteso gruppo), il danno pesato sulla probabilità
# di colpire l'altra parte (D502, `difficulty`). Le soglie sono regole (D410,
# `difficolta_<fascia>_max`); i nomi e i toni delle fasce sono del programma.
_FASCE_DIFFICOLTA = [("banale", "Banale", "muted"), ("facile", "Facile", "good"), ("equilibrato", "Equilibrato", "violet"),
                     ("difficile", "Difficile", "warn"), ("mortale", "Mortale", "bad"), (None, "Impossibile", "bad")]
DIFFICULTY_LABELS = [b[1] for b in _FASCE_DIFFICOLTA]


def difficulty_bands() -> list[tuple]:
    """Le fasce della stima: [(soglia, nome, tono)], l'ultima senza soglia (infinito)."""
    return [(clean(regola(f"difficolta_{k}_max")) if k else math.inf, nome, tono) for k, nome, tono in _FASCE_DIFFICOLTA]


def _livelli_rarita() -> list[tuple]:
    """Proposta: rarità tipica dell'arma per livello (stima del danno dei PG senza arma registrata), dalla scala (D413:
    `fino_al_livello` di ogni rarità; l'ultima senza è aperta). [(ultimo livello, nome di prima)]."""
    righe = scala_rarita()
    out = [(math.inf if r.get("fino_al_livello") is None else r["fino_al_livello"], s["name"])
           for r, s in zip(righe, rarity_scale())]
    if not out or out[-1][0] != math.inf:  # una scala senza l'ultima aperta: l'ultima vale per ogni livello oltre
        out.append((math.inf, out[-1][1] if out else ""))
    return out


def difficulty_tone(label: str) -> str:
    return next((b[2] for b in _FASCE_DIFFICOLTA if b[1] == label), "muted")


def fascia_di_livello(level: Any) -> tuple[int, int | None]:
    """La fascia della scala in cui cade un livello (le stesse di `_livelli_rarita`, D413): (dal livello, al livello), con
    None per l'ultima, aperta. È il livello plausibile che vede chi non ha percezione dell'avversario (D243)."""
    da = 1
    for mx, _ in _livelli_rarita():
        if num(level) <= mx:
            return da, (None if mx == math.inf else int(mx))
        da = int(mx) + 1
    return da, None


def rarity_for_level(level: Any) -> str:
    return next(r for mx, r in _livelli_rarita() if num(level) <= mx)


def weapon_base_mid(rarity: str) -> float:
    a, b = rarity_info(rarity)["weapon_base"]
    return a if b is None else (a + b) / 2


def arma_della_rarita(rarita: Any) -> list[float] | None:
    """D456: il danno base di un'arma di quella rarità, dal catalogo delle rarità (D413): [arma_base_min,
    arma_base_max], con la massima uguale alla minima se la scala è aperta in alto. None se non è una rarità."""
    k = rarita_chiave(rarita)
    if k is None:
        return None
    a, b = rarity_info(k)["weapon_base"]
    return [a, a if b is None else b]


def valore_della_rarita(rarita: Any) -> float | int | None:
    """D457: il valore, in corone, di un oggetto di quella rarità che non scrive il suo (`rarita.valore_oggetto`).
    None se non è una rarità o se la rarità non lo dice."""
    k = rarita_chiave(rarita)
    r = next((x for x in scala_rarita() if x["chiave"] == k), None) if k else None
    v = (r or {}).get("valore_oggetto")
    return None if v is None else clean(num(v))


def weapon_base_range(rarity: str) -> str:
    a, b = rarity_info(rarity)["weapon_base"]
    return f"{fmt_n(a)}+" if b is None else f"{fmt_n(a)}–{fmt_n(b)}"


def pg_power(ri: dict, level: int) -> dict:
    """Danno per turno di un PG (proposta) = Base arma × max(molt. fisico, molt. magico) × attacchi per turno.
    La base è la stima della rarità del suo livello: l'arma indossata porterà il suo attacco con il pacchetto B degli
    oggetti (D165); dalla revisione 0049 nessun PG ha un'arma scritta sulla scheda."""
    d = {x["key"]: x["value"] for x in derived(ri)}
    base = weapon_base_mid(rarity_for_level(level))
    molt = max(num(d.get("moltFis")), num(d.get("moltMag")))
    att = num(d.get("attacchi")) or 1
    return {"hp": num(d.get("hp")), "dmg": base * molt * att, "base": base, "molt": molt, "att": att,
            "weapon": f"stima {rarity_for_level(level)}",
            # D502: precisione ed evasione come la scheda le calcola adesso; None se la scheda non le ha
            "precisione": None if d.get("precisione") is None else num(d["precisione"]),
            "evasione": None if d.get("evasione") is None else num(d["evasione"])}


def potenza_png(ri: dict, level: int) -> dict:
    """D512: la potenza di un PNG dell'archivio per la stima della difficoltà, nella forma di `pg_power`, con i numeri
    con cui entra in uno scontro (`portatore_motore.carica`): Vita = il massimo della sua scheda; precisione ed
    evasione della scheda, o della scala del livello se non ha statistiche (`scala`, D233); danno = l'arma della
    scala (media) se non ha statistiche, altrimenti la stima della rarità del livello, × max(molt. fisico, molt.
    magico) × attacchi per turno. Le armi indossate non contano, come per i PG (`pg_power`)."""
    stat_vals = dict(valori_scheda(ri)[0])
    if ri.get("scala"):
        scala = scala_del_livello(level)
        stat_vals.update(scala["stat_vals"])
        a, b = scala["arma"]
        base, arma = (a + b) / 2, f"scala del livello {level}"
    else:
        base, arma = weapon_base_mid(rarity_for_level(level)), f"stima {rarity_for_level(level)}"
    d = {x["key"]: x["value"] for x in derived(ri)}
    molt = max(num(stat_vals.get("moltFis")), num(stat_vals.get("moltMag"))) or 1
    att = num(d.get("attacchi")) or 1
    return {"hp": num(resource_maxes(ri).get("hp")), "dmg": base * molt * att, "base": base, "molt": molt, "att": att,
            "weapon": arma, "precisione": num(stat_vals.get("precisione")), "evasione": num(stat_vals.get("evasione"))}


def soglia_colpire(precisione: Any, evasione: Any) -> float:
    """La soglia del tiro per colpire sul d100 (D410): precisione − evasione, entro le regole `colpire_minimo` e
    `colpire_massimo`. Si colpisce con un tiro ≤ soglia. È la stessa del motore (engine.run_effects), che poi somma
    il Bonus Fortuna di chi agisce, senza tetto (D117)."""
    return max(regola("colpire_minimo"), min(regola("colpire_massimo"), num(precisione) - num(evasione)))


def probabilita_colpire(precisione: Any, evasione: Any) -> float:
    """D502: la probabilità (0–1) di colpire con quella precisione chi ha quell'evasione: la soglia del motore
    (`soglia_colpire`) su un d100, che il tiro tiene fra 0 e 100 (engine.Ctx.check)."""
    return max(0.0, min(100.0, soglia_colpire(precisione, evasione))) / 100


def difficulty(creatures: list[dict], powers: list[dict], nemici: list[dict] | None = None) -> dict:
    """La stima della difficoltà (proposta; D502): (ΣVita creature × Danno atteso creature) / (ΣVita gruppo × Danno
    atteso gruppo), con le fasce di `difficulty_bands` (invariate).
    **Danno atteso** di una parte = Σ sugli attaccanti di danno × probabilità media di colpire la parte avversaria
    (`probabilita_colpire`), dove la media è sugli avversari: per le creature sui PG del gruppo (uno a testa), per i
    PG su ogni esemplare delle creature (una riga con `count` 3 conta tre volte). La media semplice dice «un
    bersaglio a caso»: il motore non sceglie il bersaglio per evasione.
    Precisione ed evasione: dei PG quelle della scheda adesso (`pg_power`, chiavi `precisione`/`evasione`); delle
    creature quelle della scala del loro livello (`scala_del_livello`), le stesse con cui una creatura entra in uno
    scontro (portatore_motore.creature_combatants): la rarità e la taglia non le cambiano.
    Non contano il Bonus Fortuna né gli status vivi (la stima è prima dello scontro).
    **Un PG senza precisione o evasione** (una potenza senza quelle chiavi) torna a com'era prima di D502: i suoi
    attacchi colpiscono con probabilità 1 e le creature colpiscono lui con probabilità 1.
    `colpire` = la probabilità media di colpire di ogni parte, pesata sul danno (danno atteso / danno).
    **I PNG dell'archivio** (D512): chi sta con il gruppo è una potenza fra `powers`; chi sta coi nemici è in `nemici`
    (potenze nella forma di `potenza_png`) e conta come un esemplare delle creature, con la sua Vita, il suo danno, la
    sua precisione e la sua evasione."""
    unita: list[tuple[float, float, float, float]] = []  # (vita, danno, precisione, evasione) di ogni esemplare
    for c in creatures:
        n = max(0, int(num(c.get("count"))))
        k = creature(c.get("level"), c.get("rarity"), c.get("size"))
        sv = scala_del_livello(c.get("level"))["stat_vals"]
        unita += [(k["hp"], k["dmg"], sv["precisione"], sv["evasione"])] * n
    unita += [(num(p["hp"]), num(p["dmg"]), num(p.get("precisione")), num(p.get("evasione"))) for p in nemici or []]
    c_hp = sum(u[0] for u in unita)
    c_dmg = sum(u[1] for u in unita)
    p_hp = sum(num(p["hp"]) for p in powers)
    p_dmg = sum(num(p["dmg"]) for p in powers)

    def _contro_pg(prec: float, p: dict) -> float:
        return 1.0 if p.get("precisione") is None or p.get("evasione") is None else probabilita_colpire(prec, p["evasione"])

    def _del_pg(p: dict) -> float:
        if p.get("precisione") is None or p.get("evasione") is None or not unita:
            return 1.0
        return sum(probabilita_colpire(p["precisione"], u[3]) for u in unita) / len(unita)

    c_att = sum(u[1] * sum(_contro_pg(u[2], p) for p in powers) / len(powers) for u in unita) if powers else c_dmg
    p_att = sum(num(p["dmg"]) * _del_pg(p) for p in powers)
    ratio = (c_hp * c_att) / (p_hp * p_att) if p_hp * p_att > 0 else math.inf
    bande = difficulty_bands()
    band = next(b for b in bande if ratio < b[0]) if ratio != math.inf else bande[-1]
    return {"c_hp": clean(c_hp), "c_dmg": clean(c_dmg), "p_hp": clean(p_hp), "p_dmg": clean(round(p_dmg, 4)),
            "c_att": clean(round(c_att, 4)), "p_att": clean(round(p_att, 4)),
            "colpire": {"gruppo": clean(round(p_att / p_dmg, 4)) if p_dmg else None,
                        "creature": clean(round(c_att / c_dmg, 4)) if c_dmg else None},
            "ratio": None if ratio == math.inf else clean(round(ratio, 4)), "label": band[1], "tone": band[2]}


def top_rarity(creatures: list[dict]) -> str:
    best = rarity_scale()[0]
    for c in creatures:
        if rarity_info(c.get("rarity"))["grade"] > best["grade"]:
            best = rarity_info(c.get("rarity"))
    return best["name"]


# Bottino (deciso: lo decide il Master). Il wizard genera al momento un profilo di drop generico:
# un tiro d100 per creatura (max 6). I tipi di profilo e le loro soglie sono dati (D462: la tabella `profili_bottino`,
# `drop_kinds()`).
DROP_CATEGORIES = ["Arma", "Armatura", "Accessorio", "Consumabile", "Materiale raro", "Pergamena o libro"]


def rarity_step(name: str, d: int) -> str:
    i = max(0, rarita_grado(name) - 1)
    nomi = rarities()
    return nomi[max(0, min(len(nomi) - 1, i + d))]


def make_drop_profile(creatures: list[dict], rng, kind: str | None = None) -> dict:
    """Profilo di drop generato al momento: tabella d100 con soglie del tipo di profilo, rarità a partire dalla
    creatura più rara; monete = Corone numero × grado² / divisore, per un fattore a caso, più gli Scellini; materiali
    per creatura. I numeri sono le regole `bottino_…` (D528; nel seme grado²/4, ±50%, 0–19 Scellini)."""
    top = top_rarity(creatures)
    profili = drop_kinds()
    k = next((x for x in profili if x["name"] == kind), None) or rng.choice(profili)
    cats = rng.sample(DROP_CATEGORIES, 3)
    a = k["up"]
    b = a + k["same"]
    c = b + k["down"]
    rows = [
        {"from": 1, "to": a, "what": f"Oggetto {rarity_step(top, 1)} ({cats[0]})", "rarity": rarity_step(top, 1)},
        {"from": a + 1, "to": b, "what": f"Oggetto {top} ({cats[1]})", "rarity": top},
        {"from": b + 1, "to": c, "what": f"Oggetto {rarity_step(top, -1)} ({cats[2]})", "rarity": rarity_step(top, -1)},
        {"from": c + 1, "to": 100, "what": "Solo monete e materiali", "rarity": ""},
    ]
    coins = sum(int(num(x.get("count"))) * rarity_info(x.get("rarity"))["grade"] ** 2 / regola("bottino_corone_divisore")
                * rng.uniform(regola("bottino_corone_min"), regola("bottino_corone_max")) for x in creatures)
    mats = [{"name": f"Materiali di {str(x.get('name') or 'creatura').strip().lower()}",
             "qty": max(1, js_round(int(num(x.get("count")))
                                    * rng.uniform(regola("bottino_materiali_min"), regola("bottino_materiali_max")))),
             "rarity": rarity_info(x.get("rarity"))["name"]}
            for x in creatures]
    rolls = min(int(regola("bottino_tiri_max")), sum(int(num(x.get("count"))) for x in creatures))
    return {"kind": k["name"], "text": k["text"], "top": top, "rows": rows, "rolls": rolls,
            "corone": js_round(coins), "scellini": rng.randrange(int(regola("bottino_scellini_max")) + 1), "mats": mats}


def roll_drop(profile: dict, rng) -> dict:
    """«Tira il bottino»: un d100 per tiro sulla tabella del profilo, più monete e materiali."""
    rolls = []
    for _ in range(max(0, int(num(profile.get("rolls"))))):
        d = rng.randint(1, 100)
        row = next((r for r in profile.get("rows") or [] if num(r.get("from")) <= d <= num(r.get("to"))), None)
        rolls.append({"d100": d, "what": row["what"] if row else "—", "rarity": (row or {}).get("rarity") or ""})
    lines = [f"{r['what']} [d100 {r['d100']}]" for r in rolls if r["rarity"]]
    lines += [f"{m['qty']}× {m['name']} ({m['rarity']})" for m in profile.get("mats") or []]
    coins = ", ".join(x for x in [f"{profile['corone']} Corone" if profile.get("corone") else "",
                                  f"{profile['scellini']} Scellini" if profile.get("scellini") else ""] if x)
    if coins:
        lines.append(coins)
    return {"rolls": rolls, "text": "\n".join(lines)}


# ---- Incantesimi (Magia_Creazione_Incantesimi.txt, Magic.txt; decisioni 6–12 di docs/PROPOSTE.md) ----
# Sfere (passo 5 della migrazione a entità): sono voci del catalogo, non un elenco del programma. Le funzioni qui
# sotto non toccano il database: ricevono `sfere`, le definizioni preparate da app/sfere.py (`sfere.definizioni`):
#   {id, key, name, it, field, flags[], compat, giudizi{id dell'altra sfera: giudizio}, nota, meta{name, text}|None,
#    note_gradi, archiviata}
# - `key` è il codice con cui le bozze della Forgia indicano la sfera («Vis»), e non cambia mai. Ciò che si salva è
#   l'id: il codice diventa una definizione in `sphere_of` (per i calcoli del wizard) e un id in `forge.build`.
# - `compat` è il giudizio che la sfera dà a ogni altra sfera per cui non ha una riga in `giudizi`.
# - una sfera pura si riconosce dal flag `sfera_pura`, mai dal nome.
def sphere_of(sfere: list[dict] | None, key: Any) -> dict | None:
    """La sfera indicata da un codice scritto in una bozza o in un'abilità salvata; None se non è nel catalogo."""
    return next((x for x in sfere or [] if x["key"] == key), None)


def sphere_keys(sfere: list[dict] | None) -> list[str]:
    """I codici delle sfere che si possono scegliere (non archiviate), nell'ordine del catalogo."""
    return [x["key"] for x in sfere or [] if not x.get("archiviata")]


SPELL_ROLES = ["forma", "innesco", "sostanza", "direzione", "potenza", "durata", "bersaglio", "protezione"]
SPELL_ORIGINS = [
    {"key": "grimorio", "name": "Grimorio", "text": "Scritto in uno slot del Grimorio Basilare: si consolida subito, senza pratica.", "skill": True},
    {"key": "pratica", "name": "Pratica", "text": "Usato con continuità: entra «in pratica» come incantesimo di Grado I all'1%.", "skill": True},
    {"key": "improvvisato", "name": "Improvvisato", "text": "Composto sul momento: non diventa una skill finché non si consolida.", "skill": False},
]
COMPAT_LEVELS = {"S": {"name": "Forte", "tone": "good", "rank": 0}, "N": {"name": "Neutra", "tone": "muted", "rank": 1},
                 "W": {"name": "Debole", "tone": "warn", "rank": 2}, "D": {"name": "Pericolosa", "tone": "bad", "rank": 3}}
# Le metamagie (D462: la tabella `metamagie`, `metamagic()`), le zone magiche (`magic_zones()`) e le linee di potere
# (`ley_lines()`) sono dati (app/tabelle_nomi.py).


def sphere_meta_lv() -> int:
    """Quanti livelli aggiunge una metamagia di sfera (deciso: +2; regola `magia_metamagia_sfera`, D410)."""
    return int(regola("magia_metamagia_sfera"))


def spell_max_level() -> int:
    """Il livello di lancio più alto (regola `magia_livello_massimo`, D410; 10 nel seme)."""
    return max(1, int(regola("magia_livello_massimo")))


# D391: le fasce del backlash. Le soglie sono regole (app/regole.py, `backlash_fascia_<chiave>_max`), ogni fascia è uno
# status del catalogo con il flag `backlash_<chiave>` (FLAG_FASCIA): i nomi, i testi e ciò che fa sono suoi
BACKLASH_FASCE = ("minore", "moderato", "maggiore", "grave", "catastrofico")
FLAG_FASCIA = "backlash_"
BACKLASH_BASI = ("richiesto", "grado")  # la regola a scala `backlash_base`: da che cosa parte la gravità
# D395: ciò che fa una fascia quando il backlash avviene è un dato dello status della fascia, il valore del suo flag
# (`backlash_<fascia>`): {lancio (1 = l'incantesimo va, fra 0 e 1 = va ridotto per quel fattore, 0 = fallisce),
# danno (il danno a chi lancia = la gravità × questo), a_terra (chi lancia va a terra)}. Un flag senza valore = lo
# status e basta: l'incantesimo va, nessun danno
FASCIA_SENZA_EFFETTO = {"lancio": 1.0, "danno": 0.0, "a_terra": False}


_SFERA_IGNOTA = {"id": None, "compat": "N", "giudizi": {}}  # un codice che non è nel catalogo: neutra, senza giudizi


def _judge(a: dict, b: dict) -> str:
    """Come la sfera `a` giudica la combinazione con `b`: la sua riga per `b`, altrimenti il suo giudizio predefinito."""
    return a["giudizi"].get(b["id"], a["compat"])


def pair_compat(a: str, b: str, sfere: list[dict] | None) -> dict:
    """Giudizio di una coppia di sfere: se i due punti di vista differiscono vale il più severo (deciso)."""
    da, db_ = sphere_of(sfere, a) or _SFERA_IGNOTA, sphere_of(sfere, b) or _SFERA_IGNOTA
    x, y = _judge(da, db_), _judge(db_, da)
    level = x if COMPAT_LEVELS[x]["rank"] >= COMPAT_LEVELS[y]["rank"] else y
    return {"a": a, "b": b, "level": level, "name": COMPAT_LEVELS[level]["name"], "tone": COMPAT_LEVELS[level]["tone"],
            "views": [f"{a} → {b}: {COMPAT_LEVELS[x]['name']}", f"{b} → {a}: {COMPAT_LEVELS[y]['name']}"], "disagree": x != y}


def compat_pairs(keys: list[str], sfere: list[dict] | None) -> list[dict]:
    return [pair_compat(keys[i], keys[j], sfere) for i in range(len(keys)) for j in range(i + 1, len(keys))]


def worst_pair(pairs: list[dict]) -> dict | None:
    w = None
    for p in pairs:
        if w is None or COMPAT_LEVELS[p["level"]]["rank"] > COMPAT_LEVELS[w["level"]]["rank"]:
            w = p
    return w


def zone_mod(keys: list[str], zone: str) -> dict:
    """Sintonia della zona: +N per la sfera favorita, −N per quella sfavorita; con più sfere si somma, limite ±N
    (N = regola `magia_zona_sintonia`, 2 nel seme; D410)."""
    z = next((x for x in magic_zones() if x["key"] == zone), None)
    if not z or not z["key"]:
        return {"mod": 0, "parts": []}
    n = clean(regola("magia_zona_sintonia"))
    s = 0
    parts = []
    for k in keys:
        if k == z.get("plus"):
            s += n
            parts.append(f"{k} +{_f(n)}")
        if k == z.get("minus"):
            s -= n
            parts.append(f"{k} −{_f(n)}")
    return {"mod": max(-n, min(n, s)), "parts": parts}


def spell_levels(spheres: list[dict], level: Any, meta: list[str], zone: str = "", ley: Any = 0) -> dict:
    """Livello di lancio = base + metamagia (+2 per quelle di sfera) + `magia_via_traversa` (1 nel seme,
    D528) per ogni sfera in uso traverso; efficacia = base + linea di potere + sintonia (minimo 1)."""
    keys = [x.get("s") for x in spheres]
    base = int(level) if isinstance(level, (int, float)) and float(level).is_integer() else 0
    meta_std = sum(m["lv"] for m in metamagic() if m["key"] in meta)
    meta_sph = sum(1 for k in keys if f"sph:{k}" in meta) * sphere_meta_lv()
    trav = sum(1 for x in spheres if x.get("trav")) * int(regola("magia_via_traversa"))
    z = zone_mod(keys, zone)
    ley_v = int(num(ley))
    return {"base": base, "meta_std": meta_std, "meta_sph": meta_sph, "meta": meta_std + meta_sph, "trav": trav,
            "cast": base + meta_std + meta_sph + trav, "zone": z["mod"], "zone_parts": z["parts"], "ley": ley_v,
            "eff": max(1, base + ley_v + z["mod"])}


def spell_cost(cast: int, combo: bool = False) -> int:
    """Mana = coefficiente × L × (L+1) (10 nel seme: livello 1 = 20, il Dardo arcano); combinazione × il suo fattore
    (1,5). Regole `magia_costo_coefficiente`, `magia_combinazione_costo` (D410)."""
    return js_round(regola("magia_costo_coefficiente") * cast * (cast + 1)
                    * (regola("magia_combinazione_costo") if combo else 1))


def livello_del_costo(richiesto: Any, gradi: Any) -> int | None:
    """**Il livello su cui si paga il Mana** (D395: l'energia mossa davvero): il livello richiesto, fermo al grado più
    basso fra le sfere dell'incantesimo, mai sotto 1. None se non c'è un livello richiesto o non si sanno i gradi."""
    gradi = [int(num(g)) for g in gradi or []]
    if richiesto is None or not gradi or int(num(richiesto)) < 1:
        return None
    return max(1, min(int(num(richiesto)), min(gradi)))


def fattore_del_costo(richiesto: Any, livello: Any) -> float:
    """Quanto del costo scritto si paga lanciando al `livello` del costo invece che al livello richiesto (D395): il
    rapporto fra le due formule del Mana (×1,5 di una combinazione si semplifica). 1 se i due livelli coincidono o
    uno non c'è. Il costo scritto nella definizione è il prezzo al livello richiesto, anche se l'ha scritto il Master:
    si paga in proporzione (scelta tecnica 5131)."""
    if richiesto is None or livello is None or int(num(richiesto)) < 1 or int(num(livello)) >= int(num(richiesto)):
        return 1.0
    return spell_cost(int(num(livello))) / spell_cost(int(num(richiesto)))


def costo_sul_grado(costo: Any, fattore: Any) -> float:
    """Il costo al lancio pagato sul grado (D395): il costo scritto × `fattore_del_costo`, arrotondato all'intero come
    la formula del Mana. Con fattore 1 resta com'è."""
    f = num(fattore) if fattore is not None else 1.0
    return num(costo) if f == 1 else float(js_round(num(costo) * f))


def cast_turns(cast: int, combo: bool = False) -> int:
    """Tempo di lancio ⌈L/divisore⌉ turni (3 nel seme; minimo 1); combinazione × il suo fattore (1,5). Regole
    `magia_lancio_divisore`, `magia_combinazione_tempo` (D410)."""
    return math.ceil(max(1, math.ceil(cast / _div1(regola("magia_lancio_divisore"))))
                     * (regola("magia_combinazione_tempo") if combo else 1))


def spell_cd(cast: int) -> int:
    """Ricarica ⌈L/divisore⌉ turni (2 nel seme), mai sotto il minimo (1). Regole `magia_ricarica_divisore`,
    `magia_ricarica_minima` (D410)."""
    return max(int(regola("magia_ricarica_minima")), math.ceil(cast / _div1(regola("magia_ricarica_divisore"))))


def sphere_reqs(spheres: list[dict], cast: int, gradi: dict | None) -> list[dict]:
    """Il grado del personaggio in ogni sfera dell'incantesimo, a confronto con il livello richiesto (il livello di
    lancio, D391: il mago lancia sempre con il grado pieno che ha; sotto, lo scarto alza il backlash). **È solo
    un'informazione** (D10, D30, SCHEMA §7): non esiste più «sfera mancante», né per un incantesimo semplice né per
    uno combinato, e nulla viene bloccato. L'overcast vero si calcola al lancio, sul nodo che il giocatore sceglie
    (app/uso.py); qui `status` dice come andrebbe oggi lanciando con la radice: `ok` oppure `overcast`.
    `gradi` = {codice della sfera: {grado, complessivo, pct}}: il grado della conoscenza della sfera che il
    personaggio ha nel catalogo (`uso.gradi_sfere`, cercata per id della sfera, mai per nome); una sfera che non c'è
    non è stata studiata (`studiata` falso, grado 0)."""
    rec = max(1, min(spell_max_level(), cast))
    out = []
    for x in spheres:
        g = (gradi or {}).get(x.get("s"))
        has = int(num(g.get("grado"))) if g else 0
        out.append({"s": x.get("s"), "rec": rec, "has": has, "complessivo": int(num(g.get("complessivo"))) if g else 0,
                    "pct": g.get("pct") if g else None, "studiata": g is not None,
                    "status": "overcast" if has < rec else "ok"})
    return out


def _pesi(regole: dict | None) -> dict:
    return (regole or {}).get("pesi") or {}


def backlash_fattori(spheres: list[dict], richiesto: Any, gradi: dict | None, sfere: list[dict] | None,
                     regole: dict | None) -> dict:
    """**I fattori del backlash che vengono dai dati** (D391): lo scarto, la sfera pura, la coppia peggiore. Non tocca
    il database: `spheres` = [{s: codice}] le sfere dell'incantesimo; `richiesto` = il livello richiesto dall'effetto
    (il livello di lancio: base + metamagie + vie traverse, `spell_levels`); `gradi` = {codice: grado della sfera nel
    paradigma} (None = non si sa: lo scarto si vede al lancio); `sfere` = le definizioni del catalogo (anche solo
    quelle dell'incantesimo); `regole` = i numeri di `regole.backlash`.
    - **Lo scarto** di una sfera è max(0, richiesto − grado); conta quello della sfera peggiore × il peso dello scarto.
    - **Una sfera pura** (dal flag `sfera_pura`, mai dal nome) dà il suo peso una volta.
    - **La coppia peggiore**: Pericolosa o Debole, ciascuna con il suo peso.
    Ritorna {fattori [{tipo, label, v}], richiesto, grado (il grado più basso fra le sfere; None se non si sa),
    scarto (quello della sfera peggiore)}: è ciò che `backlash_esito` riceve, al lancio (il motore) e nella stima
    della Forgia."""
    pesi = _pesi(regole)
    keys = [x.get("s") for x in spheres or []]
    rich = int(num(richiesto)) if richiesto is not None else None
    f: list[dict] = []
    scarti = {k: max(0, rich - int(num((gradi or {}).get(k)))) for k in keys} if gradi is not None and rich else {}
    peggiore = max(scarti.values(), default=0)
    if peggiore:
        k = next(k for k in keys if scarti.get(k) == peggiore)
        f.append({"tipo": "scarto", "v": peggiore * num(pesi.get("scarto")),
                  "label": f"Scarto {peggiore} ({k}: grado {int(num(gradi.get(k)))}, richiesto {rich})"})
    pure = [k for k in keys if "sfera_pura" in ((sphere_of(sfere, k) or {}).get("flags") or ())]  # dal flag
    if pure:
        f.append({"tipo": "sfera_pura", "label": f"Sfera pura ({'/'.join(pure)})", "v": num(pesi.get("sfera_pura"))})
    wp = worst_pair(compat_pairs(keys, sfere))
    if wp and wp["level"] == "D":
        f.append({"tipo": "coppia", "label": f"Coppia pericolosa {wp['a']} + {wp['b']}",
                  "v": num(pesi.get("coppia_pericolosa"))})
    elif wp and wp["level"] == "W":
        f.append({"tipo": "coppia", "label": f"Coppia debole {wp['a']} + {wp['b']}", "v": num(pesi.get("coppia_debole"))})
    grado = min((int(num(gradi.get(k))) for k in keys), default=None) if gradi is not None else None
    return {"fattori": [x for x in f if x["v"]], "richiesto": rich, "grado": grado, "scarto": peggiore}


def backlash_esito(pezzi: dict | None, regole: dict | None, mods: list[dict] | None = None, rischio: Any = 0,
                   scarto_conta: bool = True) -> dict:
    """**Il backlash: l'unica funzione** (D391), per il lancio (il motore), per l'uso registrato a mano e per la stima
    della Forgia, con gli stessi pezzi. `pezzi` = l'esito di `backlash_fattori`; `regole` = i numeri di
    `regole.backlash`, con le fasce che portano il loro status (`fasce[].status_id`); `mods` = i modificatori dei
    punti di rischio di chi lancia (`calcolo.per_rischio_backlash`: status e abilità passive); `rischio` = il rischio %
    scritto nella meccanica dell'abilità; `scarto_conta` falso = il Master ha tolto l'overcast (lo scarto vale 0).
    - **I punti** = i fattori dei dati **e il rischio della meccanica**, che entra nello stesso conto come punti
      (rischio % / `pct_per_punto`, il fattore `meccanica`), poi i modificatori con la funzione unica (D17: `somma`,
      `imposta`, `aumenta`, per ultimo `tetto`). Così un modificatore vale su tutto il rischio: «tetto 0» lo azzera
      qualunque altro fattore ci sia, senza un caso a parte (lo status «Apoteosi», D394, D395: solo un dato).
    - **La probabilità** = punti × `pct_per_punto`, fra 0 e 100. Da 0 in giù non si tira.
    - **La gravità** = la base × `molt_livello` + i punti, mai sotto 0. La base è il livello richiesto o il grado (la
      regola a scala `backlash_base`).
    - **La fascia** è la prima la cui soglia contiene la gravità; l'ultima non ha soglia. Ognuna è uno status.
    - **Ciò che la fascia fa** se il backlash avviene (D395, `effetto`): {lancio, danno, a_terra} dal valore del flag
      dello status (`fasce[].effetto`, `effetto_fascia`), con `danno_valore` = la gravità × `danno`.
    Senza `regole` (un'abilità che non viene dal catalogo) non c'è la percentuale per punto: conta solo il rischio
    della meccanica, nessun modificatore, nessuna gravità. Con `pct_per_punto` a 0 i punti non danno probabilità, e
    il rischio della meccanica non ha come entrare nel conto: vale 0.
    Ritorna {punti, fattori [{tipo, label, v}], probabilita, gravita, base {tipo, v}, fascia (id dello status o None),
    fascia_chiave, effetto (None senza una fascia), scarto, rischio}."""
    pezzi = pezzi or {}
    fattori = [dict(x) for x in pezzi.get("fattori") or []]
    rischio = max(0.0, num(rischio))
    if not regole:
        return {"punti": 0, "fattori": [], "probabilita": clean(max(0.0, min(100.0, rischio))), "gravita": None,
                "base": None, "fascia": None, "fascia_chiave": None, "effetto": None, "scarto": 0,
                "rischio": clean(rischio)}
    pct = num(regole.get("pct_per_punto"))
    if rischio and pct > 0:  # il rischio della meccanica in punti: lo stesso conto dei fattori e dei modificatori
        fattori.append({"tipo": "meccanica", "label": f"Rischio della meccanica {fmt_n(rischio)}%", "v": rischio / pct})
    if not scarto_conta:
        for x in fattori:
            if x.get("tipo") == "scarto":
                x.update(v=0, tolto=True, label=f"{x['label']}: overcast tolto dal Master")
    motore = sum(num(x.get("v")) for x in fattori)
    es = calcolo.calcola(motore, mods or [])
    for m in es["applicati"]:
        nome = calcolo.nome_di(m)
        if m["tipo"] == "somma":
            fattori.append({"tipo": "modificatore", "label": nome, "v": num(m.get("valore"))})
        elif m["tipo"] == "imposta":
            fattori.append({"tipo": "modificatore", "label": f"{nome} (imposta {fmt_n(num(m.get('valore')))})",
                            "v": num(m.get("valore")) - motore})
    if es["aumenta"]:
        fattori.append({"tipo": "modificatore", "label": f"Aumenti {fmt_n(es['aumenta'])}%",
                        "v": es["prima_del_tetto"] - ((num(es["imposta"]["valore"]) if es["imposta"] else motore)
                                                      + es["somma"])})
    if es["tetto"] is not None and es["valore"] != es["prima_del_tetto"]:  # D395: per ultimo, il tetto
        fattori.append({"tipo": "modificatore", "v": es["valore"] - es["prima_del_tetto"],
                        "label": f"{calcolo.nome_di(es['tetto'])} (tetto {fmt_n(num(es['tetto'].get('valore')))})"})
    punti = es["valore"]
    prob = max(0.0, min(100.0, punti * pct))
    tipo = regole.get("base") if regole.get("base") in BACKLASH_BASI else BACKLASH_BASI[0]
    base_v = int(num(pezzi.get("richiesto") if tipo == "richiesto" else pezzi.get("grado")))
    gravita = max(0.0, base_v * num(regole.get("molt_livello")) + punti)
    fascia = next((x for x in regole.get("fasce") or [] if x.get("max") is None or gravita <= num(x["max"])), None)
    effetto = None
    if fascia is not None:  # D395: ciò che la fascia fa se il backlash avviene, dai dati del suo status
        effetto = effetto_fascia(fascia.get("effetto"))
        effetto["danno_valore"] = clean(gravita * num(effetto["danno"]))
    return {"punti": clean(punti), "fattori": [{**x, "v": clean(num(x["v"]))} for x in fattori],
            "probabilita": clean(prob), "gravita": clean(gravita), "base": {"tipo": tipo, "v": base_v},
            "fascia": (fascia or {}).get("status_id"), "fascia_chiave": (fascia or {}).get("chiave"),
            "effetto": effetto, "scarto": pezzi.get("scarto") or 0, "rischio": clean(rischio)}


def effetto_fascia(valore: Any) -> dict:
    """**Ciò che fa una fascia** (D395) dal valore del suo flag sullo status: {lancio, danno, a_terra}, ogni numero
    nel suo intervallo (lancio fra 0 e 1, danno mai sotto 0). Ciò che manca vale come `FASCIA_SENZA_EFFETTO`."""
    v = valore if isinstance(valore, dict) else {}
    out = dict(FASCIA_SENZA_EFFETTO)
    if v.get("lancio") is not None:
        out["lancio"] = clean(max(0.0, min(1.0, num(v["lancio"]))))
    if v.get("danno") is not None:
        out["danno"] = clean(max(0.0, num(v["danno"])))
    out["a_terra"] = bool(v.get("a_terra"))
    return out


def testo_effetto_fascia(e: dict | None) -> str:
    """L'esito di un backlash avvenuto, da leggere (D395): «l'incantesimo va a segno ridotto (×0,5); 13 danni a chi
    lancia»."""
    e = e or FASCIA_SENZA_EFFETTO
    lancio = num(e.get("lancio", 1))
    parti = ["l'incantesimo va a segno" if lancio >= 1 else "l'incantesimo fallisce" if lancio <= 0
             else f"l'incantesimo va a segno ridotto (×{fmt_dec(lancio, 2)})"]
    if num(e.get("danno_valore")) > 0:
        parti.append(f"{fmt_n(num(e['danno_valore']))} danni a chi lancia")
    if e.get("a_terra"):
        parti.append("chi lancia va a terra")
    return "; ".join(parti)


def backlash_mods_ipotetici(scelte: Any, disponibili: Any) -> list[dict]:
    """I modificatori del rischio per una stima (la Forgia, D391): `scelte` = [{id, n}] le fonti indicate fra le
    `disponibili` (app/backlash.py, `fonti`: status e abilità passive con una riga `rischio_backlash`), ciascuna per n
    (gli stack di uno status, le protezioni prese): una riga con un valore vale per ognuna, una senza vale n, come
    l'intensità di un'istanza (`calcolo.da_status`). Una fonte si indica con `tipo` (`status`, il default, o
    `abilita`) e `id`: status e voci hanno id da tabelle diverse. Una fonte che non è fra le disponibili non conta."""
    per_id = {(f.get("tipo") or "status", f.get("id")): f for f in disponibili or [] if isinstance(f, dict)}
    out: list[dict] = []
    for i, x in enumerate(scelte if isinstance(scelte, list) else []):
        f = per_id.get((x.get("tipo") or "status", x.get("id"))) if isinstance(x, dict) else None
        n = int(num(x.get("n"))) if isinstance(x, dict) else 0
        if f is None or n < 1:
            continue
        out += calcolo.da_status(f.get("righe") or [], nome=f.get("nome") or "", status_id=f.get("id"), stack=n,
                                 valore=n, ordine=["", i])
    return calcolo.per_rischio_backlash(out)


def backlash_registro(pezzi: dict | None, regole: dict | None, mods: list[dict] | None, rischio: Any, esito: dict,
                      tiro: Any = None, avvenuto: bool | None = None) -> dict:
    """Ciò che di un backlash si scrive con l'uso (D391): l'esito, il tiro, se è avvenuto (`calcolato` = ciò che ha
    deciso il programma, che resta anche quando il Master corregge `avvenuto`), e gli **ingressi** del calcolo (i
    pezzi, le regole di allora, i modificatori ridotti a ciò che il calcolo legge, il rischio della meccanica): con
    loro `backlash_ricalcola` rifà lo stesso conto senza lo scarto, se il Master toglie l'overcast."""
    corti = [{"tipo": m.get("tipo"), "valore": m.get("valore"), "effetto": m.get("effetto"),
              "ordine": list(m.get("ordine") or ["", 0]), "origine": {"nome": calcolo.nome_di(m)}}
             for m in mods or [] if not m.get("tace")]
    return {**esito, "tiro": tiro, "avvenuto": avvenuto, "calcolato": avvenuto,
            "ingressi": {"pezzi": copy.deepcopy(pezzi or {}), "regole": copy.deepcopy(regole or {}), "mods": corti,
                         "rischio": num(rischio)}}


def backlash_ricalcola(rec: dict, scarto_conta: bool) -> dict:
    """Il backlash registrato rifatto con gli stessi ingressi (D391), con o senza lo scarto (il Master ha tolto o
    rimesso l'overcast). Il tiro e ciò che il programma aveva deciso (`calcolato`) restano com'erano; «è avvenuto» si
    rilegge dallo **stesso tiro** con la probabilità nuova, come al lancio (avviene se tiro ≤ probabilità; prova
    «Magia»). Senza un tiro (al lancio non si è tirato, o l'uso registrato a mano) resta com'era."""
    ing = rec.get("ingressi") or {}
    esito = backlash_esito(ing.get("pezzi"), ing.get("regole") or None, ing.get("mods"), ing.get("rischio"),
                           scarto_conta=scarto_conta)
    out = {**rec, **esito}
    if rec.get("tiro") is not None:
        p = num(esito["probabilita"])
        out["avvenuto"] = p > 0 and num(rec["tiro"]) <= p
    return out


def spell_meta_names(meta: list[str], sfere: list[dict] | None) -> list[str]:
    out = []
    for k in meta:
        if k.startswith("sph:"):
            s = k[4:]
            m = (sphere_of(sfere, s) or {}).get("meta")
            if m:
                out.append(f"{m['name']} ({s})")
        else:
            m = next((x for x in metamagic() if x["key"] == k), None)
            if m:
                out.append(m["name"])
    return out


# ---- Miracoli (decisioni 13–22 di docs/PROPOSTE.md): i miracoli sono skill, livelli 1–10 ----
# Gli dei (passo 5) sono voci del catalogo: le funzioni ricevono `dei`, le definizioni preparate da app/dei.py
# (`dei.definizioni`): {id, key, name, alias, domain, domain_id, domain_root, epithet, sphere, tone, affine[], vows[], archiviata}.
# `key` è la chiave che le bozze della Forgia mandano («luxor»): non cambia mai. Ciò che si salva è l'id.
def god_of(dei: list[dict] | None, *, key: Any) -> dict | None:
    """Il dio indicato dalla chiave di una bozza: è il punto in cui la chiave diventa una definizione (e quindi un
    id). Un dio non si cerca mai per nome: le voci salvate lo indicano per id (il nome scritto nelle voci di prima
    passa solo da `dei.per_nome`)."""
    return next((g for g in dei or [] if g["key"] == key), None)


MIRACLE_NATURES = [
    {"key": "benedizione", "name": "Benedizione", "text": "Potenzia un alleato, un oggetto o un luogo"},
    {"key": "guarigione", "name": "Guarigione", "text": "Ripristina Vita, chiude ferite, cura malattie"},
    {"key": "protezione", "name": "Protezione", "text": "Scudi, santuari, difesa da influenze ostili"},
    {"key": "castigo", "name": "Castigo", "text": "Danno o punizione inflitta in nome del dio"},
    {"key": "rivelazione", "name": "Rivelazione", "text": "Visioni, verità nascoste, presagi"},
    {"key": "purificazione", "name": "Purificazione", "text": "Scaccia maledizioni, veleni e corruzione"},
    {"key": "intercessione", "name": "Intercessione", "text": "Chiede al dio di intervenire di persona"},
]
MIRACLE_AGAINST = [
    {"key": "indebolito", "name": "Il prodigio si indebolisce", "text": "Effetto dimezzato; il Mana è speso per intero.", "from_text": True},
    {"key": "cessa", "name": "Il prodigio non avviene", "text": "Nessun effetto; il Mana è speso.", "from_text": True},
    {"key": "favore1", "name": "Perdita di favore (−1 grado)", "text": "Il prodigio riesce, ma il dio se ne ricorda."},
    {"key": "favore2", "name": "Perdita di favore (−2 gradi)", "text": "Il prodigio fallisce e il chierico porta un segno del disfavore."},
    {"key": "maledizione", "name": "Maledizione divina", "text": "Il favore crolla a Maledizione divina; il dio può mandare un castigo."},
]


def miracle_cost(level: int) -> int:
    """Mana = coefficiente × L × (L+1) (12,5 nel seme: livello 1 = 25, la Cura Minore). Regola
    `miracolo_costo_coefficiente` (D410)."""
    return js_round(regola("miracolo_costo_coefficiente") * level * (level + 1))


def char_fede(stats: list[dict]) -> float:
    """Fede di un personaggio: la statistica emergente con il flag `fede` (si sblocca quando crede in un dio); 0 se non
    c'è. Si riconosce dal flag del catalogo, mai dal nome o dal codice (D16)."""
    row = emergent(stats, flag="fede")
    return stat_total(row) if row else 0


def potenza_c() -> float:
    """D67: quanto il grado moltiplica la potenza quando il miracolo non lo indica (ciò che l'editor propone). Regola
    `miracolo_potenza_grado` (D410; 1 nel seme)."""
    return clean(regola("miracolo_potenza_grado"))


def fattore_grado(c: Any, grado: Any) -> float:
    """Quanto il grado di un miracolo ne moltiplica la potenza (D67): `1 + c × (grado − 1)`. Grado I → 1, qualunque
    sia `c`; con `c = 0` il grado non conta; `c` vuoto vale `potenza_c()`."""
    return 1.0 + (potenza_c() if c is None else max(0.0, num(c))) * max(0.0, num(grado) - 1)


def potenza_esito(a: Any, b: Any, fede: Any, mods: list[dict] | None = None, *, c: Any = None, grado: Any = 1) -> dict:
    """**La potenza di un miracolo** (D16, D27, D67): la base è `(1 + c × (grado − 1)) × (a + b × Fede)` (`a` = ciò
    che il miracolo fa senza Fede, `b` = quanto aggiunge ogni punto di Fede, `c` = quanto il grado la moltiplica;
    stanno sulla definizione. `grado` = quello con cui il miracolo viene usato, D62; chi non lo indica calcola al
    grado I, dove il fattore è 1). Poi i modificatori sulla potenza (`mods`, già scelti per quel miracolo con
    `calcolo.per_potenza`), dalla **funzione unica**: `imposta`, `somma`, `aumenta` da specializzazioni, status e
    titoli (D27, D33). Nessun tetto, nessun requisito, nessun altro moltiplicatore di chi invoca; il favore del dio
    conta solo se qualcuno lo esprime con un modificatore.
    Ritorna l'esito del calcolo (app/calcolo.calcola). È l'unico punto che la calcola: lo usano il motore (base
    `potenza` della meccanica), la scheda, la Forgia e le richieste."""
    return calcolo.calcola(fattore_grado(c, grado) * (num(a) + num(b) * max(0.0, num(fede))), mods)


def potenza_miracolo(a: Any, b: Any, fede: Any, mods: list[dict] | None = None, *, c: Any = None, grado: Any = 1) -> float:
    """Il valore della potenza di un miracolo (vedi `potenza_esito`). Senza modificatori e al grado I è `a + b × Fede`."""
    return potenza_esito(a, b, fede, mods, c=c, grado=grado)["valore"]


def forge_config(stats: list[dict], magia: dict, gods: list[dict]) -> dict:
    """Costanti della Forgia per il frontend (opzioni dei wizard). `stats` = [{code, name}]: le quattro statistiche
    di sistema più tutte le emergenti del catalogo (statistiche.elenco). `magia` = sfere, note di compatibilità e
    metamagie di sfera del catalogo (sfere.per_forgia); `gods` = gli dei del catalogo (dei.pubblici)."""
    return {
        "stats": [{"code": s["code"], "name": s["name"]} for s in stats],
        "skill_types": list(SKILL_TYPES), "acquire": copy.deepcopy(ACQUIRE), "grade1_rule": dict(GRADE1_RULE),
        "weapon_grade_rows": weapon_grade_rows(),
        "class_types": copy.deepcopy(CLASS_TYPES), "talent_levels": talent_levels(),
        "race_templates": copy.deepcopy(RACE_TEMPLATES), "race_origins_extra": list(RACE_ORIGINS_EXTRA),
        "relations": list(RELATIONS),
        "title_acq": dict(TITLE_ACQ), "title_examples": dict(TITLE_EX), "title_effects": list(TITLE_EFFECTS),
        "trust": list(TRUST_LEVELS), "sizes": sizes(), "environments": list(ENVIRONMENTS),
        "difficulty": [{"max": None if b[0] == math.inf else b[0], "label": b[1], "tone": b[2]} for b in difficulty_bands()],
        "drop_kinds": drop_kinds(), "exp_modes": list(EXP_MODES),
        "spheres": copy.deepcopy(magia["spheres"]), "spell_roles": list(SPELL_ROLES),
        "spell_origins": copy.deepcopy(SPELL_ORIGINS), "compat_notes": dict(magia["compat_notes"]),
        "metamagic": metamagic(), "sphere_meta": copy.deepcopy(magia["sphere_meta"]), "sphere_meta_lv": sphere_meta_lv(),
        "zones": magic_zones(), "ley_lines": ley_lines(),
        "gods": copy.deepcopy(gods), "natures": copy.deepcopy(MIRACLE_NATURES), "favor": favor_scale(),
        "against": copy.deepcopy(MIRACLE_AGAINST), "spell_max_level": spell_max_level(),
        # D461: i numeri che i testi d'aiuto della Forgia della magia citano (scelta 5304 rivista)
        "magia_regole": {"lancio_divisore": clean(regola("magia_lancio_divisore")),
                         "combinazione_tempo": clean(regola("magia_combinazione_tempo")),
                         "ricarica_divisore": clean(regola("magia_ricarica_divisore")),
                         "ricarica_minima": clean(regola("magia_ricarica_minima")),
                         "zona_sintonia": clean(regola("magia_zona_sintonia"))},
    }


# ---------- Modifica della scheda da parte del Master ----------

# Colonne di origine che il Master scrive a mano: non «Oggetti» (dagli oggetti equipaggiati) né «Titoli» (dai titoli
# posseduti), che sono calcolate.
EDITABLE_SOURCES = [k for k in SOURCE_KEYS if k not in COMPUTED_SOURCES]
GRADE_MAX = len(GRADES)


def _rarity_errors(where: str, rarity: Any, required: bool = True) -> list[str]:
    if not rarity and not required:
        return []
    if rarita_chiave(rarity) is None:
        return [f"{where}: rarità «{rarity or '—'}» fuori scala ({', '.join(rarities())})."]
    return []


def sheet_errors(sheet: dict) -> list[str]:
    """Controlla le regole sui dati di scheda modificati dal Master. sheet contiene solo le sezioni presenti
    nella modifica, più "stats" (sempre, per i codici). Restituisce i messaggi d'errore in italiano."""
    errs: list[str] = []
    stats = sheet.get("stats") or []
    codes = [r.get("code") for r in stats]
    if "stats" in sheet.get("_changed", ()):
        dup = sorted({c for c in codes if codes.count(c) > 1})
        if dup:
            errs.append(f"Statistiche duplicate: {', '.join(dup)}.")
        for code in BASE_STATS:
            row = next((r for r in stats if r.get("code") == code), None)
            if row is None:
                errs.append(f"La statistica base {code} non si può rimuovere.")
            elif row.get("kind") != "base":
                errs.append(f"{code} è una statistica base.")
        for r in stats:
            if r.get("code") not in BASE_STATS and r.get("kind") == "base":
                errs.append(f"{r.get('code')}: solo {', '.join(BASE_STATS)} sono statistiche base.")
            if stat_total(r) < 0:
                errs.append(f"{r.get('code')}: il totale non può essere negativo.")
    return errs


# Risorse di una scheda nelle API: dict {chiave: valore}, dove la chiave è il codice minuscolo della risorsa ("hp",
# "ki"…). Quali chiavi ci sono lo dicono i massimi (`resource_maxes`), cioè le risorse che la scheda possiede: nessun
# elenco fisso (D9). Di una risorsa si mostra il codice (`resource_label`).

def resource_label(key: str) -> str:
    return str(key).upper()


def clamp_resources(resources: dict | None, maxes: dict) -> dict:
    """Risorse correnti entro i massimi: una risorsa mancante (es. KI appena ottenuto) parte dal massimo,
    una che la scheda non possiede più sparisce."""
    r = resources or {}
    return {k: clean(min(num(r.get(k, maxes[k])), num(maxes[k]))) for k in maxes}


def resource_errors(resources: dict, maxes: dict) -> list[str]:
    errs = [f"{resource_label(k)}: il personaggio non possiede questa risorsa." for k, v in resources.items()
            if v is not None and k not in maxes]
    return errs + [f"{resource_label(k)} oltre il massimo ({fmt_res(resources[k])} su {fmt_n(maxes[k])})."
                   for k in maxes if num(resources.get(k)) > num(maxes.get(k))]


# ---------- Combattimento (funzioni pure su dict) ----------

def fmt_dec(x: Any, cifre: int = 4) -> str:
    """Numero con i suoi decimali (al più `cifre`), virgola all'italiana e senza zeri in coda: 50, 0,1, 0,225. Per i
    due numeri della potenza di un miracolo, che `fmt_n` arrotonderebbe all'intero."""
    v = round(num(x), cifre)
    return (f"{v:.{cifre}f}".rstrip("0").rstrip(".") or "0").replace(".", ",")


def fmt_n(x: float) -> str:
    """Intero con separatore delle migliaia all'italiana. È l'arrotondamento «a schermo» dei testi scritti dal
    server (registri): i valori delle risorse si conservano esatti (D38)."""
    return f"{js_round(num(x)):,}".replace(",", ".")


def fmt_res(x: float) -> str:
    """Il valore attuale di una risorsa come si mostra (D54): per difetto, 99,6 → 99. Ciò che si legge è sempre ciò
    che si può spendere; il confronto con un costo resta sul valore esatto (D38)."""
    return f"{math.floor(num(x) + 1e-9):,}".replace(",", ".")


def durata_circa(secondi: float) -> str:
    """Quanto manca, detto con l'unità più grande che ci sta e arrotondato per eccesso: «1 giorno», «3 mesi»,
    «2 turni». Per le ricariche (D73): sotto il minuto si contano i turni di scontro."""
    s = max(0.0, num(secondi))
    for u in ("anni", "mesi", "giorni", "ore", "minuti"):
        quanto, uno, tanti = CD_SECONDI[u], CD_UNO[u], CD_UNITS[u]
        if s >= quanto:
            n = int(math.ceil(s / quanto))
            return f"{fmt_n(n)} {uno if n == 1 else tanti}"
    n = int(math.ceil(s / turno_secondi()))
    return f"{fmt_n(n)} {'turno' if n == 1 else 'turni'}"


def durata_testo(secondi: float) -> str:
    """Una durata come la dice il tavolo: «1 ora», «30 minuti», «18 secondi», «2 giorni». Solo per i testi."""
    s = int(num(secondi))
    for u in ("giorni", "ore", "minuti"):
        quanto, uno, tanti = CD_SECONDI[u], CD_UNO[u], CD_UNITS[u]
        if s >= quanto and s % quanto == 0:
            return f"{fmt_n(s // quanto)} {uno if s == quanto else tanti}"
    return f"{fmt_n(s)} {'secondo' if s == 1 else 'secondi'}"


def fmt_delta(x: float) -> str:
    """Una variazione con il segno, arrotondata all'intero come ogni numero mostrato: «+17», «−3». Una variazione
    che c'è ma non arriva a 1 si scrive «+<1» (o «−<1»), per non mostrare «+0» a chi ha recuperato qualcosa."""
    x = num(x)
    segno = "−" if x < 0 else "+"
    return segno + ("<1" if 0 < abs(x) < 0.5 else fmt_n(abs(x)))


# D511: l'ora del mondo di una riga del registro appena scritta, che il salvataggio sostituisce con il presente del PG
# (app/presenti.py, `_ora_del_mondo_nel_registro`): qui non c'è il database
ORA_GIOCO_DA_SCRIVERE = "adesso"


def add_log(combat: dict, text: str, limit: int = 20) -> None:
    """Aggiunge una riga al registro del combattimento. `log_at` è parallelo a `log` (ora ISO UTC di ogni riga, "" per
    le righe di prima che non l'avevano): si riallinea dalla fine, così resta corretto anche dopo che `log` è stato
    svuotato (nuovo scontro, morte) senza toccare `log_at`. D511: `log_gioco`, parallelo allo stesso modo, è l'ora
    del mondo di ogni riga (None per le righe di prima): la riga nuova la riceve al salvataggio
    (`ORA_GIOCO_DA_SCRIVERE`)."""
    log = list(combat.get("log") or [])
    at = [str(x) for x in (combat.get("log_at") or [])]
    at = at[-len(log):] if log else []
    at = [""] * (len(log) - len(at)) + at
    gioco = list(combat.get("log_gioco") or [])
    gioco = gioco[-len(log):] if log else []
    gioco = [None] * (len(log) - len(gioco)) + gioco
    log.append(f"T{combat.get('turn', 1)} · {text}")
    at.append(datetime.now(timezone.utc).isoformat(timespec="seconds"))
    gioco.append(ORA_GIOCO_DA_SCRIVERE)
    combat["log"] = log[-limit:]
    combat["log_at"] = at[-limit:]
    combat["log_gioco"] = gioco[-limit:]


def end_turn(resources: dict, combat: dict, maxes: dict, regen: dict | None = None,
             ready: list[str] | None = None, status: list[str] | None = None) -> None:
    """Fine turno sulla scheda. `regen` = rigenerazione del turno, cioè l'esito di `regenerate` per i secondi di un
    turno nel contesto del turno di scontro: {chiave: {gain, value, label}} per ogni risorsa che ha una regola.
    `ready` = le abilità tornate pronte in questo turno: le ricariche le ha già fatte scalare il tempo
    (la reazione «ricariche» di `avanza_tempo`), qui si scrive solo la riga del registro.
    `status` = le righe su ciò che gli status addosso hanno fatto in questo turno (danni e cure a turno, D48; status
    terminati): anche quello lo ha già fatto il tempo. Sulla plancia non c'è più un elenco di «effetti» (D52)."""
    parts = []
    for k, g in (regen or {}).items():
        resources[k] = g["value"]
        parts.append(f"{g['label']} {fmt_delta(g['gain'])}")
    add_log(combat, "Fine turno" + (": " + ", ".join(parts) if parts else "") + ".")
    for riga in status or []:
        add_log(combat, riga)
    if ready:
        add_log(combat, f"Di nuovo pronte: {', '.join(ready)}.")
    combat["turn"] = int(combat.get("turn", 1)) + 1
