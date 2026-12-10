"""Risorse dei portatori (passo 4 della migrazione a entità, docs/migrazione/SCHEMA.md §3.2 e §4.2; D9, D15, D28, D29).

È il solo modulo che legge e scrive `risorsa`, `formula`, `formula_termine`, `contesto`, `risorsa_rigenerazione` e
`pg_risorsa`. Al resto del programma dà:
- le **definizioni** delle risorse come semplici dict (`definizioni`), che le formule di `rules.py` leggono senza
  database: massimo e rigenerazioni sono formule-dato, valutate da `rules.formula_value`;
- le risorse che una scheda **possiede** (`possedute`, `per_scheda`), con il valore attuale;
- la scrittura dei valori attuali (`scrivi`) e il passo di rigenerazione (`rigenera`, la reazione al tempo usata da
  app/tempo.py).

Regole:
- nel programma una risorsa si indica con il suo id. Il **codice** (HP, KI…) è solo la chiave con cui le API e le
  meccaniche salvate la indicano: `per_codice`/`codici` sono l'unico punto in cui un codice diventa un id;
- HP, MP e SP (`di_sistema`) esistono su ogni PG; una risorsa del catalogo si possiede avendone la riga, oppure, se ha
  il flag `segue_statistica`, avendo la statistica emergente della sua formula (come oggi il KI);
- **statistica e risorsa vanno insieme (D37)**: per una risorsa che segue una statistica, avere l'una è avere l'altra.
  La regola sta in un punto solo: chi ha la statistica possiede la risorsa (`rules.owned_resources`), e `allinea`
  porta le righe a quello stato ogni volta che le statistiche cambiano (lo chiama app/statistiche.py). `assegna` e
  `togli` di una risorsa così danno e tolgono la statistica, e il resto segue;
- il massimo non si salva mai: è la formula più i bonus degli oggetti, e può essere un numero fisso (formula senza
  termini);
- il valore attuale si salva **esatto**, con i decimali (D38): lo arrotonda solo chi lo mostra. Non scende mai sotto
  zero. Una rigenerazione può essere negativa: la risorsa si disperde (D43);
- `aspetto` (barra o tacche) dice solo come la risorsa si mostra (D43): una «carica» è una risorsa del catalogo con
  il suo nome, mai uno status;
- ogni modifica alle righe di un PG fa avanzare la versione del personaggio (409 se due modifiche si accavallano);
- anche l'esemplare di una creatura è un portatore (passo 6b, D19): i suoi PV in uno scontro stanno qui, con
  `creatura_id` (`leggi_esemplare`, `scrivi_esemplare`). Il suo massimo non viene da una formula: lo dà lo scontro.
"""
from __future__ import annotations

import re

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session, object_session

from . import catalogo, memo, rules
from .models import (_ASPETTI_RISORSA, Character, Contesto, CreaturaIstanza, Formula, FormulaTermine, Npc, PgRisorsa,
                     Risorsa, RisorsaRigenerazione, Statistica, VoceFlag)

CODICE_RE = re.compile(r"[A-Z][A-Z0-9]{0,9}")
COLORE_RE = re.compile(r"#[0-9a-fA-F]{3,8}|var\(--[a-z0-9-]{1,14}\)")
CHIAVE_RE = re.compile(r"[a-z][A-Za-z0-9]{0,39}")
# Parole che nelle meccaniche indicano un costo che non è una risorsa: non possono essere codici di risorsa.
RISERVATI = ("stack", "cariche")
ASPETTI = _ASPETTI_RISORSA  # come si mostra: barra, oppure contatore a tacche (D43)

# Valori di partenza del catalogo (seed provvisori, D26), per i DB di sviluppo e di test ricreati da zero: gli stessi
# che la revisione 0006 scrive nei DB esistenti. I codici qui sono dati di partenza, non riferimenti del programma.
SEED_CONTESTI = [("Combattimento", "turno_scontro", None), ("Fuori combattimento", None, "fuori"), ("Meditazione", None, None)]
# Il contesto del riposo (D56, passo 6c-3): gli stessi valori di partenza che la revisione 0012 scrive nei DB
# esistenti. Nome, durata proposta e ritmo sono seed provvisori: in 8 ore di riposo ogni risorsa torna al massimo
# (un ottavo del massimo ogni ora), come faceva il «Riposo del gruppo» di prima.
SEED_RIPOSO = {"nome": "Riposo", "secondi": 8 * 3600, "molt": 1, "div": 8, "ogni": 3600,
               "descrizione": "Un riposo lungo: è il contesto usato dal «Riposo del gruppo».",
               "fonte": "Valore di partenza (D56)"}
SEED_RISORSE = [
    {"codice": "HP", "nome": "Vita", "di_sistema": True, "colore": "var(--hp)", "max": (100, [("VIT", 15, 1)]),
     "regen": [(1, 60, (0, [("VIT", 1, 10)]), "regen", "Regen HP", "HP/min")]},
    {"codice": "MP", "nome": "Mana", "di_sistema": True, "colore": "var(--mp)", "max": (50, [("INT", 10, 1)]),
     "regen": [(0, None, (0, [("MP max", 15, 100)]), None, None, "")]},
    {"codice": "SP", "nome": "Stamina", "di_sistema": True, "colore": "var(--sp)",
     "max": (50, [("STR", 5, 1), ("DEX", 5, 1)]), "fonte": "Regole (confermata il 19/11/2026)",
     "regen": [(0, None, (0, [("SP max", 25, 100)]), None, None, "")]},
    {"codice": "KI", "nome": "KI", "di_sistema": False, "colore": "var(--ki)", "max": (100, [("KI", 8, 1)]),
     "descrizione": "Risorsa come Vita e Mana: si spende in combattimento e rigenera a fine turno.",
     "segue_statistica": True,
     "regen": [(0, None, (0, [("VIT", 1, 30)]), "kiCombat", "Regen KI in combattimento", "a turno"),
               (1, 60, (0, [("VIT", 1, 15)]), "kiFuori", "Regen KI fuori combattimento", "al minuto"),
               (2, 60, (0, [("VIT", 1, 5)]), "kiMeditazione", "Regen KI in meditazione", "al minuto")]},
]


class RisorsaNonValida(ValueError):
    pass


# ---------------------------------------------------------------- definizioni

def _formula(f: Formula, stat: dict[int, str], ris: dict[int, str]) -> dict:
    return {"id": f.id, "base": f.base, "fonte": f.fonte,
            "termini": [{"stat_id": t.statistica_id, "risorsa_id": t.risorsa_max_id,
                         "ref": ris.get(t.risorsa_max_id, "?") if t.risorsa_max_id is not None else stat.get(t.statistica_id, "?"),
                         "molt": t.moltiplicatore, "div": t.divisore} for t in f.termini]}


