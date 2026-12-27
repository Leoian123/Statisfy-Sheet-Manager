"""Meccanica strutturata di incantesimi, miracoli, skill e attacchi (`mech`, versione 1).

Un'abilità è una lista di Effetti; ogni Effetto risponde a cinque domande:
  Trigger    — quando scatta (al lancio, a inizio turno, quando colpito, all'uccisione…)
  Bersaglio  — chi colpisce (sé, alleato, nemico; singolo, area, catena, casuale, tutti)
  Azione     — cosa fa (danno, cura, scudo, status, statistiche, evocazione…)
  Condizioni e scaling — da cosa dipende (status presenti, vita, stack, numero di lanci, storico)
  Timing     — quando si può usare (mio turno, reazione, entrambi; sta nell'abilità)

Il testo libero (`effect`) resta accanto come descrizione; `describe()` genera il riepilogo leggibile.
Il motore che usa questi dati è in `engine.py`.
"""
from __future__ import annotations

import math
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_serializer, model_validator

from .applicazione import Applicazione
from .catalogo import NOME_MAX

MAX_EFFECTS = 8
MAX_DEPTH = 3
Num = Annotated[float, Field(ge=-1e9, le=1e9, allow_inf_nan=False)]
Pos = Annotated[float, Field(ge=0, le=1e9, allow_inf_nan=False)]
Pct = Annotated[float, Field(ge=0, le=1000, allow_inf_nan=False)]
# B3 (mappa A001): un riferimento (`voce:<id>`) diventa il nome della voce per descrivere la meccanica (abilita.descrivi),
# che poi si rilegge: un campo che porta una voce accetta il nome più lungo del catalogo, più il «#» di un'etichetta
Short = Annotated[str, Field(max_length=NOME_MAX + 1)]
Text = Annotated[str, Field(max_length=600)]

# ---------- Vocabolario (inviato anche al client in /forge/meta → mech) ----------
EVENTS = {
    "al_lancio": "Al lancio",
    "inizio_turno": "Inizio turno",
    "fine_turno": "Fine turno",
    "quando_colpito": "Quando viene colpito",
    "quando_colpisce": "Quando colpisce",
    "uccide": "Quando uccide",
    "muore": "Quando muore",
    "morte_alleato": "Quando muore un alleato",
    "azione_nemica": "Quando un nemico agisce (trappola, runa)",
    "dopo_abilita": "Dopo un'abilità specifica",
    "soglia_hp": "Quando la vita scende sotto una soglia",
    "scambio_concluso": "Alla conclusione di uno scambio",  # D611, D633: fuori dagli scontri (app/dopo_scambio.py)
    "passivo": "Sempre (passivo)",
}
REACTIVE_EVENTS = {"quando_colpito", "quando_colpisce", "uccide", "muore", "morte_alleato", "azione_nemica",
                   "dopo_abilita", "soglia_hp", "scambio_concluso"}
# D611: gli eventi che nascono fuori da uno scontro, dove di un portatore ascoltano solo le abilità passive (D202)
EVENTI_FUORI = ("scambio_concluso",)
# D378: «pet» = i propri pet (gli esemplari legati a chi usa l'abilità e con lui; con il comportamento «comanda le
# evocazioni» anche le sue evocazioni): le abilità di comando (D351)
# D714: «oggetto» = una copia che chi usa l'abilità ha con sé: le si mette o le si toglie uno status, fuori dagli scontri
SIDES = {"se": "Sé stesso", "alleato": "Alleato", "nemico": "Nemico", "qualsiasi": "Chiunque", "pet": "I propri pet",
         "oggetto": "Un oggetto"}
SU_OGGETTO = "oggetto"
OP_SU_OGGETTO = ("status_applica", "status_rimuovi")  # ciò che si fa a una copia
SHAPES = {"singolo": "Singolo", "area": "Area", "catena": "Catena", "casuale": "Casuali", "tutti": "Tutti"}
REACH = {"mischia": "Mischia", "distanza": "Distanza", "a_vista": "A vista (nessun limite di portata)"}
OPS = {
    "danno": "Danno", "cura": "Cura", "danno_e_cura": "Danno e cura (furto di vita)", "scudo": "Scudo",
    "status_applica": "Applica status", "status_rimuovi": "Rimuovi status", "status_consuma": "Consuma status (combo)",
    "stat_mod": "Modifica statistica", "evoca": "Evoca alleato o costrutto", "sposta": "Sposta",
    "interrompi": "Interrompi", "reindirizza": "Reindirizza il colpo", "dispel": "Dissolvi / purifica",
    "risorsa": "Risorse (dai, togli, ruba)", "ruba_buff": "Ruba effetti positivi", "cd_mod": "Modifica cooldown",
    # D122: «trasforma» non c'è più: una trasformazione è l'applicazione (`status_applica`) di uno status derivato da
    # «Forma», per id; la regola di ramo toglie la forma di prima
    "turno_mod": "Modifica turni", "copia": "Copia l'ultima abilità",
    "campo": "Effetto di campo", "esegui_sotto": "Esecuzione sotto soglia", "resuscita": "Resurrezione",
    "salvavita": "Salvavita", "legame": "Legame (divide il danno)", "riflesso": "Danno riflesso",
    "doma": "Doma / cattura", "rivela": "Rivela (annulla invisibilità)", "narrativo": "Solo testo",
}
# D127: le operazioni che infliggono danno. La loro formula dichiara sempre il tipo di danno
OP_DANNO = ("danno", "danno_e_cura")
FORMULA_BASES = {
    "fissa": "Valore fisso", "intervallo": "Intervallo min–max", "dadi": "Dadi (es. 2d6+3)",
    "incantesimo": "Incantesimo (min–max × efficacia × molt. magico)",  # i numeri: `basi_formula` (D528)
    "arma": "Arma (base × molt. fisico)",
    "pct_hp": "% della vita", "pct_danno": "% del danno inflitto", "pct_eccesso": "% del danno in eccesso",
    "potenza": "Potenza del miracolo ((1 + c × (grado − 1)) × (a + b × Fede))",
    "voce_guadagno": "Voce del guadagno (1 ogni N, con un minimo e un tetto)",
}
# **Una voce del guadagno di chi usa (D611, D634)**: 1 per ogni `ogni` interi della voce (`voce`: `voce:<id>`, una voce
# del catalogo di tipo `voce_guadagno`, D610), mai sotto `min` e, con un `max`, mai sopra. Il valore della voce lo legge
# chi prepara l'abilità (app/uso.py), come le statistiche di D193: il motore resta senza database. Una voce non
# definita vale come una forza di 0; uno status applicato con una forza di 0 non arriva.
VOCE_GUADAGNO = "voce_guadagno"
# La base `potenza` (D16, D27, D67; SCHEMA §9): l'effetto vale `pct% × potenza`, con `pct` = 100 se non indicato, e
# `potenza = (1 + c × (grado − 1)) × (a + b × Fede)`. `a`, `b` e `c` stanno sulla definizione del miracolo (catalogo),
# la Fede è la statistica con il flag `fede` di chi lo invoca, il grado è quello con cui il miracolo viene usato
# (D62). È ammessa nei miracoli e, per D199, negli effetti che un'abilità passiva aggiunge a un miracolo in uso (con la
# potenza di quel miracolo: engine.con_miracolo); non prende altri moltiplicatori di chi lancia.
BASE_POTENZA = "potenza"
# **Il grado nella sfera (D63)** è una grandezza a disposizione delle formule, non una regola del motore: chi scrive
# l'incantesimo la cita come moltiplicatore (`molt: grado_sfera`: «10 × grado nella sfera») o come scala
# (`scaling.da: grado_sfera`: «+5% per grado nella sfera»), indicando la sfera per riferimento (`sfera: voce:<id>`;
# vuota = l'unica sfera dell'incantesimo). Il valore è quello del paradigma scelto al lancio (app/uso.py). Una formula
# che non la cita non la sente: nessun effetto implicito.
GRADO_SFERA = "grado_sfera"
# **Una statistica di chi usa (D193)**: la formula di un effetto di qualunque abilità può leggere una statistica del
# catalogo di chi la usa (la Fede, la Forza…), indicata per id nella formula (`stat`: `voce:<id>`; in ingresso anche il
# codice o il nome), con un coefficiente (`coeff`, 1 se non indicato): il valore dell'effetto si moltiplica per
# `coeff × statistica`. «Smite»: danno fisico × Fede. Chi non ha la statistica la ha a 0 (come la Fede, D16).
# D208: con le basi «incantesimo» e «arma» si aggiunge sopra il loro moltiplicatore magico o fisico. Gli altri
# moltiplicatori con quelle due basi non contano, come prima (la base ha già il suo).
STATISTICA = "statistica"
MULTS = {"nessuno": "Nessuno", "moltMag": "Molt. magico", "moltFis": "Molt. fisico", "efficacia": "Efficacia",
         GRADO_SFERA: "Grado nella sfera", STATISTICA: "Statistica di chi usa"}
