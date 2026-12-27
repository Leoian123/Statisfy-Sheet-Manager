"""Catalogo delle abilità (passo 7a della migrazione a entità, docs/migrazione/SCHEMA.md §3.4 e §3.5; D1, D3, D16,
D20, D34, D41, D59, D60).

È il solo modulo che legge e scrive `abilita`, `abilita_genitore`, `incantesimo_sfera` e `categoria_skill`: gli altri moduli ricevono
le definizioni da qui (`per_id`, `per_nome`, `definizioni`, `rami_di`, `conoscenza_della_sfera`) e non interrogano
queste tabelle.

Un'abilità del catalogo è la **definizione di base** (D1): una sola per tutti, con id. Chi la conosce (l'istanza del
personaggio, passo 7b) la indica per id e non ne copia mai né il nome né la meccanica.

Regole:
- il tipo (`incantesimo`, `miracolo`, `skill`, `passiva`, `attiva`) è `voce.sottotipo` e non cambia mai; il nome è
  unico dentro lo stesso tipo (D34);
- un miracolo ha sempre il suo dio, per id, e solo lui ha la potenza `(1 + c × (grado − 1)) × (a + b × Fede)` (D16,
  D27, D67): qui si salvano i tre numeri; un effetto della meccanica la usa con la base `potenza` (app/mech.py), e
  allora `a` e `b` sono obbligatori (`c` vuoto vale 1). La calcola `rules.potenza_miracolo`, il solo punto che lo fa;
- una specializzazione è anche la disciplina da cui deriva (D64): `catena` ed `e_un` risalgono i genitori;
- **una definizione può avere più di un genitore (D99)**: `deriva_da_id` è il primo, quello sotto cui sta l'istanza
  nell'albero del personaggio; gli altri sono righe di `abilita_genitore` (`altri_genitori`, `imposta_genitori`).
  Una sintesi di due rami vale come ciascuno dei due ed eredita da entrambe le linee; `catena` conta una volta sola
  un antenato comune. Oggi nessuna schermata e nessuna richiesta li scrive: c'è lo schema e ci sono le funzioni;
- una formula di un incantesimo può leggere il grado nella sfera (D63), indicando la sfera per id: `_controlla`
  verifica che sia una delle sue;
- **il tipo di danno di un miracolo si sceglie quando lo si scrive e resta quello scritto** (D200, precisa D41): solo
  fra i tipi ammessi dal suo dio (sistema, sfere, il dominio del dio e il suo ramo: `tipi_non_ammessi`); un danno che
  non ne indica uno prende il dominio del dio (`mech_di_miracolo`);
- le sfere di un incantesimo sono righe di `incantesimo_sfera`, con `grado_richiesto` vuoto = non stimato (D3);
- la skill «conoscenza della sfera» ha `sfera_id`: una per sfera (D3). «Gravità» è Spatium (D36): è un alias;
- un ramo («Spada: Iaido») è una skill con `deriva_da_id`: una sola definizione per ramo (D20);
- la categoria di una skill è una voce del catalogo, in un elenco curato dal Master (D60): solo per raggruppare;
- **dentro la meccanica salvata ogni entità è un riferimento** (`fisico`, `voce:<id>`), mai un nome (D41; passo 7c):
  i tipi di danno, gli status, la risorsa di un costo e dell'azione «risorsa», le etichette (D368: una voce di tipo
  `etichetta`, oppure una sfera o un dio), le abilità citate («dopo quale abilità», le combo, le fusioni), la statistica del catalogo modificata da un effetto,
  la specie di un'evocazione (una voce del bestiario). I nomi si accettano solo dove una richiesta entra nel
  programma e diventano riferimenti in `mech_da_nomi`. `mech_con_nomi` fa il percorso inverso, per mostrare. Un'abilità
  citata che non è nel catalogo viene rifiutata; l'attacco base è `attacco`, vocabolario del motore;
- le voci non si cancellano: si archiviano (scelta tecnica 2);
- **la condizione d'uso di un'abilità passiva (D112)**: `vale_usando_id` dice «vale usando quell'abilità o un suo
  discendente». È un campo di ogni abilità passiva, chiunque la conceda (un titolo, una razza, uno status, una
  specializzazione, il Master), e vale per tutta l'abilità: ogni suo effetto e ogni sua riga di modificatore. Vuoto =
  nessuna condizione d'uso. Insieme agli inneschi dei suoi effetti è ciò che dice **quando** l'abilità agisce. Solo
  una passiva la ha; non indica mai sé stessa né un'altra passiva (una passiva non si usa: la condizione non
  sarebbe mai vera). Se è vera in un'azione lo decide `calcolo.condizione_vera`.
"""
from __future__ import annotations

import copy
import math
from typing import Any, Iterable, Mapping

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import calcolo, catalogo, creature, dei, derivabili, etichette, mech as MECH, memo, risorse, rules, sfere, statistiche, status
from . import dati_comportamento as DC
from . import passive_status as PS
from . import tipi_danno as TD
from . import voci_guadagno
from .forge import CATALOGO_TIPO
from .models import _TIPI_ABILITA, Abilita, AbilitaGenitore, CategoriaSkill, IncantesimoSfera, Pezzo, Rarita, Statistica, Voce
from .segreti_influssi import INFLUSSO

TIPI = _TIPI_ABILITA
# D524: i nomi dei tipi di abilità, una fonte per server e client (prima anche in 4 file del frontend). Una passiva o
# un'attiva la concede qualunque fonte (D113, D121): non più «(di un titolo)».
NOMI_TIPI = {"incantesimo": "Incantesimo", "miracolo": "Miracolo", "skill": "Skill", "passiva": "Passiva", "attiva": "Attiva"}
NOMI_TIPI_PLURALE = {"incantesimo": "Incantesimi", "miracolo": "Miracoli", "skill": "Skill", "passiva": "Passive",
                     "attiva": "Attive"}
MECH_VERSIONE = 1  # la versione dello schema `Mech` con cui si salva oggi (app/mech.py, campo `v`)


def x_predefinito() -> int:
    """Il grado X di una voce che non ne indica uno (D11): la regola `abilita_x_predefinito` (D461; 10 nel seme)."""
    return max(1, int(rules.regola("abilita_x_predefinito")))


# D83: i flag di comportamento che un'abilità può portare, e il solo tipo che li porta. Un flag dice che cosa è chi
# **possiede** l'abilità: per questo sta su una passiva, che vale sempre. Chi lo chiede: app/pg_abilita.py, `ha_flag`.
FLAG = catalogo.FLAG_PER_TIPO["abilita"]
FLAG_INCANTATORE = "incantatore"
TIPO_CON_FLAG = "passiva"
# D398: un flag che dice che cosa è **un'abilità con gradi**, non chi la possiede: il nucleo magico è una skill, e il
# suo grado conta (app/serialize.py, `magia_di`). Sta solo sul tipo indicato; ogni altro flag solo su una passiva
FLAG_NUCLEO_MAGICO = "nucleo_magico"
FLAG_DI_TIPO = {FLAG_NUCLEO_MAGICO: "skill"}
# Il tipo scritto dentro la meccanica (app/mech.KINDS) che ogni tipo di abilità ammette; il primo è il predefinito.
_MECH_TIPI = {"incantesimo": ("incantesimo", "passiva"), "miracolo": ("miracolo", "passiva"),
              "skill": ("skill", "attacco", "passiva"), "passiva": ("passiva",), "attiva": ("skill", "attacco")}

CATEGORIA_SFERE = "Sfera della magia"
# D36: la skill di sfera scritta «Gravità» è Spatium. {codice della sfera: altri nomi della sua conoscenza}
ALIAS_CONOSCENZE = {"Spatium": ["Gravità"]}


class AbilitaNonValida(ValueError):
    pass


_MANCA = object()  # in `modifica`: campo non indicato (None è un valore: «vuoto»)


# ---------------------------------------------------------------- meccanica: nomi ↔ riferimenti

def _effetti(m: dict):
    """Ogni effetto di una meccanica già validata (dict), figli compresi."""
    def giu(effs):
        for e in effs or []:
            yield e
            yield from giu(e.get("figli"))
    yield from giu(m.get("effetti"))
    yield from giu([i.get("effetto") for i in m.get("interazioni") or [] if i.get("effetto")])
    yield from giu([r.get("effetto") for r in m.get("rider") or [] if r.get("effetto")])


RIF_ATTACCO = "attacco"  # l'attacco base: non è un'abilità del catalogo, è vocabolario del motore (come `fisico`)


def _traduci(m: dict, tipo, st, risorsa, etichetta, citata, stat, evocata, sfera=None, voce=None) -> dict:
    """Copia della meccanica con ogni riferimento passato dalla sua funzione: `tipo` i tipi di danno, `st` gli status,
    `risorsa(testo, azione)` la risorsa di un costo o dell'azione «risorsa», `etichetta` le etichette (anche quella di
    un rider), `citata` le abilità citate (dopo quale abilità, combo, fusione), `stat` ciò a cui si riferisce una
    modifica o uno status (una statistica, un tipo di danno), `evocata` la specie di un'evocazione, `sfera` la sfera
    di cui una formula legge il grado (D63; senza, resta com'è), `voce` la voce del guadagno che una formula legge
    (D634; come sopra). È l'elenco completo di ciò che in una meccanica
    indica un'entità del catalogo."""
    out = copy.deepcopy(m)
    for e in _effetti(out):
        if e.get("formula"):
            e["formula"]["tipo"] = tipo(e["formula"].get("tipo"))
            if sfera is not None and e["formula"].get("sfera"):
                e["formula"]["sfera"] = sfera(e["formula"]["sfera"])
            if e["formula"].get("stat"):  # D193: la statistica di chi usa che la formula legge
                e["formula"]["stat"] = stat(e["formula"]["stat"])
            if voce is not None and e["formula"].get("voce"):  # D634: la voce del guadagno
                e["formula"]["voce"] = voce(e["formula"]["voce"])
        for sc in e.get("scaling") or []:
            if sfera is not None and sc.get("sfera"):
                sc["sfera"] = sfera(sc["sfera"])
        az = e.get("azione") or {}
        if az.get("status"):
            az["status"] = st(az["status"])
        ap = az.get("applicazione")  # D131: lo status dell'applicazione, per id (nel catalogo) o per nome (editor)
        if isinstance(ap, dict) and ap.get("status_id") not in (None, ""):
            x = ap["status_id"]
            ap["status_id"] = st(TD.rif_voce(x) if isinstance(x, int) and not isinstance(x, bool) else str(x))
        if az.get("op") == "risorsa":
            az["risorsa"] = risorsa(az.get("risorsa") or "", True)
        if az.get("stat"):
            az["stat"] = stat(az["stat"])
        if az.get("op") == "evoca" and az.get("nome"):
            az["nome"] = evocata(az["nome"])
        tr = e.get("trigger") or {}
        if tr.get("evento") == "dopo_abilita" and tr.get("abilita"):
            tr["abilita"] = citata(tr["abilita"])
        for c in (e.get("condizioni") or []) + (e.get("scaling") or []):
            if c.get("status"):
                c["status"] = st(c["status"])
    for c in out.get("costi") or []:
        if c.get("status"):
            c["status"] = st(c["status"])
        c["risorsa"] = risorsa(c.get("risorsa") or "MP", False)
    for i in out.get("interazioni") or []:
        if i.get("consuma_status"):
            i["consuma_status"] = st(i["consuma_status"])
        if i.get("dopo"):
            i["dopo"] = citata(i["dopo"])
    if out.get("etichette"):
        out["etichette"] = list(dict.fromkeys(e for e in (etichetta(x) for x in out["etichette"]) if e))
    for r in out.get("rider") or []:
        if r.get("etichetta"):
            r["etichetta"] = etichetta(r["etichetta"])
    if out.get("fusione"):
        out["fusione"] = [citata(x) for x in out["fusione"]]
    return out


