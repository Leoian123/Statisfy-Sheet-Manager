"""Motore di combattimento: risolve abilità con meccanica strutturata (`mech.py`) su uno stato di scontro.

Funzioni pure su dict, nessun accesso al DB. Lo stato (`state`) è quello salvato nella tabella `scontri`:
  round, ordine[ids], turno (indice in ordine), combattenti{id: combattente}, campo[], in_attesa[], registro[], seq,
  codici_risorse{CODICE: id} (la tabella con cui il codice scritto in una meccanica diventa l'id di una risorsa),
  catalogo_status (gli status del catalogo come li prepara app/status.py `per_scontro`: definizioni con flag e catena
  di derivazione, nomi → id, status di base, regole di combinazione), combinazioni[] (le combinazioni riconosciute
  durante l'ultima azione, che chi salva lo scontro trasforma in richieste di decisione, D12)

Status: un'istanza su un combattente è {nome, polarita, stack, turni, durata_s, valore, stat, fonte, mod,
dispellabile, negativo, status_id, istanza?, origine?}. `stat` = a cosa si riferisce: la statistica di combattimento
modificata oppure, per danni a turno, resistenze e vulnerabilità, il riferimento del tipo di danno (D41:
app/tipi_danno.py; un tipo di sistema o `voce:<id>`). Anche `resistenze` di un combattente è per riferimento. `status_id` è la definizione del catalogo (None = etichetta
senza meccanica, non nel catalogo); `nome` è solo ciò che si mostra; `mod` sono i modificatori della definizione,
ereditati compresi. Il motore non guarda mai il nome: il nome scritto in una meccanica diventa un id in
`status.risolvi`, e i comportamenti sono flag. `valore` = intensità decisa da chi lo applica.
La durata è `durata_s`, in secondi (D15; None = finché non viene rimosso); `turni` è ciò che si mostra (secondi / 6) e
scala solo in `status.passa`, la stessa funzione che `avanza_tempo` usa fuori dagli scontri.
Le istanze di PG e creature sono salvate sul portatore (`status_istanza`, app/status_istanze.py): qui c'è la copia di
lavoro, riletta dalle tabelle prima di ogni azione e riscritta dopo; `istanza` è l'id della riga. Le etichette senza
meccanica e gli status delle evocazioni vivono solo nello stato.

Combattente: id, nome, rif ("pg:3", "creatura:0:1", "evocazione:e7"), lato ("alleati"|"nemici"), hp/hp_max,
mp/mp_max, sp/sp_max, risorse{"<id>": {id, codice, nome, colore, campo, att, max, regen}} (le risorse che possiede,
per id: quelle di sistema hanno il valore nei campi hp/mp/sp, le altre in att/max; `regen` = {ogni, quanto} a fine
turno), stat{precisione, evasione, critico, blocco, difesa, difesaMag, moltFis, moltMag,
iniziativa}, arma[min,max], tipo, taglia, posizione, vivo, status[], cooldown{}, usi{}, contatori{}, storico[],
azioni{principale, bonus, reazione}, mantenuti[], abilita[{nome, grado, efficacia, mech}], evocazione?{fonte, turni}.

Abilità (passo 7c): un'abilità che viene dal catalogo porta `id` ("ist:<id dell'istanza>"), `istanza_id` e
`abilita_id` (la definizione). **`id` è la chiave con cui il motore la indica**: storico, mantenuti, finestre in
attesa, l'azione che la usa. **Ricariche, usi, cariche e contatori sono dell'abilità, non dell'istanza (D86)**: la
loro chiave è `chiave_uso`, il riferimento alla definizione (`voce:<id>`), la stessa per tutte le istanze che il
combattente ha di quell'abilità. Il nome serve solo al registro. Ciò che non è un'istanza
(l'attacco base, l'attacco di un'evocazione, le passive di talenti e titoli finché non sono voci) non ha `id` e ha per
chiave il suo nome dentro lo scontro: `kid`. Dentro una meccanica del catalogo ogni entità è un riferimento
(`voce:<id>`): il motore non confronta mai nomi di abilità del catalogo, e nel registro scrive i nomi (`nome_status`,
`nome_risorsa`, `nome_citata`). Il grado con cui un'abilità viene usata (paradigma, D10) arriva con l'azione, in
`uso`: {grado, efficacia, note[], sfere{id della sfera: grado} (D63), attivi[id di definizione] (D84, D112: le
abilità in uso nell'azione con tutti i loro antenati: l'abilità usata, i nodi scelti nel paradigma e le loro catene),
valori {stat, calcolo, tetti} (le statistiche di combattimento di chi agisce **con le righe delle abilità passive
la cui condizione d'uso è vera in questa azione**; manca se non ce ne sono)}, e resta con
ciò che dura (finestra di reazione, canalizzazione, mantenuto, bomba, trappola).
**Abilità passive (D112).** Un'abilità passiva è un'abilità del catalogo che il combattente possiede, da qualunque
fonte venga (un titolo, la razza, una specializzazione, il Master): il motore non chiede mai da dove. **Quando
agisce lo dice la sua condizione**, e il motore la legge in un punto solo (`vale`):
- gli **inneschi** dei suoi effetti (sempre, al lancio, a inizio turno, quando vieni colpito, quando colpisci…);
- la **condizione d'uso**, `vale_usando` = {abilita_id, nome} oppure None: «usando quell'abilità o un suo
  discendente». È vera solo mentre chi la possiede compie un'azione e quell'abilità è fra quelle in uso
  (`Ctx.agisce`, `attivi`). Senza condizione d'uso la passiva vale sempre: anche quando chi la possiede viene
  colpito nel turno di un altro (un contrattacco), a inizio turno, con l'attacco base. L'attacco base non usa
  nessuna abilità: con lui valgono solo le passive senza condizione d'uso. Fuori dalle proprie azioni la condizione
  d'uso è falsa. L'azione comprende ciò che crea: un effetto mantenuto, una canalizzazione, una bomba, una
  trappola riaprono la stessa azione, con l'uso che hanno tenuto.
Che cosa una passiva che vale aggiunge a un'azione: i suoi effetti «al lancio» (sugli stessi bersagli), i suoi
rider, i suoi effetti «dopo un'abilità»; e le sue righe `modificatori` sul **costo** dell'azione (`costo_di`) e
sull'**intensità di uno status** che l'azione applica (`add_status`). Lo status nato così porta il suo numero già
cambiato, per chiunque lo riceva: non ricorda da quale abilità passiva viene.
**I comportamenti** (salta il turno, silenzio, riflesso, scudo…: `catalogo.COMPORTAMENTI`) sono di un'abilità
passiva, e il motore li legge **in un punto solo** (`statuses(c, flag)`, `has`), da due parti che non si contano mai
due volte (D112, pacchetto E):
- dagli **status** che il combattente ha addosso: `mod` dell'istanza = {flag: True oppure l'elenco degli id delle
  abilità della condizione d'uso}, con `valore` e stack dell'istanza (li prepara app/status.py, `mod_di`). È la via
  di ciò che uno status concede, per un personaggio e per una creatura (che non ha abilità del catalogo);
- dalle sue **abilità passive** avute da ogni altra fonte (un titolo, un talento, la classe, la razza, una
  specializzazione, il Master): `ab["comportamenti"]` = {flags, valore}, che `statuses` mostra nella forma di uno
  status (`come_status`), senza metterlo fra gli status. Una passiva avuta per uno status non li porta: li ha già
  lo status.
Consumare lo scudo o il salvavita di una passiva è **un uso di quella passiva** (D119, §13.1 del piano di D113): la
fa ricaricare come dice la sua meccanica (`segna_uso`), e torna intero quando ha di nuovo un uso.
In tutti e due i casi **vale la condizione d'uso della passiva**: un comportamento «usando Scudo» c'è solo mentre il
combattente agisce usando Scudo (`in_uso`: l'azione in corso, che `Ctx` tiene scritta sul combattente in `_attivi`
per la durata dell'azione e toglie all'uscita; non si salva mai).
`antenati` = le definizioni da cui l'abilità deriva
(D64: una specializzazione è anche la disciplina madre, per chi la cita). Le ricariche: `cooldown{chiave: turni}` per
quelle in turni e `ricarica_lunga{chiave: secondi}` per quelle in tempo di gioco (D73), che a fine turno perdono i
secondi di un turno e che chi salva lo scontro riporta sul personaggio (app/ricariche.py). `usi_ricarica{chiave: n}`
= gli usi già fatti di un'abilità **nella ricarica che sta scorrendo** (D96): la ricarica parte al primo uso fatto
con tutti gli usi disponibili, gli altri restano disponibili mentre scorre, e quando finisce tornano tutti (il conto
sparisce con lei). Quanti sono lo dice la funzione unica dei modificatori (`usi_per_ricarica`): 1 senza un
modificatore che lo dichiari; `ab["usi_ricarica"]` = {mods} porta quelli che lo scontro non ricalcola da solo.
Ricariche e usi sono del combattente, per chiave: restano nello stato anche se perde l'abilità (D97).

Tiri: ogni passo aleatorio ha una chiave ("colpo:<bers>", "danno:<percorso>:<bers>", …). Il valore arriva da
`tiri` (dado fisico del tavolo), altrimenti da `rng` (tiro del server). In anteprima si risolve due volte su copie
(tutti i tiri al minimo e al massimo, colpi sempre a segno, niente critici) per mostrare l'intervallo.
"""
from __future__ import annotations

import copy
import math
import random
from contextlib import contextmanager
from typing import Any, Mapping

from . import calcolo
from . import catalogo as catalogo_voci
from . import status as ST
from . import tipi_danno as TD
from . import applicazione as AP
from .models import _CAMPI_VISIONE, _GRADI_VISIONE
from .mech import STAT_COMBATTIMENTO, STAT_DIFESE
from .mech import BASE_POTENZA, GRADO_SFERA, STATISTICA, SU_OGGETTO, VOCE_GUADAGNO, Mech, cd_lunga, cd_secondi, pct_potenza, probabilita_di
from .mech import ricarica_di, tutti_gli_effetti, usi_al_giorno
from .rules import FLAG_FASCIA, backlash_esito, backlash_registro, costo_sul_grado, testo_effetto_fascia
from .rules import durata_circa, fattore_grado, fmt_dec, potenza_esito, regen_gain, regen_step, turno_secondi
from .rules import ATTACCHI, DISTANZE, regola, soglia_colpire, tetti as rules_tetti

def con_tetto() -> frozenset[str]:
    """Le derivate che hanno un tetto (D69; critico e blocco nel seme): dal catalogo delle derivate (D412)."""
    return frozenset(rules_tetti())

HOSTILE_OPS = {"danno", "danno_e_cura", "status_applica", "stat_mod", "sposta", "interrompi", "dispel", "risorsa",
               "ruba_buff", "cd_mod", "esegui_sotto", "doma", "rivela", "status_consuma"}
MAX_CHAIN = 5
LOG_MAX = 300
STORICO_MAX = 60


# Le tre risorse di sistema (elenco chiuso, D9): il motore le tiene nei campi del combattente e vi si riferisce
# direttamente. Ogni altra risorsa sta in `risorse`, per id.
CAMPI_SISTEMA = {"HP": "hp", "MP": "mp", "SP": "sp"}


class EngineError(Exception):
    """Azione non valida: il messaggio è per l'utente."""


def num(x: Any) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return 0.0
    return v if math.isfinite(v) else 0.0


def rnd(x: float) -> int:
    return int(math.floor(x + 0.5))


def fmt(x: float) -> str:
    return f"{rnd(x):,}".replace(",", ".")


def _con_segno(x: float) -> str:
    """Un numero con il segno e i suoi decimali, all'italiana: «+30,2», «−1510»."""
    v = num(x)
    return ("−" if v < 0 else "+") + fmt_dec(abs(v), 2)


def fmt_res(x: float) -> str:
    """Il valore attuale di una risorsa come si mostra (D54): per difetto, 99,6 → 99. Ciò che si legge è sempre ciò
    che si può spendere; il valore resta esatto (D38)."""
    return f"{math.floor(num(x) + 1e-9):,}".replace(",", ".")


def nascosti(*sts) -> bool:
    """Fra questi status ce n'è uno che il giocatore non deve vedere (D53)?"""
    return any(x.get("nascosto") for x in sts if x)


# ---------- Contesto di risoluzione ----------

class Ctx:
    def __init__(self, state: dict, tiri: dict | None, rng: random.Random | None, mode: str = "real",
                 contrari: frozenset[str] = frozenset()):
        self.s = state
        self.tiri = {str(k): v for k, v in (tiri or {}).items()}
        self.rng = rng
        self.mode = mode  # real | min | max
        self.contrari = contrari  # solo nelle stime: i tiri (per chiave) che vanno al contrario del solito (`atteso`)
        self.used: dict[str, float] = {}
        self.a_mano: list[str] = []  # i tiri presi da `tiri` (dati a mano) invece che fatti dal server, in ordine
        # D552: i tiri dell'azione che il Master ha annullato, riusati se la stessa azione si ripete (non sono a mano)
        self.riusa: dict[str, float] = {}
        self.riusati: list[str] = []
        self.requests: list[dict] = []
        self.steps: list[str] = []
        # D354: i passi che nominano un valore di un altro combattente: {indice in `steps`: {di, campo, alt}} (`passi`)
        self.steps_vista: dict[int, dict] = {}
        self.queue: list[tuple] = []
        self.fired: set = set()
        self.depth = 0
        self.agiti = 0  # D642: quanti effetti hanno agito fin qui (`innesco`: uno scatto senza effetto non è un uso)
        self.hit: dict[str, bool] = {}
        self.lontani: set[tuple[str, str]] = set()  # D725: (chi agisce, chi riceve) già detti fuori portata
        # 5961: chi era già a terra quando l'azione è cominciata: sceglierlo si rifiuta. Chi cade dopo no
        self.gia_a_terra: set[str] = set()
        self.last_damage = 0.0
        self.overkill = 0.0
        self.consumati = 0
        self.turni_mantenuto = 0
        self.totals: dict[str, dict] = {}  # per anteprima: {bers: {danno, cura, scudo}}
        self.window: dict | None = None  # finestra di reazione in corso (reagisci)
        # D724: chi gli effetti dell'azione raggiungono, (lato dell'effetto, id); None = non si segna (`passa_effetti`)
        self.raggiunti: list[tuple[str, str]] | None = None
        self.percorso = ""  # quello degli effetti propri dell'azione: non dei loro figli né di ciò che si aggiunge
        self.nascosto = False  # D53: ciò che si scrive ora nel registro riguarda uno status nascosto (solo Master)
        # D55: l'abilità i cui effetti si stanno applicando, cioè l'origine di uno status: {istanza, voce} per id
        # (vuoti per ciò che non è un'istanza del catalogo). None = nessuna abilità
        self.abilita: dict | None = None
        self.oggetto: str | None = None  # D714: la copia su cui si usa l'abilità (chiave in `state["oggetti"]`)
        self.chiave_abilita = ""  # D124: la chiave nello scontro (`kid`) dell'abilità i cui effetti si applicano
        # D125: se non è None, gli effetti raggiungono solo questi combattenti (chi entra a scontro iniziato)
        self.solo: set | None = None
        # D112: {id del combattente: l'azione che sta compiendo} = {attivi (le definizioni in uso con i loro
        # antenati), istanza (l'istanza dell'abilità usata)}: `contesto_azione`. Chi non è qui **non sta agendo**:
        # di lui valgono solo le abilità passive senza condizione d'uso
        self.azione: dict[str, dict] = {}
        # {id del combattente: {stat, calcolo, tetti}} = le sue statistiche di combattimento per l'azione in corso,
        # con le righe delle abilità passive la cui condizione d'uso è vera (le prepara chi prepara l'azione)
        self.valori: dict[str, dict] = {}
        # D391: i backlash calcolati in questa risoluzione, uno per lancio: [{attore, abilita, …registro}]
        self.backlash: list[dict] = []
        # D506: l'id di chi colpisce «per stordire» in questa azione: un suo colpo che porterebbe a 0 lascia il
        # bersaglio a 0, vivo, con lo status di base del flag `privo_di_sensi` (vuoto = nessuno)
        self.stordire = ""

    def valori_di(self, c: dict) -> dict | None:
        """Le statistiche di combattimento di `c` per l'azione in corso (D112); None = quelle di sempre."""
        return self.valori.get(c.get("id"))

    @contextmanager
    def agisce(self, c: dict, ab: dict | None, uso: dict | None = None):
        """**`c` sta agendo con l'abilità `ab`** (D112): per la durata del blocco le sue abilità passive con una
        condizione d'uso valgono se l'abilità che indicano è in uso (`vale`), e valgono i valori di chi agisce
        calcolati per l'azione (`valori_di`). `uso` = ciò che il paradigma ha detto all'azione ({attivi, valori…});
        senza, quello dell'abilità (`_uso`). Vale per l'azione e per **tutto ciò che l'azione crea**: chi riprende un
        effetto mantenuto, una canalizzazione, una bomba o una trappola riapre il blocco con l'uso che l'effetto ha
        tenuto. All'uscita torna tutto com'era: fuori dalle proprie azioni la condizione d'uso è falsa.
        **D216**: un'immunità che comincia a valere adesso (quella di una passiva con la condizione d'uso) toglie lo
        status già addosso e i suoi derivati, come ogni immunità (D203): `togli_per_immunita`."""
        cid = c.get("id")
        prima_a, prima_v = self.azione.get(cid), self.valori.get(cid)
        uso = uso if uso is not None else (ab or {}).get("_uso")
        self.azione[cid] = contesto_azione(ab, uso)
        if (uso or {}).get("valori"):
            self.valori[cid] = dict(uso["valori"])
        else:
            self.valori.pop(cid, None)
        self.specchia()
        togli_per_immunita(self, c)
        try:
            yield
        finally:
            for tab, prima in ((self.azione, prima_a), (self.valori, prima_v)):
                if prima is None:
                    tab.pop(cid, None)
                else:
                    tab[cid] = prima
            self.specchia()

    def specchia(self) -> None:
        """Scrive su ogni combattente l'azione che sta compiendo (`_attivi` = le definizioni in uso), e la toglie a
        chi non sta agendo: è da lì che `statuses`, `has` e `stat` leggono la condizione d'uso di un comportamento
        o di una riga, senza che ogni chiamata debba portarsi dietro il contesto (`in_uso`). Va richiamata ogni
        volta che `azione` cambia. Fuori da un'azione nessun combattente ha `_attivi`: non arriva mai a chi salva."""
        for cid, c in (self.s.get("combattenti") or {}).items():
            a = self.azione.get(cid)
            if a is None:
                c.pop("_attivi", None)
            else:
                c["_attivi"] = sorted(a.get("attivi") or ())

    def accoda(self, evento: str, di: str, altro: str, vita: tuple[float, float] | None = None) -> None:
        """Mette in coda un evento per chi ascolta (`drain`), **con l'azione in corso in quel momento** (D112): quando
        l'evento verrà servito, chi stava agendo sta ancora agendo, e chi no, no. `vita` (solo `soglia_hp`) = la vita
        in % prima e dopo il danno: dice quali soglie quel danno ha attraversato (`risponde`)."""
        self.queue.append((evento, di, altro, dict(self.azione), dict(self.valori), vita))

    # Tiro d100: successo se valore ≤ soglia
    def check(self, key: str, label: str, soglia: float, want: bool = True, *, di: dict | None = None,
              campo: str = "difese", alt: str | None = None) -> bool:
        """`di` = il combattente di cui la soglia dice un valore (D354): chi non ne vede `campo` legge `alt` al posto
        dell'etichetta, senza la soglia (`richieste`)."""
        soglia = max(0.0, min(100.0, soglia))
        self._req(key, "d100", label, 1, 100, soglia)
        if di is not None:
            r = next(r for r in self.requests if r["key"] == key)
            r.setdefault("_vista", {"di": di["id"], "campo": campo, "alt": alt or label})
        if self.mode != "real":
            return want != (key in self.contrari)
        v = self._value(key, 1, 100)
        return v <= soglia

    def value(self, key: str, label: str, lo: float, hi: float) -> float:
        lo, hi = (lo, hi) if lo <= hi else (hi, lo)
        if lo != hi:  # un valore fisso non è un tiro
            self._req(key, "valore", label, lo, hi, None)
        if self.mode == "min":
            return lo
        if self.mode == "max":
            return hi
        if lo == hi:
            return lo
        return self._value(key, lo, hi)

    def _req(self, key, kind, label, lo, hi, soglia):
        if not any(r["key"] == key for r in self.requests):
            self.requests.append({"key": key, "tipo": kind, "label": label, "min": rnd(lo), "max": rnd(hi),
                                  "soglia": None if soglia is None else rnd(soglia)})

    def _value(self, key, lo, hi) -> float:
        if key in self.tiri:
            v = num(self.tiri[key])
            v = max(lo, min(hi, v))
            if key not in self.a_mano:
                self.a_mano.append(key)
        elif key in self.riusa:  # D552: lo stesso dado dell'azione annullata
            v = max(lo, min(hi, num(self.riusa[key])))
            if key not in self.riusati:
                self.riusati.append(key)
        else:
            r = self.rng or random.Random()
            v = r.randint(int(math.ceil(lo)), int(math.floor(hi))) if hi - lo >= 1 else lo
        self.used[key] = v
        return v

    def segna_a_mano(self):
        """Una riga del registro con i tiri dati a mano (i dadi del tavolo) invece che fatti dal server, perché si veda
        quali risultati vengono dal tavolo (regola `dadi_del_tavolo`, app/regole.py)."""
        if not self.a_mano:
            return
        # D354: il nome del tiro senza la soglia che dice un valore del bersaglio (la riga la leggono tutti)
        nomi = {r["key"]: (r.get("_vista") or {}).get("alt") or r["label"] for r in self.requests}
        self.log("Tiri dati a mano: " + ", ".join(f"{nomi.get(k) or 'tiro'} {fmt(self.used[k])}"
                                                 for k in self.a_mano if k in self.used) + ".", "avviso")

    def segna_tiri(self):
        """D555: una riga del registro con i d100 che il server ha tirato in quest'azione, perché chi gioca li possa
        rileggere. Come `segna_a_mano`: il nome del tiro senza la soglia che dice un valore del bersaglio (D354)."""
        d100 = [r for r in self.requests if r["tipo"] == "d100" and r["key"] in self.used
                and r["key"] not in self.a_mano]
        if not d100:
            return
        self.log("Dadi: " + ", ".join(f"{(r.get('_vista') or {}).get('alt') or r['label']} {fmt(self.used[r['key']])}"
                                       for r in d100) + ".", "tiro")

    def log(self, text: str, kind: str = "azione", per: str | None = None, vita: dict | None = None,
            riserva: dict | None = None):
        """Una riga del registro. `per` = chi la legge quando nomina uno status nascosto (D53): "master" oppure
        "giocatori" (la stessa notizia senza il nome); vuoto = tutti. `public` toglie a ognuno le righe dell'altro.
        `vita` = il combattente di cui la riga dice la vita (D354): la riga finisce con «HP n.» e porta `v` = {di,
        coda, hp, max}; chi non vede esatta la vita di quel combattente legge la riga senza la coda, con lo stato a
        parole se ne vede il minimo (`testo_riga`). Di un bersaglio «a voce» (`vita_nascosta`) la vita non si scrive.
        `riserva` = {di: [id dei combattenti], campo, alt}: la riga dice un `campo` di quei combattenti; chi non lo
        vede esatto per tutti legge `alt` (la stessa notizia senza i valori; niente, se `alt` è vuoto)."""
        reg = self.s.setdefault("registro", [])
        per = per or ("master" if self.nascosto else None)
        riga = {"r": self.s.get("round", 1), "t": text, "k": kind, **({"per": per} if per else {})}
        if vita is not None:
            coda = f" HP {fmt_res(vita['hp'])}."
            if not vita.get("vita_nascosta"):
                riga["t"] = text + coda
                riga["v"] = {"di": vita["id"], "coda": coda, "hp": num(vita["hp"]), "max": num(vita.get("hp_max"))}
        if riserva:
            riga["ris"] = {"di": list(riserva["di"]), "campo": riserva["campo"], "alt": riserva["alt"]}
        reg.append(riga)
        del reg[:-LOG_MAX]

    def log_status(self, sts, pieno: str, pubblico: str | None, kind: str = "status"):
        """Una riga che nomina degli status: se fra questi ce n'è uno nascosto (D53) la riga piena è solo per il
        Master e i giocatori leggono `pubblico` (niente, se è vuoto)."""
        if not nascosti(*sts):
            return self.log(pieno, kind)
        self.log(pieno, kind, "master")
        if pubblico:
            self.log(pubblico, kind, "giocatori")

    def log_nomi(self, sts, prima: str, dopo: str, kind: str = "status", senza: str | None = None):
        """Una riga che elenca dei nomi di status (`prima` + nomi + `dopo`): i giocatori leggono solo i nomi di quelli
        che vedono (D53); se non ne vedono nessuno leggono `senza`, oppure niente."""
        tutti = ", ".join(x["nome"] for x in sts)
        visibili = [x["nome"] for x in sts if not x.get("nascosto")]
        self.log_status(sts, prima + tutti + dopo, prima + ", ".join(visibili) + dopo if visibili else senza, kind)

    def step(self, text: str, *, di: dict | None = None, campo: str = "difese", alt: str | None = None):
        """Un passo del calcolo. `di` = il combattente di cui il passo dice un valore (D354): chi non ne vede `campo`
        legge `alt` (il passo senza numeri; niente, se `alt` è vuoto)."""
        if di is not None:
            self.steps_vista[len(self.steps)] = {"di": di["id"], "campo": campo, "alt": alt or ""}
        self.steps.append(text)

    def tot(self, cid: str, k: str, v: float):
        d = self.totals.setdefault(cid, {})
        d[k] = d.get(k, 0) + v


# ---------- Accesso ai combattenti ----------

def C(s: dict, cid: str) -> dict:
    c = (s.get("combattenti") or {}).get(cid)
    if c is None:
        raise EngineError("Combattente non trovato.")
    return c


def alive(s: dict) -> list[dict]:
    """Chi è nello scontro e in piedi: non inerme e non uscito (D126, `esce`)."""
    return [c for c in s["combattenti"].values() if c.get("vivo", True) and not c.get("uscito")]


def enemies_of(s: dict, c: dict) -> list[dict]:
    return [x for x in alive(s) if x["lato"] != c["lato"]]


def allies_of(s: dict, c: dict) -> list[dict]:
    return [x for x in alive(s) if x["lato"] == c["lato"]]


def in_uso(c: dict):
    """Le definizioni in uso nell'azione che il combattente sta compiendo (D112), o None se non sta agendo: ciò che
    `Ctx.specchia` gli ha scritto addosso. È con questo che si legge una condizione d'uso (`vale_con`)."""
    return c.get("_attivi")


def porta(c: dict, x: dict, flag: str) -> bool:
    """**L'istanza `x` (uno status di `c`, o una sua passiva vista come status) dà a `c` quel comportamento adesso?**
    `x["mod"][flag]` è vero o falso: un comportamento proprio di uno status non ha una condizione d'uso (D113), e
    quella di una passiva la guarda già `come_status`. Un flag che non c'è, no."""
    return bool((x.get("mod") or {}).get(flag))


# I comportamenti che un uso **consuma** (D119, §13.1 del piano di D113): lo scudo quando è esaurito, il salvavita
# quando salva. Sono parole del motore, non contenuti: consumarne uno di un'abilità passiva è un uso di quella passiva
# (`segna_uso`), che la fa ricaricare come dice la sua meccanica.
SI_CONSUMANO = ("scudo", "salvavita")


def disponibile(c: dict, ab: dict, s: dict | None = None) -> bool:
    """**L'abilità passiva `ab` ha ancora un uso adesso?** (§13.1): sì se la sua ricarica non scorre o le restano usi
    per ricarica (D96), e se non ha finito gli usi per scontro o per giorno della sua meccanica. Una passiva senza
    ricarica né usi scritti ne ha sempre. Gli usi per ricarica si contano come per ogni abilità (`usi_disponibili`):
    quelli che arrivano con l'abilità e, con lo stato dello scontro `s`, quelli che uno status addosso aggiunge dal
    vivo (D86, al posto del limite della scelta 2564)."""
    ku = chiave_uso(ab)
    if in_ricarica(c, ku) and usi_disponibili(s, c, ab) <= 0:
        return False
    m = mech_of(ab) if (ab.get("mech") or ab.get("_m")) else None
    return not (m and m.usi and not usi_al_giorno(m) and int((c.get("usi") or {}).get(ku, 0)) >= m.usi.n)


def pronta(ctx: "Ctx", c: dict, ab: dict, m: Mech) -> bool:
    """**L'innesco di `ab` può scattare adesso?** (D642) Un'abilità passiva, finché ha un uso (`disponibile`). Un'abilità
    attiva che ascolta mentre è mantenuta sì: il suo uso lo ha già speso lanciandola."""
    return m.tipo != "passiva" or disponibile(c, ab, ctx.s)


@contextmanager
def innesco(ctx: "Ctx", c: dict, ab: dict, m: Mech):
    """**Uno scatto di `ab` è un uso della passiva** (D642, come lo scudo e il salvavita: `spendi`), se dentro il blocco
    almeno un effetto ha agito: senza un bersaglio valido, con la condizione falsa o con il dado della probabilità
    fallito l'uso resta. Una passiva senza ricarica né usi scritti non conta nulla. Fuori da uno scontro strutturato
    gli usi «per scontro» non si contano: non c'è uno scontro, e il tempo che passa deve dare lo stesso risultato
    comunque lo si divida."""
    prima = ctx.agiti
    try:
        yield
    finally:
        if m.tipo == "passiva" and ctx.agiti > prima and (ricarica_di(m).valore or m.usi and ctx.s.get("strutturato")):
            segna_uso(ctx, c, ab, m)


def come_status(c: dict, ab: dict, s: dict | None = None) -> dict | None:
    """**I comportamenti di un'abilità passiva che `c` possiede, nella forma di uno status** (D112, pacchetto E): è
    così che `statuses` li dà a chi li legge, senza un secondo percorso per ogni comportamento. Non è uno status:
    non sta in `c["status"]`, non si dissolve, non si salva, non ha durata né fonte. None se l'abilità non porta
    comportamenti o se la sua condizione d'uso non è vera adesso.
    `valore` = l'intensità con cui la fonte concede l'abilità. **Ciò che un comportamento consuma (§13.1, al posto
    della scelta 2411):** consumare lo scudo (esaurirlo) o il salvavita (salvare) è un uso della passiva, che la fa
    ricaricare come dice la sua meccanica (`segna_uso`). Mentre la passiva non ha usi disponibili (`disponibile`) lo
    scudo e il salvavita non ci sono; gli altri suoi comportamenti sì. Lo scudo assorbito in parte resta scritto sul
    combattente (`passive_spese`, per abilità) finché non si esaurisce; quando si esaurisce, o quando la ricarica
    finisce, torna intero. Senza ricarica scritta, quindi, torna intero subito dopo ogni uso."""
    comp = ab.get("comportamenti") or {}
    flags = [f for f in comp.get("flags") or () if f in ST.MODIFICATORI]
    if not flags or not vale_con(in_uso(c), ab):
        return None
    if any(f in SI_CONSUMANO for f in flags) and not disponibile(c, ab, s):
        flags = [f for f in flags if f not in SI_CONSUMANO]
    spese = (c.get("passive_spese") or {}).get(chiave_uso(ab)) or {}
    valore = num(comp.get("valore"))
    if "scudo" in flags:
        if valore - num(spese.get("scudo")) <= 0:
            flags.remove("scudo")
        elif flags == ["scudo"]:  # lo scudo che resta; con altri comportamenti il numero è il loro, intero
            valore -= num(spese.get("scudo"))
    if not flags:
        return None
    # D121: il dato dei comportamenti sta sull'abilità (i tipi di danno di una resistenza, le statistiche…): un
    # comportamento che lo chiede arriva qui solo con il suo dato (app/uso.py), mai «per ogni tipo»
    return {"nome": ab.get("nome") or "", "polarita": "buono", "stack": 1, "turni": 0, "valore": valore, "stat": "",
            "fonte": "", "mod": {f: True for f in flags}, "dispellabile": False, "negativo": False,
            "status_id": None, "durata_s": None, "passiva": chiave_uso(ab), "dati": dict(comp.get("dati") or {})}


