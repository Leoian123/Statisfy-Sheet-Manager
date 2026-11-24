"""Status: tabelle `status` e `status_combinazione` (passo 6a della migrazione a entità, docs/migrazione/SCHEMA.md
§3.6; D4, D12).

È il solo modulo che legge e scrive le due tabelle. Al resto del programma dà:
- le **definizioni** degli status come semplici dict (`definizioni`), con i flag e i campi ereditati da quello da cui
  derivano;
- la **tabella per il motore** (`per_scontro`): il motore di combattimento non tocca il database, lavora su questa
  copia che sta nello stato dello scontro (come `codici_risorse` per le risorse);
- gli status nella forma che l'editor delle meccaniche riceve da sempre (`per_forgia`);
- le regole di combinazione e la richiesta di decisione `combinazione_status` (D12, D13).

Regole:
- **niente status liberi** (D4): uno status nasce solo con `crea`, un atto deliberato del Master. Nessun'altra via
  aggiunge una voce al catalogo, nemmeno un nome scritto in una meccanica;
- nel programma uno status si indica con il suo id. Il **nome** è solo ciò che le meccaniche salvate e le API
  scrivono: diventa un id in un punto solo, `risolvi`. Un nome che non è nel catalogo resta un'etichetta senza
  meccanica, come prima del passo 6, e non diventa mai una voce;
- un derivato è anche il suo genitore: la catena dei `parent_id` si risale con una sola funzione, `catena_di`;
- i comportamenti sono flag della voce (app/catalogo.py); il motore non guarda mai il nome.
"""
from __future__ import annotations

import logging
from typing import Iterable, Mapping

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, decisioni
from .models import _POLARITA_STATUS, Status, StatusCombinazione, Ticket, User, Voce, VoceAlias

log = logging.getLogger("statisfy.status")

POLARITA = _POLARITA_STATUS
TIPO_DECISIONE = "combinazione_status"
CATEGORIA_FORMA = "forma"  # una trasformazione toglie quella di prima: il motore lo riconosce dalla categoria

# I flag che sono «modificatori» di uno status: quelli che l'editor delle meccaniche elenca e che il combattente
# porta sull'istanza (`mod`). L'ordine è quello mostrato da sempre.
MODIFICATORI = (
    "salta_turno", "si_rompe_colpito", "si_rompe_agisce", "immobilizzato", "silenzio", "disarmo", "provocazione",
    "charme", "confuso", "non_bersagliabile", "invulnerabile", "marchio", "vulnerabilita", "resistenza", "anti_cura",
    "danno_bonus", "furto_vita", "riflesso", "scudo", "salvavita", "legame", "azioni_extra", "reazioni_extra",
    "lanci_doppi", "stat_mod", "non_ostile", "rivelato", "tick_danno", "tick_cura")
# Flag di uno status che non sono modificatori: il motore li legge sulla definizione.
FLAG_INTERNI = ("invisibilita", "valore_negativo")
FLAG_STATUS = MODIFICATORI + FLAG_INTERNI
# Gli status che il motore applica da solo (scudo, salvavita, legame, danno riflesso, rivela, modifica di una
# statistica) si trovano dal flag: è lo «status di base» di quel flag, cioè la prima definizione senza genitore che
# lo ha fra i suoi.
FLAG_DI_BASE = ("scudo", "salvavita", "legame", "riflesso", "rivelato", "stat_mod")

# Valori di partenza del catalogo, per i DB di sviluppo e di test ricreati da zero: gli stessi che la revisione 0008
# scrive nei DB esistenti. È l'elenco che fino al passo 5 stava in status_catalog.py (STATUS), copiato com'era: qui è
# un dato di partenza, non un riferimento del programma. `mod` = i flag; `tipo` = il tipo di danno predefinito;
# `negativo` = il flag `valore_negativo`; `diventa` = il nome dello status in cui si trasforma alla soglia.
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
}
# Ciò che il motore riconosceva dal nome e che ora è un dato della definizione (D4): l'Invisibile che non si applica
# a chi è rivelato, e «Forma: …» come categoria.
SEED_AGGIUNTE = {"Invisibile": {"flags": ["invisibilita"]}, "Forma": {"categoria": CATEGORIA_FORMA}}