def _trova_citata(db: Session, nome: str) -> int:
    """L'abilità del catalogo citata per nome in una meccanica. Il nome è unico solo dentro un tipo (D34): se più
    tipi hanno un'abilità con quel nome non si indovina."""
    trovate = [v for v in (catalogo.trova(db, "abilita", nome, t) for t in TIPI) if v is not None]
    if not trovate:
        raise AbilitaNonValida(f"Meccanica: «{nome}» non è un'abilità del catalogo. Un'abilità citata (dopo quale "
                               "abilità, combo, fusione) deve esistere nel catalogo; per un'etichetta scrivi #etichetta.")
    if len(trovate) > 1:
        tipi = ", ".join(NOMI_TIPI[v.sottotipo].lower() for v in trovate)
        raise AbilitaNonValida(f"Meccanica: «{nome}» è il nome di più abilità ({tipi}): rinominane una, oppure usa "
                               "un'etichetta.")
    return trovate[0].id


def mech_da_nomi(db: Session, grezza: Any, tipo_abilita: str) -> dict | None:
    """La meccanica come si salva nel catalogo, a partire da ciò che arriva da una richiesta (editor, Forgia): è
    **l'unico punto in cui i nomi scritti in una meccanica diventano riferimenti**. Valida con `Mech`, controlla sul
    catalogo risorse e tipi di danno, poi scrive ogni tipo di danno come riferimento (`fisico`, `voce:<id>`) e ogni
    status come `voce:<id>`. Un nome di status che non è nel catalogo è rifiutato (D4: niente status liberi; gli
    editor lo scelgono dall'elenco). **Dal passo 7c diventano riferimenti anche**: la risorsa di un costo e
    dell'azione «risorsa» (`voce:<id>`; «stack» e «cariche» restano, sono vocabolario del motore), le etichette
    (`voce:<id>`: una sfera o un dio come prima; **D368**, ogni altra è una voce di tipo `etichetta`, trovata per nome
    o altro nome oppure nata **abbozzo** in `etichette.trova_o_crea`), le abilità citate (`voce:<id>`, oppure
    `attacco` per l'attacco base, oppure `#voce:<id>` di un'etichetta). Un'abilità citata che non è nel catalogo è
    un errore.
    Chi manda già riferimenti li ritrova uguali. None = meccanica non definita."""
    if grezza is None or grezza == {}:
        return None
    if not isinstance(grezza, Mapping):
        raise AbilitaNonValida("Meccanica: un oggetto, oppure vuoto.")
    grezza = dict(grezza)
    ammessi = _MECH_TIPI[tipo_abilita]
    if grezza.get("tipo") not in ammessi:
        grezza["tipo"] = ammessi[0]
    m, errori = MECH.parse(grezza)
    tab = status.per_scontro(db)
    if m is not None:
        errori = MECH.catalog_errors(m, risorse.codici(db), tab["tipi_danno"]) \
            + MECH.status_errors(m, lambda nome: status.risolvi(tab, nome) is not None)
    if errori:
        raise AbilitaNonValida("Meccanica: " + errori[0])

    def st(testo: str) -> str:
        sid = status.risolvi(tab, testo)
        return TD.rif_voce(sid) if sid is not None else testo
    codici = risorse.codici(db)
    sf: dict[str, int] = {}
    for d in sfere.definizioni(db):
        sf.setdefault(catalogo.norm(d["key"]), d["id"])
        sf.setdefault(catalogo.norm(d["name"]), d["id"])

    def risorsa(testo: str, azione: bool) -> str:
        if not azione and testo in MECH.COSTI_SPECIALI:
            return testo
        vid = TD.voce_di(testo)
        if vid is None:
            vid = codici.get((testo or "MP").upper())
        if vid is None or vid not in codici.values():
            raise AbilitaNonValida(f"Meccanica: la risorsa «{testo}» non esiste nel catalogo.")
        return TD.rif_voce(vid)

    def etichetta(testo: str) -> str:
        t = str(testo or "").strip().lstrip("#").strip()
        vid = TD.voce_di(t)
        if vid is not None:
            if vid not in sf.values() and dei.per_id(db, vid) is None and etichette.per_id(db, vid) is None:
                raise AbilitaNonValida("Meccanica: un'etichetta indicata per id deve essere un'etichetta, una sfera o un "
                                       "dio del catalogo.")
            return t
        if not t:
            return t
        vid = sf.get(catalogo.norm(t))
        if vid is None:  # il nome di un dio scritto a mano come etichetta («ogni miracolo di Luxor»)
            g = dei.per_nome(db, t)
            vid = g.voce_id if g is not None else None
        if vid is None:  # D368: ogni altra etichetta è una voce del catalogo; se il nome non c'è nasce abbozzo (D6)
            try:
                vid = etichette.trova_o_crea(db, t).id
            except etichette.EtichettaNonValida as ex:
                raise AbilitaNonValida(f"Meccanica: etichetta «{t}»: {ex}") from None
        return TD.rif_voce(vid)

    def citata(testo: str) -> str:
        t = str(testo or "").strip()
        if t.startswith("#"):
            return "#" + etichetta(t)
        if catalogo.norm(t) == RIF_ATTACCO:
            return RIF_ATTACCO
        vid = TD.voce_di(t)
        if vid is not None:
            if per_id(db, vid) is None:
                raise AbilitaNonValida("Meccanica: l'abilità citata non è nel catalogo.")
            return t
        return TD.rif_voce(_trova_citata(db, t))
    stats = statistiche.mappa(db)
    ids_stat = {v["stat_id"] for v in stats.values()}

    def stat(testo: str) -> str:
        t = str(testo or "").strip()
        if t in MECH.STAT_COMBATTIMENTO:
            return t
        vid = TD.voce_di(t)
        if vid is not None:
            if vid not in ids_stat and t not in tab["tipi_danno"]["tipi"]:
                raise AbilitaNonValida("Meccanica: la statistica indicata per id non è nel catalogo.")
            return t
        s = next((v for k, v in stats.items() if k.upper() == t.upper()), None)
        if s is not None:
            return TD.rif_voce(s["stat_id"])
        rif = TD.risolvi(tab["tipi_danno"], t)
        if rif is None:
            raise AbilitaNonValida(f"Meccanica: «{t}» non è una statistica di combattimento ({', '.join(MECH.STAT_COMBATTIMENTO)}), "
                                   "né una statistica del catalogo, né un tipo di danno.")
        return rif

    def evocata(testo: str) -> str:
        t = str(testo or "").strip()
        vid = TD.voce_di(t)
        if vid is not None:
            if creature.specie(db, vid) is None:
                raise AbilitaNonValida("Meccanica: la creatura evocata non è nel bestiario.")
            return t
        # il nome di una specie diventa una voce del bestiario nel punto che lo fa per tutti: la trova, o nasce abbozzo
        return TD.rif_voce(creature.trova_o_crea(db, t).voce_id)

    def sfera(testo: str) -> str:
        """La sfera di cui una formula legge il grado (D63): per id, oppure con il codice o il nome."""
        t = str(testo or "").strip().lstrip("#").strip()
        vid = TD.voce_di(t)
        if vid is None:
            vid = sf.get(catalogo.norm(t))
        if vid is None or vid not in sf.values():
            raise AbilitaNonValida(f"Meccanica: «{t}» non è una sfera del catalogo (la sfera di cui la formula legge il grado).")
        return TD.rif_voce(vid)

    def voce(testo: str) -> str:
        """La voce del guadagno che una formula legge (D634): per id, oppure con il nome."""
        t = str(testo or "").strip()
        vid = TD.voce_di(t)
        v = db.get(Voce, vid) if vid is not None else catalogo.trova(db, "voce_guadagno", t)
        if v is None or v.tipo != "voce_guadagno":
            raise AbilitaNonValida(f"Meccanica: «{t}» non è una voce del guadagno del catalogo (D634).")
        return TD.rif_voce(v.id)
    out = _traduci(MECH.dump(m), lambda t: TD.risolvi(tab["tipi_danno"], t) if t else "", st, risorsa, etichetta, citata, stat,
                   evocata, sfera, voce)
    for e in _effetti(out):
        f = e.get("formula") or {}
        if f.get("molt") == MECH.STATISTICA and TD.voce_di(f.get("stat")) not in ids_stat:
            raise AbilitaNonValida("Meccanica: la formula legge una statistica di chi usa: indicane una del catalogo "
                                   "(la Fede, la Forza…), non una statistica di combattimento né un tipo di danno (D193).")
    return _ap_per_id(out)  # D4, D131: nel catalogo l'applicazione indica lo status con il suo id


def tabella(db: Session, tab: Mapping | None = None) -> dict:
    """Ciò che serve a mostrare una meccanica del catalogo con i nomi (`mech_con_nomi`, `descrivi`): gli status e i
    tipi di danno di `status.per_scontro`, più i codici delle risorse e i nomi delle abilità, per id. Si legge una
    volta e si passa a chi mostra più meccaniche."""
    if tab is not None and "risorse_codici" in tab:
        return dict(tab)
    out = dict(tab or status.per_scontro(db))
    out["risorse_codici"] = {vid: codice for codice, vid in risorse.codici(db).items()}
    out["abilita_nomi"] = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.tipo == "abilita")).all())
    out["creature_nomi"] = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.tipo == "creatura")).all())
    out["statistiche_codici"] = {v["stat_id"]: codice for codice, v in statistiche.mappa(db).items()}
    out["dei_nomi"] = {g["id"]: g["name"] for g in dei.definizioni(db)}
    out["etichette_nomi"] = etichette.nomi(db)  # D368
    out["guadagno_nomi"] = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.tipo == "voce_guadagno")).all())
    return out