def spendi(ctx: "Ctx", c: dict, x: dict, flag: str, quanto: float = 1) -> None:
    """Il comportamento `flag` di una passiva (`come_status`) è stato consumato di `quanto` (§13.1). Uno scudo
    assorbito in parte resta scritto (`passive_spese`). Uno scudo esaurito o un salvavita che salva è **un uso della
    passiva** (`segna_uso`): ciò che ha consumato si azzera, e torna quando la passiva ha di nuovo un uso. Uno status
    vero (non una passiva) si consuma sulla sua istanza: qui non c'è nulla da fare. **Un effetto aggiunto** (D120)
    si consuma sull'istanza che lo porta: lo scudo che resta si scrive lì, e uno scudo esaurito o un salvavita che
    salva se ne va (l'istanza resta)."""
    if x.get("_aggiunta") is not None:
        ospite, a = x["_aggiunta"]
        a["valore"] = num(x.get("valore"))
        if flag == "salvavita" or (flag == "scudo" and num(a["valore"]) <= 0):
            ospite["aggiunte"] = [y for y in ospite.get("aggiunte") or [] if y is not a]
        return
    ku = x.get("passiva")
    if ku is None:
        return
    ab = next((a for a in c.get("abilita") or [] if a.get("comportamenti") and chiave_uso(a) == ku), None)
    suoi = c.setdefault("passive_spese", {}).setdefault(ku, {})
    suoi[flag] = num(suoi.get(flag)) + quanto
    intero = num(((ab or {}).get("comportamenti") or {}).get("valore"))
    if flag == "scudo" and num(x.get("valore")) > 0 and num(suoi[flag]) < intero:
        return  # non ancora esaurito: non è un uso
    suoi.pop(flag, None)
    if not suoi:
        c["passive_spese"].pop(ku, None)
    if ab is not None and (ab.get("mech") or ab.get("_m")):
        segna_uso(ctx, c, ab, mech_of(ab))


def statuses(c: dict, mod: str | None = None, s: dict | None = None) -> list[dict]:
    """Senza `mod`: gli status che il combattente ha addosso. Con `mod` (un comportamento o un flag di `mod`):
    **tutto ciò che glielo dà adesso**, da qualunque fonte (D112): gli status addosso che lo portano e le sue
    abilità passive che lo portano (`come_status`), ognuno solo se la sua condizione d'uso è vera (`porta`), e gli
    **effetti aggiunti** alle istanze addosso (D120, `aggiunte_di`). `s` = lo stato dello scontro: chi consuma un
    comportamento (lo scudo, il salvavita) lo passa, così gli usi di una passiva contano anche quelli che uno status
    aggiunge dal vivo (D86)."""
    out = c.get("status") or []
    if mod:
        out = [x for x in out if porta(c, x, mod)] + [x for x in aggiunte_di(c) if porta(c, x, mod)]
        for ab in c.get("abilita") or []:
            if mod in ((ab.get("comportamenti") or {}).get("flags") or ()):
                x = come_status(c, ab, s)
                if x is not None and x["mod"].get(mod):
                    out.append(x)
    return out


def aggiunta(tab: dict, status_id: int, valore: float) -> dict:
    """**Un effetto aggiunto** (D120) come lo porta un'istanza nello stato: lo status di cui porta ciò che fa da sé
    (`status_id`), l'intensità decisa alla nascita (`valore`), e dalla definizione di quello status i comportamenti
    (`mod`, come `status.mod_di`), il segno (`negativo`) e il tipo di danno predefinito (`stat`). Lo compongono il
    motore quando lo status nasce e chi porta nello stato le istanze salvate (app/status_istanze.py)."""
    d = ST.definizione(tab, status_id)
    return {"status_id": status_id, "valore": valore, "nome": d.get("nome") or str(status_id), "mod": ST.mod_di(d),
            "negativo": "valore_negativo" in (d.get("flags") or ()), "stat": d.get("tipo") or ""}


def aggiunte_di(c: dict) -> list[dict]:
    """**Ciò che le istanze addosso a `c` portano in più** (D120), nella forma di uno status: il nome dell'istanza,
    i suoi stack, la sua durata e chi l'ha causata; l'intensità, i comportamenti e il tipo dell'effetto aggiunto. Non
    è uno status: non sta in `c["status"]`, non si dissolve né si salva da solo, e finisce con l'istanza che lo porta.
    `_aggiunta` = (l'istanza, l'effetto): serve solo a `spendi`, e non esce mai dal motore."""
    out = []
    for x in c.get("status") or []:
        for a in x.get("aggiunte") or []:
            out.append({"nome": x.get("nome") or "", "polarita": x.get("polarita") or "buono",
                        "stack": x.get("stack", 1), "turni": x.get("turni", 0), "valore": a.get("valore", 0),
                        "stat": a.get("stat") or "", "fonte": x.get("fonte") or "", "mod": dict(a.get("mod") or {}),
                        "dispellabile": False, "negativo": bool(a.get("negativo")), "status_id": a.get("status_id"),
                        "durata_s": x.get("durata_s"), **({"nascosto": True} if x.get("nascosto") else {}),
                        "_aggiunta": (x, a)})
    return out


def catalogo(s: dict) -> dict:
    """Gli status del catalogo così come lo scontro li conosce (app/status.py, `per_scontro`)."""
    return s.get("catalogo_status") or {}


def portati(s: dict, c: dict, rif) -> list[dict]:
    """Gli status che il combattente ha addosso e che sono lo status indicato da `rif` (ciò che una meccanica scrive:
    un nome, o un id) oppure ne derivano. Un riferimento che non è nel catalogo indica un'etichetta: vale per le
    istanze che si mostrano con quel testo."""
    tab = catalogo(s)
    sid = ST.risolvi(tab, rif)
    if sid is None:
        return [x for x in c.get("status") or [] if x.get("nome") == rif]
    return [x for x in c.get("status") or [] if ST.e_un(tab, x.get("status_id"), sid)]


def togli(s: dict, c: dict, rif) -> list[dict]:
    """Toglie dal combattente gli status indicati da `rif` (vedi `portati`) e li restituisce."""
    via = portati(s, c, rif)
    return remove_status(c, lambda x: any(x is v for v in via))


def di_base(s: dict, flag: str) -> int:
    """Lo status che il motore applica da solo per un suo effetto (scudo, salvavita, legame…): quello di base del flag."""
    sid = (catalogo(s).get("base") or {}).get(flag)
    if sid is None:
        raise EngineError(f"Nel catalogo manca lo status di base per «{flag}».")
    return sid


def has(c: dict, mod: str) -> bool:
    return bool(statuses(c, mod))


# D4, D41: il comportamento «immune agli status indicati». Il suo dato (D121) è una lista di status per id, sull'abilità
IMMUNITA = catalogo_voci.IMMUNITA


def immunita_di(c: dict) -> list[int]:
    """**Gli status a cui il combattente è immune adesso** (D4, D41), per id: il dato del comportamento «immunità»
    delle sue abilità passive, da qualunque fonte vengano (un titolo, la razza, uno status che concede la passiva…),
    ognuna solo se la sua condizione d'uso è vera adesso (`vale_con`). Senza il dato il comportamento non c'è (D121)."""
    out: list[int] = []
    for ab in c.get("abilita") or []:
        comp = ab.get("comportamenti") or {}
        if IMMUNITA in (comp.get("flags") or ()) and vale_con(in_uso(c), ab):
            out += [i for i in (comp.get("dati") or {}).get(IMMUNITA) or () if isinstance(i, int)]
    return out


def passiva_con(c: dict, comportamento: str) -> bool:
    """Il combattente ha adesso un'abilità passiva con quel comportamento senza dato, che non è di uno status (D378:
    «comanda le evocazioni»), con la sua condizione d'uso vera: come `immunita_di`, da qualunque fonte venga."""
    return any(comportamento in ((ab.get("comportamenti") or {}).get("flags") or ()) and vale_con(in_uso(c), ab)
               for ab in c.get("abilita") or [])


def immune_allo_status(s: dict, c: dict, sid) -> bool:
    """Il combattente è immune allo status `sid`? Sì se è immune a lui o a uno status da cui deriva: l'immunità segue
    la derivazione (D4), con l'unica funzione che la risale (`status.immune`)."""
    imm = immunita_di(c)
    return bool(imm) and ST.immune(catalogo(s), sid, imm)


def togli_per_immunita(ctx: "Ctx", c: dict) -> list[dict]:
    """**Gli status addosso a cui il combattente è immune adesso si tolgono, con i loro derivati** (D203, D216): la
    domanda è `immune_allo_status`, con la condizione d'uso che vale in questo momento. Uno status posseduto come
    tratto resta finché si ha la sua fonte (D217): l'immunità ne ferma gli effetti. Ritorna quelli tolti."""
    via = [x for x in c.get("status") or [] if x.get("status_id") is not None and x.get("tratto") is None
           and immune_allo_status(ctx.s, c, x["status_id"])]
    if via:
        remove_status(c, lambda x: any(x is v for v in via))
        ctx.log_nomi(via, f"{c['nome']} ora è immune: finisce ", ".")
    return via


def immune_al_danno(s: dict, c: dict, tipo: str) -> bool:
    """Il combattente è immune a un danno di tipo `tipo`? Sì se è immune allo status che lo infligge, o a uno status
    da cui quello deriva (D41: il danno di «Veleno forte» è anche danno da Veleno). Decide l'unica funzione della
    copertura (`tipi_danno.coperto`, D121): il danno puro non lo copre nessuna immunità."""
    imm = immunita_di(c)
    return bool(imm) and any(TD.coperto(tipi_danno(s), TD.rif_voce(i), tipo, resistenza=True) for i in imm)


def modificatori_vivi(s: dict | None, c: dict) -> list[dict]:
    """I modificatori che gli status addosso al combattente gli danno **adesso** (passo 8), letti dallo stato: è ciò
    che cambia durante lo scontro, a ogni status applicato o scaduto. Due origini, con le stesse funzioni che usa la
    scheda (app/calcolo.py):
    - le righe di `modificatore` della definizione dello status (proprie ed ereditate: viaggiano con il catalogo
      nello stato), con gli stack e l'intensità dell'istanza;
    - lo status «Modifica» (flag `stat_mod`): è l'istanza a dire quale statistica di combattimento cambia e di quanto.
    L'ordine di attivazione è quello in cui gli status sono arrivati sul combattente.
    **Una riga la cui passiva ha una condizione d'uso la porta in `condizione`** (D112): chi legge l'elenco decide se
    vale (`vivi_con`). Lo status «Modifica» concesso con una condizione d'uso c'è solo mentre `c` agisce così."""
    tab = catalogo(s) if s else {}
    out: list[dict] = []
    for i, x in enumerate(c.get("status") or []):
        righe = ST.definizione(tab, x.get("status_id")).get("modificatori") if tab else None
        if righe:
            fatti = calcolo.da_status(righe, nome=x.get("nome") or "status", status_id=x.get("status_id"),
                                      stack=x.get("stack"), valore=x.get("valore"), ordine=["", i], istanza=x.get("istanza"))
            for r, m in zip(righe, fatti):  # D112: la condizione d'uso della passiva che porta la riga
                if r.get("condizione"):
                    m["condizione"] = r["condizione"]
                if r.get("status_id") is not None:  # l'intensità di uno status: quale
                    m["status_id"] = r["status_id"]
            out += fatti
        if porta(c, x, "stat_mod") and x.get("stat"):
            out += calcolo.da_modifica(nome=x.get("nome") or "Modifica", status_id=x.get("status_id"),
                                       valore=x.get("valore"), derivata=str(x["stat"]), ordine=["", i],
                                       istanza=x.get("istanza"))
        for a in x.get("aggiunte") or []:  # D120: ciò che l'istanza porta in più, con la sua intensità
            righe = ST.definizione(tab, a.get("status_id")).get("modificatori") if tab else None
            if righe:
                out += calcolo.da_status(righe, nome=x.get("nome") or "status", status_id=a.get("status_id"),
                                         stack=x.get("stack"), valore=a.get("valore"), ordine=["", i],
                                         istanza=x.get("istanza"))
    return out


def vivi_con(s: dict | None, c: dict, attivi) -> list[dict]:
    """I modificatori vivi di `c` **che valgono con quelle definizioni in uso** (`attivi`; None = non sta agendo):
    una riga con una condizione d'uso non vera non c'è (`calcolo.condizione_vera`, la regola di ogni passiva). Una
    riga contro un'etichetta (D477) non c'è: vale solo davanti a un bersaglio, e la legge `contro_di`."""
    return [m for m in modificatori_vivi(s, c)
            if not m.get("contro") and calcolo.condizione_vera(m.get("condizione"), attivi or ())]


def etichette_portate(s: dict | None, c: dict) -> set:
    """**Le etichette che il combattente porta adesso** (D477): quelle della sua specie o della sua razza (`etichette`,
    scritte quando entra nello scontro) e quelle degli status che ha addosso, dal catalogo dello scontro
    (`etichette_status`, con le ereditate)."""
    per_status = (catalogo(s).get("etichette_status") or {}) if s else {}
    out = set(c.get("etichette") or [])
    for x in c.get("status") or []:
        out |= set(per_status.get(str(x.get("status_id")), []))
    return out


def contro_di(ctx: "Ctx", src: dict, tgt: dict, key: str) -> list[dict]:
    """**I modificatori di `src` su quel valore che valgono contro `tgt`** (D477: «+10% contro i non-morti»): le righe
    con un'etichetta delle sue abilità passive che valgono adesso (`vale`, la condizione d'uso) e quelle degli status
    che ha addosso, se `tgt` porta l'etichetta. Si applicano sopra il valore di chi agisce (`danno_di`)."""
    tag = etichette_portate(ctx.s, tgt)
    if not tag:
        return []
    righe = [m for ab in src.get("abilita") or [] if ab.get("contro") and vale(ctx, src, ab) for m in ab["contro"]]
    attivi = (ctx.azione.get(src.get("id")) or {}).get("attivi")
    righe += [m for m in modificatori_vivi(ctx.s, src)
              if m.get("contro") and calcolo.condizione_vera(m.get("condizione"), attivi or ())]
    return [m for m in calcolo.per_derivata(righe, key) if calcolo.contro_vera(m["contro"], tag)]


def stat(c: dict, key: str, s: dict | None = None, valori: dict | None = None, in_piu: float = 0) -> float:
    """Una statistica di combattimento del combattente (precisione, evasione, difesa…), dalla **funzione unica** di
    calcolo (app/calcolo.py; D17, D25). `c["stat"][key]` è il valore com'è sulla scheda, senza ciò che gli status
    fanno a quel valore; qui si aggiungono i modificatori vivi (`modificatori_vivi`). Se la scheda aveva già dei
    modificatori su quel valore (`c["calcolo"][key]` = {base, mods}), il calcolo riparte dalla base con tutti insieme:
    le percentuali si sommano una volta sola e un `imposta` attivo scarta quello passivo.
    `s` = lo stato dello scontro (porta il catalogo degli status); senza, valgono solo gli status «Modifica».
    **Il tetto** (D69: critico e blocco) è l'ultimo passo anche qui: `c["tetti"][key]` è quello che vale per il
    combattente, calcolato dalla scheda; ciò che uno status aggiunge dal vivo non lo supera. Un combattente senza
    scheda (un PNG, una creatura) ha il tetto per la stessa via, calcolato dal vivo (`tetto_di`, D69).
    `valori` (D112) = {stat, calcolo, tetti} di chi agisce **per l'azione in corso**: gli stessi tre dati, calcolati
    con le righe delle abilità passive la cui condizione d'uso è vera (`Ctx.valori_di`). Senza, valgono quelli del
    combattente, dove quelle righe tacciono.
    `in_piu` (D117) = ciò che si somma al valore **prima del tetto**: il Bonus Fortuna e il bonus al critico di un
    effetto, sul tiro del critico. Il tetto resta l'ultimo passo (D69)."""
    if key == "evasione" and has(c, "immobilizzato"):
        return 0.0
    da = valori if valori and key in (valori.get("stat") or {}) else c
    vivi = calcolo.per_derivata(vivi_con(s, c, in_uso(c)), key)
    fermo = num((da.get("stat") or {}).get(key))
    if not vivi and not in_piu and da.get("tetti") is not None:  # il valore della scheda, già entro il tetto
        return fermo
    fissi = (da.get("calcolo") or {}).get(key)
    if fissi:
        v = calcolo.calcola(fissi.get("base"), [*(fissi.get("mods") or []), *vivi])["valore"]
    else:
        v = calcolo.calcola(fermo, vivi)["valore"] if vivi else fermo
    v += num(in_piu)
    tetto = tetto_di(s, c, da, key)
    return min(v, num(tetto)) if tetto is not None else v


def tetto_di(s: dict | None, c: dict, da: dict, key: str) -> float | None:
    """**Il tetto che vale per il combattente** (D69) su quella derivata, None se non ne ha uno. Per ogni combattente
    viene dalla stessa funzione (`rules.tetti`, `rules.tetto_esito`): per un PG è già calcolato dalla scheda
    (`tetti`, con le righe delle sue passive e dei suoi status sul parametro); per chi non arriva da una scheda (un
    PNG, una creatura, un'evocazione) si calcola qui, con le righe sul parametro che gli status addosso gli danno."""
    if da.get("tetti") is not None:
        return da["tetti"].get(key)
    if key not in con_tetto():
        return None
    return tetti_vivi(s, c).get(key)


def tetti_vivi(s: dict | None, c: dict) -> dict[str, float]:
    """I tetti di un combattente senza scheda (D69): il valore dichiarato, cambiato dalle righe sul parametro `tetto`
    che gli status addosso gli danno adesso (`vivi_con`, con la sua azione in corso)."""
    return rules_tetti(vivi_con(s, c, in_uso(c)))


def bonus_fortuna(ctx: "Ctx", c: dict) -> float:
    """**Il Bonus Fortuna di chi agisce** (D117), con il segno: si somma al suo tiro per colpire e al suo tiro del
    critico. È un valore della scheda come gli altri (`stat`, con ciò che gli status gli fanno dal vivo); 0 per chi
    non ha la Fortuna (creature e PNG senza scheda)."""
    return stat(c, "bonusFortuna", ctx.s, ctx.valori_di(c))


def hp_pct(c: dict) -> float:
    mx = num(c.get("hp_max")) or 1
    return num(c.get("hp")) / mx * 100


def risorsa_di(s: dict, c: dict, codice: str) -> tuple[dict, str, str] | None:
    """L'unico punto in cui il motore trova la risorsa di un combattente indicata dal codice di una meccanica
    (costo o azione «risorsa»). Ritorna (dove sta, chiave del valore attuale, chiave del massimo); None se il
    combattente non la possiede. Il codice diventa un id con la tabella `codici_risorse` dello stato."""
    vid = TD.voce_di(codice)
    if vid is not None:  # un riferimento (meccaniche del catalogo): la tabella dello stato dice di quale codice è
        codice = next((k for k, v in (s.get("codici_risorse") or {}).items() if v == vid), "")
    codice = str(codice or "").upper()
    campo = CAMPI_SISTEMA.get(codice)
    if campo:
        return c, campo, f"{campo}_max"
    rid = (s.get("codici_risorse") or {}).get(codice)
    e = (c.get("risorse") or {}).get(str(rid)) if rid is not None else None
    return (e, "att", "max") if e is not None else None


def dove(c: dict, e: dict) -> tuple[dict, str, str]:
    """Dove sta il valore di una risorsa posseduta (voce di `c["risorse"]`)."""
    return (c, e["campo"], f"{e['campo']}_max") if e.get("campo") else (e, "att", "max")


def risorsa_att(s: dict, c: dict, codice: str) -> float:
    r = risorsa_di(s, c, codice)
    return num(r[0].get(r[1])) if r else 0.0


def risorsa_togli(s: dict, c: dict, codice: str, quanto: float) -> None:
    r = risorsa_di(s, c, codice)
    if r:
        r[0][r[1]] = max(0.0, num(r[0].get(r[1])) - quanto)


def rigenera(c: dict, secondi: int) -> list[str]:
    """Reazione al tempo «rigenerazione» (D15, D29, D38): ogni risorsa che il combattente possiede e che ha una regola
    per il turno di scontro cambia di quanto dice la regola, mai oltre il massimo né sotto zero, con i decimali. Vale
    per PG, PNG e creature. Le regole sono quelle dei dati (calcolate da app/risorse.per_scontro) e il calcolo è lo
    stesso usato fuori dagli scontri (`rules.regen_gain` e `rules.regen_step`). Un morto non rigenera (D527)."""
    if c.get("morto"):
        return []
    for e in (c.get("risorse") or {}).values():
        g = e.get("regen")
        if not g:
            continue
        box, att, mx = dove(c, e)
        box[att] = regen_step(box.get(att), box.get(mx), regen_gain(g.get("quanto"), g.get("ogni"), secondi))[1]
    return []


def scadenze(c: dict, secondi: int) -> list[dict]:
    """Reazione al tempo «durata degli status» (D15): gli status a tempo del combattente perdono i secondi e a zero
    scadono; i perenni restano. È `status.passa`, la stessa funzione usata fuori dagli scontri. Ritorna quelli
    scaduti."""
    c["status"], scaduti = ST.passa(c.get("status") or [], secondi)
    return scaduti


# Reazioni al tempo che passa a fine turno (`turno_secondi()`, D461), nell'ordine in cui si applicano: ognuna riceve il
# combattente e i secondi, e ritorna gli status che ha fatto terminare.
REAZIONI_TURNO = [rigenera, scadenze]


def alla_scadenza(ctx: "Ctx", c: dict, scaduti: list[dict]) -> list[dict]:
    """**«Alla scadenza applica» (D113 §6, D131)**: per gli status di `c` appena scaduti per durata (`scadenze`), le
    applicazioni che la definizione dice (`status.alla_scadenza`, lo stesso calcolo in uno scontro e fuori: anche
    `status_istanze` passa di qui) arrivano sullo stesso combattente, applicate come ogni status (`add_status`): con la
    loro durata (a tempo, meno il tempo passato oltre la scadenza; perenne; finché l'origine lo mantiene), i loro stack
    e la loro intensità. La probabilità sotto il 100% è un tiro (`Ctx.check`). **L'origine** dello status che arriva è
    quella dello status scaduto (D131: chi l'ha causato e con quale abilità), e chi lo mantiene è quell'origine. Uno
    status scaduto nascosto (D53) dà uno status nascosto.
    Ritorna [{status_id, nome, durata_s, finche_origine, stack, valore, da, nascosto}] di ciò che è arrivato."""
    out = []

    def riesce(da: int, nuovo: int, p: float) -> bool:
        return ctx.check(f"scadenza:{c['id']}:{da}:{nuovo}",
                         f"Alla scadenza: {ST.definizione(catalogo(ctx.s), nuovo).get('nome') or nuovo} su "
                         f"{c['nome']} ({fmt(p)}%)", p)
    for x in ST.alla_scadenza(catalogo(ctx.s), scaduti, c.get("status") or [], riesce=riesce):
        st = add_status(ctx, c, c, x["status_id"], stack=x["stack"], valore=x["valore"], durata_s=x["secondi"] or 0,
                        nascosto=x["nascosto"] or None, finche_origine=x["finche_origine"], da=x["origine"])
        if st is not None:
            out.append({"status_id": x["status_id"], "nome": st["nome"], "durata_s": x["secondi"],
                        "finche_origine": bool(st.get("finche_origine")), "stack": x["stack"], "valore": x["valore"],
                        "da": x["da"], "nascosto": bool(st.get("nascosto"))})
    return out


def mantenitore(s: dict, da: Mapping) -> dict | None:
    """**Chi mantiene** lo status che prende il posto di un'istanza (D131 con D124): l'origine di quell'istanza, come
    `finche_origine` = {cb, chi, chiave}. Il portatore salvato (`chi`) viene da ciò che l'istanza ricorda (D55); il
    combattente (`cb`) è chi l'ha causata, se è in questo scontro. None = nessuna origine da cui farlo mantenere."""
    cs = s.get("combattenti") or {}
    fo = da.get("finche_origine") or {}
    chi = da.get("usata_da") or ({"pg_id": da["usata_da_pg"]} if da.get("usata_da_pg") is not None else None) \
        or fo.get("chi") or (ST.portatore_di(cs[da["fonte"]]) if da.get("fonte") in cs else None) or {}
    cb = da.get("fonte") if da.get("fonte") in cs else fo.get("cb") if fo.get("cb") in cs else \
        next((k for k, x in cs.items() if chi and ST.portatore_di(x) == chi), None)
    if not chi and cb is None:
        return None
    return {"cb": cb, "chi": chi, "chiave": fo.get("chiave") or ""}


def kid(ab: dict) -> str:
    """La chiave di un'abilità dentro lo scontro: il suo `id` se viene dal catalogo, altrimenti il nome (attacco base,
    evocazioni, passive di talenti e titoli)."""
    return str(ab["id"]) if ab.get("id") is not None else str(ab.get("nome") or "")


def chiave_uso(ab: dict) -> str:
    """**La chiave di ciò che si conta sull'uso di un'abilità** (D86): ricarica, usi, cariche, contatori. È
    dell'abilità, non dell'istanza: tutte le istanze della stessa abilità hanno la stessa chiave, il riferimento alla
    definizione (`voce:<id>`). Ciò che non è un'istanza del catalogo (l'attacco base, un'evocazione) ha la sua
    chiave di sempre (`kid`). L'uso di un oggetto (`oggetto_istanza_id`, D166) esegue un'abilità del catalogo: conta
    sulla stessa chiave di quell'abilità. Un incantesimo improvvisato conta sulla sua idea (`chiave_idea`: sfere ed
    effetti, prova «Regole» del 05/12, T1)."""
    if ab.get("chiave_idea"):
        return str(ab["chiave_idea"])
    if ab.get("abilita_id") is not None and (ab.get("istanza_id") is not None
                                             or ab.get("oggetto_istanza_id") is not None):
        return TD.rif_voce(ab["abilita_id"])
    return kid(ab)


def usi_per_ricarica(s: dict | None, c: dict, ab: dict) -> int:
    """**Quante volte il combattente usa quell'abilità per ricarica** (D86), dalla funzione unica dei
    modificatori (`calcolo.usi_per_ricarica`): 1, finché un modificatore non lo cambia. Quelli che lo scontro non
    ricalcola (le passive) arrivano con l'abilità (`ab["usi_ricarica"]["mods"]`); quelli degli status addosso si
    leggono qui dallo stato, dal vivo. Una riga con una condizione d'uso vale se è vera con ciò che è in uso: al
    lancio, anche i nodi scelti (D527: «usando» una sfera vale per un incantesimo lanciato con un suo nodo)."""
    aid, attivi = ab.get("abilita_id"), attivi_di(ab)
    fissi = [m for m in (ab.get("usi_ricarica") or {}).get("mods") or []
             if calcolo.condizione_vera(m.get("condizione"), attivi)]
    vivi = calcolo.per_usi_ricarica(vivi_con(s, c, attivi), aid)  # si leggono usando quell'abilità (2331)
    usi = calcolo.usi_per_ricarica([*fissi, *vivi])["usi"]
    al_giorno = usi_al_giorno(mech_of(ab)) if (ab.get("mech") or ab.get("_m")) else 0  # D532: la base sono i suoi
    return max(1, al_giorno + usi - calcolo.usi_per_ricarica_base()) if al_giorno else usi


def in_ricarica(c: dict, ku: str) -> bool:
    """La ricarica con quella chiave d'uso sta scorrendo per il combattente? A turni oppure lunga (D73)."""
    return int(num((c.get("cooldown") or {}).get(ku))) > 0 or num((c.get("ricarica_lunga") or {}).get(ku)) > 0


def usi_disponibili(s: dict | None, c: dict, ab: dict) -> int:
    """**Quanti usi di quell'abilità restano adesso al combattente** (D96): tutti se la ricarica non scorre,
    altrimenti quelli non ancora spesi da quando è partita."""
    ku = chiave_uso(ab)
    return calcolo.usi_disponibili((c.get("usi_ricarica") or {}).get(ku), usi_per_ricarica(s, c, ab), in_ricarica(c, ku))


def _ricarica_finita(c: dict, ku: str) -> None:
    """La ricarica con quella chiave è finita: gli usi tornano tutti (D96), cioè il conto sparisce con lei, e ciò che
    i comportamenti di quella passiva avevano consumato torna intero (§13.1)."""
    (c.get("usi_ricarica") or {}).pop(ku, None)
    (c.get("passive_spese") or {}).pop(ku, None)


def ability(c: dict, rif) -> dict | None:
    """L'abilità del combattente con quella chiave (`kid`). Un'abilità del catalogo si trova solo con il suo id, mai
    con il nome; ciò che non ha id si trova con il nome, senza badare alle maiuscole."""
    rif = str(rif or "")
    for a in c.get("abilita") or []:
        if a.get("id") is not None and str(a["id"]) == rif:
            return a
    key = rif.strip().lower()
    return next((a for a in c.get("abilita") or [] if a.get("id") is None and a.get("nome", "").strip().lower() == key),
                None) if key else None


def con_uso(ab: dict | None, uso: dict | None) -> dict | None:
    """L'abilità con il grado scelto all'uso (paradigma, D10): `uso` = {grado, efficacia, note[], sfere, attivi}.
    Senza, resta com'è (con il grado nelle sfere del paradigma predefinito, se chi l'ha preparata lo ha indicato)."""
    if ab is None or not uso:
        return ab
    return {**ab, **{k: uso[k] for k in ("grado", "efficacia") if uso.get(k) is not None},
            **({"gradi_sfere": dict(uso["sfere"])} if uso.get("sfere") is not None else {}), "_uso": dict(uso)}


def uso_di(ab: dict) -> dict | None:
    """Ciò che dell'uso resta con un effetto che dura (senza le note, già scritte nel registro). **L'azione comprende
    ciò che crea (D112)**: restano quindi anche le abilità in uso (`attivi`) e i valori di chi agisce calcolati per
    l'azione (`valori`), così nei turni dopo un effetto mantenuto, una canalizzazione, una bomba o una trappola
    valgono come al lancio. I valori non escono mai verso un client (`senza_valori`). D395: resta anche `lancio`,
    quanto dell'incantesimo va dopo il backlash (una canalizzazione ridotta resta ridotta)."""
    u = ab.get("_uso")
    return {k: u[k] for k in ("grado", "efficacia", "sfere", "attivi", "valori", "lancio", "scarto_fattore")
            if u.get(k) is not None} if u else None


def grado_sfera(ab: dict | None, rif) -> float:
    """**Il grado nella sfera** per le formule che lo citano (D63): quello del paradigma scelto al lancio per la sfera
    indicata (`voce:<id>`); senza indicazione, quello dell'unica sfera dell'incantesimo. 0 se chi lancia non ha
    studiato la sfera o se l'abilità non ha sfere."""
    gradi = (ab or {}).get("gradi_sfere") or {}
    vid = TD.voce_di(rif)
    if vid is None:
        return num(next(iter(gradi.values()))) if len(gradi) == 1 else 0.0
    return num(gradi.get(str(vid)))


def statistica_di(ab: dict | None, rif) -> float:
    """**La statistica di chi usa** per le formule che la leggono (D193): il totale che chi ha preparato l'abilità ha
    letto dalla scheda (`ab["statistiche"]` = {id della statistica: totale}, app/uso.py). 0 se chi usa non la ha (una
    creatura non ha statistiche), come la Fede di chi non crede (D16)."""
    vid = TD.voce_di(rif)
    return num(((ab or {}).get("statistiche") or {}).get(str(vid))) if vid is not None else 0.0


def punti_del_guadagno(f, g: float) -> float:
    """La forza che una voce del guadagno che vale `g` dà con la formula `f` (D634): 1 per ogni `ogni` interi, mai sotto
    `min` e, con un `max`, mai sopra."""
    v = max(num(f.min), float(math.floor(round(num(g) / num(f.ogni), 9))))
    return min(num(f.max), v) if num(f.max) else v


def prossimo_punto(f, g: float) -> float | None:
    """A quanto deve arrivare la voce perché la forza salga di uno; vuoto se è già al tetto."""
    v = punti_del_guadagno(f, g)
    return None if num(f.max) and v >= num(f.max) else (v + 1) * num(f.ogni)


