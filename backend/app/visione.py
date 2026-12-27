"""**La visione** (D354, D371, revisione 0081): chi guarda che cosa, con che grado, perché. È **l'unico lettore**:
ogni uscita del server che mostra un dato di qualcun altro chiede qui il grado (`grado`), e il Master chiede qui il
perché (`spiega`). Il programma non decide casi (D112, D119): somma fonti.

**La scala** (`GRADI`): nulla < esiste (il nome) < minimo (la fascia, lo stato a parole) < esatto (il valore) <
intero (tutto). Un dato sì/no (uno status) usa solo nulla ed esatto.

**Chi guarda** (l'osservatore): un PG, un PNG, un esemplare di creatura o un'organizzazione; i membri di
un'organizzazione ne ereditano le visioni finché ne fanno parte (D371). Il Master guarda con `master=True`: vede tutto.

**Il dato**: un portatore (PG, PNG, esemplare) e un suo campo (`CAMPI`; `""` = il portatore in sé), oppure
un'istanza di status (campo sempre `""`), oppure un **luogo** (D595, revisione 0148) e una delle sue parti
(`CAMPI_LUOGO`; ognuna ha il suo grado: una riga sul luogo in sé non vale per le altre; che cosa passa a ogni grado lo
dice app/luoghi.py), oppure un dato del **narrativo** (D373, revisione 0083): un legame, un
segreto di un legame, una missione, un obiettivo, un finale, una relazione fra regni, un regno
(D489). Di una routine (D695) si sa anche com'è andata: grado intero, sul suo innesco. Del narrativo si sa nulla, che esiste (D596: che c'è, non che cosa) o tutto (esatto); campo sempre `""`: il
Master lo rivela o lo nega con una riga; chi ne è parte e il grado di partenza li dice il modulo di quel dato (`_narrativo`): l'autore di un legame (routers/legami.py), chi conosce una missione per la
regola di partenza (app/missioni.py, `pubblica` compresa), una relazione `pubblica` (app/regni.py). Niente percepire
né celare sul narrativo. **I fatti nel tempo** (D382, revisione 0087) sono narrativo anche loro: un innesco, un seggio
(il suo mandato), un vassallaggio, un evento della storia dei regni, un evento della reputazione, una posizione di un
possedimento. **Una parte del testo di un oggetto** (D507, revisione 0122) è narrativo anche lei, e così **un altro nome di un PNG** (D508,
revisione 0125: parte nascosto, lo sa chi l'ha avuto rivelato; app/png_nomi.py): la legge chi ha
l'abilità della parte al grado minimo (`oggetto_parti.per_abilita`) e chi l'ha avuta rivelata dal Master. Così anche **di chi
è in realtà una personalità** di un PNG (D590, revisione 0146: `Identita`). Un PG ne
è parte (esatto) se è suo o lo tocca (`regni.parte_di`, `reputazione.parte_di`); il resto parte
nascosto finché il Master non lo rivela. **Il regno in sé** (D489, revisione 0114) è narrativo anche lui: un regno non
nascosto parte esatto (lo sanno tutti); uno nascosto parte nulla, e lo conosce chi ne è parte (`regni.parte_del_regno`:
il cittadino, il membro, chi ha un possedimento nelle sue terre o ne è vassallo, chi siede in un suo seggio;
l'organizzazione stessa) e chi l'ha avuto rivelato dal Master (anche tramite una sua
organizzazione). Una riga del Master a nulla lo nega anche a chi ne è parte. `Lettore.regni_ignoti` dà i nascosti
che chi guarda non conosce: le uscite per il giocatore li mostrano come «????» (`regni.maschera`).

**Le fonti**, il grado che vale è il più alto fra tutte, tranne la prima che vince su tutto:
1. **il Master rivela** (riga `master`): vince su ogni altra fonte, anche se abbassa. La riga del PG vince su quelle
   delle sue organizzazioni; fra organizzazioni vale la più alta. Una riga sul campo vince su quella del portatore in
   sé (`""`), che vale per ogni campo senza riga sua.
2. **esserne parte** (calcolata): il proprio portatore e il proprio famiglio, interi; dei compagni del proprio gruppo
   (`gruppi.stesso_gruppo`, D125) la vita e le risorse esatte (D371);
3. **averlo analizzato** (calcolata, D372): chi ha applicato a un portatore uno status con il flag «rivelato» (l'effetto
   «rivela» di Analisi) lo vede intero finché lo status dura; nessun altro;
4. **lo status che mostra** (calcolata, D717): uno status la cui definizione dice «mostra» fa vedere quel campo di chi lo porta a
   chi glielo ha messo, e a nessun altro, finché dura; con la lettura sotto la furtività di chi lo porta, un grado in meno;
5. **percepire** (calcolata, D372): un'abilità passiva di chi guarda con il comportamento «percepire» dà il suo grado
   sul campo indicato ("" = ogni campo); un grado in meno se la **lettura** di chi guarda è sotto la **furtività** del
   portatore (le due derivate di app/rules.py).
**Le routine di un PG** (campo `routine`, D717) partono da nulla e nemmeno Analisi le mostra. **Percepirle vale solo su chi si
incontra**: chi lo ha davanti (uno scontro, un gesto) le nota com'erano allora, e ne resta un ricordo; non apre il suo calendario.
Lo status che le mostra e il Master («routine» rivelata sul PG) valgono anche da lontano, e danno lo stesso grado sull'innesco di
ognuna (`Lettore.sulle_routine`): sotto l'esatto si sa solo che ne ha.
Ciò che si sa da un altro non è una visione: è un ricordo, con la sua data (D591, app/passaparola.py).

**Il tempo** (D592, revisione 0147): una riga del Master vale da `dal` ad `al`, letti al presente di chi guarda (per un
PNG, un esemplare o un'organizzazione l'orologio del mondo; un membro legge quelle della sua organizzazione al proprio
presente). Chi è indietro non vede ciò che gli sarà rivelato dopo. Toglierla la chiude, non la cancella, salvo che non
sia mai valsa.

Senza nessuna fonte vale il **grado di partenza** (regole `visione_partenza_<campo>`, app/regole.py). **Celare**
(D372): un'abilità passiva del portatore con il comportamento «celare» abbassa la partenza di quel campo al suo grado
per chiunque lo guardi, tranne chi lo percepisce con lettura pari o superiore alla sua furtività; le altre fonti (il
Master, esserne parte, averlo analizzato) non le tocca. Di un'istanza di status il punto di
partenza resta `visibile_al_giocatore` (D53, D372: esatto se visibile, nulla se nascosto). Uno nascosto lo vede chi l'ha
messo; nessuna percezione lo scopre su una persona, mentre su un oggetto basta la Lettura che `occulta` dice (D714). Agli
altri lo mostra il Master.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from . import portatore as PT
from . import estremi, famigli, fasce_vita, gruppi, presenti, regole
from . import catalogo as CV
from . import organizzazioni as OR
from .accesso import per_id
from .models import (_CAMPI_LUOGO, _CAMPI_VISIONE, _GRADI_VISIONE, Character, CreaturaIstanza, Innesco, Legame,
                     MappaPersona, Missione, MissioneFinale, MissioneObiettivo, Npc, OggettoParte, PngAlias,
                     Possedimento, PossedimentoPosizione, Regno, RegnoEvento,
                     RegnoRelazione, ReputazioneEvento, Seggio, SegretoLegame, StatusIstanza, TerrenoCaccia, Vassallaggio, Visione,
                     Voce)

GRADI = _GRADI_VISIONE
NULLA, ESISTE, MINIMO, ESATTO, INTERO = range(len(GRADI))
CAMPI = _CAMPI_VISIONE
CAMPI_LUOGO = _CAMPI_LUOGO
NOMI_LUOGO = {"": "Il luogo", "dove": "Dove si trova", "governo": "Chi lo tiene", "numeri": "I suoi numeri"}
NOTA_MAX = 500
# D371: dei compagni di gruppo si vedono esatte la vita e le risorse, non statistiche né scheda
CAMPI_DEI_COMPAGNI = ("vita", "risorse")
# D377: i campi che né esserne parte (il padrone del famiglio, sé stesso), né i compagni, né averlo analizzato
# mostrano: solo il Master e percepire (il legame di un pet: nemmeno il padrone lo vede, D376)
CAMPI_SOLO_PERCEPITI = ("legame",)
# D717: le routine sono sue, e averlo analizzato non le mostra
ROUTINE = "routine"
SENZA_ANALISI = (*CAMPI_SOLO_PERCEPITI, ROUTINE)


@dataclass(frozen=True)
class Identita:
    """D590 (revisione 0146): di chi è in realtà una personalità di un PNG. È un dato del narrativo, distinto dal PNG
    in sé (il dato «npc»): chi lo sa di due personalità sa che sono la stessa persona (app/personalita.py)."""
    npc: Npc

    @property
    def id(self) -> int:
        return self.npc.id


# come le rotte indicano chi guarda e che cosa: tipo -> (modello, colonna dell'osservatore, colonna del dato)
OSSERVATORI = {**{t: (m, PT.CAMPO[t]) for t, m in PT.MODELLI.items()},
               "organizzazione": (Regno, "regno_id")}
DATI = {**{t: (m, f"di_{PT.CAMPO[t]}") for t, m in PT.MODELLI.items()},
        "status": (StatusIstanza, "di_status_id"),
        # D595 (revisione 0148): un luogo, con le sue parti
        "luogo": (Possedimento, "di_possedimento_id"),
        # il narrativo (D373, D596): nulla, esiste o esatto, senza campo
        "legame": (Legame, "di_legame_id"), "segreto": (SegretoLegame, "di_segreto_id"),
        "missione": (Missione, "di_missione_id"), "obiettivo": (MissioneObiettivo, "di_obiettivo_id"),
        "finale": (MissioneFinale, "di_finale_id"), "relazione": (RegnoRelazione, "di_relazione_id"),
        # i fatti nel tempo (D382): ciò che il calendario mostra
        "innesco": (Innesco, "di_innesco_id"), "seggio": (Seggio, "di_seggio_id"),
        "vassallaggio": (Vassallaggio, "di_vassallaggio_id"), "evento_regno": (RegnoEvento, "di_evento_id"),
        "evento_reputazione": (ReputazioneEvento, "di_reputazione_evento_id"),
        "posizione": (PossedimentoPosizione, "di_posizione_id"),
        # D489 (revisione 0114): il regno in sé, sì/no; conta per i regni nascosti
        "regno": (Regno, "di_regno_id"),
        # D507 (revisione 0122): una parte del testo di un oggetto, sì/no
        "parte": (OggettoParte, "di_parte_id"),
        # D508 (revisione 0125): un altro nome di un PNG, sì/no
        "alias": (PngAlias, "di_alias_id"),
        # D707 (revisione 0172): un terreno di caccia, da dove nascono i mostri di una zona
        "terreno": (TerrenoCaccia, "di_terreno_id"),
        # D590 (revisione 0146): di chi è in realtà una personalità, sì/no
        "identita": (Identita, "di_identita_id")}
# D524: come il Master legge i tipi di chi guarda e dei dati (prima nel frontend, api/visione.ts)
NOMI_OSSERVATORI = {**PT.NOMI, "organizzazione": "Organizzazione"}
NOMI_DATI = {**PT.NOMI, "status": "Status", "luogo": "Luogo", "legame": "Legame",
             "segreto": "Segreto di un legame", "missione": "Missione", "obiettivo": "Obiettivo", "finale": "Finale",
             "relazione": "Relazione fra regni", "innesco": "Innesco", "seggio": "Mandato di un seggio",
             "vassallaggio": "Vassallaggio", "evento_regno": "Storia dei regni",
             "evento_reputazione": "Cambio di reputazione", "posizione": "Posizione di un possedimento",
             "regno": "Regno nascosto", "parte": "Parte del testo di un oggetto", "alias": "Altro nome di un PNG",
             "identita": "Chi è in realtà una personalità", "terreno": "Terreno di caccia"}
PORTATORI = PT.TIPI  # i dati che hanno campi (D354); gli altri tipi di dato senza campo
TEMPO = (Innesco, Seggio, Vassallaggio, RegnoEvento, ReputazioneEvento, PossedimentoPosizione)
GRADI_NARRATIVO = (NULLA, ESISTE, ESATTO)  # D596: in mezzo, sapere che c'è ma non che cosa


def con_esiti(x) -> bool:
    """D695: di una routine si può sapere anche **com'è andata** (grado intero), non solo che la fa e quando."""
    return isinstance(x, Innesco) and x.azione == "routine"