def voci_editor(db: Session) -> dict[str, dict[str, dict]]:
    """**Il vocabolario per id dell'editor delle meccaniche** (D368; `GET /api/forge/meta` → `mech.voci`): per ogni
    tipo di voce che una meccanica indica, {riferimento: {nome, alias?, gruppo?, abbozzo?, desc?}}. La chiave è il
    riferimento **come si scrive nella meccanica** (`voce:<id>`, oppure il codice del motore: `fisico`, `precisione`,
    `attacco`): l'editor sceglie la chiave, il nome serve a mostrare e a cercare. Le archiviate restano fuori (si
    mostrano, se già scritte, con il nome che `mech_testo` dice). Gli status hanno il loro (`mech.status`, D356).
    - `tipi_danno`: i tre di sistema, le sfere, i domini, gli status che infliggono un danno (D41);
    - `statistiche`: quelle del catalogo (D193: le sole che una formula legge);
    - `stat_combattimento`: le statistiche di combattimento del motore (`MECH.STAT_COMBATTIMENTO`), con il loro codice;
    - `sfere`, `risorse` (il codice come nome), `abilita` (più «Attacco» = `attacco`), `specie` (il bestiario);
    - `voci_guadagno`: le voci del guadagno che una formula legge (D634);
    - `etichette`: le voci di tipo `etichetta`, più le sfere e gli dei, che una meccanica usa anche come etichette."""
    def voce(nome, alias=(), gruppo=None, abbozzo=False, desc=None) -> dict:
        e: dict = {"nome": nome}
        alias = [a for a in alias or () if a and catalogo.norm(a) != catalogo.norm(nome)]
        if alias:
            e["alias"] = alias
        if gruppo:
            e["gruppo"] = gruppo
        if abbozzo:
            e["abbozzo"] = True
        if desc:
            e["desc"] = desc
        return e
    tipi = status.tipi_danno(db)
    origini = {"sistema": "Di sistema", "sfera": "Sfere", "dominio": "Domini divini", "status": "Status"}
    out: dict[str, dict[str, dict]] = {"tipi_danno": {}, "statistiche": {}, "stat_combattimento": {}, "sfere": {},
                                       "risorse": {}, "abilita": {}, "specie": {}, "etichette": {},
                                       "voci_guadagno": {}}
    for r in tipi["ordine"]:
        t = tipi["tipi"][r]
        if not t["archiviata"]:
            # i tre di sistema hanno per nome il loro codice («fisico»): nell'editor si leggono con la maiuscola
            nome = t["nome"][:1].upper() + t["nome"][1:] if t["origine"] == "sistema" else t["nome"]
            out["tipi_danno"][r] = voce(nome, gruppo=origini.get(t["origine"]))
    for s in statistiche.definizioni(db):
        if not s["archiviata"]:
            out["statistiche"][TD.rif_voce(s["id"])] = voce(s["nome"], [s["codice"], *(s.get("alias") or [])],
                                                           desc=s.get("descrizione"))
    etichette_motore = {d["key"]: d["label"] for d in rules.derived_defs() if "key" in d}
    for k in MECH.STAT_COMBATTIMENTO:
        out["stat_combattimento"][k] = voce(etichette_motore.get(k, k), [k], gruppo="Combattimento")
    for s in sfere.definizioni(db):
        if not s.get("archiviata"):
            out["sfere"][TD.rif_voce(s["id"])] = voce(s["key"], [s.get("name") or ""])
            out["etichette"][TD.rif_voce(s["id"])] = voce(s["key"], [s.get("name") or ""], gruppo="Sfere")
    for g in dei.definizioni(db):
        if not g.get("archiviata"):
            out["etichette"][TD.rif_voce(g["id"])] = voce(g["name"], g.get("alias") or (), gruppo="Dei")
    for rif, e in etichette.per_editor(db).items():
        out["etichette"][rif] = {**e, "gruppo": "Etichette"}
    for r in risorse.definizioni(db):
        if not r["archiviata"]:
            out["risorse"][TD.rif_voce(r["id"])] = voce(r["codice"], [r.get("name") or ""])
    for vid, x in voci_guadagno.per_editor(db).items():
        out["voci_guadagno"][TD.rif_voce(vid)] = voce(x["nome"], desc=x.get("desc"))
    out["abilita"][RIF_ATTACCO] = voce("Attacco", gruppo="Motore", desc="L'attacco base, con l'arma")
    for vid, nome, sottotipo, stato in db.execute(select(Voce.id, Voce.nome, Voce.sottotipo, Voce.stato)
                                                  .where(Voce.tipo == "abilita").order_by(Voce.nome_norm)):
        if stato != "archiviata":
            out["abilita"][TD.rif_voce(vid)] = voce(nome, gruppo=NOMI_TIPI.get(sottotipo, sottotipo),
                                                    abbozzo=stato == "abbozzo")
    for c in creature.definizioni(db):
        if not c["archiviata"]:
            out["specie"][TD.rif_voce(c["id"])] = voce(c["nome"], c.get("alias") or (), abbozzo=bool(c.get("abbozzo")))
    return out


def nome_etichetta(tab: Mapping, rif) -> str:
    """Il nome di un'etichetta indicata per riferimento (D368: una voce `etichetta`, un dio o una sfera), senza `#`.
    `tab` = `tabella(db)`. Ciò che non è un riferimento (una meccanica fuori dal catalogo) resta com'è."""
    t = str(rif or "").strip().lstrip("#").strip()
    vid = TD.voce_di(t)
    if vid is None:
        return t
    return (tab.get("etichette_nomi") or {}).get(vid) or (tab.get("dei_nomi") or {}).get(vid) \
        or TD.nome(tab.get("tipi_danno"), t)


def solo_riferimenti(m: Mapping | None) -> list[str]:
    """Ciò che in una meccanica salvata **non** è un riferimento e dovrebbe esserlo: risorse, abilità citate. Lista
    vuota = a posto. Serve ai test e alla verifica dei dati: nel catalogo non resta nessun nome usato come
    riferimento. Dal D368 anche le etichette (`voce:<id>`, citate `#voce:<id>`). Gli status che non sono nel catalogo
    (scelta tecnica 200) sono testo."""
    if not m:
        return []
    resti: list[str] = []

    def risorsa(testo: str, azione: bool) -> str:
        if not (TD.voce_di(testo) is not None or (not azione and testo in MECH.COSTI_SPECIALI)):
            resti.append(f"risorsa «{testo}»")
        return testo

    def citata(testo: str) -> str:
        t = str(testo or "")
        if t.startswith("#"):
            etichetta(t)
        elif not (t == RIF_ATTACCO or TD.voce_di(t) is not None):
            resti.append(f"abilità «{t}»")
        return testo

    def etichetta(testo: str) -> str:
        t = str(testo or "").strip().lstrip("#").strip()
        if t and TD.voce_di(t) is None:
            resti.append(f"etichetta «{t}»")
        return testo

    def stat(testo: str) -> str:
        if not (testo in MECH.STAT_COMBATTIMENTO or testo in TD.SISTEMA or TD.voce_di(testo) is not None):
            resti.append(f"statistica o tipo di danno «{testo}»")
        return testo

    def evocata(testo: str) -> str:
        if TD.voce_di(testo) is None:
            resti.append(f"creatura «{testo}»")
        return testo

    def sfera(testo: str) -> str:
        if TD.voce_di(testo) is None:
            resti.append(f"sfera «{testo}»")
        return testo
    _traduci(dict(m), lambda t: t, lambda t: t, risorsa, etichetta, citata, stat, evocata, sfera)
    return resti


def tipo_mech(tipo_abilita: str) -> str:
    """Il tipo scritto dentro la meccanica (app/mech.KINDS) di un'abilità di quel tipo, quando non è indicato."""
    return _MECH_TIPI[tipo_abilita][0]


def _ap_per_id(m: dict) -> dict:
    """Lo status dell'applicazione scritto `voce:<id>` diventa l'id (D4, D131): la forma del catalogo."""
    for e in _effetti(m):
        ap = (e.get("azione") or {}).get("applicazione")
        if isinstance(ap, dict) and TD.voce_di(ap.get("status_id")) is not None:
            ap["status_id"] = TD.voce_di(ap["status_id"])
    return m


def status_per_riferimento(tab: Mapping, m: dict | None) -> dict | None:
    """**Gli status di una meccanica scritta con i nomi diventano riferimenti** (D1, D4), e nient'altro: ciò che
    l'editor delle meccaniche riceve da un modello della Forgia (app/mech_templates.py scrive i nomi di partenza),
    perché l'editor sceglie gli status per id (D356). `tab` = `status.per_scontro`. Un nome che non è nel catalogo
    resta com'è: l'editor lo mostra come «non è nel catalogo», e il Master lo sceglie o lo crea. Copia."""
    if m is None:
        return None

    def st(testo: str) -> str:
        sid = status.risolvi(tab, testo)
        return TD.rif_voce(sid) if sid is not None else testo
    ident = lambda t, *_: t  # noqa: E731
    return _ap_per_id(_traduci(m, ident, st, ident, ident, ident, ident, ident))


def status_con_nomi(tab: Mapping, m: dict | None) -> dict | None:
    """Il contrario di `status_per_riferimento`: i soli status di una meccanica tornano nomi, per descriverla (il
    riepilogo dell'anteprima della Forgia, che riceve la bozza dell'editor con gli status per id). Copia."""
    if m is None:
        return None

    def st(testo: str) -> str:
        sid = TD.voce_di(testo)
        return status.definizione(tab, sid).get("nome") or testo if sid is not None else testo
    ident = lambda t, *_: t  # noqa: E731
    return _traduci(m, ident, st, ident, ident, ident, ident, ident)


def mech_con_nomi(tab: Mapping, m: dict | None, *, per_id: bool = False) -> dict | None:
    """La meccanica del catalogo con i nomi al posto dei riferimenti, per mostrarla.
    `tab` = `tabella(db)` (con il solo `status.per_scontro` risorse e abilità citate restano riferimenti). Un
    riferimento che non si trova resta com'è. `per_id` (D356 per gli status, D368 per tutto il resto): **ogni** voce
    resta il suo riferimento (`voce:<id>`, l'id nell'applicazione, i codici del motore), come le sceglie l'editor
    delle meccaniche. I nomi li porta il vocabolario dell'editor
    (`GET /api/forge/meta` → `mech.voci`). Senza, tutto diventa nomi: per descrivere (`descrivi`) e per mostrare (le
    etichette e i costi in stack)."""
    if m is None:
        return None
    if per_id:
        return _ap_per_id(copy.deepcopy(m))

    def st(testo: str) -> str:
        sid = TD.voce_di(testo)
        return status.definizione(tab, sid).get("nome") or testo if sid is not None else testo
    codici = tab.get("risorse_codici") or {}
    nomi = tab.get("abilita_nomi") or {}

    def risorsa(testo: str, azione: bool) -> str:
        codice = codici.get(TD.voce_di(testo))
        return (codice.lower() if azione else codice) if codice else testo

    def etichetta(testo: str) -> str:
        return nome_etichetta(tab, testo) if TD.voce_di(testo) is not None else testo

    def citata(testo: str) -> str:
        t = str(testo or "")
        if t.startswith("#"):
            return "#" + etichetta(t[1:])
        if t == RIF_ATTACCO:
            return "Attacco"
        return nomi.get(TD.voce_di(t)) or t

    def stat(testo: str) -> str:
        codice = (tab.get("statistiche_codici") or {}).get(TD.voce_di(testo))
        return codice or TD.nome(tab.get("tipi_danno"), testo)

    def evocata(testo: str) -> str:
        return (tab.get("creature_nomi") or {}).get(TD.voce_di(testo)) or testo
    return _traduci(m, lambda t: TD.nome(tab.get("tipi_danno"), t), st, risorsa, etichetta, citata, stat, evocata,
                    lambda t: TD.nome(tab.get("tipi_danno"), t),
                    lambda t: (tab.get("guadagno_nomi") or {}).get(TD.voce_di(t)) or t)


def descrivi(tab: Mapping, m: dict | None) -> str:
    """Il riepilogo leggibile della meccanica («Infligge 2d6 Ignis a un nemico…»), con i nomi."""
    parsed = MECH.parse(mech_con_nomi(tab, m))[0] if m else None
    return MECH.describe(parsed) if parsed else ""


# ---------------------------------------------------------------- miracoli: tipo di danno e potenza (D16, D27, D41)

_OP_DANNO = MECH.OP_DANNO  # D524: una fonte, app/mech.py


def mech_di_miracolo(m: dict | None, dominio_id: int | None) -> dict | None:
    """La meccanica di un miracolo con il tipo di danno di **ogni effetto che infligge danno e non ne indica uno**: il
    dominio del suo dio, per riferimento (D41), a qualsiasi profondità. **Il tipo scritto resta quello (D200)**: chi
    scrive il miracolo, o la sua variante, lo sceglie fra i tipi ammessi dal dio (`tipi_non_ammessi`), e qui non
    cambia. Un dio senza dominio lascia la meccanica com'è. Non modifica l'originale."""
    if m is None or dominio_id is None:
        return m
    out = copy.deepcopy(m)
    rif = TD.rif_voce(dominio_id)
    for e in _effetti(out):
        if e.get("formula") and (e.get("azione") or {}).get("op") in _OP_DANNO and not e["formula"].get("tipo"):
            e["formula"]["tipo"] = rif
    return out


# ---------------------------------------------------------------- D418: costo e ricarica dalla regola

def _rif_mana(db: Session) -> str | None:
    """Il riferimento del Mana nelle meccaniche salvate (`voce:<id>`), o None se il catalogo non ha la risorsa MP."""
    mid = risorse.codici(db).get("MP")
    return None if mid is None else TD.rif_voce(mid)


def _costo_mana(m: Mapping | None, mana: str | None) -> dict | None:
    """Il costo in Mana al lancio della meccanica (il primo), o None."""
    if not m or mana is None:
        return None
    return next((k for k in m.get("costi") or [] if isinstance(k, dict) and k.get("per", "lancio") == "lancio"
                 and k.get("risorsa") == mana), None)