def forza_del_guadagno(ctx: Ctx, f, ab: dict | None, label: str) -> float:
    """**La forza che viene da una voce del guadagno di chi usa** (D611, D634): 1 per ogni `ogni` interi della voce, mai
    sotto `min` e, con un `max`, mai sopra. Il valore della voce lo porta l'abilità (`ab["guadagni"]` = {id: valore},
    app/uso.py), come le statistiche di D193. Una voce non definita, o che chi usa non ha, dà 0."""
    vid = TD.voce_di(f.voce)
    g = ((ab or {}).get("guadagni") or {}).get(str(vid)) if vid is not None else None
    if g is None or num(f.ogni) <= 0:
        ctx.step(f"{label}: la voce del guadagno non è definita, forza 0")
        return 0.0
    v = punti_del_guadagno(f, g)
    ctx.step(f"{label}: 1 ogni {fmt(f.ogni)} di {fmt(num(g))} = {fmt(v)}")
    return v


def con_miracolo(passiva: dict, m: Mech, in_uso: dict | None) -> dict:
    """**La passiva `passiva` che aggiunge i suoi effetti all'azione compiuta con `in_uso`** (D112), pronta per
    `run_effects`. Se l'abilità in uso è un miracolo (porta la sua potenza), l'effetto aggiunto può avere come base la
    potenza di quel miracolo (D199): la passiva la legge da `_miracolo`. È la sola via, per gli effetti «al lancio»,
    i rider e gli effetti «dopo un'abilità»."""
    out = {**passiva, "_m": m}
    if (in_uso or {}).get("potenza") is not None:
        out["_miracolo"] = {k: in_uso.get(k) for k in ("nome", "potenza", "grado", "abilita_id", "istanza_id")}
    return out


def voci_di(ab: dict | None) -> list:
    """La definizione dell'abilità e quelle da cui deriva (D64): per ciò che una meccanica cita vale l'abilità
    richiesta e ogni sua specializzazione."""
    ab = ab or {}
    return [v for v in [ab.get("abilita_id"), *(ab.get("antenati") or [])] if v is not None]


def attivi_di(ab: dict | None, uso: dict | None = None) -> frozenset:
    """**Le definizioni in uso** in un'azione compiuta con l'abilità `ab` (D112): quelle dette dal paradigma
    (`uso["attivi"]`: l'abilità usata, i nodi scelti e tutti i loro antenati); senza un paradigma, l'abilità e le
    definizioni da cui deriva (`voci_di`). Ciò che non è un'abilità del catalogo (l'attacco base, l'abilità di una
    creatura) non mette in uso nulla. `uso` = quello dell'azione; senza, quello che l'abilità porta (`_uso`).
    (Un uso salvato prima di D112 porta `esclusi` e non `attivi`: si ignora, e vale la catena dell'abilità.)"""
    uso = uso if uso is not None else (ab or {}).get("_uso")
    detti = (uso or {}).get("attivi")
    return frozenset(detti) if detti is not None else frozenset(voci_di(ab))


def contesto_azione(ab: dict | None, uso: dict | None) -> dict:
    """L'azione che un combattente sta compiendo (D112): {attivi, istanza}. `attivi` = le definizioni in uso
    (`attivi_di`); `istanza` = l'istanza dell'abilità usata, None per ciò che non è del catalogo."""
    return {"attivi": attivi_di(ab, uso), "istanza": (ab or {}).get("istanza_id")}


def vale_con(attivi, ab: dict) -> bool:
    """La condizione d'uso dell'abilità `ab` è vera con quelle definizioni in uso? (`calcolo.condizione_vera`, la
    stessa regola della scheda.) `attivi` None = chi la possiede non sta agendo. Un'abilità senza condizione d'uso
    vale sempre."""
    return calcolo.condizione_vera(ab.get("vale_usando"), attivi if attivi is not None else ())


def vale(ctx: "Ctx | None", chi: dict, ab: dict) -> bool:
    """**L'abilità `ab` di `chi` vale adesso?** (D112). È l'unico punto del motore che lo decide, per ogni abilità e
    per ogni cosa che fa: effetti a evento, effetti «sempre», effetti aggiunti a un'azione, rider, righe sul costo
    e sull'intensità di uno status.
    - Senza una condizione d'uso (`vale_usando` vuoto): sempre. Anche quando `chi` viene colpito, inizia il turno,
      usa l'attacco base, o lo scontro comincia.
    - Con «usando l'abilità X o un suo discendente»: solo mentre `chi` sta compiendo un'azione (`Ctx.agisce`) e X è
      fra le abilità in uso. Fuori dalle sue azioni no.
    Non chiede da quale fonte l'abilità viene."""
    azione = ctx.azione.get(chi.get("id")) if ctx is not None else None
    return vale_con(azione.get("attivi") if azione is not None else None, ab)


def id_risorsa(s: dict | None, codice) -> int | None:
    """L'id della risorsa indicata dal codice di una meccanica (un codice, o un riferimento `voce:<id>`)."""
    vid = TD.voce_di(codice)
    if vid is not None:
        return vid
    return ((s or {}).get("codici_risorse") or {}).get(str(codice or "").upper())


def modificatori_azione(s: dict | None, c: dict, attivi) -> list[dict]:
    """I modificatori di `c` che **si leggono solo durante un'azione** (D112: il costo, l'intensità di uno status
    applicato; D391: i punti di rischio di backlash), per un'azione con quelle definizioni in uso (`attivi`; None =
    non sta agendo):
    - le righe `modificatori` delle sue abilità passive che valgono (`vale_con`);
    - quelle che gli status addosso gli danno, dal vivo (`modificatori_vivi`), con la stessa condizione se la portano.
    Chi chiama sceglie le righe del suo valore (`calcolo.per_costo`, `calcolo.per_intensita_status`)."""
    out: list[dict] = []
    for ab in c.get("abilita") or []:
        if ab.get("modificatori") and vale_con(attivi, ab):
            out += ab["modificatori"]
    vivi = [m for m in modificatori_vivi(s, c)
            if m.get("bersaglio_tipo") in (calcolo.COSTO, calcolo.INTENSITA_STATUS, calcolo.RISCHIO_BACKLASH,
                                           calcolo.TEMPO_LANCIO)]
    out += [m for m in calcolo.nel_contesto(vivi, attivi if attivi is not None else ()) if not m.get("tace")]
    return [{k: v for k, v in m.items() if k != "tace"} for m in out]


def costo_di(s: dict | None, c: dict, ab: dict, k, attivi=None) -> float:
    """**Quanto costa a `c` quel costo dell'abilità `ab`** (D112): il valore scritto nella meccanica, cambiato dai
    modificatori sul costo che valgono usando `ab` (`modificatori_azione`), con la funzione unica (`calcolo.costo`):
    mai sotto zero. Vale per i costi in una risorsa (al lancio e a turno); stack e cariche non sono un costo in una
    risorsa e restano come sono. `attivi` = le definizioni in uso; senza, quelle dell'abilità (`attivi_di`).
    **D395**: un costo al lancio parte dal valore scritto × il fattore del grado che il paradigma ha calcolato
    (`_uso.costo_fattore`: il Mana si paga sul grado, non sul livello richiesto); poi i modificatori."""
    if k.risorsa in ("stack", "cariche"):
        return k.valore
    base = k.valore
    if k.per == "lancio":  # D395: il costo al lancio si paga sul grado (`uso.paradigma`, `costo_fattore`)
        base = costo_sul_grado(k.valore, (ab.get("_uso") or {}).get("costo_fattore"))
    mods = calcolo.per_costo(modificatori_azione(s, c, attivi if attivi is not None else attivi_di(ab)),
                             id_risorsa(s, k.risorsa))
    return calcolo.costo(base, mods)["valore"] if mods else base


def effetti_aggiunti(ctx: "Ctx", actor: dict, ab: dict, chosen: list[str], roll_hit: bool) -> None:
    """**Gli effetti «al lancio» delle abilità passive che valgono in questa azione si aggiungono all'azione** (D112),
    sugli stessi bersagli: «usando Scudo, applica Spine 10%» scatta lanciando Scudo o un suo discendente. Vale per
    ogni passiva di `actor` la cui condizione è vera adesso (`vale`): con una condizione d'uso, nelle azioni compiute
    con quell'abilità; senza, in ogni sua azione. Uno status che nasce di qui ricorda la passiva come origine (D55)."""
    for other in actor.get("abilita") or []:
        om = mech_of(other)
        if om.tipo != "passiva" or kid(other) == kid(ab) or not vale(ctx, actor, other):
            continue
        effs = [e for e in om.effetti if e.trigger.evento == "al_lancio"]
        if effs and pronta(ctx, actor, other, om):
            ctx.log(f"{other['nome']}: effetto aggiunto a {ab['nome']}.", "trigger")
            with innesco(ctx, actor, other, om):
                run_effects(ctx, actor, effs, chosen, con_miracolo(other, om, ab), "agg." + kid(other), roll_hit)


def passa_effetti(ctx: "Ctx", actor: dict, ab: dict, m: Mech, chosen: list[str]) -> None:
    """**Ciò che i materiali di un'opera passano a chi il suo uso ha raggiunto** (D724): il fungo nella zuppa agisce su chi la
    mangia, quello sulla freccia su chi viene colpito. Chi è mancato non riceve niente. Se l'uso agisce sia su altri sia su chi lo
    fa, vale per gli altri. **Nessuno lo sa prima**: l'anteprima tace, e i passi e i tiri non lo dicono; il registro lo dice al
    Master, e a tutti dice soltanto che cosa succede."""
    raggiunti, ctx.raggiunti = ctx.raggiunti, None
    passa = (_oggetto_usato(actor, ab, m) or {}).get("passa")
    if raggiunti is None or not passa:
        return
    if not m.effetti:  # un uso che da sé non fa niente
        raggiunti = [("qualsiasi", x) for x in chosen] or [("se", actor["id"])]
    chi = list(dict.fromkeys(t for lato, t in raggiunti if lato != "se")) or list(dict.fromkeys(t for _, t in raggiunti))
    detto = len(ctx.steps), len(ctx.requests)
    for x in passa:
        effs = [e.model_copy(update={"bersaglio": e.bersaglio.model_copy(update={"forma": "singolo", "lato": "qualsiasi"})})
                for e in mech_of(x).effetti if e.trigger.evento == "al_lancio" and e.bersaglio.lato not in ("pet", SU_OGGETTO)]
        for t in (ctx.s["combattenti"].get(i) for i in chi):
            if t is None or not t.get("vivo", True):
                continue
            ctx.log(f"«{ab['nome']}» passa «{x['nome']}» a {t['nome']}: viene dai suoi materiali.", "trigger", "master")
            run_effects(ctx, actor, effs, [t["id"]], {**x, "_m": mech_of(x)}, f"passa.{kid(x)}", False, ev_target=t)
    del ctx.steps[detto[0]:]
    del ctx.requests[detto[1]:]
    ctx.steps_vista = {i: v for i, v in ctx.steps_vista.items() if i < detto[0]}


def senza_valori(w: dict) -> dict:
    """Ciò che dura (una finestra in attesa, un effetto mantenuto) come lo riceve un client: senza i valori di chi
    agisce calcolati per l'azione (D100, `uso.valori`). Servono solo al motore per riprendere l'azione, e portano i
    modificatori con i loro nomi, che per uno status nascosto legge solo il Master (D53): come `calcolo` sul
    combattente, non escono."""
    uso = w.get("uso")
    if isinstance(uso, dict) and "valori" in uso:
        return {**w, "uso": {k: v for k, v in uso.items() if k != "valori"}}
    return w


finestra_pubblica = senza_valori


ORIGINE_IGNOTA = {"istanza": None, "voce": None}


def origine_di(ab: dict | None) -> dict:
    """L'origine che uno status ricorda quando nasce dagli effetti di un'abilità (D55): l'istanza e la definizione,
    per id. Vuote per ciò che non è un'istanza del catalogo."""
    return {"istanza": (ab or {}).get("istanza_id"), "voce": (ab or {}).get("abilita_id")}


def _tag(t) -> str:
    return str(t or "").lstrip("#").strip().lower()


def etichetta_di(s: dict, t) -> str:
    """Come il motore confronta un'etichetta (D368): il suo riferimento `voce:<id>` (minuscolo). Un'etichetta scritta
    con il nome (l'«Arma» dell'attacco base, una meccanica fuori dal catalogo, uno scontro salvato prima) diventa
    il riferimento dell'etichetta del catalogo con quel nome o altro nome, se c'è (`catalogo_status.etichette`,
    `etichette.per_scontro`); altrimenti resta il nome, come prima."""
    x = _tag(t)
    if TD.voce_di(x) is None and x:
        vid = (catalogo(s).get("etichette") or {}).get(catalogo_voci.norm(x))
        if vid is not None:
            return TD.rif_voce(vid)
    return x


def etichette_di(s: dict, testi) -> set[str]:
    """Le etichette di una meccanica come il motore le confronta (`etichetta_di`)."""
    return {etichetta_di(s, t) for t in testi or ()}


def cita(rif, chiave: str, voce, etichette) -> bool:
    """Ciò che una meccanica cita (`rif`: «dopo quale abilità», combo, fusione) è l'abilità con quella chiave e
    quella definizione, o una delle sue etichette? Nel catalogo `rif` è `voce:<id>` (un'abilità, oppure una sfera
    usata come etichetta) o `#etichetta`; fuori dal catalogo è il nome di sempre. `voce` = la definizione
    dell'abilità, oppure l'elenco con quelle da cui deriva (`voci_di`, D64: chi cita «Spada» trova anche «Spada:
    Iaido»; chi cita «Spada: Iaido» non trova «Spada»)."""
    r = str(rif or "").strip()
    if not r:
        return False
    if r.startswith("#"):
        return _tag(r) in etichette
    vid = TD.voce_di(r)
    if vid is not None:
        voci = voce if isinstance(voce, (list, tuple, set)) else [voce]
        return vid in [v for v in voci if v is not None] or r.lower() in etichette
    return r.lower() == str(chiave or "").lower() or _tag(r) in etichette


def nome_status(s: dict, rif) -> str:
    """Come si scrive nel registro lo status indicato da una meccanica (un riferimento o un nome)."""
    tab = catalogo(s)
    return ST.definizione(tab, ST.risolvi(tab, rif)).get("nome") or str(rif or "")


def nome_risorsa(s: dict, c: dict, rif) -> str:
    """Come si scrive nel registro la risorsa indicata da una meccanica (un riferimento o un codice): il suo codice."""
    vid = TD.voce_di(rif)
    if vid is None:
        return str(rif or "").upper()
    e = (c.get("risorse") or {}).get(str(vid))
    if e:
        return str(e.get("codice") or e.get("nome") or "risorsa")
    return next((k for k, v in (s.get("codici_risorse") or {}).items() if v == vid), "risorsa")


def nome_voce(ab: dict | None, rif) -> str:
    """Come si scrive nel registro ciò che una meccanica indica per riferimento (la statistica modificata, la specie
    evocata): il nome che chi ha preparato l'abilità ha letto dal catalogo (`citate`). Ciò che non è un riferimento
    (una statistica di combattimento, il nome scritto in una meccanica fuori dal catalogo) si scrive com'è."""
    r = str(rif or "")
    return str(((ab or {}).get("citate") or {}).get(r) or r)


def nome_citata(ab: dict | None, rif, c: dict | None = None) -> str:
    """Come si scrive nel registro un'abilità citata da una meccanica: il nome che chi ha preparato l'abilità ha letto
    dal catalogo (`citate`), o quello dell'abilità del combattente con quella definizione."""
    r = str(rif or "")
    nome = ((ab or {}).get("citate") or {}).get(r)
    if nome:
        return str(nome)
    vid = TD.voce_di(r.lstrip("#"))
    if vid is not None and c is not None:
        a = next((x for x in c.get("abilita") or [] if x.get("abilita_id") == vid), None)
        if a:
            return str(a["nome"])
    return r if vid is None else "un'abilità"


def mech_of(a: dict) -> Mech:
    m = a.get("_m")
    if m is None:
        m = Mech.model_validate(a["mech"])
    return m


def tags(a: dict) -> set[str]:
    return {_tag(t) for t in mech_of(a).etichette}


def history(c: dict, ev: str, entro: int, rnow: int, ab: str = "") -> list[dict]:
    out = []
    for h in c.get("storico") or []:
        if h.get("ev") != ev:
            continue
        if entro and rnow - num(h.get("r")) > entro:
            continue
        if ab and not cita(ab, h.get("ab", ""), h.get("voce"), h.get("tags") or []):
            continue
        out.append(h)
    return out


CADUTE = "cadute"  # D450: le cadute e i rialzi dello scontro, per il racconto della sessione (app/racconto.py)
CADUTE_MAX = 500


def segna_caduta(s: dict, c: dict, ev: str, da: str | None = None) -> None:
    """**D450: chi cade e chi lo rialza**, nello stato dello scontro (`cadute`): {r, ev («a_terra» o «rialzato»), chi
    (l'id del combattente), da (chi l'ha fatto cadere o rialzato; vuoto = non si sa)}. Il registro del motore è testo e
    si accorcia; lo storico del combattente lo leggono le condizioni: questa lista la legge solo il racconto."""
    st = s.setdefault(CADUTE, [])
    st.append({"r": s.get("round", 1), "ev": ev, "chi": c["id"], **({"da": da} if da else {})})
    del st[:-CADUTE_MAX]


def remember(s: dict, c: dict, ev: str, **kw):
    st = c.setdefault("storico", [])
    st.append({"r": s.get("round", 1), "ev": ev, **kw})
    del st[:-STORICO_MAX]


# ---------- Condizioni, scaling, formule ----------

def cond_ok(ctx: Ctx, cond, src: dict, tgt: dict, ab: dict | None) -> bool:
    who = src if cond.soggetto == "se" else tgt
    t = cond.test
    if t == "ha_status":
        return bool(portati(ctx.s, who, cond.status))
    if t == "non_ha_status":
        return not portati(ctx.s, who, cond.status)
    if t == "hp_sotto":
        return hp_pct(who) < cond.valore
    if t == "hp_sopra":
        return hp_pct(who) > cond.valore
    if t == "tipo":
        return str(who.get("tipo", "")).lower() == cond.testo.lower()
    if t == "taglia":
        return str(who.get("taglia", "")).lower() == cond.testo.lower()
    if t == "stack_min":
        return sum(x["stack"] for x in portati(ctx.s, who, cond.status)) >= cond.valore
    if t == "lanci_min":
        return num((src.get("contatori") or {}).get(chiave_uso(ab) if ab else "")) >= cond.valore
    if t == "storico":
        return len(history(who, cond.testo, cond.entro, ctx.s.get("round", 1))) >= max(1, cond.valore)
    if t == "invisibile":
        return has(who, "non_bersagliabile")
    return True


def scale_pct(ctx: Ctx, scs, src: dict, tgt: dict, ab: dict | None) -> float:
    total = 0.0
    for sc in scs:
        u = 0.0
        if sc.da == "stack":
            u = sum(x["stack"] for x in portati(ctx.s, tgt, sc.status)) or \
                sum(x["stack"] for x in portati(ctx.s, src, sc.status))
        elif sc.da == "consumati":
            u = ctx.consumati
        elif sc.da == "lanci":
            u = max(0.0, num((src.get("contatori") or {}).get(chiave_uso(ab) if ab else "")) - 1)
        elif sc.da == "turni_mantenuto":
            u = ctx.turni_mantenuto
        elif sc.da == "hp_mancante_se":
            u = 100 - hp_pct(src)
        elif sc.da == "hp_mancante_bersaglio":
            u = 100 - hp_pct(tgt)
        elif sc.da == "storico":
            u = len(history(src, sc.evento, 0, ctx.s.get("round", 1)))
        elif sc.da == "grado":
            u = num(ab.get("grado")) if ab else 0
        elif sc.da == GRADO_SFERA:
            u = grado_sfera(ab, sc.sfera)
        v = sc.passo * u
        if sc.max:
            v = min(v, sc.max)
        total += v
    return total


def dice_range(expr: str) -> tuple[float, float]:
    e = expr.replace(" ", "").lower()
    if not e:
        return 0, 0
    if "d" not in e:
        return float(e), float(e)
    n, rest = e.split("d", 1)
    bonus = 0
    if "+" in rest:
        rest, b = rest.split("+", 1)
        bonus = int(b)
    elif "-" in rest:
        rest, b = rest.split("-", 1)
        bonus = -int(b)
    n, f = int(n or 1), int(rest)
    return n + bonus, n * f + bonus


def amount(ctx: Ctx, key: str, eff, src: dict, tgt: dict, ab: dict | None, label: str) -> float:
    f = eff.formula
    if f is None:
        return num(eff.azione.valore)
    b = f.base
    eff_lv = num(ab.get("efficacia") or ab.get("grado") or 1) if ab else 1
    if b == "fissa":
        lo = hi = f.min
        sf = ((ab or {}).get("_uso") or {}).get("scarto_fattore")
        if sf is not None and num(sf) < 1:
            # D436: con lo scarto anche il danno fisso si ferma, in proporzione grado / livello richiesto, minimo 1
            lo = hi = max(1.0, num(f.min) * num(sf))
            ctx.step(f"{label}: scarto, {fmt(f.min)} × {fmt_dec(num(sf), 3)} = {fmt(lo)}")
    elif b == "intervallo":
        lo, hi = f.min, f.max
    elif b == "dadi":
        lo, hi = dice_range(f.dadi)
    elif b == "incantesimo":
        lo, hi = regola("incantesimo_danno_min") * eff_lv, regola("incantesimo_danno_max") * eff_lv  # D410
    elif b == "arma":
        # D456: l'attacco di un'arma colpisce con la sua arma (il danno base dell'oggetto); ogni altra abilità con
        # l'arma di chi agisce (quella pronta, oppure la regola del suo livello)
        lo, hi = ((ab or {}).get("arma") or src.get("arma") or arma_predefinita())[:2]
    elif b == "pct_hp":
        who = src if f.di == "se" else tgt
        base = {"max": num(who.get("hp_max")), "attuale": num(who.get("hp")),
                "mancante": num(who.get("hp_max")) - num(who.get("hp"))}[f.quale]
        lo = hi = base * f.pct / 100
    elif b == "pct_danno":
        lo = hi = ctx.last_damage * f.pct / 100
    elif b == BASE_POTENZA:
        return potenza_effetto(ctx, eff, src, tgt, ab, label) * ridotto(ctx, ab, label)
    elif b == VOCE_GUADAGNO:
        return forza_del_guadagno(ctx, f, ab, label)
    else:
        lo = hi = ctx.overkill * f.pct / 100
    v = ctx.value(key, label, lo, hi)
    mult = 1.0
    if b == "incantesimo":
        mult = num(stat(src, "moltMag", ctx.s, ctx.valori_di(src))) or 1
    elif b == "arma":
        mult = num(stat(src, "moltFis", ctx.s, ctx.valori_di(src))) or 1
    if b in ("incantesimo", "arma"):
        if f.molt == STATISTICA:  # D208: la statistica di chi usa moltiplica anche sopra il molt. magico o fisico
            mult *= num(f.coeff) * statistica_di(ab, f.stat)
    elif f.molt == "efficacia":
        mult = eff_lv
    elif f.molt == GRADO_SFERA:  # D63: il grado del paradigma scelto per quella sfera; chi non l'ha studiata, 0
        mult = grado_sfera(ab, f.sfera)
    elif f.molt == STATISTICA:  # D193: coefficiente × la statistica di chi usa; chi non la ha, 0
        mult = num(f.coeff) * statistica_di(ab, f.stat)
    elif f.molt != "nessuno":
        mult = num(stat(src, f.molt, ctx.s, ctx.valori_di(src))) or 1
    chiave_molt = ("moltMag" if b == "incantesimo" else "moltFis" if b == "arma" else
                   f.molt if f.molt not in ("nessuno", "efficacia", GRADO_SFERA, STATISTICA) else None)
    contro = contro_di(ctx, src, tgt, chiave_molt) if chiave_molt and tgt is not None else []
    if contro:  # D477: il bonus contro un'etichetta del bersaglio, sopra il moltiplicatore di chi colpisce
        prima = mult
        mult = calcolo.calcola(mult, contro)["valore"]
        ctx.step(f"{label}: contro {', '.join(m['contro']['nome'] for m in contro)}, "
                 f"molt. {prima:.2f} → {mult:.2f}".replace(".", ","))
    sc = scale_pct(ctx, eff.scaling, src, tgt, ab)
    out = v * mult * (1 + sc / 100)
    ctx.step(f"{label}: {fmt(v)}" + (f" × {mult:.2f}".replace(".", ",") if mult != 1 else "")
             + (f" × (1 + {fmt(sc)}%)" if sc else "") + f" = {fmt(out)}")
    return out * ridotto(ctx, ab, label)


def lancio_di(ab: dict | None) -> float:
    """**Quanto dell'incantesimo va** dopo il backlash (D395): 1 = tutto (anche senza backlash), fra 0 e 1 = ridotto
    per quel fattore. Lo scrive `_cast` nell'uso dell'abilità (`_uso.lancio`), dalla fascia del backlash avvenuto."""
    v = ((ab or {}).get("_uso") or {}).get("lancio")
    return 1.0 if v is None else max(0.0, min(1.0, num(v)))


def ridotto(ctx: Ctx, ab: dict | None, label: str) -> float:
    """Il fattore del backlash su un numero dell'effetto (D395), con il passo che lo dice; 1 senza riduzione."""
    f = lancio_di(ab)
    if f != 1:
        ctx.step(f"{label}: backlash, ridotto × {fmt_dec(f, 2)}")
    return f


def potenza_effetto(ctx: Ctx, eff, src: dict, tgt: dict, ab: dict | None, label: str) -> float:
    """Un effetto con base `potenza` (D16, D27, D67; SCHEMA §9): `pct% × potenza`, `pct` = 100 se non indicato.
    La potenza è `(1 + c × (grado − 1)) × (a + b × Fede)` passata dalla **funzione unica** dei modificatori
    (rules.potenza_esito): `a`, `b`, `c`, la Fede di chi invoca e i modificatori che lo scontro non ricalcola
    (le abilità passive) arrivano con l'abilità (`ab["potenza"]` = {a, b, c, fede, mods}, preparato da
    app/pg_abilita.potenza_per_motore); il grado è quello con cui il miracolo viene usato (`ab["grado"]`, D62); quelli degli
    status addosso a chi invoca si leggono qui dallo stato, dal vivo (per esempio il favore, o lo sfavore, del dio:
    uno status con un modificatore sulla potenza). Nessun moltiplicatore di chi lancia, nessun requisito, nessun
    blocco: senza Fede e senza modificatori la potenza è `a`.
    Restano le scale dell'effetto (stack, grado…) e, dopo, i modificatori del bersaglio come per ogni altro effetto.
    **D199**: l'effetto che un'abilità passiva aggiunge a un miracolo in uso ha la potenza di quel miracolo
    (`ab["_miracolo"]`, `con_miracolo`): grado, Fede e modificatori sono quelli del miracolo. Una passiva che lo usa
    fuori da un miracolo non ha una potenza: l'effetto vale 0, e il registro lo dice."""
    if (ab or {}).get("potenza") is None and (ab or {}).get("_miracolo"):
        ab = ab["_miracolo"]
    elif (ab or {}).get("potenza") is None and (ab or {}).get("_m") is not None and ab["_m"].tipo == "passiva":
        ctx.log(f"{ab.get('nome') or 'La passiva'}: nessun miracolo in uso da cui prendere la potenza, l'effetto vale 0 "
                "(D199).", "avviso")
        return 0.0
    p = (ab or {}).get("potenza")
    if not isinstance(p, dict) or p.get("a") is None and p.get("b") is None:
        ctx.log(f"{(ab or {}).get('nome') or 'Il miracolo'} non ha la potenza definita nel catalogo: l'effetto vale 0.", "avviso")
        return 0.0
    a, b, fede = num(p.get("a")), num(p.get("b")), num(p.get("fede"))
    c, grado = p.get("c"), max(1.0, num((ab or {}).get("grado") or 1))
    vivi = calcolo.per_potenza(vivi_con(ctx.s, src, in_uso(src)), (ab or {}).get("abilita_id"),
                               (ab or {}).get("istanza_id"))
    esito = potenza_esito(a, b, fede, [*(p.get("mods") or []), *vivi], c=c, grado=grado)
    pot = esito["valore"]
    pct = pct_potenza(eff.formula)
    sc = scale_pct(ctx, eff.scaling, src, tgt, ab)
    out = pot * pct / 100 * (1 + sc / 100)
    fattore = fattore_grado(c, grado)
    ctx.step(f"{label}: potenza {fmt_dec(pot, 2)} ("
             + (f"grado {fmt(grado)}: × {fmt_dec(fattore, 2)}; " if fattore != 1 else "")
             + f"{fmt_dec(a)} + {fmt_dec(b)} × Fede {fmt(fede)}"
             + "".join(f"; {calcolo.nome_di(m)} {calcolo.testo_effetto(m)}" for m in esito["applicati"]) + ")"
             + (f" × {fmt(pct)}%" if pct != 100 else "") + (f" × (1 + {fmt(sc)}%)" if sc else "") + f" = {fmt(out)}")
    return out


# ---------- Danno, cura, morte ----------

def tipi_danno(s: dict) -> dict:
    """I tipi di danno del catalogo così come lo scontro li conosce (app/tipi_danno.py): viaggiano con gli status.
    Senza catalogo (prove del solo motore) esistono solo i tre tipi di sistema."""
    return catalogo(s).get("tipi_danno") or TD.VUOTA


def tipo_danno(s: dict, testo) -> str:
    """Il riferimento del tipo di danno indicato da ciò che una meccanica scrive (il nome di sempre) o da un
    riferimento già pronto. Passa da `tipi_danno.risolvi`, l'unico punto in cui un nome diventa un riferimento (D41).
    Un testo che non è un tipo di danno resta com'è: non corrisponde a nessuna resistenza se non a una scritta uguale."""
    return TD.risolvi(tipi_danno(s), testo) or str(testo or "")


def riferimenti_di(s: dict, x: dict, mod: str) -> list[str]:
    """I tipi di danno a cui vale una resistenza (o vulnerabilità) `x`: quelli scritti sull'abilità (D121, `dati`) per
    una passiva; per uno status il tipo della sua istanza, e senza tipo **ogni tipo** (la regola di sempre per uno
    status: i suoi dati stanno sull'istanza, D113)."""
    if "dati" in x:
        return [r if r == TD.OGNI else tipo_danno(s, r) for r in (x["dati"].get(mod) or [])]
    return [tipo_danno(s, x["stat"])] if x.get("stat") else [TD.OGNI]


def type_mod(s: dict, c: dict, mod: str, tipo: str) -> float:
    """Somma delle resistenze (o vulnerabilità) di `c` che valgono per un danno di tipo `tipo` (un riferimento). Se
    un tipo è coperto lo decide **una funzione sola**, `tipi_danno.coperto` (D121: derivazione, «ogni tipo», danno
    puro)."""
    tab = tipi_danno(s)
    return sum(num(x.get("valore")) for x in statuses(c, mod)
               if any(TD.coperto(tab, r, tipo, resistenza=mod == "resistenza") for r in riferimenti_di(s, x, mod)))


def tipo_inflitto(s: dict, x: dict, flag: str) -> str | None:
    """**Il tipo del danno che il comportamento `flag` di `x` infligge** (D127, D128: danno a turno, danno riflesso):
    per una passiva il suo dato (D121, un tipo solo), per uno status o un effetto aggiunto il tipo della sua istanza e,
    se l'istanza non ne scrive uno (un tratto, uno status dato a mano), quello che la definizione dello status dichiara.
    None = né l'uno né l'altro: il comportamento non agisce. Non c'è un tipo predefinito, nemmeno «puro»."""
    if "dati" in x:
        lista = x["dati"].get(flag) or []
        return tipo_danno(s, lista[0]) if lista else None
    testo = x.get("stat") or (ST.definizione(catalogo(s), x.get("status_id")).get("tipo")
                              if x.get("status_id") is not None else "")
    return tipo_danno(s, testo) if testo else None