def definizioni(db: Session) -> list[dict]:
    """Tutte le risorse del catalogo come dict, nell'ordine del catalogo (prima HP, MP, SP). La forma è descritta in
    rules.py («Risorse: formule come dato»). Lette una volta per sessione finché nessuno scrive (app/memo.py, D3950):
    tutti ricevono lo stesso elenco, da non modificare."""
    return memo.di_catalogo(db, "risorse.definizioni", lambda: _definizioni(db), copia=False)


def _definizioni(db: Session) -> list[dict]:
    tutte = list(db.scalars(select(Risorsa).order_by(Risorsa.voce_id)))
    stat = dict(db.execute(select(Statistica.voce_id, Statistica.codice)).all())
    emergenti = set(db.scalars(select(Statistica.voce_id).where(Statistica.di_sistema.is_(False))))
    ris = {r.voce_id: r.codice for r in tutte}
    flags = catalogo.flag_di(db, [r.voce_id for r in tutte])
    out = []
    for r in tutte:
        segue = [t.statistica_id for t in r.formula_max.termini if t.statistica_id in emergenti] \
            if "segue_statistica" in flags.get(r.voce_id, ()) else []
        out.append({
            "id": r.voce_id, "code": r.codice.lower(), "codice": r.codice, "name": r.voce.nome, "colore": r.colore,
            "di_sistema": bool(r.di_sistema), "note": r.voce.descrizione, "segue": segue, "aspetto": r.aspetto,
            "archiviata": r.voce.stato == "archiviata",
            # D377: il campo della visione che la mostra (il legame di un pet ha il suo)
            "vista": "legame" if "legame_pet" in flags.get(r.voce_id, ()) else "risorse",
            "max": _formula(r.formula_max, stat, ris),
            "regen": [{"id": g.id, "contesto_id": g.contesto_id, "ogni": g.ogni_secondi, "chiave": g.chiave,
                       "etichetta": g.etichetta, "unita": g.unita, "formula": _formula(g.formula, stat, ris)}
                      for g in r.rigenerazioni]})
    return out


def codici(db: Session) -> dict[str, int]:
    """{CODICE: id} di tutte le risorse: la tabella con cui un codice scritto in una meccanica o arrivato dalle API
    diventa un id. È l'unico punto in cui succede (D4 «Transizione»)."""
    return {d["codice"]: d["id"] for d in definizioni(db)}


def per_codice(db: Session, codice: str) -> dict | None:
    """La definizione della risorsa con quel codice (maiuscole e minuscole non contano), o None."""
    codice = str(codice or "").strip().upper()
    return next((d for d in definizioni(db) if d["codice"] == codice), None)


def chiavi_derivate(db: Session) -> dict[str, str]:
    """{chiave: etichetta} dei valori derivati che vengono dalle risorse (massimi e rigenerazioni mostrate)."""
    return rules.resource_derived_labels(definizioni(db))


# ---------------------------------------------------------------- contesti

def contesti(db: Session) -> list[dict]:
    """I contesti non archiviati: [{id, nome, turno_scontro, riposo}]."""
    tutti = [c for c in db.scalars(select(Contesto).order_by(Contesto.voce_id)) if c.voce.stato != "archiviata"]
    flags = catalogo.flag_di(db, [c.voce_id for c in tutti])
    return [{"id": c.voce_id, "nome": c.voce.nome, "turno_scontro": "turno_scontro" in flags.get(c.voce_id, ()),
             "riposo": "riposo" in flags.get(c.voce_id, ())} for c in tutti]


def contesto_turno(db: Session) -> int | None:
    """Id del contesto che il motore passa a fine turno: quello con il flag `turno_scontro` (mai per nome, D15).
    None se nessun contesto ha il flag: allora a fine turno nulla si rigenera."""
    return next((c["id"] for c in contesti(db) if c["turno_scontro"]), None)


def contesto_riposo(db: Session) -> dict | None:
    """Il contesto del «Riposo del gruppo» (D56): quello con il flag `riposo` (mai per nome), come
    {id, nome, secondi}. `secondi` è la durata proposta al Master, il valore del flag. None se nessun contesto ha il
    flag (il Master lo ha archiviato): allora il riposo non si può fare finché non ne indica uno."""
    c = next((c for c in contesti(db) if c["riposo"]), None)
    if c is None:
        return None
    valore = db.get(VoceFlag, (c["id"], "riposo")).valore
    secondi = valore.get("secondi") if isinstance(valore, dict) else None
    if isinstance(secondi, bool) or not isinstance(secondi, int) or secondi <= 0:
        secondi = SEED_RIPOSO["secondi"]
    return {"id": c["id"], "nome": c["nome"], "secondi": secondi}