# I tipi di danno non sono un elenco qui (D41): sono i tre di sistema più le sfere, i domini divini e gli status che
# infliggono danno, letti dal catalogo (app/tipi_danno.py). Una meccanica indica il tipo con il nome di sempre; che
# il nome esista lo controlla `damage_type_errors`, dove c'è il catalogo.
TESTS = {
    "ha_status": "Ha lo status", "non_ha_status": "Non ha lo status", "hp_sotto": "Vita sotto %",
    "hp_sopra": "Vita sopra %", "tipo": "È del tipo", "taglia": "È della taglia", "stack_min": "Stack almeno",
    "lanci_min": "Lanci almeno", "storico": "Nello storico c'è l'evento", "invisibile": "Non è visibile",
}
SCALES = {
    "stack": "Stack di uno status", "consumati": "Stack consumati", "lanci": "Numero di lanci",
    "turni_mantenuto": "Turni mantenuto", "hp_mancante_se": "Vita mancante di chi lancia",
    "hp_mancante_bersaglio": "Vita mancante del bersaglio", "storico": "Volte che è successo un evento",
    "grado": "Grado dell'abilità", GRADO_SFERA: "Grado nella sfera",
}
TIMINGS = {"mio_turno": "Mio turno", "reazione": "Reazione", "entrambi": "Entrambi"}
ACTIONS = {"principale": "Principale", "bonus": "Bonus", "libera": "Libera", "reazione": "Reazione"}
DURATIONS = {"istantaneo": "Istantaneo", "turni": "Per N turni", "mantenuto": "Mantenuto", "canalizzato": "Canalizzato"}
# Costi che non sono una risorsa. Ogni altro costo indica una risorsa del catalogo con il suo codice (MP, KI…):
# quali esistono lo dice il catalogo, non un elenco qui (D9). La Fede non è un costo (D16).
COSTI_SPECIALI = {"stack": "Stack di status", "cariche": "Cariche"}
# Le statistiche di combattimento che il motore tiene su ogni combattente (engine.default_stats, D461): vocabolario chiuso.
# Ogni altra statistica indicata da una meccanica è una voce del catalogo, per id.
STAT_COMBATTIMENTO = ("precisione", "evasione", "critico", "blocco", "difesa", "difesaMag", "moltFis", "moltMag", "iniziativa")
STAT_DIFESE = ("evasione", "blocco", "difesa", "difesaMag")  # le statistiche di combattimento che sono difese
# Nelle meccaniche salvate nel catalogo (passo 7c) la risorsa è un riferimento, `voce:<id>`; il codice («MP») è ciò
# che scrivono l'editor e i modelli della Forgia, e diventa un riferimento in `abilita.mech_da_nomi`.
CodiceCosto = Annotated[str, Field(pattern=r"^(stack|cariche|[A-Z][A-Z0-9]{0,9}|voce:[0-9]{1,12})$")]
CodiceRisorsa = Annotated[str, Field(pattern=r"^([a-z][a-z0-9]{0,9}|voce:[0-9]{1,12})?$")]
# Le unità di una ricarica (D73): i turni di scontro oppure tempo di gioco, anche molto lungo. Tutte si contano sul
# tempo di gioco (D15), in secondi: `CD_SECONDI` è l'unico punto che dice quanto dura ciascuna (un mese = 30 giorni,
# un anno = 360 giorni, D315: dodici mesi da 30; il calendario completo resta un contratto, D261).
CD_UNITS = {"turni": "turni", "minuti": "minuti", "ore": "ore", "giorni": "giorni", "settimana": "settimane",
            "mesi": "mesi", "anni": "anni"}
CD_UNO = {"turni": "turno", "minuti": "minuto", "ore": "ora", "giorni": "giorno", "settimana": "settimana",
          "mesi": "mese", "anni": "anno"}
# I turni durano quanto dice la regola `turno_secondi` (D461): `None` qui, `secondi_di` la legge dal quadro.
CD_SECONDI = {"turni": None, "minuti": 60, "ore": 3600, "giorni": 86400, "settimana": 7 * 86400,
              "mesi": 30 * 86400, "anni": 360 * 86400}
CD_MAX = 9999


def turno_secondi() -> int:
    """La durata di un turno di scontro (la regola `turno_secondi`, D461): la stessa di `rules.turno_secondi`."""
    from .quadro import regola  # import locale: il quadro legge le regole solo quando serve
    return max(1, int(regola("turno_secondi")))


def _regola(chiave: str) -> float:
    from .quadro import regola  # import locale: il quadro legge le regole solo quando serve
    return regola(chiave)


def _dal_livello() -> str:
    """«15–30»: il danno di un incantesimo per livello (regole `incantesimo_danno_min` e `_max`, D410)."""
    return f"{_n(_regola('incantesimo_danno_min'))}–{_n(_regola('incantesimo_danno_max'))}"


def basi_formula() -> dict[str, str]:
    """Le basi di una formula con il nome mostrato; quella dell'incantesimo dice i numeri della regola (D528)."""
    return {**FORMULA_BASES, "incantesimo": f"Incantesimo ({_dal_livello()} × efficacia × molt. magico)"}


def secondi_di(unita: str) -> int:
    """Quanti secondi vale un'unità di ricarica (D73): i turni dalla regola, il resto dal calendario fisso."""
    s = CD_SECONDI.get(unita)
    return turno_secondi() if s is None else s