class StatusNonValido(ValueError):
    pass


# ---------------------------------------------------------------- funzioni pure (usate anche dal motore)

def catena_di(genitori: Mapping, sid) -> list:
    """Lo status e i suoi antenati, dal più vicino: [lui, il genitore, il nonno…]. È l'unica funzione che risale i
    `parent_id` (D4): flag ereditati, «un derivato è anche il suo genitore», regole di combinazione passano tutti da
    qui. `genitori` = {id: id del genitore o None}. Uno status che non c'è non ha catena."""
    out: list = []
    cur = sid
    while cur is not None and cur in genitori and cur not in out:
        out.append(cur)
        cur = genitori[cur]
    return out


def risolvi(tab: Mapping, rif) -> int | None:
    """**L'unico punto in cui il nome di uno status diventa un id** (D4). `rif` è ciò che una meccanica o una API
    scrive: il nome (confrontato come ogni voce del catalogo: senza maiuscole, accenti e spazi doppi) o un alias,
    oppure già un id. `tab` è la tabella di `per_scontro`. None = non è uno status del catalogo."""
    if rif is None or isinstance(rif, bool):
        return None
    if isinstance(rif, int):
        return rif if str(rif) in (tab.get("def") or {}) else None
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


def tabella(defs: Iterable[dict], regole: Iterable[dict] = ()) -> dict:
    """Ciò che il motore sa degli status, in una forma che si salva nello stato dello scontro (solo JSON):
    def{"<id>": definizione con flag ereditati e catena}, nomi{nome o alias in forma di confronto: id},
    base{flag: id dello status di base}, forma (id dello status di base della categoria `forma`), regole[]."""
    defs = list(defs)
    tab: dict = {"def": {}, "nomi": {}, "base": {}, "forma": None, "regole": [dict(r) for r in regole]}
    for d in defs:
        tab["def"][str(d["id"])] = {
            "id": d["id"], "nome": d["nome"], "polarita": d["polarita"], "stack_max": d["stack_max"],
            "soglia": d["soglia"], "diventa_id": d["diventa_id"], "dispellabile": d["dispellabile"],
            "tipo": d["tipo_danno"] or "", "categoria": d["categoria"], "flags": list(d["flags"]),
            "catena": list(d["catena"])}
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