def _valori_regola(livello: int | None, n_sfere: int) -> tuple[int, int] | None:
    """(costo in Mana, ricarica in turni) delle regole della magia per quel livello (D410), o None senza livello."""
    if not livello:
        return None
    return rules.spell_cost(livello, n_sfere > 1), rules.spell_cd(livello)


def _segue(m: Mapping | None, mana: str | None, regola: tuple[int, int] | None) -> tuple[bool, bool]:
    """(il costo scritto è quello della regola, la ricarica scritta è quella della regola)."""
    if not m or regola is None:
        return False, False
    k = _costo_mana(m, mana)
    cd = m.get("cooldown") or {}
    costo = k is not None and abs(rules.num(k.get("valore")) - regola[0]) < 1e-9
    ricarica = cd.get("unita") == "turni" and int(rules.num(cd.get("valore"))) == regola[1]
    return costo, ricarica


def mech_alle_regole(m: dict | None, mana: str | None, livello: int | None, n_sfere: int, costo: bool,
                     ricarica: bool) -> dict | None:
    """D418: la meccanica di un incantesimo con il costo in Mana e la ricarica **delle regole di oggi** dove seguono la
    regola (i flag); un valore del Master resta suo. Non modifica l'originale."""
    regola = _valori_regola(livello, n_sfere)
    if m is None or regola is None or not (costo or ricarica):
        return m
    out = copy.deepcopy(m)
    k = _costo_mana(out, mana) if costo else None
    if k is not None:
        k["valore"] = float(regola[0])
    if ricarica and (out.get("cooldown") or {}).get("unita") == "turni":
        out["cooldown"]["valore"] = int(regola[1])
    return out


def _costo_mana_scritto(grezza: Mapping, mana: str | None) -> bool:
    """La meccanica come arriva da una richiesta porta un costo in Mana al lancio? (`risorsa` vuota = «MP», come in
    `Mech`; il riferimento `voce:<id>` vale come il codice)."""
    return any(isinstance(k, Mapping) and k.get("per", "lancio") == "lancio" and k.get("risorsa", "MP") in ("MP", mana)
               for k in grezza.get("costi") or [])


def regole_alla_nascita(db: Session, tipo: str, grezza: Any, livello: int | None, n_sfere: int) -> tuple[Any, list[str]]:
    """D427 (applica D418): un incantesimo **nuovo** con un livello di lancio, senza un costo in Mana al lancio o senza
    una ricarica scritti, li prende dalle regole della magia (scritto, oppure dalla regola: app/derivabili.py). Così
    `alle_regole` li riconosce come valori della regola e la lettura li ricalcola quando la regola cambia. Un valore
    scritto, anche 0, resta del Master. Senza meccanica non c'è nulla da completare (una meccanica vuole almeno un
    effetto): la lettura mostra comunque i valori della regola (`regola`). Ritorna (la meccanica
    da salvare, i campi presi dalla regola). D465: è **l'unico meccanismo**, per ogni via di creazione: la chiamano
    `crea` (l'editor, la creazione unica delle voci, la Forgia, le richieste, le passive e le varianti) e `modifica`
    quando il Master riscrive la meccanica (un costo o una ricarica tolti tornano dalla regola), e l'import JSON di un
    incantesimo (app/catalogo_json.py). «Gratis» è uno 0 scritto."""
    regola = _valori_regola(_livello(livello), n_sfere) if tipo == "incantesimo" else None
    if regola is None or not isinstance(grezza, Mapping) or not grezza:
        return grezza, []
    m = dict(grezza)
    mana = _rif_mana(db)
    esito = derivabili.completa(
        {"costo": True if _costo_mana_scritto(m, mana) or mana is None else None, "ricarica": m.get("cooldown")},
        {"costo": lambda: regola[0], "ricarica": lambda: regola[1]})
    if "costo" in esito["dalla_regola"]:
        m["costi"] = [*(m.get("costi") or []), {"risorsa": "MP", "valore": regola[0], "per": "lancio"}]
    if "ricarica" in esito["dalla_regola"]:
        m["cooldown"] = {"valore": regola[1], "unita": "turni"}
    return m, esito["dalla_regola"]


def mech_letta(db: Session, a: Abilita) -> dict | None:
    """La meccanica di un'abilità come si usa oggi: per un incantesimo, costo e ricarica delle regole dove le seguono
    (D418). Per chi legge la riga direttamente (un oggetto che lancia un incantesimo)."""
    if a.sottotipo != "incantesimo":
        return a.mech
    return mech_alle_regole(a.mech, _rif_mana(db), a.livello_lancio, len(a.sfere), bool(a.costo_dalla_regola),
                            bool(a.ricarica_dalla_regola))


def alle_regole(db: Session, a: Abilita, n_sfere: int, prima: tuple[int, int] | None = None,
                era: tuple[bool, bool] = (False, False)) -> None:
    """D418: i flag «dalla regola» di un incantesimo, dopo che il Master ne ha scritto la meccanica (creandolo o
    cambiandola). Un valore segue la regola se è quello delle regole di oggi per il suo livello; oppure se la seguiva
    già ed è il valore che la scheda mostrava prima del cambio (`prima`, con i flag di prima `era`): l'editor rimanda
    la meccanica che ha letto, e cambiare il livello non trasforma il costo della regola in un costo del Master.
    «Il costo o la ricarica che scrivi tu restano i tuoi» (TRIZ T2 delle prove al tavolo del 05/12)."""
    if a.sottotipo != "incantesimo" or not a.mech:
        a.costo_dalla_regola = a.ricarica_dalla_regola = False
        return
    mana = _rif_mana(db)
    ora = _segue(a.mech, mana, _valori_regola(a.livello_lancio, n_sfere))
    gia = _segue(a.mech, mana, prima)
    a.costo_dalla_regola = ora[0] or (era[0] and gia[0])
    a.ricarica_dalla_regola = ora[1] or (era[1] and gia[1])


def tipi_non_ammessi(m: dict | None, dominio_id: int | None, tipi: Mapping | None) -> list[str]:
    """I tipi di danno della meccanica che **non** sono ammessi in un miracolo del dio con quel dominio (D200):
    ammessi sono i tipi di sistema, le sfere, il dominio del dio e tutto il ramo che ne deriva
    (`tipi_danno.ammessi_miracolo`). Si guardano gli effetti che infliggono danno. Lista vuota = a posto."""
    if not m:
        return []
    ammessi = set(TD.ammessi_miracolo(tipi, dominio_id))
    fuori = [e["formula"]["tipo"] for e in _effetti(copy.deepcopy(m))
             if e.get("formula") and (e.get("azione") or {}).get("op") in _OP_DANNO and e["formula"].get("tipo")
             and e["formula"]["tipo"] not in ammessi]
    return list(dict.fromkeys(fuori))


def mech_di_miracolo_da_salvare(m: dict | None, dominio_id: int | None, tipi: Mapping | None = None) -> dict | None:
    """`mech_di_miracolo` per una meccanica che si salva: dopo, ogni danno deve avere il suo tipo (D127), e il tipo
    scritto dev'essere fra quelli ammessi dal dio (D200, `tipi_non_ammessi`; `tipi` = la tabella dei tipi di danno).
    Un dio senza dominio non dà un tipo: allora il tipo è quello scritto nella meccanica, e se manca la meccanica non si
    salva."""
    out = mech_di_miracolo(m, dominio_id)
    if out is not None:
        parsed, _ = MECH.parse(out)
        if parsed is not None and MECH.senza_tipo(parsed):
            raise AbilitaNonValida("Meccanica: il dio di questo miracolo non ha un dominio, quindi non dà un tipo al "
                                   "danno; " + MECH.ERRORE_SENZA_TIPO[0].lower() + MECH.ERRORE_SENZA_TIPO[1:])
        fuori = tipi_non_ammessi(out, dominio_id, tipi) if tipi is not None else []
        if fuori:
            raise AbilitaNonValida(
                f"Meccanica: il tipo di danno «{TD.nome(tipi, fuori[0])}» non è ammesso in un miracolo di questo dio "
                "(D200): si sceglie fra fisico, magico, puro, le sfere, il dominio del dio e i domini che ne derivano.")
    return out


def _dominio_di(db: Session, dio_id: int | None) -> int | None:
    g = dei.per_id(db, dio_id)
    return g.dominio_id if g is not None else None


def potenza(a: Abilita | Mapping, fede: float = 0, mods: Iterable[Mapping] | None = None, *,
            grado: int = 1, master: bool = True) -> dict | None:
    """La potenza di un miracolo per una certa Fede e un certo grado (D16, D67), o di
    ogni abilità che ne ha i numeri (D526): {a, b, c, fede, grado, valore, modificatori?}; None se non sono definiti. `a` è
    l'abilità del catalogo, oppure il dict di `definizioni` (`potenza_a`, `potenza_b`, `potenza_c`). `grado` = quello
    con cui il miracolo viene usato (la somma delle istanze padroneggiate, D62); `c` vuoto vale 1. `mods` = i
    modificatori sulla potenza di questo miracolo (già scelti con `calcolo.per_potenza`): il valore passa dalla
    funzione unica (`rules.potenza_esito`) e, se qualcuno lo tocca, `modificatori` spiega applicati e scartati
    (`master` = chi legge può vedere il nome di uno status nascosto, D53)."""
    pa, pb, pc = (a.get("potenza_a"), a.get("potenza_b"), a.get("potenza_c")) if isinstance(a, Mapping) \
        else (a.potenza_a, a.potenza_b, a.potenza_c)
    if pa is None and pb is None:
        return None
    pc = rules.potenza_c() if pc is None else pc
    esito = rules.potenza_esito(pa, pb, fede, list(mods or []), c=pc, grado=grado)
    sp = calcolo.spiegazione_per(calcolo.spiega(esito), master)
    return {"a": pa or 0.0, "b": pb or 0.0, "c": pc, "fede": fede, "grado": grado, "valore": esito["valore"],
            **({"modificatori": sp} if sp else {})}


# ---------------------------------------------------------------- i rami: chi deriva da chi (D20, D64)

def nome_libero(db: Session, tipo: str, nome: str) -> str:
    """`nome`, con un numero in coda se un'abilità di quel tipo si chiama già così."""
    nome, n = nome[:110], 1
    while catalogo.trova(db, "abilita", nome if n == 1 else f"{nome} ({n})", tipo) is not None:
        n += 1
    return nome if n == 1 else f"{nome} ({n})"


def promessa_di(db: Session, abilita_id: int) -> Pezzo | None:
    """Il pezzo di cui quella skill è la maestria; vuoto se è un'altra abilità."""
    return db.scalar(select(Pezzo).where(Pezzo.maestria_id == abilita_id))


def genitori(db: Session) -> dict[int, list[int]]:
    """{id dell'abilità: i suoi genitori} per tutto il catalogo: prima `deriva_da_id` (il primo genitore), poi gli
    altri (`abilita_genitore`, D99), per id. Chi non deriva da nulla ha un elenco vuoto. È l'unico punto che mette
    insieme le due fonti: ogni funzione che risale gli antenati parte da qui. Letta una volta finché nessuno scrive il
    catalogo (app/memo.py): chi chiama riceve una copia."""
    return {i: list(g) for i, g in memo.di_catalogo(db, "abilita.genitori", lambda: _genitori(db), copia=False).items()}


def _genitori(db: Session) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {vid: ([madre] if madre is not None else [])
                                 for vid, madre in db.execute(select(Abilita.voce_id, Abilita.deriva_da_id))}
    for vid, g in db.execute(select(AbilitaGenitore.abilita_id, AbilitaGenitore.genitore_id)
                             .order_by(AbilitaGenitore.abilita_id, AbilitaGenitore.genitore_id)):
        if vid in out and g not in out[vid]:
            out[vid].append(g)
    return out