KINDS = {"incantesimo": "Incantesimo", "miracolo": "Miracolo", "skill": "Skill", "attacco": "Attacco",
         "passiva": "Passiva"}


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Trigger(_M):
    evento: Literal[tuple(EVENTS)] = "al_lancio"  # type: ignore[valid-type]
    chi: Literal["se", "bersaglio"] = "se"  # inizio/fine turno di chi
    # dopo_abilita: un'abilità o una #etichetta (nel catalogo: `voce:<id>`, `#voce:<id>` di una sfera, `attacco`; il
    # nome solo dove la meccanica entra nel programma); azione_nemica: lancio|attacco|movimento|"" (qualsiasi)
    abilita: Short = ""
    soglia: Pct = 0  # soglia_hp: percentuale


class Bersaglio(_M):
    lato: Literal[tuple(SIDES)] = "nemico"  # type: ignore[valid-type]
    forma: Literal[tuple(SHAPES)] = "singolo"  # type: ignore[valid-type]
    n: int = Field(1, ge=1, le=50)  # catena: salti; casuale/area: numero massimo di bersagli
    raggio: Pos = 0  # metri (descrittivo: l'area colpisce chi il Master/giocatore sceglie, fino a n)
    calo: Pct = 0  # catena: % in meno a ogni salto
    portata: Literal[tuple(REACH)] = "distanza"  # type: ignore[valid-type]


class Formula(_M):
    base: Literal[tuple(FORMULA_BASES)] = "fissa"  # type: ignore[valid-type]
    min: Num = 0
    max: Num = 0
    dadi: Annotated[str, Field(max_length=20, pattern=r"^\s*(\d{1,2}d\d{1,3}\s*([+-]\s*\d{1,6})?|\d{1,6})?\s*$")] = ""
    pct: Pct = 0
    di: Literal["se", "bersaglio"] = "bersaglio"
    quale: Literal["max", "attuale", "mancante"] = "max"
    molt: Literal[tuple(MULTS)] = "nessuno"  # type: ignore[valid-type]
    # D127: il tipo del danno, obbligatorio per un effetto che infligge danno (`mech_errors`); vuoto = non indicato.
    # Nessun valore predefinito: «magico» non è più il tipo di chi non ne sceglie uno
    tipo: Short = ""
    penetrazione: Pct = 0  # % di resistenza ignorata
    sfera: Short = ""  # molt «grado_sfera» (D63): quale sfera, per riferimento (`voce:<id>`); vuota = l'unica che ha
    # molt «statistica» (D193): quale statistica di chi usa, per riferimento (`voce:<id>`), e con che coefficiente
    stat: Short = ""
    coeff: Num = 1
    voce: Short = ""  # base «voce_guadagno» (D634): quale voce, per riferimento (`voce:<id>`)
    ogni: Pos = 0  # base «voce_guadagno»: 1 ogni quanto

    @model_serializer(mode="wrap")
    def _solo_se_c_e(self, handler):
        """D193: `stat` e `coeff` si scrivono solo con il moltiplicatore «statistica»: le formule degli altri effetti
        restano identiche."""
        d = handler(self)
        if isinstance(d, dict) and d.get("molt") != STATISTICA:
            d.pop("stat", None)
            d.pop("coeff", None)
        if isinstance(d, dict) and d.get("base") != VOCE_GUADAGNO:  # D634: come sopra
            d.pop("voce", None)
            d.pop("ogni", None)
        return d


def pct_potenza(f: Formula) -> float:
    """Quanta parte della potenza usa una formula di base `potenza`: la sua percentuale, 100 se non indicata."""
    return f.pct or 100.0


class Condizione(_M):
    soggetto: Literal["se", "bersaglio"] = "bersaglio"
    test: Literal[tuple(TESTS)]  # type: ignore[valid-type]
    status: Short = ""
    valore: Num = 0
    testo: Short = ""  # tipo / taglia / evento dello storico
    entro: int = Field(0, ge=0, le=99)  # storico: negli ultimi N round (0 = in tutto lo scontro)


class Scaling(_M):
    da: Literal[tuple(SCALES)]  # type: ignore[valid-type]
    status: Short = ""
    evento: Short = ""
    sfera: Short = ""  # da «grado_sfera» (D63): quale sfera, per riferimento; vuota = l'unica dell'incantesimo
    passo: Num = 0  # % in più per unità
    max: Pct = 0  # tetto in % (0 = nessuno)


class ApplicazioneMech(Applicazione):
    """**L'applicazione di uno status dentro una meccanica** (D4, D131): la forma comune di ogni veicolo
    (`applicazione.Applicazione`: status, durata dei tre tipi, stack, intensità, probabilità), la stessa
    dell'applicazione a mano e di «alla scadenza applica». Nel catalogo `status_id` è l'id; in ingresso (editor,
    Forgia) può essere anche il nome o `voce:<id>`, che diventano l'id in un punto solo (`abilita.mech_da_nomi`, D4
    «Transizione»). La durata è in secondi: un turno ne vale 6 (D15)."""
    status_id: int | Short


def applicazione_comune(e: Any) -> Any:
    """**Un effetto «applica status» scritto nella forma di prima diventa la forma comune** (D4, D131). Prima status,
    stack, turni, «finché lo mantiene» e intensità stavano sull'azione e la probabilità sull'effetto; si legge ancora
    (modelli, meccaniche scritte a mano), e diventa la forma comune qui, in un punto solo. Le meccaniche salvate le
    converte la revisione 0052. Copia, non modifica l'originale. Turni N → `durata_s` = N × 6; turni 0 (era: finché
    non viene rimosso) → `perenne`; «finché lo mantiene» resta tale. La probabilità dell'effetto passa
    nell'applicazione e l'effetto resta al 100%. Tutto il resto torna com'era."""
    if not isinstance(e, dict):
        return e
    az = e.get("azione")
    if not isinstance(az, dict) or az.get("op") != "status_applica" or "applicazione" in az:
        return e
    az = dict(az)
    ap: dict[str, Any] = {"status_id": az.pop("status", "") or "", "stack": az.pop("stack", 1) or 1,
                          "valore": az.pop("valore", 0) or 0}
    turni = az.pop("turni", 0) or 0
    if az.pop("finche_origine", False):
        ap["finche_origine"] = True
    elif isinstance(turni, (int, float)) and turni > 0:
        ap["durata_s"] = int(turni) * turno_secondi()
    else:
        ap["perenne"] = True
    out = {**e, "azione": {**az, "applicazione": ap}}
    p = e.get("probabilita")
    if isinstance(p, (int, float)) and 0 < p < 100:
        ap["probabilita"] = p
        out["probabilita"] = 100
    return out


