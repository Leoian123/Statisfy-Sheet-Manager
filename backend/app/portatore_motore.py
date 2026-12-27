"""**Il nucleo del motore**: un portatore (PG, PNG, esemplare di creatura) dentro e fuori dal motore puro
(docs/migrazione/NUCLEO_MOTORE.md; D224, D226, D227).

Il motore (`engine.py`) non tocca il database. Questo modulo è il solo punto che:
- **carica** un portatore in un combattente del motore, con tutto ciò che porta: risorse e massimi, statistiche di
  combattimento, abilità (tutte, oppure solo le passive), status e tratti (con i secondi dall'ultimo scatto), ricariche
  e usi già fatti, scudo già speso dalle passive, posizione;
- **rilegge** le tabelle dentro uno stato già aperto (uno scontro: le tabelle sono la verità, D226);
- **salva** ciò che è cambiato, confrontando con la **foto** di ciò che ha letto, e solo quello, attraverso gli
  scrittori unici che esistono già (`risorse`, `status_istanze`, `ricariche`, `creature`). Non scrive mai una tabella
  da sé e non fa commit.

**Le abilità di un esemplare (D400)** sono quelle della sua specie (istanze vincolate, `famigli`) e le sue: il nucleo
le carica come per un personaggio, e ricariche e storico d'uso stanno sull'esemplare. Le statistiche no (D205).

**Nessun caso per tipo di portatore (D112, D119).** Le differenze volute stanno nel contesto (`Pezzi`), mai nel tipo:
fuori dagli scontri lo stato porta solo le passive (D202) e chi arriva a 0 HP resta vivo (scelta 3620). Ciò che un
portatore non ha (le statistiche di un esemplare, D205; le abilità del catalogo di un esemplare; una plancia per la
posizione) semplicemente non c'è: il nucleo legge ciò che i dati danno.

**Le ricariche si scrivono dagli usi contati** (risposta tecnica 7): ogni uso che il motore ha contato (`contatori`)
passa da `ricariche.usa`, la regola unica; il tempo che lo stato ha fatto passare (la fine turno di uno scontro)
scala la riga di quanto è sceso nello stato. Lo stato finale del motore non si copia: per una ricarica a turni conta
un turno in più (engine `segna_uso`).
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Iterable, Literal

from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from .portatore import e_portatore, Portatore
from . import portatore as PT
from . import engine as E
from . import creature, etichette, oggetti, ricariche, risorse, rules, serialize, status
from . import pg_abilita as PA
from . import status_istanze as SI
from . import uso as USO
from .models import Character, CreaturaIstanza, Npc


@dataclass(frozen=True)
class Pezzi:
    """Che cosa entra nello stato: lo decide il contesto, mai il tipo di portatore.
    - `abilita`: «tutte» (le attive, le passive, gli usi degli oggetti, l'attacco base) oppure «passive» (fuori dagli
      scontri, D202, scelta 3500);
    - `vivo_a_zero`: chi ha 0 HP resta vivo («inerme» fuori da uno scontro è solo avere 0 HP, scelta 3620)."""
    abilita: Literal["passive", "tutte"] = "tutte"
    vivo_a_zero: bool = False


FUORI = Pezzi(abilita="passive", vivo_a_zero=True)  # lo stato di lavoro fuori dagli scontri (status_istanze)


@dataclass
class Caricato:
    """Un portatore salvato dentro uno stato: chi è, con quale id di combattente, e la **foto** di ciò che il nucleo
    ha letto dalle tabelle (per scrivere solo le differenze)."""
    portatore: Portatore
    cid: str
    pezzi: Pezzi = Pezzi()
    foto: dict = field(default_factory=dict)


# ---------------------------------------------------------------- lettura

def tipo_di(p: Portatore) -> str:
    return PT.tipo_di(p)


def chiave_di(p: Portatore) -> dict:
    return SI.chiave_di(p)


def nome_di(p: Portatore) -> str:
    return SI.nome_di(p)


def _ha_scheda(p: Portatore) -> bool:
    """Il portatore ha una scheda con le statistiche: PG e PNG. In uno scontro i numeri di un esemplare sono quelli
    della scala del suo livello (D205, D233)."""
    return isinstance(p, (Character, Npc)) and p.id is not None


def _ha_abilita(p: Portatore) -> bool:
    """Il portatore ha abilità del catalogo, con le loro ricariche e il loro storico d'uso: un PG, un PNG o (D400) un
    esemplare di creatura, che usa quelle della sua specie (le sue istanze vincolate, `famigli`) e le sue."""
    return e_portatore(p)


def _e_pet(db: Session, e: CreaturaIstanza) -> bool:
    """L'esemplare è il pet di un PG (D441: a 0 HP resta inerme, come il suo padrone)."""
    from . import famigli  # import locale: famigli usa il nucleo
    return famigli.padrone_id(db, e) is not None