def crea_contesto(db: Session, nome: str, *, turno_scontro: bool = False, riposo_secondi: int | None = None,
                  descrizione: str | None = None, creata_da: int | None = None) -> Contesto:
    """Nuovo contesto. `turno_scontro` e `riposo_secondi` (la durata proposta per il riposo, D56) ne fanno il contesto
    del turno o quello del riposo: ce n'è uno solo per ciascuno, quindi il flag passa da quello di prima a questo."""
    try:
        voce = catalogo.crea(db, "contesto", nome, descrizione=descrizione, creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as e:
        raise RisorsaNonValida(str(e)) from None
    c = Contesto(voce_id=voce.id, voce=voce)
    db.add(c)
    db.flush()
    for flag, valore in (("turno_scontro", None if turno_scontro else False),
                         ("riposo", {"secondi": int(riposo_secondi)} if riposo_secondi else False)):
        if valore is False:
            continue
        for altro in contesti(db):  # uno solo è il contesto del turno, e uno solo quello del riposo
            if altro[flag]:
                catalogo.togli_flag(db, db.get(Contesto, altro["id"]).voce, flag)
        catalogo.imposta_flag(db, voce, flag, valore)
    return c


# ---------------------------------------------------------------- formule

def _termini(db: Session, termini: list[dict]) -> list[FormulaTermine]:
    out = []
    for t in termini or []:
        sid, rid = t.get("statistica_id"), t.get("risorsa_max_id")
        if (sid is None) == (rid is None):
            raise RisorsaNonValida("Ogni termine di una formula indica una statistica oppure il massimo di una risorsa, "
                                   "non entrambi né nessuno.")
        if sid is not None and db.get(Statistica, sid) is None:
            raise RisorsaNonValida(f"Statistica sconosciuta (id {sid}).")
        if rid is not None and db.get(Risorsa, rid) is None:
            raise RisorsaNonValida(f"Risorsa sconosciuta (id {rid}).")
        molt, div = rules.num(t.get("moltiplicatore", 1)), rules.num(t.get("divisore", 1))
        if div == 0:
            raise RisorsaNonValida("Il divisore di un termine non può essere zero.")
        out.append(FormulaTermine(statistica_id=sid, risorsa_max_id=rid, moltiplicatore=molt, divisore=div))
    return out


def _controlla_cicli(db: Session, risorsa_id: int | None, termini: list[FormulaTermine]) -> None:
    """La formula del massimo di una risorsa non può riferirsi al proprio massimo né chiudere un giro fra risorse
    (MP che dipende da SP che dipende da MP): D28."""
    nomi = {r.voce_id: r.codice for r in db.scalars(select(Risorsa))}
    grafo = {r.voce_id: [t.risorsa_max_id for t in r.formula_max.termini if t.risorsa_max_id is not None]
             for r in db.scalars(select(Risorsa))}
    nuovi = [t.risorsa_max_id for t in termini if t.risorsa_max_id is not None]
    if risorsa_id is None:
        return  # risorsa nuova: nessuno può già dipendere da lei
    if risorsa_id in nuovi:
        raise RisorsaNonValida(f"Il massimo di {nomi[risorsa_id]} non può dipendere da se stesso.")
    grafo[risorsa_id] = nuovi

    def giro(da: int, strada: list[int]) -> list[int] | None:
        for verso in grafo.get(da, ()):
            if verso == risorsa_id:
                return [*strada, verso]
            if verso not in strada:
                trovato = giro(verso, [*strada, verso])
                if trovato:
                    return trovato
        return None
    trovato = giro(risorsa_id, [risorsa_id])
    if trovato:
        raise RisorsaNonValida("Riferimento circolare fra i massimi delle risorse: "
                               + " → ".join(nomi[i] for i in trovato) + ".")


def _nuova_formula(db: Session, base: float, termini: list[FormulaTermine], fonte: str | None = None) -> Formula:
    f = Formula(base=rules.num(base), fonte=(str(fonte).strip()[:80] if fonte else "Regole"), termini=termini)
    db.add(f)
    db.flush()
    return f


def imposta_formula_max(db: Session, risorsa: Risorsa, base: float, termini: list[dict], fonte: str | None = None) -> None:
    """Cambia la formula del massimo. `termini` = [{statistica_id | risorsa_max_id, moltiplicatore, divisore}].
    Rifiuta, con un errore chiaro, un riferimento a se stessa o un giro fra risorse (D28)."""
    nuovi = _termini(db, termini)
    _controlla_cicli(db, risorsa.voce_id, nuovi)
    f = risorsa.formula_max
    f.base = rules.num(base)
    if fonte:
        f.fonte = str(fonte).strip()[:80]
    f.termini = nuovi
    db.flush()


def _chiave_libera(db: Session, chiave: str, *, tranne_regola: int | None = None) -> None:
    usate = {*rules.derived_keys(), *rules.EQUIP_FORMULA_KEYS, *(d["code"] for d in definizioni(db))}
    usate |= {g["chiave"] for d in definizioni(db) for g in d["regen"] if g["chiave"] and g["id"] != tranne_regola}
    if chiave in usate:
        raise RisorsaNonValida(f"La chiave «{chiave}» è già di un altro valore della scheda.")


def crea(db: Session, codice: str, nome: str, *, base: float = 0, termini: list[dict] | None = None,
         di_sistema: bool = False, colore: str = "", descrizione: str | None = None, fonte: str | None = None,
         segue_statistica: bool = False, aspetto: str = "barra", creata_da: int | None = None) -> Risorsa:
    """Nuova risorsa del catalogo: voce, formula del massimo e risorsa con un solo gesto (D9). Il massimo può essere
    un numero fisso: `base` senza `termini` (le cariche di D43). `aspetto` = come si mostra: «barra» o «tacche»."""
    codice = str(codice or "").strip().upper()
    if not CODICE_RE.fullmatch(codice) or codice.lower() in RISERVATI:
        raise RisorsaNonValida("Il codice di una risorsa ha da 1 a 10 lettere maiuscole o cifre (es. KI) "
                               "e non può essere «stack» o «cariche».")
    if per_codice(db, codice) is not None:
        raise RisorsaNonValida(f"Esiste già una risorsa con il codice {codice}.")
    _chiave_libera(db, codice.lower())
    if colore and not COLORE_RE.fullmatch(colore):
        raise RisorsaNonValida("Il colore è un valore esadecimale (#rrggbb) o una variabile del tema (var(--nome)).")
    _aspetto(aspetto)
    nuovi = _termini(db, termini or [])
    try:
        voce = catalogo.crea(db, "risorsa", nome, descrizione=descrizione, creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as e:
        raise RisorsaNonValida(f"{codice}: {e}") from None
    f = _nuova_formula(db, base, nuovi, fonte)
    r = Risorsa(voce_id=voce.id, codice=codice, di_sistema=di_sistema, colore=colore, formula_max_id=f.id,
                aspetto=aspetto, voce=voce, formula_max=f)
    db.add(r)
    db.flush()
    if segue_statistica:
        catalogo.imposta_flag(db, voce, "segue_statistica")
    return r


def _aspetto(aspetto: str) -> str:
    if aspetto not in ASPETTI:
        raise RisorsaNonValida(f"L'aspetto di una risorsa è uno fra: {', '.join(ASPETTI)}.")
    return aspetto


def imposta_aspetto(db: Session, risorsa: Risorsa, aspetto: str) -> None:
    """Come la risorsa si mostra: una barra, o un contatore a tacche (D43). Solo presentazione."""
    risorsa.aspetto = _aspetto(aspetto)
    db.flush()


def imposta_rigenerazione(db: Session, risorsa: Risorsa, contesto_id: int, *, base: float = 0,
                          termini: list[dict] | None = None, ogni_secondi: int | None = None,
                          chiave: str | None = None, etichetta: str | None = None, unita: str = "",
                          fonte: str | None = None) -> RisorsaRigenerazione:
    """Regola di rigenerazione della risorsa in un contesto (una sola per contesto): la crea o la sostituisce.
    La formula può riferirsi al massimo della risorsa stessa («15% del massimo di MP»). È un ritmo: «formula ogni
    `ogni_secondi`», applicato al tempo trascorso (D38). Può essere negativa: la risorsa si disperde (D43)."""
    if db.get(Contesto, contesto_id) is None:
        raise RisorsaNonValida(f"Contesto sconosciuto (id {contesto_id}).")
    if ogni_secondi is None:  # D461: un turno, la regola `turno_secondi`
        ogni_secondi = rules.turno_secondi()
    if not isinstance(ogni_secondi, int) or isinstance(ogni_secondi, bool) or ogni_secondi <= 0:
        raise RisorsaNonValida("«Ogni quanti secondi» è un intero maggiore di zero.")
    g = next((x for x in risorsa.rigenerazioni if x.contesto_id == contesto_id), None)
    if chiave is not None:
        if not CHIAVE_RE.fullmatch(chiave):
            raise RisorsaNonValida("La chiave di una rigenerazione è fatta di lettere e cifre e comincia con una minuscola.")
        _chiave_libera(db, chiave, tranne_regola=g.id if g else None)
    nuovi = _termini(db, termini or [])
    if g is None:
        g = RisorsaRigenerazione(contesto_id=contesto_id, formula=_nuova_formula(db, base, nuovi, fonte))
        risorsa.rigenerazioni.append(g)
    else:
        g.formula.base, g.formula.termini = rules.num(base), nuovi
        if fonte:
            g.formula.fonte = str(fonte).strip()[:80]
    g.ogni_secondi, g.chiave, g.etichetta, g.unita = ogni_secondi, chiave, (etichetta or None), str(unita or "")[:40]
    db.flush()
    return g


def togli_rigenerazione(db: Session, risorsa: Risorsa, contesto_id: int) -> None:
    """Senza una regola per un contesto, in quel contesto la risorsa non si rigenera (D26)."""
    for g in list(risorsa.rigenerazioni):
        if g.contesto_id == contesto_id:
            risorsa.rigenerazioni.remove(g)
            db.delete(g.formula)
    db.flush()


# ---------------------------------------------------------------- editor del catalogo (Mondo → Risorse)

FLAG_CONTESTO = catalogo.FLAG_PER_TIPO["contesto"]  # turno_scontro, riposo
RIPOSO_MAX_SECONDI = 366 * 24 * 3600
_MANCA = object()  # in `modifica`: campo non indicato


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise RisorsaNonValida(str(e)) from None


def _esiste(db: Session, risorsa_id) -> Risorsa:
    r = db.get(Risorsa, risorsa_id) if isinstance(risorsa_id, int) and not isinstance(risorsa_id, bool) else None
    if r is None:
        raise RisorsaNonValida("Risorsa non trovata.")
    return r


def _contesto(db: Session, contesto_id) -> Contesto:
    c = db.get(Contesto, contesto_id) if isinstance(contesto_id, int) and not isinstance(contesto_id, bool) else None
    if c is None:
        raise RisorsaNonValida("Contesto non trovato.")
    return c


trova, trova_contesto = _esiste, _contesto  # per chi deve solo sapere se la voce c'è (le rotte dell'editor)


def per_editor(db: Session) -> list[dict]:
    """Le risorse del catalogo per l'editor, archiviate comprese: le definizioni più gli altri nomi, il testo delle
    formule («100 + VIT×15») e quante schede hanno la riga della risorsa."""
    defs = definizioni(db)
    alias = catalogo.alias_di(db, [d["id"] for d in defs])
    usi: dict[int, int] = {}
    for rid in db.scalars(select(PgRisorsa.risorsa_id)):
        usi[rid] = usi.get(rid, 0) + 1
    segue = {vid for vid, ff in catalogo.flag_di(db, [d["id"] for d in defs]).items() if "segue_statistica" in ff}
    return [{"id": d["id"], "codice": d["codice"], "nome": d["name"], "descrizione": d["note"] or "",
             "colore": d["colore"], "aspetto": d["aspetto"], "di_sistema": d["di_sistema"],
             "archiviata": d["archiviata"], "alias": alias.get(d["id"], []), "segue_statistica": d["id"] in segue,
             "max": {**d["max"], "testo": rules.formula_text_of(d["max"]) or "0"},
             "rigenerazioni": [{"contesto_id": g["contesto_id"], "ogni_secondi": g["ogni"], "mostra": bool(g["chiave"]),
                                "chiave": g["chiave"], "etichetta": g["etichetta"] or "", "unita": g["unita"],
                                "formula": {**g["formula"], "testo": rules.formula_text_of(g["formula"]) or "0"}}
                               for g in d["regen"]],
             "righe": usi.get(d["id"], 0)} for d in defs]


def contesti_tutti(db: Session) -> list[dict]:
    """Tutti i contesti per l'editor, archiviati compresi: [{id, nome, descrizione, alias, turno_scontro, riposo,
    riposo_secondi, archiviata, regole: quante risorse hanno una regola in questo contesto}]."""
    tutti = list(db.scalars(select(Contesto).order_by(Contesto.voce_id)))
    ids = [c.voce_id for c in tutti]
    flags, alias = catalogo.flag_di(db, ids), catalogo.alias_di(db, ids)
    regole: dict[int, int] = {}
    for cid in db.scalars(select(RisorsaRigenerazione.contesto_id)):
        regole[cid] = regole.get(cid, 0) + 1
    out = []
    for c in tutti:
        riposo = "riposo" in flags.get(c.voce_id, ())
        valore = db.get(VoceFlag, (c.voce_id, "riposo")).valore if riposo else None
        secondi = valore.get("secondi") if isinstance(valore, dict) else None
        out.append({"id": c.voce_id, "nome": c.voce.nome, "descrizione": c.voce.descrizione or "",
                    "alias": alias.get(c.voce_id, []), "turno_scontro": "turno_scontro" in flags.get(c.voce_id, ()),
                    "riposo": riposo, "riposo_secondi": (secondi or SEED_RIPOSO["secondi"]) if riposo else None,
                    "archiviata": c.voce.stato == "archiviata", "regole": regole.get(c.voce_id, 0)})
    return out


def _un_solo(db: Session, contesto: Contesto, flag: str, valore) -> None:
    """Mette il flag sul contesto togliendolo a chi lo aveva: il contesto del turno è uno solo, e così quello del
    riposo (D15, D56)."""
    for altro in db.scalars(select(Contesto)):
        if altro.voce_id != contesto.voce_id and catalogo.ha_flag(db, altro.voce_id, flag):
            catalogo.togli_flag(db, altro.voce, flag)
    catalogo.imposta_flag(db, contesto.voce, flag, valore)


def _riposo_secondi(v) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not 0 < v <= RIPOSO_MAX_SECONDI:
        raise RisorsaNonValida("La durata proposta per il riposo è un numero intero di secondi maggiore di zero.")
    return v


def modifica_contesto(db: Session, contesto_id: int, *, nome=_MANCA, descrizione=_MANCA, alias=_MANCA,
                      turno_scontro=_MANCA, riposo_secondi=_MANCA) -> Contesto:
    """Cambia un contesto. `turno_scontro` vero ne fa il contesto del turno di scontro (lo toglie a chi lo era), falso
    glielo toglie: senza, a fine turno nulla si rigenera. `riposo_secondi` = la durata proposta del «Riposo del
    gruppo»: un numero ne fa il contesto del riposo, vuoto glielo toglie (D56)."""
    c = _contesto(db, contesto_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, c.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, c.voce, descrizione)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, c.voce, alias or ())
    if turno_scontro is not _MANCA:
        if turno_scontro:
            _un_solo(db, c, "turno_scontro", None)
        else:
            catalogo.togli_flag(db, c.voce, "turno_scontro")
    if riposo_secondi is not _MANCA:
        if riposo_secondi is None:
            catalogo.togli_flag(db, c.voce, "riposo")
        else:
            _un_solo(db, c, "riposo", {"secondi": _riposo_secondi(riposo_secondi)})
    db.flush()
    return c


def archivia_contesto(db: Session, contesto_id: int, archiviata: bool = True) -> Contesto:
    """Un contesto archiviato non si propone più quando il tempo passa; le sue regole restano scritte. Se era il
    contesto del turno o del riposo, finché è archiviato quel ruolo non lo ha nessuno. Riportandolo nel catalogo
    riprende il ruolo solo se nel frattempo non lo ha preso un altro."""
    c = _contesto(db, contesto_id)
    if not archiviata:
        attivi = contesti(db)
        for flag in FLAG_CONTESTO:
            if catalogo.ha_flag(db, c.voce_id, flag) and any(a[flag] for a in attivi):
                catalogo.togli_flag(db, c.voce, flag)
    catalogo.imposta_stato(db, c.voce, archiviata)
    return c


def modifica(db: Session, risorsa_id: int, *, nome=_MANCA, descrizione=_MANCA, colore=_MANCA, aspetto=_MANCA,
             segue_statistica=_MANCA, alias=_MANCA) -> Risorsa:
    """Cambia una risorsa del catalogo: vale subito per chi la possiede. Il codice non cambia mai: è la chiave con cui
    le meccaniche salvate e i bonus degli oggetti la indicano. La formula del massimo e le rigenerazioni hanno le loro
    operazioni (`imposta_formula_max`, `imposta_rigenerazione`, `togli_rigenerazione`)."""
    r = _esiste(db, risorsa_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, r.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, r.voce, descrizione)
    if colore is not _MANCA:
        colore = str(colore or "").strip()
        if colore and not COLORE_RE.fullmatch(colore):
            raise RisorsaNonValida("Il colore è un valore esadecimale (#rrggbb) o una variabile del tema (var(--nome)).")
        r.colore = colore
    if aspetto is not _MANCA:
        r.aspetto = _aspetto(aspetto)
    if segue_statistica is not _MANCA:
        if segue_statistica and r.di_sistema:
            raise RisorsaNonValida(f"{r.codice} è una risorsa di sistema: la hanno tutti, non segue una statistica.")
        if segue_statistica:
            catalogo.imposta_flag(db, r.voce, "segue_statistica")
        else:
            catalogo.togli_flag(db, r.voce, "segue_statistica")
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, r.voce, alias or ())
    db.flush()
    return r