def catena(db: Session, abilita_id: int) -> list[int]:
    """L'abilità e le skill da cui deriva, dalla più vicina: [lei, la madre, la nonna…]. **Una specializzazione è
    anche la disciplina da cui deriva (D64)**: si risale con la stessa funzione degli status derivati
    (`status.catena_di`), l'unica che percorre una catena di genitori.
    **Con più genitori (D99)** l'elenco contiene lei e **tutti** i suoi antenati, di ogni linea, per livelli dal più
    vicino, e un antenato comune compare una volta sola. L'ultimo elemento non è «la radice»: una sintesi può averne
    più d'una (`radici`)."""
    return status.catena_di(genitori(db), abilita_id)


def radici(db: Session, abilita_id: int) -> list[int]:
    """Le discipline da cui l'abilità discende e che non derivano da nulla: lei stessa se non è un ramo, una sola
    per un ramo, più d'una per una sintesi di rami di alberi diversi (D99)."""
    tutti = genitori(db)
    return [a for a in status.catena_di(tutti, abilita_id) if not tutti.get(a)]


def discendenti(db: Session, abilita_id: int) -> set[int]:
    """Le abilità che derivano da quella, a qualsiasi distanza e per qualunque genitore (D99), lei esclusa."""
    tutti = genitori(db)
    return {a for a in tutti if a != abilita_id and abilita_id in status.catena_di(tutti, a)}


def con_piu_genitori(db: Session) -> bool:
    """C'è nel catalogo almeno una definizione con più di un genitore (D99)? Chi mostra gli alberi lo chiede prima di
    cercare i discendenti per le linee che non sono il primo genitore."""
    return memo.di_catalogo(db, "abilita.con_piu_genitori",
                            lambda: db.scalar(select(AbilitaGenitore.abilita_id).limit(1)) is not None)


def altri_genitori(db: Session, abilita_id: int) -> list[int]:
    """I genitori in più di una definizione (D99), per id: quelli oltre `deriva_da_id`."""
    return list(db.scalars(select(AbilitaGenitore.genitore_id).where(AbilitaGenitore.abilita_id == abilita_id)
                           .order_by(AbilitaGenitore.genitore_id)))


def imposta_genitori(db: Session, abilita_id: int, genitori_ids: Iterable[int]) -> list[int]:
    """**I genitori in più di una definizione diventano quelli indicati** (D99: la sintesi di due rami ha due
    genitori). Il primo genitore resta `deriva_da_id` e non si indica qui. Regole, tutte verificate:
    - solo una skill che ha già il suo primo genitore ne ha altri, e ogni genitore è una skill del catalogo;
    - mai sé stessa, mai il primo genitore due volte, mai un suo discendente (nessun ciclo, per nessuna linea).
    Aggiungere un genitore non sposta nessuna istanza: l'albero di chi la conosce resta appeso al primo genitore.
    Ritorna gli id salvati. Lo chiama l'editor delle abilità (P8: «Deriva anche da»)."""
    a = _esiste(db, abilita_id)
    if isinstance(genitori_ids, (str, bytes)) or not isinstance(genitori_ids, Iterable):
        raise AbilitaNonValida("Genitori: un elenco di id di skill.")
    voluti = list(dict.fromkeys(genitori_ids))
    if any(isinstance(g, bool) or not isinstance(g, int) for g in voluti):
        raise AbilitaNonValida("Genitori: un elenco di id di skill.")
    if voluti:
        if a.sottotipo != "skill":
            raise AbilitaNonValida("Solo una skill deriva da altre skill.")
        if a.deriva_da_id is None:
            raise AbilitaNonValida("Un genitore in più si aggiunge a un ramo: indica prima la skill da cui deriva.")
        sotto = discendenti(db, a.voce_id)
        for g in voluti:
            madre = db.get(Abilita, g)
            if madre is None or madre.sottotipo != "skill":
                raise AbilitaNonValida("Un ramo deriva da una skill del catalogo.")
            if g == a.voce_id or g in sotto:
                raise AbilitaNonValida("Una skill non può derivare da se stessa, nemmeno passando da altri rami.")
            if g == a.deriva_da_id:
                raise AbilitaNonValida(f"«{madre.voce.nome}» è già la skill da cui deriva: non si indica due volte.")
    attuali = {r.genitore_id: r for r in db.scalars(select(AbilitaGenitore).where(AbilitaGenitore.abilita_id == a.voce_id))}
    for g, riga in attuali.items():
        if g not in voluti:
            db.delete(riga)
    for g in voluti:
        if g not in attuali:
            db.add(AbilitaGenitore(abilita_id=a.voce_id, genitore_id=g))
    db.flush()
    return voluti


def e_un(db: Session, abilita_id: int, richiesta_id: int) -> bool:
    """L'abilità `abilita_id` vale dove è richiesta `richiesta_id`? Sì se è lei o se ne deriva, a qualsiasi distanza
    (D64). Non vale il contrario: la disciplina madre non vale dove è richiesta una sua specializzazione."""
    return richiesta_id in catena(db, abilita_id)


# ---------------------------------------------------------------- categorie delle skill (D60)

def categorie(db: Session) -> list[dict]:
    """Le categorie delle skill, in ordine alfabetico, archiviate comprese: [{id, nome, descrizione, alias,
    archiviata, skill: quante skill del catalogo la usano, primo_grado: come si ottiene il Grado I (D535)}]."""
    righe = list(db.scalars(select(CategoriaSkill).join(Voce, Voce.id == CategoriaSkill.voce_id).order_by(Voce.nome_norm)))
    alias = catalogo.alias_di(db, [c.voce_id for c in righe])
    usi = dict(db.execute(select(Abilita.categoria_id, func.count()).where(Abilita.categoria_id.is_not(None))
                          .group_by(Abilita.categoria_id)).all())
    return [{"id": c.voce_id, "nome": c.voce.nome, "descrizione": c.voce.descrizione or "",
             "alias": alias.get(c.voce_id, []), "archiviata": c.voce.stato == "archiviata",
             "skill": usi.get(c.voce_id, 0), "primo_grado": c.primo_grado or ""} for c in righe]


def _categoria(db: Session, categoria_id) -> CategoriaSkill:
    c = db.get(CategoriaSkill, categoria_id) if isinstance(categoria_id, int) and not isinstance(categoria_id, bool) else None
    if c is None:
        raise AbilitaNonValida("Categoria non trovata.")
    return c


def categoria_per_nome(db: Session, nome) -> CategoriaSkill | None:
    """La categoria con quel nome o alias («Combat» è Combattimento); None se non c'è. Per ciò che arriva dalle API."""
    voce = catalogo.trova(db, "categoria_skill", nome) if str(nome or "").strip() else None
    return db.get(CategoriaSkill, voce.id) if voce else None


def _imposta_alias(db: Session, voce: Voce, alias: Iterable[str]) -> None:
    try:
        catalogo.imposta_alias(db, voce, alias)
    except catalogo.VoceNonValida as e:
        raise AbilitaNonValida(f"Alias: {e}") from None