class Azione(_M):
    op: Literal[tuple(OPS)]  # type: ignore[valid-type]
    status: Short = ""  # status_*: nome di uno status del catalogo (app/status.py lo traduce in id, in un punto solo)
    stack: int = Field(1, ge=1, le=99)
    turni: int = Field(0, ge=0, le=99)
    # status_applica (D124): la durata è «finché l'origine lo mantiene» (chi lo applica, con questa abilità); `turni`
    # non conta. Il tempo non lo fa scadere: finisce quando l'origine muore, perde l'abilità, smette di mantenerlo o
    # non è più insieme a chi lo porta (D126)
    finche_origine: bool = False
    # stat_mod, status_applica: a cosa si riferisce. Una statistica di combattimento (`STAT_COMBATTIMENTO`, vocabolario
    # chiuso del motore), oppure una statistica del catalogo o un tipo di danno: nel catalogo per riferimento
    # (`voce:<id>`), in ingresso anche con il codice («STR») o il nome («Ignis»)
    stat: Short = ""
    valore: Num = 0  # % (stat_mod, marchio…), turni (cd_mod), quantità generica
    pct: Pct = 0  # danno_e_cura: % del danno che diventa cura; esegui_sotto: soglia; resuscita: % vita; riflesso
    risorsa: CodiceRisorsa = ""  # op «risorsa»: codice minuscolo di una risorsa del catalogo ("" = mp)
    modo: Annotated[str, Field(max_length=20)] = ""  # risorsa: dai|togli|ruba · sposta: spingi|attira|scambia · turno_mod: extra|anticipa|ritarda · dispel: buoni|cattivi
    # campo: il nome del campo (un testo: non indica una voce). evoca: la specie evocata,
    # nel catalogo per riferimento alla voce del bestiario (`voce:<id>`), in ingresso con il nome
    nome: Short = ""
    hp: Pos = 0  # evoca: vita della creatura
    eccesso_scudo: bool = False  # cura: la cura oltre il massimo diventa scudo
    # solo nelle abilità scritte prima degli editor del catalogo: la polarità di un'etichetta che non è uno status
    # del catalogo. Gli editor non la scrivono più: lì lo status si sceglie, e la polarità è la sua (D4)
    polarita: Literal["", "buono", "cattivo"] = ""
    testo: Text = ""  # narrativo, o nota mostrata nel registro
    # status_applica (D4, D131): l'applicazione dello status, nella forma comune di ogni veicolo
    applicazione: ApplicazioneMech | None = None

    @model_serializer(mode="wrap")
    def _solo_se_c_e(self, handler):
        """D124: `finche_origine` si scrive solo quando è vero; D131: `applicazione` solo quando c'è. Così le
        meccaniche degli altri effetti restano identiche."""
        d = handler(self)
        if isinstance(d, dict):
            if not d.get("finche_origine"):
                d.pop("finche_origine", None)
            if d.get("applicazione") is None:
                d.pop("applicazione", None)
        return d


class Effetto(_M):
    trigger: Trigger = Field(default_factory=Trigger)
    bersaglio: Bersaglio = Field(default_factory=Bersaglio)
    azione: Azione
    formula: Formula | None = None
    condizioni: list[Condizione] = Field(default_factory=list, max_length=6)
    scaling: list[Scaling] = Field(default_factory=list, max_length=4)
    probabilita: Pct = 100
    critico: Pct = 0  # % di critico in più per questo effetto
    ritardo: int = Field(0, ge=0, le=20)  # turni prima che scatti (bomba)
    figli: list["Effetto"] = Field(default_factory=list, max_length=6)

    @model_validator(mode="before")
    @classmethod
    def _forma_comune(cls, data):
        return applicazione_comune(data)  # D131: la forma di prima di «applica status» diventa quella comune


def probabilita_di(e: Effetto) -> float:
    """La probabilità con cui un effetto scatta: quella della sua applicazione per un effetto che applica uno status
    (D4, D131), quella dell'effetto per tutti gli altri."""
    ap = e.azione.applicazione if e.azione.op == "status_applica" else None
    return float(ap.probabilita) if ap is not None else float(e.probabilita)


class Costo(_M):
    risorsa: CodiceCosto = "MP"  # codice di una risorsa del catalogo, oppure «stack» o «cariche»
    valore: Pos = 0
    per: Literal["lancio", "turno"] = "lancio"
    status: Short = ""  # risorsa "stack": quale status si consuma


class Cooldown(_M):
    valore: int = Field(0, ge=0, le=CD_MAX)
    unita: Literal[tuple(CD_UNITS)] = "turni"  # type: ignore[valid-type]


class Usi(_M):
    n: int = Field(1, ge=1, le=99)
    per: Literal["scontro", "giorno"] = "scontro"


class Durata(_M):
    tipo: Literal[tuple(DURATIONS)] = "istantaneo"  # type: ignore[valid-type]
    turni: int = Field(0, ge=0, le=99)
    interrompibile: bool = True


class Interazione(_M):
    dopo: Short  # un'abilità o una #etichetta: come `Trigger.abilita` per «dopo_abilita»
    entro_turni: int = Field(1, ge=1, le=10)
    consuma_status: Short = ""
    effetto: Effetto


class Rider(_M):
    """Effetto agganciato a ogni abilità con un'etichetta (es. ogni incantesimo #Vis lancia anche un Dardo)."""
    etichetta: Short
    effetto: Effetto | None = None
    grado: int = Field(0, ge=-10, le=10)  # potenziamento: +N al grado delle abilità con l'etichetta


class Mech(_M):
    v: Literal[1] = 1
    tipo: Literal[tuple(KINDS)] = "incantesimo"  # type: ignore[valid-type]
    costi: list[Costo] = Field(default_factory=list, max_length=4)
    cooldown: Cooldown = Field(default_factory=Cooldown)
    usi: Usi | None = None
    timing: Literal[tuple(TIMINGS)] = "mio_turno"  # type: ignore[valid-type]
    azione: Literal[tuple(ACTIONS)] = "principale"  # type: ignore[valid-type]
    durata: Durata = Field(default_factory=Durata)
    tiro_colpire: bool = True  # False = colpisce sempre (Dardo arcano)
    rischio: Pct = 0  # % di contraccolpo al lancio
    etichette: list[Short] = Field(default_factory=list, max_length=12)
    effetti: list[Effetto] = Field(default_factory=list, max_length=MAX_EFFECTS)
    interazioni: list[Interazione] = Field(default_factory=list, max_length=6)
    rider: list[Rider] = Field(default_factory=list, max_length=6)
    fusione: list[Short] = Field(default_factory=list, max_length=3)  # abilità richieste (sinergia)


Effetto.model_rebuild()


def _depth(effs: list[Effetto], d: int = 1) -> int:
    return max([d] + [_depth(e.figli, d + 1) for e in effs if e.figli])