def morto(p: Portatore, ri: dict | None = None) -> bool:
    """D399: chi è **morto**, non solo inerme: un esemplare non più vivo (un pet no: a 0 HP è inerme, D441, che
    corregge la scelta 4975; muore se il Master lo segna); un PG o
    un PNG con la morte segnata dal Master (`death`) **e ancora a 0 HP**. `death` è l'esito dell'ultima morte, e chi
    muore rinasce subito (al checkpoint o sul posto, `routers/combat.death`): chi è tornato con della vita non è
    morto (prova «Regole» del 05/12, B1; scelta 5360). Una cura rialza chi è inerme, mai chi è morto.
    `ri` = i dati del portatore per le regole, se chi chiama li ha già."""
    if isinstance(p, CreaturaIstanza):
        return not p.viva
    if not getattr(p, "death", None):
        return False
    ri = ri if ri is not None else serialize.bearer_input(p)
    return rules.num(rules.resource_values(ri).get("hp")) <= 0


def _segna_morto(p: Portatore, cb: dict, ri: dict | None = None) -> None:
    if morto(p, ri):
        cb["morto"] = True
    else:
        cb.pop("morto", None)


def livello_di(p: Portatore) -> int:
    return PT.livello_di(p)


def posizione_di(p: Portatore) -> str:
    """La posizione scelta sulla plancia (D227); chi non ha una plancia è in mischia."""
    return str(((getattr(p, "combat", None) or {}).get("position")) or "Mischia")


def scrivi_posizione(p: Portatore, posizione: str) -> bool:
    """La posizione cambiata da un'abilità torna sulla plancia (D227), con una riga nel registro. Chi non ha una
    plancia non la conserva. Ritorna True se è cambiata."""
    if not hasattr(p, "combat") or not posizione:
        return False
    combat = copy.deepcopy(p.combat or {})
    if combat.get("position") == posizione:
        return False
    combat["position"] = posizione
    rules.add_log(combat, f"Posizione: {posizione}.")
    p.combat = combat
    flag_modified(p, "combat")
    return True


def annota(p: Portatore, riga: str) -> None:
    """Una riga nel registro della plancia del portatore (chi non ha una plancia non lo conserva)."""
    if not hasattr(p, "combat"):
        return
    combat = copy.deepcopy(p.combat or {})
    rules.add_log(combat, riga)
    p.combat = combat
    flag_modified(p, "combat")


def creature_da_righe(rows: list[dict], ref="x", k: int = 0, taken: set | None = None, esemplare=None) -> list[dict]:
    """Combattenti dalle righe di creature di un incontro (nome, numero, livello, rarità, taglia; vita e danno dalla
    scala se non sono scritti). `taken` = id già usati (scontro in corso): si salta oltre. `esemplare(specie, nome,
    livello, specie_id)` = chi salva l'esemplare e ne ritorna l'id: in uno scontro ogni creatura è un esemplare salvato
    e il combattente ne porta l'id in `creatura_id`. Senza (un bersaglio «a voce» descritto come una creatura) non si
    salva nulla."""
    out = []
    taken = set(taken or ())
    for row in rows:
        n = max(0, int(rules.num(row.get("count")) or 1))
        hp = rules.num(row.get("hp")) or rules.creature(row.get("level"), row.get("rarity"), row.get("size"))["hp"]
        dmg = rules.num(row.get("dmg")) or rules.creature(row.get("level"), row.get("rarity"), row.get("size"))["dmg"]
        lv = rules.num(row.get("level"))
        for i in range(n):
            k += 1
            while f"n{k}" in taken:
                k += 1
            specie = name = str(row.get("name") or "Creatura").strip()[:60]
            if n > 1:
                name += f" {chr(65 + i) if i < 26 else i + 1}"
            # prova «Regole» del 05/12, B3: l'arma e le statistiche dalle regole della scala (D410), le stesse di chi
            # non ha statistiche (`rules.scala_del_livello`), non numeri scritti qui
            cb = E.combatant(f"n{k}", name, "nemici", hp, arma=rules.arma_della_scala(dmg),
                             stat_vals=rules.scala_del_livello(lv)["stat_vals"],
                             rif=f"creatura:{ref}:{k}", tipo=str(row.get("type") or "creatura"),
                             taglia=str(row.get("size") or "Normale"))
            if row.get("rarity"):
                cb["rarita"] = str(row["rarity"])  # D408: la rarità della riga, per l'EXP della chiusura
            if not rules.num(row.get("dmg")):  # D432: il danno viene dalle regole, e le segue se cambiano
                cb["arma_regola"] = {"livello": lv, "rarita": row.get("rarity"), "taglia": row.get("size")}
            if esemplare is not None:
                cb["creatura_id"] = esemplare(specie, name, int(lv), row.get("creatura_id"))
            out.append(cb)
    return out