def deal(ctx: Ctx, src: dict, tgt: dict, raw: float, tipo: str, pen: float = 0, crit_bonus: float = 0,
         key: str = "", label: str = "", can_crit: bool = True, dot: bool = False, colpo: bool = True,
         legame: bool = True, autore: bool = True) -> float:
    """Applica danno con tutti i modificatori. Restituisce il danno arrivato alla vita. Ogni danno ha un tipo (D127).
    `dot` = danno nel tempo: niente bonus di chi lo ha applicato, critico, blocco né difesa.
    `colpo` falso = **danno subìto che non è un colpo** (D128, D129: il danno riflesso, la quota di un legame): come un
    danno nel tempo, e in più nulla di ciò che fa un colpo (riflesso, furto di vita, «si rompe se colpito», lo storico
    «colpito»/«colpisce», gli inneschi «quando colpito»/«quando colpisce»). Tipo, resistenze, scudi e morte sì.
    `legame` falso = danno arrivato tramite un legame: non passa a un altro legame (D129, nessun ciclo).
    `autore` falso = **non si sa chi ha causato il danno** (D220: lo scatto di uno status senza autore, `autore_di`):
    `src` è solo chi lo subisce, e non conta come chi colpisce. Scatta ciò che è di chi subisce («quando vieni
    colpito», la soglia di vita, la morte), non ciò che è di chi colpisce (lo storico «colpisce», il furto di vita,
    «quando colpisci», «quando uccidi»)."""
    if not tgt.get("vivo", True):
        return 0.0
    dot = dot or not colpo
    tipo = tipo_danno(ctx.s, tipo)
    if immune_al_danno(ctx.s, tgt, tipo):  # D41: chi è immune allo status Veleno è immune al suo danno
        ctx.step(f"{tgt['nome']} è immune a {TD.nome(tipi_danno(ctx.s), tipo)}")
        ctx.log(f"{tgt['nome']} è immune a {TD.nome(tipi_danno(ctx.s), tipo)}: nessun danno.", "colpo")
        return 0.0
    dmg = raw
    bonus = 0 if dot else sum(num(x.get("valore")) * (-1 if x.get("negativo") else 1)
                              for x in statuses(src, "danno_bonus"))
    if bonus:
        dmg *= 1 + bonus / 100
        ctx.step(f"Danno {'+' if bonus > 0 else ''}{fmt(bonus)}% (effetti di {src['nome']})")
    fortuna = 0.0 if not can_crit or dot else bonus_fortuna(ctx, src)
    if fortuna:
        ctx.step(f"Critico: Bonus Fortuna {_con_segno(fortuna)}")
    # D117, D69: il Bonus Fortuna e il bonus al critico dell'effetto si sommano prima del tetto, che resta l'ultimo passo
    if can_crit and not dot and ctx.check(f"crit:{key}", f"Critico ({label})",
                                          stat(src, "critico", ctx.s, ctx.valori_di(src), in_piu=fortuna + crit_bonus),
                                          want=False):
        molt_critico = regola("critico_moltiplicatore")  # D410
        dmg *= molt_critico
        ctx.step(f"Critico ×{fmt_dec(molt_critico, 2)}")
        ctx.log(f"Critico di {src['nome']}!", "colpo")
    mark = sum(num(x.get("valore")) for x in statuses(tgt, "marchio"))
    vuln = type_mod(ctx.s, tgt, "vulnerabilita", tipo)
    if mark or vuln:
        dmg *= 1 + (mark + vuln) / 100
        ctx.step(f"Marchio/vulnerabilità +{fmt(mark + vuln)}%", di=tgt, campo="status",
                 alt="Un marchio o una vulnerabilità del bersaglio aumentano il danno")
    # resistenze proprie del combattente, per tipo di danno: uno stato salvato prima di D41 le ha ancora per nome.
    # Se una resistenza copre il danno lo decide `tipi_danno.coperto` (D121): il danno puro non lo copre nessuna
    fisse = {tipo_danno(ctx.s, k): v for k, v in (tgt.get("resistenze") or {}).items()}
    res = type_mod(ctx.s, tgt, "resistenza", tipo) \
        + num(next((fisse[t] for t in TD.catena(tipi_danno(ctx.s), tipo)
                    if t in fisse and TD.coperto(tipi_danno(ctx.s), t, tipo, resistenza=True)), 0))
    if res:
        eff_res = res * (1 - pen / 100)
        dmg *= max(0.0, 1 - eff_res / 100)
        ctx.step(f"Resistenza {fmt(res)}%" + (f" − penetrazione {fmt(pen)}%" if pen else ""), di=tgt,
                 alt="La resistenza del bersaglio riduce il danno" + (f" (penetrazione {fmt(pen)}%)" if pen else ""))
    if tipo != TD.PURO:
        if dot:
            d = 0.0
        elif tipo == TD.FISICO:
            if ctx.check(f"blocco:{key}", f"Blocco di {tgt['nome']}", stat(tgt, "blocco", ctx.s), want=False, di=tgt):
                ctx.step(f"{tgt['nome']} blocca il colpo")
                ctx.log(f"{tgt['nome']} blocca il colpo.", "colpo")
                return 0.0
            d = stat(tgt, "difesa", ctx.s)
        else:
            d = stat(tgt, "difesaMag", ctx.s)
        if d > 0:
            dmg = max(1.0, dmg - d)
            ctx.step(f"Difesa −{fmt(d)}", di=tgt, alt="La difesa del bersaglio riduce il danno")
    if has(tgt, "invulnerabile"):
        ctx.step(f"{tgt['nome']} è invulnerabile")
        inv = statuses(tgt, "invulnerabile")
        ctx.log_status(inv if all(x.get("nascosto") for x in inv) else [], f"{tgt['nome']} è invulnerabile.",
                       f"{tgt['nome']} non subisce danni.", "colpo")
        return 0.0
    dmg = max(0.0, dmg)
    rest = dmg
    if tipo != TD.PURO:
        for sh in statuses(tgt, "scudo", ctx.s):
            if rest <= 0:
                break
            a = min(num(sh.get("valore")), rest)
            sh["valore"] = num(sh.get("valore")) - a
            spendi(ctx, tgt, sh, "scudo", a)  # lo scudo di una passiva: esaurito, è un uso (§13.1)
            rest -= a
            if a:
                ctx.log(f"{sh['nome']} di {tgt['nome']} assorbe {fmt(a)}.", "colpo", "master" if nascosti(sh) else None)
        tgt["status"] = [x for x in tgt.get("status") or [] if not ((x.get("mod") or {}).get("scudo")
                                                                     and num(x.get("valore")) <= 0)]
    # Legame: parte del danno va a chi l'ha creato (D129). La quota si calcola dopo le resistenze del bersaglio e
    # conserva il tipo del colpo: le resistenze del legato vi si applicano. È danno subìto, non un colpo, e non passa a
    # un altro legame
    for lk in statuses(tgt, "legame") if legame else ():
        f = ctx.s["combattenti"].get(lk.get("fonte") or "")
        if f and f.get("vivo", True) and f is not tgt and rest > 0:
            share = rest * num(lk.get("valore") or regola("legame_danno_diviso")) / 100
            rest -= share
            ctx.log_status([lk], f"Legame: {fmt(share)} del danno di {tgt['nome']} passa a {f['nome']}.", None, "colpo")
            deal(ctx, src, f, share, tipo, key=f"{key}.legame.{f['id']}", label=f"Legame → {f['nome']}", colpo=False,
                 legame=False)
    before = num(tgt["hp"])
    tgt["hp"] = max(0.0, before - rest)
    taken = before - tgt["hp"]
    ctx.overkill = max(0.0, rest - before)
    ctx.last_damage = taken
    ctx.tot(tgt["id"], "danno", rest)  # D354: il danno del colpo, non la vita tolta: la stima non dice quanta ne resta
    if rest > 0:
        ctx.log(f"{tgt['nome']} subisce {fmt(rest)} danni {TD.nome(tipi_danno(ctx.s), tipo)}.", "danno", vita=tgt)
    if taken > 0 and colpo:
        tgt["status"] = [x for x in tgt.get("status") or [] if not (x.get("mod") or {}).get("si_rompe_colpito")]
        remember(ctx.s, tgt, "colpito", da=src["id"], n=rnd(taken))
        ctx.s.setdefault("logorio", {}).setdefault(tgt["id"], []).append(None)  # D716: si consuma ciò che indossa
        if autore:  # D220: senza un autore nessuno ha colpito
            remember(ctx.s, src, "colpisce", a=tgt["id"], n=rnd(taken))
            ls = sum(num(x.get("valore")) for x in statuses(src, "furto_vita"))
            if ls:
                heal(ctx, src, src, taken * ls / 100, quiet=False)
            if src is not tgt:
                riflessi(ctx, src, tgt, taken, key)
        ctx.accoda("quando_colpito", tgt["id"], src["id"])
        if autore:
            ctx.accoda("quando_colpisce", src["id"], tgt["id"])
    if taken > 0:
        ctx.accoda("soglia_hp", tgt["id"], src["id"], vita=(before / (num(tgt["hp_max"]) or 1) * 100, hp_pct(tgt)))
    check_death(ctx, src, tgt, taken, autore)
    return taken


def riflessi(ctx: Ctx, src: dict, tgt: dict, taken: float, key: str = "") -> None:
    """**Il danno riflesso (D128)**: `tgt` ha subìto `taken` da un colpo di `src`; ogni suo «danno riflesso» rimanda a
    `src` la sua parte, con il tipo che il comportamento dichiara (`tipo_inflitto`), per la strada comune del danno:
    le resistenze, gli scudi e la morte di chi ha colpito valgono. Il danno riflesso è danno subìto, non un colpo:
    non si riflette di nuovo e non fa scattare «quando colpito». Senza tipo il comportamento non agisce (D127).
    Il danno che `tgt` ha appena subìto resta quello che leggono gli effetti che seguono (`last_damage`, `overkill`)."""
    ultimo, eccesso = ctx.last_damage, ctx.overkill
    for sp in statuses(tgt, "riflesso"):
        back = taken * num(sp.get("valore")) / 100
        if back <= 0 or not src.get("vivo", True):
            continue
        tipo = tipo_inflitto(ctx.s, sp, "riflesso")
        if tipo is None:
            ctx.log(f"{sp['nome']}: il danno riflesso non ha un tipo di danno e non agisce (D128).", "status", "master")
            continue
        ctx.log_status([sp], f"{sp['nome']}: {fmt(back)} del danno torna a {src['nome']}.", None, "danno")
        deal(ctx, tgt, src, back, tipo, key=f"{key}.riflesso.{src['id']}", label=f"{sp['nome']} → {src['nome']}",
             colpo=False)
    ctx.last_damage, ctx.overkill = ultimo, eccesso


def rialzabile(c: dict) -> bool:
    """D399: chi è inerme ma non morto (`morto`, lo segna il nucleo dal portatore: la morte data dal Master, un
    esemplare non più vivo) e non è uscito dallo scontro: una cura lo rialza."""
    return not c.get("vivo", True) and not c.get("morto") and not c.get("uscito")


def heal(ctx: Ctx, src: dict, tgt: dict, val: float, overshield: bool = False, quiet: bool = False,
         rialza: bool = False) -> float:
    """La cura. Su chi è inerme non fa nulla, salvo `rialza` (l'effetto «cura», D399): un alleato inerme e non
    morto (`rialzabile`) si rialza con gli HP che la cura gli dà; una cura che non dà nulla (tutta assorbita
    dall'anti-cura) lo lascia inerme.
    Contratto futuro (D399), senza codice per ora: «skill di rianimazione che annullano il conto alla rovescia dopo
    la morte e riportano nello scontro». Oggi chi è morto torna solo con la resurrezione (`resuscita`) o con il
    Master."""
    giu = not tgt.get("vivo", True)
    if (giu and not (rialza and rialzabile(tgt))) or val <= 0:
        return 0.0
    anti = sum(num(x.get("valore")) for x in statuses(tgt, "anti_cura"))
    if anti:
        val *= max(0.0, 1 - anti / 100)
        ctx.step(f"Anti-cura −{fmt(anti)}%", di=tgt, campo="status", alt="Un effetto sul bersaglio riduce la cura")
    room = num(tgt["hp_max"]) - num(tgt["hp"])
    gain = max(0.0, min(val, room))
    if giu and gain <= 0:
        return 0.0
    tgt["hp"] = num(tgt["hp"]) + gain
    ctx.tot(tgt["id"], "cura", gain)
    if giu:
        tgt["vivo"] = True
        ctx.log(f"{tgt['nome']} si rialza.", "cura", vita=tgt)
        segna_caduta(ctx.s, tgt, "rialzato", src.get("id"))
    if not quiet:
        ctx.log(f"{tgt['nome']} recupera {fmt(gain)} HP." if gain > 0 else f"{tgt['nome']} ha già la vita piena.",
                "cura", vita=tgt)
    extra = val - gain
    if overshield and extra > 0:
        add_status(ctx, src, tgt, di_base(ctx.s, "scudo"), valore=extra, turni=int(regola("cura_eccesso_turni")))
        ctx.log(f"La cura in eccesso diventa uno scudo di {fmt(extra)}.", "cura")
    return gain


FLAG_PRIVO = "privo_di_sensi"  # D506: lo status di base di chi è colpito «per stordire» e arriva a 0


def stordisce(ctx: Ctx, src: dict, tgt: dict, autore: bool) -> bool:
    """**Per stordire** (D506): il colpo di chi ha dichiarato l'attacco «per stordire» (`ctx.stordire`) porta il
    bersaglio a 0 ma non lo uccide: resta a 0 HP, vivo, con lo status di base del flag `privo_di_sensi` («Privo di
    sensi», che fa saltare il turno e finisce con lo scontro o quando il Master lo toglie). Vale per armi e magie,
    senza numeri nuovi. Se lo status non si applica (il catalogo non lo ha, il bersaglio ne è immune) il colpo
    abbatte come sempre. Ritorna se ha stordito."""
    if not ctx.stordire or not autore or src is tgt or src.get("id") != ctx.stordire:
        return False
    sid = (catalogo(ctx.s).get("base") or {}).get(FLAG_PRIVO)
    if sid is None:
        return False
    tgt["hp"] = 0.0
    st = add_status(ctx, src, tgt, sid, durata_s=0)
    if st is None:
        return False
    ctx.log(f"{tgt['nome']} è privo di sensi.", "morte")
    remember(ctx.s, tgt, "stordito", da=src["id"])
    return True


def privo_di_sensi(s: dict, c: dict) -> bool:
    """D506: il combattente porta lo status di base del flag `privo_di_sensi` (o uno che ne deriva)."""
    sid = (catalogo(s).get("base") or {}).get(FLAG_PRIVO)
    return sid is not None and bool(portati(s, c, sid))


def check_death(ctx: Ctx, src: dict, tgt: dict, dealt: float, autore: bool = True):
    """`autore` falso = non si sa chi ha causato il danno (D220): `src` non conta come chi uccide."""
    if num(tgt.get("hp")) > 0 or not tgt.get("vivo", True):
        return
    sv = statuses(tgt, "salvavita", ctx.s)
    if sv:
        tgt["hp"] = 1.0
        tgt["status"] = [x for x in tgt.get("status") or [] if x is not sv[0]]
        spendi(ctx, tgt, sv[0], "salvavita")  # quello di una passiva: salvare è un uso (§13.1)
        ctx.log_status(sv[:1], f"{sv[0]['nome']}: {tgt['nome']} resta a 1 HP.", f"{tgt['nome']} resta a 1 HP.", "colpo")
        return
    if stordisce(ctx, src, tgt, autore):
        return
    tgt["vivo"] = False
    ctx.log(f"{tgt['nome']} è inerme.", "morte")
    segna_caduta(ctx.s, tgt, "a_terra", src["id"] if autore and src is not tgt else None)
    remember(ctx.s, tgt, "muore", da=src["id"])
    if autore:
        remember(ctx.s, src, "uccide", a=tgt["id"])
    ctx.accoda("muore", tgt["id"], src["id"])
    if autore:
        ctx.accoda("uccide", src["id"], tgt["id"])
    for a in allies_of(ctx.s, tgt):
        ctx.accoda("morte_alleato", a["id"], tgt["id"])
    # Le evocazioni di chi muore svaniscono; i mantenuti si interrompono
    tgt["mantenuti"] = []
    lascia_mantenuti(ctx, tgt, su_se=True)  # D124: gli status che manteneva finiscono, anche su di sé
    for c in list(ctx.s["combattenti"].values()):
        ev = c.get("evocazione") or {}
        if ev.get("fonte") == tgt["id"] and c.get("vivo", True):
            c["vivo"] = False
            ctx.log(f"{c['nome']} svanisce.", "morte")
            lascia_mantenuti(ctx, c, su_se=True)


# ---------- Status ----------

def add_status(ctx: Ctx, src: dict, tgt: dict, rif, stack: int = 1, turni: int = 0, valore: float = 0,
               stat_key: str = "", polarita: str = "", etichetta: str = "", durata_s: int | None = None,
               origine: int | None = None, nascosto: bool | None = None, finche_origine: bool = False,
               da: Mapping | None = None) -> dict | None:
    """Applica uno status. `rif` è l'id della definizione oppure ciò che una meccanica scrive (il nome): diventa un id
    in un punto solo (`status.risolvi`). Se non è nel catalogo resta un'etichetta senza meccanica (`status_id` None).
    `etichetta` = testo mostrato al posto del nome della definizione («Forma: Lupo», «Modifica: precisione»): in quel
    caso la polarità la decide chi applica.
    La durata si dà in turni (le meccaniche) oppure in secondi con `durata_s` (fuori dagli scontri); 0 = finché non
    viene rimosso. `origine` = la voce del catalogo che l'ha causato, se c'è. `nascosto` = il giocatore non lo vede
    (D53): lo decide il Master quando lo applica; senza (None) lo dice lo status (`arriva_nascosto`, D717); uno status che si somma a uno già addosso resta com'era quello.
    Uno status nuovo ricorda da dove viene (D55): `fonte` = chi l'ha causato e, se nasce dagli effetti di un'abilità,
    `abilita` = {istanza, voce}, gli id dell'istanza e della definizione (vuoti se l'abilità non è del catalogo). Chi
    salva le istanze (app/status_istanze.py) ne ricava l'origine.
    **L'intensità (D112)**: se `src` sta compiendo un'azione, i suoi modificatori sull'intensità di quello status (o di
    uno status da cui deriva) che valgono in quell'azione cambiano `valore` adesso, con la funzione unica. Il numero
    resta scritto sull'istanza: vale per chiunque porti lo status e non si ricalcola dopo.
    **Alla nascita, dalle passive di chi agisce (D120, D122)**, con la loro condizione d'uso: gli effetti aggiunti
    («l'istanza porta anche ciò che fa lo status Y», `aggiunte`) e l'eccezione «si unisce comunque» (`eccezione`, la
    priorità più alta fra quelle date). Si scrivono una volta e restano com'erano (D114).
    **La regola di ramo (D122)**: uno status nuovo che non può convivere con uno già addosso passa da
    `status.regola_di_ramo`: resta il derivato, poi la priorità più alta, poi il nuovo; l'altro si toglie. Lo stesso
    status riapplicato segue gli stack. Uno status posseduto come tratto (passo 9) non si toglie: se dovrebbe
    lasciare il posto, è il nuovo a non applicarsi.
    **`finche_origine` (D124)**: la durata è «finché l'origine lo mantiene»; l'origine è `src` (`finche_origine` =
    {cb: il suo id nello scontro, chi: il portatore salvato, chiave: l'abilità}), il tempo non lo fa scadere. Un'
    istanza mantenuta è una per origine e abilità: la stessa origine che la riapplica (una passiva «sempre» che
    riparte) non aggiunge stack e non la cambia (`stessa_origine`).
    **`da` (D131)**: l'origine non è chi agisce ma quella di un'altra istanza (`status.origine_di`: lo status scaduto
    di «alla scadenza applica»). Lo status nuovo la copia, e se è mantenuto lo mantiene quell'origine
    (`mantenitore`); se l'istanza non ne ricorda nessuna, resta perenne."""
    if not tgt.get("vivo", True):
        return None
    if "occulta" in tgt:  # D714: su una copia, quanto è nascosto ciò che le si mette (0 = lo vedono tutti)
        nascosto = tgt["occulta"] != 0
    fo_da = mantenitore(ctx.s, da) if da is not None and finche_origine else None
    if da is not None and finche_origine and fo_da is None:  # nessuno da cui farlo mantenere: perenne
        finche_origine = False
        durata_s = 0
    if finche_origine:
        turni, durata_s = 0, 0
    secondi = max(0, int(durata_s if durata_s is not None else turni * turno_secondi()))
    if durata_s is not None:
        turni = ST.turni_di(secondi)
    tab = catalogo(ctx.s)
    sid = ST.risolvi(tab, rif)
    d = ST.definizione(tab, sid)
    flags = d.get("flags") or ()
    nome = etichetta or d.get("nome") or str(rif)
    if sid is not None and immune_allo_status(ctx.s, tgt, sid):  # D4, D41: l'immunità segue la derivazione
        ctx.log(f"{tgt['nome']} è immune a {nome}.", "status")
        return None
    azione = ctx.azione.get(src.get("id")) if sid is not None else None
    if azione is not None:  # D112: l'intensità di uno status nel momento in cui un'azione lo applica
        mods = calcolo.per_intensita_status(modificatori_azione(ctx.s, src, azione.get("attivi")), sid,
                                            d.get("catena") or ())
        if mods:
            prima, valore = valore, calcolo.calcola(valore, mods)["valore"]
            ctx.step(f"{nome}: intensità {fmt(prima)} → {fmt(valore)} ("
                     + ", ".join(dict.fromkeys(calcolo.nome_di(m) for m in mods)) + ")")
    if "invisibilita" in flags and has(tgt, "rivelato"):
        ctx.log_status(statuses(tgt, "rivelato") if all(x.get("nascosto") for x in statuses(tgt, "rivelato")) else [],
                       f"{tgt['nome']} è rivelato: niente invisibilità.", None)
        return None
    stat_key = stat_key or d.get("tipo") or ""
    con_tipo = bool(set(flags) & set(TD.FLAG_CON_TIPO))  # «a cosa si riferisce» è un tipo di danno: per riferimento
    if stat_key and con_tipo:
        stat_key = tipo_danno(ctx.s, stat_key)

    def riferito(x: dict) -> str:  # uno stato salvato prima di D41 ha ancora il nome del tipo di danno
        return tipo_danno(ctx.s, x["stat"]) if con_tipo and x.get("stat") else (x.get("stat") or "")
    if da is not None:  # D131: l'origine di un'altra istanza
        fo = fo_da if finche_origine else None
        abilita = dict(da["abilita"]) if da.get("abilita") else None
    else:
        fo = {"cb": src["id"], "chi": ST.portatore_di(src), "chiave": ctx.chiave_abilita} if finche_origine else None
        abilita = dict(ctx.abilita) if ctx.abilita else None
    nuova = {"finche_origine": fo, "abilita": abilita}
    # uno status posseduto come tratto non riceve stack: non ha una riga, e ciò che gli si aggiungesse andrebbe perso
    # (pacchetto F); lo status applicato nasce accanto a lui, come una riga accanto al tratto fuori dagli scontri
    cur = next((x for x in tgt.setdefault("status", []) if x.get("status_id") == sid and x["nome"] == nome
                and x.get("tratto") is None and riferito(x) == stat_key
                and (stessa_origine(x, nuova) if fo else not x.get("finche_origine"))), None)
    if cur and fo:  # D124: è già mantenuto da questa origine, con questa abilità
        return cur
    usura = "soglia_durabilita" in flags and "durabilita" in tgt  # D716: su un oggetto la soglia è quanto regge
    soglia = tgt["durabilita"] if usura else d.get("soglia")
    smax = int(d.get("stack_max") or (soglia if usura else None) or 99)
    if cur:
        cur["stack"] = min(smax, cur["stack"] + stack)
        resta = ST.durata_di(cur) or 0  # la più lunga fra le due; una durata non allunga né accorcia un perenne
        ST.imposta_durata(cur, max(resta, secondi) if resta and secondi else (secondi or resta))
        if (cur.get("mod") or {}).get("scudo"):
            cur["valore"] = num(cur["valore"]) + valore
        else:
            cur["valore"] = max(num(cur["valore"]), valore)
        st = cur
    else:
        st = {"nome": nome, "polarita": (polarita if etichetta else "") or d.get("polarita") or polarita or "cattivo",
              "stack": max(1, min(smax, stack)), "turni": ST.turni_di(secondi), "valore": valore, "stat": stat_key,
              "fonte": src["id"] if da is None else da.get("fonte", ""), "mod": ST.mod_di(d),
              "dispellabile": d.get("dispellabile", True), "negativo": "valore_negativo" in flags, "status_id": sid,
              "durata_s": secondi or None}
        if da is not None:  # D131: chi l'ha causato e come, come lo ricorda l'altra istanza (D55)
            origine = da.get("origine")
            st.update({k: copy.deepcopy(da[k]) for k in ("veicolo", "usata_da_pg", "usata_da") if k in da})
        if origine is not None:
            st["origine"] = origine
        if nascosto or (nascosto is None and "arriva_nascosto" in flags):
            st["nascosto"] = True
            if tgt.get("occulta"):
                st["occulta"] = tgt["occulta"]
        if fo:
            st["finche_origine"] = fo
        if abilita:
            st["abilita"] = abilita
        if azione is not None:  # D120, D122: ciò che le passive di chi agisce danno allo status che nasce
            dalle_passive(ctx, src, azione, d, st)
        if sid is not None:  # D122: la regola di ramo
            resta, via = ST.regola_di_ramo(tab, st, tgt["status"])
            if resta and any(x.get("tratto") is not None for x in via):
                resta, via = False, []
            if not resta:
                altri = [x for x in tgt["status"] if ST.convivono(tab, st, x) is False]
                ctx.log_status([st, *altri], f"{tgt['nome']}: {nome} non si unisce a "
                               + ", ".join(dict.fromkeys(x["nome"] for x in altri)) + ": resta quello che c'è.", None)
                return None
            if via:
                remove_status(tgt, lambda x: any(x is v for v in via))
                ctx.log_status([st, *via], f"{tgt['nome']}: {', '.join(dict.fromkeys(x['nome'] for x in via))} "
                               f"lascia il posto a {nome}.", None)
        tgt["status"].append(st)
    ctx.log_status([st], f"{tgt['nome']}: {nome}" + (f" ×{st['stack']}" if st["stack"] > 1 else "")
                   + (f" ({ST.durata_leggibile(secondi)})" if turni else "") + ".", None)  # D503: l'unità della plancia
    remember(ctx.s, tgt, "status", nome=nome)
    if soglia and st["stack"] >= soglia:
        tgt["status"].remove(st)
        nxt = d.get("diventa_id")
        if nxt is not None:
            ctx.log_status([st], f"{tgt['nome']}: {soglia} stack di {nome} → {ST.definizione(tab, nxt).get('nome') or nxt}.", None)
            # ciò che si rompe resta rotto finché non lo si aggiusta (D716)
            add_status(ctx, src, tgt, nxt, turni=0 if usura else int(regola("soglia_stack_turni")), origine=sid,
                       nascosto=bool(st.get("nascosto")) or None)
    elif sid is not None:
        proponi_combinazione(ctx, tgt, st)
    if has(tgt, "salta_turno"):
        tgt["mantenuti"] = []  # chi perde il turno interrompe ciò che mantiene
        for w in ctx.s.get("in_attesa") or []:
            if w.get("tipo") == "canalizzazione" and w.get("fonte") == tgt["id"]:
                w["annullata"] = True
    return st


def dalle_passive(ctx: Ctx, src: dict, azione: dict, d: dict, st: dict) -> None:
    """**Ciò che le abilità passive di chi agisce danno allo status che nasce** (D120, D122): per ogni passiva di `src`
    la cui condizione d'uso è vera in questa azione (`vale_con`), le righe che indicano lo status che nasce o uno
    da cui deriva. Gli effetti aggiunti vanno in `st["aggiunte"]` (l'intensità vuota è quella dell'istanza, già
    cambiata dai modificatori sull'intensità); l'eccezione «si unisce comunque» in `st["eccezione"]`, la più alta."""
    tab = catalogo(ctx.s)
    catena = d.get("catena") or ()
    attivi = azione.get("attivi")
    aggiunte, eccezioni = [], []
    for ab in src.get("abilita") or []:
        if not (ab.get("aggiunte") or ab.get("eccezioni")) or not vale_con(attivi, ab):
            continue
        for r in ab.get("aggiunte") or []:
            y = r.get("aggiunge_status_id")
            if r.get("status_id") in catena and ST.definizione(tab, y) and all(a["status_id"] != y for a in aggiunte):
                aggiunte.append(aggiunta(tab, y, num(st["valore"]) if r.get("valore") is None else num(r["valore"])))
                ctx.step(f"{st['nome']}: porta anche {aggiunte[-1]['nome']} ({ab.get('nome') or ''})")
        eccezioni += [int(r["priorita"]) for r in ab.get("eccezioni") or [] if r.get("status_id") in catena]
    if aggiunte:
        st["aggiunte"] = aggiunte
    if eccezioni:
        st["eccezione"] = min(eccezioni)


def proponi_combinazione(ctx: Ctx, tgt: dict, st: dict):
    """Se lo status appena applicato corrisponde, con uno già addosso, a una regola di combinazione, lo annota nello
    stato (D12). Lo status resta applicato e lo scontro prosegue: chi salva lo scontro apre la richiesta di decisione
    e la trasformazione avviene solo se il decisore l'accetta (`combina`). In anteprima non si annota nulla."""
    if ctx.mode != "real":
        return
    tab = catalogo(ctx.s)
    coinvolti = [x for x in tgt.get("status") or [] if x is not st and x.get("status_id") is not None
                 and ST.alternative(tab, x["status_id"], st["status_id"])]
    alt = [{"regola_id": r["id"], "presente_id": x["status_id"], "risultato_id": r["risultato"]}
           for x in coinvolti for r in ST.alternative(tab, x["status_id"], st["status_id"])]
    if not alt:
        return
    nome = lambda i: "nulla" if i is None else ST.definizione(tab, i).get("nome") or str(i)  # noqa: E731
    ctx.s.setdefault("combinazioni", []).append({"combattente": tgt["id"], "in_arrivo": st["status_id"],
                                                 "alternative": alt})
    ctx.log_status([st, *coinvolti], f"{tgt['nome']}: combinazione possibile, " + " oppure ".join(
        f"{nome(a['presente_id'])} + {st['nome']} → {nome(a['risultato_id'])}" for a in alt)
        + " (richiesta al Master).", None)


def combina(state: dict, cid: str, presente_id: int, in_arrivo_id: int, risultato_id: int | None,
            durata_s: int | None = None, valore: float = 0) -> dict:
    """Esegue una combinazione accettata (D12) con le operazioni di base: toglie i due status e applica il risultato
    per `durata_s` secondi (0 = finché non viene rimosso). **Risultato vuoto (D122)**: i due status si tolgono e
    basta. Se il combattente non li ha più entrambi non cambia nulla e lo dice."""
    ctx = Ctx(state, None, None)
    c = C(state, cid)
    tab = catalogo(state)
    if not c.get("vivo", True):
        raise EngineError(f"{c['nome']} è inerme: la combinazione non si può più fare.")
    if risultato_id is not None and not ST.definizione(tab, risultato_id):
        raise EngineError("Il risultato non è uno status del catalogo.")
    due = [[x for x in c.get("status") or [] if x.get("status_id") == i] for i in (presente_id, in_arrivo_id)]
    if presente_id == in_arrivo_id or not all(due):
        raise EngineError(f"{c['nome']} non ha più addosso i due status: la combinazione non si può più fare.")
    via = due[0] + due[1]
    remove_status(c, lambda x: any(x is v for v in via))
    # se uno dei due era nascosto al giocatore lo è anche il risultato (D53): il Master lo può sempre mostrare
    if risultato_id is None:
        ctx.log_status(via, f"{c['nome']}: {' + '.join(dict.fromkeys(x['nome'] for x in via))} si annullano.", None)
        return {"esito": "ok"}
    ctx.log_status(via, f"{c['nome']}: {' + '.join(dict.fromkeys(x['nome'] for x in via))} si combinano.", None)
    add_status(ctx, c, c, risultato_id, durata_s=turno_secondi() if durata_s is None else durata_s, valore=valore,
               nascosto=nascosti(*via) or None)
    return {"esito": "ok"}


def remove_status(tgt: dict, pred) -> list[dict]:
    out = [x for x in tgt.get("status") or [] if pred(x)]
    tgt["status"] = [x for x in tgt.get("status") or [] if not pred(x)]
    return out


# ---------- D124, D126: «finché l'origine lo mantiene» e «insieme» ----------