def crea_categoria(db: Session, nome: str, *, descrizione: str | None = None, alias: Iterable[str] = (),
                   creata_da: int | None = None) -> CategoriaSkill:
    try:
        voce = catalogo.crea(db, "categoria_skill", nome, descrizione=str(descrizione or "").strip() or None,
                             creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as e:
        raise AbilitaNonValida(str(e)) from None
    c = CategoriaSkill(voce_id=voce.id, voce=voce)
    db.add(c)
    db.flush()
    _imposta_alias(db, voce, alias)
    return c


def modifica_categoria(db: Session, categoria_id: int, *, nome=_MANCA, descrizione=_MANCA, alias=_MANCA,
                       primo_grado=_MANCA) -> CategoriaSkill:
    c = _categoria(db, categoria_id)
    if primo_grado is not _MANCA:
        c.primo_grado = str(primo_grado or "").strip() or None
    try:
        if nome is not _MANCA:
            catalogo.rinomina(db, c.voce, nome)
    except catalogo.VoceNonValida as e:
        raise AbilitaNonValida(str(e)) from None
    if descrizione is not _MANCA:
        catalogo.descrivi(db, c.voce, descrizione)
    if alias is not _MANCA:
        _imposta_alias(db, c.voce, alias or ())
    db.flush()
    return c


def archivia_categoria(db: Session, categoria_id: int, archiviata: bool = True) -> CategoriaSkill:
    """Una categoria archiviata non si propone più; le skill che la usano la conservano."""
    c = _categoria(db, categoria_id)
    if archiviata:
        catalogo.archivia(db, c.voce)
    else:
        catalogo.riattiva(db, c.voce, "definita")
    return c


# ---------------------------------------------------------------- lettura delle abilità

def _tutte(db: Session) -> list[Abilita]:
    return list(db.scalars(select(Abilita).join(Voce, Voce.id == Abilita.voce_id)
                           .order_by(Voce.nome_norm, Abilita.voce_id)))


def _radice(per_id: Mapping[int, Abilita], a: Abilita) -> Abilita:
    """La skill da cui parte la catena dei rami di `a` (se non è un ramo: lei stessa)."""
    visti = set()
    while a.deriva_da_id is not None and a.deriva_da_id in per_id and a.voce_id not in visti:
        visti.add(a.voce_id)
        a = per_id[a.deriva_da_id]
    return a


def definizioni(db: Session, *, tab: Mapping | None = None, solo: Iterable[int] | None = None) -> list[dict]:
    """Tutte le abilità del catalogo come dict (con `solo`: soltanto quelle con quegli id), in ordine alfabetico,
    archiviate comprese:
    {id, nome, tipo, descrizione, stato, archiviata, x_ciclo (None = 10), alias[],
     dio_id, dio (nome), dominio_id (il dominio del dio: da lì il tipo di danno del miracolo, D41),
     potenza_a, potenza_b, potenza_c (D67: quanto il grado moltiplica la potenza; None = 1), usa_potenza (la
     meccanica ha un effetto con base `potenza`), deriva_catena (lei e **tutte** le skill da cui deriva, per id,
     ognuna una volta sola: D64, D99), genitori_ids (i suoi genitori diretti: `deriva_da_id` per primo, poi gli altri,
     D99),
     mech (riferimenti; per un miracolo con il tipo di danno del dominio), mech_testo, mech_versione,
     sfere [{id, codice, grado_richiesto}] (incantesimi), tipi_danno [nomi derivati: dalle sfere di un incantesimo,
     dal dominio del dio di un miracolo; D3, D41],
     sfera_id, sfera (codice) per la conoscenza di una sfera; sfera_radice_id = la sfera ereditata dalla radice (D3),
     deriva_da_id, deriva_da (nome), rami (quante skill ne derivano), categoria_id, categoria (nome),
     livello_lancio (incantesimi; None = non stimato), efficacia (None = vale il grado usato),
     vale_usando_id, vale_usando ({id, nome} oppure None: la condizione d'uso di un'abilità passiva, D112),
     rarita_id (quanto vale in un'opera, D697), dona_id, dona ({id, nome}: che cosa dà agli oggetti che si creano, D698),
     maestria_di (il nome della promessa di cui questa skill è la maestria, D696),
     flags (i flag di comportamento di una passiva, D83: chi la possiede è ciò che il flag dice),
     dati (D121: il dato dei comportamenti che lo chiedono, {comportamento: [elemento con `nome`]}),
     senza_dato (D121: i comportamenti che chiedono un dato e non ce l'hanno: non agiscono),
     aggiunte (D120: [{status_id, aggiunge_status_id, valore}]), eccezioni (D122: [{status_id, priorita}])}."""
    tab = tabella(db, tab)
    tutte = _tutte(db)
    per_id = {a.voce_id: a for a in tutte}
    alias, flags = catalogo.alias_di(db, per_id), catalogo.flag_di(db, per_id)
    dati, su_status = DC.di(db), PS.di(db)
    nomi_stat = {s["id"]: s["nome"] for s in statistiche.definizioni(db)} if dati else {}
    codici = {s["id"]: s["key"] for s in sfere.definizioni(db)}
    divinita = {g["id"]: g for g in dei.definizioni(db)}
    maestrie = dict(db.execute(select(Pezzo.maestria_id, Voce.nome).join(Voce, Voce.id == Pezzo.voce_id)
                               .where(Pezzo.maestria_id.is_not(None))).all())
    nomi_cat = {c.voce_id: c.voce.nome for c in db.scalars(select(CategoriaSkill))}
    rami: dict[int, int] = {}
    madri = genitori(db)  # D99: il primo genitore e gli altri
    mana = _rif_mana(db)
    for a in tutte:
        for g in madri.get(a.voce_id, ()):
            rami[g] = rami.get(g, 0) + 1
    out = []
    voluti = None if solo is None else set(solo)
    for a in tutte:
        if voluti is not None and a.voce_id not in voluti:
            continue
        dio = divinita.get(a.dio_id) if a.dio_id is not None else None
        tipi = [TD.rif_voce(r.sfera_id) for r in a.sfere]
        if dio and dio.get("domain_id") is not None:
            tipi.append(TD.rif_voce(dio["domain_id"]))
        mech = mech_di_miracolo(a.mech, dio.get("domain_id")) if dio else a.mech
        if a.sottotipo == "incantesimo":  # D418: costo e ricarica delle regole di oggi, dove le seguono
            mech = mech_alle_regole(mech, mana, a.livello_lancio, len(a.sfere), a.costo_dalla_regola,
                                    a.ricarica_dalla_regola)
        out.append({
            "id": a.voce_id, "nome": a.voce.nome, "tipo": a.sottotipo, "descrizione": a.voce.descrizione or "",
            "stato": a.voce.stato, "archiviata": a.voce.stato == "archiviata", "x_ciclo": a.voce.x_ciclo,
            "alias": alias.get(a.voce_id, []), "flags": [f for f in flags.get(a.voce_id, ()) if f in FLAG],
            "dati": DC.con_nomi(dati.get(a.voce_id, {}), tab.get("tipi_danno"), nomi_stat,
                                {int(k): d.get("nome") for k, d in (tab.get("def") or {}).items()},
                                {i: x.voce.nome for i, x in per_id.items()}),
            "senza_dato": [f for f in flags.get(a.voce_id, ()) if f in DC.RICHIESTI
                           and not dati.get(a.voce_id, {}).get(f)],
            "aggiunte": (su_status.get(a.voce_id) or {}).get("aggiunte", []),
            "eccezioni": (su_status.get(a.voce_id) or {}).get("eccezioni", []),
            "dio_id": a.dio_id, "dio": dio["name"] if dio else None,
            "dominio_id": dio.get("domain_id") if dio else None,
            "potenza_a": a.potenza_a, "potenza_b": a.potenza_b, "potenza_c": a.potenza_c,
            "usa_potenza": MECH.usa_potenza(mech),
            "deriva_catena": status.catena_di(madri, a.voce_id),
            "genitori_ids": list(madri.get(a.voce_id, ())),
            "mech": mech, "mech_testo": descrivi(tab, mech),
            "mech_versione": a.mech_versione,
            "sfere": [{"id": r.sfera_id, "codice": codici.get(r.sfera_id), "grado_richiesto": r.grado_richiesto}
                      for r in a.sfere],
            "tipi_danno": [TD.nome(tab.get("tipi_danno"), t) for t in tipi],
            "sfera_id": a.sfera_id, "sfera": codici.get(a.sfera_id) if a.sfera_id is not None else None,
            "sfera_radice_id": _radice(per_id, a).sfera_id,
            "deriva_da_id": a.deriva_da_id,
            "deriva_da": per_id[a.deriva_da_id].voce.nome if a.deriva_da_id in per_id else None,
            "rami": rami.get(a.voce_id, 0),
            "categoria_id": a.categoria_id, "categoria": nomi_cat.get(a.categoria_id) if a.categoria_id else None,
            "livello_lancio": a.livello_lancio, "efficacia": a.efficacia,
            # D418: il costo in Mana e la ricarica seguono le regole della magia (vero) o sono del Master (falso)
            "costo_dalla_regola": bool(a.costo_dalla_regola), "ricarica_dalla_regola": bool(a.ricarica_dalla_regola),
            # D427: i valori delle regole della magia per il suo livello, da mostrare accanto a quelli scritti
            "regola": _regola_out(a),
            "maestria_di": maestrie.get(a.voce_id),
            "rarita_id": a.rarita_id, "dona_id": a.dona_id,  # D697, D698
            **{k: getattr(a, k) for k in INFLUSSO},  # D723
            "dona": ({"id": a.dona_id, "nome": per_id[a.dona_id].voce.nome} if a.dona_id in per_id else None),
            "vale_usando_id": a.vale_usando_id,
            "vale_usando": ({"id": a.vale_usando_id, "nome": per_id[a.vale_usando_id].voce.nome}
                            if a.vale_usando_id in per_id else None),
            # D405: l'incantesimo di cui è una variante collegata
            "variante_di_id": a.variante_di_id,
            "variante_di": ({"id": a.variante_di_id, "nome": per_id[a.variante_di_id].voce.nome}
                            if a.variante_di_id in per_id else None)})
    return out


def _regola_out(a: Abilita) -> dict | None:
    """D427: {costo, ricarica} delle regole della magia per il livello di lancio di un incantesimo; None altrimenti."""
    regola = _valori_regola(a.livello_lancio, len(a.sfere)) if a.sottotipo == "incantesimo" else None
    return None if regola is None else {"costo": regola[0], "ricarica": regola[1]}


def definizione(db: Session, abilita_id: int) -> dict | None:
    return next((d for d in definizioni(db) if d["id"] == abilita_id), None)


def nomi_presi(db: Session) -> dict[str, list[str]]:
    """I nomi già usati nel catalogo, per tipo e in forma di confronto (nomi e alias, archiviate comprese): la Forgia
    li controlla prima di salvare. {tipo: [nome…]}."""
    from .models import VoceAlias
    out: dict[str, list[str]] = {t: [] for t in TIPI}
    for sottotipo, n in db.execute(select(Voce.sottotipo, Voce.nome_norm).where(Voce.tipo == "abilita")):
        out.setdefault(sottotipo, []).append(n)
    for sottotipo, n in db.execute(select(Voce.sottotipo, VoceAlias.testo_norm).join(Voce, Voce.id == VoceAlias.voce_id)
                                   .where(Voce.tipo == "abilita")):
        out.setdefault(sottotipo, []).append(n)
    return out


def per_id(db: Session, abilita_id) -> Abilita | None:
    """L'abilità con quell'id (archiviata compresa); None se l'id manca o non è di un'abilità."""
    return db.get(Abilita, abilita_id) if isinstance(abilita_id, int) and not isinstance(abilita_id, bool) else None


def per_ids(db: Session, ids: Iterable[int]) -> list[Abilita]:
    """Le abilità con quegli id, in una lettura sola: finché chi chiama le tiene, `per_id` le trova nella sessione."""
    return list(db.scalars(select(Abilita).where(Abilita.voce_id.in_(set(ids)))))


def per_nome(db: Session, tipo: str, nome) -> Abilita | None:
    """L'abilità di quel tipo con quel nome o alias (archiviata compresa); None se non c'è. Per ciò che arriva dalle
    API: nel programma un'abilità si indica con il suo id."""
    voce = catalogo.trova(db, "abilita", nome, tipo) if str(nome or "").strip() else None
    return db.get(Abilita, voce.id) if voce else None


def conoscenza_della_sfera(db: Session, sfera_id: int) -> Abilita | None:
    """La skill che è la conoscenza di quella sfera (D3): si cerca per `sfera_id`, mai per nome."""
    return db.scalar(select(Abilita).where(Abilita.sfera_id == sfera_id))


def rami_di(db: Session, abilita_id: int, *, archiviati: bool = False) -> list[Abilita]:
    """I rami che il catalogo ha per quella skill (le skill con `deriva_da_id` uguale al suo id, D20), in ordine
    alfabetico; senza `archiviati`, solo quelli che si possono ancora proporre."""
    righe = db.scalars(select(Abilita).join(Voce, Voce.id == Abilita.voce_id)
                       .where(Abilita.deriva_da_id == abilita_id).order_by(Voce.nome_norm, Abilita.voce_id))
    return [a for a in righe if archiviati or a.voce.stato != "archiviata"]


# ---------------------------------------------------------------- scrittura delle abilità

def _esiste(db: Session, abilita_id) -> Abilita:
    a = db.get(Abilita, abilita_id) if isinstance(abilita_id, int) and not isinstance(abilita_id, bool) else None
    if a is None:
        raise AbilitaNonValida("Abilità non trovata.")
    return a


def _numero(v, cosa: str) -> float | None:
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 1e9:
        raise AbilitaNonValida(f"{cosa}: un numero, oppure vuoto.")
    return float(v)


def _x(v) -> int | None:
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 99:
        raise AbilitaNonValida("Il grado X va da 1 a 99, oppure vuoto (vale 10).")
    return v


def _id(v, cosa: str) -> int | None:
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int):
        raise AbilitaNonValida(f"{cosa}: si indica con il suo id.")
    return v


def _livello(v) -> int | None:
    """Il livello di lancio: da 1 alla regola `magia_livello_massimo` (D410; 10 nel seme)."""
    if v is None:
        return None
    massimo = rules.spell_max_level()
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= massimo:
        raise AbilitaNonValida(f"Il livello di lancio va da 1 a {massimo}, oppure vuoto (non stimato).")
    return v


def _efficacia(v) -> int | None:
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 999:
        raise AbilitaNonValida("L'efficacia è un numero intero da 1 in su, oppure vuota (vale il grado usato).")
    return v