def archivia(db: Session, risorsa_id: int, archiviata: bool = True) -> Risorsa:
    """Una risorsa archiviata non si propone più (costi delle meccaniche, assegnazioni nuove); chi la possiede la
    conserva, con il suo valore e le sue regole. Le tre di sistema non si archiviano."""
    r = _esiste(db, risorsa_id)
    if r.di_sistema:
        raise RisorsaNonValida(f"{r.codice} è una risorsa di sistema: non si archivia.")
    catalogo.imposta_stato(db, r.voce, archiviata)
    return r


def chiave_nuova(db: Session, risorsa: Risorsa, contesto_id: int) -> str:
    """Una chiave libera per mostrare sulla scheda la rigenerazione della risorsa in quel contesto. Il Master non la
    scrive: serve solo al programma (è anche ciò su cui agisce il bonus di un oggetto)."""
    base = f"regen{risorsa.codice.capitalize()}{contesto_id}"[:36]
    chiave, n = base, 1
    while True:
        try:
            _chiave_libera(db, chiave)
            return chiave
        except RisorsaNonValida:
            n += 1
            chiave = f"{base}x{n}"


def assicura_seed(db: Session) -> None:
    """Contesti e risorse di partenza, creati se mancano (DB di sviluppo o di test appena svuotato). Le statistiche
    che le formule usano si trovano o nascono per codice, come ogni statistica (app/statistiche.py)."""
    from . import statistiche  # import locale: statistiche non dipende da questo modulo
    if not contesti(db):
        for nome, flag, alias in SEED_CONTESTI:
            c = crea_contesto(db, nome, turno_scontro=flag == "turno_scontro")
            if alias:
                catalogo.aggiungi_alias(db, c.voce, alias)
    ctx = [c["id"] for c in contesti(db)]

    def termini(lista, proprio_id=None):
        out = []
        for ref, molt, div in lista:
            if ref.endswith(" max"):
                altra = per_codice(db, ref[:-4])
                out.append({"risorsa_max_id": altra["id"] if altra else proprio_id, "moltiplicatore": molt, "divisore": div})
            else:
                out.append({"statistica_id": statistiche.trova_o_crea(db, ref).voce_id, "moltiplicatore": molt, "divisore": div})
        return out
    for s in SEED_RISORSE:
        if per_codice(db, s["codice"]) is not None:
            continue
        base, lista = s["max"]
        r = crea(db, s["codice"], s["nome"], base=base, termini=termini(lista), di_sistema=s["di_sistema"],
                 colore=s["colore"], descrizione=s.get("descrizione"), fonte=s.get("fonte"),
                 segue_statistica=bool(s.get("segue_statistica")))
        for i, ogni, (b, lista_r), chiave, etichetta, unita in s["regen"]:
            if i < len(ctx):
                imposta_rigenerazione(db, r, ctx[i], base=b, termini=termini(lista_r, r.voce_id),
                                      ogni_secondi=ogni or rules.turno_secondi(), chiave=chiave, etichetta=etichetta,
                                      unita=unita)


