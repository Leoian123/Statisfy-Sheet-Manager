"""Regole STATISFY (porting di mockup/rules.js). Funzioni pure, nessun accesso al DB."""
from __future__ import annotations

import copy
import math
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from . import calcolo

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
     "help": "Bonus degli oggetti equipaggiati: calcolato dal server, non si inserisce a mano."},
]
# Colonne calcolate dal server: «Oggetti» dall'equipaggiamento, «Titoli» dai titoli posseduti (passo 9, D21).
COMPUTED_SOURCES = {"oggetti", "titoli"}
# Colonne inseribili: tutte le altre
STORED_SOURCE_KEYS = [s["key"] for s in SOURCES if s["key"] not in COMPUTED_SOURCES]
SOURCE_KEYS = [s["key"] for s in SOURCES]

CREATION = {"base": 10, "bonus_points": 20, "min": 1, "name_min": 3, "name_max": 15}
LEVEL = {"auto_per_level": 1, "free_per_level": 10, "talent_every": 5}
# Durata di un turno di scontro, in secondi (D15): l'unico punto in cui è scritta.
TURNO_SECONDI = 6

GRADES = ["Assoluto Novizio", "Novizio", "Praticante", "Amatore", "Dilettante", "Specializzando",
          "Abile", "Esperto", "Professionista", "Maestro"]
ROMAN = ["—", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

# ---------- Rarità (passo 9; D18, docs/migrazione/SCHEMA.md §10) ----------
# **Il vocabolario**: chiuso e ordinato, otto livelli. Ogni livello ha una chiave stabile (ciò che si salva e che il
# programma confronta) e un nome mostrato. L'ordine è la posizione nell'elenco. Solo questo è il vocabolario.
RARITA = [
    {"chiave": "comune", "nome": "Comune"}, {"chiave": "non_comune", "nome": "Non comune"},
    {"chiave": "raro", "nome": "Raro"}, {"chiave": "epico", "nome": "Epico"}, {"chiave": "unico", "nome": "Unico"},
    {"chiave": "leggendario", "nome": "Leggendario"}, {"chiave": "mitico", "nome": "Mitico"},
    {"chiave": "divino", "nome": "Divino"},
]
RARITA_CHIAVI = tuple(r["chiave"] for r in RARITA)
RARITA_NOMI = {r["chiave"]: r["nome"] for r in RARITA}
# **Dati di regole**, indicizzati per chiave e fuori dal vocabolario: il danno base delle armi e il moltiplicatore
# delle creature (grado³).
RARITA_REGOLE = {
    "comune": {"weapon_base": [15, 30], "creature_mult": 1},
    "non_comune": {"weapon_base": [30, 60], "creature_mult": 8},
    "raro": {"weapon_base": [60, 120], "creature_mult": 27},
    "epico": {"weapon_base": [120, 250], "creature_mult": 64},
    "unico": {"weapon_base": [250, 500], "creature_mult": 125},
    "leggendario": {"weapon_base": [500, 1000], "creature_mult": 216},
    "mitico": {"weapon_base": [1000, 2000], "creature_mult": 343},
    "divino": {"weapon_base": [2000, None], "creature_mult": 512},
}


def _rarita_norm(testo: str) -> str:
    return "".join(ch for ch in testo.lower() if not ch.isspace() and ch != "_")


_RARITA_PER_TESTO = {_rarita_norm(t): r["chiave"] for r in RARITA for t in (r["chiave"], r["nome"])}


def rarita_chiave(v: Any) -> str | None:
    """**L'unico punto che riconosce una rarità**: dalla chiave (`non_comune`) o dal nome scritto in un dato di prima
    (`Non Comune`, `Non comune`), senza badare a maiuscole e spazi. None se non è una rarità."""
    return _RARITA_PER_TESTO.get(_rarita_norm(v)) if isinstance(v, str) else None


def rarita_nome(chiave: str | None) -> str:
    """Il nome mostrato di una rarità, dalla chiave; vuoto se la chiave manca o non è nel vocabolario."""
    return RARITA_NOMI.get(chiave or "", "")


def rarita_grado(v: Any) -> int:
    """La posizione nella scala, da 1 (Comune) a 8 (Divino); 0 se non è una rarità."""
    k = rarita_chiave(v)
    return RARITA_CHIAVI.index(k) + 1 if k else 0


def rarita_vocabolario() -> list[dict]:
    """La scala come la ricevono gli editor: [{chiave, nome, grado}]."""
    return [{"chiave": r["chiave"], "nome": r["nome"], "grado": i + 1} for i, r in enumerate(RARITA)]


# I dati che non sono ancora entità (oggetti, missioni, talenti e titoli scritti sulle schede, creature degli
# incontri salvati prima di D68) hanno la rarità scritta con il nome di prima, «Non Comune» compreso: questo elenco
# serve a loro, e nasce dal vocabolario. Si toglie quando anche quelli avranno la chiave. Chi deve *riconoscere* una rarità usa
# `rarita_chiave`, mai il confronto con questi nomi.
_NOMI_DI_PRIMA = {"non_comune": "Non Comune"}
RARITY_SCALE = [{"key": r["chiave"], "name": _NOMI_DI_PRIMA.get(r["chiave"], r["nome"]), "grade": i + 1,
                 **RARITA_REGOLE[r["chiave"]]} for i, r in enumerate(RARITA)]
RARITIES = [r["name"] for r in RARITY_SCALE]

POWER_RANKS = [
    {"min": 1, "name": "Soldato Semplice"}, {"min": 100, "name": "Guerriero Scelto"},
    {"min": 200, "name": "Guerriero Importante"}, {"min": 300, "name": "Eroe"},
    {"min": 400, "name": "Leggenda"}, {"min": 500, "name": "Mito"}, {"min": 600, "name": "Divinità"},
]

POSITIONS = ["Mischia", "Media distanza", "Lunga distanza", "Elevato", "Coperto"]

# Le quattro classi di partenza. Dal passo 11 sono i **dati iniziali** del catalogo delle classi (D6), non più
# l'autorità su cosa esiste: da qui li prende il seed (app/classi.py `SEED`: nome, equipaggiamento iniziale e, nella
# descrizione, l'abilità iniziale); creazione, Forgia e ogni altra parte del programma leggono il catalogo.
CLASSES = [
    {"id": "guerriero", "name": "Guerriero", "skill": "Attacco Possente", "skill_text": "+50% danno fisico",
     "cost": "15 SP", "cooldown": 3,
     "equip": [{"name": "Spada di Ferro", "type": "Arma", "equip_type": "unaMano", "weapon_base": 20, "req": {"STR": 15},
                "weight": 3, "stats_text": "Una mano · Base 20"},
               {"name": "Armatura di Cuoio Rinforzato", "type": "Armatura", "equip_type": "corazza",
                "bonus": {"difesa": 5}, "weight": 5, "stats_text": "Difesa 5"},
               {"name": "Scudo di Legno", "type": "Scudo", "equip_type": "scudo", "bonus": {"blocco": 20},
                "weight": 4, "stats_text": "Blocco 20%"}]},
    {"id": "mago", "name": "Mago", "skill": "Dardo Magico", "skill_text": "Colpisce sempre",
     "cost": "20 MP", "cooldown": 1,
     "equip": [{"name": "Bastone di Frassino", "type": "Arma", "equip_type": "dueMani", "weapon_base": 18,
                "req": {"INT": 15}, "weight": 3, "stats_text": "Due mani · Base 18 · +10% Mana"},
               {"name": "Vesti di Stoffa", "type": "Armatura", "equip_type": "corazza", "bonus": {"difesaMagica": 2},
                "weight": 2, "stats_text": "+3 Regen Mana"},
               {"name": "Grimorio Basilare", "type": "Libro", "equip_type": None, "weight": 1,
                "stats_text": "Dardo Magico + 2 slot liberi"}]},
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
                "weight": 2, "stats_text": "Difesa magica 5"},
               {"name": "Simbolo Sacro", "type": "Accessorio", "equip_type": "tenuto", "weight": 0.5,
                "stats_text": "Tenuto in mano secondaria · Focus divino"}]},
]

KINGDOMS = [
    {"id": "valeria", "name": "Valeria", "text": "Regno d'oro e grano. Il più comune per iniziare; moneta: Corone d'Oro."},
    {"id": "qadesh", "name": "Qadesh", "text": "Sole e sabbia, rotte carovaniere."},
    {"id": "frostland", "name": "Frostland", "text": "Ghiacci del nord, popoli duri."},
    {"id": "eldermoor", "name": "Eldermoor", "text": "Foreste verde e oro, tradizioni antiche."},
]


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


# Le colonne che sono bonus fissi portati dalla scheda (D25): entrano nel calcolo come `somma`, dopo un eventuale
# `imposta`. Le altre fanno la base. I titoli sono modificatori veri (passo 9): la colonna «Titoli» si calcola da
# loro e non si somma una seconda volta. Gli oggetti diventeranno modificatori quando saranno entità.
COLONNE_BONUS = {"oggetti": "Oggetti"}
COLONNE_BASE = [k for k in SOURCE_KEYS if k not in COMPUTED_SOURCES]
ORIGINE_TITOLO = "titolo"  # `origine.fonte_tipo` dei modificatori di una passiva che viene da un titolo posseduto