NARRATIVO = (Legame, SegretoLegame, Missione, MissioneObiettivo, MissioneFinale, RegnoRelazione, *TEMPO, Regno,
             OggettoParte, PngAlias, Identita, TerrenoCaccia)
_COL_OSS = {m: c for m, c in OSSERVATORI.values()}
_COL_DATO = {m: c for m, c in DATI.values()}
_TIPO_OSS = {m: t for t, (m, _) in OSSERVATORI.items()}
_TIPO_DATO = {m: t for t, (m, _) in DATI.items()}


class VisioneNonValida(ValueError):
    pass


class NonTrovata(VisioneNonValida):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _id(x) -> int | None:
    return x.voce_id if isinstance(x, Regno) else getattr(x, "id", None)


def id_di(x) -> int:
    """L'id di un dato o di chi guarda (di un regno, quello della voce)."""
    return _id(x)


def tipo_dato(x) -> str:
    return _TIPO_DATO[type(x)]


def nome_grado(g: int) -> str:
    return GRADI[max(NULLA, min(INTERO, int(g)))]


# ---------------------------------------------------------------- chi e che cosa, per le rotte

def osservatore(db: Session, tipo: str, oid) -> Any:
    m = OSSERVATORI.get(tipo)
    x = per_id(db, m[0], oid) if m else None
    if x is None:
        raise NonTrovata(f"Chi guarda non c'è: {tipo} {oid}.")
    return x