def stessa_origine(a: dict, b: dict) -> bool:
    """Due istanze mantenute (D124) hanno la stessa origine e la stessa abilità? L'origine è il portatore salvato
    (`chi`), oppure, per chi non lo è (un'evocazione), il combattente (`cb`). L'abilità è l'istanza del catalogo, poi
    la definizione, poi la chiave nello scontro: si confronta il primo dato che le due conoscono."""
    fa, fb = a.get("finche_origine"), b.get("finche_origine")
    if not fa or not fb:
        return False
    if fa.get("chi") or fb.get("chi"):
        if fa.get("chi") != fb.get("chi"):
            return False
    elif fa.get("cb") != fb.get("cb"):
        return False
    ia, ib = a.get("abilita") or {}, b.get("abilita") or {}
    for k in ("istanza", "voce"):
        if ia.get(k) is not None and ib.get(k) is not None:
            return ia[k] == ib[k]
    ka, kb = fa.get("chiave") or "", fb.get("chiave") or ""
    return ka == kb or not (ka and kb)


def origine_cb(s: dict, st: dict) -> dict | None:
    """Il combattente di questo scontro che mantiene l'istanza (D124); None se non è un'istanza mantenuta o se la sua
    origine non è nello scontro (un compagno del gruppo rimasto fuori)."""
    fo = st.get("finche_origine")
    if not fo:
        return None
    cs = s.get("combattenti") or {}
    if fo.get("cb") in cs and (not fo.get("chi") or ST.portatore_di(cs[fo["cb"]]) == fo["chi"]):
        return cs[fo["cb"]]
    if fo.get("chi"):
        return next((c for c in cs.values() if ST.portatore_di(c) == fo["chi"]), None)
    return None


PORTATA = catalogo_voci.PORTATA


def raggiunge(s: dict, c: dict, st: dict) -> bool:
    """**La portata (D192)**: l'istanza mantenuta `st` nasce da un'abilità che raggiunge `c` ovunque si trovi? Sì se
    `c` possiede un'abilità passiva con il comportamento «portata» che indica quell'abilità, o una da cui deriva (D64).
    Allora ciò che lei mantiene su `c` non finisce perché non sono più insieme. Una passiva con una condizione d'uso
    non dà portata fuori da un'azione (`vale_con`)."""
    voce = (st.get("abilita") or {}).get("voce")
    if voce is None:
        return False
    catena = {voce}
    o = origine_cb(s, st)
    ist = (st.get("abilita") or {}).get("istanza")
    a = next((x for x in (o or {}).get("abilita") or [] if ist is not None and x.get("istanza_id") == ist), None)
    catena |= set((a or {}).get("antenati") or ())
    for ab in c.get("abilita") or []:
        comp = ab.get("comportamenti") or {}
        if PORTATA in (comp.get("flags") or ()) and vale_con(None, ab) \
                and catena & set((comp.get("dati") or {}).get(PORTATA) or ()):
            return True
    return False


def _della_abilita(c: dict, st: dict, chiave: str) -> bool:
    """L'istanza mantenuta nasce dall'abilità di `c` indicata con la sua chiave nello scontro?"""
    fo = st.get("finche_origine") or {}
    ab = ability(c, chiave)
    ia = st.get("abilita") or {}
    if ab is not None and ab.get("istanza_id") is not None and ia.get("istanza") is not None:
        return ia["istanza"] == ab["istanza_id"]
    return str(fo.get("chiave") or "").lower() == str(chiave).lower()


def lascia_mantenuti(ctx: Ctx, c: dict, su_se: bool = True, chiave: str | None = None,
                     lontano: bool = False) -> list[dict]:
    """**`c` smette di mantenere** gli status che mantiene (D124): si tolgono da ogni combattente (da `c` stesso solo
    con `su_se`). `chiave` = solo quelli di quell'abilità. `lontano` = finiscono perché non sono più insieme (D126):
    restano su chi l'abilità raggiunge ovunque (la portata, D192). Ritorna le istanze tolte."""
    s = ctx.s
    tutti = []
    for x in (s.get("combattenti") or {}).values():
        if x is c and not su_se:
            continue
        via = remove_status(x, lambda st: origine_cb(s, st) is c
                            and (chiave is None or _della_abilita(c, st, chiave))
                            and not (lontano and raggiunge(s, x, st)))
        if via:
            ctx.log_nomi(via, f"{x['nome']}: finisce ciò che {c['nome']} manteneva (", ").")
            tutti += via
    return tutti


def smetti_di_mantenere(state: dict, cid: str, chiave: str) -> dict:
    """Il combattente smette volontariamente di mantenere gli status di una sua abilità (D124): si tolgono da tutti,
    lui compreso. Se non ne manteneva nessuno lo dice. **D190**: ciò che applica un'abilità passiva (un'aura) non si
    smette: smettere vale per ciò che mantiene un'abilità attiva."""
    ctx = Ctx(state, None, None)
    c = C(state, cid)
    ab = ability(c, chiave)
    if ab is not None and (ab.get("tipo_abilita") == "passiva"
                           or bool(ab.get("mech") or ab.get("_m")) and mech_of(ab).tipo == "passiva"):
        raise EngineError(f"Ciò che applica «{ab.get('nome') or chiave}», un'abilità passiva, non si smette (D190): "
                          "finisce se chi lo mantiene cade, perde l'abilità o esce, oppure lo toglie il Master.")
    if not lascia_mantenuti(ctx, c, su_se=True, chiave=chiave):
        raise EngineError(f"{c['nome']} non mantiene nessuno status con questa abilità.")
    return {"esito": "ok"}


def esce(state: dict, cid: str) -> dict:
    """**Il combattente esce dallo scontro** (D126: fuga o uscita; lo decide il Master). Da adesso non è più insieme
    agli altri combattenti: gli status che manteneva sugli altri finiscono, e lui perde quelli che gli altri
    combattenti mantenevano su di lui; quelli che mantiene su di sé restano (ognuno è insieme a sé stesso), come quelli
    mantenuti da chi non è nello scontro. Interrompe ciò che mantiene con le sue abilità. Se era il suo turno, il
    turno passa al successivo. Resta fra i combattenti, segnato `uscito`: non è più nell'ordine dei turni e nessuno
    lo può scegliere come bersaglio."""
    ctx = Ctx(state, None, None)
    c = C(state, cid)
    if c.get("uscito"):
        raise EngineError(f"{c['nome']} è già uscito dallo scontro.")
    start = len(state.get("registro") or [])
    if (current(state) or {}).get("id") == cid and len(state.get("ordine") or []) > 1:
        next_turn(state)
    c["mantenuti"] = []
    lascia_mantenuti(ctx, c, su_se=False, lontano=True)
    # D192: ciò che lo raggiunge ovunque (la sua portata) resta
    via = remove_status(c, lambda st: origine_cb(state, st) not in (None, c) and not raggiunge(state, c, st))
    if via:
        ctx.log_nomi(via, f"{c['nome']} perde ", " (non è più insieme a chi li manteneva).")
    c["uscito"] = True
    cur = current(state)
    state["ordine"] = [x for x in state.get("ordine") or [] if x != cid]
    state["turno"] = state["ordine"].index(cur["id"]) if cur is not None and cur["id"] in state["ordine"] else 0
    ctx.log(f"{c['nome']} esce dallo scontro.", "azione")
    return {"esito": "ok", "eventi": state["registro"][start:]}


# ---------- I pet in campo (D348, D375) ----------

def _bonus(padrone: dict) -> None:
    """Chiamare o ritirare un pet costa l'azione bonus del padrone (D375)."""
    az = padrone.setdefault("azioni", {})
    if int(az.get("bonus", 0)) <= 0:
        raise EngineError(f"{padrone['nome']} ha già usato l'azione bonus in questo turno.")
    az["bonus"] = int(az["bonus"]) - 1


def spende_azione(state: dict, cid: str, che: str, *, costo: bool = True) -> dict:
    """Un gesto che non è un'abilità e costa l'azione (D719: aprire un oggetto per studiarlo): `che` = la riga del registro, dopo il
    nome di chi lo fa."""
    c = C(state, cid)
    if not c.get("vivo", True) or c.get("uscito"):
        raise EngineError(f"{c['nome']} non è in campo.")
    if costo:
        az = c.setdefault("azioni", {})
        if int(az.get("principale", 0)) <= 0:
            raise EngineError(f"{c['nome']} ha già usato l'azione in questo turno.")
        az["principale"] = int(az["principale"]) - 1
    Ctx(state, None, None).log(f"{c['nome']} {che}", "azione")
    return {"esito": "ok"}


def chiama_pet(state: dict, padrone_id: str, cb: dict | None = None, cid: str | None = None, *,
               costo: bool = True) -> dict:
    """**Il padrone chiama in campo un suo pet** (D348, D375): `cb` = il combattente di un pet che entra per la prima
    volta (caricato dal nucleo), oppure `cid` = un pet già entrato e ritirato (`uscito`), che torna con ciò che ha.
    Con `costo` spende l'azione bonus del padrone. Il pet sta dalla parte del padrone, entra nell'ordine subito dopo
    di lui (come un'evocazione) e agisce dal suo turno; `padrone` = l'id del padrone nello stato. Chi ha il turno non
    cambia. Quanti pet possono stare in campo lo controlla chi chiama (la derivata del PG)."""
    ctx = Ctx(state, None, None)
    padrone = C(state, padrone_id)
    if not padrone.get("vivo", True) or padrone.get("uscito"):
        raise EngineError(f"{padrone['nome']} non può chiamare nessuno: non è in campo.")
    if cb is not None:
        if cb["id"] in state["combattenti"]:
            raise EngineError(f"{cb['nome']} è già nello scontro.")
        pet = cb
    else:
        pet = C(state, str(cid))
        if not pet.get("uscito"):
            raise EngineError(f"{pet['nome']} è già in campo.")
    if not pet.get("vivo", True):
        raise EngineError(f"{pet['nome']} è morto: non può entrare in campo.")
    if costo:
        _bonus(padrone)
    cur = current(state)
    pet["lato"], pet["padrone"] = padrone["lato"], padrone_id
    pet.pop("uscito", None)
    pet.setdefault("iniziativa", padrone.get("iniziativa", 0))
    state["combattenti"][pet["id"]] = pet
    ctx.log(f"{padrone['nome']} chiama in campo {pet['nome']}.", "azione")
    _passive_di_chi_entra(ctx, [pet], proprie=cb is not None)
    order = [x for x in state.get("ordine") or [] if x != pet["id"]]
    at = order.index(padrone_id) + 1 if padrone_id in order else len(order)
    order.insert(at, pet["id"])
    state["ordine"] = order
    state["turno"] = order.index(cur["id"]) if cur is not None and cur["id"] in order else 0
    return {"esito": "ok"}


def ritira_pet(state: dict, padrone_id: str, cid: str, *, costo: bool = True) -> dict:
    """**Il padrone ritira un suo pet dal campo** (D375): con `costo` spende l'azione bonus; il pet esce come chi lascia
    lo scontro (`esce`): resta fra i combattenti, fuori dall'ordine, e si può richiamare."""
    padrone, pet = C(state, padrone_id), C(state, cid)
    if pet.get("padrone") != padrone_id:
        raise EngineError(f"{pet['nome']} non è un pet di {padrone['nome']} in campo.")
    if pet.get("uscito"):
        raise EngineError(f"{pet['nome']} non è in campo.")
    if costo:
        _bonus(padrone)
    Ctx(state, None, None).log(f"{padrone['nome']} ritira {pet['nome']}.", "azione")
    return esce(state, cid)


# ---------- Bersagli ----------

def propri_pet(s: dict, src: dict) -> list[dict]:
    """**I propri pet** di chi agisce (D351, D378), vivi: i combattenti con `padrone` = lui (i pet in campo, o con il
    padrone fuori dallo scontro); con il comportamento «comanda le evocazioni» anche le sue evocazioni."""
    evoca = passiva_con(src, catalogo_voci.COMANDA_EVOCAZIONI)
    return [c for c in alive(s) if c is not src and (c.get("padrone") == src["id"]
            or (evoca and (c.get("evocazione") or {}).get("fonte") == src["id"]))]


def ostile(src: dict, eff) -> bool:
    """L'effetto colpisce chi sta dall'altra parte: il lato «nemico», o «alleato» per chi è sotto charme."""
    lato = eff.bersaglio.lato
    return lato == ("alleato" if has(src, "charme") else "nemico")


def bersagli_possibili(s: dict, src: dict, eff) -> list[dict]:
    """**Chi l'effetto può scegliere come bersaglio** adesso (D224: lo dice il nucleo, il client lo riceve con
    l'abilità e non lo ricalcola). Dal bersaglio dell'effetto e dallo stato dello scontro: «se» è chi agisce; «pet» i
    suoi pet (D378); sotto charme alleati e nemici si scambiano; la resurrezione sceglie fra gli alleati inermi; chi
    è «non bersagliabile» non si sceglie come bersaglio singolo, di catena o a caso; una cura raggiunge anche un
    alleato inerme e non morto (D399). Provocazione e confusione non cambiano chi si può scegliere: cambiano chi
    viene colpito, e lo dice il registro."""
    b = eff.bersaglio
    if b.lato == "se":
        return [src]
    if b.lato == SU_OGGETTO:  # D714: non è uno di chi c'è
        return []
    if b.lato == "pet":
        return propri_pet(s, src)
    hostile = ostile(src, eff)
    side_allies = b.lato == ("nemico" if has(src, "charme") else "alleato")
    if eff.azione.op == "resuscita":
        return [c for c in s["combattenti"].values() if c["lato"] == src["lato"] and not c.get("vivo", True)]
    pool = enemies_of(s, src) if hostile else allies_of(s, src) if side_allies else alive(s)
    if hostile and b.forma in ("singolo", "catena", "casuale"):
        pool = [c for c in pool if not has(c, "non_bersagliabile")]
    if eff.azione.op == "cura" and not hostile:  # D399: una cura raggiunge anche un alleato inerme, e lo rialza
        pool = pool + [c for c in s["combattenti"].values()
                       if c["lato"] == src["lato"] and rialzabile(c) and c not in pool]
    return pool


def fuori_portata(src: dict, tgt: dict, eff) -> bool:
    """D725: un effetto in mischia arriva solo se chi agisce e chi lo riceve sono tutti e due in «Mischia»; «distanza»
    e «a vista» arrivano ovunque. Avvisa e basta: non toglie nessuno dai bersagli e non cambia l'esito."""
    return (eff.bersaglio.portata == "mischia" and src["id"] != tgt["id"]
            and any((c.get("posizione") or DISTANZE[0]) != DISTANZE[0] for c in (src, tgt)))


def bersagli_fuori_portata(s: dict, src: dict, eff) -> list[dict]:
    """Fra chi l'effetto può scegliere adesso (`bersagli_possibili`), chi è fuori portata (D725)."""
    return [c for c in bersagli_possibili(s, src, eff) if fuori_portata(src, c, eff)]


def pick_targets(ctx: Ctx, src: dict, eff, chosen: list[str], path: str) -> list[dict]:
    s = ctx.s
    b = eff.bersaglio
    if b.lato == "se":
        return [src]
    if b.lato == "pet":  # D378: solo fra i propri pet; senza, l'abilità si rifiuta
        pool = bersagli_possibili(s, src, eff)
        if not pool:
            raise EngineError(f"{src['nome']} non ha pet da comandare.")
        picked = [s["combattenti"][x] for x in chosen if x in s["combattenti"] and s["combattenti"][x] in pool]
        if b.forma == "singolo":
            if picked or len(pool) == 1:
                return (picked or pool)[:1]
            raise EngineError("Scegli quale dei tuoi pet.")
        if b.forma == "tutti":
            return pool
        if b.forma in ("area", "catena"):
            return (picked or pool)[: b.n if b.n > 1 else len(pool)]
        rest, out = list(pool), []
        for k in range(min(b.n, len(rest))):
            i = int(ctx.value(f"caso:{path}:{k}", "Pet a caso", 1, len(rest))) - 1
            out.append(rest.pop(max(0, min(len(rest) - 1, i))))
        return out
    hostile = ostile(src, eff)
    pool = bersagli_possibili(s, src, eff)
    if eff.azione.op == "resuscita":  # la resurrezione sceglie tra gli alleati inermi
        picked = [s["combattenti"][x] for x in chosen if x in s["combattenti"] and s["combattenti"][x] in pool]
        return (picked or pool)[:1]
    picked = [s["combattenti"][x] for x in chosen if x in s["combattenti"]
              and (s["combattenti"][x].get("vivo", True) or s["combattenti"][x] in pool)]
    picked = [c for c in picked if c in pool]
    if hostile:
        taunt = next((x for x in statuses(src, "provocazione")
                      if x.get("fonte") in s["combattenti"] and s["combattenti"][x["fonte"]].get("vivo", True)), None)
        if taunt and b.forma == "singolo":
            forced = s["combattenti"][taunt["fonte"]]
            if forced in pool:
                if picked and picked[0] is not forced:
                    ctx.log_status([taunt], f"{src['nome']} è provocato: colpisce {forced['nome']}.", None)
                picked = [forced]
    if has(src, "confuso") and pool and b.forma == "singolo":
        i = int(ctx.value(f"confuso:{path}", f"Bersaglio casuale di {src['nome']} (confuso)", 1, len(pool))) - 1
        picked = [pool[max(0, min(len(pool) - 1, i))]]
    if not picked and b.forma in ("singolo", "area", "catena") and any(
            x in s["combattenti"] and not s["combattenti"][x].get("vivo", True) and x not in ctx.gia_a_terra
            for x in chosen):
        return []  # 5961: il bersaglio è caduto nel frattempo: ciò che resta si perde, e non passa a un altro
    if b.forma == "singolo":
        if not picked:
            hidden = [s["combattenti"][x]["nome"] for x in chosen if x in s["combattenti"]
                      and s["combattenti"][x]["lato"] != src["lato"] and s["combattenti"][x] not in pool
                      and s["combattenti"][x].get("vivo", True)]
            if hostile and hidden:
                raise EngineError(f"{hidden[0]} non può essere scelto come bersaglio.")
            if not hostile and b.lato in ("alleato", "qualsiasi"):
                # un alleato scelto ma inerme non si cambia in silenzio con chi lancia (prova «Serata», B1): come
                # per i nemici, si rifiuta
                giu = [s["combattenti"][x]["nome"] for x in chosen if x in s["combattenti"]
                       and s["combattenti"][x]["lato"] == src["lato"] and not s["combattenti"][x].get("vivo", True)]
                if giu:
                    raise EngineError(f"{giu[0]} è inerme: non può essere scelto come bersaglio.")
                return [src]  # nessun alleato scelto: l'effetto va su chi lancia
            if len(pool) == 1:
                return pool
            a_terra = [s["combattenti"][x]["nome"] for x in chosen if x in s["combattenti"]
                       and not s["combattenti"][x].get("vivo", True)]
            if a_terra:
                raise EngineError(f"{a_terra[0]} è inerme: non può essere scelto come bersaglio.")
            raise EngineError("Scegli un bersaglio valido.")
        return picked[:1]
    if b.forma == "tutti":
        return pool
    if b.forma == "area":
        return (picked or pool)[: b.n if b.n > 1 else len(pool)]
    if b.forma == "catena":
        if not picked:
            picked = pool
        return picked[: b.n]
    # casuale
    rest = list(pool)
    out = []
    for k in range(min(b.n, len(rest))):
        i = int(ctx.value(f"caso:{path}:{k}", "Bersaglio casuale", 1, len(rest))) - 1
        out.append(rest.pop(max(0, min(len(rest) - 1, i))))
    return out


# ---------- Effetti ----------

def is_hostile(s: dict, eff, src: dict, tgt: dict) -> bool:
    if tgt["lato"] == src["lato"]:
        return False
    op = eff.azione.op
    if op == "status_applica":
        ap = eff.azione.applicazione
        d = ST.definizione(catalogo(s), ST.risolvi(catalogo(s), ap.status_id if ap is not None else None))
        return (d.get("polarita") or eff.azione.polarita or "cattivo") == "cattivo"
    if op == "stat_mod":
        return eff.azione.valore < 0
    return op in HOSTILE_OPS


def run_effects(ctx: Ctx, src: dict, effs, chosen: list[str], ab: dict | None, path: str, roll_hit: bool,
                only_event: str | None = "al_lancio", ev_target: dict | None = None):
    """Applica gli effetti di un'abilità (`ab`; None = un effetto senza abilità: trappola, bomba, campo). È il solo
    punto da cui gli effetti di una meccanica arrivano ai bersagli: mentre lavora, `ctx.abilita` dice di quale
    abilità sono (D55), così uno status che nasce qui ricorda la sua origine."""
    prima, prima_k = ctx.abilita, ctx.chiave_abilita
    if ab is not None and ab.get("nome"):
        ctx.abilita, ctx.chiave_abilita = origine_di(ab), kid(ab)
    try:
        _run_effects(ctx, src, effs, chosen, ab, path, roll_hit, only_event, ev_target)
    finally:
        ctx.abilita, ctx.chiave_abilita = prima, prima_k


def _su_oggetto(ctx: Ctx, src: dict, eff, ab: dict | None, path: str) -> None:
    """**Un effetto su una copia** (D714, D715): quale, lo dice chi usa l'abilità (`ctx.oggetto`, la chiave in
    `state["oggetti"]`). La copia è un combattente fuori dal campo, che porta solo status: condizioni, probabilità ed effetto
    sono quelli di ogni bersaglio (`apply_op`). La riga che dice che cosa le è successo la legge chi agisce."""
    s = ctx.s
    ogg = (s.get("oggetti") or {}).get(ctx.oggetto or "")
    if ogg is None:  # sparita mentre si aspettava una reazione o la fine del lancio
        ctx.log(f"{src['nome']}: l'oggetto non c'è più.", "azione")
        return
    if not all(cond_ok(ctx, c, src, ogg, ab) for c in eff.condizioni):
        ctx.step(f"{ogg['nome']}: condizione non soddisfatta")
        return
    prob, key = probabilita_di(eff), f"{path}:{ogg['id']}"
    if prob < 100 and not ctx.check(f"proc:{key}", f"Probabilità {fmt(prob)}%", prob):
        ctx.step(f"{ogg['nome']}: l'effetto non scatta")
        return
    com_e = lambda: [(x.get("status_id"), x["stack"], num(x["valore"]), ST.durata_di(x)) for x in ogg["status"]]  # noqa: E731
    prima = com_e()
    apply_op(ctx, src, ogg, eff, ab, key)
    dopo = com_e()
    detto = "nulla è cambiato" if dopo == prima else "ora ha " + ", ".join(
        x["nome"] + (f" ×{x['stack']}" if x["stack"] > 1 else "") for x in ogg["status"]) if dopo else "ora è pulito"
    ctx.log(f"{ogg['nome']}: {detto}.", "azione", riserva={"di": [src["id"]], "campo": "abilita", "alt": ""})


def _run_effects(ctx: Ctx, src: dict, effs, chosen: list[str], ab: dict | None, path: str, roll_hit: bool,
                 only_event: str | None, ev_target: dict | None):
    for i, eff in enumerate(effs):
        if only_event and eff.trigger.evento != only_event:
            continue
        p = f"{path}.{i}"
        if eff.bersaglio.lato == SU_OGGETTO:
            _su_oggetto(ctx, src, eff, ab, p)
            continue
        if eff.ritardo:
            dove = [t["id"] for t in pick_targets(ctx, src, eff, chosen, p)]
            if chosen and not dove:  # 5961: caduto prima ancora che la bomba si posasse
                continue
            ctx.s.setdefault("in_attesa", []).append({
                "id": new_id(ctx.s, "b"), "tipo": "bomba", "fonte": src["id"], "turni": eff.ritardo,
                "abilita": kid(ab) if ab else "", "nome": ab["nome"] if ab else "",
                "origine": origine_di(ab) if ab else None, "uso": uso_di(ab) if ab else None,
                "effetto": eff.model_dump(mode="json"),
                "bersagli": dove})
            ctx.agiti += 1  # l'effetto è partito, anche se arriva dopo
            ctx.log(f"{ab['nome'] if ab else 'Effetto'}: scatterà tra {eff.ritardo} turni.", "azione")
            continue
        targets = [ev_target] if ev_target is not None and eff.bersaglio.lato not in ("se", "pet") \
            and eff.bersaglio.forma == "singolo" else pick_targets(ctx, src, eff, chosen, p)
        if ctx.solo is not None:  # D125: chi entra a scontro iniziato, e nessun altro
            targets = [t for t in targets if t["id"] in ctx.solo]
        calo = 1.0
        for k, tgt in enumerate(targets):
            tk = f"{p}:{tgt['id']}"
            if not all(cond_ok(ctx, c, src, tgt, ab) for c in eff.condizioni):
                ctx.step(f"{tgt['nome']}: condizione non soddisfatta")
                continue
            prob = probabilita_di(eff)  # D131: per uno status, quella della sua applicazione
            if prob < 100 and not ctx.check(f"proc:{tk}", f"Probabilità {fmt(prob)}%", prob):
                ctx.step(f"{tgt['nome']}: l'effetto non scatta")
                continue
            if fuori_portata(src, tgt, eff) and (src["id"], tgt["id"]) not in ctx.lontani:  # D725: una riga a testa
                ctx.lontani.add((src["id"], tgt["id"]))
                ctx.log(f"Fuori portata: {src['nome']} ({src.get('posizione') or DISTANZE[0]}) → "
                        f"{tgt['nome']} ({tgt.get('posizione') or DISTANZE[0]}).", "azione")
            if roll_hit and is_hostile(ctx.s, eff, src, tgt):
                if tgt["id"] not in ctx.hit:
                    soglia = soglia_colpire(stat(src, "precisione", ctx.s, ctx.valori_di(src)),  # D410, D502
                                            stat(tgt, "evasione", ctx.s))
                    fortuna = bonus_fortuna(ctx, src)  # D117: con il segno, dopo i limiti 5–95 e senza tetto
                    if fortuna:
                        soglia += fortuna
                        ctx.step(f"Colpire {tgt['nome']}: Bonus Fortuna {_con_segno(fortuna)}")
                    ok = ctx.check(f"colpo:{tgt['id']}", f"Colpire {tgt['nome']} (≤ {fmt(soglia)})", soglia, di=tgt,
                                  alt=f"Colpire {tgt['nome']}")
                    ctx.hit[tgt["id"]] = ok
                    if not ok:
                        ctx.log(f"{src['nome']} manca {tgt['nome']}.", "colpo")
                if not ctx.hit[tgt["id"]]:
                    continue
            if ctx.raggiunti is not None and path == ctx.percorso:
                ctx.raggiunti.append((eff.bersaglio.lato, tgt["id"]))
            ctx.agiti += 1
            apply_op(ctx, src, tgt, eff, ab, tk, calo)
            if eff.figli and tgt.get("vivo", True) or eff.figli and eff.azione.op in ("danno", "esegui_sotto"):
                run_effects(ctx, src, eff.figli, [tgt["id"]], ab, p + ".f", False, only_event=None, ev_target=tgt)
            if eff.bersaglio.forma == "catena":
                calo *= max(0.0, 1 - eff.bersaglio.calo / 100)