def _valori(p: Portatore, ri: dict) -> tuple[dict, dict, dict]:
    """Statistiche di combattimento dalla funzione unica (passo 8). Chi non ha statistiche (`scala`: un PNG scritto a
    mano, un esemplare) ha quelle della scala del suo livello (D233, D238)."""
    stat_vals, calc, tetti = rules.valori_scheda(ri) if _ha_scheda(p) else ({}, {}, {})
    if ri.get("scala"):
        stat_vals = {**stat_vals, **rules.scala_del_livello(livello_di(p))["stat_vals"]}
    return stat_vals, calc, tetti


def _abilita(db: Session, p: Portatore, pezzi: Pezzi) -> list[dict]:
    if not _ha_abilita(p):
        return []
    if pezzi.abilita == "passive":
        return SI.passive_di(db, p)
    return USO.per_motore(db, p) + oggetti.usi_per_motore(db, p)


def _valori_salvati(ri: dict) -> tuple[dict, dict]:
    """Le risorse del portatore come stanno sulle tabelle, per id: ({id: attuale}, {id: massimo})."""
    val, mx = rules.resource_values(ri), rules.resource_maxes(ri)
    att, top = {}, {}
    for r in ri.get("risorse") or []:
        if r.get("senza_riga"):  # non è sulle tabelle (risorse.dell_esemplare): va scritta
            continue
        att[r["id"]] = rules.num(val.get(r["code"]))
        top[r["id"]] = rules.num(mx.get(r["code"]))
    return att, top


def valori_cb(state: dict, cb: dict) -> tuple[dict, dict]:
    """Le risorse di un combattente nello stato, per id: ({id: attuale}, {id: massimo}). Chi non porta l'elenco delle
    risorse (una creatura entrata da una riga dell'incontro) ha solo HP, MP e SP nei campi del motore."""
    att, top = {}, {}
    if cb.get("risorse"):
        for e in cb["risorse"].values():
            box, a, m = E.dove(cb, e)
            att[int(e["id"])] = rules.num(box.get(a))
            top[int(e["id"])] = rules.num(box.get(m))
        return att, top
    codici = state.get("codici_risorse") or {}
    for codice, campo in E.CAMPI_SISTEMA.items():
        if codice in codici and rules.num(cb.get(f"{campo}_max")) > 0:
            att[codici[codice]] = rules.num(cb.get(campo))
            top[codici[codice]] = rules.num(cb.get(f"{campo}_max"))
    return att, top


FLAG_REAZIONE_IMPROVVISATA = "reazione_improvvisata"


def _etichette_su(db: Session, p: Portatore, cb: dict) -> None:
    """Le etichette della sua specie o della sua razza (D477): un bonus «contro i non-morti» le legge da qui."""
    tag = etichette.del_portatore(db, p)
    if tag:
        cb["etichette"] = tag
    else:
        cb.pop("etichette", None)


def _capacita_su(db: Session, p: Portatore, cb: dict) -> None:
    """Le capacità concesse, segnate sul combattente (il motore e lo schermo non leggono il catalogo): D439 improvvisare
    una reazione (flag `reazione_improvvisata`), D437 frazionare il grado di lancio (flag `frazionamento`)."""
    for flag in (FLAG_REAZIONE_IMPROVVISATA, USO.FLAG_FRAZIONAMENTO):
        if _ha_abilita(p) and PA.ha_flag(db, p, flag):
            cb[flag] = True
        else:
            cb.pop(flag, None)


def _ricariche_su(db: Session, p: Portatore, cb: dict) -> None:
    """Le ricariche che scorrono (a turni e lunghe, D73, D226) e gli usi già fatti (D96), per chiave d'uso del motore;
    lo scudo già speso dalle passive (D215, D219)."""
    if not _ha_abilita(p):
        return
    a_turni, lunghe, usi = ricariche.per_motore(db, p)
    cb["cooldown"] = {USO.chiave_uso(a): t for a, t in a_turni.items()}
    cb["ricarica_lunga"] = {USO.chiave_uso(a): s for a, s in lunghe.items()}
    cb["usi_ricarica"] = {USO.chiave_uso(a): n for a, n in usi.items()}
    if not cb["usi_ricarica"]:  # senza usi fatti la chiave non c'è, come negli stati salvati prima del nucleo
        cb.pop("usi_ricarica")
    SI.spese_su(db, p, cb)


def _status_su(db: Session, p: Portatore, cb: dict, tab: dict) -> None:
    """Gli status addosso (le righe) e quelli posseduti come tratto, con i secondi dall'ultimo scatto di un tratto a
    scatti (`tratto_scatto`, D48)."""
    SI.carica_su(db, p, cb, tab)
    scatti = SI._scatti_dei_tratti(db, p)
    for st in cb.get("status") or []:
        if st.get("tratto") is not None and st.get("status_id") in scatti:
            st["scatto_s"] = scatti[st["status_id"]]