def assicura_riposo(db: Session) -> None:
    """Il contesto del riposo con le sue regole di partenza (D56), creato se nessun contesto ha il flag `riposo` (DB
    di sviluppo o di test appena svuotato): ciò che la revisione 0012 scrive nei DB esistenti. Viene per ultimo, dopo
    tutto il resto del catalogo, come nei DB migrati. Ogni risorsa che esiste riceve la regola."""
    if contesto_riposo(db) is not None:
        return
    s = SEED_RIPOSO
    c = crea_contesto(db, s["nome"], riposo_secondi=s["secondi"], descrizione=s["descrizione"])
    for r in db.scalars(select(Risorsa).order_by(Risorsa.voce_id)):
        imposta_rigenerazione(db, r, c.voce_id, termini=[{"risorsa_max_id": r.voce_id, "moltiplicatore": s["molt"],
                                                         "divisore": s["div"]}],
                              ogni_secondi=s["ogni"], fonte=s["fonte"])


def assicura_attivita(db: Session) -> dict:
    """**Le attività «Veglia» e «Viaggio» e i mezzi di viaggio di partenza** (D510), se mancano: ciò che la revisione
    0124 scrive nei DB esistenti, con la stessa funzione (`semina_attivita`). Di partenza le due attività rigenerano
    come «Fuori combattimento»; il Master le cambia."""
    import importlib.util
    from pathlib import Path
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0124_luna_distanze_attivita.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0124", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    db.flush()
    fatte = modulo.semina_attivita(db.connection())
    memo.dimentica(db)
    db.expire_all()
    return fatte