def apply_op(ctx: Ctx, src: dict, tgt: dict, eff, ab: dict | None, key: str, calo: float = 1.0):
    a = eff.azione
    op = a.op
    s = ctx.s
    abn = ab["nome"] if ab else "Effetto"
    label = f"{abn} → {tgt['nome']}"
    f = eff.formula
    if op in ("danno", "danno_e_cura"):
        if not (f and f.tipo):  # D127: nessun danno senza tipo, e «magico» non è più il tipo di chi non ne indica uno
            ctx.log(f"{abn}: il danno non ha un tipo di danno e non agisce (D127).", "azione", "master")
            return
        raw = amount(ctx, f"danno:{key}", eff, src, tgt, ab, label) * calo
        got = deal(ctx, src, tgt, raw, f.tipo, f.penetrazione, eff.critico, key, label)
        if op == "danno_e_cura" and got > 0:
            heal(ctx, src, src, got * (a.pct or regola("danno_cura_quota")) / 100)
    elif op == "cura":
        v = amount(ctx, f"cura:{key}", eff, src, tgt, ab, label) * calo
        heal(ctx, src, tgt, v, a.eccesso_scudo, rialza=True)  # D399: rialza un alleato inerme
    elif op == "scudo":
        v = amount(ctx, f"scudo:{key}", eff, src, tgt, ab, label) * calo
        add_status(ctx, src, tgt, di_base(s, "scudo"), valore=v, turni=a.turni)
        ctx.tot(tgt["id"], "scudo", v)
    elif op == "status_applica":
        # D4, D131: l'applicazione nella forma comune; la durata vuota è quella suggerita dallo status, poi perenne
        ap = a.applicazione
        v = amount(ctx, f"val:{key}", eff, src, tgt, ab, label) if f else num(ap.valore)
        if f and f.base == VOCE_GUADAGNO and v == 0:  # D634: senza forza non c'è uno status da dare
            return
        sid = ST.risolvi(catalogo(s), ap.status_id)
        secondi, mantenuto = AP.durata(ap.model_dump(), ST.definizione(catalogo(s), sid).get("durata_suggerita_s"))
        add_status(ctx, src, tgt, ap.status_id if sid is None else sid, ap.stack, 0, v, a.stat, a.polarita,
                   durata_s=secondi or 0, finche_origine=mantenuto)
    elif op == "status_rimuovi":
        gone = togli(s, tgt, a.status)
        if gone:
            ctx.log_status(gone if all(x.get("nascosto") for x in gone) else [],
                           f"{tgt['nome']}: {nome_status(s, a.status)} rimosso.", None)
    elif op == "status_consuma":
        gone = togli(s, tgt, a.status)
        ctx.consumati = sum(x["stack"] for x in gone)
        if gone:
            ctx.log_status(gone if all(x.get("nascosto") for x in gone) else [],
                           f"{abn} consuma {ctx.consumati} stack di {nome_status(s, a.status)} su {tgt['nome']}.", None)
    elif op == "stat_mod":
        pol = "buono" if a.valore >= 0 else "cattivo"
        base = di_base(s, "stat_mod")
        # `a.stat` è una statistica di combattimento (vocabolario del motore) oppure il riferimento a una statistica
        # del catalogo: il motore confronta quel riferimento, mai un nome. Il nome serve solo all'etichetta mostrata
        add_status(ctx, src, tgt, base, 1, a.turni, a.valore, a.stat, pol,
                   etichetta=f"{ST.definizione(catalogo(s), base)['nome']}: {nome_voce(ab, a.stat)}")
    elif op == "evoca":
        cid = new_id(s, "e")
        evocato = nome_voce(ab, a.nome)
        dmg = (f.min, f.max if f.base == "intervallo" else f.min) if f else (0, 0)
        s["combattenti"][cid] = {
            # la specie evocata è una voce del bestiario, per id (`specie_id`); il nome è ciò che si mostra
            "id": cid, "nome": evocato, "specie_id": TD.voce_di(a.nome), "rif": f"evocazione:{cid}",
            "lato": src["lato"], "hp": a.hp, "hp_max": a.hp,
            "mp": 0, "mp_max": 0, "sp": 0, "sp_max": 0, "vivo": True, "tipo": "evocazione", "taglia": "Normale",
            "stat": {**default_stats(), "precisione": stat(src, "precisione", ctx.s),  # D461: il resto dalle regole
                     "iniziativa": stat(src, "iniziativa", ctx.s)},
            "arma": list(dmg), "posizione": src.get("posizione", "Mischia"), "status": [], "cooldown": {},
            "usi": {}, "contatori": {}, "storico": [], "mantenuti": [],
            "azioni": {"principale": 0, "bonus": 0, "reazione": 0},
            "abilita": [basic_attack(list(dmg), "fisico")] if dmg[1] else [],
            "evocazione": {"fonte": src["id"], "turni": a.turni}}
        order = s.setdefault("ordine", [])
        at = order.index(src["id"]) + 1 if src["id"] in order else len(order)
        order.insert(at, cid)
        if at <= s.get("turno", 0):
            s["turno"] = s.get("turno", 0) + 1
        ctx.log(f"{src['nome']} evoca {evocato} ({fmt(a.hp)} HP" + (f", {a.turni} turni" if a.turni else "") + ").",
                "azione")
    elif op == "sposta":
        if has(tgt, "immobilizzato"):
            fermi = statuses(tgt, "immobilizzato")
            ctx.log_status(fermi if all(x.get("nascosto") for x in fermi) else [],
                           f"{tgt['nome']} è immobilizzato e non si sposta.", f"{tgt['nome']} non si sposta.")
            return
        m = a.modo or "spingi"
        if m == "scambia":
            src["posizione"], tgt["posizione"] = tgt.get("posizione"), src.get("posizione")
        else:
            # Solo una posizione sull'asse della distanza si sposta; «Elevato» e «Coperto» restano (D524, B1: prima
            # diventavano «Media distanza»). Una posizione mancante vale «Mischia», come prima.
            cur = tgt.get("posizione") or DISTANZE[0]
            if cur in DISTANZE:
                i = DISTANZE.index(cur) + (1 if m == "spingi" else -1)
                tgt["posizione"] = DISTANZE[max(0, min(len(DISTANZE) - 1, i))]
        ctx.log(f"{tgt['nome']} → {tgt['posizione']}.", "azione")
    elif op == "interrompi":
        done = False
        for w in s.get("in_attesa") or []:
            if w.get("fonte") == tgt["id"] and w.get("tipo") == "canalizzazione" and not w.get("annullata"):
                w["annullata"] = True
                done = True
        if ctx.window and ctx.window.get("attore") == tgt["id"]:
            ctx.window["interrotta"] = True
            done = True
        if tgt.get("mantenuti"):
            tgt["mantenuti"] = []
            done = True
        ctx.log(f"{abn}: " + (f"{tgt['nome']} viene interrotto." if done else f"{tgt['nome']} non stava lanciando nulla."),
                "azione")
    elif op == "reindirizza":
        if ctx.window:
            ctx.window["reindirizza"] = src["id"] if tgt is src else tgt["id"]
            ctx.log(f"{abn}: il colpo viene reindirizzato su {s['combattenti'][ctx.window['reindirizza']]['nome']}.",
                    "azione")
    elif op == "dispel":
        want = "cattivo" if a.modo == "cattivi" else "buono"
        n = max(1, a.stack)
        cand = [x for x in tgt.get("status") or [] if x.get("polarita") == want and x.get("dispellabile", True)][:n]
        tgt["status"] = [x for x in tgt.get("status") or [] if x not in cand]
        if cand:
            ctx.log_nomi(cand, f"{abn}: {tgt['nome']} perde ", ".", senza=f"{abn}: {tgt['nome']} perde nulla.")
        else:
            ctx.log(f"{abn}: {tgt['nome']} perde nulla.", "status")
    elif op == "risorsa":
        k = a.risorsa or "mp"
        v = amount(ctx, f"ris:{key}", eff, src, tgt, ab, label) * calo
        m = a.modo or "dai"
        # Chi non possiede la risorsa non ne riceve e non ne perde (vale 0 su 0)
        tb, ta, tm = risorsa_di(ctx.s, tgt, k) or ({}, "att", "max")
        if m == "dai":
            got = min(v, num(tb.get(tm)) - num(tb.get(ta)))
            tb[ta] = num(tb.get(ta)) + max(0.0, got)
            ctx.log(f"{tgt['nome']} recupera {fmt(got)} {nome_risorsa(s, tgt, k)}.", "cura")
        else:
            got = min(v, num(tb.get(ta)))
            tb[ta] = num(tb.get(ta)) - got
            ctx.log(f"{tgt['nome']} perde {fmt(got)} {nome_risorsa(s, tgt, k)}.", "danno")
            if m == "ruba":
                sb, sa, sm = risorsa_di(ctx.s, src, k) or ({}, "att", "max")
                g2 = min(got, num(sb.get(sm)) - num(sb.get(sa)))
                sb[sa] = num(sb.get(sa)) + max(0.0, g2)
                ctx.log(f"{src['nome']} ruba {fmt(g2)} {nome_risorsa(s, tgt, k)}.", "cura")
            if tb is tgt and ta == "hp":
                check_death(ctx, src, tgt, got)
    elif op == "ruba_buff":
        buff = next((x for x in tgt.get("status") or [] if x.get("polarita") == "buono" and x.get("dispellabile", True)),
                    None)
        if buff:
            tgt["status"].remove(buff)
            buff["fonte"] = src["id"]
            buff.pop("abilita", None)  # per chi lo ruba l'origine è l'abilità con cui lo ha rubato (D55)
            buff.pop("specializzazioni", None)  # un dato di prima di D112, rimasto in uno stato salvato: non serve più
            if ctx.abilita:
                buff["abilita"] = dict(ctx.abilita)
            src.setdefault("status", []).append(buff)
            ctx.log_status([buff], f"{src['nome']} ruba {buff['nome']} a {tgt['nome']}.", None)
    elif op == "cd_mod":
        d = int(a.valore)
        for k in list((tgt.get("cooldown") or {}).keys()):
            tgt["cooldown"][k] = max(0, int(tgt["cooldown"][k]) + d)
            if tgt["cooldown"][k] == 0:
                del tgt["cooldown"][k]
                _ricarica_finita(tgt, k)
        ctx.log(f"{abn}: cooldown di {tgt['nome']} {'+' if d > 0 else ''}{d}.", "azione")
    elif op == "turno_mod":
        order = s["ordine"]
        m = a.modo or "extra"
        if m == "extra":
            tgt.setdefault("azioni", {})["principale"] = int(tgt["azioni"].get("principale", 0)) + max(1, int(a.valore or 1))
            ctx.log(f"{tgt['nome']} ottiene un'azione in più.", "azione")
        elif tgt["id"] in order:
            cur = order[s.get("turno", 0)]
            order.remove(tgt["id"])
            if m == "anticipa":
                order.insert(order.index(cur) + 1, tgt["id"])
            else:
                order.append(tgt["id"])
            s["turno"] = order.index(cur)
            ctx.log(f"{tgt['nome']}: turno {'anticipato' if m == 'anticipa' else 'ritardato'}.", "azione")
    elif op == "copia":
        last = next((h for h in reversed(tgt.get("storico") or []) if h.get("ev") == "lancio"), None)
        cab = ability(tgt, last["ab"]) if last else None
        if not cab:
            ctx.log(f"{abn}: {tgt['nome']} non ha usato abilità da copiare.", "azione")
            return
        ctx.log(f"{src['nome']} copia {cab['nome']}.", "azione")
        run_effects(ctx, src, mech_of(cab).effetti, [tgt["id"]], {**cab, "_m": mech_of(cab)}, key + ".copia", True)
    elif op == "campo":
        s.setdefault("campo", []).append({"nome": a.nome or abn, "turni": a.turni, "fonte": src["id"],
                                          "lato": src["lato"], "effetti": [e.model_dump(mode="json") for e in eff.figli]})
        ctx.log(f"Campo: {a.nome or abn}" + (f" ({a.turni} turni)" if a.turni else "") + ".", "azione")
    elif op == "esegui_sotto":
        if hp_pct(tgt) <= a.pct and tgt.get("vivo", True):
            # D130: l'esecuzione non è un danno. La vita va a zero: niente tipo, resistenze, scudi, invulnerabilità,
            # legame né inneschi del danno subìto. Restano gli effetti della morte (il salvavita, «quando muore»…)
            ctx.log(f"{abn}: esecuzione di {tgt['nome']}.", "colpo")
            tgt["hp"] = 0.0
            ctx.last_damage = ctx.overkill = 0.0
            check_death(ctx, src, tgt, 0.0)
        else:
            ctx.step(f"{tgt['nome']} sopra il {fmt(a.pct)}%: niente esecuzione")
    elif op == "resuscita":
        if not tgt.get("vivo", True):
            tgt["vivo"] = True
            tgt["hp"] = max(1.0, num(tgt["hp_max"]) * (a.pct or regola("resurrezione_vita")) / 100)
            ctx.log(f"{tgt['nome']} torna in vita.", "cura", vita=tgt)
            segna_caduta(s, tgt, "rialzato", src.get("id"))
    elif op == "salvavita":
        add_status(ctx, src, tgt, di_base(s, "salvavita"), turni=a.turni)
    elif op == "legame":
        add_status(ctx, src, tgt, di_base(s, "legame"), turni=a.turni, valore=a.pct or regola("legame_danno_diviso"))
    elif op == "riflesso":
        add_status(ctx, src, tgt, di_base(s, "riflesso"), turni=a.turni, valore=a.pct)
    elif op == "doma":
        soglia = a.pct or regola("doma_vita_massima")
        if hp_pct(tgt) > soglia:
            ctx.log(f"{tgt['nome']} è troppo in forze per essere domato.", "azione")
        elif ctx.check(f"doma:{key}", f"Domare {tgt['nome']}",
                       eff.probabilita if eff.probabilita < 100 else regola("doma_probabilita")):
            tgt["lato"] = src["lato"]
            tgt["status"] = [x for x in tgt.get("status") or [] if x.get("polarita") != "cattivo"]
            ctx.log(f"{tgt['nome']} è domato e passa con {src['nome']}.", "azione")
        else:
            ctx.log(f"{tgt['nome']} resiste.", "azione")
    elif op == "rivela":
        remove_status(tgt, lambda x: (x.get("mod") or {}).get("non_bersagliabile"))
        add_status(ctx, src, tgt, di_base(s, "rivelato"), turni=a.turni or int(regola("rivela_turni")))
        # D372: chi analizza vede intero il bersaglio (la visione, «rivelato»); il registro dice solo che è analizzato
        st = tgt.get("stat") or {}
        ctx.log(f"{tgt['nome']}: HP {fmt_res(tgt['hp'])}/{fmt(tgt['hp_max'])}, precisione {fmt(st.get('precisione', 0))}, "
                f"evasione {fmt(st.get('evasione', 0))}.", "azione",
                riserva={"di": [tgt["id"]], "campo": "statistiche", "alt": f"{src['nome']} analizza {tgt['nome']}."})
    elif op == "narrativo":
        ctx.log(f"{abn}: {a.testo or 'effetto descrittivo'}", "azione")
    if a.testo and op != "narrativo":
        ctx.log(a.testo, "azione")


# ---------- Eventi (trigger a catena) ----------

def listeners(c: dict) -> list[tuple[dict, Any]]:
    """Abilità del combattente che ascoltano eventi: passive, mantenute o a durata attiva."""
    active = {m.get("abilita") for m in c.get("mantenuti") or []}
    out = []
    for ab in c.get("abilita") or []:
        m = mech_of(ab)
        if m.tipo == "passiva" or kid(ab) in active:
            out.append((ab, m))
    return out


def risponde(e, ev: str, vita: tuple[float, float] | None) -> bool:
    """**L'effetto `e` ascolta questo evento?** Per la soglia di vita serve che il danno abbia attraversato la **sua**
    soglia: prima la vita era almeno a quella percentuale, dopo è sotto (`vita` = prima e dopo: `Ctx.accoda`)."""
    if e.trigger.evento != ev:
        return False
    return vita is None or vita[0] >= e.trigger.soglia > vita[1]


def drain(ctx: Ctx):
    while ctx.queue:
        ev, owner_id, other_id, azione, valori, vita = ctx.queue.pop(0)
        if ctx.depth >= MAX_CHAIN:
            ctx.queue.clear()
            ctx.log("Catena di effetti interrotta (troppi trigger in fila).", "avviso")
            return
        owner = ctx.s["combattenti"].get(owner_id)
        other = ctx.s["combattenti"].get(other_id)
        if not owner or (not owner.get("vivo", True) and ev != "muore"):
            continue
        # D112: l'evento si serve con l'azione che era in corso quando è nato. Chi viene colpito non sta agendo:
        # rispondono le sue abilità passive senza condizione d'uso (`vale`)
        qui = (ctx.azione, ctx.valori)
        ctx.azione, ctx.valori = azione, valori
        ctx.specchia()
        try:
            for ab, m in listeners(owner):
                # una volta per azione; di un'abilità con più soglie di vita, una volta per soglia
                effs = [e for e in m.effetti if risponde(e, ev, vita)
                        and (owner_id, kid(ab), ev, e.trigger.soglia) not in ctx.fired]
                if not effs or not vale(ctx, owner, ab) or not pronta(ctx, owner, ab, m):
                    continue
                ctx.fired.update((owner_id, kid(ab), ev, e.trigger.soglia) for e in effs)
                ctx.depth += 1
                ctx.log(f"{ab['nome']} di {owner['nome']} si attiva.", "trigger")
                with innesco(ctx, owner, ab, m):
                    for e in effs:
                        try:
                            run_effects(ctx, owner, [e], [other_id] if other else [], {**ab, "_m": m}, f"ev.{ev}", False,
                                        only_event=None, ev_target=other if other and other is not owner else None)
                        except EngineError:  # un innesco non sceglie il bersaglio: se non ne ha uno valido non agisce
                            ctx.log(f"{ab['nome']} di {owner['nome']}: nessun bersaglio valido, l'effetto non agisce.",
                                    "avviso")
                ctx.depth -= 1
        finally:
            ctx.azione, ctx.valori = qui
            ctx.specchia()


def enemy_acted(ctx: Ctx, actor: dict, kind: str):
    """Trappole e rune: scattano quando un nemico compie un'azione."""
    for w in list(ctx.s.get("in_attesa") or []):
        if w.get("tipo") != "trappola" or w.get("lato") == actor["lato"]:
            continue
        want = w.get("su", "")
        if want and want != kind:
            continue
        owner = ctx.s["combattenti"].get(w["fonte"])
        if not owner:
            continue
        ctx.s["in_attesa"].remove(w)
        ctx.log(f"Trappola {w.get('nome') or w.get('abilita', '')} di {owner['nome']} scatta su {actor['nome']}!", "trigger")
        e = Mech.model_validate({"effetti": [w["effetto"]]}).effetti[0]
        prima = ctx.abilita
        ctx.abilita = w.get("origine") or (dict(ORIGINE_IGNOTA) if w.get("abilita") else None)  # D55
        try:
            with ctx.agisce(owner, ability(owner, w.get("abilita")), w.get("uso")):  # D112: è ancora quell'azione
                run_effects(ctx, owner, [e], [actor["id"]], None, f"trap.{w['id']}", False, only_event=None,
                            ev_target=actor)
        finally:
            ctx.abilita = prima


# ---------- Azioni ----------

def new_id(s: dict, prefix: str) -> str:
    s["seq"] = int(s.get("seq", 0)) + 1
    return f"{prefix}{s['seq']}"


def basic_attack(arma: list, tipo: str = "fisico", nome: str = "Attacco") -> dict:
    lo, hi = (arma + [arma[0]])[:2] if arma else arma_predefinita()
    m = {"tipo": "attacco", "azione": "principale", "etichette": ["Arma"],
         "effetti": [{"azione": {"op": "danno"}, "bersaglio": {"portata": "mischia"},
                      "formula": {"base": "intervallo", "min": lo, "max": hi, "molt": "moltFis", "tipo": tipo}}]}
    return {"nome": nome, "grado": 1, "efficacia": 1, "mech": m, "base": True}


def current(s: dict) -> dict | None:
    order = s.get("ordine") or []
    if not order:
        return None
    return s["combattenti"].get(order[s.get("turno", 0) % len(order)])


def can_use(s: dict, c: dict, ab: dict, m: Mech, reaction: bool, force: bool) -> str | None:
    if not c.get("vivo", True):
        return f"{c['nome']} è inerme."
    if m.tipo == "passiva":
        return f"{ab['nome']} è una passiva: non si lancia."
    if has(c, "salta_turno"):
        nomi = ", ".join(x["nome"] for x in statuses(c, "salta_turno") if not x.get("nascosto"))  # D53
        return f"{c['nome']} non può agire" + (f" ({nomi})." if nomi else ".")
    if has(c, "silenzio") and m.tipo in ("incantesimo", "miracolo"):
        return f"{c['nome']} è silenziato."
    if has(c, "disarmo") and m.tipo == "attacco":
        return f"{c['nome']} è disarmato."
    if not force:
        cur = current(s)
        if reaction:
            if m.timing == "mio_turno":
                return f"{ab['nome']} non si può usare come reazione."
        elif cur is None or cur["id"] != c["id"]:
            if m.timing == "reazione":
                return f"{ab['nome']} si usa solo come reazione."
            return f"Non è il turno di {c['nome']}."
        elif m.timing == "reazione":
            return f"{ab['nome']} si usa solo come reazione."
    ku = chiave_uso(ab)  # D86: ricarica, usi e cariche sono dell'abilità, con qualunque istanza la si usi
    # D96: la ricarica blocca solo quando gli usi disponibili sono finiti; gli altri si usano mentre scorre
    if in_ricarica(c, ku) and usi_disponibili(s, c, ab) <= 0:
        cd = int((c.get("cooldown") or {}).get(ku, 0))
        if cd > 0:
            return f"{ab['nome']} è in ricarica ({cd} turni)."
        lunga = num((c.get("ricarica_lunga") or {}).get(ku))  # D73: tempo di gioco, non turni di questo scontro
        return f"{ab['nome']} è in ricarica: manca ancora {durata_circa(lunga)} di tempo di gioco."
    if m.usi and not usi_al_giorno(m) and int((c.get("usi") or {}).get(ku, 0)) >= m.usi.n:
        return f"{ab['nome']}: usi esauriti ({m.usi.n} per {m.usi.per})."
    for need in m.fusione:
        if not any(cita(need, kid(x), voci_di(x), ()) for x in c.get("abilita") or []):
            return f"{ab['nome']} è una fusione: serve conoscere {nome_citata(ab, need, c)}."
    for k in m.costi:
        if k.per != "lancio":
            continue
        if k.risorsa not in ("stack", "cariche") and risorsa_att(s, c, k.risorsa) < costo_di(s, c, ab, k):
            return (f"{nome_risorsa(s, c, k.risorsa)} insufficienti per {ab['nome']}: servono "
                    f"{fmt(costo_di(s, c, ab, k))}.")
        if k.risorsa == "stack" and sum(x["stack"] for x in portati(s, c, k.status)) < k.valore:
            return f"Servono {fmt(k.valore)} stack di {nome_status(s, k.status)}."
        if k.risorsa == "cariche" and num((c.get("cariche") or {}).get(ku, k.valore)) <= 0:
            return f"{ab['nome']}: cariche esaurite."
    if not force:
        slot = "reazione" if reaction else m.azione
        if slot != "libera":
            have = int((c.get("azioni") or {}).get(slot, 0)) + colpi_in_piu(c, m, slot)
            if have <= 0 and not (slot == "principale" and m.tipo == "incantesimo" and c.get("lancio_doppio")):
                return f"{c['nome']} ha già usato l'azione {slot} in questo turno."
    return None


def segna_uso(ctx: Ctx, c: dict, ab: dict, m: Mech) -> None:
    """**Un uso dell'abilità `ab`**: lo conta e, se è il caso, fa partire la sua ricarica come dice la meccanica `m`.
    È la parte di `pay` che non riguarda i costi; la usano anche `spendi`, quando un comportamento di una passiva si
    consuma (§13.1), e `innesco`, quando una passiva scatta (D642). Senza ricarica né usi scritti nella meccanica l'uso non fa partire nulla."""
    ku = chiave_uso(ab)  # D86: ciò che si conta sull'uso è dell'abilità, non dell'istanza
    cd = ricarica_di(m)  # D532: «N usi al giorno» è una ricarica di un giorno
    if cd.valore:
        # D96: la ricarica parte al primo uso fatto con tutti gli usi disponibili (1, senza un modificatore: D86);
        # gli altri usi non la toccano. Il conto vive con la ricarica: quando finisce, gli usi tornano tutti
        quanti = usi_per_ricarica(ctx.s, c, ab)
        fatti, parte = calcolo.conta_uso((c.get("usi_ricarica") or {}).get(ku), quanti, in_ricarica(c, ku))
        c.setdefault("usi_ricarica", {})[ku] = fatti
        if quanti > 1:  # chi salva la ricarica non conosce più i nodi del lancio (D527)
            c.setdefault("usi_max", {})[ku] = quanti
        else:
            (c.get("usi_max") or {}).pop(ku, None)
        if parte:
            if cd_lunga(cd):  # D73: si conta in secondi di tempo di gioco, anche dopo lo scontro
                c.setdefault("ricarica_lunga", {})[ku] = cd_secondi(cd)
            else:
                # D229: il turno dell'uso conta. Scala a fine turno di chi lancia, anche di quello in cui l'ha usata:
                # «ricarica 2 turni» usata al 1° turno è pronta al 3°, come i 12 s del nucleo (6 s a ogni fine turno)
                c.setdefault("cooldown", {})[ku] = cd.valore
        if quanti > 1:
            ctx.log(f"{ab['nome']}: uso {fatti} di {quanti}" + (", la ricarica parte." if parte else " in questa ricarica."),
                    "azione")
    if m.usi and not usi_al_giorno(m):
        c.setdefault("usi", {})[ku] = int((c.get("usi") or {}).get(ku, 0)) + 1
    c.setdefault("contatori", {})[ku] = int(c["contatori"].get(ku, 0)) + 1


def pay(ctx: Ctx, c: dict, ab: dict, m: Mech, reaction: bool, force: bool):
    ku = chiave_uso(ab)  # D86: ciò che si conta sull'uso è dell'abilità, non dell'istanza
    for k in m.costi:
        if k.per != "lancio":
            continue
        if k.risorsa not in ("stack", "cariche"):
            quanto = costo_di(ctx.s, c, ab, k)  # D112: i modificatori sul costo che valgono usando questa abilità
            if quanto != k.valore:
                ctx.step(f"Costo in {nome_risorsa(ctx.s, c, k.risorsa)}: {fmt(k.valore)} → {fmt(quanto)}")
            risorsa_togli(ctx.s, c, k.risorsa, quanto)
        elif k.risorsa == "stack":
            left = k.valore
            for x in portati(ctx.s, c, k.status):
                take = min(left, x["stack"])
                x["stack"] -= take
                left -= take
            c["status"] = [x for x in c.get("status") or [] if x["stack"] > 0]
        elif k.risorsa == "cariche":
            ch = c.setdefault("cariche", {})
            ch[ku] = num(ch.get(ku, k.valore)) - 1
    segna_uso(ctx, c, ab, m)
    if not force:
        slot = "reazione" if reaction else m.azione
        if slot != "libera":
            az = c.setdefault("azioni", {})
            if slot == "principale" and m.tipo == "incantesimo" and c.get("lancio_doppio"):
                c["lancio_doppio"] = False  # il secondo incantesimo dello stesso turno è gratis
            elif colpi_in_piu(c, m, slot):  # D679: prima il colpo in più, così l'azione resta per altro
                az["attacco"] = int(az["attacco"]) - 1
            else:
                az[slot] = int(az.get(slot, 0)) - 1
                if slot == "principale" and m.tipo == "incantesimo" and has(c, "lanci_doppi"):
                    c["lancio_doppio"] = True


def backlash_al_lancio(ctx: Ctx, actor: dict, ab: dict, m: Mech) -> dict | None:
    """**Il backlash al lancio** (D391, D395): una sola funzione di calcolo (`rules.backlash_esito`) con i pezzi che il
    paradigma ha preparato dai dati (`_uso.backlash`: lo scarto, la sfera pura, la coppia peggiore, le regole con lo
    status di ogni fascia e ciò che fa), i modificatori del rischio di chi lancia che valgono in questa azione
    (`modificatori_azione`: status addosso e abilità passive) e il rischio della meccanica. Se la probabilità è sopra
    0 si tira **una volta d100** (`ctx.check`: i dadi del tavolo valgono come per ogni tiro). Si tira **prima degli
    effetti**: la fascia decide che cosa fa l'incantesimo. Se avviene, a chi lancia:
    - si applica lo status della sua fascia, con l'abilità come origine, per la durata suggerita dallo status (i suoi
      modificatori sono i malus);
    - arriva il danno della fascia (la gravità × `danno`, `backlash_danno`) e, se la fascia lo dice, resta inerme;
    e `effetto.lancio` dice quanto dell'incantesimo va (1, ridotto, 0 = fallisce): lo legge `_cast`.
    Il Master toglie o cambia lo status come ogni status. Un'abilità che non viene dal catalogo (senza pezzi né
    regole) ha solo il rischio della meccanica: se avviene, decide il Master. Vale anche per una reazione (D395).
    L'esito va in `ctx.backlash`, per lo storico, con `fascia_applicata` (lo status messo addosso, o None)."""
    prep = (ab.get("_uso") or {}).get("backlash") or {}
    pezzi, regole = prep.get("pezzi"), prep.get("regole") or None
    azione = ctx.azione.get(actor.get("id"))
    mods = calcolo.per_rischio_backlash(modificatori_azione(ctx.s, actor, azione.get("attivi") if azione else None))
    esito = backlash_esito(pezzi, regole, mods, m.rischio)
    p = num(esito["probabilita"])
    if regole is None and p <= 0:
        return None
    avvenuto, tiro, applicata, danno = False, None, None, 0.0
    if p > 0:
        key = f"backlash:{kid(ab)}"
        avvenuto = ctx.check(key, f"Backlash ({fmt(p)}%)", p, want=False)
        tiro = ctx.used.get(key)
    if avvenuto:
        tab = catalogo(ctx.s)
        sid = esito.get("fascia")
        if sid is not None and not ST.definizione(tab, sid) and esito.get("fascia_chiave"):
            sid = (tab.get("base") or {}).get(FLAG_FASCIA + esito["fascia_chiave"])  # lo status di base, se è cambiato
        d = ST.definizione(tab, sid)
        if not d:
            gravita = f" (gravità {fmt(esito['gravita'])})" if esito.get("gravita") is not None else ""
            ctx.log(f"Backlash! {ab['nome']} sfugge al controllo di {actor['nome']}{gravita}: decide il Master.", "avviso")
        else:
            ctx.log(f"Backlash! {ab['nome']} sfugge al controllo di {actor['nome']}: gravità {fmt(esito['gravita'])}, "
                    f"{d.get('nome') or 'backlash'}: {testo_effetto_fascia(esito.get('effetto'))}.", "avviso")
            prima = ctx.abilita
            ctx.abilita = origine_di(ab)  # D55: lo status ricorda l'abilità lanciata
            try:
                if add_status(ctx, actor, actor, sid, durata_s=int(num(d.get("durata_suggerita_s")))) is not None:
                    applicata = sid
            finally:
                ctx.abilita = prima
            esito = {**esito, "fascia": sid}
        danno = backlash_danno(ctx, actor, esito.get("effetto"))
    # D421: la vita che il backlash ha tolto davvero (il danno della fascia e l'«inerme»): la correzione del Master
    # la restituisce o la toglie (app/uso.py `_allinea_esito`)
    rec = {"attore": actor.get("id"), "abilita": kid(ab),
           **backlash_registro(pezzi, regole, mods, m.rischio, esito, tiro=tiro, avvenuto=avvenuto),
           "fascia_applicata": applicata, "danno_applicato": round(num(danno), 6)}
    ctx.backlash.append(rec)
    return rec


def backlash_danno(ctx: Ctx, actor: dict, effetto: Mapping | None) -> float:
    """**Il danno della fascia a chi lancia** (D395): `danno_valore` (la gravità × il `danno` della fascia, un dato
    dello status) toglie vita direttamente, senza tipo, resistenze né scudi (è la magia di chi lancia che gli sfugge);
    con `a_terra` chi lancia resta inerme. La morte passa da `check_death`: un salvavita vale come sempre. Ritorna la
    vita tolta (D421)."""
    if not effetto or not actor.get("vivo", True):
        return 0.0
    v = num(effetto.get("danno_valore"))
    if v > 0:
        actor["hp"] = num(actor.get("hp")) - v
        ctx.tot(actor["id"], "danno", v)
        ctx.log(f"{actor['nome']} subisce {fmt(v)} danni dal backlash.", "danno", vita=actor)
    if effetto.get("a_terra") and num(actor.get("hp")) > 0:
        v += num(actor.get("hp"))
        actor["hp"] = 0.0
        ctx.log(f"Il backlash travolge {actor['nome']}.", "danno")
    if v > 0:
        check_death(ctx, actor, actor, v, autore=False)
    return v


def lancio_dopo_backlash(ctx: Ctx, actor: dict, ab: dict, rec: Mapping | None) -> dict | None:
    """**Che cosa fa l'incantesimo dopo il backlash** (D395): lo dice la fascia del backlash avvenuto (`effetto.lancio`,
    un dato del suo status). 1 o nessun backlash: l'abilità com'è; fra 0 e 1: la stessa abilità con `_uso.lancio`,
    che riduce ogni numero degli effetti (`ridotto`); 0: None, l'incantesimo fallisce (il registro lo dice)."""
    e = (rec or {}).get("effetto") if (rec or {}).get("avvenuto") else None
    f = 1.0 if not e else max(0.0, min(1.0, num(e.get("lancio", 1))))
    if f >= 1:
        return ab
    if f <= 0:
        ctx.log(f"{ab['nome']} fallisce: nessun effetto.", "avviso")
        return None
    return {**ab, "_uso": {**(ab.get("_uso") or {}), "lancio": f}}


def backlash_di(res: Mapping | None, attore: str | None) -> dict | None:
    """Il backlash del lancio di `attore` in un esito del motore (`act`, `react`), per lo storico (D391); None se quel
    lancio non ne aveva."""
    return next((b for b in (res or {}).get("backlash") or [] if b.get("attore") == attore), None)


def reveal(ctx: Ctx, c: dict, before: list[dict]):
    """Dopo aver agito: finiscono gli status che si rompono agendo e che c'erano già prima dell'azione
    (l'invisibilità vale ancora per il colpo; quella appena lanciata resta)."""
    gone = [x for x in statuses(c, "si_rompe_agisce") if any(x is b for b in before)]
    for x in gone:
        ctx.log_status([x], f"{c['nome']} non è più {x['nome'].lower()}.", None)
    remove_status(c, lambda x: any(x is g for g in gone))


def cast(ctx: Ctx, actor: dict, ab: dict, m: Mech, chosen: list[str], reaction: bool, force: bool,
         window: dict | None = None):
    """Esegue un'abilità già validata e pagata. **È un'azione di `actor`** (D112): per tutta la sua durata, compresi
    gli eventi che fa nascere, le sue abilità passive con una condizione d'uso valgono se l'abilità che indicano è in
    uso; chi viene colpito non sta agendo, e risponde con le sue abilità passive senza condizione d'uso."""
    with ctx.agisce(actor, ab):
        _cast(ctx, actor, ab, m, chosen, reaction, force)


def _oggetto_usato(actor: dict, ab: dict, m: Mech) -> dict | None:
    """L'uso dell'oggetto che lavora in questa azione: `ab` stessa, o quello dell'arma pronta se la formula la legge."""
    if ab.get("oggetto_istanza_id") is not None:
        return ab
    if any(e.formula is not None and e.formula.base == "arma" for e in tutti_gli_effetti(m)):
        return next((x for x in actor.get("abilita") or [] if x.get("oggetto_istanza_id") is not None and x.get("arma")), None)
    return None


def _usa_oggetto(s: dict, actor: dict, ab: dict, m: Mech) -> None:
    """D716: quale copia si usa in questa azione. La consuma chi salva (app/portatore_motore.py)."""
    usato = _oggetto_usato(actor, ab, m)
    if usato is not None:
        s.setdefault("logorio", {}).setdefault(actor["id"], []).append(usato["oggetto_istanza_id"])


def _agisci(ctx: Ctx, actor: dict, ab: dict, m: Mech, chosen: list[str], path: str, roll_hit: bool,
            only_event: str | None = "al_lancio") -> None:
    """Gli effetti dell'azione che si compie adesso, ciò che l'oggetto usato passa (D724), e quelli che aggiungono le passive di chi
    agisce (D112)."""
    ctx.raggiunti, ctx.percorso = [] if ctx.mode == "real" else None, path
    try:
        run_effects(ctx, actor, m.effetti, chosen, {**ab, "_m": m}, path, roll_hit, only_event)
        passa_effetti(ctx, actor, ab, m, chosen)
    finally:
        ctx.raggiunti = None
    effetti_aggiunti(ctx, actor, ab, chosen, roll_hit)