def _foto(db: Session, p: Portatore, cb: dict, ri: dict) -> dict:
    att, top = _valori_salvati(ri)
    return {"risorse": att, "massimi": top,
            "cooldown": dict(cb.get("cooldown") or {}), "ricarica_lunga": dict(cb.get("ricarica_lunga") or {}),
            "usi_ricarica": dict(cb.get("usi_ricarica") or {}), "contatori": dict(cb.get("contatori") or {}),
            "spese": copy.deepcopy(cb.get("passive_spese")) if "passive_spese" in cb else None,
            "scatti": {st["status_id"]: int(st.get("scatto_s") or 0) for st in cb.get("status") or []
                       if st.get("tratto") is not None},
            "posizione": posizione_di(p), "vivo": cb.get("vivo", True)}


PREFISSO_CID = {"pg": "p", "npc": "g"}  # l'id nello stato di uno scontro: p<id> per un PG, g<id> per un PNG


def cid_di(p: Portatore) -> str:
    return f"{PREFISSO_CID[tipo_di(p)]}{PT.volto(p).id}"  # D590: la personalità con cui è entrato


def carica(db: Session, p: Portatore, *, cid: str, lato: str = "alleati", pezzi: Pezzi = Pezzi(),
           tab: dict | None = None, volto: Npc | None = None) -> tuple[dict, Caricato]:
    """**Il combattente nella forma del motore, con tutto ciò che il portatore porta adesso**, e il `Caricato` con la
    foto di ciò che si è letto. `tab` = il catalogo degli status (`status.per_scontro`), se chi chiama lo ha già.
    D590: di un PNG combatte il corpo, con il nome della personalità in scena (o di `volto`, se lo si indica)."""
    if isinstance(p, PT.Copia):
        return _carica_copia(db, p, cid, tab if tab is not None else status.per_scontro(db)), Caricato(p, cid, pezzi)
    p, volto = PT.corpo(p), volto or PT.volto(p)
    tab = tab if tab is not None else status.per_scontro(db)
    ri = serialize.bearer_input(p)
    mx, val = rules.resource_maxes(ri), rules.resource_values(ri)
    stat_vals, calc, tetti = _valori(p, ri)
    abilita = _abilita(db, p, pezzi)
    base = rules.weapon_base_mid(rules.rarity_for_level(livello_di(p)))
    arma = [base, base]
    if ri.get("scala"):  # D233, D238: senza statistiche, il danno della scala del livello (le statistiche: `_valori`)
        arma = rules.scala_del_livello(livello_di(p))["arma"]
    arma = oggetti.arma_pronta(abilita) or arma  # D456: con un'arma pronta, il suo danno base
    cb = E.combatant(cid, SI.nome_suo(volto), lato, rules.num(mx.get("hp")), mp=rules.num(mx.get("mp")),
                     sp=rules.num(mx.get("sp")), risorse=risorse.per_scontro(db, ri), stat_vals=stat_vals,
                     arma=arma, abilita=abilita,
                     attacco_base=pezzi.abilita == "tutte" and not oggetti.armato(abilita),
                     rif=f"{tipo_di(p)}:{p.id}", tipo=tipo_di(p), posizione=posizione_di(p),
                     hp_cur=val.get("hp"), mp_cur=val.get("mp"), sp_cur=val.get("sp"))
    if calc:
        cb["calcolo"] = calc
    cb["tetti"] = tetti
    cb["portatore"] = chiave_di(p)
    if volto is not p:
        cb["volto"] = volto.id
    _etichette_su(db, p, cb)
    cb["arma_regola"] = {"scala": bool(ri.get("scala"))}  # D432: l'arma senza oggetti viene dalle regole
    if pezzi.vivo_a_zero:
        cb["vivo"] = True
    _segna_morto(p, cb, ri)
    _status_su(db, p, cb, tab)
    _ricariche_su(db, p, cb)
    _capacita_su(db, p, cb)
    c = Caricato(p, cid, pezzi)
    c.foto = _foto(db, p, cb, ri)
    return cb, c


def _carica_copia(db: Session, p: PT.Copia, cid: str, tab: dict) -> dict:
    """La copia di un oggetto nella forma del motore (D715): porta i suoi status e nient'altro."""
    cb = E.combatant(cid, p.name, "alleati", 1, stat_vals={}, arma=[0, 0], abilita=[], attacco_base=False, rif="", tipo="copia")
    cb.update(portatore=PT.campi(p), status=[], durabilita=p.ist.oggetto.durabilita_max)
    SI.carica_su(db, p, cb, tab)
    return cb


def metti_copia(db: Session, state: dict, p: PT.Copia, occulta: int) -> tuple[str, Caricato | None]:
    """**La copia su cui si usa un'abilità entra nello stato** (D714), fuori dal campo: `state["oggetti"]`. Ci resta
    finché l'azione non è compiuta (una finestra di reazione, un lancio lungo). `occulta` = quanto sarà nascosto ciò che le
    si mette. Ritorna (la sua chiave, il `Caricato`; None se c'era già)."""
    ci_sono = state.setdefault("oggetti", {})
    for k, x in ci_sono.items():
        if x.get("portatore") == PT.campi(p):
            x["occulta"] = occulta
            return k, None
    cid = f"o{p.id}"
    while cid in ci_sono:  # la pila da cui un'altra azione ha già preso una copia
        cid += "'"
    cb, c = carica(db, p, cid=cid, tab=state.get("catalogo_status"))
    cb["occulta"] = occulta
    ci_sono[cid] = cb
    return cid, c