def dato(db: Session, tipo: str, did) -> Any:
    m = DATI.get(tipo)
    if tipo == "identita":
        n = per_id(db, Npc, did)
        x = Identita(n) if n is not None and len(PT.tutte(n)) > 1 else None
    else:
        x = per_id(db, m[0], did) if m else None
    if x is None:
        raise NonTrovata(f"Il dato non c'è: {tipo} {did}.")
    return x


def _nome(db: Session, x) -> str:
    if isinstance(x, Regno):
        return OR.nome_org(db, x.voce_id)
    if isinstance(x, (Possedimento, TerrenoCaccia)):
        return x.nome
    if isinstance(x, StatusIstanza):
        voce = db.get(Voce, x.status_id)
        return x.etichetta or (voce.nome if voce else f"status {x.id}")
    if isinstance(x, Legame):
        tipo = db.get(Voce, x.tipo_id)  # D519: il tipo del catalogo, per id
        return f"{_nodo(db, x.da)} → {_nodo(db, x.a)} ({tipo.nome if tipo else x.tipo_id})"
    if isinstance(x, SegretoLegame):
        l = db.get(Legame, x.legame_id)
        return f"segreto di {_nome(db, l)}" if l is not None else f"segreto del legame {x.legame_id}"
    if isinstance(x, Missione):
        return x.titolo
    if isinstance(x, (MissioneObiettivo, MissioneFinale)):
        return x.testo if isinstance(x, MissioneObiettivo) else x.titolo
    if isinstance(x, PngAlias):  # D508: «Merrow, altro nome di Merren»
        n = db.get(Npc, x.npc_id)
        return f"{x.nome}, altro nome di {n.name if n else 'un PNG'}"
    if isinstance(x, Identita):
        return f"chi è in realtà {x.npc.name}"
    if isinstance(x, Npc):
        return x.name  # D590: la personalità indicata, chiunque sia in scena
    if isinstance(x, OggettoParte):
        from . import oggetto_parti  # import locale: le parti leggono la visione
        return oggetto_parti.nome_di(db, x)
    if isinstance(x, RegnoRelazione):
        return f"relazione fra {OR.nome_org(db, x.regno_id)} e {OR.nome_org(db, x.altro_id)}"
    if isinstance(x, TEMPO):
        from . import regni, reputazione  # import locali: leggono la visione
        return reputazione.nome_evento(db, x) if isinstance(x, ReputazioneEvento) else regni.nome_nel_tempo(db, x)
    from .status_istanze import nome_di
    return nome_di(x)


def entita_del_nodo(db: Session, key: str) -> Any:
    """L'entità di un nodo della mappa dei legami, o None."""
    genere, ident = estremi.leggi(key)
    return db.get({"pg": Character, "png": Npc, "ese": CreaturaIstanza, "org": Regno, "pos": Possedimento,
                   "per": MappaPersona}[genere], ident)


def _nodo(db: Session, key: str) -> str:
    """Il nome di un nodo della mappa dei legami ("pg:1", "png:2", "per:3": app/estremi.py)."""
    x = entita_del_nodo(db, key)
    if x is None:
        return key
    return x.nome if isinstance(x, MappaPersona) else _nome(db, x)


def chiave_api(db: Session, x, *, dato_: bool = False) -> dict:
    """{tipo, id, nome}: come le rotte indicano chi guarda o il dato."""
    tipo = (_TIPO_DATO if dato_ else _TIPO_OSS)[type(x)]
    return {"tipo": tipo, "id": _id(x), "nome": _nome(db, x)}


def chiave_di(oss, dat, campo: str = "") -> str:
    """La terna osservatore-dato-campo di una riga (per trovarla senza conoscerne l'id)."""
    oss = PT.corpo(oss)  # D590: ciò che un PNG sa è di tutte le sue personalità
    return f"{_COL_OSS[type(oss)]}:{_id(oss)}|{_COL_DATO[type(dat)]}:{_id(dat)}|{campo}"


# ---------------------------------------------------------------- lettura

def _passivi(db: Session, p, comportamento: str, piu_alto: bool) -> dict[str, int]:
    """{campo: grado} delle abilità passive del portatore `p` con il comportamento «percepire» o «celare» (D372), senza
    condizione d'uso (D112: una condizione vale solo durante un'azione). Più abilità sullo stesso campo: percepire
    tiene il grado più alto, celare il più basso."""
    from . import abilita as AB, dati_comportamento as DC, pg_abilita as PA  # import locale: si leggono solo qui
    if not isinstance(p, (Character, Npc, CreaturaIstanza)) or p.id is None:
        return {}
    flags = CV.flag_di(db, {r.abilita_id for r in PA._righe(db, p)})
    con = [a for a, f in flags.items() if comportamento in f
           and (AB.per_id(db, a) is not None and AB.per_id(db, a).vale_usando_id is None)]
    out: dict[str, int] = {}
    for a, dati in DC.di(db, con).items():
        for e in dati.get(comportamento) or []:
            c, g = e["campo"], int(e["grado"])
            out[c] = g if c not in out else (max if piu_alto else min)(out[c], g)
    return out


def derivata(db: Session, p, chiave: str) -> float:
    """Il valore di una derivata (lettura, furtività) del portatore `p`, con i suoi modificatori; 0 se non la ha."""
    from . import rules, serialize  # import locale: serialize usa molti moduli
    if not isinstance(p, (Character, Npc, CreaturaIstanza)):
        return 0
    ri = serialize.bearer_input(p)
    d = next((d for d in rules.derived_for(ri) if d["key"] == chiave), None)
    return float(rules.derivata_esito(d, ri)["valore"]) if d is not None else 0


def _su(campi: dict[str, int], campo: str, piu_alto: bool) -> int | None:
    """Il grado che un elenco {campo: grado} dà a `campo`: il suo e quello del portatore in sé ("")."""
    g = [campi[c] for c in {campo, ""} if c in campi]
    return (max if piu_alto else min)(g) if g else None


@dataclass
class _Fonte:
    fonte: str  # master, parte, compagno, rivelato, mostra, percepire, partenza
    grado: int
    perche: str
    riga_id: int | None = None


def _stati():
    """Gli status e le loro istanze: leggono la visione, quindi si importano quando servono."""
    from . import status as ST, status_istanze as SI
    return ST, SI