def titoli_di(mods: list[dict] | None) -> float | int:
    """La colonna «Titoli» di una statistica (D21): la somma dei bonus fissi (`somma`) che le passive concesse dai
    titoli posseduti danno a quella statistica (D82: un bonus è una passiva concessa). Si calcola in lettura dai
    modificatori del portatore e non si salva. Un titolo che imposta un valore o dà una percentuale non sta in una
    colonna: si legge nella spiegazione del totale."""
    return clean(sum(num(m.get("valore")) for m in mods or []
                     if m.get("tipo") == "somma" and (m.get("origine") or {}).get("fonte_tipo") == ORIGINE_TITOLO))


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
    proprie della riga; la colonna «Oggetti» è un bonus fisso (`somma`); poi i modificatori che il portatore ha su
    quella statistica (`row["mods"]`, messi da `con_modificatori`: titoli, status, specializzazioni…).
    La colonna «Titoli» **non è un addendo**: è la parte di quei modificatori che viene dai titoli posseduti
    (`titoli_di`), mostrata a parte (D21)."""
    base = sum(num(row.get(k)) for k in COLONNE_BASE)
    mods = [m for k, nome in COLONNE_BONUS.items() for m in calcolo.implicito(nome, row.get(k))]
    return calcolo.calcola(base, mods + list(row.get("mods") or []))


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
        stats.append({**r, "mods": suoi, "titoli": titoli_di(suoi)})
    return {**c, "modificatori": list(mods), "stats": stats}


def totals(stats: list[dict]) -> dict[str, float | int]:
    return {row["code"]: stat_total(row) for row in stats}


def magic(c: dict) -> dict:
    return {"nucleo": 0, "talenti": 0, **(c.get("magia") or {})}


def magic_divisor(c: dict) -> int:
    m = magic(c)
    return max(10, 100 - 10 * (int(num(m["nucleo"])) + int(num(m["talenti"]))))


def equip(c: dict) -> dict:
    return {"difesa": 0, "difesaMagica": 0, "blocco": 0, **(c.get("equip") or {})}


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
DERIVED: list[dict] = [
    {"slot": "risorse_sistema"},   # massimo delle risorse di sistema
    {"key": "carico", "label": "Carico massimo", "fmt": "kg", "src": "Regole",
     "calc": lambda k, c: 50 + k("STR", molt=2), "formula": "50 + STR×2 kg",
     "explain": lambda k, c: f"50 + {k.testo('STR', molt=2)} kg"},
    # D113 §5: due termini, la Destrezza e la Fortuna (statistica emergente con il flag `fortuna`, D9), ciascuno con il
    # suo contributo: un modificatore sulla Fortuna cambia solo il suo
    {"key": "evasione", "label": "Evasione", "fmt": "pct", "src": "Regole", "params": {"divisore": 20},
     "calc": lambda k, c, p: k("DEX", p["divisore"]) + (k("fortuna", p["divisore"]) if _has_flag(c, "fortuna") else 0),
     "formula": "DEX / 20 %",
     "formula_for": lambda c, p: (f"DEX / {_f(p['divisore'])} + {_code(c, 'fortuna')} / {_f(p['divisore'])} %"
                                  if _has_flag(c, "fortuna") else f"DEX / {_f(p['divisore'])} %"),
     "explain": lambda k, c, p: (f"{k.testo('DEX', p['divisore'])} + {k.testo('fortuna', p['divisore'])}"
                                 if _has_flag(c, "fortuna") else k.testo("DEX", p["divisore"]))},
    {"key": "precisione", "label": "Precisione", "fmt": "pct", "src": "Regole",
     "calc": lambda k, c: 70 + k("DEX", 10), "formula": "70 + DEX/10 %",
     "explain": lambda k, c: f"70 + {k.testo('DEX', 10, sep='/')}"},
    {"slot": "regen_sistema"},     # rigenerazioni delle risorse di sistema mostrate sulla scheda
    {"key": "bonusExp", "label": "Bonus EXP", "fmt": "pct", "src": "Regole", "params": {"divisore": 20},
     "calc": lambda k, c, p: k("INT", p["divisore"]), "formula": "INT / 20 %",
     "formula_for": lambda c, p: f"INT / {_f(p['divisore'])} %",
     "explain": lambda k, c, p: k.testo("INT", p["divisore"])},
    {"key": "moltFis", "label": "Molt. danno fisico", "fmt": "mult", "src": "Regole",
     "calc": lambda k, c: 1 + k("STR", 100), "formula": "1 + STR/100",
     "explain": lambda k, c: f"1 + {k.testo('STR', 100, sep='/')}"},
    {"key": "moltMag", "label": "Molt. danno magico", "fmt": "mult", "src": "Regole (decisa il 19/11/2026)",
     "calc": lambda k, c: 1 + k("INT", magic_divisor(c)),
     "formula": "1 + INT / divisore",
     "formula_for": lambda c: f"1 + INT/{magic_divisor(c)}",
     "explain": lambda k, c: f"1 + {k.testo('INT', magic_divisor(c), sep='/')}",
     "note": lambda c: (f"Divisore base 100, −10 per ogni grado di nucleo e talento magico "
                        f"(nucleo {magic(c)['nucleo']}, talenti {magic(c)['talenti']}).")},
    {"key": "difesa", "label": "Difesa", "fmt": "int1", "src": "Regole (decisa il 19/11/2026)",
     "calc": lambda k, c: k("VIT", 10) + num(equip(c)["difesa"]) * (1 + k("VIT", 100)),
     "formula": "VIT/10 + Difesa equip × (1 + VIT/100)",
     "explain": lambda k, c: f"{k.testo('VIT', 10, sep='/')} + {_f(num(equip(c)['difesa']))} × (1 + {k.testo('VIT', 100, sep='/')})",
     "note": lambda c: "Si sottrae al danno fisico subito (minimo 1)."},
    {"key": "difesaMag", "label": "Difesa magica", "fmt": "int1", "src": "Regole (decisa il 19/11/2026)",
     "calc": lambda k, c: k("INT", 10) + num(equip(c)["difesaMagica"]) * (1 + k("INT", 100)),
     "formula": "INT/10 + Difesa magica equip × (1 + INT/100)",
     "explain": lambda k, c: f"{k.testo('INT', 10, sep='/')} + {_f(num(equip(c)['difesaMagica']))} × (1 + {k.testo('INT', 100, sep='/')})",
     "note": lambda c: "Riduce gli effetti magici ostili; il danno magico diretto ignora la Difesa fisica."},
    {"key": "iniziativa", "label": "Iniziativa", "fmt": "dec", "src": "Regole (decisa il 19/11/2026)",
     "calc": lambda k, c: 10 + k("DEX", 10), "formula": "10 + DEX/10",
     "explain": lambda k, c: f"10 + {k.testo('DEX', 10, sep='/')}",
     "note": lambda c: "Ordine di turno decrescente; a parità agisce chi ha più DEX."},
    {"key": "critico", "label": "Prob. critico", "fmt": "pct", "src": "Regole (decisa il 19/11/2026)", "tetto": 75,
     "calc": lambda k, c: 5 + k("DEX", 40), "formula": "5 + DEX/40 % (max 75%)",
     "explain": lambda k, c: f"5 + {k.testo('DEX', 40, sep='/')}",
     "note": lambda c: "Il critico raddoppia il danno. I bonus degli oggetti si sommano, sempre entro il 75%."},
    {"key": "blocco", "label": "Prob. blocco", "fmt": "pct", "src": "Regole (decisa il 19/11/2026)", "tetto": 75,
     "calc": lambda k, c: (num(equip(c)["blocco"]) + k("STR", 40)) if num(equip(c)["blocco"]) > 0 else 0,
     "formula": "Blocco scudo + STR/40 % (solo con scudo, max 75%)",
     "explain": lambda k, c: (f"{_f(num(equip(c)['blocco']))} + {k.testo('STR', 40, sep='/')}" if num(equip(c)["blocco"]) > 0
                              else "nessuno scudo equipaggiato → 0"),
     "note": lambda c: "Un blocco riuscito annulla il colpo."},
    {"key": "attacchi", "label": "Attacchi per turno", "fmt": "dec", "src": "Regole",
     "calc": lambda k, c: 1 + k("DEX", molt=0.005), "formula": "1 + DEX×0.005",
     "explain": lambda k, c: f"1 + {k.testo('DEX', molt=0.005)}"},
    {"key": "velocita", "label": "Velocità movimento", "fmt": "pct", "src": "Regole",
     "calc": lambda k, c: 100 + k("DEX", 5), "formula": "100 + DEX/5 %",
     "explain": lambda k, c: f"100 + {k.testo('DEX', 5, sep='/')}"},
    {"key": "resVeleni", "label": "Res. veleni", "fmt": "pct", "src": "Regole", "params": {"divisore": 5},
     "calc": lambda k, c, p: k("VIT", p["divisore"]), "formula": "VIT / 5 %",
     "formula_for": lambda c, p: f"VIT / {_f(p['divisore'])} %",
     "explain": lambda k, c, p: k.testo("VIT", p["divisore"])},
    {"key": "resElementi", "label": "Res. elementi", "fmt": "pct", "src": "Regole", "params": {"divisore": 10},
     "calc": lambda k, c, p: k("VIT", p["divisore"]), "formula": "VIT / 10 %",
     "formula_for": lambda c, p: f"VIT / {_f(p['divisore'])} %",
     "explain": lambda k, c, p: k.testo("VIT", p["divisore"])},
    # Derivate delle statistiche avanzate: compaiono solo se il PG ha quella statistica
    # `bonusFortuna(divisore=100)`: il divisore della formula è il punto di partenza del divisore del contributo della
    # Fortuna (D113 §5): «Re dei Giochi» ne raddoppia il fattore, «All In» lo porta a 1 (D9, D17, D113 §4)
    {"key": "bonusFortuna", "label": "Bonus Fortuna sui tiri", "fmt": "dec", "src": "Regole", "only_flag": "fortuna",
     "params": {"divisore": 100},
     "calc": lambda k, c, p: k("fortuna", p["divisore"]), "formula": "Fortuna / 100",
     "formula_for": lambda c, p: f"{_code(c, 'fortuna')} / {_f(p['divisore'])}",
     "explain": lambda k, c, p: k.testo("fortuna", p["divisore"])},
    {"slot": "risorse_catalogo"},  # risorse del catalogo (KI…): massimo e rigenerazioni mostrate
]
DERIVED_KEYS = [d["key"] for d in DERIVED if "key" in d]  # le sole derivate scritte qui: quelle delle risorse sono dati
# **Il vocabolario chiuso dei bersagli `derivata` di un modificatore** (SCHEMA §3.8): le derivate Python, ciascuna con
# i parametri che la sua formula dichiara e il loro valore predefinito. Un modificatore indica la chiave e, se vuole
# cambiare un parametro invece del valore finale, il nome del parametro. Aggiungere una derivata o un parametro è una
# modifica di questo elenco, cioè del codice.
#
# **Il tetto (D69, D116).** Critico e blocco hanno un tetto, applicato come **ultimo passo** del calcolo: è il
# parametro `tetto` di quelle due derivate (predefinito 75), dichiarato qui sopra con la chiave `tetto`. Solo un
# modificatore che punta a quel parametro lo cambia (`imposta`, `somma`, `aumenta`, con le precedenze di D17).
# **Chi lo porta non conta (D116)**: un'abilità passiva concessa da qualunque fonte, uno status. Riservarlo ai talenti
# è un'indicazione di design del Master, non una regola del codice: l'editor avvisa. Le altre derivate non ne hanno.
PARAMETRO_TETTO = "tetto"
DERIVATE = {d["key"]: {"label": d["label"],
                       "parametri": {**(d.get("params") or {}),
                                     **({PARAMETRO_TETTO: d["tetto"]} if d.get("tetto") is not None else {})}}
            for d in DERIVED if "key" in d}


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
    **contributi** delle statistiche, D113 §5) dà la base; il bonus degli oggetti è un `somma` (D25); poi i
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
    bonus = num((c.get("item_bonus") or {}).get(d["key"]))
    mods = d["mods"](c) if "mods" in d else calcolo.per_derivata(_mods(c), d["key"])
    # il calcolo parte dalla formula non tagliata: il tetto è un passo solo, l'ultimo (D69)
    esito = calcolo.calcola(grezza, calcolo.implicito("Oggetti", bonus) + mods)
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
    """Funzione «massimo finale della risorsa con questo id» per la scheda `c`: formula più bonus degli oggetti.
    Una risorsa che la scheda non possiede vale 0; lo stesso un riferimento circolare (rifiutato già al salvataggio)."""
    owned = {r["id"]: r for r in c.get("risorse") or []}
    ib = c.get("item_bonus") or {}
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
        # la funzione unica: formula → bonus degli oggetti (`somma`) → modificatori sul massimo di questa risorsa
        fatte[rid] = clean(calcolo.calcola(formula_value(r["max"], c, mx, contributi),
                                           calcolo.implicito("Oggetti", ib.get(r["code"]))
                                           + calcolo.per_risorsa(_mods(c), rid))["valore"])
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


def regen_per_tick(c: dict, g: dict, res_max: Callable[[int], float] | None = None) -> float:
    """Quanto rende una regola di rigenerazione a ogni scatto: la sua formula più l'eventuale bonus degli oggetti
    sulla sua chiave (come oggi il bonus «Regen KI in combattimento»)."""
    v = formula_value(g["formula"], c, res_max or resource_max_fn(c))
    return v + (num((c.get("item_bonus") or {}).get(g["chiave"])) if g.get("chiave") else 0)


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
        gain, value = regen_step(values.get(r["code"], top), top, regen_gain(regen_per_tick(c, g, mx), g["ogni"], secondi))
        out[r["code"]] = {"gain": clean(gain), "value": clean(value), "label": r["codice"]}
    return out


def _resource_derived(c: dict) -> dict[str, list[dict]]:
    """Le derivate che vengono dalle risorse possedute, nella stessa forma delle voci di DERIVED, divise per posto."""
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
             risorsa_id: int | None = None) -> dict:
        # i modificatori di un massimo sono quelli della risorsa (per id); una rigenerazione non ne ha
        d = {"key": key, "label": label, "fmt": fmt, "src": f.get("fonte") or "Regole",
             "calc": lambda k, c2, f=f: formula_value(f, c2, mx, k),
             "mods": lambda c2, rid=risorsa_id: calcolo.per_risorsa(_mods(c2), rid),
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
                      g["formula"], f" {g['unita']}" if g.get("unita") else "")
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
    for d in DERIVED:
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
    for d in DERIVED:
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


def penalty_band(value: float) -> dict | None:
    if value >= 10:
        return None
    if value >= 7:
        return {"band": "7–9", "text": "Penalità lieve"}
    if value >= 4:
        return {"band": "4–6", "text": "Penalità marcata"}
    return {"band": "1–3", "text": "Penalità grave"}


def free_points_total(level: int) -> int:
    return (level - 1) * LEVEL["free_per_level"]


def free_points(level: int, stats: list[dict]) -> dict:
    total = free_points_total(level)
    used = int(sum(num(r.get("investiti")) for r in stats))
    # Dopo una morte il livello scende ma i punti investiti restano: il residuo non va sotto zero.
    return {"total": total, "used": used, "left": max(0, total - used)}


def next_talent_level(level: int) -> int:
    e = LEVEL["talent_every"]
    return (level // e + 1) * e


def death_penalty(level: int, exp_pct: float, hubris: bool) -> dict:
    if level <= 2:
        return {"level": level, "exp_pct": exp_pct, "protected": True, "lost": 0}
    lost = 3 if hubris else 1.5
    pos = max(1, level + exp_pct / 100 - lost)
    new_level = math.floor(pos)
    new_exp = js_round((pos - new_level) * 100)
    # il malus e il bonus della morte sono due status del catalogo (D50): li applica routers/combat.py
    return {"level": new_level, "exp_pct": new_exp, "lost": lost, "protected": False}


def power_rank(level: int) -> str:
    for r in reversed(POWER_RANKS):
        if level >= r["min"]:
            return r["name"]
    return POWER_RANKS[0]["name"]


def rarity_key(r: str | None) -> str:
    return re.sub(r"\s+", "", str(r or "").lower()).strip()


# ---------- Equipaggiamento stile MMORPG (porting di mockup/rules.js, regole decise il 20/11/2026) ----------
# Oggetto (elemento di Character.inventory, JSON):
#   {id, name, rarity, type, category, equip_type|null, slot|null, stats: {CODE: n}, bonus: {chiave: n},
#    req: {level?, CODE?}, durability: {cur, max}|null, weapon_base|null, weight, qty, desc|null, stats_text}
#   equip_type = tipo di equipaggiamento (decide gli slot ammessi, vedi EQUIP_TYPES);
#   slot = slot in cui è indossato (null = nella borsa). Un'arma a due mani sta in manoPrincipale e blocca
#   manoSecondaria. stats → colonna "Oggetti" delle statistiche; bonus → derivate.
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
MAIN_HAND, OFF_HAND = "manoPrincipale", "manoSecondaria"

# Tipo di equipaggiamento → slot ammessi (modellato su InventoryType di WoW). Doppia impugnatura libera per tutti:
# "unaMano" va in principale o secondaria (il danno della secondaria lo deciderà un talento).
EQUIP_TYPES = {
    "elmo": {"label": "Elmo", "slots": ["testa"]},
    "amuleto": {"label": "Amuleto", "slots": ["collo"]},
    "spallacci": {"label": "Spallacci", "slots": ["spalle"]},
    "mantello": {"label": "Mantello", "slots": ["mantello"]},
    "corazza": {"label": "Corazza / Veste", "slots": ["torso"]},
    "bracciali": {"label": "Bracciali", "slots": ["polsi"]},
    "guanti": {"label": "Guanti", "slots": ["mani"]},
    "cintura": {"label": "Cintura", "slots": ["cintura"]},
    "gambali": {"label": "Gambali", "slots": ["gambe"]},
    "stivali": {"label": "Stivali", "slots": ["piedi"]},
    "anello": {"label": "Anello", "slots": ["anello1", "anello2"]},
    "ninnolo": {"label": "Ninnolo", "slots": ["ninnolo1", "ninnolo2"]},
    "unaMano": {"label": "Una mano", "slots": [MAIN_HAND, OFF_HAND]},
    "manoPrincipale": {"label": "Mano principale", "slots": [MAIN_HAND]},
    "dueMani": {"label": "Due mani", "slots": [MAIN_HAND], "two_handed": True},
    "scudo": {"label": "Scudo", "slots": [OFF_HAND]},
    "tenuto": {"label": "Tenuto in mano secondaria", "slots": [OFF_HAND]},
}
# Bonus degli oggetti che entrano nella formula come "equipaggiamento" (Difesa equip × (1 + VIT/100), ecc.).
# Tutti gli altri bonus alle derivate (evasione, critico, velocità, …) si sommano DOPO la formula.
EQUIP_FORMULA_KEYS = ["difesa", "difesaMagica", "blocco"]

CATEGORIES = [
    {"key": "equipaggiamento", "label": "Equipaggiamento"},
    {"key": "consumabili", "label": "Consumabili"},
    {"key": "materiali", "label": "Materiali"},
    {"key": "altro", "label": "Altro"},
]
CATEGORY_KEYS = [c["key"] for c in CATEGORIES]
CONSUMABLE_TYPES = ["Cibo", "Pozione", "Consumabile", "Bevanda", "Pergamena"]
COMPUTED_ITEM_KEYS = {"unmet"}  # campi calcolati in uscita, mai salvati


class EquipError(ValueError):
    """Operazione di equipaggiamento non valida (→ 422 con messaggio)."""


def equip_type(item: dict | None) -> dict | None:
    return EQUIP_TYPES.get((item or {}).get("equip_type") or "")


def is_two_handed(item: dict | None) -> bool:
    return bool((equip_type(item) or {}).get("two_handed"))


def slot_accepts(slot: str, item: dict | None) -> bool:
    t = equip_type(item)
    return bool(t) and slot in t["slots"]


def item_category(item: dict) -> str:
    if item.get("category") in CATEGORY_KEYS:
        return item["category"]
    if equip_type(item):
        return "equipaggiamento"
    if item.get("type") in CONSUMABLE_TYPES:
        return "consumabili"
    if item.get("type") == "Materiale":
        return "materiali"
    return "altro"


def _num_dict(d: Any) -> dict:
    if not isinstance(d, dict):
        return {}
    return {str(k): clean(num(v)) for k, v in d.items() if num(v)}


def normalize_item(raw: dict) -> dict:
    """Oggetto con tutti i campi (compatibile con i vecchi oggetti dove `stats` era un testo)."""
    it = {k: v for k, v in dict(raw or {}).items() if k not in COMPUTED_ITEM_KEYS}
    if isinstance(it.get("stats"), str):  # formato precedente: stats = descrizione breve
        it.setdefault("stats_text", it["stats"])
        it["stats"] = {}
    et = it.get("equip_type") if it.get("equip_type") in EQUIP_TYPES else None
    dur = it.get("durability")
    out = {
        "id": str(it.get("id") or ""),
        "name": str(it.get("name") or "Oggetto"),
        "rarity": str(it.get("rarity") or "Comune"),
        "type": str(it.get("type") or ""),
        "equip_type": et,
        "slot": it.get("slot") if et and it.get("slot") in SLOT_KEYS else None,
        "stats": _num_dict(it.get("stats")),
        "bonus": _num_dict(it.get("bonus")),
        "req": _num_dict(it.get("req")),
        "durability": ({"cur": clean(num(dur.get("cur"))), "max": clean(num(dur.get("max")))}
                       if isinstance(dur, dict) and num(dur.get("max")) > 0 else None),
        "weapon_base": clean(num(it["weapon_base"])) if num(it.get("weapon_base")) else None,
        "weight": clean(num(it.get("weight"))),
        "qty": int(num(it["qty"])) if it.get("qty") is not None else 1,
        "desc": it.get("desc") or None,
        "stats_text": str(it.get("stats_text") or ""),
    }
    out["category"] = item_category({**out, "category": it.get("category")})
    return out


def normalize_inventory(inv: list | None) -> list[dict]:
    return [normalize_item(x) for x in (inv or []) if isinstance(x, dict)]


def new_item_id() -> str:
    return f"it-{uuid.uuid4().hex[:10]}"


# Liste della scheda i cui elementi hanno un id stabile (D35, passo 0b): il PATCH del Master li conserva.
LIST_FIELDS = ("inventory", "pets", "curses", "quests", "reputation")


def ensure_list_ids(field: str, items: list) -> bool:
    """Dà un id agli elementi che non ce l'hanno (o con id duplicato). True se ha cambiato qualcosa.
    L'inventario usa gli id «it-…» di sempre, le altre liste «el-…»."""
    seen: set[str] = set()
    changed = False
    for it in items or []:
        if not isinstance(it, dict):
            continue
        if not it.get("id") or it["id"] in seen:
            it["id"] = new_item_id() if field == "inventory" else f"el-{uuid.uuid4().hex[:10]}"
            changed = True
        seen.add(it["id"])
    return changed