# ---------------------------------------------------------------- portatori

def _sessione(p) -> Session:
    db = object_session(p)
    if db is None:
        raise RuntimeError("Il portatore non è in una sessione del database: le risorse non si possono leggere.")
    return db


def _righe(db: Session, p) -> list[PgRisorsa]:
    if isinstance(p, Character):
        return list(p.righe_risorsa)
    col = PgRisorsa.creatura_id if isinstance(p, CreaturaIstanza) else PgRisorsa.npc_id
    return list(db.scalars(select(PgRisorsa).where(col == p.id).order_by(PgRisorsa.risorsa_id)))


def leggi_esemplare(db: Session, e: CreaturaIstanza) -> dict[int, float | None]:
    """I valori attuali delle risorse di un esemplare di creatura: {id della risorsa: valore}."""
    return {r.risorsa_id: r.attuale for r in _righe(db, e)}


def scrivi_esemplare(db: Session, e: CreaturaIstanza, valori: dict[int, float],
                     massimi: dict[int, float] | None = None) -> bool:
    """Porta i valori attuali di un esemplare di creatura a `valori` ({id della risorsa: valore}), creando le righe
    che mancano. `massimi` = {id della risorsa: massimo} che lo scontro conosce (la riga dell'incontro): si scrivono
    sulla riga (`pg_risorsa.massimo`), così fuori dallo scontro il tempo sa fin dove si rigenera (D15, D29, D125).
    Ritorna True se qualcosa è cambiato."""
    attuali = {r.risorsa_id: r for r in _righe(db, e)}
    massimi = massimi or {}
    cambiato = False
    for rid, v in valori.items():
        v = float(rules.clean(max(0.0, rules.num(v))))
        mx = massimi.get(rid)
        mx = float(rules.clean(max(0.0, rules.num(mx)))) if mx is not None else None
        riga = attuali.get(rid)
        if riga is None:
            db.add(PgRisorsa(creatura_id=e.id, risorsa_id=rid, attuale=v, massimo=mx))
            cambiato = True
            continue
        if riga.attuale != v:
            riga.attuale = v
            cambiato = True
        if mx is not None and riga.massimo != mx:
            riga.massimo = mx
            cambiato = True
    if cambiato:
        db.flush()
    return cambiato


def togli_esemplare(db: Session, e: CreaturaIstanza, risorsa_id: int) -> None:
    """L'esemplare non possiede più quella risorsa: la sua riga si toglie (D377: il legame, sciolto il legame)."""
    for r in _righe(db, e):
        if r.risorsa_id == risorsa_id:
            db.delete(r)
    db.flush()


def dell_esemplare(db: Session, e: CreaturaIstanza) -> list[dict]:
    """Le risorse che un esemplare di creatura possiede (le sue righe), nella forma di `possedute`, per far passare il
    tempo anche per lui fuori dagli scontri (D15, D29, D125). Un esemplare non ha statistiche: il suo massimo non
    viene dalla formula ma dallo scontro da cui viene (`massimo`, scritto da `scrivi_esemplare`). Senza massimo
    scritto (un esemplare di prima della revisione 0053) vale il valore attuale: il tempo non lo porta oltre ciò che
    ha, e non lo taglia mai. Mai toccata e senza massimo: vale la formula, come per ogni portatore."""
    righe = {r.risorsa_id: r for r in _righe(db, e)}
    out = []
    for d in definizioni(db):
        r = righe.get(d["id"])
        if r is None:
            # D375: un esemplare senza la sua vita (un pet legato che non è mai stato in uno scontro) ha quella della
            # scala del suo livello, come un PNG senza statistiche (D233, `della_scala`); al massimo. Non è sulle
            # tabelle (`senza_riga`): lo scontro la scrive comunque (app/portatore_motore.py `_valori_salvati`)
            if d["codice"] == "HP" and d["di_sistema"]:
                out.append({**d, "attuale": None, "senza_riga": True,
                            "max": {"base": float(rules.scala_del_livello(e.livello)["hp"]), "termini": []}})
            elif d["codice"] == "MP" and d["di_sistema"]:  # D435: il Mana dal livello con le derivate
                out.append(_mana_della_scala(db, None, e.livello, e.creatura.rarita if e.creatura else None))
            continue
        if d["codice"] == "MP" and d["di_sistema"] and r.massimo is None and r.attuale is None:
            out.append(_mana_della_scala(db, r, e.livello, e.creatura.rarita if e.creatura else None))
            continue
        mx = r.massimo if r.massimo is not None else r.attuale
        out.append({**d, "attuale": r.attuale,
                    **({"max": {"base": float(mx), "termini": []}} if mx is not None else {})})
    return out


def massimo_della_scala(db: Session, d: dict, livello, rarita: str | None = None) -> float:
    """**Il massimo di una risorsa per chi non ha statistiche, dal livello con le derivate** (D435, l'autore 05/12:
    il Mana di PNG ed esemplari). La formula della risorsa (`d["max"]`) letta con le statistiche che quel livello
    darebbe a una scheda: il valore di partenza (`creazione_valore_base`) più l'aumento automatico di ogni livello
    salito (`livello_aumento_automatico`), uguale per ogni statistica; il massimo di un'altra risorsa citata si legge
    allo stesso modo. Poi × il moltiplicatore delle creature della rarità (quella del livello, se non è detta), come
    la vita della scala."""
    lv = max(1, int(rules.num(livello) or 1))
    stat = rules.num(rules.regola("creazione_valore_base")) + (lv - 1) * rules.num(rules.regola("livello_aumento_automatico"))
    defs = {x["id"]: x for x in definizioni(db)}

    def valore(f: dict, giro: frozenset) -> float:
        v = rules.num(f.get("base"))
        for t in f.get("termini") or []:
            div = rules.num(t.get("div")) or 1
            if t.get("risorsa_id") is not None:
                altra = defs.get(t["risorsa_id"])
                if altra is not None and altra["id"] not in giro:
                    v += valore(altra["max"], giro | {altra["id"]}) * rules.num(t.get("molt")) / div
            elif t.get("stat_id") is not None:
                v += stat * rules.num(t.get("molt")) / div
        return v

    mult = rules.rarity_info(rarita or rules.rarity_for_level(lv))["creature_mult"]
    return float(rules.clean(round(valore(d["max"], frozenset({d["id"]})) * rules.num(mult), 2)))