@dataclass
class Lettore:
    """Le visioni di un osservatore, lette una volta (le sue righe e quelle delle sue organizzazioni). `master`: il
    Master guarda, vede tutto."""
    db: Session
    oss: Any = None
    master: bool = False
    _righe: list[Visione] = field(default_factory=list, init=False)
    _orgs: dict[int, str] = field(default_factory=dict, init=False)
    _cache: dict = field(default_factory=dict, init=False)

    def _memo(self, k, f):
        if k not in self._cache:
            self._cache[k] = f()
        return self._cache[k]

    def percepiti(self) -> dict[str, int]:
        """I campi che chi guarda percepisce (D372), con il grado."""
        return self._memo("percepire", lambda: _passivi(self.db, self.oss, CV.PERCEPIRE, True))

    def celati(self, dat) -> dict[str, int]:
        dat = PT.corpo(dat)
        return self._memo(("celare", type(dat), _id(dat)), lambda: _passivi(self.db, dat, CV.CELARE, False))

    def lettura(self) -> float:
        return self._memo("lettura", lambda: derivata(self.db, self.oss, "lettura"))

    def furtivita(self, dat) -> float:
        dat = PT.corpo(dat)
        return self._memo(("furtivita", type(dat), _id(dat)), lambda: derivata(self.db, dat, "furtivita"))

    def analizzati(self) -> dict[tuple, str]:
        """{(modello, id) del portatore: nome dello status}: i portatori a cui chi guarda ha applicato uno status con il
        flag «rivelato» (D372, Analisi), finché dura."""
        def calcola() -> dict[tuple, str]:
            ST, SI = _stati()
            col = {Character: StatusIstanza.usata_da_pg_id, Npc: StatusIstanza.usata_da_npc_id,
                   CreaturaIstanza: StatusIstanza.usata_da_creatura_id}.get(type(self.oss))
            if col is None or self.oss.id is None:
                return {}
            out: dict[tuple, str] = {}
            for r in self.db.scalars(select(StatusIstanza).where(col == self.oss.id).order_by(StatusIstanza.id)):
                if ST.ha_flag(self.db, r.status_id, "rivelato"):
                    p = SI.portatore_di(self.db, r)
                    if p is not None:
                        out.setdefault((type(p), p.id), _nome(self.db, r))
            return out
        return self._memo("analizzati", calcola)

    def _dagli_status(self) -> dict[tuple, list[tuple[str, dict[str, int]]]]:
        """{(modello, id) del portatore: [(nome dello status, {campo: grado})]}: ciò che gli status messi da chi guarda gli
        mostrano di chi li porta (D717), finché durano."""
        def calcola() -> dict[tuple, list]:
            ST, SI = _stati()
            mostra = {d["id"]: {x["campo"]: x["grado"] for x in d["mostra"]} for d in ST.definizioni(self.db) if d["mostra"]}
            if not mostra or self.oss is None or isinstance(self.oss, Regno):
                return {}
            out: dict[tuple, list] = {}
            for r in self.db.scalars(select(StatusIstanza).where(
                    StatusIstanza.usata_da_portatore_id.in_([x.portatore_id for x in self._suoi()]),
                    StatusIstanza.status_id.in_(mostra)).order_by(StatusIstanza.id)):
                p = PT.corpo(SI.portatore_di(self.db, r))
                if isinstance(p, (Character, Npc, CreaturaIstanza)):
                    out.setdefault((type(p), p.id), []).append((_nome(self.db, r), mostra[r.status_id]))
            return out
        return self._memo("mostra", calcola)

    def mostrato_da(self, dat, nome: str, campi: dict[str, int]) -> None:
        """Anche uno status che sta solo nello stato di uno scontro, o di un gesto, mostra chi lo porta."""
        dat = PT.corpo(dat)
        self._dagli_status().setdefault((type(dat), _id(dat)), []).append((nome, campi))

    def _da_status(self, dat, campo: str) -> list[_Fonte]:
        out = []
        for nome, campi in self._dagli_status().get((type(PT.corpo(dat)), _id(PT.corpo(dat))), ()):
            g = _su(campi, campo, True)
            if g is not None:
                legge, furt = self.lettura(), self.furtivita(dat)
                out.append(_Fonte("mostra", g if legge >= furt else max(NULLA, g - 1),
                                  f"Gli ha messo «{nome}», che lo mostra (lettura {_n(legge)} {'≥' if legge >= furt else '<'} "
                                  f"furtività {_n(furt)}{'' if legge >= furt else ': un grado in meno'})."))
        return out

    def sulle_routine(self, pg: Character) -> list[_Fonte]:
        """D717: chi conosce le routine di un PG anche senza averlo davanti: il Master le ha rivelate, o uno status che chi
        guarda gli ha messo le mostra. La prima vince."""
        m = self._del_master(pg, ROUTINE)
        return [m] if m is not None else sorted(self._da_status(pg, ROUTINE), key=lambda f: -f.grado)

    def __post_init__(self) -> None:
        if self.master or self.oss is None:  # senza osservatore (uno spettatore): solo il grado di partenza
            return
        if type(self.oss) not in _COL_OSS:
            raise VisioneNonValida("Chi guarda è un PG, un PNG, un esemplare o un'organizzazione.")
        if not isinstance(self.oss, Regno):
            self.oss = PT.corpo(self.oss)
            self._orgs = {r.voce_id: r for x in self._suoi() for r in OR.di(self.db, x, archiviate=False)}
        conds = [getattr(Visione, _COL_OSS[type(self.oss)]) == _id(x) for x in self._suoi()]
        if self._orgs:
            conds.append(Visione.regno_id.in_(list(self._orgs)))
        self._righe = list(self.db.scalars(select(Visione).where(or_(*conds), _a(presenti.ora_di(self.db, self.oss)))
                                           .order_by(Visione.id)))

    def _suoi(self) -> list:
        """Chi guarda: di un PNG tutte le sue personalità, che hanno la memoria in comune (D590)."""
        return PT.tutte(self.oss) if isinstance(self.oss, Npc) else [self.oss]

    def _sue(self, dat, campo: str) -> list[Visione]:
        col = _COL_DATO[type(dat)]
        return [r for r in self._righe if getattr(r, col) == _id(dat) and r.campo == campo]

    def _del_master(self, dat, campo: str) -> _Fonte | None:
        """La riga del Master che vale: sul campo, altrimenti sul portatore in sé (di un luogo no: ogni parte ha il suo
        grado, D595); quella dell'osservatore vince su quelle delle sue organizzazioni, fra queste la più alta."""
        # nemmeno le routine: chi ha avuto rivelato un PG non per questo sa come passa le giornate (D695, D717)
        for c in ((campo, "") if campo and campo != ROUTINE and not isinstance(dat, Possedimento) else (campo,)):
            righe = self._sue(dat, c)
            if not righe:
                continue
            proprie = [r for r in righe if r.regno_id is None or isinstance(self.oss, Regno)]
            r = proprie[0] if proprie else max(righe, key=lambda x: x.grado)
            chi = "" if r in proprie else f" all'organizzazione {_nome(self.db, self._orgs[r.regno_id])}"
            su = "" if c == campo else " (sul portatore in sé)"
            return _Fonte("master", r.grado, f"Il Master l'ha rivelato{chi}{su}.", r.id)
        return None

    def fonti(self, dat, campo: str = "") -> list[_Fonte]:
        """Tutte le fonti che danno un grado su quel dato, la prima che vale per prima."""
        controlla(dat, campo)
        if self.master:
            return [_Fonte("master", INTERO, "Il Master vede tutto.")]
        m = self._del_master(dat, campo)
        if m is not None:
            return [m]
        out: list[_Fonte] = []
        oss, db = self.oss, self.db
        if isinstance(dat, NARRATIVO):
            out += _narrativo(self, dat)
        elif isinstance(dat, Possedimento):
            out += self._del_luogo(dat, campo)
        elif isinstance(dat, StatusIstanza):
            g = ESATTO if dat.visibile_al_giocatore else NULLA
            out.append(_Fonte("partenza", g, "Uno status visibile." if g else "Uno status nascosto (D53)."))
            if g == NULLA and not isinstance(oss, Regno):  # D714: chi l'ha messo, e chi se ne accorge
                if dat.usata_da_portatore_id in {x.portatore_id for x in self._suoi()}:
                    out.append(_Fonte("parte", ESATTO, "L'ha messo lui."))
                elif dat.occulta is not None and self.lettura() >= dat.occulta:
                    out.append(_Fonte("percepire", ESATTO, f"Se ne accorge: Lettura {_n(self.lettura())} contro {dat.occulta}."))
        elif campo in CAMPI_SOLO_PERCEPITI:
            out += self._calcolate(dat, campo, analisi=False)
        else:
            if type(oss) is type(dat) and oss.id == PT.corpo(dat).id:
                out.append(_Fonte("parte", INTERO, "È lui stesso."))
            elif isinstance(dat, CreaturaIstanza) and isinstance(oss, Character) and famigli.padrone_id(db, dat) == oss.id:
                out.append(_Fonte("parte", INTERO, "È il suo famiglio."))
            elif campo in CAMPI_DEI_COMPAGNI and not isinstance(oss, Regno) and self._memo(
                    ("gruppo", type(dat), _id(dat)), lambda: any(gruppi.stesso_gruppo(db, x, dat) for x in self._suoi())):
                out.append(_Fonte("compagno", ESATTO, "È un compagno del suo gruppo."))
            out += self._calcolate(dat, campo, analisi=campo not in SENZA_ANALISI)
        out.sort(key=lambda f: -f.grado)
        return out

    def _del_luogo(self, p: Possedimento, campo: str) -> list[_Fonte]:
        """D595: chi lo tiene o lo amministra lo vede tutto; chi vi ha la sede della sua organizzazione lo conosce, numeri
        esclusi; chi vi è partito ne sa il nome e la descrizione. Poi la partenza."""
        out: list[_Fonte] = []
        miei = {x.portatore_id for x in self._suoi()} if not isinstance(self.oss, Regno) else set()
        seggio = self.db.get(Seggio, p.amm_seggio_id) if p.amm_seggio_id is not None else None
        if p.portatore_id in miei or (isinstance(self.oss, Regno) and p.regno_id == self.oss.voce_id):
            out.append(_Fonte("parte", INTERO, "Lo tiene."))
        elif p.amm_portatore_id in miei or (seggio is not None and seggio.portatore_id in miei):
            out.append(_Fonte("parte", INTERO, "Lo amministra."))
        elif campo != "numeri" and any(r.sede_id == p.id for r in self._orgs.values()):
            out.append(_Fonte("parte", ESATTO, "È la sede di una sua organizzazione."))
        elif campo == "" and isinstance(self.oss, Character) and self.oss.luogo_di_partenza_id == p.id:
            out.append(_Fonte("parte", ESATTO, "È il luogo da cui è partito (D527)."))
        chiave = f"luogo_{campo}" if campo else "luogo"
        out.append(_Fonte("partenza", self._memo(("partenza", chiave), lambda: regole.visione_partenza(self.db, chiave)),
                          "Il grado di partenza (regola del Master)."))
        return out

    def _calcolate(self, dat, campo: str, analisi: bool = True) -> list[_Fonte]:
        """Averlo analizzato (se `analisi`), uno status che lo mostra (D717), percepire e la partenza (abbassata da celare), D372."""
        out: list[_Fonte] = self._da_status(dat, campo)
        corpo = PT.corpo(dat)  # D590: analizzare, percepire e celare riguardano il corpo
        nome = self.analizzati().get((type(corpo), _id(corpo))) if analisi else None
        if nome is not None:
            out.append(_Fonte("rivelato", INTERO, f"L'ha analizzato: lo vede intero finché dura «{nome}»."))
        perc = _su(self.percepiti(), campo, True)
        cel = _su(self.celati(dat), campo, False)
        partenza = self._memo(("partenza", campo), lambda: regole.visione_partenza(self.db, campo))
        if perc is None and (cel is None or cel >= partenza):
            out.append(_Fonte("partenza", partenza, "Il grado di partenza (regola del Master)."))
            return out
        legge, furt = self.lettura(), self.furtivita(dat)
        if perc is not None:
            quando = " Vale quando lo incontra." if campo == ROUTINE else ""  # D717
            if legge >= furt:
                out.append(_Fonte("percepire", perc, f"Lo percepisce (lettura {_n(legge)} ≥ furtività {_n(furt)}).{quando}"))
            else:
                out.append(_Fonte("percepire", max(NULLA, perc - 1),
                                  f"Lo percepisce a fatica (lettura {_n(legge)} < furtività {_n(furt)}): un grado in meno.{quando}"))
        if cel is not None and cel < partenza and not (perc is not None and legge >= furt):
            out.append(_Fonte("partenza", cel, f"Il grado di partenza, abbassato: lo cela (furtività {_n(furt)})."))
        else:
            out.append(_Fonte("partenza", partenza, "Il grado di partenza (regola del Master)."
                              + (" Lo cela, ma la percezione lo scopre." if cel is not None and cel < partenza else "")))
        return out

    def grado(self, dat, campo: str = "") -> int:
        return self.fonti(dat, campo)[0].grado

    def del_master(self, dat, campo: str = "") -> int | None:
        """Il grado della riga del Master che vale per chi guarda (la sua, altrimenti la più alta delle sue
        organizzazioni); None = nessuna riga. Per i moduli del narrativo, che decidono il resto (D373)."""
        if self.master:
            return INTERO
        m = self._del_master(dat, campo)
        return m.grado if m is not None else None

    def conosce(self, dat) -> bool:
        """Un dato sì/no (il narrativo, D373): chi guarda lo conosce?"""
        return self.grado(dat) >= ESATTO

    def esistenze(self) -> list[Any]:
        """D596: i dati del narrativo di cui chi guarda sa solo che ci sono (dalle sue righe e da quelle delle sue
        organizzazioni; le routine di un PG anche da uno status che gli ha messo, D717)."""
        out: dict[tuple, Any] = {}
        for r in self._righe:
            if r.grado == ESISTE:
                dat = _portatore_di(self.db, r, _COL_DATO)
                if isinstance(dat, NARRATIVO) and self.grado(dat) == ESISTE:
                    out.setdefault((type(dat), _id(dat)), dat)
        pg = {i for (m, i) in self._dagli_status() if m is Character}
        pg |= {r.di_pg_id for r in self._righe if r.campo == ROUTINE}
        for i in self.db.scalars(select(Innesco).where(Innesco.pg_id.in_(pg), Innesco.attivo.is_(True)).order_by(Innesco.id)) if pg else ():
            if con_esiti(i) and self.grado(i) == ESISTE:
                out.setdefault((Innesco, i.id), i)
        return list(out.values())

    def regni_ignoti(self) -> dict[int, str]:
        """D489: {id: nome} dei regni nascosti che chi guarda non conosce (il Master: nessuno; senza osservatore:
        tutti i nascosti). Ciò che le uscite per il giocatore mostrano come «????» (app/regni.py, `maschera`)."""
        def calcola() -> dict[int, str]:
            if self.master:
                return {}
            righe = self.db.scalars(select(Regno).where(Regno.accesso == "nascosto"))
            return {r.voce_id: OR.nome_org(self.db, r.voce_id) for r in righe if not self.conosce(r)}
        return self._memo("regni_ignoti", calcola)