def copie_di(db: Session, state: dict) -> list[Caricato]:
    """Le copie che aspettano la fine di un'azione. Una che non c'è più esce dallo stato."""
    out = []
    for cid, cb in list((state.get("oggetti") or {}).items()):
        p = PT.da_campi(db, cb.get("portatore"))
        if p is None:
            del state["oggetti"][cid]
        else:
            out.append(Caricato(p, cid))
    return out


def _salva_copia(db: Session, state: dict, c: Caricato, tab: dict, utente: int | None, veicolo: str, fonti: dict) -> None:
    """Gli status di una copia tornano sulle tabelle. Di una pila se ne stacca una, che da allora sta per conto suo."""
    p, cb = c.portatore, _cb(state, c.cid)
    if p.ist.quantita > 1 and cb["status"]:
        p.ist = oggetti.stacca(db, p.ist)
        cb["portatore"] = PT.campi(p)
        state.setdefault("staccate", []).append(p.id)  # «Annulla» la rimette nella pila
    SI.sincronizza(db, p, cb["status"], tab, utente, veicolo, fonti=fonti)


def _cb(state: dict, cid: str) -> dict:
    return (state.get("combattenti") or {}).get(cid) or state["oggetti"][cid]


def stato(db: Session, combattenti: list[dict], tab: dict | None = None) -> dict:
    """Uno stato del motore con i combattenti dati, i codici delle risorse e il catalogo degli status (`tab`, se chi
    chiama lo ha già)."""
    st = E.new_state(combattenti, risorse.codici(db), tab if tab is not None else status.per_scontro(db))
    st["ordine"] = [c["id"] for c in combattenti]
    return st


def caricati_di(db: Session, state: dict, pezzi: Pezzi = Pezzi()) -> list[Caricato]:
    """I combattenti di uno stato salvato che sono portatori salvati, come `Caricato` (senza foto: la dà `rileggi`).
    Un'evocazione o un bersaglio «a voce» non è un portatore: il nucleo non lo legge e non lo scrive."""
    out = []
    for cid, cb in (state.get("combattenti") or {}).items():
        p = SI.portatore(db, status.portatore_di(cb))
        if p is not None:
            out.append(Caricato(p, cid, pezzi))
    return out


def arma_della_regola(p: Portatore, cb: dict) -> list | None:
    """**L'arma che le regole danno a questo combattente adesso** (D432, l'autore 05/12: una regola cambiata a metà
    scontro vale subito per tutti, anche per chi è già in campo). La sa chi l'ha avuta dalle regole (`arma_regola`):
    una riga dell'incontro senza danno scritto (la scala della creatura: livello, rarità, taglia), oppure un portatore
    senza un'arma (il danno della rarità del suo livello; della scala, per chi non ha statistiche). None: un'arma
    scritta, che resta."""
    spec = cb.get("arma_regola")
    if not isinstance(spec, dict):
        return None
    if "livello" in spec:
        return rules.arma_della_scala(rules.creature(spec.get("livello"), spec.get("rarita"), spec.get("taglia"))["dmg"])
    if spec.get("scala"):
        return list(rules.scala_del_livello(livello_di(p))["arma"])
    base = rules.weapon_base_mid(rules.rarity_for_level(livello_di(p)))
    return [base, base]


def _arma_su(p: Portatore, cb: dict) -> None:
    """D432: l'arma dalle regole di adesso e l'attacco base che la usa. D456: con un'arma pronta (un oggetto con un
    attacco e un danno base) l'arma del combattente è la sua."""
    arma = oggetti.arma_pronta(cb.get("abilita") or []) or arma_della_regola(p, cb)
    if arma is None or list(arma) == list(cb.get("arma") or []):
        return
    cb["arma"] = list(arma)
    cb["abilita"] = [E.basic_attack(list(arma)) if a.get("base") and a.get("nome") == "Attacco" else a
                     for a in cb.get("abilita") or []]


def volto_cambiato(p: Portatore, cb: dict) -> bool:
    """D590: dall'ultima lettura il Master ha messo in scena un'altra personalità di questo PNG."""
    return isinstance(p, Npc) and not cb.get("uscito") and PT.volto(p).id != (cb.get("volto") or p.id)


def _volto_su(p: Portatore, cb: dict) -> None:
    """Il combattente prende il nome della personalità in scena; quelle di prima restano in `volti`, perché le righe
    già scritte le nominano."""
    if not volto_cambiato(p, cb):
        return
    prima, ora = cb.get("volto") or p.id, PT.volto(p)
    cb["volti"] = list(dict.fromkeys([*(cb.get("volti") or []), prima]))
    cb["nome"], cb["volto"] = ora.name, ora.id