def mech_errors(m: Mech) -> list[str]:
    """Regole di gioco oltre allo schema. Lista vuota = valida."""
    errs: list[str] = []
    if not m.effetti and m.tipo != "passiva" and not m.rider:
        errs.append("Aggiungi almeno un effetto.")
    if m.effetti and _depth(m.effetti) > MAX_DEPTH:
        errs.append(f"Al massimo {MAX_DEPTH} livelli di sotto-effetti.")
    for i, e in enumerate(_walk(m.effetti), 1):
        where = f"Effetto {i}"
        ev = e.trigger.evento
        if ev in REACTIVE_EVENTS and ev != "azione_nemica" and m.timing == "mio_turno" and m.tipo not in ("passiva",) \
                and m.durata.tipo == "istantaneo":
            errs.append(f"{where}: il trigger «{EVENTS[ev]}» scatta fuori dal tuo turno: usa una durata "
                        "(mantenuto, N turni), una passiva o il timing reazione.")
        if ev == "dopo_abilita" and not e.trigger.abilita.strip():
            errs.append(f"{where}: indica dopo quale abilità o #etichetta.")
        if ev == "soglia_hp" and not 0 < e.trigger.soglia < 100:
            errs.append(f"{where}: la soglia di vita va tra 1 e 99%.")
        if ev in EVENTI_FUORI and m.tipo != "passiva":
            errs.append(f"{where}: «{EVENTS[ev]}» lo ascolta solo un'abilità passiva (D611).")
        op = e.azione.op
        if op in ("danno", "cura", "danno_e_cura", "scudo", "risorsa") and e.formula is None:
            errs.append(f"{where}: «{OPS[op]}» ha bisogno di una formula.")
        elif op in OP_DANNO and m.tipo != "miracolo" and not e.formula.tipo.strip():
            # D127; il tipo del danno di un miracolo lo dà il dominio del suo dio (D41), quando si salva
            errs.append(f"{where}: «{OPS[op]}» chiede il tipo di danno (D127): una sfera, un dominio, uno status, "
                        "oppure fisico, magico o puro.")
        if op == "status_applica":
            ap = e.azione.applicazione
            if ap is None or (isinstance(ap.status_id, str) and not ap.status_id.strip()):
                errs.append(f"{where}: scegli lo status.")
            if e.azione.status or e.azione.stack != 1 or e.azione.turni or e.azione.finche_origine or e.azione.valore:
                errs.append(f"{where}: status, durata, stack e intensità stanno nell'applicazione dello status (D131).")
            if e.probabilita != 100:
                errs.append(f"{where}: la probabilità di uno status sta nella sua applicazione (D131).")
        elif op.startswith("status_") and not e.azione.status.strip():
            errs.append(f"{where}: scegli lo status.")
        if op != "status_applica" and e.azione.applicazione is not None:
            errs.append(f"{where}: solo «{OPS['status_applica']}» ha un'applicazione di status.")
        if op == "esegui_sotto" and not 0 < e.azione.pct < 100:
            errs.append(f"{where}: la soglia di esecuzione va tra 1 e 99%.")
        if op == "evoca" and (not e.azione.nome.strip() or e.azione.hp <= 0):
            errs.append(f"{where}: l'evocazione ha bisogno di nome e vita.")
        if op == "stat_mod" and (not e.azione.stat or not e.azione.valore):
            errs.append(f"{where}: indica statistica e variazione.")
        f = e.formula
        if f is not None:
            if f.base == "intervallo" and f.max < f.min:
                errs.append(f"{where}: il massimo è minore del minimo.")
            if f.base in ("pct_hp", "pct_danno", "pct_eccesso") and f.pct <= 0:
                errs.append(f"{where}: indica la percentuale.")
            if f.base == VOCE_GUADAGNO:
                if not f.voce.strip():
                    errs.append(f"{where}: scegli la voce del guadagno.")
                if f.ogni <= 0:
                    errs.append(f"{where}: indica ogni quanto della voce la forza sale di 1.")
                if f.max and f.max < f.min:
                    errs.append(f"{where}: il tetto è minore del minimo.")
                if f.molt != "nessuno":
                    errs.append(f"{where}: una voce del guadagno non prende moltiplicatori.")
            if f.base == "dadi" and not f.dadi.strip():
                errs.append(f"{where}: scrivi i dadi (es. 2d6+3).")
            if f.base == BASE_POTENZA and m.tipo not in ("miracolo", "passiva"):
                # D199: l'effetto che una passiva aggiunge a un miracolo in uso usa la potenza di quel miracolo
                errs.append(f"{where}: la potenza che dipende dalla Fede è dei miracoli, e degli effetti che una "
                            "passiva aggiunge a un miracolo in uso (D199).")
            if f.base == BASE_POTENZA and f.molt != "nessuno":
                errs.append(f"{where}: la potenza di un miracolo non prende moltiplicatori di chi lo invoca.")
            if f.molt == GRADO_SFERA and m.tipo != "incantesimo":
                errs.append(f"{where}: il grado nella sfera è una grandezza degli incantesimi (D63).")
            if f.molt == STATISTICA and not f.stat.strip():
                errs.append(f"{where}: indica la statistica di chi usa che la formula legge (D193).")
            if m.tipo == "miracolo" and (f.base in ("incantesimo", "arma") or f.molt in ("moltMag", "moltFis")):
                errs.append(f"{where}: un miracolo non usa il moltiplicatore magico o fisico di chi lo invoca (D27). "
                            "Usa la potenza del miracolo (a + b × Fede) oppure un valore fisso.")
        if any(sc.da == GRADO_SFERA for sc in e.scaling) and m.tipo != "incantesimo":
            errs.append(f"{where}: il grado nella sfera è una grandezza degli incantesimi (D63).")
        if e.bersaglio.lato == SU_OGGETTO:
            errs += [f"{where}: {x}" for x in _errori_su_oggetto(m, e)]
        if e.bersaglio.forma == "catena" and e.bersaglio.n < 2:
            errs.append(f"{where}: una catena salta su almeno 2 bersagli.")
    if m.durata.tipo in ("turni", "canalizzato") and m.durata.turni < 1:
        errs.append("Durata: indica quanti turni.")
    for c in m.costi:
        if c.risorsa == "stack" and not c.status.strip():
            errs.append("Costo in stack: indica lo status che si consuma.")
    fus = {f.strip().casefold() for f in m.fusione if f.strip()}
    if m.fusione and len(fus) < 2:
        errs.append("Una fusione unisce almeno due incantesimi diversi già conosciuti.")
    if m.tipo != "miracolo" and senza_tipo(m) and not any("(D127)" in e for e in errs):  # interazioni e rider
        errs.append(ERRORE_SENZA_TIPO)
    return errs


def agisce_su_oggetto(mech: dict | None) -> bool:
    """La meccanica salvata di un'abilità ha un effetto su un oggetto (D714)?"""
    return any((e.get("bersaglio") or {}).get("lato") == SU_OGGETTO for e in (mech or {}).get("effetti") or [])


def _errori_su_oggetto(m: Mech, e: Effetto) -> list[str]:
    """Un effetto su un oggetto (D714) mette o toglie uno status, appena si usa l'abilità, su una copia sola: ciò che poi
    succede lo dice lo status."""
    out = []
    if e.azione.op not in OP_SU_OGGETTO:
        out.append("su un oggetto si applica o si rimuove uno status, e basta.")
    if m.tipo == "passiva" or e.trigger.evento != "al_lancio":
        out.append("su un oggetto si agisce quando si usa l'abilità.")
    if e.bersaglio.forma != "singolo":
        out.append("si sceglie un oggetto solo.")
    if e.ritardo or e.condizioni or e.scaling or e.formula is not None or e.figli:
        out.append("un effetto su un oggetto non ha ritardo, condizioni, formula, crescita né sotto-effetti.")
    if e.azione.applicazione is not None and e.azione.applicazione.finche_origine:
        out.append("uno status su un oggetto dura un tempo oppure finché non viene tolto.")
    return out


ERRORE_SENZA_TIPO = ("Un effetto che infligge danno chiede il tipo di danno (D127): una sfera, un dominio, uno status, "
                     "oppure fisico, magico o puro.")


def _walk(effs: list[Effetto]):
    for e in effs:
        yield e
        yield from _walk(e.figli)


def parse(data: Any) -> tuple[Mech | None, list[str]]:
    """Valida un dict `mech`. Restituisce (Mech, []) oppure (None, errori leggibili)."""
    try:
        m = Mech.model_validate(data)
    except ValidationError as ex:
        out = []
        from .errors import testo  # import locale: i messaggi in italiano (prova «Serata» del 05/12, DOC2)
        for e in ex.errors()[:8]:
            loc = ".".join(str(x) for x in e["loc"])
            out.append(f"{loc}: {testo(e)}")
        return None, out
    errs = mech_errors(m)
    return (None, errs) if errs else (m, [])