def _narrativo(lettore: Lettore, dat) -> list[_Fonte]:
    """Chi è parte di un dato del narrativo e il suo grado di partenza (D373): lo dice il modulo di quel dato. Senza
    nessuno dei due, la partenza è nulla."""
    db, oss = lettore.db, lettore.oss
    out: list[_Fonte] = []
    if isinstance(dat, Legame):
        if isinstance(oss, Character) and dat.char_id == oss.id:
            out.append(_Fonte("parte", ESATTO, "È nella sua mappa: l'ha scritto lui."))
    elif isinstance(dat, (Missione, MissioneObiettivo, MissioneFinale)):
        if isinstance(oss, Character):
            from . import missioni as MS  # import locale: missioni legge la visione
            if MS.conosce_per_regola(db, oss, dat):
                out.append(_Fonte("parte", ESATTO, "La conosce per la regola di partenza delle missioni (D250)."))
    elif isinstance(dat, RegnoRelazione) and dat.pubblica:
        out.append(_Fonte("partenza", ESATTO, "Una relazione pubblica: la sanno tutti (D308)."))
    elif isinstance(dat, Innesco) and dat.pubblico:
        out.append(_Fonte("partenza", ESATTO, "Un evento pubblico: lo sanno tutti (D383)."))
    elif isinstance(dat, Regno):
        # D489: un regno non nascosto lo sanno tutti; di uno nascosto chi ne è parte (cittadino, membro, un
        # possedimento nelle sue terre, un seggio), l'organizzazione stessa
        if dat.accesso != "nascosto":
            out.append(_Fonte("partenza", ESATTO, "Un regno non nascosto: lo sanno tutti (D489)."))
        elif isinstance(oss, Regno) and oss.voce_id == dat.voce_id:
            out.append(_Fonte("parte", ESATTO, "È l'organizzazione stessa."))
        elif isinstance(oss, Character):
            from . import regni  # import locale: i regni leggono la visione
            perche = regni.parte_del_regno(db, oss, dat)
            if perche:
                out.append(_Fonte("parte", ESATTO, f"{perche} (D489)."))
    elif isinstance(dat, OggettoParte):
        # D507: chi ha l'abilità della parte al grado minimo la legge
        from . import oggetto_parti  # import locale: le parti leggono la visione
        perche = oggetto_parti.per_abilita(db, oss, dat)
        if perche:
            out.append(_Fonte("parte", ESATTO, f"{perche} (D507)."))
    elif isinstance(dat, TEMPO) and isinstance(oss, Character):
        from . import regni, reputazione  # import locali: leggono la visione
        perche = (reputazione.parte_di(db, oss, dat) if isinstance(dat, ReputazioneEvento)
                  else regni.parte_di(db, oss, dat))
        if perche:
            out.append(_Fonte("parte", INTERO if con_esiti(dat) else ESATTO, f"{perche} (D382)."))
    if con_esiti(dat) and dat.pg_id is not None and not any(f.grado == INTERO for f in out):
        for f in lettore.sulle_routine(db.get(Character, dat.pg_id)):  # D717: in mezzo si sa solo che ce l'ha
            out.append(_Fonte(f.fonte, ESISTE if f.grado == MINIMO else f.grado, f.perche, f.riga_id))
    if not out:
        out.append(_Fonte("partenza", NULLA, "Il grado di partenza: nessuno lo sa."))
    return out