def rileggi(db: Session, state: dict, c: Caricato) -> None:
    """**Le tabelle sono la verità** (D226): dentro uno stato già aperto, il combattente riceve ciò che è cambiato
    fuori (il Master, il tempo, la plancia): abilità, statistiche, massimi, risorse, status, ricariche, scudo speso,
    posizione. Ciò che vive solo nello stato (azioni del turno, storico, ciò che mantiene, usi per scontro) resta.
    Aggiorna la foto."""
    cb = _cb(state, c.cid)
    p = c.portatore
    if isinstance(p, PT.Copia):
        SI.carica_su(db, p, cb, state.get("catalogo_status") or status.per_scontro(db))
        return
    _volto_su(p, cb)
    tab = state.get("catalogo_status") or status.per_scontro(db)
    ri = serialize.bearer_input(p)
    if _ha_abilita(p):
        # D1: se la definizione cambia, cambia subito; un'arma impugnata, una pozione bevuta (D165)
        nuove = _abilita(db, p, c.pezzi)
        if c.pezzi.abilita == "tutte" and not oggetti.armato(nuove):
            basi = [a for a in cb.get("abilita") or [] if a.get("base")]
            if not basi:
                base = rules.weapon_base_mid(rules.rarity_for_level(livello_di(p)))
                basi = [E.basic_attack(list(cb.get("arma") or [base, base]))]
            nuove = basi + nuove
        # D401: un incantesimo improvvisato vive solo nello stato (una finestra di reazione, un effetto che dura)
        nuove += [a for a in cb.get("abilita") or [] if a.get("improvvisato")]
        cb["abilita"] = nuove
    _arma_su(p, cb)
    stat_vals, calc, tetti = _valori(p, ri)
    if stat_vals:  # le statistiche di adesso (quelle della scala per chi non ne ha, D233, D238); l'arma resta
        cb["stat"] = {**(cb.get("stat") or {}), **stat_vals}
        cb.pop("calcolo", None)
        if calc:
            cb["calcolo"] = calc
        cb["tetti"] = tetti
    # risorse: i massimi e la rigenerazione di adesso, il valore delle tabelle (mai oltre il massimo)
    att, top = _valori_salvati(ri)
    nuove_r = risorse.per_scontro(db, ri)
    for rid, e in (cb.get("risorse") or {}).items():
        n = nuove_r.get(rid)
        if n is not None:
            e["regen"] = n["regen"]
            if not e.get("campo"):
                e["max"] = n["max"]
    codici = state.get("codici_risorse") or {}
    campi = {codici[k]: v for k, v in E.CAMPI_SISTEMA.items() if k in codici}
    voci = {int(e["id"]): e for e in (cb.get("risorse") or {}).values()}
    for rid, v in att.items():
        e = voci.get(rid)
        campo = (e or {}).get("campo") or (campi.get(rid) if e is None else None)
        if campo:
            cb[f"{campo}_max"] = top.get(rid, cb.get(f"{campo}_max"))
            cb[campo] = min(rules.num(cb[f"{campo}_max"]), v)
        elif e is not None:
            e["att"] = min(rules.num(e.get("max")), v)
    if c.pezzi.vivo_a_zero:
        cb["vivo"] = True
    elif rules.num(cb.get("hp")) > 0 and not cb.get("vivo", True) and not morto(p, ri):
        cb["vivo"] = True  # rialzato fuori dallo scontro (anche chi è rinato dopo la morte, B1 del 05/12)
    _segna_morto(p, cb, ri)
    cb["posizione"] = posizione_di(p) if hasattr(p, "combat") else cb.get("posizione") or "Mischia"
    _etichette_su(db, p, cb)
    _status_su(db, p, cb, tab)
    _ricariche_su(db, p, cb)
    _capacita_su(db, p, cb)
    c.foto = _foto(db, p, cb, ri)


def foto_tabelle(db: Session, state: dict, c: Caricato, *, ricariche_dallo_stato: bool = False) -> None:
    """La foto di un portatore presa adesso dalle tabelle, senza toccare lo stato: per chi ha uno stato costruito o
    tornato indietro altrove (un test, «Annulla») e vuole riscriverne le differenze. `ricariche_dallo_stato`: ricariche,
    usi contati e scudo speso si prendono dallo stato, così `salva` non li riscrive (li rimette chi ripristina)."""
    if isinstance(c.portatore, PT.Copia):
        return
    _, fresco = carica(db, c.portatore, cid=c.cid, pezzi=c.pezzi, tab=state.get("catalogo_status"))
    c.foto = fresco.foto
    if ricariche_dallo_stato:
        cb = state["combattenti"][c.cid]
        c.foto.update({"cooldown": dict(cb.get("cooldown") or {}), "ricarica_lunga": dict(cb.get("ricarica_lunga") or {}),
                       "usi_ricarica": dict(cb.get("usi_ricarica") or {}), "contatori": dict(cb.get("contatori") or {}),
                       "spese": copy.deepcopy(cb.get("passive_spese")) if "passive_spese" in cb else None})