def definizioni(db: Session) -> list[dict]:
    """Tutti gli status del catalogo come dict, nell'ordine del catalogo, archiviati compresi (chi ne ha uno addosso
    lo conserva). Un derivato eredita dal genitore i flag e i campi che lascia vuoti (categoria, durata suggerita,
    stack massimi, soglia, tipo di danno, effetti); polarità e «dissolvibile» sono sempre i suoi.
    `flags` = propri ed ereditati; `flags_propri` = solo i suoi; `catena` = lui e i suoi antenati."""
    tutti = _tutti(db)
    per_id = {s.voce_id: s for s in tutti}
    genitori = {s.voce_id: s.parent_id for s in tutti}
    propri = catalogo.flag_di(db, per_id)
    alias: dict[int, list[str]] = {}
    if per_id:
        for vid, testo in db.execute(select(VoceAlias.voce_id, VoceAlias.testo).where(VoceAlias.voce_id.in_(list(per_id)))
                                     .order_by(VoceAlias.id)):
            alias.setdefault(vid, []).append(testo)
    out = []
    for s in tutti:
        catena = catena_di(genitori, s.voce_id)
        antenati = [per_id[i] for i in catena]

        def ereditato(campo: str):
            return next((getattr(a, campo) for a in antenati if getattr(a, campo) is not None), None)
        con_soglia = next((a for a in antenati if a.soglia is not None), None)
        out.append({
            "id": s.voce_id, "nome": s.voce.nome, "descrizione": s.voce.descrizione, "parent_id": s.parent_id,
            "catena": catena, "categoria": ereditato("categoria"), "polarita": s.polarita,
            "durata_suggerita_s": ereditato("durata_suggerita_s"), "stack_max": ereditato("stack_max"),
            "soglia": con_soglia.soglia if con_soglia else None,
            "diventa_id": con_soglia.diventa_id if con_soglia else None, "mech": ereditato("mech"),
            "dispellabile": bool(s.dispellabile), "tipo_danno": ereditato("tipo_danno"),
            "flags": sorted({f for i in catena for f in propri.get(i, ())}),
            "flags_propri": list(propri.get(s.voce_id, ())), "alias": alias.get(s.voce_id, []),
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


def per_scontro(db: Session) -> dict:
    """La tabella degli status per il motore, letta una volta e messa nello stato dello scontro."""
    return tabella(definizioni(db), regole(db))


def id_di(db: Session, nome) -> int | None:
    """Id dello status con quel nome o alias, per chi non ha già la tabella (API). Passa da `risolvi`."""
    return risolvi(per_scontro(db), nome)


def per_forgia(db: Session) -> dict:
    """Ciò che `GET /api/forge/meta` dice degli status, nella forma di sempre: gli status che si possono scegliere
    (per nome, con polarità, stack, soglia, modificatori, tipo di danno, descrizione) e i modificatori con il loro
    testo."""
    defs = definizioni(db)
    nome = {d["id"]: d["nome"] for d in defs}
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
            e["tipo"] = d["tipo_danno"]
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
         creata_da: int | None = None) -> Status:
    """Nuovo status del catalogo (voce + status): l'unico modo in cui uno status nasce (D4).
    Con `parent_id` è un derivato: eredita i flag e i campi lasciati vuoti; `flags` sono quelli in più. Polarità e
    «dissolvibile» non indicati sono quelli del genitore (senza genitore: la polarità va indicata)."""
    genitore = _esiste(db, parent_id, "Genitore") if parent_id is not None else None
    polarita = polarita or (genitore.polarita if genitore else None)
    if polarita not in POLARITA:
        raise StatusNonValido(f"La polarità di uno status è una fra: {', '.join(POLARITA)}.")
    flags = list(dict.fromkeys(flags))
    for f in flags:
        if f not in FLAG_STATUS:
            raise StatusNonValido(f"«{f}» non è un flag degli status.")
    for campo, v in (("Gli stack massimi", stack_max), ("La soglia", soglia), ("La durata suggerita", durata_suggerita_s)):
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
            raise StatusNonValido(f"{campo}: un numero intero da 1 in su, oppure vuoto.")
    if diventa_id is not None:
        _esiste(db, diventa_id, "Lo status in cui si trasforma")
        if soglia is None:
            raise StatusNonValido("Per trasformarsi in un altro status serve la soglia di stack.")
    categoria = str(categoria or "").strip().lower() or None
    try:
        voce = catalogo.crea(db, "status", nome, descrizione=descrizione, creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as e:
        raise StatusNonValido(str(e)) from None
    s = Status(voce_id=voce.id, parent_id=parent_id, categoria=categoria, polarita=polarita,
               durata_suggerita_s=durata_suggerita_s, stack_max=stack_max, soglia=soglia, diventa_id=diventa_id,
               dispellabile=(genitore.dispellabile if genitore else True) if dispellabile is None else bool(dispellabile),
               tipo_danno=str(tipo_danno or "").strip() or None, voce=voce)
    db.add(s)
    db.flush()
    for f in flags:
        catalogo.imposta_flag(db, voce, f)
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
    cui si trasforma). Nessuno ha una durata suggerita: l'elenco di oggi non ne ha."""
    out = []
    for nome, d in SEED_STATUS.items():
        extra = SEED_AGGIUNTE.get(nome, {})
        flags = list(d.get("mod") or {}) + (["valore_negativo"] if d.get("negativo") else []) + list(extra.get("flags", ()))
        out.append({"nome": nome, "descrizione": d["desc"], "polarita": d["polarita"], "stack_max": d.get("stack_max"),
                    "soglia": d.get("soglia"), "diventa": d.get("diventa"), "flags": flags,
                    "tipo_danno": d.get("tipo"), "categoria": extra.get("categoria"),
                    "dispellabile": d.get("dispellabile", True)})
    return out


def assicura_seed(db: Session) -> None:
    """Gli status di partenza, creati se il catalogo non ne ha (DB di sviluppo o di test appena svuotato)."""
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
    risultato_id: int


class ContenutoCombinazione(BaseModel):
    """Contenuto di una richiesta `combinazione_status`, con soli id. Fino al passo 6b il portatore è un combattente
    di uno scontro: `scontro_id` + l'id che il combattente ha nello stato di quello scontro.
    `presente_id` e `risultato_id` sono la combinazione scelta: già compilati se l'alternativa è una sola, vuoti se
    sono più di una (il decisore accetta «con modifiche» indicando quale). `turni` = durata del risultato (vuoto: la
    durata suggerita dello status, altrimenti un turno; 0 = finché non viene rimosso); `valore` = la sua intensità."""
    model_config = ConfigDict(extra="forbid")
    scontro_id: int
    combattente_id: str = Field(min_length=1, max_length=40)
    in_arrivo_id: int
    alternative: list[Alternativa] = Field(min_length=1, max_length=20)
    presente_id: int | None = None
    risultato_id: int | None = None
    turni: int | None = Field(None, ge=0, le=99)
    valore: float = Field(0, ge=-1e9, le=1e9, allow_inf_nan=False)


def proponi_combinazioni(db: Session, scontro_id: int, stato: dict) -> list[Ticket]:
    """Trasforma in richieste di decisione le combinazioni che il motore ha riconosciuto durante l'ultima azione
    (`stato["combinazioni"]`, che viene svuotato). Una richiesta per applicazione, con tutte le alternative; non
    blocca nulla: lo status è già stato applicato. Una richiesta identica ancora aperta non si ripete."""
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
    fatte = []
    for p in pendenti:
        alt = [{"regola_id": a["regola_id"], "presente_id": a["presente_id"], "risultato_id": a["risultato_id"]}
               for a in p["alternative"]]
        contenuto = {"scontro_id": scontro_id, "combattente_id": p["combattente"], "in_arrivo_id": p["in_arrivo"],
                     "alternative": alt, "presente_id": alt[0]["presente_id"] if len(alt) == 1 else None,
                     "risultato_id": alt[0]["risultato_id"] if len(alt) == 1 else None}
        chiave = lambda c: (c.get("scontro_id"), c.get("combattente_id"), c.get("in_arrivo_id"), c.get("alternative"))  # noqa: E731
        if any(chiave(c) == chiave(contenuto) for c in aperte):
            continue
        chi = ((stato.get("combattenti") or {}).get(p["combattente"]) or {}).get("nome") or p["combattente"]
        righe = [f"{nome(a['presente_id'])} + {nome(p['in_arrivo'])} → {nome(a['risultato_id'])}" for a in alt]
        tk = decisioni.proponi(
            db, TIPO_DECISIONE, contenuto, autore_tipo="sistema", autore_id=master.id,
            titolo=f"Combinazione di status su {chi}: {righe[0]}" + (f" (+{len(righe) - 1})" if len(righe) > 1 else ""),
            testo=f"{chi} ha addosso status che si possono combinare:\n" + "\n".join(f"- {r}" for r in righe)
                  + "\nAccettando, i due status si tolgono e si applica il risultato. Lo scontro intanto prosegue.")
        aperte.append(contenuto)
        fatte.append(tk)
    return fatte