def _n(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else f"{x:g}"


def controlla(dat, campo: str) -> None:
    if type(dat) not in _COL_DATO:
        raise VisioneNonValida("Il dato è un PG, un PNG, un esemplare, un'istanza di status, un legame, un segreto, una "
                               "missione, un obiettivo, un finale, una relazione fra regni, un luogo, un innesco, un seggio, un "
                               "vassallaggio, un evento della storia o della reputazione, una posizione, un regno, una parte del "
                               "testo di un oggetto, un altro nome di un PNG, chi è in realtà una personalità, un terreno di caccia.")
    campi = CAMPI_LUOGO if isinstance(dat, Possedimento) else CAMPI
    if campo not in campi:
        raise VisioneNonValida(f"Campo sconosciuto: «{campo}» (oggi: {', '.join(c for c in campi if c)}).")
    if isinstance(dat, StatusIstanza) and campo:
        raise VisioneNonValida("Di uno status si vede lo status in sé: nessun campo.")
    if isinstance(dat, NARRATIVO) and campo:
        raise VisioneNonValida("Del narrativo si vede il dato in sé: nessun campo.")


def grado(db: Session, oss, dat, campo: str = "", *, master: bool = False) -> int:
    """Il grado con cui `oss` vede `dat` (e il suo `campo`). Per molte letture dello stesso osservatore: `Lettore`."""
    return Lettore(db, oss, master).grado(dat, campo)


def spiega(db: Session, oss, dat, campo: str = "", *, master: bool = False) -> dict:
    """Il perché, per il Master: il grado che vale e tutte le fonti, la vincente per prima."""
    fs = Lettore(db, oss, master).fonti(dat, campo)
    return {"grado": fs[0].grado, "nome_grado": nome_grado(fs[0].grado),
            "fonti": [{"fonte": f.fonte, "grado": f.grado, "nome_grado": nome_grado(f.grado), "perche": f.perche,
                       "riga_id": f.riga_id} for f in fs]}


# ---------------------------------------------------------------- la vista di uno scontro (D354, passo 2)

def vista_scontro(db: Session, state: dict, oss, propri=(), lettore: Lettore | None = None) -> "E.Vista":
    """**Ciò che `oss` vede dei combattenti di uno scontro** (o dello stato di lavoro di un gesto), per il motore
    (`engine.Vista`): per ogni combattente che è un portatore salvato i gradi del `Lettore`; chi non lo è (un'evocazione,
    un bersaglio «a voce», una creatura senza esemplare) vale la partenza. `propri` = gli id dei combattenti di chi
    guarda (i suoi PG e le loro evocazioni): li vede interi. `oss` None = uno spettatore senza PG: la partenza.
    Delle istanze di status: il grado di quelle su cui chi guarda ha una riga (il Master le mostra o le nasconde).
    D372: un combattente a cui chi guarda ha applicato nello scontro uno status «rivelato» (Analisi) è intero, come
    fuori dallo scontro. `lettore` = quello di `oss`, se chi chiama lo ha già."""
    from . import engine as E
    from . import status as ST
    from . import status_istanze as SI
    lettore = lettore or Lettore(db, oss)
    campi = E.CAMPI_VISTA
    gradi: dict[str, dict] = {}
    combattenti = state.get("combattenti") or {}
    corpi = {cid: SI.portatore(db, ST.portatore_di(cb)) for cid, cb in combattenti.items()}
    portatori = {cid: PT.visto(db, combattenti[cid], p) for cid, p in corpi.items()}  # D590: chi si ha davanti
    io = PT.corpo(oss)
    miei = {cid for cid, p in corpi.items()
            if io is not None and p is not None and type(p) is type(io) and p.id == _id(io)}
    # D717: ciò che gli status messi qui da chi guarda mostrano di chi li porta
    mostra = {d["id"]: {x["campo"]: x["grado"] for x in d["mostra"]} for d in ST.definizioni(db) if d["mostra"]} if miei else {}
    qui = {cid: [(x["nome"], mostra[x["status_id"]]) for x in cb.get("status") or ()
                 if x.get("status_id") in mostra and x.get("fonte") in miei] for cid, cb in combattenti.items()}
    for cid, sts in qui.items():
        for nome, campi_ in sts:
            if portatori[cid] is not None and type(portatori[cid]) in _COL_DATO:
                lettore.mostrato_da(portatori[cid], nome, campi_)
    for cid, cb in combattenti.items():
        p = portatori[cid]
        if cid in propri or any(x.get("fonte") in miei for x in E.statuses(cb, "rivelato")):
            # interi, tranne i campi che solo percepire e il Master mostrano (D377) e le routine (D717)
            gradi[cid] = {k: INTERO if k not in SENZA_ANALISI else
                          (lettore.grado(p, k) if p is not None and type(p) in _COL_DATO else regole.visione_partenza(db, k))
                          for k in campi}
            continue
        if p is not None and type(p) in _COL_DATO:
            gradi[cid] = {k: lettore.grado(p, k) for k in campi}
        elif qui[cid]:  # chi non è salvato non ha una furtività: lo status lo mostra e basta
            gradi[cid] = {k: max(regole.visione_partenza(db, k), *(_su(c, k, True) or NULLA for _, c in qui[cid])) for k in campi}
    istanze = {r.di_status_id: lettore.grado(db.get(StatusIstanza, r.di_status_id))
               for r in lettore._righe if r.di_status_id is not None and db.get(StatusIstanza, r.di_status_id)}
    # D715, D717: chi ha messo uno status nascosto lo vede, qui o prima dello scontro
    coperti = {x["istanza"]: x.get("fonte") in miei for cb in combattenti.values() for x in cb.get("status") or ()
               if x.get("nascosto") and x.get("istanza") is not None} if miei else {}
    if coperti:
        coperti.update(dict.fromkeys(db.scalars(select(StatusIstanza.id).where(
            StatusIstanza.id.in_(coperti), StatusIstanza.usata_da_portatore_id.in_([x.portatore_id for x in lettore._suoi()]))), True))
    for i, suo in coperti.items():
        if suo:
            istanze.setdefault(i, ESATTO)
    return E.Vista(gradi, {k: regole.visione_partenza(db, k) for k in campi}, istanze, fasce_vita.per_motore(db))  # D506


# ---------------------------------------------------------------- scrittura (il Master)

def _a(ora: int):
    """La condizione: le righe che valgono a quell'ora."""
    return and_(Visione.dal <= ora, or_(Visione.al.is_(None), Visione.al > ora))


def in_corso(db: Session, righe) -> list[Visione]:
    """Delle righe, quelle che valgono adesso, ognuna al presente di chi guarda (D592)."""
    ore: dict[tuple, int] = {}
    out = []
    for r in righe:
        k = (r.portatore_id, r.regno_id)
        if k not in ore:
            ore[k] = presenti.ora_di(db, _portatore_di(db, r, _COL_OSS))
        if r.dal <= ore[k] and (r.al is None or r.al > ore[k]):
            out.append(r)
    return out


def riga(db: Session, oss, dat, campo: str = "") -> Visione | None:
    """La riga del Master che vale adesso per quell'osservatore (non quelle che eredita), se c'è."""
    return db.scalar(select(Visione).where(Visione.chiave == chiave_di(oss, dat, campo), _a(presenti.ora_di(db, oss))))


def riporta(db: Session, cond, prima: int, ora: int) -> None:
    """Il tempo di chi guarda torna da `prima` a `ora` («Annulla», una correzione dell'orologio): ciò che il Master ha
    rivelato o tolto nel frattempo vale dall'ora a cui si è tornati. `cond` = di quali osservatori."""
    if ora >= prima:
        return
    db.flush()
    for r in list(db.scalars(select(Visione).where(cond, or_(Visione.dal.between(ora + 1, prima),
                                                             Visione.al.between(ora + 1, prima))).order_by(Visione.dal))):
        dal = min(r.dal, ora)
        al = ora if r.al is not None and r.al <= prima else r.al
        if al is not None and al <= dal:
            db.delete(r)
        else:
            r.dal, r.al = dal, al
        db.flush()


def rivela(db: Session, oss, dat, campo: str, g: int, *, nota: str = "", dal: int | None = None) -> Visione:
    """**Il Master dà (o nega) un permesso** (D592): vale da `dal` in poi (senza: da adesso, al presente di chi
    guarda). Da quel momento prende il posto della riga di prima, che resta come storia."""
    controlla(dat, campo)
    if type(oss) not in _COL_OSS:
        raise VisioneNonValida("Chi guarda è un PG, un PNG, un esemplare o un'organizzazione.")
    if isinstance(g, bool) or not isinstance(g, int) or not NULLA <= g <= INTERO:
        raise VisioneNonValida(f"Il grado va da {NULLA} ({GRADI[NULLA]}) a {INTERO} ({GRADI[INTERO]}).")
    if isinstance(dat, NARRATIVO) and g not in GRADI_NARRATIVO and not (g == INTERO and con_esiti(dat)):
        raise VisioneNonValida("Del narrativo: grado 0 (non lo sa), 1 (sa che c'è, non che cosa) o 3 (lo sa); 4 (sa "
                               "anche com'è andata) solo di una routine.")
    nota = str(nota or "").strip()
    if len(nota) > NOTA_MAX:
        raise VisioneNonValida(f"La nota è lunga al massimo {NOTA_MAX} caratteri.")
    if dal is None:
        dal = presenti.ora_di(db, oss)
    elif isinstance(dal, bool) or not isinstance(dal, int) or dal < 0:
        raise VisioneNonValida("Il giorno d'inizio è un'ora dell'orologio di gioco.")
    k = chiave_di(oss, dat, campo)
    v = None
    for r in list(db.scalars(select(Visione).where(Visione.chiave == k, or_(Visione.al.is_(None), Visione.al > dal)))):
        if r.dal > dal:
            db.delete(r)
        elif r.dal == dal or r.grado == g:
            v = r
        else:
            r.al = dal
    db.flush()
    if v is None:
        v = Visione(chiave=k, campo=campo, dal=dal, **{_COL_OSS[type(oss)]: _id(PT.corpo(oss)), _COL_DATO[type(dat)]: _id(dat)})
        db.add(v)
    v.al, v.grado, v.nota, v.at = None, g, nota, _ora()
    db.flush()
    return v


def di_riga(db: Session, vid) -> tuple[Any, Any]:
    """(chi guarda, che cosa) di una riga."""
    v = per_id(db, Visione, vid)
    if v is None:
        raise NonTrovata(f"Visione non trovata: {vid}.")
    return _portatore_di(db, v, _COL_OSS), _portatore_di(db, v, _COL_DATO)


def togli(db: Session, vid) -> None:
    """Da adesso non vale più, e resta come storia (D592). Una riga già finita, o che non è mai valsa, sparisce."""
    v = per_id(db, Visione, vid)
    if v is None:
        raise NonTrovata(f"Visione non trovata: {vid}.")
    ora = presenti.ora_di(db, _portatore_di(db, v, _COL_OSS))
    if v.dal >= ora or (v.al is not None and v.al <= ora):
        db.delete(v)
    else:
        v.al = ora
    db.flush()


def _portatore_di(db: Session, v: Visione, colonne: dict) -> Any:
    for m, c in colonne.items():
        if getattr(v, c) is not None:
            return Identita(db.get(Npc, getattr(v, c))) if m is Identita else db.get(m, getattr(v, c))
    return None


def per_api(db: Session, v: Visione) -> dict:
    oss, dat = _portatore_di(db, v, _COL_OSS), _portatore_di(db, v, _COL_DATO)
    return {"id": v.id, "osservatore": chiave_api(db, oss), "dato": chiave_api(db, dat, dato_=True), "campo": v.campo,
            "grado": v.grado, "nome_grado": nome_grado(v.grado), "dal": v.dal, "al": v.al,
            "vale": bool(in_corso(db, [v])), "nota": v.nota, "at": v.at}


def elenco(db: Session, oss=None, dat=None) -> list[Visione]:
    """Le visioni scritte, anche finite, di un osservatore se si indica (solo le sue righe, non quelle ereditate) e su un
    dato se si indica."""
    q = select(Visione)
    if oss is not None:
        q = q.where(getattr(Visione, _COL_OSS[type(oss)]) == _id(oss))
    if dat is not None:
        q = q.where(getattr(Visione, _COL_DATO[type(dat)]) == _id(dat))
    return list(db.scalars(q.order_by(Visione.id)))


def scelte(db: Session) -> dict:
    """Per l'interfaccia del Master (D354 passo 5): chi può guardare e che cosa si può rivelare, con i nomi.
    {osservatori: [{tipo, id, nome}], dati: [{tipo, id, nome}]}. Le istanze di status non ci sono: si rivelano dal
    portatore (scontro, plancia). Dei regni, solo i nascosti (D489)."""
    from .models import MissionePartecipazione
    oss: list[dict] = []
    for c in db.scalars(select(Character).order_by(Character.name, Character.id)).unique():
        oss.append(chiave_api(db, c))
    for n in db.scalars(select(Npc).order_by(Npc.name, Npc.id)):
        oss.append(chiave_api(db, n))
    for r in OR.tutte(db, archiviate=False):
        oss.append(chiave_api(db, r))
    dati = [dict(o) for o in oss if o["tipo"] in ("pg", "npc")]
    for e in db.scalars(select(CreaturaIstanza).order_by(CreaturaIstanza.id)):
        dati.append(chiave_api(db, e, dato_=True))
    for m in (Legame, SegretoLegame, Missione, RegnoRelazione, *TEMPO):
        dati += [chiave_api(db, x, dato_=True) | ({"esiti": True} if con_esiti(x) else {})
                 for x in db.scalars(select(m).order_by(m.id))]
    for m in (MissioneObiettivo, MissioneFinale):
        for x in db.scalars(select(m).order_by(m.id)):
            mid = x.missione_id
            if mid is None and x.partecipazione_id is not None:
                p = db.get(MissionePartecipazione, x.partecipazione_id)
                mid = p.missione_id if p is not None else None
            mis = db.get(Missione, mid) if mid is not None else None
            d = chiave_api(db, x, dato_=True)
            d["nome"] = f"{mis.titolo}: {d['nome']}" if mis is not None else d["nome"]
            dati.append(d)
    # D489: i regni nascosti (degli altri regni lo sanno tutti: una riga non cambierebbe ciò che si vede)
    dati += [chiave_api(db, r, dato_=True) for r in OR.tutte(db, archiviate=False) if r.accesso == "nascosto"]
    dati += [chiave_api(db, x, dato_=True)
             for x in db.scalars(select(Possedimento).order_by(Possedimento.nome, Possedimento.id))]
    dati += [chiave_api(db, x, dato_=True) for x in db.scalars(select(TerrenoCaccia).order_by(TerrenoCaccia.nome, TerrenoCaccia.id))]
    # D508: gli altri nomi dei PNG
    dati += [chiave_api(db, x, dato_=True) for x in db.scalars(select(PngAlias).order_by(PngAlias.npc_id, PngAlias.id))]
    # D590: di chi è ogni personalità dei PNG che ne hanno più di una
    dati += [chiave_api(db, Identita(x), dato_=True) for n in db.scalars(select(Npc).where(Npc.id.in_(
        select(Npc.corpo_id).where(Npc.corpo_id.is_not(None)))).order_by(Npc.id)) for x in PT.tutte(n)]
    # D507: le parti del testo degli oggetti
    dati += [chiave_api(db, x, dato_=True) for x in db.scalars(select(OggettoParte).order_by(
        OggettoParte.oggetto_id, OggettoParte.ordine, OggettoParte.id))]
    return {"osservatori": oss, "dati": dati}