# ---------------------------------------------------------------- scrittura

def _usi_contati(state: dict, cb: dict, foto: dict) -> dict[str, int]:
    """Gli usi che il motore ha contato dopo la foto, per chiave d'uso."""
    prima = foto.get("contatori") or {}
    out = {}
    for k, n in (cb.get("contatori") or {}).items():
        d = int(rules.num(n)) - int(rules.num(prima.get(k)))
        if d > 0:
            out[k] = d
    return out


def _scrivi_ricariche(db: Session, state: dict, c: Caricato, cb: dict) -> None:
    """Le ricariche dagli usi contati (`ricariche.usa`, una volta per uso) più il tempo che lo stato ha fatto passare
    per quelle che nessun uso ha toccato: una lunga scrive i secondi che restano, una a turni scala di 6 secondi per
    ogni turno che è sceso (D226, risposta tecnica 7)."""
    p, foto = c.portatore, c.foto
    if not _ha_abilita(p):
        return
    usate = _usi_contati(state, cb, foto)
    visti = set()
    for ab in cb.get("abilita") or []:
        ku = E.chiave_uso(ab)
        if ku in visti or ku not in usate or ab.get("abilita_id") is None:
            continue
        visti.add(ku)
        cd = E.ricarica_di(E.mech_of(ab)).model_dump()
        for _ in range(usate[ku]):
            ricariche.usa(db, p, ab["abilita_id"], cd,
                          (cb.get("usi_max") or {}).get(ku) or E.usi_per_ricarica(state, cb, ab))
    lunghe, prima_l = cb.get("ricarica_lunga") or {}, foto.get("ricarica_lunga") or {}
    for ku in set(lunghe) | set(prima_l):
        aid = USO.abilita_di_chiave(ku)
        if aid is None or ku in usate:
            continue
        ora = rules.num(lunghe.get(ku))
        if ora != rules.num(prima_l.get(ku)):
            ricariche.imposta(db, p, aid, ora, lunga=True, usi=int(rules.num((cb.get("usi_ricarica") or {}).get(ku))))
    turni, prima_t = cb.get("cooldown") or {}, foto.get("cooldown") or {}
    for ku, t in prima_t.items():
        aid = USO.abilita_di_chiave(ku)
        scesi = int(rules.num(t)) - int(rules.num(turni.get(ku)))
        if aid is not None and ku not in usate and scesi > 0:
            ricariche.scala(db, p, aid, scesi * rules.turno_secondi())


def _scrivi_risorse(db: Session, state: dict, c: Caricato, cb: dict) -> None:
    """Le risorse che differiscono dalle tabelle (e, per chi conserva il massimo sulla riga, il massimo: D125)."""
    att, top = valori_cb(state, cb)
    cambiati = {rid: v for rid, v in att.items() if c.foto["risorse"].get(rid) != v}
    massimi = {rid: v for rid, v in top.items() if c.foto["massimi"].get(rid) != v}
    if cambiati or massimi:
        risorse.dal_combattente(db, c.portatore, {rid: att[rid] for rid in set(cambiati) | set(massimi)}, top,
                                serialize.bearer_input(c.portatore))