def _cast(ctx: Ctx, actor: dict, ab: dict, m: Mech, chosen: list[str], reaction: bool, force: bool):
    s = ctx.s
    _usa_oggetto(s, actor, ab, m)
    ab = {**ab, "_m": m}
    hidden = list(statuses(actor, "si_rompe_agisce"))
    bonus_lv = 0
    # D368: le etichette per riferimento, più il nome scritto (una meccanica fuori dal catalogo): `etichetta_di`
    my_tags = etichette_di(s, m.etichette) | {_tag(t) for t in m.etichette}
    for other in actor.get("abilita") or []:
        if not vale(ctx, actor, other):
            continue
        for r in mech_of(other).rider:
            if {_tag(r.etichetta), etichetta_di(s, r.etichetta)} & my_tags and r.grado:
                bonus_lv += r.grado
    if bonus_lv:
        ab["efficacia"] = num(ab.get("efficacia") or ab.get("grado") or 1) + bonus_lv
        ctx.step(f"Potenziamento: grado +{bonus_lv}")
    ctx.log(f"{actor['nome']} usa {ab['nome']}" + (f" su {s['oggetti'][ctx.oggetto]['nome']}" if ctx.oggetto in (s.get("oggetti") or {}) else  # D714
        " su " + ", ".join(s["combattenti"][x]["nome"] for x in chosen if x in s["combattenti"]) if chosen else "") + ".",
        "azione")
    for nota in (ab.get("_uso") or {}).get("note") or []:  # il paradigma scelto e l'overcast (D10, D30)
        # D354 (prova «Magia», B2): le righe dicono le abilità e i gradi di chi lancia; chi non ne vede esatte le
        # abilità non le legge
        ctx.log(str(nota), "avviso", riserva={"di": [actor["id"]], "campo": "abilita", "alt": ""})
    remember(s, actor, "lancio", ab=kid(ab), voce=voci_di(ab) or None, bersagli=list(chosen), tags=sorted(my_tags))
    ab = lancio_dopo_backlash(ctx, actor, ab, backlash_al_lancio(ctx, actor, ab, m))
    if ab is None:  # D395: la fascia fa fallire l'incantesimo, nessun effetto sui bersagli
        enemy_acted(ctx, actor, "lancio" if m.tipo in ("incantesimo", "miracolo") else "attacco")
        drain(ctx)
        reveal(ctx, actor, hidden)
        return
    tl = tempo_di_lancio(ctx, actor, ab) if s.get("strutturato") else 1  # D433: fuori dagli scontri è informazione
    if tl > 1 and not reaction and m.durata.tipo != "canalizzato":
        # D433: un tempo di lancio sopra 1 turno è una canalizzazione. Chi lancia resta impegnato per quei turni (il
        # turno del lancio è il primo), l'effetto arriva alla fine dell'ultimo; la interrompe ciò che interrompe ogni
        # canalizzazione (l'effetto «interrompi», uno status che fa saltare il turno, il Master)
        s.setdefault("in_attesa", []).append({
            "id": new_id(s, "c"), "tipo": "canalizzazione", "lancio": True, "fonte": actor["id"], "abilita": kid(ab),
            "nome": ab["nome"], "uso": uso_di(ab), "turni": tl - 1, "tempo_lancio": tl, "bersagli": list(chosen),
            **({"oggetto": ctx.oggetto} if ctx.oggetto else {}),
            "interrompibile": True})
        ctx.log(f"{actor['nome']} comincia a lanciare {ab['nome']}: {tl} turni.", "azione")
        reveal(ctx, actor, hidden)
        return
    if m.durata.tipo == "canalizzato":
        s.setdefault("in_attesa", []).append({
            "id": new_id(s, "c"), "tipo": "canalizzazione", "fonte": actor["id"], "abilita": kid(ab), "nome": ab["nome"],
            "uso": uso_di(ab), **({"oggetto": ctx.oggetto} if ctx.oggetto else {}),
            "turni": m.durata.turni, "bersagli": list(chosen), "interrompibile": m.durata.interrompibile})
        ctx.log(f"{actor['nome']} canalizza {ab['nome']} ({m.durata.turni} turni).", "azione")
        reveal(ctx, actor, hidden)
        return
    ctx.gia_a_terra = {k for k, c in s["combattenti"].items() if not c.get("vivo", True)}
    effs = m.effetti
    trap_effs = [e for e in effs if e.trigger.evento == "azione_nemica"]
    for e in trap_effs:
        s.setdefault("in_attesa", []).append({
            "id": new_id(s, "t"), "tipo": "trappola", "fonte": actor["id"], "lato": actor["lato"],
            "abilita": kid(ab), "nome": ab["nome"], "origine": origine_di(ab), "uso": uso_di(ab),
            "su": e.trigger.abilita,
            "effetto": e.model_dump(mode="json")})
        ctx.log(f"{actor['nome']} piazza {ab['nome']}.", "azione")
    if m.durata.tipo in ("mantenuto", "turni"):
        actor.setdefault("mantenuti", [])
        actor["mantenuti"] = [x for x in actor["mantenuti"] if x["abilita"] != kid(ab)]
        actor["mantenuti"].append({"abilita": kid(ab), "nome": ab["nome"], "uso": uso_di(ab), "turni": 0,
                                   "bersagli": list(chosen),
                                   "resta": m.durata.turni if m.durata.tipo == "turni" else 0})
    _agisci(ctx, actor, ab, m, chosen, "a", m.tiro_colpire and not reaction)
    # Interazioni: combo con un'abilità usata poco prima
    for it in m.interazioni:
        prev = [h for h in history(actor, "lancio", it.entro_turni, s.get("round", 1), it.dopo)
                if h.get("ab") != kid(ab)]
        if not prev:
            continue
        if it.consuma_status:
            targets = [s["combattenti"][x] for x in chosen if x in s["combattenti"]]
            if not any(portati(s, t, it.consuma_status) for t in targets):
                continue
            for t in targets:
                gone = togli(s, t, it.consuma_status)
                ctx.consumati = sum(x["stack"] for x in gone)
        ctx.log(f"Combo: {ab['nome']} dopo {nome_citata(ab, it.dopo, actor)}.", "trigger")
        run_effects(ctx, actor, [it.effetto], chosen, ab, "combo", False, only_event=None)
    # Rider: effetti agganciati alle etichette
    for other in actor.get("abilita") or []:
        om = mech_of(other)
        if kid(other) == kid(ab) or not vale(ctx, actor, other) or not pronta(ctx, actor, other, om):
            continue
        with innesco(ctx, actor, other, om):
            for r in om.rider:
                if r.effetto and {_tag(r.etichetta), etichetta_di(s, r.etichetta)} & my_tags:
                    ctx.log(f"{other['nome']}: effetto aggiunto a {ab['nome']}.", "trigger")
                    run_effects(ctx, actor, [r.effetto], chosen, con_miracolo(other, om, ab),
                                "rider." + kid(other), False, only_event=None)
    # Abilità che ascoltano un lancio specifico
    for o_ab, om in listeners(actor):
        if not pronta(ctx, actor, o_ab, om):
            continue
        with innesco(ctx, actor, o_ab, om):
            for e in om.effetti:
                if e.trigger.evento == "dopo_abilita" and kid(o_ab) != kid(ab) and vale(ctx, actor, o_ab) \
                        and cita(e.trigger.abilita, kid(ab), voci_di(ab), my_tags):
                    ctx.log(f"{o_ab['nome']} si attiva dopo {ab['nome']}.", "trigger")
                    run_effects(ctx, actor, [e], chosen, con_miracolo(o_ab, om, ab), "dopo", False, only_event=None)
    kind = "lancio" if m.tipo in ("incantesimo", "miracolo") else "attacco"
    enemy_acted(ctx, actor, kind)
    drain(ctx)
    reveal(ctx, actor, hidden)


def reaction_candidates(s: dict, actor: dict, targets: list[str], kind: str = "") -> list[dict]:
    """Chi può reagire a un'azione di `actor`: i nemici di actor con un'abilità reazione pronta.
    Le reazioni fatte solo di «interrompi» (counterspell) non rispondono agli attacchi con l'arma."""
    out = []
    for c in enemies_of(s, actor):
        if int((c.get("azioni") or {}).get("reazione", 0)) <= 0 or has(c, "salta_turno"):
            continue
        for ab in c.get("abilita") or []:
            if ab.get("improvvisato"):  # D401: un improvvisato si lancia una volta, non risponde dopo
                continue
            m = mech_of(ab)
            if kind == "attacco" and m.effetti and all(e.azione.op == "interrompi" for e in m.effetti):
                continue
            if m.timing in ("reazione", "entrambi") and m.tipo != "passiva" \
                    and can_use(s, c, ab, m, True, False) is None:
                out.append({"id": c["id"], "nome": c["nome"], "abilita": kid(ab), "nome_abilita": ab["nome"],
                            "bersaglio": c["id"] in targets})
        # D439: chi ha la capacità di improvvisare una reazione (un'abilità con il flag, che il nucleo segna sul
        # combattente) può rispondere con un incantesimo dato al momento: lo applica il Master
        if c.get("reazione_improvvisata") and c.get("vivo", True) and not has(c, "silenzio"):
            out.append({"id": c["id"], "nome": c["nome"], "abilita": "", "nome_abilita": "Improvvisa",
                        "improvvisata": True, "bersaglio": c["id"] in targets})
    return out


def act(state: dict, azione: dict, rng: random.Random | None = None, tiri: dict | None = None,
        mode: str = "real", reactions: bool = True, riusa: dict | None = None,
        contrari: frozenset[str] = frozenset()) -> dict:
    """Usa un'abilità. azione = {attore, abilita (la chiave: `kid`), bersagli[], forza?, uso?}. `uso` = il grado
    scelto all'uso, già verificato da chi chiama (app/uso.py): {grado, efficacia, note[]}. `riusa` (D552) = i tiri
    dell'azione annullata, se è la stessa: valgono al posto dei dadi del server, dopo quelli dati a mano. Modifica
    `state` e restituisce {esito: "ok"|"reazione", eventi, passi, richieste, totali, finestra?}."""
    ctx = Ctx(state, tiri, rng, mode, contrari)
    ctx.riusa = {str(k): v for k, v in (riusa or {}).items()}
    actor = C(state, str(azione.get("attore") or ""))
    ab = ability(actor, str(azione.get("abilita") or ""))
    if not ab:
        raise EngineError(f"{actor['nome']} non ha questa abilità: si usano solo le abilità del catalogo che conosce.")
    ab = con_uso(ab, azione.get("uso"))
    m = mech_of(ab)
    force = bool(azione.get("forza"))
    chosen = [str(x) for x in azione.get("bersagli") or []][:20]
    err = can_use(state, actor, ab, m, False, force)
    if err:
        raise EngineError(err)
    ctx.oggetto = _quale_oggetto(state, m, azione)
    start = len(state.get("registro") or [])
    if azione.get("stordire"):  # D506
        ctx.stordire = actor["id"]
    pay(ctx, actor, ab, m, False, force)
    if reactions and mode == "real":
        cands = reaction_candidates(state, actor, chosen, m.tipo)
        if cands:
            w = {"id": new_id(state, "r"), "tipo": "reazione", "attore": actor["id"], "abilita": kid(ab),
                 "nome": ab["nome"], "uso": ab.get("_uso"), "stordire": bool(azione.get("stordire")),
                 **({"oggetto": ctx.oggetto} if ctx.oggetto else {}),
                 "bersagli": chosen, "candidati": cands, "tiri": dict(tiri or {})}
            state.setdefault("in_attesa", []).append(w)
            ctx.log(f"{actor['nome']} sta per usare {ab['nome']}: finestra di reazione.", "avviso")
            return {"esito": "reazione", "finestra": w, "eventi": state["registro"][start:], "passi": ctx.steps, "passi_vista": ctx.steps_vista,
                    "richieste": ctx.requests, "totali": ctx.totals}
    cast(ctx, actor, ab, m, chosen, False, force)
    ctx.segna_a_mano()
    ctx.segna_tiri()
    if ctx.riusati:  # D552: si vede che i dadi sono quelli dell'azione annullata
        ctx.log("Stessi dadi dell'azione annullata.", "avviso")
    return {"esito": "ok", "eventi": state["registro"][start:], "passi": ctx.steps, "passi_vista": ctx.steps_vista, "richieste": ctx.requests,
            "totali": ctx.totals, "tiri_usati": ctx.used, "tiri_a_mano": list(ctx.a_mano), "backlash": ctx.backlash}


def _quale_oggetto(state: dict, m, azione: dict) -> str | None:
    """La copia su cui si usa l'abilità, se agisce su un oggetto (D714): va scelta prima di pagarla."""
    if all(e.bersaglio.lato != SU_OGGETTO for e in m.effetti):
        return None
    cid = azione.get("oggetto")
    if cid not in (state.get("oggetti") or {}):
        raise EngineError("Scegli su quale oggetto.")
    return cid


def react(state: dict, finestra_id: str, reazione: dict | None, rng: random.Random | None = None,
          tiri: dict | None = None) -> dict:
    """Chiude una finestra di reazione: `reazione` = {attore, abilita, bersagli?} oppure None (nessuno reagisce)."""
    w = next((x for x in state.get("in_attesa") or [] if x.get("id") == finestra_id and x.get("tipo") == "reazione"),
             None)
    if not w:
        raise EngineError("Finestra di reazione chiusa o inesistente.")
    ctx = Ctx(state, {**(w.get("tiri") or {}), **(tiri or {})}, rng)
    start = len(state.get("registro") or [])
    state["in_attesa"].remove(w)
    ctx.window = w
    if reazione:
        r = C(state, str(reazione.get("attore") or ""))
        rab = con_uso(ability(r, str(reazione.get("abilita") or "")), reazione.get("uso"))
        if not rab:
            raise EngineError("Abilità di reazione sconosciuta.")
        rm = mech_of(rab)
        err = can_use(state, r, rab, rm, True, False)
        if err:
            raise EngineError(err)
        ctx.oggetto = _quale_oggetto(state, rm, reazione)
        hidden_r = list(statuses(r, "si_rompe_agisce"))
        pay(ctx, r, rab, rm, True, False)
        targets = [str(x) for x in reazione.get("bersagli") or []] or [w["attore"]]
        ctx.log(f"{r['nome']} reagisce con {rab['nome']}.", "azione")
        remember(state, r, "lancio", ab=kid(rab), voce=rab.get("abilita_id"), bersagli=targets)
        with ctx.agisce(r, rab):  # D112: reagire è un'azione di chi reagisce, compiuta con quell'abilità
            # D395: chi reagisce tira il backlash come in ogni lancio, con la stessa funzione
            rab = lancio_dopo_backlash(ctx, r, rab, backlash_al_lancio(ctx, r, rab, rm))
            if rab is not None:
                _agisci(ctx, r, rab, rm, targets, "rea", False, None)
            drain(ctx)
        reveal(ctx, r, hidden_r)
    actor = state["combattenti"].get(w["attore"])
    ab = con_uso(ability(actor, w["abilita"]), w.get("uso")) if actor else None
    if w.get("interrotta") or not actor or not actor.get("vivo", True) or ab is None:
        ctx.log(f"{w.get('nome') or w['abilita']} viene annullato.", "azione")
    else:
        chosen = list(w["bersagli"])
        if w.get("reindirizza"):
            chosen = [w["reindirizza"]]
        ctx.stordire = actor["id"] if w.get("stordire") else ""  # D506
        ctx.oggetto = w.get("oggetto")  # D714
        cast(ctx, actor, ab, mech_of(ab), chosen, False, True)
    ctx.segna_a_mano()
    ctx.segna_tiri()
    return {"esito": "ok", "eventi": state["registro"][start:], "passi": ctx.steps, "passi_vista": ctx.steps_vista, "richieste": ctx.requests,
            "totali": ctx.totals, "tiri_a_mano": list(ctx.a_mano), "backlash": ctx.backlash}


def preview(state: dict, azione: dict) -> dict:
    """Stima senza toccare lo stato: due risoluzioni su copie (tiri al minimo e al massimo)."""
    lo_s, hi_s = copy.deepcopy(state), copy.deepcopy(state)
    lo = act(lo_s, azione, mode="min", reactions=False)
    hi = act(hi_s, azione, mode="max", reactions=False)
    actor = state["combattenti"].get(str(azione.get("attore")))
    pab = ability(actor, str(azione.get("abilita") or "")) if actor else None
    reactors = reaction_candidates(state, actor, [str(x) for x in azione.get("bersagli") or []],
                                   mech_of(pab).tipo if pab else "") if actor else []
    stima = {}
    for cid in set(lo["totali"]) | set(hi["totali"]):
        a, b = lo["totali"].get(cid, {}), hi["totali"].get(cid, {})
        stima[cid] = {k: [rnd(a.get(k, 0)), rnd(b.get(k, 0))] for k in set(a) | set(b)}
    # D506: la probabilità di colpire ogni bersaglio (la soglia del motore sul d100), che il giocatore vede sempre
    colpire = {r["key"].removeprefix("colpo:"): r["soglia"] for r in hi["richieste"]
               if str(r.get("key") or "").startswith("colpo:") and r.get("soglia") is not None}
    # D555: e la probabilità del critico su ognuno (la soglia più alta fra i suoi colpi, se ne ha più d'uno)
    critico: dict[str, float] = {}
    for r in hi["richieste"]:
        k = str(r.get("key") or "")
        if k.startswith("crit:") and r.get("soglia") is not None:
            cid = k.rsplit(":", 1)[-1]
            if cid not in (state.get("combattenti") or {}):  # un danno di rimbalzo (legame, riflesso) non è un colpo
                continue
            critico[cid] = max(critico.get(cid, 0.0), r["soglia"])
    return {"passi": hi["passi"], "passi_vista": hi["passi_vista"], "richieste": hi["richieste"], "stima": stima, "eventi": hi["eventi"],
            "reazioni": reactors, "colpire": colpire, "critico": critico}


def atteso(state: dict, azione: dict, richieste: list[dict]) -> dict[str, dict[str, float]]:
    """Il valore medio di ciò che ogni combattente riceve se il colpo va a segno: {id: {danno|cura…: valore}}, a metà
    fra il minimo e il massimo, con critici e blocchi pesati per la loro probabilità. Ogni esito lo risolve il motore,
    così il critico raddoppia il colpo **prima** della difesa e un colpo bloccato non fa niente, come in `deal`.
    `richieste` = i tiri della stima (`preview`): una probabilità che chi legge non vede (`None`) non si conta.
    I tiri con le stesse probabilità si provano insieme: di solito sono due esiti in più."""
    def media(contrari: frozenset[str] = frozenset()) -> dict[str, dict[str, float]]:
        out: dict[str, dict[str, float]] = {}
        for mode in ("min", "max"):
            tot = act(copy.deepcopy(state), azione, mode=mode, reactions=False, contrari=contrari)["totali"]
            for cid, t in tot.items():
                for k, v in t.items():
                    per = out.setdefault(cid, {})
                    per[k] = per.get(k, 0.0) + num(v) / 2
        return out

    # la probabilità di critico e di blocco di ogni colpo: le due chiavi finiscono allo stesso modo (`deal`)
    prob: dict[str, dict[str, float]] = {}
    for r in richieste:
        tiro, _, colpo = str(r.get("key") or "").partition(":")
        if tiro in ("crit", "blocco") and r.get("soglia") is not None:
            prob.setdefault(colpo, {})[tiro] = max(0.0, min(100.0, num(r["soglia"]))) / 100
    gruppi: dict[tuple[float, float], list[str]] = {}
    for colpo, p in prob.items():
        gruppi.setdefault((p.get("crit", 0.0), p.get("blocco", 0.0)), []).append(colpo)

    base = media()
    out = copy.deepcopy(base)
    for (crit, blocco), colpi in gruppi.items():
        for tiro, peso in (("crit", crit * (1 - blocco)), ("blocco", blocco)):
            if not peso:
                continue
            esito = media(frozenset(f"{tiro}:{x}" for x in colpi))
            for cid in set(base) | set(esito):
                prima, dopo = base.get(cid, {}), esito.get(cid, {})
                for k in set(prima) | set(dopo):
                    per = out.setdefault(cid, {})
                    per[k] = per.get(k, 0.0) + peso * (dopo.get(k, 0.0) - prima.get(k, 0.0))
    return out


def toggle_off(state: dict, attore: str, abilita: str) -> dict:
    c = C(state, attore)
    before = len(c.get("mantenuti") or [])
    via = [x for x in c.get("mantenuti") or [] if str(x["abilita"]).lower() == str(abilita).lower()]
    c["mantenuti"] = [x for x in c.get("mantenuti") or [] if str(x["abilita"]).lower() != str(abilita).lower()]
    if len(c["mantenuti"]) == before:
        raise EngineError(f"{c['nome']} non sta mantenendo questa abilità.")
    ctx = Ctx(state, None, None)
    ctx.log(f"{c['nome']} smette di mantenere {via[0].get('nome') or via[0]['abilita']}.", "azione")
    lascia_mantenuti(ctx, c, su_se=True, chiave=str(via[0]["abilita"]))  # D124: e gli status che quell'abilità mantiene
    return {"esito": "ok"}


# ---------- Turni ----------

def autore_di(s: dict, c: dict, st: dict) -> dict | None:
    """**Chi ha messo lo status `st` addosso a `c`, fra i combattenti dello stato** (D220): il combattente `fonte`;
    altrimenti quello che è il portatore che l'istanza ricorda come chi l'ha causato (D55, D124: `usata_da_pg`,
    `usata_da`, chi lo mantiene), anche lo stesso `c`. Il danno o la cura a turno di una passiva sono del portatore
    stesso. None = non si sa: il Master a mano, il programma, un tratto, chi l'ha causato non è nello stato (fuori
    dagli scontri lo stato ha solo il portatore)."""
    cs = s.get("combattenti") or {}
    if st.get("fonte") and st["fonte"] in cs:
        return cs[st["fonte"]]
    if st.get("passiva") is not None:
        return c
    chi = {"pg_id": st["usata_da_pg"]} if st.get("usata_da_pg") is not None \
        else st.get("usata_da") or (st.get("finche_origine") or {}).get("chi")
    if not chi:
        return None
    return next((x for x in cs.values() if ST.portatore_di(x) == chi), None)


def scatto_status(ctx: Ctx, c: dict, st: dict) -> None:
    """Lo scatto di un danno o di una cura a turno (flag `tick_danno`, `tick_cura`): `valore` × stack, con le regole
    di ogni danno nel tempo (resistenze, scudi, anti-cura; niente critico, blocco né difesa). È l'unico calcolo: lo
    usano l'inizio del turno in uno scontro e il tempo che passa fuori dagli scontri (D48, app/status_istanze.py).
    Se lo status è nascosto al giocatore (D53) le righe che lo nominano sono solo per il Master: i giocatori leggono
    quanti HP cambiano, senza il perché.
    Con `tick_percento` il valore è una percentuale della vita massima di chi lo subisce (D703).
    Il danno ha il tipo che lo status (o la passiva, D121) dichiara (D127): senza, non scatta e il Master lo legge.
    **D220**: chi colpisce è chi ha messo lo status (`autore_di`); se non si sa, il danno fa scattare solo ciò che è
    di chi lo subisce («quando vieni colpito», la soglia di vita): il portatore non conta come chi colpisce."""
    mod = {f: porta(c, st, f) for f in ("tick_danno", "tick_cura")}  # D112: con la condizione d'uso, se c'è
    v = num(st.get("valore")) * max(1, int(st.get("stack", 1)))
    if porta(c, st, "tick_percento"):  # D703: il valore è una percentuale della vita massima
        v = num(c.get("hp_max")) * v / 100
    if v <= 0 or not (mod.get("tick_danno") or mod.get("tick_cura")):
        return
    autore = autore_di(ctx.s, c, st)
    fonte = autore or c
    hp, vivo = num(c.get("hp")), c.get("vivo", True)
    era, ctx.nascosto = ctx.nascosto, ctx.nascosto or bool(st.get("nascosto"))
    try:
        tipo = tipo_inflitto(ctx.s, st, "tick_danno") if mod.get("tick_danno") else None
        if mod.get("tick_danno") and tipo is None:  # D127: nessun danno senza tipo, e nessun tipo predefinito
            ctx.log(f"{st['nome']}: il danno a turno non ha un tipo di danno e non agisce (D127).", "status", "master")
        elif mod.get("tick_danno"):
            ctx.log(f"{st['nome']} su {c['nome']}.", "status")
            deal(ctx, fonte, c, v, tipo, key=f"tick.{st['nome']}.{c['id']}", label=st["nome"], dot=True,
                 autore=autore is not None)
        if mod.get("tick_cura"):
            heal(ctx, fonte, c, v)
    finally:
        ctx.nascosto = era
    if st.get("nascosto") and not era:
        d = num(c.get("hp")) - hp
        if d < 0:
            ctx.log(f"{c['nome']} subisce {fmt(-d)} danni.", "danno", "giocatori", vita=c)
        elif d > 0:
            ctx.log(f"{c['nome']} recupera {fmt(d)} HP.", "cura", "giocatori", vita=c)
        if vivo and not c.get("vivo", True):
            ctx.log(f"{c['nome']} è inerme.", "morte", "giocatori")


def azioni_del_turno(principali: int = 0, reazioni: int = 0) -> dict:
    """Le azioni di un combattente al suo turno (regole `scontro_…`, D528; una per tipo nel seme), con quelle in più."""
    return {"principale": int(regola("scontro_azioni_principali")) + principali,
            "bonus": int(regola("scontro_azioni_bonus")), "reazione": int(regola("scontro_reazioni")) + reazioni}


def attacchi_in_piu(s: dict, c: dict) -> None:
    """**I colpi d'arma in più di questo turno** (D679): gli «Attacchi per turno» oltre al primo. La parte che avanza si
    somma al turno dopo, senza tirare: con 1,45 attacchi il secondo colpo arriva al 3º turno, al 5º, al 7º…
    `azioni.attacco` = quanti ne restano adesso, `azioni.attacco_prossimo` = quanti ne avrà al prossimo turno se niente
    cambia; mancano se sono zero. Chi non ha la statistica (creature, chi non ha una scheda) ne ha uno solo."""
    oltre = max(0.0, stat(c, ATTACCHI, s) - 1)
    conto = round(num(c.pop("attacchi_resto", 0)) + oltre, 6)
    resto = round(conto - int(conto), 6)
    if resto:
        c["attacchi_resto"] = resto
    for campo, n in (("attacco", int(conto)), ("attacco_prossimo", int(round(resto + oltre, 6)))):
        if n:
            c["azioni"][campo] = n


def colpi_in_piu(c: dict, m: Mech, slot: str) -> int:
    """Quanti colpi in più può spendere adesso quella meccanica: solo un attacco con l'arma che costa l'azione
    principale (D679)."""
    return int((c.get("azioni") or {}).get("attacco", 0)) if slot == "principale" and m.tipo == "attacco" else 0


def start_turn(ctx: Ctx, c: dict):
    s = ctx.s
    extra = sum(int(num(x.get("valore") or 1)) for x in statuses(c, "azioni_extra"))
    rex = sum(int(num(x.get("valore") or 1)) for x in statuses(c, "reazioni_extra"))
    c["azioni"] = azioni_del_turno(extra, rex)
    attacchi_in_piu(s, c)
    c["lancio_doppio"] = False
    # D112: scattano gli status addosso e i danni o le cure a turno di una passiva avuta da un'altra fonte
    # D120: e quelli che le istanze portano in più (un effetto aggiunto con un danno o una cura a turno)
    for st in [*(c.get("status") or []), *(x for f in ("tick_danno", "tick_cura") for x in statuses(c, f)
                                            if x.get("passiva") is not None),
               *(x for x in aggiunte_di(c) if porta(c, x, "tick_danno") or porta(c, x, "tick_cura"))]:
        scatto_status(ctx, c, st)
    if not c.get("vivo", True):
        return
    # Mantenuti: costo a turno ed effetti a inizio turno
    for mt in list(c.get("mantenuti") or []):
        ab = con_uso(ability(c, mt["abilita"]), mt.get("uso"))
        if not ab:
            continue
        m = mech_of(ab)
        ok = True
        for k in m.costi:
            if k.per == "turno" and k.risorsa not in ("stack", "cariche"):
                quanto = costo_di(s, c, ab, k)  # D112: mantenere è ancora l'azione che lo ha creato
                if risorsa_att(s, c, k.risorsa) < quanto:
                    ok = False
                else:
                    risorsa_togli(s, c, k.risorsa, quanto)
        if not ok:
            c["mantenuti"].remove(mt)
            ctx.log(f"{c['nome']} non ha risorse per mantenere {ab['nome']}.", "avviso")
            continue
        mt["turni"] = int(mt.get("turni", 0)) + 1
        ctx.turni_mantenuto = mt["turni"]
        effs = [e for e in m.effetti if e.trigger.evento == "inizio_turno" and e.trigger.chi == "se"]
        if effs:
            with ctx.agisce(c, ab):  # D112: l'effetto mantenuto è ancora l'azione che lo ha creato
                run_effects(ctx, c, effs, mt.get("bersagli") or [], {**ab, "_m": m}, f"mt.{kid(ab)}", False,
                            only_event=None)
        ctx.turni_mantenuto = 0
    for x in list(enemies_of(s, c)):  # effetti mantenuti dai nemici con «inizio turno del bersaglio»
        for mt in x.get("mantenuti") or []:
            ab = con_uso(ability(x, mt["abilita"]), mt.get("uso"))
            if ab and c["id"] in (mt.get("bersagli") or []):
                effs = [e for e in mech_of(ab).effetti if e.trigger.evento == "inizio_turno" and e.trigger.chi == "bersaglio"]
                if effs:
                    with ctx.agisce(x, ab):
                        run_effects(ctx, x, effs, [c["id"]], {**ab, "_m": mech_of(ab)}, f"mtb.{kid(ab)}", False,
                                    only_event=None, ev_target=c)
    # Canalizzazioni e bombe di questo combattente
    for w in list(s.get("in_attesa") or []):
        if w.get("fonte") != c["id"] or w.get("tipo") not in ("canalizzazione", "bomba"):
            continue
        if w.get("annullata"):
            s["in_attesa"].remove(w)
            ctx.log(f"{w.get('nome') or w.get('abilita')} di {c['nome']} è stato interrotto.", "azione")
            continue
        if w.get("lancio"):
            # D433: il tempo di lancio. Chi lancia è impegnato anche in questo turno (niente azione principale);
            # all'ultimo turno l'effetto arriva alla fine del turno (`end_turn_of`)
            w["turni"] = int(w["turni"]) - 1
            c.setdefault("azioni", {})["principale"] = 0
            c["azioni"].pop("attacco", None)  # D679: nemmeno i colpi in più
            resta = max(0, int(w["turni"]))
            ctx.log(f"{c['nome']} sta lanciando {w.get('nome') or w.get('abilita')}"
                    + (f": l'effetto arriva alla fine di questo turno." if resta <= 0 else f" (ancora {resta + 1} turni)."),
                    "azione")
            continue
        w["turni"] = int(w["turni"]) - 1
        if w["turni"] > 0:
            continue
        s["in_attesa"].remove(w)
        if w["tipo"] == "canalizzazione":
            ab = con_uso(ability(c, w["abilita"]), w.get("uso"))
            if ab:
                ctx.log(f"{c['nome']} completa {ab['nome']}.", "azione")
                ctx.oggetto = w.get("oggetto")
                with ctx.agisce(c, ab):
                    _agisci(ctx, c, ab, mech_of(ab), w.get("bersagli") or [], "can", True)  # l'azione si compie adesso
        else:
            e = Mech.model_validate({"effetti": [w["effetto"]]}).effetti[0].model_copy(update={"ritardo": 0})
            ctx.log(f"{w.get('nome') or w.get('abilita') or 'Bomba'} esplode!", "trigger")
            # l'effetto ritardato è ancora di quell'abilità (D55)
            ctx.abilita = w.get("origine") or (dict(ORIGINE_IGNOTA) if w.get("abilita") else None)
            with ctx.agisce(c, ability(c, w.get("abilita")), w.get("uso")):
                run_effects(ctx, c, [e], w.get("bersagli") or [], None, f"bomba.{w['id']}", False, only_event=None)
            ctx.abilita = None
    for ab, m in listeners(c):
        effs = [e for e in m.effetti if e.trigger.evento == "inizio_turno" and m.tipo == "passiva"]
        if effs and vale(ctx, c, ab) and pronta(ctx, c, ab, m):  # D112: a inizio turno non si sta agendo
            with innesco(ctx, c, ab, m):
                run_effects(ctx, c, effs, [], {**ab, "_m": m}, f"pas.{kid(ab)}", False, only_event=None)
    drain(ctx)


def completa_lancio(ctx: Ctx, c: dict, w: dict) -> None:
    """D433: l'incantesimo con un tempo di lancio arriva alla fine del suo ultimo turno, come una canalizzazione che
    si completa: gli effetti con l'uso del lancio (grado, sfere, backlash già tirato)."""
    ab = con_uso(ability(c, w["abilita"]), w.get("uso"))
    if not ab:
        return
    ctx.log(f"{c['nome']} completa {ab['nome']}.", "azione")
    with ctx.agisce(c, ab):
        _agisci(ctx, c, ab, mech_of(ab), w.get("bersagli") or [], "can", True)  # l'azione si compie adesso