def dump(m: Mech) -> dict:
    return m.model_dump(mode="json")


# ---------- Descrizione leggibile ----------

def _n(x: float) -> str:
    v = round(x, 2)
    return str(int(v)) if float(v).is_integer() else str(v).replace(".", ",")


def describe_formula(f: Formula | None) -> str:
    if f is None:
        return ""
    t = "" if not f.tipo or f.tipo in ("magico", "fisico") and f.base in ("incantesimo", "arma") else f" {f.tipo}"
    if f.base == BASE_POTENZA and f.tipo in ("", "magico"):
        t = ""  # il tipo non indicato: per il danno di un miracolo lo dà il dominio del dio (D41)
    b = f.base
    if b == "fissa":
        s = _n(f.min)
    elif b == "intervallo":
        s = f"{_n(f.min)}–{_n(f.max)}"
    elif b == "dadi":
        s = f.dadi.replace(" ", "")
    elif b == "incantesimo":
        s = f"{_dal_livello()} × efficacia"
    elif b == "arma":
        s = "base arma"
    elif b == "pct_hp":
        q = {"max": "massima", "attuale": "attuale", "mancante": "mancante"}[f.quale]
        s = f"{_n(f.pct)}% della vita {q} di {'chi lancia' if f.di == 'se' else 'del bersaglio'}"
    elif b == "pct_danno":
        s = f"{_n(f.pct)}% del danno inflitto"
    elif b == BASE_POTENZA:
        s = f"{_n(pct_potenza(f))}% della potenza"
    elif b == VOCE_GUADAGNO:
        s = f"1 ogni {_n(f.ogni)} di {f.voce or 'una voce del guadagno'}"
        s += (f", minimo {_n(f.min)}" if f.min else "") + (f", massimo {_n(f.max)}" if f.max else "")
    else:
        s = f"{_n(f.pct)}% del danno in eccesso"
    if b == "incantesimo":
        s += " × molt. magico"
    elif b == "arma":
        s += " × molt. fisico"
    if f.molt == STATISTICA:  # D208: anche sopra il moltiplicatore di «incantesimo» e «arma»
        s += f" × {_n(f.coeff) + ' × ' if f.coeff != 1 else ''}{f.stat or 'statistica'}"
    elif f.molt != "nessuno" and b not in ("incantesimo", "arma"):
        s += f" × {MULTS[f.molt].lower()}" + (f" {f.sfera}" if f.molt == GRADO_SFERA and f.sfera else "")
    if f.penetrazione:
        s += f", penetrazione {_n(f.penetrazione)}%"
    return s + t


def _durata(secondi: int) -> str:
    """Una durata in secondi come la legge chi gioca: in turni se è un numero intero di turni, altrimenti in secondi."""
    t = turno_secondi()
    if secondi % t == 0:
        n = secondi // t
        return "1 turno" if n == 1 else f"{n} turni"
    return f"{secondi} secondi"


# Come `describe_effect` apre la frase di un evento, dove non è il nome di `EVENTS`
_EVENTO_IN_FRASE = {"inizio_turno": "A inizio turno", "fine_turno": "A fine turno",
                    "azione_nemica": "Quando un nemico agisce", "passivo": "Sempre"}


def describe_effect(e: Effetto) -> str:
    a = e.azione
    op = a.op
    who = {"se": "su di sé", "alleato": "a un alleato", "nemico": "a un nemico", "qualsiasi": "a un bersaglio",
           "pet": "a un proprio pet", SU_OGGETTO: "a un oggetto"}[e.bersaglio.lato]
    sh = e.bersaglio.forma
    plurale = {"alleato": "alleati", "pet": "propri pet"}.get(e.bersaglio.lato, "nemici")
    if sh == "area":
        who = f"ad area ({plurale}"
        who += f", raggio {_n(e.bersaglio.raggio)} m)" if e.bersaglio.raggio else ")"
    elif sh == "tutti":
        who = "a tutti i propri pet" if e.bersaglio.lato == "pet" else "a tutti gli " + plurale
    elif sh == "catena":
        who = f"a catena su {e.bersaglio.n} bersagli" + (f" (−{_n(e.bersaglio.calo)}% a salto)" if e.bersaglio.calo else "")
    elif sh == "casuale":
        who = f"a {e.bersaglio.n} bersagli casuali"
    f = describe_formula(e.formula)
    st = a.status
    dur = f" per {a.turni} turni" if a.turni else ""
    ap = a.applicazione if op == "status_applica" else None
    dur_ap = ""
    if ap is not None:
        st = str(ap.status_id)
        dur_ap = (" finché lo mantiene" if ap.finche_origine else " finché non viene rimosso" if ap.perenne
                  else f" per {_durata(ap.durata_s)}" if ap.durata_s else "")
    body = {
        "danno": f"infligge {f} {who}",
        "cura": f"cura {f} {who}" + (" (l'eccesso diventa scudo)" if a.eccesso_scudo else ""),
        "danno_e_cura": f"infligge {f} {who} e cura chi lancia del {_n(a.pct or _regola('danno_cura_quota'))}% del danno",
        "scudo": f"dà uno scudo di {f} {who}{dur}",
        "status_applica": f"applica {st}" + (f" ×{ap.stack}" if ap is not None and ap.stack > 1 else "")
                          + (f" (intensità {_n(ap.valore)})" if ap is not None and ap.valore and not e.formula else "")
                          + (f" (intensità: {f})" if e.formula is not None and e.formula.base == VOCE_GUADAGNO else "")
                          + f" {who}{dur_ap}",
        "status_rimuovi": f"rimuove {st} {who}",
        "status_consuma": f"consuma {st} {who}",
        "stat_mod": f"{'+' if a.valore >= 0 else '−'}{_n(abs(a.valore))}% {a.stat} {who}{dur}",
        "evoca": f"evoca {a.nome} ({_n(a.hp)} HP){dur}",
        "sposta": f"{a.modo or 'sposta'} {who}",
        "interrompi": f"interrompe l'abilità {who}",
        "reindirizza": "reindirizza il colpo su chi lancia",
        "dispel": f"dissolve gli effetti {'positivi' if a.modo != 'cattivi' else 'negativi'} {who}",
        "risorsa": f"{a.modo or 'dai'} {f} {(a.risorsa or 'mp').upper()} {who}",
        "ruba_buff": f"ruba un effetto positivo {who}",
        "cd_mod": f"{'riduce' if a.valore < 0 else 'allunga'} i cooldown di {_n(abs(a.valore))} turni {who}",
        "turno_mod": {"extra": "concede un turno extra", "anticipa": "anticipa il turno",
                      "ritarda": "ritarda il turno"}.get(a.modo, "modifica i turni") + f" {who}",
        "copia": "ripete l'ultima abilità usata dal bersaglio",
        "campo": f"crea il campo {a.nome}{dur}",
        "esegui_sotto": f"uccide {who} se ha meno del {_n(a.pct)}% di vita",
        "resuscita": f"riporta in vita un alleato al {_n(a.pct or _regola('resurrezione_vita'))}% di vita",
        "salvavita": f"protegge {who} dalla morte una volta (resta a 1 HP)",
        "legame": f"lega chi lancia {who}: il {_n(a.pct or _regola('legame_danno_diviso'))}% del danno è diviso{dur}",
        "riflesso": f"riflette il {_n(a.pct)}% del danno subito{dur}",
        "doma": f"tenta di domare {who} (sotto il {_n(a.pct or _regola('doma_vita_massima'))}% di vita)",
        "rivela": f"rivela {who} (annulla invisibilità)",
        "narrativo": a.testo or "effetto descrittivo",
    }[op]
    ev = e.trigger.evento
    # D524: il nome dell'evento è quello di `EVENTS`; qui solo dove la frase lo dice diversamente o con un dato
    pre = "" if ev == "al_lancio" else ({"dopo_abilita": f"Dopo {e.trigger.abilita}",
                                         "soglia_hp": f"Sotto il {_n(e.trigger.soglia)}% di vita"}.get(ev)
                                        or _EVENTO_IN_FRASE.get(ev) or EVENTS[ev]) + ", "
    s = pre + body
    if probabilita_di(e) < 100:
        s += f" ({_n(probabilita_di(e))}% di probabilità)"
    if e.critico:
        s += f" (+{_n(e.critico)}% critico)"
    if e.ritardo:
        s += f" dopo {e.ritardo} turni"
    for c in e.condizioni:
        s += f"; se {('chi lancia' if c.soggetto == 'se' else 'il bersaglio')} {TESTS[c.test].lower()}"
        s += f" {c.status or c.testo or ''}".rstrip() + (f" {_n(c.valore)}" if c.valore else "")
    for sc in e.scaling:
        s += f"; +{_n(sc.passo)}% per {SCALES[sc.da].lower()}" + (f" {sc.sfera}" if sc.da == GRADO_SFERA and sc.sfera else "") \
            + (f" (max {_n(sc.max)}%)" if sc.max else "")
    if e.figli:
        s += "; poi: " + "; ".join(describe_effect(x) for x in e.figli)
    return s[0].upper() + s[1:] if s else s