def ensure_item_ids(inv: list[dict]) -> bool:
    """Assegna un id agli oggetti che non ce l'hanno (o con id duplicato). True se ha cambiato qualcosa."""
    seen: set[str] = set()
    changed = False
    for it in inv:
        if not it.get("id") or it["id"] in seen:
            it["id"] = new_item_id()
            changed = True
        seen.add(it["id"])
    return changed


def equipped_map(inv: list[dict]) -> dict[str, str]:
    """{slot: id oggetto}; un'arma a due mani compare sia in manoPrincipale sia in manoSecondaria."""
    m: dict[str, str] = {}
    for it in inv:
        if it.get("slot") and slot_accepts(it["slot"], it):
            m[it["slot"]] = it["id"]
            if is_two_handed(it):
                m[OFF_HAND] = it["id"]
    return m


def equipped_items(inv: list[dict]) -> list[dict]:
    return [it for it in inv if it.get("slot") and slot_accepts(it["slot"], it)]


def equipment_sums(inv: list[dict]) -> dict:
    stats: dict[str, float] = {}
    formula = {k: 0.0 for k in EQUIP_FORMULA_KEYS}
    bonus: dict[str, float] = {}
    for it in equipped_items(inv):
        for k, v in (it.get("stats") or {}).items():
            stats[k] = stats.get(k, 0) + num(v)
        for k, v in (it.get("bonus") or {}).items():
            if k in EQUIP_FORMULA_KEYS:
                formula[k] += num(v)
            else:
                bonus[k] = bonus.get(k, 0) + num(v)
    return {"stats": {k: clean(v) for k, v in stats.items()}, "equip": {k: clean(v) for k, v in formula.items()},
            "bonus": {k: clean(v) for k, v in bonus.items()}}