def lanci_in_corso(s: dict, c: dict) -> list[dict]:
    """Gli incantesimi che `c` sta lanciando (D433): le canalizzazioni nate dal tempo di lancio, non interrotte."""
    return [w for w in s.get("in_attesa") or [] if w.get("tipo") == "canalizzazione" and w.get("lancio")
            and w.get("fonte") == c["id"] and not w.get("annullata")]


def interrompi_lancio(state: dict, cid: str) -> list[str]:
    """Il Master interrompe ciò che il combattente sta canalizzando o lanciando (D433: il canone non dice che cosa
    interrompe un lancio oltre agli effetti e agli status che lo fanno; il Master può sempre). Ritorna i nomi."""
    out = []
    for w in state.get("in_attesa") or []:
        if w.get("tipo") == "canalizzazione" and w.get("fonte") == cid and not w.get("annullata"):
            w["annullata"] = True
            out.append(w.get("nome") or w.get("abilita") or "")
    return out


def tempo_di_lancio(ctx: Ctx, actor: dict, ab: dict) -> int:
    """**Il tempo di lancio di questo lancio** (D433), in turni: quello delle regole che il paradigma ha calcolato
    (`_uso.tempo_lancio`) con i modificatori `tempo_lancio` di chi lancia che valgono in questa azione (una passiva
    «lancio istantaneo», uno status). Senza un tempo (un'abilità che non è un incantesimo con un livello) è 1."""
    base = (ab.get("_uso") or {}).get("tempo_lancio")
    if base is None:
        return 1
    azione = ctx.azione.get(actor.get("id"))
    mods = modificatori_azione(ctx.s, actor, azione.get("attivi") if azione else None)
    esito = calcolo.tempo_di_lancio(base, mods)
    if esito["turni"] != int(num(base)):
        ctx.step(f"Tempo di lancio: {fmt(base)} → {esito['turni']} turni")
    return esito["turni"]


def end_turn_of(ctx: Ctx, c: dict):
    s = ctx.s
    for w in list(s.get("in_attesa") or []):  # D433: il lancio arriva alla fine del suo ultimo turno
        if w.get("tipo") == "canalizzazione" and w.get("lancio") and w.get("fonte") == c["id"] \
                and int(w.get("turni") or 0) <= 0:
            s["in_attesa"].remove(w)
            if w.get("annullata"):
                ctx.log(f"{w.get('nome') or w.get('abilita')} di {c['nome']} è stato interrotto.", "azione")
            elif c.get("vivo", True):
                completa_lancio(ctx, c, w)
    for ab, m in listeners(c):
        effs = [e for e in m.effetti if e.trigger.evento == "fine_turno"]
        if effs and vale(ctx, c, ab) and pronta(ctx, c, ab, m):
            with innesco(ctx, c, ab, m):
                run_effects(ctx, c, effs, [], {**ab, "_m": m}, f"fine.{kid(ab)}", False, only_event=None)
    gone: list[dict] = []
    for reazione in REAZIONI_TURNO:  # a fine turno passa il tempo di un turno, per chiunque sia il combattente
        gone += reazione(c, turno_secondi())
    if gone:
        ctx.log_nomi(gone, f"Terminati su {c['nome']}: ", ".")
        # chi salva lo scontro decide se una scadenza avvisa il Master (flag della definizione: status_istanze)
        s.setdefault("scaduti", []).extend({"combattente": c["id"], "status_id": st.get("status_id"), "nome": st.get("nome")}
                                           for st in gone if st.get("status_id") is not None)
        alla_scadenza(ctx, c, gone)
    for k in list((c.get("cooldown") or {}).keys()):
        c["cooldown"][k] = int(c["cooldown"][k]) - 1
        if c["cooldown"][k] <= 0:
            del c["cooldown"][k]
            _ricarica_finita(c, k)
    for k in list((c.get("ricarica_lunga") or {}).keys()):  # D73: un turno è tempo di gioco che passa
        # a zero la chiave resta: chi salva lo scontro toglie la ricarica dal personaggio e poi la chiave
        c["ricarica_lunga"][k] = max(0.0, num(c["ricarica_lunga"][k]) - turno_secondi())
        if c["ricarica_lunga"][k] <= 0:
            _ricarica_finita(c, k)
    for mt in list(c.get("mantenuti") or []):
        if mt.get("resta"):
            mt["resta"] = int(mt["resta"]) - 1
            if mt["resta"] <= 0:
                c["mantenuti"].remove(mt)
                ctx.log(f"{mt.get('nome') or mt['abilita']} di {c['nome']} termina.", "azione")
    ev = c.get("evocazione")
    if ev and ev.get("turni"):
        ev["turni"] = int(ev["turni"]) - 1
        if ev["turni"] <= 0 and c.get("vivo", True):
            c["vivo"] = False
            ctx.log(f"{c['nome']} svanisce.", "morte")
            lascia_mantenuti(ctx, c, su_se=True)


def next_turn(state: dict, rng: random.Random | None = None) -> dict:
    """Chiude il turno di chi agisce e apre quello del successivo vivo (saltando chi non può agire)."""
    ctx = Ctx(state, None, rng)
    start = len(state.get("registro") or [])
    order = state.get("ordine") or []
    if not order:
        raise EngineError("Lo scontro non ha combattenti.")
    for _ in range(len(order) * 2 + 2):
        cur = current(state)
        if cur is not None:
            end_turn_of(ctx, cur)
        state["in_attesa"] = [w for w in state.get("in_attesa") or [] if w.get("tipo") != "reazione"]
        i = state.get("turno", 0) + 1
        if i >= len(order):
            i = 0
            state["round"] = int(state.get("round", 1)) + 1
            ctx.log(f"Round {state['round']}.", "round")
            round_start(ctx)
        state["turno"] = i
        nxt = current(state)
        if nxt is None or not nxt.get("vivo", True):
            continue
        ctx.log(f"Turno di {nxt['nome']}.", "turno")
        start_turn(ctx, nxt)
        if not nxt.get("vivo", True):
            continue
        if has(nxt, "salta_turno"):
            ctx.log_nomi(statuses(nxt, "salta_turno"), f"{nxt['nome']} salta il turno (", ").",
                         senza=f"{nxt['nome']} salta il turno.")
            continue
        break
    if not any(c["lato"] == "nemici" for c in alive(state)) or not any(c["lato"] == "alleati" for c in alive(state)):
        ctx.log("Uno schieramento non ha più combattenti in piedi.", "avviso")
    return {"esito": "ok", "eventi": state["registro"][start:]}


def round_start(ctx: Ctx):
    s = ctx.s
    keep = []
    for f in s.get("campo") or []:
        owner = s["combattenti"].get(f.get("fonte") or "")
        effs = Mech.model_validate({"effetti": f.get("effetti") or []}).effetti if f.get("effetti") else []
        if owner and effs:
            ctx.log(f"Campo {f['nome']}.", "trigger")
            run_effects(ctx, owner, effs, [], None, f"campo.{f['nome']}", False, only_event=None)
        if f.get("turni"):
            f["turni"] = int(f["turni"]) - 1
            if f["turni"] <= 0:
                ctx.log(f"Il campo {f['nome']} si dissolve.", "azione")
                continue
        keep.append(f)
    s["campo"] = keep
    drain(ctx)


def start(state: dict, rng: random.Random | None = None, tiri: dict | None = None) -> dict:
    """Ordine di iniziativa: iniziativa + il dado (regola `iniziativa_dado`, d20 nel seme; o valore
    inserito, chiave "ini:<id>"). Applica le passive."""
    ctx = Ctx(state, tiri, rng)
    rolls = {}
    for c in state["combattenti"].values():
        d = ctx.value(f"ini:{c['id']}", f"Iniziativa di {c['nome']}", 1, int(regola("iniziativa_dado")))
        c["iniziativa"] = rnd(stat(c, "iniziativa", state) + d)
        c["iniziativa_dado"] = d  # D503: il d20 del tiro, perché l'ordine non si legga come l'Iniziativa della scheda
        rolls[c["id"]] = d
        c.setdefault("status", [])
        for ab in c.get("abilita") or []:  # passive «sempre»: statistiche e status permanenti
            m = mech_of(ab)
            if m.tipo == "passiva" and vale(ctx, c, ab):  # D112: «sempre» vale senza una condizione d'uso
                run_effects(ctx, c, [e for e in m.effetti if e.trigger.evento == "passivo"], [], {**ab, "_m": m},
                            f"pas0.{kid(ab)}", False, only_event=None)
    state["ordine"] = [c["id"] for c in sorted(state["combattenti"].values(),
                                               key=lambda x: (-x["iniziativa"], x["lato"] != "alleati", x["nome"]))]
    state["turno"] = 0
    state["round"] = 1
    state["strutturato"] = True  # D433: i turni contano (il tempo di lancio è una canalizzazione)
    ctx.log("Inizia lo scontro. Ordine: " + ", ".join(
        f"{state['combattenti'][i]['nome']} {state['combattenti'][i]['iniziativa']}" for i in state["ordine"]) + ".",
            "round", riserva={"di": state["ordine"], "campo": "statistiche",
                              "alt": "Inizia lo scontro. Ordine: " + ", ".join(
                                  state["combattenti"][i]["nome"] for i in state["ordine"]) + "."})
    first = current(state)
    if first:
        ctx.log(f"Turno di {first['nome']}.", "turno")
        start_turn(ctx, first)
    return {"esito": "ok", "tiri": rolls}


# D461 (revisione 0106): i valori di un combattente che non li scrive sono regole (`motore_<statistica>`): le chiavi
# sono il vocabolario del motore (mech.STAT_COMBATTIMENTO), i numeri sono dati
_NOME_REGOLA = {"difesaMag": "motore_difesa_magica", "moltFis": "motore_molt_fisico", "moltMag": "motore_molt_magico"}
_REGOLA_STAT = {k: _NOME_REGOLA.get(k, f"motore_{k}") for k in STAT_COMBATTIMENTO}


def default_stats() -> dict:
    """Le statistiche di combattimento di chi non le scrive (D461): {statistica: valore della sua regola}."""
    from .rules import clean
    return {k: clean(regola(r)) for k, r in _REGOLA_STAT.items()}


def arma_predefinita() -> list:
    """L'arma di chi non ne ha una scritta (D461): [regola `motore_arma_min`, regola `motore_arma_max`]."""
    from .rules import clean
    return [clean(regola("motore_arma_min")), clean(regola("motore_arma_max"))]


def combatant(cid: str, nome: str, lato: str, hp: float, *, mp: float = 0, sp: float = 0,
              risorse: dict | None = None, stat_vals: dict | None = None, arma: list | None = None,
              abilita: list[dict] | None = None, rif: str = "", tipo: str = "", taglia: str = "Normale",
              posizione: str = "Mischia", resistenze: dict | None = None, hp_cur: float | None = None,
              mp_cur: float | None = None, sp_cur: float | None = None, attacco_base: bool = True) -> dict:
    """Nuovo combattente. Le abilità sono [{nome, grado, efficacia, mech}] già validate; l'Attacco base è aggiunto,
    salvo `attacco_base` falso (D165: chi impugna un'arma attacca con lei).
    `risorse` = le risorse che possiede, per id (app/risorse.per_scontro); senza, non ne ha oltre ai campi hp/mp/sp
    e a fine turno non rigenera nulla (creature ed evocazioni di oggi)."""
    a = list(abilita or [])
    if attacco_base and not any(x.get("nome", "").lower() == "attacco" for x in a):
        a.insert(0, basic_attack(list(arma or arma_predefinita())))
    c = {"id": cid, "nome": nome, "rif": rif or cid, "lato": lato, "vivo": True, "tipo": tipo, "taglia": taglia,
         "hp": hp if hp_cur is None else min(hp, hp_cur), "hp_max": hp,
         "mp": mp if mp_cur is None else min(mp, mp_cur), "mp_max": mp,
         "sp": sp if sp_cur is None else min(sp, sp_cur), "sp_max": sp,
         "stat": {**default_stats(), **(stat_vals or {})}, "arma": list(arma or arma_predefinita()), "posizione": posizione,
         "resistenze": dict(resistenze or {}), "status": [], "cooldown": {}, "usi": {}, "contatori": {},
         "storico": [], "mantenuti": [], "azioni": azioni_del_turno(), "abilita": a}
    if risorse:
        c["risorse"] = copy.deepcopy(risorse)
    if c["hp"] <= 0:
        c["vivo"] = False
    return c


def new_state(combattenti: list[dict], codici_risorse: dict | None = None, status: dict | None = None) -> dict:
    """`status` = gli status del catalogo (app/status.py `per_scontro`): senza, nessuno status ha una meccanica."""
    return {"round": 1, "turno": 0, "ordine": [], "combattenti": {c["id"]: c for c in combattenti}, "campo": [],
            "in_attesa": [], "registro": [], "seq": 0, "codici_risorse": dict(codici_risorse or {}),
            "catalogo_status": dict(status or {})}


# ---------- La vista: ciò che vede chi legge (D354, D371) ----------

NULLA, ESISTE, MINIMO, ESATTO, INTERO = range(len(_GRADI_VISIONE))  # la scala della visione (models)
CAMPI_VISTA = tuple(c for c in _CAMPI_VISIONE if c)  # i campi della visione, senza il portatore in sé
STATI_VITA = ("Illeso", "Ferito", "Gravemente ferito", "Inerme")


def fasce_di(fasce) -> list[tuple[float, str]]:
    """D506: le fasce della vita [(soglia, nome)] dalla più alta. `fasce` = le fasce del Master ([[soglia, nome]],
    app/fasce_vita.py) oppure, come prima di D506, la sola soglia di «Gravemente ferito» (D371)."""
    if isinstance(fasce, (int, float)):
        return [(100.0, STATI_VITA[0]), (float(fasce), STATI_VITA[1]), (0.0, STATI_VITA[2])]
    return sorted(((num(s), str(n)) for s, n in fasce), key=lambda x: -x[0])


def _fascia(hp: float, hp_max: float, fasce) -> int | None:
    """L'indice della fascia di chi ha `hp` su `hp_max` (None = inerme): sopra la soglia; a vita piena la prima."""
    fs = fasce_di(fasce)
    if hp <= 0 or not fs:
        return None
    if hp_max <= 0 or hp >= hp_max:
        return 0
    pct = hp / hp_max * 100
    return next((i for i, (s, _) in enumerate(fs) if s < 100 and pct > s), len(fs) - 1)


def stato_vita(hp: float, hp_max: float, soglia_grave=50.0) -> str:
    """**La vita a parole** (D371, D506): la fascia del Master in cui cade la vita (vale sopra la sua soglia; quella a
    100 a vita piena), «Inerme» a zero. `soglia_grave` = le fasce (app/fasce_vita.py) o, come prima, la soglia di
    «Gravemente ferito»."""
    hp, hp_max = num(hp), num(hp_max)
    i = _fascia(hp, hp_max, soglia_grave)
    return STATI_VITA[3] if i is None else fasce_di(soglia_grave)[i][1]


def vita_a_occhio(hp: float, hp_max: float, fasce=50.0) -> int:
    """**La barra di chi vede la vita a parole** (D506): piena a vita piena, vuota a 0 HP, altrimenti a metà della sua
    fascia. Non dice più della parola."""
    hp, hp_max = num(hp), num(hp_max)
    i = _fascia(hp, hp_max, fasce)
    if i is None:
        return 0
    fs = fasce_di(fasce)
    if i == 0 and fs[0][0] >= 100:
        return 100
    alto = fs[i - 1][0] if i > 0 else 100.0
    return rnd((fs[i][0] + alto) / 2)


class Vista:
    """**Ciò che vede chi legge** (D354): il grado con cui vede ogni campo di ogni combattente. La calcola chi chiama
    il motore (app/visione.py, per le rotte: `visione.vista_scontro`); il motore la applica soltanto. `gradi` =
    {id del combattente: {campo: grado}}; chi non c'è vale `partenza`. `istanze` = {id dell'istanza di status: grado}
    per gli status addosso a qualcuno (D53: senza, uno status nascosto non si vede). `None` al posto di una vista =
    vede tutto (il Master, o chi legge di sé)."""

    def __init__(self, gradi: dict | None = None, partenza: dict | None = None, istanze: dict | None = None,
                 soglia_grave=50.0):  # D506: le fasce della vita (o, come prima, la soglia di «Gravemente ferito»)
        self.gradi = dict(gradi or {})
        self.partenza = dict(partenza or {})
        self.istanze = dict(istanze or {})
        self.soglia_grave = soglia_grave

    def grado(self, cid: str, campo: str) -> int:
        g = self.gradi.get(cid)
        if g is not None and campo in g:
            return int(g[campo])
        return int(self.partenza.get(campo, NULLA))

    def di(self, cid: str) -> dict:
        return {k: self.grado(cid, k) for k in CAMPI_VISTA}


def testo_riga(r: dict, vista: Vista | None = None) -> str:
    """Il testo di una riga del registro per chi legge: la vita del combattente che nomina (`v`) esatta, a parole o
    niente, secondo la vista."""
    t, v, ris = str(r.get("t") or ""), r.get("v"), r.get("ris")
    if vista is not None and ris and any(vista.grado(cid, ris["campo"]) < ESATTO for cid in ris["di"]):
        return ris["alt"]
    if vista is None or not v or not t.endswith(v.get("coda") or "\0"):
        return t
    g = vista.grado(v["di"], "vita")
    if g >= ESATTO:
        return t
    base = t[:len(t) - len(v["coda"])]
    return base + (f" {stato_vita(v.get('hp', 0), v.get('max', 0), vista.soglia_grave)}." if g >= MINIMO else "")


def righe(righe_: list[dict], master: bool, vista: Vista | None = None) -> list[dict]:
    """Le righe di registro come le legge chi legge: quelle per lui (`per_chi`, D53) con il testo della sua vista
    (`testo_riga`); `v` e `vt` (la vista di allora, app/viste.py) non escono. Una riga che per lui non dice nulla (`alt` vuoto) non c'è."""
    out = []
    for r in per_chi(righe_, master):
        t = testo_riga(r, vista)
        if t or not r.get("ris"):
            out.append({**{k: x for k, x in r.items() if k not in ("v", "ris", "vt")}, "t": t})
    return out


def testi(righe_: list[dict], master: bool, vista: Vista | None = None) -> list[str]:
    return [r["t"] for r in righe(righe_, master, vista)]


def passi(res: dict, vista: Vista | None = None) -> list[str]:
    """I passi del calcolo come li legge chi legge: un passo che dice un valore di un combattente di cui non vede il
    campo diventa il suo testo senza numeri (o sparisce)."""
    out, vv = [], res.get("passi_vista") or {}
    for i, t in enumerate(res.get("passi") or []):
        x = vv.get(i, vv.get(str(i)))
        if vista is not None and x and vista.grado(x["di"], x["campo"]) < ESATTO:
            if x.get("alt"):
                out.append(x["alt"])
        else:
            out.append(t)
    return out


def richieste(reqs: list[dict], vista: Vista | None = None) -> list[dict]:
    """I tiri che l'azione chiede, come li legge chi legge: della soglia che dice un valore di un combattente che non
    vede resta l'etichetta senza numeri."""
    out = []
    for r in reqs or []:
        x, r = r.get("_vista"), {k: v for k, v in r.items() if k != "_vista"}
        if vista is not None and x and vista.grado(x["di"], x["campo"]) < ESATTO:
            r = {**r, "label": x.get("alt") or r["label"], "soglia": None}
        out.append(r)
    return out


def riduci(c: dict, vista: Vista) -> None:
    """Toglie da un combattente (già copiato) ciò che chi legge non vede: i valori diventano `null`, la vita vista al
    minimo diventa `stato_vita`. `vista` = i gradi per campo, sul combattente."""
    g = vista.di(c["id"])
    c["vista"] = g
    if g["vita"] < ESATTO:
        if g["vita"] >= MINIMO:
            c["stato_vita"] = stato_vita(c.get("hp", 0), c.get("hp_max", 0), vista.soglia_grave)
            c["vita_pct"] = vita_a_occhio(c.get("hp", 0), c.get("hp_max", 0), vista.soglia_grave)  # D506
        c["hp"] = c["hp_max"] = None
    if g["risorse"] < ESATTO:
        for k in ("mp", "mp_max", "sp", "sp_max"):
            c[k] = None
        if c.get("risorse"):
            c["risorse"] = {k: r for k, r in c["risorse"].items() if (r or {}).get("campo") == "hp"}
    if c.get("risorse"):  # D377: una risorsa con il suo campo della visione (il legame di un pet) segue quello
        c["risorse"] = {k: r for k, r in c["risorse"].items()
                        if not (r or {}).get("vista") or g.get(r["vista"], NULLA) >= ESATTO}
    st = dict(c.get("stat") or {})
    if g["statistiche"] < ESATTO:
        st = {k: v for k, v in st.items() if k in STAT_DIFESE}
        c["arma"] = None
        c["iniziativa"] = None
        c.pop("iniziativa_dado", None)
        c.pop("attacchi_resto", None)  # D679: quando arriva il colpo in più lo sa chi vede le statistiche
        c["azioni"] = {k: v for k, v in (c.get("azioni") or {}).items() if k != "attacco_prossimo"}
    if g["difese"] < ESATTO:
        st = {k: v for k, v in st.items() if k not in STAT_DIFESE}
        c["resistenze"] = {}
    c["stat"] = st
    if g["livello"] < ESATTO:
        c.pop("livello", None)
    if g["status"] < ESATTO:
        c["status"] = []
    if g["abilita"] < ESATTO:
        for k, vuoto in (("abilita", []), ("cooldown", {}), ("usi", {}), ("mantenuti", []), ("ricarica_lunga", {}),
                         ("contatori", {})):
            if k in c:
                c[k] = vuoto


def per_chi(righe: list[dict], master: bool) -> list[dict]:
    """Le righe di registro che un lettore riceve (D53): il Master non legge le righe scritte per i giocatori al
    posto di quelle che nominano uno status nascosto, i giocatori non leggono quelle solo per il Master."""
    via = "giocatori" if master else "master"
    return [r for r in righe if r.get("per") != via]


def fine_scontro(state: dict, insieme=None) -> None:
    """D51: alla chiusura dello scontro finiscono gli status che hanno senso solo fra i suoi combattenti (flag
    `termina_con_scontro`, proprio o ereditato: oggi Legame e Provocato). Tutti gli altri restano addosso (D4, D49).
    **D126**: degli status «finché l'origine lo mantiene» (D124) restano quelli la cui origine resta insieme a chi li
    porta: `insieme(portatore, istanza)` lo dice (chi salva lo scontro lo sa: lo stesso gruppo); gli altri finiscono.
    Senza `insieme` resta insieme solo chi li mantiene su di sé. Gli status in secondi o perenni non si toccano."""
    ctx = Ctx(state, None, None)
    tab = catalogo(state)
    for c in state["combattenti"].values():
        # D506: chi chiude lo scontro privo di sensi lo resta scritto sul combattente (lo status finisce qui): la
        # chiusura con l'EXP lo propone «catturato»
        if privo_di_sensi(state, c) and c.get("vivo", True):
            c["privo_di_sensi"] = True
        via = remove_status(c, lambda x: "termina_con_scontro" in (ST.definizione(tab, x.get("status_id")).get("flags") or ()))
        if via:
            ctx.log_nomi(via, f"Finiscono con lo scontro su {c['nome']}: ", ".")
        via = remove_status(c, lambda x: bool(x.get("finche_origine")) and origine_cb(state, x) is not c
                            and not (insieme is not None and insieme(c, x)))
        if via:
            ctx.log_nomi(via, f"Finiscono con lo scontro su {c['nome']} (chi li manteneva non resta con lui): ", ".")


def public(state: dict, master: bool = False, vista: Vista | None = None) -> dict:
    """Stato per il client: delle abilità solo ciò che serve alla plancia (niente mech completo).
    `master` = chi legge è il Master. Chi non lo è non riceve gli status nascosti (D53) né le righe di registro che
    li nominano: senza indicarlo vale la forma per i giocatori. `vista` (D354): ciò che vede chi legge; di ogni
    combattente restano i campi che vede (`riduci`), il registro dice la vita come la vede (`righe`)."""
    s = copy.deepcopy(state)
    tipi = tipi_danno(s)
    # D96: quanti usi ha per ricarica ogni abilità che ne ha una, e quanti ne restano adesso. Si contano qui, sullo
    # stato intero (il catalogo degli status e anche quelli nascosti: agiscono), così il client non rifà il conto
    usi = {cid: {kid(ab): {"usi_per_ricarica": usi_per_ricarica(state, c, ab), "usi_disponibili": usi_disponibili(state, c, ab)}
                 for ab in c.get("abilita") or [] if ricarica_di(mech_of(ab)).valore and mech_of(ab).tipo != "passiva"}
           for cid, c in state["combattenti"].items()}
    s.pop("catalogo_status", None)  # il catalogo ha le sue rotte; le proposte di combinazione sono richieste
    s.pop("combinazioni", None)
    s.pop("oggetti", None)  # D714: gli status delle copie si leggono dalla borsa di chi le ha
    s.pop("staccate", None)
    s.pop("viste", None)  # D588: che cosa vedeva ogni PG (app/viste.py), e i ricordi che attendono la chiusura
    s.pop("ricordi", None)
    if s.get("in_attesa"):
        s["in_attesa"] = [finestra_pubblica(w) for w in s["in_attesa"]]
    s["registro"] = righe(s.get("registro") or [], master, vista)
    for cid, c in s["combattenti"].items():
        c.pop("calcolo", None)  # la base e i modificatori che la scheda ha già contato: servono solo a `stat`
        c.pop("etichette", None)  # D477: servono ai bonus «contro»; a chi gioca direbbero la natura del nemico
        if c.get("mantenuti"):
            c["mantenuti"] = [senza_valori(mt) for mt in c["mantenuti"]]
        if not master:  # D53; uno status nascosto che il Master ha mostrato a chi legge (D354) resta
            c["status"] = [st for st in c.get("status") or [] if not st.get("nascosto")
                           or (vista is not None and vista.istanze.get(st.get("istanza"), NULLA) >= ESATTO)]
            if vista is not None:
                c["status"] = [st for st in c["status"] if vista.istanze.get(st.get("istanza"), ESATTO) >= ESATTO]
        for st in c.get("status") or []:  # un tipo di danno si mostra con il suo nome, non con il riferimento
            if TD.voce_di(st.get("stat")) is not None:
                st["stat"] = TD.nome(tipi, st["stat"])
        out = []
        for ab in c.get("abilita") or []:
            if ab.get("improvvisato"):  # D401: resta nello stato per ciò che dura, ma non si usa di nuovo
                continue
            m = mech_of(ab)
            first = m.effetti[0].bersaglio.model_dump() if m.effetti else None
            # `id` è la chiave con cui il client indica l'abilità; `uso` quella con cui ne legge ricarica e usi
            # (D86: dell'abilità, la stessa per tutte le sue istanze); etichette e costi si mostrano con i nomi che
            # chi ha preparato l'abilità ha letto dal catalogo (`mostra`), mai con i riferimenti
            mostra = ab.get("mostra") or {}
            # D112: un costo in una risorsa si mostra com'è per questo combattente, con i modificatori sul costo che
            # valgono usando l'abilità; `valore_base` = quello scritto nella meccanica, se è diverso
            costi = [dict(k) for k in mostra.get("costi", [k.model_dump() for k in m.costi])]
            if m.tipo != "passiva" and len(costi) == len(m.costi):
                for i, k in enumerate(m.costi):
                    quanto = costo_di(state, state["combattenti"][cid], ab, k)
                    if quanto != k.valore:
                        costi[i] = {**costi[i], "valore": quanto, "valore_base": k.valore}
            out.append({"id": kid(ab), "uso": chiave_uso(ab), "istanza_id": ab.get("istanza_id"),
                        "abilita_id": ab.get("abilita_id"), **usi[cid].get(kid(ab), {}),
                        "nome": ab["nome"], "grado": ab.get("grado"), "tipo": m.tipo, "timing": m.timing,
                        "azione": m.azione, "durata": m.durata.tipo, "etichette": mostra.get("etichette", m.etichette),
                        "costi": costi, "cd": m.cooldown.model_dump(),
                        "bersaglio": first,
                        # D224: chi può scegliere adesso, lo dice il nucleo (dal primo effetto, come `bersaglio`; «se» non sceglie)
                        "bersagli": ([x["id"] for x in bersagli_possibili(state, state["combattenti"][cid], m.effetti[0])]
                                     if m.effetti and m.tipo != "passiva" and m.effetti[0].bersaglio.lato != "se" else []),
                        "fuori_portata": ([x["id"] for x in bersagli_fuori_portata(state, state["combattenti"][cid], m.effetti[0])]
                                          if m.effetti and m.tipo != "passiva" else []),  # D725
                        "descrizione": ab.get("descrizione", ""), "base": bool(ab.get("base")),
                        "testo": bool(ab.get("testo")),
                        # D506: l'uso di un oggetto (il comando «Oggetti» dello scontro)
                        "oggetto": ab.get("oggetto_istanza_id") is not None,
                        "su_oggetto": any(e.bersaglio.lato == SU_OGGETTO for e in m.effetti),
                        **({"paradigma": ab["paradigma"], "livello_lancio": ab.get("livello_lancio")}
                           if ab.get("paradigma") else {})})
        c["abilita"] = out
        if vista is not None:
            riduci(c, vista)
    return s


def _passive_di_chi_entra(ctx: "Ctx", new: list[dict], *, proprie: bool = True) -> None:
    """Chi entra a scontro aperto: le sue passive «sempre» (D112: valgono senza una condizione d'uso), se `proprie`, e
    quelle di chi è già nello scontro, che raggiungono anche lui e nessun altro (D125)."""
    state = ctx.s
    nuovi = {c["id"] for c in new}
    for c in new if proprie else []:
        for ab in c.get("abilita") or []:
            m = mech_of(ab)
            if m.tipo == "passiva" and vale(ctx, c, ab):
                run_effects(ctx, c, [e for e in m.effetti if e.trigger.evento == "passivo"], [], {**ab, "_m": m},
                            f"pas0.{kid(ab)}", False, only_event=None)
    for x in alive(state):
        if x["id"] in nuovi:
            continue
        for ab in x.get("abilita") or []:
            m = mech_of(ab)
            effs = [e for e in m.effetti if e.trigger.evento == "passivo" and e.bersaglio.lato != "se"]
            if m.tipo != "passiva" or not effs or not vale(ctx, x, ab):
                continue
            ctx.solo = nuovi
            try:
                run_effects(ctx, x, effs, [], {**ab, "_m": m}, f"pas0.{kid(ab)}", False, only_event=None)
            except EngineError:  # un bersaglio da scegliere che non c'è: chi entra non lo riceve
                pass
            finally:
                ctx.solo = None


def add_combatants(state: dict, new: list[dict], rng: random.Random | None = None, tiri: dict | None = None) -> dict:
    """Aggiunge combattenti a uno scontro in corso: tira l'iniziativa e li mette in ordine senza cambiare chi ha il
    turno. Gli id devono essere già unici nello stato."""
    ctx = Ctx(state, tiri, rng)
    cur = current(state)
    for c in new:
        if c["id"] in state["combattenti"]:
            raise EngineError(f"Combattente già presente: {c['nome']}.")
        d = ctx.value(f"ini:{c['id']}", f"Iniziativa di {c['nome']}", 1, int(regola("iniziativa_dado")))
        c["iniziativa"] = rnd(stat(c, "iniziativa", state) + d)
        c["iniziativa_dado"] = d  # D503: il d20 del tiro, perché l'ordine non si legga come l'Iniziativa della scheda
        state["combattenti"][c["id"]] = c
    _passive_di_chi_entra(ctx, new)
    order = [x for x in state.get("ordine") or [] if x in state["combattenti"]] + [c["id"] for c in new]
    order.sort(key=lambda i: (-state["combattenti"][i].get("iniziativa", 0), state["combattenti"][i]["lato"] != "alleati",
                              state["combattenti"][i]["nome"]))
    state["ordine"] = order
    if cur is not None:
        state["turno"] = order.index(cur["id"])
    ctx.log("Entrano nello scontro: " + ", ".join(f"{c['nome']} (iniziativa {c['iniziativa']})" for c in new) + ".", "round",
            riserva={"di": [c["id"] for c in new], "campo": "statistiche",
                     "alt": "Entrano nello scontro: " + ", ".join(c["nome"] for c in new) + "."})
    if cur is None:
        state["turno"] = 0
        first = current(state)
        if first:
            ctx.log(f"Turno di {first['nome']}.", "turno")
            start_turn(ctx, first)
    return {"esito": "ok"}