def describe(m: Mech) -> str:
    parts = []
    head = []
    if m.costi:
        head.append(" + ".join(f"{_n(c.valore)} {c.status if c.risorsa == 'stack' else c.risorsa}"
                               + ("/turno" if c.per == "turno" else "") for c in m.costi))
    if m.cooldown.valore:
        head.append(f"CD {cd_testo(m.cooldown)}")
    if m.usi:
        head.append(f"{m.usi.n}/{m.usi.per}")
    if m.timing != "mio_turno":
        head.append(TIMINGS[m.timing].lower())
    if m.durata.tipo != "istantaneo":
        d = DURATIONS[m.durata.tipo].lower()
        head.append(d.replace("per n turni", f"per {m.durata.turni} turni") if m.durata.tipo == "turni" else
                    f"{d} ({m.durata.turni} turni)" if m.durata.tipo == "canalizzato" else d)
    if head:
        parts.append(" · ".join(head) + ".")
    parts += [describe_effect(e).rstrip(".") + "." for e in m.effetti]
    for i in m.interazioni:
        parts.append(f"Se lanciato entro {i.entro_turni} turni da {i.dopo}: " + describe_effect(i.effetto).lower() + ".")
    for r in m.rider:
        if r.effetto:
            parts.append(f"Ogni abilità #{r.etichetta.lstrip('#')}: " + describe_effect(r.effetto).lower() + ".")
        if r.grado:
            parts.append(f"Abilità #{r.etichetta.lstrip('#')}: {'+' if r.grado > 0 else ''}{r.grado} al grado.")
    if m.fusione:
        parts.append("Fusione di: " + ", ".join(m.fusione) + ".")
    if m.rischio:
        parts.append(f"Contraccolpo {_n(m.rischio)}%.")
    return " ".join(parts)


def _cd(cd) -> tuple[int, str]:
    if cd is None:
        return 0, "turni"
    if isinstance(cd, dict):
        return int(cd.get("valore") or 0), str(cd.get("unita") or "turni")
    return int(cd.valore), cd.unita


def usi_al_giorno(m: "Mech") -> int:
    """D532: gli usi al giorno di un'abilità che non ha anche una ricarica; 0 = non ne ha. Con una ricarica scritta
    gli usi si contano nello scontro, come quelli «per scontro»."""
    return m.usi.n if m.usi and m.usi.per == "giorno" and not m.cooldown.valore else 0


def ricarica_di(m: "Mech") -> "Cooldown":
    """La ricarica che un uso fa partire: quella scritta, oppure un giorno per chi ha «N usi al giorno» (D532)."""
    return Cooldown(valore=1, unita="giorni") if usi_al_giorno(m) else m.cooldown


def cd_secondi(cd: "Cooldown | dict | None") -> int:
    """Quanto dura una ricarica in secondi di tempo di gioco (D15, D73); 0 = nessuna ricarica."""
    valore, unita = _cd(cd)
    return valore * secondi_di(unita)


def cd_lunga(cd: "Cooldown | dict | None") -> bool:
    """La ricarica non è in turni di scontro: si conta sul tempo di gioco anche fuori dagli scontri e li attraversa."""
    valore, unita = _cd(cd)
    return unita != "turni" and valore > 0


def cd_testo(cd: "Cooldown | dict") -> str:
    """«3 turni», «1 giorno», «2 mesi»."""
    valore, unita = _cd(cd)
    return f"{valore} {CD_UNO.get(unita, unita) if valore == 1 else CD_UNITS.get(unita, unita)}"


def sfere_citate(m: "Mech | dict | None") -> list[str]:
    """Le sfere a cui si riferiscono le formule che usano il grado nella sfera (D63): un riferimento per ogni uso,
    "" dove la formula non ne indica una. Lista vuota = nessuna formula lo usa."""
    if m is None:
        return []
    d = m if isinstance(m, dict) else dump(m)
    out: list[str] = []

    def giu(effs) -> None:
        for e in effs or []:
            if not e:
                continue
            f = e.get("formula") or {}
            if f.get("molt") == GRADO_SFERA:
                out.append(str(f.get("sfera") or ""))
            out.extend(str(sc.get("sfera") or "") for sc in e.get("scaling") or [] if sc.get("da") == GRADO_SFERA)
            giu(e.get("figli"))
    giu(d.get("effetti"))
    giu([i.get("effetto") for i in d.get("interazioni") or []])
    giu([r.get("effetto") for r in d.get("rider") or []])
    return out


def statistiche_citate(m: "Mech | dict | None") -> list[str]:
    """Le statistiche di chi usa che le formule leggono (D193, moltiplicatore «statistica»): un riferimento per ogni
    formula, senza ripetizioni. Lista vuota = nessuna formula ne legge una."""
    if m is None:
        return []
    d = m if isinstance(m, dict) else dump(m)
    out: list[str] = []

    def giu(effs) -> None:
        for e in effs or []:
            if not e:
                continue
            f = e.get("formula") or {}
            if f.get("molt") == STATISTICA and f.get("stat"):
                out.append(str(f["stat"]))
            giu(e.get("figli"))
    giu(d.get("effetti"))
    giu([i.get("effetto") for i in d.get("interazioni") or []])
    giu([r.get("effetto") for r in d.get("rider") or []])
    return list(dict.fromkeys(out))