def apply_equipment(c: dict) -> dict:
    """Da chiamare sui dati salvati (non su un risultato di apply_equipment: i bonus si sommerebbero due volte).
    Nuovo dict con: colonna `oggetti` di ogni statistica (sempre ricalcolata, mai inserita a mano),
    `equip` = valori manuali del Master + Difesa/Difesa magica/Blocco degli oggetti (entrano nella formula),
    `item_bonus` = valori manuali + altri bonus degli oggetti (sommati dopo la formula)."""
    inv = normalize_inventory(c.get("inventory"))
    sums = equipment_sums(inv)
    stats = [{**row, "oggetti": sums["stats"].get(row.get("code"), 0)} for row in (c.get("stats") or [])]
    eq = equip(c)
    eq = {**eq, **{k: clean(num(eq.get(k)) + num(sums["equip"].get(k))) for k in EQUIP_FORMULA_KEYS}}
    ib = {k: num(v) for k, v in (c.get("item_bonus") or {}).items()}
    for k, v in sums["bonus"].items():
        ib[k] = ib.get(k, 0) + v
    return {**c, "inventory": inv, "stats": stats, "equip": eq, "item_bonus": {k: clean(v) for k, v in ib.items()}}


def requirement_label(key: str, value: Any) -> str:
    return f"Livello {_f(num(value))}" if key == "level" else f"{key} {_f(num(value))}"


def unmet_requirements(c: dict, item: dict, tot: dict | None = None) -> list[str]:
    """Requisiti non soddisfatti, es. ["Livello 80", "STR 200"]. `c` già passato da apply_equipment."""
    t = tot if tot is not None else totals(c.get("stats") or [])
    out = []
    for k, v in (item.get("req") or {}).items():
        have = num(c.get("level")) if k == "level" else num(t.get(k, 0))
        if have < num(v):
            out.append(requirement_label(k, v))
    return out


def _by_id(inv: list[dict], item_id: str) -> dict:
    it = next((x for x in inv if x.get("id") == item_id), None)
    if it is None:
        raise EquipError("Oggetto non trovato nell'inventario.")
    return it


def _occupant(inv: list[dict], slot: str) -> dict | None:
    item_id = equipped_map(inv).get(slot)
    return next((x for x in inv if x["id"] == item_id), None) if item_id else None


def _clear(inv: list[dict], slot: str, removed: list[dict]) -> None:
    it = _occupant(inv, slot)
    if it is not None:
        it["slot"] = None
        removed.append(it)


def _check_slot(slot: str | None) -> None:
    if slot is not None and slot not in SLOT_KEYS:
        raise EquipError(f"Slot inesistente: {slot}.")


def _wrong_slot(it: dict, slot: str) -> EquipError:
    t = equip_type(it) or {"label": "?", "slots": []}
    allowed = ", ".join(SLOT_LABELS[s] for s in t["slots"])
    return EquipError(f"{it['name']} ({t['label']}) non va nello slot {SLOT_LABELS[slot]}. Slot ammessi: {allowed}.")


def equip_item(c: dict, item_id: str, slot: str | None = None) -> dict:
    """Indossa un oggetto della borsa. Ritorna {inventory, slot, removed: [nomi tornati nella borsa]}.
    Solleva EquipError se l'oggetto non è equipaggiabile, lo slot non è ammesso o i requisiti mancano."""
    _check_slot(slot)
    ce = apply_equipment(c)
    inv = copy.deepcopy(ce["inventory"])
    it = _by_id(inv, item_id)
    t = equip_type(it)
    if t is None:
        raise EquipError(f"{it['name']}: oggetto non equipaggiabile.")
    if it["qty"] != 1:
        raise EquipError(f"{it['name']}: si può equipaggiare solo un oggetto singolo (quantità 1).")
    if slot is not None and slot not in t["slots"]:
        raise _wrong_slot(it, slot)
    if it["slot"]:
        if slot is None or slot == it["slot"]:
            return {"inventory": inv, "slot": it["slot"], "removed": [], "swapped": None}
        return move_item(c, it["slot"], slot)
    unmet = unmet_requirements(ce, it)
    if unmet:
        raise EquipError(f"Impossibile equipaggiare {it['name']}: requisiti non soddisfatti ({', '.join(unmet)}).")
    eqm = equipped_map(inv)
    removed: list[dict] = []
    if t.get("two_handed"):
        target = MAIN_HAND
        _clear(inv, MAIN_HAND, removed)
        _clear(inv, OFF_HAND, removed)
    else:
        target = slot or next((s for s in t["slots"] if s not in eqm), t["slots"][0])
        if target in (MAIN_HAND, OFF_HAND):
            main = _occupant(inv, MAIN_HAND)
            if main is not None and is_two_handed(main):
                _clear(inv, MAIN_HAND, removed)
        _clear(inv, target, removed)
    it["slot"] = target
    return {"inventory": inv, "slot": target, "removed": [x["name"] for x in removed if x is not it], "swapped": None}