def _mana_della_scala(db: Session, riga, livello, rarita: str | None = None) -> dict | None:
    """D435: il Mana di chi non ha statistiche, dal livello; salvo un massimo scritto sulla sua riga."""
    mp = per_codice(db, "MP")
    if mp is None:
        return None
    mx = riga.massimo if riga is not None and riga.massimo is not None else massimo_della_scala(db, mp, livello, rarita)
    return {**mp, "attuale": riga.attuale if riga is not None else None, "max": {"base": float(mx), "termini": []},
            **({} if riga is not None else {"senza_riga": True})}


def della_scala(db: Session, p: Npc) -> list[dict]:
    """Le risorse di un PNG senza statistiche (D233): quelle che possiede come ogni PNG (`possedute`, D29), più la
    vita con il massimo della scala del suo livello (`rules.scala_del_livello`) e il valore della sua riga (mai
    toccata: il massimo). **D435**: anche il Mana, dal livello con le derivate (`massimo_della_scala`), salvo un
    massimo scritto sulla sua riga. **D508**: lo stesso per la vita: un PNG promosso da un esemplare tiene il massimo
    che lo scontro aveva scritto sulla riga dell'esemplare (la rarità della specie)."""
    hp = per_codice(db, "HP")
    mp = per_codice(db, "MP")
    righe = {r.risorsa_id: r for r in _righe(db, p)}
    altre = [r for r in possedute(p, []) if r["id"] not in (hp["id"], mp["id"] if mp else None)]
    riga = righe.get(hp["id"])
    mx = riga.massimo if riga is not None and riga.massimo is not None else rules.scala_del_livello(p.level)["hp"]
    vita = {**hp, "attuale": riga.attuale if riga is not None else None, "max": {"base": float(mx), "termini": []}}
    mana = _mana_della_scala(db, righe.get(mp["id"]) if mp else None, p.level)
    if mana is not None:
        mana.pop("senza_riga", None)
    return [vita, *([mana] if mana is not None else []), *altre]


def possedute(p: Character | Npc, stats: list[dict]) -> list[dict]:
    """Le risorse che il portatore possiede (definizione più valore `attuale`), date le sue righe di statistica.
    Un PG ha sempre quelle di sistema; un PNG solo quelle di cui ha la riga."""
    db = _sessione(p)
    return rules.owned_resources(definizioni(db), stats, {r.risorsa_id: r.attuale for r in _righe(db, p)},
                                 sistema=isinstance(p, Character))


def per_scheda(db: Session, stats: list[dict]) -> list[dict]:
    """Le risorse di una scheda che non è (ancora) salvata: anteprime, creazione, modifiche da validare.
    Quelle di sistema più quelle che seguono una statistica presente; tutte al massimo."""
    return rules.owned_resources(definizioni(db), stats)


def _tocca(p) -> None:
    """Blocco ottimistico: le righe stanno in un'altra tabella, quindi la versione del personaggio avanza qui
    (una volta sola per salvataggio). L'UPDATE controlla la versione letta: chi arriva secondo riceve 409."""
    if isinstance(p, (Character, Npc)) and inspect(p).persistent and not inspect(p).attrs.version.history.has_changes():
        p.version = (p.version or 0) + 1


def piene(p: Character | Npc | CreaturaIstanza) -> None:
    """**Le risorse piene al massimo di adesso** (D431, il level up): un valore mai toccato vale il massimo, così il
    massimo nuovo (le statistiche salite) è già quello letto, senza calcolarlo qui."""
    db = _sessione(p)
    cambiato = False
    for riga in _righe(db, p):
        if riga.attuale is not None:
            riga.attuale = None
            cambiato = True
    if cambiato:
        _tocca(p)


def scrivi(p: Character | Npc, valori: dict, ri: dict) -> bool:
    """Porta i valori attuali del portatore a `valori` ({chiave API: valore}); le risorse non indicate restano come
    sono. `ri` = dati della scheda per le regole (serialize.rules_input): dice quali risorse possiede ora.
    Crea le righe che mancano e toglie quelle delle risorse che non possiede più (statistica rimossa).
    Ritorna True se qualcosa è cambiato."""
    db = _sessione(p)
    attuali = {r.risorsa_id: r for r in _righe(db, p)}
    sue = {d["id"]: d for d in ri.get("risorse") or []}
    cambiato = False
    for rid, d in sue.items():
        riga = attuali.get(rid)
        if riga is None:
            riga = PgRisorsa(risorsa_id=rid, attuale=None)
            if isinstance(p, Character):
                p.righe_risorsa.append(riga)
            else:
                setattr(riga, "creatura_id" if isinstance(p, CreaturaIstanza) else "npc_id", p.id)
                db.add(riga)
            cambiato = True
        if valori.get(d["code"]) is not None:
            v = float(rules.clean(max(0.0, rules.num(valori[d["code"]]))))
            if riga.attuale != v:
                riga.attuale = v
                cambiato = True
    for rid, riga in attuali.items():
        if rid not in sue:
            if isinstance(p, Character):
                p.righe_risorsa.remove(riga)
            else:
                db.delete(riga)
            cambiato = True
    if cambiato:
        _tocca(p)
    return cambiato


def dal_combattente(db: Session, p, valori: dict[int, float], massimi: dict[int, float], ri: dict) -> bool:
    """Ciò che uno stato del motore ha lasciato al portatore, per id della risorsa (app/portatore_motore.py): i valori
    attuali `valori`, e il massimo `massimi` dove il portatore lo conserva sulla riga (un esemplare di creatura: D125,
    nessuna formula sa darglielo fuori dallo scontro). Per PG e PNG il massimo è della formula e non si scrive.
    `ri` = i dati del portatore per le regole. Ritorna True se qualcosa è cambiato."""
    if isinstance(p, CreaturaIstanza):
        return scrivi_esemplare(db, p, valori, {rid: massimi[rid] for rid in valori if rid in massimi})
    codice = {d["id"]: d["code"] for d in ri.get("risorse") or []}
    return scrivi(p, {codice[rid]: v for rid, v in valori.items() if rid in codice}, ri)


def _segue(db: Session, risorsa_id: int) -> list[int]:
    """Gli id delle statistiche che la risorsa segue (flag `segue_statistica`); vuoto se non ne segue."""
    return next((list(d["segue"]) for d in definizioni(db) if d["id"] == risorsa_id), [])