def _controlla(db: Session, a: Abilita, sfere_ids: list[int] | None) -> None:
    """Le regole di un'abilità, verificate sul suo stato finale (le stesse che il database impone, con un messaggio
    leggibile, più quelle che il database non può esprimere)."""
    tipo = a.sottotipo
    if tipo == "miracolo":
        if a.dio_id is None:
            raise AbilitaNonValida("Un miracolo ha sempre il dio che lo concede.")
        if dei.per_id(db, a.dio_id) is None:
            raise AbilitaNonValida("Il dio indicato non è nel catalogo.")
        if MECH.usa_potenza(a.mech) and (a.potenza_a is None or a.potenza_b is None):
            raise AbilitaNonValida("La meccanica usa la potenza del miracolo: indica i due numeri, quanto fa senza Fede "
                                   "(a) e quanto aggiunge ogni punto di Fede (b). Non hanno un valore predefinito (D16).")
    elif a.dio_id is not None:
        raise AbilitaNonValida("Solo un miracolo ha un dio.")
    if a.potenza_c is not None and a.potenza_c < 0:
        raise AbilitaNonValida("Quanto il grado moltiplica la potenza (c) non può essere negativo: 0 = il grado non conta.")
    citate = MECH.sfere_citate(a.mech)
    if citate:  # D63: la formula dice di quale sfera legge il grado, per id, e la sfera è una di quelle dell'incantesimo
        sue = list(sfere_ids) if sfere_ids is not None else [r.sfera_id for r in a.sfere]
        if not sue:
            raise AbilitaNonValida("La meccanica usa il grado nella sfera: vale solo per un'abilità che ha le sue sfere.")
        for rif in citate:
            if not rif and len(set(sue)) > 1:
                raise AbilitaNonValida("La meccanica usa il grado nella sfera, e l'abilità ha più sfere: indica in "
                                       "ogni formula a quale sfera si riferisce.")
            if rif and TD.voce_di(rif) not in sue:
                raise AbilitaNonValida("La meccanica legge il grado in una sfera che l'abilità non ha.")
    # D526: potenza, sfera, categoria, livello di lancio e «vale usando» valgono per ogni sottotipo
    if tipo != "skill" and a.deriva_da_id is not None:
        raise AbilitaNonValida("Un ramo deriva da una skill, ed è una skill: un'abilità di un altro tipo non ne ha.")
    if a.sfera_id is not None:
        if sfere.per_id(db, a.sfera_id) is None:
            raise AbilitaNonValida("La sfera indicata non è nel catalogo.")
        if a.deriva_da_id is not None:
            raise AbilitaNonValida("Un ramo eredita la sfera dalla skill da cui deriva: non ne indica una sua.")
        altra = conoscenza_della_sfera(db, a.sfera_id)
        if altra is not None and altra.voce_id != a.voce_id:
            raise AbilitaNonValida(f"La conoscenza di quella sfera esiste già: «{altra.voce.nome}». Ce n'è una per sfera.")
    if a.categoria_id is not None and db.get(CategoriaSkill, a.categoria_id) is None:
        raise AbilitaNonValida("La categoria indicata non è nel catalogo.")
    if a.deriva_da_id is not None:
        tutti = genitori(db)
        if a.voce_id is not None:  # i genitori in più che ha già (D99) restano suoi: il primo è quello che si controlla
            tutti[a.voce_id] = [a.deriva_da_id, *(g for g in tutti.get(a.voce_id, []) if g != a.deriva_da_id)]
        for cur in status.catena_di({**tutti, None: []}, a.deriva_da_id) or [a.deriva_da_id]:
            madre = db.get(Abilita, cur)
            if madre is None or madre.sottotipo != "skill":
                raise AbilitaNonValida("Un ramo deriva da una skill del catalogo.")
            if cur == a.voce_id:
                raise AbilitaNonValida("Una skill non può derivare da se stessa, nemmeno passando da altri rami.")
        if a.voce_id is not None and a.deriva_da_id in altri_genitori(db, a.voce_id):
            raise AbilitaNonValida("Quella skill è già fra i suoi genitori in più (D99): toglila da lì prima.")
    for sid in sfere_ids or []:
        if sfere.per_id(db, sid) is None:
            raise AbilitaNonValida("Una delle sfere indicate non è nel catalogo.")
    if a.rarita_id is not None and db.get(Rarita, a.rarita_id) is None:
        raise AbilitaNonValida("Quanto vale in un'opera: scegli una rarità del catalogo.")
    if a.dona_id is not None:  # D698
        if a.sottotipo != "passiva":
            raise AbilitaNonValida("Solo un'abilità passiva dà qualcosa agli oggetti che si creano.")
        dono = db.get(Abilita, a.dona_id)
        if dono is None or dono.voce_id == a.voce_id or dono.sottotipo not in ("passiva", "attiva"):
            raise AbilitaNonValida("Agli oggetti che crea: indica un'altra abilità, passiva o attiva, del catalogo.")
    _controlla_influsso(db, a)
    if a.vale_usando_id is not None:  # D112: la condizione d'uso
        if a.vale_usando_id == a.voce_id:
            raise AbilitaNonValida("«Vale usando»: un'abilità non può indicare sé stessa.")
        usata = db.get(Abilita, a.vale_usando_id)
        if usata is None:
            raise AbilitaNonValida("«Vale usando»: l'abilità indicata non è nel catalogo.")
        if usata.sottotipo == "passiva":
            raise AbilitaNonValida(f"«Vale usando»: «{usata.voce.nome}» è un'abilità passiva e non si usa: la "
                                   "condizione non sarebbe mai vera. Indica un'abilità che si usa.")


def _controlla_influsso(db: Session, a: Abilita) -> None:
    """D723: quando un dono non arriva sempre."""
    if all(getattr(a, k) is None for k in INFLUSSO):
        return
    if a.dona_id is None:
        raise AbilitaNonValida("Possibilità, usi e statistica dicono quando arriva ciò che si dà agli oggetti: scegli prima che cosa.")
    if a.dono_possibilita is not None and not 0 < a.dono_possibilita <= 100:
        raise AbilitaNonValida("La possibilità che arrivi va da sopra 0 a 100.")
    if a.dono_volte is not None and a.dono_volte < 1:
        raise AbilitaNonValida("Quante volte va usata: da 1 in su.")
    if a.dono_volte is not None and a.vale_usando_id is None:
        raise AbilitaNonValida("Quante volte va usata: scegli quale abilità in «Vale usando».")
    if (a.dono_statistica_id is None) != (a.dono_minimo is None):
        raise AbilitaNonValida("Chi lavora deve avere almeno: servono la statistica e quanto.")
    if a.dono_statistica_id is not None and db.get(Statistica, a.dono_statistica_id) is None:
        raise AbilitaNonValida("La statistica di chi lavora non è nel catalogo.")


def _imposta_sfere(a: Abilita, sfere_ids: list[int]) -> None:
    """Le sfere dell'incantesimo diventano quelle indicate. Chi c'era resta com'è (con il suo `grado_richiesto`);
    una sfera nuova nasce con il grado non stimato (D3: nessuna stima, nessun valore predefinito)."""
    voluti = list(dict.fromkeys(sfere_ids))
    for riga in list(a.sfere):
        if riga.sfera_id not in voluti:
            a.sfere.remove(riga)
    presenti = {r.sfera_id for r in a.sfere}
    for sid in voluti:
        if sid not in presenti:
            a.sfere.append(IncantesimoSfera(abilita_id=a.voce_id, sfera_id=sid, grado_richiesto=None))


def _lista_sfere(v) -> list[int]:
    if v is None:
        return []
    if not isinstance(v, (list, tuple)) or any(isinstance(x, bool) or not isinstance(x, int) for x in v):
        raise AbilitaNonValida("Sfere: un elenco di id di sfere.")
    return list(v)


def _flags(tipo: str, flags) -> list[str]:
    """I flag arrivati da un editor, controllati: fra quelli delle abilità, e solo su una passiva (D83)."""
    try:
        voluti = catalogo.flag_scelti(flags or (), FLAG)
    except catalogo.VoceNonValida as e:
        raise AbilitaNonValida(str(e)) from None
    for f in voluti:
        if FLAG_DI_TIPO.get(f, TIPO_CON_FLAG) != tipo:
            if f in FLAG_DI_TIPO:
                raise AbilitaNonValida(f"Il flag «{catalogo.FLAGS[f]}» sta solo su una {NOMI_TIPI[FLAG_DI_TIPO[f]].lower()}.")
            raise AbilitaNonValida("Solo un'abilità passiva porta un flag di comportamento: dice che cosa è chi la "
                                   "possiede.")
    return voluti


def crea(db: Session, tipo: str, nome: str, *, descrizione: str | None = None, mech: Any = None,
         dio_id: int | None = None, potenza_a: float | None = None, potenza_b: float | None = None,
         potenza_c: float | None = None, sfere: list[int] | None = None, sfera_id: int | None = None, deriva_da_id: int | None = None,
         categoria_id: int | None = None, x_ciclo: int | None = None, alias: Iterable[str] = (),
         livello_lancio: int | None = None, efficacia: int | None = None, flags: Iterable[str] | None = None,
         vale_usando_id: int | None = None, creata_da: int | None = None, dati: Mapping | None = None,
         aggiunte: list | None = None, eccezioni: list | None = None, abbozzo: bool = False,
         variante_di_id: int | None = None, rarita_id: int | None = None, dona_id: int | None = None,
         dono_possibilita: float | None = None, dono_volte: int | None = None, dono_statistica_id: int | None = None,
         dono_minimo: float | None = None) -> Abilita:
    """Nuova abilità del catalogo (voce + abilità): l'unico modo in cui una definizione nasce. `mech` è la meccanica
    come arriva da una richiesta (nomi o riferimenti: `mech_da_nomi`); `sfere` = gli id delle sfere di un
    incantesimo. Tutto il resto si indica per id. `flags` = i flag di comportamento di una passiva (D83).
    `vale_usando_id` = la condizione d'uso di una passiva (D112): vale usando quell'abilità o un suo discendente.
    `dati` = il dato dei comportamenti che lo chiedono (D121: {comportamento: [elemento, …]}, obbligatorio);
    `aggiunte` = gli effetti che aggiunge agli status che applica chi la possiede (D120); `eccezioni` = gli status
    che applica e che si uniscono comunque (D122). Tutti e tre solo su una passiva. `abbozzo` (D6): nata da un nome
    scritto al volo (una concessione, la Forgia), resta da completare finché il Master non la cura (`modifica`).
    `variante_di_id` (D405) = l'incantesimo di cui questo è una variante collegata (solo un incantesimo). `rarita_id` (D697) =
    a quale rarità vale in un'opera; `dona_id` (D698) = che cosa una passiva dà agli oggetti di chi la possiede;
    `dono_…` (D723) = quando il dono è un influsso, che non arriva sempre."""
    if tipo not in TIPI:
        raise AbilitaNonValida(f"Tipo di abilità sconosciuto: {tipo}. Valgono: {', '.join(TIPI)}.")
    sfere_ids = _lista_sfere(sfere)
    voluti = _flags(tipo, flags)
    righe_dati, righe_agg, righe_ecc = _passiva_status(db, tipo, voluti, dati, aggiunte, eccezioni)
    # D465 (D427 ovunque): un incantesimo senza costo in Mana o ricarica scritti li prende dalla regola, da qualunque
    # via nasca (l'editor, la creazione unica, la Forgia, le richieste); scritti, anche 0, restano del Master
    mech, _ = regole_alla_nascita(db, tipo, mech, livello_lancio, len(set(sfere_ids)))
    salvata = mech_da_nomi(db, mech, tipo)
    try:
        voce = catalogo.crea(db, "abilita", nome, sottotipo=tipo, descrizione=str(descrizione or "").strip() or None,
                             creata_da=creata_da, stato="abbozzo" if abbozzo else "definita")
    except catalogo.VoceNonValida as e:
        raise AbilitaNonValida(str(e)) from None
    catalogo.imposta_x(db, voce, _x(x_ciclo))
    a = Abilita(voce_id=voce.id, sottotipo=tipo, dio_id=_id(dio_id, "Dio"),
                potenza_a=_numero(potenza_a, "Potenza senza Fede"), potenza_b=_numero(potenza_b, "Potenza per punto di Fede"),
                potenza_c=_numero(potenza_c, "Potenza per grado"), mech=salvata, mech_versione=MECH_VERSIONE, sfera_id=_id(sfera_id, "Sfera"),
                deriva_da_id=_id(deriva_da_id, "Skill da cui deriva"), categoria_id=_id(categoria_id, "Categoria"),
                livello_lancio=_livello(livello_lancio), efficacia=_efficacia(efficacia),
                vale_usando_id=_id(vale_usando_id, "Vale usando"), rarita_id=_id(rarita_id, "Quanto vale in un'opera"),
                dona_id=_id(dona_id, "Agli oggetti che crea"), dono_possibilita=dono_possibilita, dono_volte=dono_volte,
                dono_statistica_id=dono_statistica_id, dono_minimo=dono_minimo, voce=voce)
    if variante_di_id is not None:  # D405
        orig = db.get(Abilita, _id(variante_di_id, "Variante di"))
        if tipo != "incantesimo" or orig is None or orig.sottotipo != "incantesimo":
            raise AbilitaNonValida("Una variante collegata è un incantesimo di un altro incantesimo.")
        a.variante_di_id = orig.voce_id
    _controlla(db, a, sfere_ids)
    if tipo == "miracolo":
        a.mech = mech_di_miracolo_da_salvare(a.mech, _dominio_di(db, a.dio_id), status.tipi_danno(db))
    db.add(a)
    db.flush()
    _imposta_sfere(a, sfere_ids)
    alle_regole(db, a, len(a.sfere))  # D418
    db.flush()
    _imposta_alias(db, voce, alias)
    if voluti:
        catalogo.imposta_flags(db, voce, voluti, FLAG)
    if righe_dati:
        DC.imposta(db, a.voce_id, righe_dati)
    if righe_agg or righe_ecc:
        PS.imposta(db, a.voce_id, aggiunte=righe_agg, eccezioni=righe_ecc)
    return a