def unequip_slot(c: dict, slot: str) -> dict:
    """Rimette nella borsa l'oggetto nello slot (la mano secondaria bloccata toglie l'arma a due mani)."""
    _check_slot(slot)
    inv = normalize_inventory(c.get("inventory"))
    it = _occupant(inv, slot)
    if it is None:
        raise EquipError(f"Lo slot {SLOT_LABELS[slot]} è vuoto.")
    it["slot"] = None
    return {"inventory": inv, "slot": slot, "removed": [it["name"]], "swapped": None}


def move_item(c: dict, from_slot: str, to_slot: str) -> dict:
    """Sposta un oggetto indossato in un altro slot compatibile; l'eventuale occupante fa il percorso inverso
    se può, altrimenti torna nella borsa."""
    _check_slot(from_slot)
    _check_slot(to_slot)
    inv = normalize_inventory(c.get("inventory"))
    it = _occupant(inv, from_slot)
    if it is None:
        raise EquipError(f"Lo slot {SLOT_LABELS[from_slot]} è vuoto.")
    if from_slot == to_slot:
        raise EquipError("Lo slot di partenza e quello di arrivo coincidono.")
    if is_two_handed(it):
        raise EquipError(f"{it['name']} è un'arma a due mani: occupa entrambe le mani e non si sposta.")
    if not slot_accepts(to_slot, it):
        raise _wrong_slot(it, to_slot)
    other = _occupant(inv, to_slot)
    removed: list[str] = []
    swapped = None
    if other is not None and not is_two_handed(other) and slot_accepts(from_slot, other):
        other["slot"] = from_slot
        swapped = other["name"]
    elif other is not None:
        other["slot"] = None
        removed.append(other["name"])
    it["slot"] = to_slot
    return {"inventory": inv, "slot": to_slot, "removed": removed, "swapped": swapped}


def validate_equipment(inv: list[dict]) -> str | None:
    """Coerenza degli slot di un inventario (per le modifiche manuali del Master). None se va bene."""
    used: dict[str, str] = {}
    for it in inv:
        s = it.get("slot")
        if not s:
            continue
        t = equip_type(it)
        if t is None:
            return f"{it['name']}: oggetto non equipaggiabile ma con slot {s}."
        if s not in t["slots"]:
            return f"{it['name']} ({t['label']}) non può stare nello slot {SLOT_LABELS.get(s, s)}."
        if it["qty"] != 1:
            return f"{it['name']}: si può equipaggiare solo un oggetto singolo (quantità 1)."
        for k in ([s, OFF_HAND] if t.get("two_handed") else [s]):
            if k in used:
                return f"Slot {SLOT_LABELS[k]} occupato due volte ({used[k]} e {it['name']})."
            used[k] = it["name"]
    return None


def final_values(c: dict) -> dict:
    """{stats: totali, derived: valori finali} di un PG già passato da apply_equipment."""
    return {"stats": totals(c.get("stats") or []), "derived": {d["key"]: d["value"] for d in derived(c)}}


def _diff(before: dict, after: dict) -> dict:
    out = {}
    for k in dict.fromkeys([*before, *after]):
        dv = num(after.get(k)) - num(before.get(k))
        if abs(dv) > 1e-9:
            out[k] = clean(dv)
    return out


def item_previews(c: dict) -> dict[str, dict]:
    """Per ogni oggetto equipaggiabile nella borsa: esito dell'equipaggiamento e differenze su statistiche e
    derivate (il "Confronto" del tooltip). {id: {ok, error, unmet, slot, replaces, stats, derived}}"""
    ce = apply_equipment(c)
    before = final_values(ce)
    out: dict[str, dict] = {}
    for it in ce["inventory"]:
        if it["slot"] or not equip_type(it):
            continue
        try:
            res = equip_item(c, it["id"])
        except EquipError as e:
            out[it["id"]] = {"ok": False, "error": str(e), "unmet": unmet_requirements(ce, it),
                             "slot": None, "replaces": [], "stats": {}, "derived": {}}
            continue
        # Si riparte da `c` (valori manuali), non da `ce`, per non contare due volte i bonus degli oggetti
        after = final_values(apply_equipment({**c, "inventory": res["inventory"]}))
        out[it["id"]] = {"ok": True, "error": None, "unmet": [], "slot": res["slot"], "replaces": res["removed"],
                         "stats": _diff(before["stats"], after["stats"]),
                         "derived": _diff(before["derived"], after["derived"])}
    return out


def starting_equipment(c: dict) -> list[dict]:
    """Equipaggiamento iniziale: indossa ciò che ha i requisiti soddisfatti, il resto resta in borsa."""
    inv = normalize_inventory(c.get("inventory"))
    for item_id in [it["id"] for it in inv]:
        it = _by_id(inv, item_id)
        t = equip_type(it)
        if t is None or it["slot"]:
            continue
        eqm = equipped_map(inv)
        free = next((s for s in t["slots"] if s not in eqm), None)
        if free is None or (t.get("two_handed") and OFF_HAND in eqm):
            continue
        try:
            inv = equip_item({**c, "inventory": inv}, item_id, free)["inventory"]
        except EquipError:
            continue
    return inv