def voci_guadagno_citate(m: "Mech | dict | None") -> list[str]:
    """Le voci del guadagno che le formule leggono (D634, base `voce_guadagno`): un riferimento per ognuna, senza
    ripetizioni. Lista vuota = nessuna formula ne legge una."""
    if m is None:
        return []
    d = m if isinstance(m, dict) else dump(m)
    out: list[str] = []

    def giu(effs) -> None:
        for e in effs or []:
            f = (e or {}).get("formula") or {}
            if f.get("base") == VOCE_GUADAGNO and f.get("voce"):
                out.append(str(f["voce"]))
            giu((e or {}).get("figli"))
    giu(d.get("effetti"))
    giu([i.get("effetto") for i in d.get("interazioni") or []])
    giu([r.get("effetto") for r in d.get("rider") or []])
    return list(dict.fromkeys(out))


def resource_errors(m: Mech, codici) -> list[str]:
    """Errori sulle risorse indicate da una meccanica: il costo e l'azione «risorsa» devono indicare una risorsa che
    esiste nel catalogo. `codici` = codici delle risorse del catalogo (app/risorse.codici: {CODICE: id}). La risorsa
    può essere indicata con il codice oppure, come nel catalogo, con il riferimento `voce:<id>`."""
    noti = {str(c).upper() for c in codici}
    if isinstance(codici, dict):
        noti |= {f"VOCE:{v}" for v in codici.values()}
    errs = []
    for c in m.costi:
        if c.risorsa not in COSTI_SPECIALI and c.risorsa.upper() not in noti:
            errs.append(f"Costo: la risorsa «{c.risorsa}» non esiste nel catalogo.")

    def effetti():
        yield from _walk(m.effetti)
        yield from _walk([i.effetto for i in m.interazioni])
        yield from _walk([r.effetto for r in m.rider if r.effetto])
    for e in effetti():
        if e.azione.op == "risorsa" and e.azione.risorsa and e.azione.risorsa.upper() not in noti:
            errs.append(f"Risorse: la risorsa «{e.azione.risorsa.upper()}» non esiste nel catalogo.")
    return list(dict.fromkeys(errs))


def damage_type_errors(m: Mech, tipi: dict | None) -> list[str]:
    """Errori sui tipi di danno indicati da una meccanica: ogni formula deve indicare un tipo che esiste (D41).
    `tipi` = la tabella dei tipi di danno del catalogo (app/status.tipi_danno). Come per le risorse, si controlla
    dove c'è il catalogo: `parse` da solo non lo conosce."""
    from . import tipi_danno as TD  # import locale: questo modulo resta senza dipendenze dal catalogo
    errs = []

    def effetti():
        yield from _walk(m.effetti)
        yield from _walk([i.effetto for i in m.interazioni])
        yield from _walk([r.effetto for r in m.rider if r.effetto])
    for e in effetti():
        if e.formula is not None and e.formula.tipo and TD.risolvi(tipi, e.formula.tipo) is None:
            errs.append(f"Tipo di danno sconosciuto «{e.formula.tipo}».")
    return list(dict.fromkeys(errs))


def senza_tipo(m: Mech) -> bool:
    """D127: c'è un effetto che infligge danno senza il suo tipo? Per un miracolo si guarda dopo che il dominio del dio
    gli ha dato il tipo (app/abilita.py, `mech_di_miracolo`)."""
    def effetti():
        yield from _walk(m.effetti)
        yield from _walk([i.effetto for i in m.interazioni])
        yield from _walk([r.effetto for r in m.rider if r.effetto])
    return any(e.azione.op in OP_DANNO and e.formula is not None and not e.formula.tipo.strip() for e in effetti())


def catalog_errors(m: Mech, codici, tipi: dict | None) -> list[str]:
    """Tutto ciò che di una meccanica si controlla sul catalogo: le risorse e i tipi di danno che indica."""
    return resource_errors(m, codici) + damage_type_errors(m, tipi)


def status_names(m: Mech) -> list[str]:
    """Ogni status indicato da una meccanica (azioni, condizioni, scaling, costi in stack, combo), senza ripetizioni.
    Sono nomi: diventano id in un punto solo, `status.risolvi`."""
    out: list[str] = []

    def effetti():
        yield from _walk(m.effetti)
        yield from _walk([i.effetto for i in m.interazioni])
        yield from _walk([r.effetto for r in m.rider if r.effetto])
    for e in effetti():
        out.append(e.azione.status)
        ap = e.azione.applicazione
        if ap is not None and isinstance(ap.status_id, str):
            out.append(ap.status_id)
        out += [c.status for c in e.condizioni] + [sc.status for sc in e.scaling]
    out += [c.status for c in m.costi] + [i.consuma_status for i in m.interazioni]
    return list(dict.fromkeys(x for x in out if x.strip()))


def status_errors(m: Mech, noto) -> list[str]:
    """Errori sugli status indicati da una meccanica: ognuno deve essere uno status del catalogo (D4: niente status
    liberi, niente testo libero negli editor). `noto(nome)` dice se il nome, o il riferimento, è nel catalogo: lo dà
    chi ha il catalogo (`status.risolvi`). Si controlla dove una meccanica viene scritta da un editor (Forgia, catalogo
    delle abilità); le meccaniche già salvate sulle schede non si toccano."""
    return [f"«{n}» non è uno status del catalogo: scegline uno dall'elenco, oppure crealo prima in Mondo → Catalogo → Status."
            for n in status_names(m) if not noto(n)]


def vocabulary(risorse: dict[str, str] | None = None, tipi_danno: list[str] | None = None) -> dict:
    """Vocabolario per il client (Forgia, passo Meccanica). `risorse` = {CODICE: nome mostrato} delle risorse del
    catalogo: diventano le scelte del costo, insieme a stack e cariche. `tipi_danno` = i nomi dei tipi di danno del
    catalogo fra cui scegliere (app/tipi_danno.scelte); senza catalogo, i soli tre di sistema."""
    from . import tipi_danno as TD
    return {"events": EVENTS, "reactive": sorted(REACTIVE_EVENTS), "sides": SIDES, "object_ops": list(OP_SU_OGGETTO), "shapes": SHAPES, "reach": REACH,
            "ops": OPS, "bases": basi_formula(), "mults": MULTS, "damage_types": list(tipi_danno) if tipi_danno is not None else TD.scelte(None), "tests": TESTS,
            "scales": SCALES, "timings": TIMINGS, "actions": ACTIONS, "durations": DURATIONS,
            "resources": {**(risorse or {}), **COSTI_SPECIALI}, "cd_units": CD_UNITS, "cd_max": CD_MAX, "kinds": KINDS,
            "max_effects": MAX_EFFECTS, "turno_secondi": turno_secondi()}


def usa_potenza(m: "Mech | dict | None") -> bool:
    """La meccanica ha almeno un effetto che usa la base `potenza`? Accetta un `Mech` o il suo dict."""
    if m is None:
        return False
    d = m if isinstance(m, dict) else dump(m)

    def giu(effs) -> bool:
        return any(bool(e) and ((e.get("formula") or {}).get("base") == BASE_POTENZA or giu(e.get("figli")))
                   for e in effs or [])
    return (giu(d.get("effetti")) or giu([i.get("effetto") for i in d.get("interazioni") or []])
            or giu([r.get("effetto") for r in d.get("rider") or []]))


def finite(x: Any) -> bool:
    return isinstance(x, (int, float)) and math.isfinite(x)