def valida_passiva_status(db: Session, tipo: str, flags, dati, aggiunte=None, eccezioni=None) -> None:
    """Il controllo di `crea` sul dato dei comportamenti, gli effetti aggiunti e le eccezioni, senza scrivere nulla: per
    chi tiene un'abilità da creare in una richiesta (app/pg_abilita.py, «crea e concedi»)."""
    _passiva_status(db, tipo, _flags(tipo, flags), dati, aggiunte, eccezioni)


def _passiva_status(db: Session, tipo: str, flags, dati, aggiunte, eccezioni) -> tuple[list, list, list]:
    """Il dato dei comportamenti (D121), gli effetti aggiunti (D120) e le eccezioni (D122), controllati."""
    try:
        return (DC.valida(db, flags, dati), PS.valida_aggiunte(db, tipo, aggiunte),
                PS.valida_eccezioni(db, tipo, eccezioni))
    except (DC.DatoNonValido, PS.PassivaStatusNonValida) as e:
        raise AbilitaNonValida(str(e)) from None


def modifica(db: Session, abilita_id: int, *, nome=_MANCA, descrizione=_MANCA, mech=_MANCA, dio_id=_MANCA,
             potenza_a=_MANCA, potenza_b=_MANCA, potenza_c=_MANCA, sfere=_MANCA, sfera_id=_MANCA, deriva_da_id=_MANCA,
             categoria_id=_MANCA, x_ciclo=_MANCA, alias=_MANCA, livello_lancio=_MANCA,
             efficacia=_MANCA, flags=_MANCA, vale_usando_id=_MANCA, dati=_MANCA, aggiunte=_MANCA,
             eccezioni=_MANCA, rarita_id=_MANCA, dona_id=_MANCA,
             dono_possibilita=_MANCA, dono_volte=_MANCA, dono_statistica_id=_MANCA, dono_minimo=_MANCA) -> Abilita:
    """Cambia la definizione: vale subito per tutti quelli che la conoscono (D1). Cambiano solo i campi indicati; il
    tipo non cambia mai. L'id resta: nessun riferimento si rompe. Cambiando i comportamenti (`flags`) o il loro dato
    (`dati`), il dato si controlla di nuovo (D121): un comportamento che lo chiede non resta senza; un comportamento
    tolto perde il suo dato."""
    a = _esiste(db, abilita_id)
    catalogo.definisci(db, a.voce)  # D6: un abbozzo curato dal Master diventa una voce definita
    # D418: i valori della regola che la scheda mostrava prima del cambio, e se li seguiva
    prima_regola = _valori_regola(a.livello_lancio, len(a.sfere))
    era = (bool(a.costo_dalla_regola), bool(a.ricarica_dalla_regola))
    if flags is not _MANCA or dati is not _MANCA or aggiunte is not _MANCA or eccezioni is not _MANCA:
        nuovi = _flags(a.sottotipo, flags) if flags is not _MANCA else \
            [f for f in catalogo.flag_di(db, [a.voce_id]).get(a.voce_id, ()) if f in FLAG]
        if dati is _MANCA:
            dati = {f: v for f, v in DC.di(db, [a.voce_id]).get(a.voce_id, {}).items() if f in nuovi}
        righe_dati, righe_agg, righe_ecc = _passiva_status(
            db, a.sottotipo, nuovi, dati, None if aggiunte is _MANCA else aggiunte,
            None if eccezioni is _MANCA else eccezioni)
    else:
        righe_dati = None
    if nome is not _MANCA:
        try:
            catalogo.rinomina(db, a.voce, nome)
        except catalogo.VoceNonValida as e:
            raise AbilitaNonValida(str(e)) from None
    if descrizione is not _MANCA:
        catalogo.descrivi(db, a.voce, descrizione)
    if x_ciclo is not _MANCA:
        catalogo.imposta_x(db, a.voce, _x(x_ciclo))
    if mech is not _MANCA:
        a.mech = mech_da_nomi(db, mech, a.sottotipo)
        a.mech_versione = MECH_VERSIONE
    if dio_id is not _MANCA:
        a.dio_id = _id(dio_id, "Dio")
    if potenza_a is not _MANCA:
        a.potenza_a = _numero(potenza_a, "Potenza senza Fede")
    if potenza_b is not _MANCA:
        a.potenza_b = _numero(potenza_b, "Potenza per punto di Fede")
    if potenza_c is not _MANCA:
        a.potenza_c = _numero(potenza_c, "Potenza per grado")
    if livello_lancio is not _MANCA:
        a.livello_lancio = _livello(livello_lancio)
    if efficacia is not _MANCA:
        a.efficacia = _efficacia(efficacia)
    if sfera_id is not _MANCA:
        a.sfera_id = _id(sfera_id, "Sfera")
    if deriva_da_id is not _MANCA and _id(deriva_da_id, "Skill da cui deriva") != a.deriva_da_id:
        # l'albero di chi la conosce è costruito su questa derivazione (passo 7b): se qualcuno la conosce non si sposta
        from . import pg_abilita  # import locale: pg_abilita dipende da questo modulo
        n = pg_abilita.quanti_conoscono(db, a.voce_id)
        if n:
            raise AbilitaNonValida(
                f"«{a.voce.nome}» è già conosciuta da {n} personagg{'io' if n == 1 else 'i'}: la skill da cui deriva non "
                "si cambia più, perché sposterebbe un ramo del loro albero. Crea un ramo nuovo, oppure toglila prima a "
                "chi la conosce.")
        a.deriva_da_id = deriva_da_id
    if categoria_id is not _MANCA:
        a.categoria_id = _id(categoria_id, "Categoria")
    if vale_usando_id is not _MANCA:  # D112: vuoto = nessuna condizione d'uso
        a.vale_usando_id = _id(vale_usando_id, "Vale usando")
    if rarita_id is not _MANCA:
        a.rarita_id = _id(rarita_id, "Quanto vale in un'opera")
    if dona_id is not _MANCA:
        a.dona_id = _id(dona_id, "Agli oggetti che crea")
    for k, v in zip(INFLUSSO, (dono_possibilita, dono_volte, dono_statistica_id, dono_minimo)):  # D723
        if v is not _MANCA:
            setattr(a, k, v)
    if a.dona_id is None:  # senza dono non c'è più niente che possa arrivare
        for k in INFLUSSO:
            setattr(a, k, None)
    elif a.vale_usando_id is None and dono_volte is _MANCA:
        a.dono_volte = None
    sfere_ids = _lista_sfere(sfere) if sfere is not _MANCA else None
    _controlla(db, a, sfere_ids)
    if a.sottotipo == "miracolo" and (mech is not _MANCA or dio_id is not _MANCA):
        a.mech = mech_di_miracolo_da_salvare(a.mech, _dominio_di(db, a.dio_id), status.tipi_danno(db))
    if sfere_ids is not None:
        _imposta_sfere(a, sfere_ids)
    if a.sottotipo == "incantesimo" and mech is not _MANCA:  # D418: il Master ha scritto la meccanica
        completa, presi = regole_alla_nascita(db, a.sottotipo, mech, a.livello_lancio, len(a.sfere))  # D465
        if presi:  # ciò che ha tolto (costo o ricarica) torna dalla regola: «gratis» è uno 0 scritto
            a.mech = mech_da_nomi(db, completa, a.sottotipo)
        alle_regole(db, a, len(a.sfere), prima_regola, era)
    db.flush()
    if alias is not _MANCA:
        _imposta_alias(db, a.voce, alias or ())
    if flags is not _MANCA:
        catalogo.imposta_flags(db, a.voce, _flags(a.sottotipo, flags), FLAG)
    if righe_dati is not None:
        DC.imposta(db, a.voce_id, righe_dati)
        PS.imposta(db, a.voce_id, aggiunte=None if aggiunte is _MANCA else righe_agg,
                   eccezioni=None if eccezioni is _MANCA else righe_ecc)
    return a


def archivia(db: Session, abilita_id: int, archiviata: bool = True) -> Abilita:
    """Un'abilità archiviata non si propone più; chi la conosce la conserva. Si può riportare nel catalogo."""
    a = _esiste(db, abilita_id)
    if archiviata:
        catalogo.archivia(db, a.voce)
    else:
        catalogo.riattiva(db, a.voce, "definita")
    return a


# ---------------------------------------------------------------- dalla Forgia

TIPO_FORGIA = CATALOGO_TIPO  # D524: una fonte, app/forge.py


def da_forgia(db: Session, kind: str, entry: Mapping, *, creata_da: int | None = None) -> Abilita:
    """La definizione di catalogo di una skill, di un incantesimo o di un miracolo appena creati nella Forgia.
    La voce (`forge.build`) indica **per id** le sfere (`spheres[].sfera_id`), il dio (`dio_id`) e la categoria
    (`categoria_id`): qui non si risolve nessun nome. Una voce scritta prima che la Forgia salvasse gli id passa
    prima da `libreria_forgia.riferimenti`."""
    tipo = TIPO_FORGIA[kind]
    extra: dict = {}

    def intero(v, massimo: int) -> int | None:  # un numero della voce della Forgia, se è un intero sensato
        return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v).is_integer() \
            and 1 <= v <= massimo else None
    if tipo == "incantesimo":
        # il livello di lancio e l'efficacia calcolati dal wizard: l'overcast si calcola al lancio (D30) e le formule
        # «× efficacia» leggono l'efficacia della definizione
        extra["livello_lancio"] = intero(entry.get("castLevel"), rules.spell_max_level())
        extra["efficacia"] = intero(entry.get("efficacy"), 999)
        ids = [x.get("sfera_id") if isinstance(x, Mapping) else None for x in entry.get("spheres") or []]
        if any(not isinstance(i, int) or isinstance(i, bool) for i in ids):
            raise AbilitaNonValida("Una sfera dell'incantesimo non è nel catalogo: le sfere si indicano per id.")
        extra["sfere"] = ids
    elif tipo == "miracolo":
        if dei.per_id(db, entry.get("dio_id")) is None:
            raise AbilitaNonValida("Il dio del miracolo non è nel catalogo: il dio si indica per id.")
        extra["dio_id"] = entry["dio_id"]
        extra["efficacia"] = intero(entry.get("level"), 999)
        extra["potenza_a"], extra["potenza_b"] = entry.get("potenza_a"), entry.get("potenza_b")
        extra["potenza_c"] = entry.get("potenza_c")
    else:
        extra["categoria_id"] = entry.get("categoria_id")
    return crea(db, tipo, entry.get("name") or "", descrizione=entry.get("effect"), mech=entry.get("mech"),
                creata_da=creata_da, **extra)


def con_flag(db: Session, flag: str) -> list[Abilita]:
    """Le abilità del catalogo che portano quel flag, dalla più vecchia."""
    ids = catalogo.con_flag(db, "abilita", flag)
    return [a for a in (db.get(Abilita, i) for i in ids) if a is not None]


def assicura_conoscenze(db: Session) -> list[Abilita]:
    """Crea la skill «conoscenza della sfera» per ogni sfera non archiviata che non ne ha una. Prende il nome della
    sfera; se il nome è già di un'altra skill, «Conoscenza di …». Da richiamare quando nasce una sfera."""
    cat = categoria_per_nome(db, CATEGORIA_SFERE)
    nate = []
    for s in sfere.definizioni(db):
        if s["archiviata"] or conoscenza_della_sfera(db, s["id"]) is not None:
            continue
        nome = s["name"] if catalogo.trova(db, "abilita", s["name"], "skill") is None else f"Conoscenza di {s['name']}"
        a = crea(db, "skill", nome, descrizione=f"Conoscenza della sfera {s['name']}: {s['field']}".rstrip(": "),
                 sfera_id=s["id"], categoria_id=cat.voce_id if cat else None,
                 alias=[x for x in ALIAS_CONOSCENZE.get(s["key"], ())
                        if catalogo.trova(db, "abilita", x, "skill") is None])
        nate.append(a)
    return nate