def rules_config() -> dict:
    return {
        "creation": dict(CREATION),
        "level": dict(LEVEL),
        "sources": [dict(s) for s in SOURCES],
        "grades": list(GRADES),
        "rarities": [{"name": r["name"], "key": rarity_key(r["name"]), "chiave": r["key"], "grade": r["grade"],
                      "weapon_base": list(r["weapon_base"]), "creature_mult": r["creature_mult"]} for r in RARITY_SCALE],
        "rarita": rarita_vocabolario(),
        "kingdoms": [dict(k) for k in KINGDOMS],
        "positions": list(POSITIONS),
        "power_ranks": [dict(p) for p in POWER_RANKS],
        "slots": [dict(s) for s in SLOTS],
        "equip_types": [{"key": k, "label": v["label"], "slots": list(v["slots"]),
                         "two_handed": bool(v.get("two_handed"))} for k, v in EQUIP_TYPES.items()],
        "equip_formula_keys": list(EQUIP_FORMULA_KEYS),
        "item_categories": [dict(x) for x in CATEGORIES],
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


WEAPON_GRADE_ROWS = [{"what": "Precisione", "unit": "%", "vals": linear_grades(2)},
                     {"what": "Danno", "unit": "%", "vals": linear_grades(1)}]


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
TALENT_LEVELS = [5, 10, 15, 20]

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
             "iniziale": CREATION["base"] if k in BASE_STATS else 0, "creazione": 0, "investiti": 0, "levelup": 0,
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
RACES_KNOWN = ["Umano", "Umana", "Elfo", "Nano", "Dragonborn", "Drow", "Svirfneblin", "Duergar", "Halfling", "Elementale minore"]

# Creature (Combat, "Creature" e "Taglia"): Danno = (10 + L×6) × rarità; Vita = (40 + L×20) × rarità × taglia
SIZES = [{"v": "Fragile", "m": 0.5}, {"v": "Normale", "m": 1}, {"v": "Robusta", "m": 1.5}]
ENVIRONMENTS = ["Foresta", "Montagna", "Grotta o dungeon", "Città", "Deserto", "Ghiacci", "Mare o costa", "Palude",
                "Sottosuolo", "Rovine", "Piano oscuro"]


def rarity_info(name: str | None) -> dict:
    """I dati di regole di una rarità, riconosciuta con `rarita_chiave` (chiave o nome); «Comune» se non lo è."""
    k = rarita_chiave(name)
    return next((r for r in RARITY_SCALE if r["key"] == k), RARITY_SCALE[0])


def size_mult(size: str | None) -> float:
    return next((s["m"] for s in SIZES if s["v"] == size), 1)


def creature(level: Any, rarity: str | None, size: str | None = "Normale") -> dict:
    r = rarity_info(rarity)
    m = size_mult(size)
    lv = max(0, int(num(level)))
    return {"dmg": clean((10 + lv * 6) * r["creature_mult"]), "hp": clean((40 + lv * 20) * r["creature_mult"] * m),
            "dmg_formula": f"(10 + {lv}×6) × {r['creature_mult']}",
            "hp_formula": f"(40 + {lv}×20) × {r['creature_mult']} × {fmt_it(m)}"}


def fmt_it(x: float) -> str:
    """Numero all'italiana con al massimo 2 decimali (1,5)."""
    v = clean(round(num(x), 2))
    return str(v).replace(".", ",")


# Esperienza (Progressione, Sezione 2): pari livello 2%, ±1 punto per livello di differenza, 0–10%;
# dal livello 10 metà, dal 50 un quarto. Deciso: la rarità della creatura moltiplica l'EXP per grado³.
def exp_gain(pg_level: Any, c_level: Any) -> dict:
    base = max(0.0, min(10.0, 2 + (num(c_level) - num(pg_level))))
    pl = num(pg_level)
    factor = 0.25 if pl >= 50 else 0.5 if pl >= 10 else 1
    return {"base": clean(base), "factor": factor, "pct": clean(base * factor)}


def exp_for(pg_level: Any, creatures: list[dict]) -> dict:
    """EXP (in % del livello) che un PG di quel livello prende da un incontro intero."""
    tot = 0.0
    parts = []
    for c in creatures:
        n = max(0, int(num(c.get("count"))))
        if not n:
            continue
        g = exp_gain(pg_level, c.get("level"))
        rm = rarity_info(c.get("rarity"))["creature_mult"]
        tot += g["pct"] * rm * n
        parts.append(f"{n}× {str(c.get('name') or 'creatura').strip()}: {fmt_it(g['base'])}%"
                     + (f" × {fmt_it(g['factor'])}" if g["factor"] < 1 else "")
                     + (f" × {rm} ({rarity_info(c.get('rarity'))['name']})" if rm > 1 else ""))
    return {"pct": clean(round(tot, 6)), "parts": parts}


def gain_exp(level: int, exp_pct: Any, pct: Any) -> dict:
    """Aggiunge EXP (in %): ogni 100% è un livello. {level, exp_pct, ups}"""
    exp = num(exp_pct) + num(pct)
    ups = int(exp // 100) if exp >= 100 else 0
    exp -= ups * 100
    return {"level": level + ups, "exp_pct": clean(round(exp, 2)), "ups": ups}


EXP_MODES = ["intera", "divisa"]


def exp_share(full_by_pc: dict, mode: str) -> dict:
    """«Intera»: ogni PG prende la sua EXP; «divisa»: la sua EXP diviso il numero di PG che partecipano."""
    n = max(1, len(full_by_pc))
    return {k: clean(round(v / n if mode == "divisa" else v, 6)) for k, v in full_by_pc.items()}


# Difficoltà (deciso: la decide il Master; il wizard mostra una stima di riferimento, proposta):
# (ΣVita creature × ΣDanno creature) / (ΣVita gruppo × ΣDanno gruppo)
DIFFICULTY_BANDS = [(0.1, "Banale", "muted"), (0.3, "Facile", "good"), (0.7, "Equilibrato", "violet"),
                    (1.5, "Difficile", "warn"), (4, "Mortale", "bad"), (math.inf, "Impossibile", "bad")]
DIFFICULTY_LABELS = [b[1] for b in DIFFICULTY_BANDS]
# Proposta: rarità tipica dell'arma per livello (stima del danno dei PG senza arma registrata)
LEVEL_RARITY = [(24, "Comune"), (59, "Non Comune"), (119, "Raro"), (199, "Epico"), (299, "Unico"),
                (399, "Leggendario"), (499, "Mitico"), (math.inf, "Divino")]


def difficulty_tone(label: str) -> str:
    return next((b[2] for b in DIFFICULTY_BANDS if b[1] == label), "muted")


def rarity_for_level(level: Any) -> str:
    return next(r for mx, r in LEVEL_RARITY if num(level) <= mx)


def weapon_base_mid(rarity: str) -> float:
    a, b = rarity_info(rarity)["weapon_base"]
    return a if b is None else (a + b) / 2


def weapon_base_range(rarity: str) -> str:
    a, b = rarity_info(rarity)["weapon_base"]
    return f"{fmt_n(a)}+" if b is None else f"{fmt_n(a)}–{fmt_n(b)}"


def pg_power(ri: dict, level: int) -> dict:
    """Danno per turno di un PG (proposta) = Base arma × max(molt. fisico, molt. magico) × attacchi per turno.
    `ri` = dati del PG con l'equipaggiamento già applicato (serialize.rules_input)."""
    d = {x["key"]: x["value"] for x in derived(ri)}
    weapon = next((it for it in equipped_items(ri.get("inventory") or []) if num(it.get("weapon_base")) > 0), None)
    base = num(weapon["weapon_base"]) if weapon else weapon_base_mid(rarity_for_level(level))
    molt = max(num(d.get("moltFis")), num(d.get("moltMag")))
    att = num(d.get("attacchi")) or 1
    return {"hp": num(d.get("hp")), "dmg": base * molt * att, "base": base, "molt": molt, "att": att,
            "weapon": weapon["name"] if weapon else f"stima {rarity_for_level(level)}"}


def difficulty(creatures: list[dict], powers: list[dict]) -> dict:
    c_hp = c_dmg = p_hp = p_dmg = 0.0
    for c in creatures:
        n = max(0, int(num(c.get("count"))))
        k = creature(c.get("level"), c.get("rarity"), c.get("size"))
        c_hp += k["hp"] * n
        c_dmg += k["dmg"] * n
    for p in powers:
        p_hp += p["hp"]
        p_dmg += p["dmg"]
    ratio = (c_hp * c_dmg) / (p_hp * p_dmg) if p_hp * p_dmg > 0 else math.inf
    band = next(b for b in DIFFICULTY_BANDS if ratio < b[0]) if ratio != math.inf else DIFFICULTY_BANDS[-1]
    return {"c_hp": clean(c_hp), "c_dmg": clean(c_dmg), "p_hp": clean(p_hp), "p_dmg": clean(round(p_dmg, 4)),
            "ratio": None if ratio == math.inf else clean(round(ratio, 4)), "label": band[1], "tone": band[2]}


def top_rarity(creatures: list[dict]) -> str:
    best = RARITY_SCALE[0]
    for c in creatures:
        if rarity_info(c.get("rarity"))["grade"] > best["grade"]:
            best = rarity_info(c.get("rarity"))
    return best["name"]


# Bottino (deciso: lo decide il Master). Il wizard genera al momento un profilo di drop generico:
# un tiro d100 per creatura (max 6). Proposta: i quattro tipi di profilo e le loro soglie.
DROP_KINDS = [
    {"name": "Avaro", "text": "Poco o niente: bestie senza tesoro.", "up": 2, "same": 15, "down": 35},
    {"name": "Normale", "text": "Bottino da strada: qualcosa di utile, raramente di valore.", "up": 5, "same": 25, "down": 40},
    {"name": "Generoso", "text": "Creature che custodiscono o accumulano.", "up": 10, "same": 35, "down": 35},
    {"name": "Tesoro", "text": "Un covo, un forziere, un boss: il bottino è il punto.", "up": 20, "same": 45, "down": 25},
]
DROP_CATEGORIES = ["Arma", "Armatura", "Accessorio", "Consumabile", "Materiale raro", "Pergamena o libro"]
DROP_MAX_ROLLS = 6


def rarity_step(name: str, d: int) -> str:
    i = max(0, rarita_grado(name) - 1)
    return RARITIES[max(0, min(len(RARITIES) - 1, i + d))]


def make_drop_profile(creatures: list[dict], rng, kind: str | None = None) -> dict:
    """Profilo di drop generato al momento: tabella d100 con soglie del tipo di profilo, rarità a partire dalla
    creatura più rara; monete = Corone numero × grado²/4 (±50%) più 0–19 Scellini; materiali per creatura."""
    top = top_rarity(creatures)
    k = next((x for x in DROP_KINDS if x["name"] == kind), None) or rng.choice(DROP_KINDS)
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
    coins = sum(int(num(x.get("count"))) * rarity_info(x.get("rarity"))["grade"] ** 2 / 4 * rng.uniform(0.5, 1.5)
                for x in creatures)
    mats = [{"name": f"Materiali di {str(x.get('name') or 'creatura').strip().lower()}",
             "qty": max(1, js_round(int(num(x.get("count"))) * rng.uniform(0.5, 2))), "rarity": rarity_info(x.get("rarity"))["name"]}
            for x in creatures]
    rolls = min(DROP_MAX_ROLLS, sum(int(num(x.get("count"))) for x in creatures))
    return {"kind": k["name"], "text": k["text"], "top": top, "rows": rows, "rolls": rolls,
            "corone": js_round(coins), "scellini": rng.randrange(20), "mats": mats}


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
METAMAGIC = [
    {"key": "extend", "name": "Estesa", "en": "Extend", "lv": 1, "text": "Durata doppia"},
    {"key": "empower", "name": "Potenziata", "en": "Empower", "lv": 2, "text": "+50% agli effetti numerici"},
    {"key": "maximize", "name": "Massimizzata", "en": "Maximize", "lv": 3, "text": "Danno o cura al massimo"},
    {"key": "silent", "name": "Silenziosa", "en": "Silent", "lv": 1, "text": "Senza componenti verbali"},
    {"key": "still", "name": "Immobile", "en": "Still", "lv": 1, "text": "Senza componenti gestuali"},
    {"key": "subtle", "name": "Sottile", "en": "Subtle", "lv": 2, "text": "Difficile da individuare"},
    {"key": "penetrating", "name": "Penetrante", "en": "Penetrating", "lv": 2, "text": "Ignora le resistenze"},
    {"key": "persistent", "name": "Persistente", "en": "Persistent", "lv": 4, "text": "Continua senza concentrazione"},
]
SPHERE_META_LV = 2  # deciso: metamagie di sfera +2 livelli
MAGIC_ZONES = [
    {"key": "", "name": "Nessuna zona particolare"},
    {"key": "vulcano", "name": "Vulcano / deserto", "plus": "Ignis", "minus": "Aqua"},
    {"key": "oceano", "name": "Oceano / lago", "plus": "Aqua", "minus": "Ignis"},
    {"key": "montagna", "name": "Montagna / caverna", "plus": "Terra", "minus": "Ventus"},
    {"key": "alture", "name": "Alture ventose", "plus": "Ventus", "minus": "Terra"},
    {"key": "biblioteca", "name": "Biblioteca / accademia", "plus": "Mens"},
    {"key": "cimitero", "name": "Cimitero / campo di battaglia", "plus": "Anima"},
    {"key": "forgia", "name": "Forgia / laboratorio", "plus": "Vis"},
    {"key": "foresta", "name": "Giardino / foresta", "plus": "Vita"},
    {"key": "portale", "name": "Portale / velo sottile", "plus": "Spatium"},
    {"key": "anomalia", "name": "Anomalia temporale", "plus": "Tempus"},
]
LEY_LINES = [{"v": 0, "name": "Nessuna linea di potere", "surge": 0}, {"v": 1, "name": "Linea minore (+1)", "surge": 0},
             {"v": 2, "name": "Linea maggiore (+2)", "surge": 10}, {"v": 3, "name": "Incrocio di linee (+3)", "surge": 25}]
BACKLASH_BANDS = [
    {"max": 8, "name": "Minore", "tone": "good", "text": "Mal di testa o nausea, piccole fughe dell'elemento (scintille, brina). Dura 1–10 minuti."},
    {"max": 15, "name": "Moderato", "tone": "warn", "text": "L'incantesimo rimbalza sul mago o produce un effetto casuale; drenaggio temporaneo. Dura 1–24 ore."},
    {"max": 20, "name": "Maggiore", "tone": "warn", "text": "Ferita seria al mago, danni magici all'ambiente, piccola alterazione permanente. Dura 1–7 giorni."},
    {"max": 25, "name": "Grave", "tone": "bad", "text": "Ferita mortale, area vasta colpita, cicatrice magica permanente."},
    {"max": math.inf, "name": "Catastrofico", "tone": "bad", "text": "Morte, pietrificazione o follia; squarcio nella realtà, zona di pericolo magico."},
]
SPELL_MAX_LEVEL = 10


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
    """Sintonia della zona: +2 per la sfera favorita, −2 per quella sfavorita; con più sfere si somma, limite ±2."""
    z = next((x for x in MAGIC_ZONES if x["key"] == zone), None)
    if not z or not z["key"]:
        return {"mod": 0, "parts": []}
    s = 0
    parts = []
    for k in keys:
        if k == z.get("plus"):
            s += 2
            parts.append(f"{k} +2")
        if k == z.get("minus"):
            s -= 2
            parts.append(f"{k} −2")
    return {"mod": max(-2, min(2, s)), "parts": parts}


def spell_levels(spheres: list[dict], level: Any, meta: list[str], zone: str = "", ley: Any = 0) -> dict:
    """Livello di lancio = base + metamagia (+2 per quelle di sfera) + 1 per ogni sfera in uso traverso;
    efficacia = base + linea di potere + sintonia (minimo 1)."""
    keys = [x.get("s") for x in spheres]
    base = int(level) if isinstance(level, (int, float)) and float(level).is_integer() else 0
    meta_std = sum(m["lv"] for m in METAMAGIC if m["key"] in meta)
    meta_sph = sum(1 for k in keys if f"sph:{k}" in meta) * SPHERE_META_LV
    trav = sum(1 for x in spheres if x.get("trav"))
    z = zone_mod(keys, zone)
    ley_v = int(num(ley))
    return {"base": base, "meta_std": meta_std, "meta_sph": meta_sph, "meta": meta_std + meta_sph, "trav": trav,
            "cast": base + meta_std + meta_sph + trav, "zone": z["mod"], "zone_parts": z["parts"], "ley": ley_v,
            "eff": max(1, base + ley_v + z["mod"])}


def spell_cost(cast: int, combo: bool = False) -> int:
    """Mana = 10 × L × (L+1) (livello 1 = 20, il Dardo Magico); combinazione ×1,5."""
    return js_round(10 * cast * (cast + 1) * (1.5 if combo else 1))


def cast_turns(cast: int, combo: bool = False) -> int:
    """Tempo di lancio ⌈L/3⌉ turni (minimo 1); combinazione +50%."""
    return math.ceil(max(1, math.ceil(cast / 3)) * (1.5 if combo else 1))


def spell_cd(cast: int) -> int:
    """Ricarica ⌈L/2⌉ turni, minimo 1."""
    return max(1, math.ceil(cast / 2))


def sphere_reqs(spheres: list[dict], cast: int, gradi: dict | None) -> list[dict]:
    """Il grado del personaggio in ogni sfera dell'incantesimo, a confronto con il livello di lancio. **È solo
    un'informazione** (D10, D30, SCHEMA §7): non esiste più «sfera mancante», né per un incantesimo semplice né per
    uno combinato, e nulla viene bloccato. L'overcast vero si calcola al lancio, sul nodo che il giocatore sceglie
    (app/uso.py); qui `status` dice come andrebbe oggi lanciando con la radice: `ok` oppure `overcast`.
    `gradi` = {codice della sfera: {grado, complessivo, pct}}: il grado della conoscenza della sfera che il
    personaggio ha nel catalogo (`uso.gradi_sfere`, cercata per id della sfera, mai per nome); una sfera che non c'è
    non è stata studiata (`studiata` falso, grado 0)."""
    rec = max(1, min(SPELL_MAX_LEVEL, cast))
    out = []
    for x in spheres:
        g = (gradi or {}).get(x.get("s"))
        has = int(num(g.get("grado"))) if g else 0
        out.append({"s": x.get("s"), "rec": rec, "has": has, "complessivo": int(num(g.get("complessivo"))) if g else 0,
                    "pct": g.get("pct") if g else None, "studiata": g is not None,
                    "status": "overcast" if has < rec else "ok"})
    return out


def backlash_band(score: float) -> dict:
    return next(b for b in BACKLASH_BANDS if score <= b["max"])


def backlash(spheres: list[dict], cast: int, risk: dict, anti: bool, overcast: bool, sfere: list[dict] | None) -> dict:
    """Gravità = livello di lancio × 2 + fattori (al posto del d20, deciso). `sfere` = definizioni del catalogo."""
    f = [{"label": f"Livello di lancio {cast} × 2", "v": cast * 2}]
    if risk.get("fatigue"):
        f.append({"label": "Fatica (molti incantesimi oggi)", "v": 1})
    if risk.get("emotion"):
        f.append({"label": "Stato emotivo (stress, rabbia, paura)", "v": 1})
    if risk.get("interrupt"):
        f.append({"label": "Lancio interrotto", "v": 3})
    if overcast:
        f.append({"label": "Overcast (oltre le proprie capacità)", "v": 2})
    if anti:
        f.append({"label": "Zona antimagia", "v": 2})
    prot = max(0, min(5, int(num(risk.get("protections")))))
    if prot:
        f.append({"label": f"Protezioni prese ({prot})", "v": -prot})
    pure = [s["key"] for s in sfere or [] if "sfera_pura" in s["flags"]]  # dal flag, mai dal nome
    if any(x.get("s") in pure for x in spheres):
        f.append({"label": f"Sfera pura ({'/'.join(pure)})", "v": 2})
    wp = worst_pair(compat_pairs([x.get("s") for x in spheres], sfere))
    if wp and wp["level"] == "D":
        f.append({"label": f"Coppia pericolosa {wp['a']} + {wp['b']}", "v": 2})
    elif wp and wp["level"] == "W":
        f.append({"label": f"Coppia debole {wp['a']} + {wp['b']}", "v": 1})
    score = max(0, sum(x["v"] for x in f))
    b = backlash_band(score)
    return {"score": score, "band": b["name"], "tone": b["tone"], "text": b["text"], "factors": f, "overcast": overcast}


def spell_meta_names(meta: list[str], sfere: list[dict] | None) -> list[str]:
    out = []
    for k in meta:
        if k.startswith("sph:"):
            s = k[4:]
            m = (sphere_of(sfere, s) or {}).get("meta")
            if m:
                out.append(f"{m['name']} ({s})")
        else:
            m = next((x for x in METAMAGIC if x["key"] == k), None)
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
FAVOR_SCALE = [{"v": -3, "name": "Maledizione divina"}, {"v": -2, "name": "Rinnegato"}, {"v": -1, "name": "In disgrazia"},
               {"v": 0, "name": "Neutrale"}, {"v": 1, "name": "Notato"}, {"v": 2, "name": "Favorito"},
               {"v": 3, "name": "Prescelto"}, {"v": 4, "name": "Benedizione divina"}]
MIRACLE_AGAINST = [
    {"key": "indebolito", "name": "Il prodigio si indebolisce", "text": "Effetto dimezzato; il Mana è speso per intero.", "from_text": True},
    {"key": "cessa", "name": "Il prodigio non avviene", "text": "Nessun effetto; il Mana è speso.", "from_text": True},
    {"key": "favore1", "name": "Perdita di favore (−1 grado)", "text": "Il prodigio riesce, ma il dio se ne ricorda."},
    {"key": "favore2", "name": "Perdita di favore (−2 gradi)", "text": "Il prodigio fallisce e il chierico porta un segno del disfavore."},
    {"key": "maledizione", "name": "Maledizione divina", "text": "Il favore crolla a Maledizione divina; il dio può mandare un castigo."},
]


def miracle_cost(level: int) -> int:
    """Mana = 12,5 × L × (L+1) (livello 1 = 25, la Cura Minore)."""
    return js_round(12.5 * level * (level + 1))


def char_fede(stats: list[dict]) -> float:
    """Fede di un personaggio: la statistica emergente con il flag `fede` (si sblocca quando crede in un dio); 0 se non
    c'è. Si riconosce dal flag del catalogo, mai dal nome o dal codice (D16)."""
    row = emergent(stats, flag="fede")
    return stat_total(row) if row else 0


POTENZA_C = 1.0  # D67: quanto il grado moltiplica la potenza quando il miracolo non lo indica (ciò che l'editor propone)


def fattore_grado(c: Any, grado: Any) -> float:
    """Quanto il grado di un miracolo ne moltiplica la potenza (D67): `1 + c × (grado − 1)`. Grado I → 1, qualunque
    sia `c`; con `c = 0` il grado non conta; `c` vuoto vale `POTENZA_C`."""
    return 1.0 + (POTENZA_C if c is None else max(0.0, num(c))) * max(0.0, num(grado) - 1)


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
        "weapon_grade_rows": copy.deepcopy(WEAPON_GRADE_ROWS),
        "class_types": copy.deepcopy(CLASS_TYPES), "talent_levels": list(TALENT_LEVELS),
        "race_templates": copy.deepcopy(RACE_TEMPLATES), "race_origins_extra": list(RACE_ORIGINS_EXTRA),
        "relations": list(RELATIONS), "races_known": list(RACES_KNOWN),
        "title_acq": dict(TITLE_ACQ), "title_examples": dict(TITLE_EX), "title_effects": list(TITLE_EFFECTS),
        "trust": list(TRUST_LEVELS), "sizes": copy.deepcopy(SIZES), "environments": list(ENVIRONMENTS),
        "difficulty": [{"max": None if b[0] == math.inf else b[0], "label": b[1], "tone": b[2]} for b in DIFFICULTY_BANDS],
        "drop_kinds": copy.deepcopy(DROP_KINDS), "exp_modes": list(EXP_MODES),
        "spheres": copy.deepcopy(magia["spheres"]), "spell_roles": list(SPELL_ROLES),
        "spell_origins": copy.deepcopy(SPELL_ORIGINS), "compat_notes": dict(magia["compat_notes"]),
        "metamagic": copy.deepcopy(METAMAGIC), "sphere_meta": copy.deepcopy(magia["sphere_meta"]), "sphere_meta_lv": SPHERE_META_LV,
        "zones": copy.deepcopy(MAGIC_ZONES), "ley_lines": copy.deepcopy(LEY_LINES),
        "backlash_bands": [{**b, "max": None if b["max"] == math.inf else b["max"]} for b in BACKLASH_BANDS],
        "gods": copy.deepcopy(gods), "natures": copy.deepcopy(MIRACLE_NATURES), "favor": copy.deepcopy(FAVOR_SCALE),
        "against": copy.deepcopy(MIRACLE_AGAINST), "spell_max_level": SPELL_MAX_LEVEL,
    }


# ---------- Modifica della scheda da parte del Master ----------

# Colonne di origine che il Master scrive a mano: non «Oggetti» (dagli oggetti equipaggiati) né «Titoli» (dai titoli
# posseduti), che sono calcolate.
EDITABLE_SOURCES = [k for k in SOURCE_KEYS if k not in COMPUTED_SOURCES]
GRADE_MAX = len(GRADES)


def _grade_errors(where: str, lvl: Any, pct: Any) -> list[str]:
    out = []
    if not (1 <= int(num(lvl)) <= GRADE_MAX) or num(lvl) != int(num(lvl)):
        out.append(f"{where}: il Grado va da 1 a {GRADE_MAX} (ora {lvl}).")
    if pct != "MAX" and not (0 <= num(pct) <= 100):
        out.append(f"{where}: la % va da 0 a 100 oppure MAX (ora {pct}).")
    return out


def _rarity_errors(where: str, rarity: Any, required: bool = True) -> list[str]:
    if not rarity and not required:
        return []
    if rarita_chiave(rarity) is None:
        return [f"{where}: rarità «{rarity or '—'}» fuori scala ({', '.join(RARITIES)})."]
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
    known = set(codes)
    for it in sheet.get("inventory") or []:
        w = f"Oggetto «{it.get('name')}»"
        errs += _rarity_errors(w, it.get("rarity"))
        if isinstance(it.get("stats"), dict):
            unknown = sorted(k for k in it["stats"] if k not in known)
            if unknown:
                errs.append(f"{w}: bonus a statistiche inesistenti ({', '.join(unknown)}).")
    for p in sheet.get("pets") or []:
        for sk in p.get("skills") or []:
            errs += _grade_errors(f"Pet «{p.get('name')}», skill «{sk.get('name')}»", sk.get("lvl"), sk.get("pct"))
    for q in sheet.get("quests") or []:
        errs += _rarity_errors(f"Quest «{q.get('name')}»", q.get("rarity"), required=False)
    for r in sheet.get("reputation") or []:
        rng, val = num(r.get("range")), num(r.get("value"))
        if rng > 0 and abs(val) > rng:
            errs.append(f"Reputazione «{r.get('target')}»: il valore deve stare tra −{fmt_n(rng)} e +{fmt_n(rng)}.")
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
    for quanto, uno, tanti in ((365 * 86400, "anno", "anni"), (30 * 86400, "mese", "mesi"), (86400, "giorno", "giorni"),
                               (3600, "ora", "ore"), (60, "minuto", "minuti")):
        if s >= quanto:
            n = int(math.ceil(s / quanto))
            return f"{fmt_n(n)} {uno if n == 1 else tanti}"
    n = int(math.ceil(s / TURNO_SECONDI))
    return f"{fmt_n(n)} {'turno' if n == 1 else 'turni'}"


def durata_testo(secondi: float) -> str:
    """Una durata come la dice il tavolo: «1 ora», «30 minuti», «18 secondi», «2 giorni». Solo per i testi."""
    s = int(num(secondi))
    for quanto, uno, tanti in ((86400, "giorno", "giorni"), (3600, "ora", "ore"), (60, "minuto", "minuti")):
        if s >= quanto and s % quanto == 0:
            return f"{fmt_n(s // quanto)} {uno if s == quanto else tanti}"
    return f"{fmt_n(s)} {'secondo' if s == 1 else 'secondi'}"


def fmt_delta(x: float) -> str:
    """Una variazione con il segno, arrotondata all'intero come ogni numero mostrato: «+17», «−3». Una variazione
    che c'è ma non arriva a 1 si scrive «+<1» (o «−<1»), per non mostrare «+0» a chi ha recuperato qualcosa."""
    x = num(x)
    segno = "−" if x < 0 else "+"
    return segno + ("<1" if 0 < abs(x) < 0.5 else fmt_n(abs(x)))


def passa_ricariche(combat: dict, secondi: float) -> list[str]:
    """Fa passare `secondi` per le ricariche a turni della plancia (D39): ognuna perde il tempo trascorso e a zero
    l'abilità è di nuovo pronta. È l'unica funzione che le fa scalare: la usa `avanza_tempo`, quindi sia la fine turno
    (6 secondi: un turno in meno, come sempre) sia il tempo che il Master fa passare fuori dagli scontri.
    Il tempo rimasto si conta in secondi (`secondi`, accanto a `turns` che è ciò che si mostra, per eccesso), così il
    risultato non dipende da come il tempo viene diviso. Ritorna i nomi delle abilità tornate pronte."""
    restano, pronte = [], []
    for cd in combat.get("cooldowns") or []:
        resta = num(cd.get("secondi")) if cd.get("secondi") is not None else num(cd.get("turns")) * TURNO_SECONDI
        resta -= num(secondi)
        if resta <= 0:
            pronte.append(cd.get("name", ""))
            continue
        nuovo = {**cd, "turns": int(math.ceil(resta / TURNO_SECONDI))}
        if resta == nuovo["turns"] * TURNO_SECONDI:
            nuovo.pop("secondi", None)  # turni interi: resta la forma di sempre
        else:
            nuovo["secondi"] = clean(resta)
        restano.append(nuovo)
    combat["cooldowns"] = restano
    return pronte


def add_log(combat: dict, text: str, limit: int = 20) -> None:
    """Aggiunge una riga al registro del combattimento. `log_at` è parallelo a `log` (ora ISO UTC di ogni riga, "" per
    le righe di prima che non l'avevano): si riallinea dalla fine, così resta corretto anche dopo che `log` è stato
    svuotato (nuovo scontro, morte) senza toccare `log_at`."""
    log = list(combat.get("log") or [])
    at = [str(x) for x in (combat.get("log_at") or [])]
    at = at[-len(log):] if log else []
    at = [""] * (len(log) - len(at)) + at
    log.append(f"T{combat.get('turn', 1)} · {text}")
    at.append(datetime.now(timezone.utc).isoformat(timespec="seconds"))
    combat["log"] = log[-limit:]
    combat["log_at"] = at[-limit:]


def apply_damage(resources: dict, combat: dict, amount: float) -> None:
    """Danno dato a mano dalla plancia, già tolto ciò che gli scudi hanno assorbito: gli scudi sono status addosso al
    personaggio (D52) e li consuma chi chiama (`status_istanze.assorbi`)."""
    rest = amount
    if rest > 0:
        resources["hp"] = clean(max(0, num(resources["hp"]) - rest))
        add_log(combat, f"Subiti {fmt_n(rest)} danni. HP {fmt_res(resources['hp'])}.")
        if resources["hp"] == 0:
            add_log(combat, "HP a zero: il personaggio è a terra.")


def end_turn(resources: dict, combat: dict, maxes: dict, regen: dict | None = None,
             ready: list[str] | None = None, status: list[str] | None = None) -> None:
    """Fine turno sulla scheda. `regen` = rigenerazione del turno, cioè l'esito di `regenerate` per i secondi di un
    turno nel contesto del turno di scontro: {chiave: {gain, value, label}} per ogni risorsa che ha una regola.
    `ready` = le abilità tornate pronte in questo turno: le ricariche le ha già fatte scalare il tempo
    (`passa_ricariche`, reazione di `avanza_tempo`), qui si scrive solo la riga del registro.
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