def allinea(p: Character | Npc) -> bool:
    """Porta le righe di risorsa del portatore a ciò che le sue statistiche dicono (D37): una risorsa che segue una
    statistica c'è per chi ha quella statistica e non c'è per chi non la ha. Le altre righe non si toccano.
    È il punto unico della regola «statistica e risorsa vanno insieme»: app/statistiche.py lo chiama ogni volta che
    le righe di statistica cambiano. Una riga nuova parte dal massimo. Ritorna True se qualcosa è cambiato."""
    from . import statistiche  # import locale: statistiche chiama questo modulo allo stesso modo
    db = _sessione(p)
    ha = {r["stat_id"] for r in statistiche.del_portatore(db, p)}
    attuali = {r.risorsa_id: r for r in _righe(db, p)}
    cambiato = False
    for d in definizioni(db):
        if not d["segue"]:
            continue
        sua, riga = any(s in ha for s in d["segue"]), attuali.get(d["id"])
        if sua and riga is None:
            riga = PgRisorsa(risorsa_id=d["id"], attuale=None)
            if isinstance(p, Character):
                p.righe_risorsa.append(riga)
            else:
                riga.npc_id = p.id
                db.add(riga)
            cambiato = True
        elif not sua and riga is not None:
            if isinstance(p, Character):
                p.righe_risorsa.remove(riga)
            else:
                db.delete(riga)
            cambiato = True
    if cambiato:
        _tocca(p)
        if not isinstance(p, Character):
            db.flush()  # le righe di un PNG non stanno in una relazione: chi le rilegge subito deve trovarle
    return cambiato


def assegna(db: Session, p: Character | Npc, risorsa_id: int, attuale: float | None = None) -> PgRisorsa:
    """Dà al portatore una risorsa del catalogo (D9: «la possiede solo se gli è stata assegnata»). Senza `attuale`
    parte dal massimo. Se la risorsa segue una statistica, il portatore riceve anche quella (D37), con valori a zero:
    l'una senza l'altra non ha senso."""
    if db.get(Risorsa, risorsa_id) is None:
        raise RisorsaNonValida(f"Risorsa sconosciuta (id {risorsa_id}).")
    from . import statistiche  # import locale, come in `allinea`
    for stat_id in _segue(db, risorsa_id):
        statistiche.assegna(db, p, stat_id)  # dà la statistica e, con `allinea`, la riga della risorsa
    riga = next((r for r in _righe(db, p) if r.risorsa_id == risorsa_id), None)
    if riga is None:
        riga = PgRisorsa(risorsa_id=risorsa_id)
        if isinstance(p, Character):
            p.righe_risorsa.append(riga)
        else:
            riga.npc_id = p.id
            db.add(riga)
    riga.attuale = None if attuale is None else float(rules.clean(max(0.0, rules.num(attuale))))
    _tocca(p)
    db.flush()
    return riga


def togli(db: Session, p: Character | Npc, risorsa_id: int) -> None:
    """Toglie al portatore una risorsa del catalogo. Quelle di sistema non si tolgono a un PG. Se la risorsa segue
    una statistica, si toglie anche quella (D37)."""
    r = db.get(Risorsa, risorsa_id)
    if r is not None and r.di_sistema and isinstance(p, Character):
        raise RisorsaNonValida(f"{r.codice} è una risorsa di sistema: non si può togliere.")
    from . import statistiche  # import locale, come in `allinea`
    for stat_id in _segue(db, risorsa_id):
        statistiche.togli(db, p, stat_id)  # toglie la statistica e, con `allinea`, la riga della risorsa
    for riga in _righe(db, p):
        if riga.risorsa_id == risorsa_id:
            if isinstance(p, Character):
                p.righe_risorsa.remove(riga)
            else:
                db.delete(riga)
            _tocca(p)
    db.flush()


# ---------------------------------------------------------------- uscite e tempo

def pubbliche(db: Session, ri: dict) -> list[dict]:
    """Le risorse possedute come le mostra la scheda: [{id, code, codice, name, colore, di_sistema, value, max,
    aspetto, turno}]. `turno` = quanto cambia a fine turno di scontro (None se in quel contesto non ha una regola).
    Valori esatti, con i decimali (D38): li arrotonda chi li mostra."""
    mx = rules.resource_max_fn(ri)
    val = rules.resource_values(ri)
    ctx = contesto_turno(db)
    out = []
    for r in ri.get("risorse") or []:
        g = next((x for x in r["regen"] if x["contesto_id"] == ctx), None) if ctx is not None else None
        out.append({"id": r["id"], "code": r["code"], "codice": r["codice"], "name": r["name"], "colore": r["colore"],
                    "di_sistema": r["di_sistema"], "value": val[r["code"]], "max": mx(r["id"]),
                    "aspetto": r["aspetto"],
                    "turno": rules.clean(rules.regen_gain(rules.regen_per_tick(ri, g, mx, r["id"]), g["ogni"], rules.turno_secondi())) if g else None})
    return out


def per_scontro(db: Session, ri: dict) -> dict[str, dict]:
    """Le risorse possedute come le porta un combattente nello stato di uno scontro, indicizzate per id:
    {"<id>": {id, codice, nome, colore, aspetto, campo, att, max, regen}}.
    - `campo`: per le tre risorse di sistema il valore sta nei campi `hp`/`mp`/`sp` del combattente (il motore vi si
      riferisce direttamente); per le altre sta qui, in `att` e `max`.
    - `regen`: la regola del contesto del turno di scontro, già calcolata: {ogni, quanto}. None = non si rigenera."""
    mx = rules.resource_max_fn(ri)
    val = rules.resource_values(ri)
    ctx = contesto_turno(db)
    out = {}
    for r in ri.get("risorse") or []:
        g = next((x for x in r["regen"] if x["contesto_id"] == ctx), None) if ctx is not None else None
        top = mx(r["id"])
        e = {"id": r["id"], "codice": r["codice"], "nome": r["name"], "colore": r["colore"], "aspetto": r["aspetto"],
             "campo": r["code"] if r["di_sistema"] else None,
             **({"vista": r["vista"]} if r.get("vista", "risorse") != "risorse" else {}),
             "regen": {"ogni": g["ogni"], "quanto": rules.clean(rules.regen_per_tick(ri, g, mx, r["id"]))} if g else None}
        if not r["di_sistema"]:
            e.update({"att": min(top, rules.num(val[r["code"]])), "max": top})
        out[str(r["id"])] = e
    return out


def rigenera(p: Character | Npc, ri: dict, secondi: int, contesto_id: int) -> dict:
    """Reazione al tempo «rigenerazione» (D15, D29, D38): ogni risorsa che il portatore possiede e che ha una regola
    nel contesto cambia di quanto dice la regola per il tempo trascorso, mai oltre il massimo né sotto zero. Il valore
    si salva esatto. Vale per ogni portatore, non solo per i PG. Ritorna {chiave API: {gain, value, label}}."""
    esito = rules.regenerate(ri, secondi, contesto_id)
    if any(g["gain"] for g in esito.values()):
        scrivi(p, {k: g["value"] for k, g in esito.items() if g["gain"]}, ri)
    return esito