def salva(db: Session, state: dict, caricati: list[Caricato], *, utente: int | None = None,
          veicolo: str = "sistema", scontro_id: int | None = None) -> dict:
    """**Riscrive ciò che lo stato ha cambiato rispetto alla foto**, per ogni portatore caricato, con gli scrittori
    unici: status (tre operazioni), risorse, ricariche dagli usi contati, scudo speso, secondi dei tratti, posizione
    (D227), «inerme» di un esemplare. Poi, sull'intero stato: l'immunità arrivata con l'azione toglie gli status che
    si hanno già (D203), le combinazioni riconosciute diventano richieste (D12), gli status scaduti che lo chiedono
    avvisano il Master (D9). Non fa commit. Aggiorna le foto (un secondo `salva` non riscrive nulla).
    Ritorna {richieste: id delle richieste aperte}."""
    tab = state.get("catalogo_status") or {}
    fonti = {cid: status.portatore_di(cb) for cid, cb in (state.get("combattenti") or {}).items()}
    fonti = {cid: chi for cid, chi in fonti.items() if chi}
    SI.da_controllare(db)  # D124, D126: chi è inerme o è uscito non mantiene più nulla
    copie = [c for c in caricati if isinstance(c.portatore, PT.Copia)]
    caricati = [c for c in caricati if not isinstance(c.portatore, PT.Copia)]
    for c in caricati:
        cb = state["combattenti"][c.cid]
        SI.sincronizza(db, c.portatore, cb.setdefault("status", []), tab, utente, veicolo, fonti=fonti)
        _scrivi_ricariche(db, state, c, cb)
        if c.foto.get("spese") is not None and _ha_abilita(c.portatore):
            spese = {aid: 0.0 for aid in (ab.get("abilita_id") for ab in cb.get("abilita") or []
                                          if ab.get("tipo_abilita") == "passiva") if aid is not None}
            for k, v in (cb.get("passive_spese") or {}).items():
                aid = USO.abilita_di_chiave(k)
                if aid is not None:
                    spese[aid] = rules.num((v or {}).get("scudo"))
            prima = {USO.abilita_di_chiave(k): rules.num((v or {}).get("scudo")) for k, v in c.foto["spese"].items()}
            ricariche.scrivi_spese(db, c.portatore, {a: q for a, q in spese.items() if prima.get(a, 0.0) != q})
        _scrivi_risorse(db, state, c, cb)
        scatti = {st["status_id"]: int(st.get("scatto_s") or 0) for st in cb.get("status") or []
                  if st.get("tratto") is not None}
        cambiati = {k: v for k, v in scatti.items() if (c.foto.get("scatti") or {}).get(k, 0) != v}
        if cambiati:
            SI._scrivi_scatti_dei_tratti(db, c.portatore, cambiati)
        if cb.get("posizione") and cb["posizione"] != c.foto.get("posizione"):
            scrivi_posizione(c.portatore, cb["posizione"])
        if isinstance(c.portatore, CreaturaIstanza) and cb.get("vivo", True) != c.foto.get("vivo") \
                and not (not cb.get("vivo", True) and _e_pet(db, c.portatore)):
            # D441 (l'autore, 05/12, corregge 4975): un pet a 0 HP è inerme come un PG, non morto; una cura lo rialza
            creature.segna(c.portatore, cb.get("vivo", True))
        if getattr(c.portatore, "death", None) and c.foto.get("vivo", True) and not cb.get("vivo", True):
            # B1 del 05/12: chi è rinato e cade di nuovo è inerme, non morto; l'esito della morte di prima finisce qui
            c.portatore.death = None
    for c in caricati:  # D203: dopo che tutti sono sulle tabelle
        if SI.togli_per_immunita(db, c.portatore):
            SI.carica_su(db, c.portatore, state["combattenti"][c.cid], tab)
    for c in copie:  # dopo chi le ha: ciò che i loro status gli consegnano si scrive su di lui adesso
        _salva_copia(db, state, c, tab, utente, veicolo, fonti)
    logorio = state.pop("logorio", None) or {}
    for c in caricati:  # D716: ciò che si è usato, e ciò che indossa chi è stato colpito
        if c.cid in logorio:
            staccate = oggetti.logora(db, c.portatore, [i for i in logorio[c.cid] if i is not None], colpito=None in logorio[c.cid])
            if staccate:
                state["staccate"] = [*(state.get("staccate") or []), *staccate]
    richieste = status.proponi_combinazioni(db, scontro_id, state)
    SI.avvisa_scadenze(db, state)
    if "oggetti" in state:  # resta solo la copia che un'azione non ancora compiuta aspetta
        attese = {w.get("oggetto") for w in state.get("in_attesa") or []}
        state["oggetti"] = {k: v for k, v in state["oggetti"].items() if k in attese}
        if not state["oggetti"]:
            del state["oggetti"]
    for c in caricati:
        cb = state["combattenti"][c.cid]
        c.foto = _foto(db, c.portatore, cb, serialize.bearer_input(c.portatore))
        if isinstance(c.portatore, CreaturaIstanza):
            c.foto["vivo"] = cb.get("vivo", True)
    return {"richieste": [t.id for t in richieste or []]}


# ---------------------------------------------------------------- «Annulla» (D228)

def fotografa_tabelle(db: Session, caricati: list[Caricato]) -> list[dict]:
    """Ciò che lo stato di uno scontro non tiene e che un'azione può cambiare: ricariche e scudo speso, copie e
    cariche degli oggetti, per ogni portatore. «Annulla» lo rimette com'era (D228)."""
    out = []
    for c in caricati:
        if isinstance(c.portatore, PT.Copia):  # le fotografa chi ce l'ha, con la sua borsa
            continue
        out.append({"portatore": chiave_di(c.portatore),
                    "ricariche": ricariche.fotografa(db, c.portatore) if _ha_abilita(c.portatore) else None,
                    "oggetti": oggetti.fotografa(db, c.portatore)})
    return out


def ripristina_tabelle(db: Session, foto: list[dict], staccate: Iterable[int] = ()) -> None:
    """`staccate` = le copie uscite da una pila con l'azione annullata (D714): ci tornano."""
    for f in foto or []:
        p = SI.portatore(db, f.get("portatore") or {})
        if p is None:
            continue
        if f.get("ricariche") is not None and _ha_abilita(p):
            ricariche.ripristina(db, p, f["ricariche"])
        if f.get("oggetti") is not None:
            oggetti.ripristina(db, p, f["oggetti"], staccate=staccate)
