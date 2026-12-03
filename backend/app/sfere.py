"""Sfere della magia (passo 5 della migrazione a entità, docs/migrazione/SCHEMA.md §3.3; D3, D6).

È il solo modulo che legge e scrive `sfera` e `sfera_compatibilita`. Al resto del programma dà:
- le **definizioni** delle sfere come semplici dict (`definizioni`), che le regole di `rules.py` leggono senza
  database (compatibilità delle coppie, backlash, metamagie di sfera);
- le sfere nella forma che la Forgia mostra da sempre (`per_forgia`): `spheres`, `compat_notes`, `sphere_meta`.

Una sfera è anche un tipo di danno (D41): il danno «Ignis» è la sfera Ignis, per id. L'elenco di tutti i tipi di
danno (sistema, sfere, domini divini, status) lo compone app/tipi_danno.py a partire da `definizioni`.

Regole:
- nel programma una sfera si indica con il suo id. Il **codice** («Vis») è solo la chiave con cui le bozze della
  Forgia e le abilità salvate la indicano: diventa una definizione in un punto solo, `rules.sphere_of`;
- una sfera pura si riconosce dal flag `sfera_pura` della sua voce, mai dal nome;
- la compatibilità è un giudizio per coppia ordinata (`sfera_compatibilita`) più un giudizio predefinito per sfera:
  una sfera nuova è subito giudicata da tutte le altre senza toccare il programma;
- il grado di un personaggio in una sfera resta una skill e arriva al passo 7 (D3): qui non c'è.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo
from .models import _GIUDIZI_SFERA, Sfera, SferaCompatibilita

GIUDIZI = _GIUDIZI_SFERA  # S forte, N neutra, W debole, D pericolosa (nomi e toni: rules.COMPAT_LEVELS)
CODICE_MAX = 40

# Valori di partenza del catalogo, per i DB di sviluppo e di test ricreati da zero: gli stessi che la revisione 0007
# scrive nei DB esistenti. Sono gli elenchi che fino al passo 4 stavano in rules.py (SPHERES, COMPAT_RAW, SPHERE_META),
# copiati come erano: qui sono dati di partenza, non riferimenti del programma.
SEED_SFERE = [
    {"key": "Ignis", "it": "Fuoco", "field": "Combustione, calore, passione, trasformazione rapida"},
    {"key": "Aqua", "it": "Acqua", "field": "Liquidi, guarigione, ghiaccio e vapore, sogni"},
    {"key": "Terra", "it": "Terra", "field": "Roccia, metallo, cristalli, crescita, stabilità"},
    {"key": "Ventus", "it": "Aria", "field": "Venti, volo, suoni, comunicazione a distanza"},
    {"key": "Mens", "it": "Mente", "field": "Pensiero, memoria, telepatia, illusioni"},
    {"key": "Anima", "it": "Spirito", "field": "Spiriti, energia vitale, morte, protezione dalle influenze"},
    {"key": "Vis", "it": "Forza", "field": "Energia pura, scudi, proiettili, gravità, dissolvere magie"},
    {"key": "Vita", "it": "Vita", "field": "Guarigione, crescita, mutazione, cicli vitali"},
    {"key": "Spatium", "it": "Spazio", "field": "Distanza, portali, teletrasporto · sfera pura", "pure": True},
    {"key": "Tempus", "it": "Tempo", "field": "Accelerare, rallentare, visioni · sfera pura", "pure": True},
]
SEED_COMPAT = {
    "Ignis": {"strong": ["Terra", "Ventus"], "weak": ["Aqua"]},
    "Aqua": {"strong": ["Terra", "Vita"], "weak": ["Ignis"]},
    "Terra": {"strong": ["Vita", "Ignis"], "weak": ["Ventus"]},
    "Ventus": {"strong": ["Ignis", "Spatium"], "weak": ["Terra"]},
    "Mens": {"strong_all": True, "note": "forte con tutte (compatibilità universale)"},
    "Anima": {"strong": ["Vita", "Tempus"], "dangerous": ["Vis"]},
    "Vis": {"note": "neutra con tutte, ma richiede un controllo preciso"},
    "Vita": {"strong": ["Aqua", "Terra"], "weak": ["Anima"], "note": "debole con Anima se manca un'etica"},
    "Spatium": {"strong": ["Tempus", "Ventus"], "note": "pericolosa se usata di fretta"},
    "Tempus": {"strong": ["Spatium"], "dangerous_all": True, "note": "forte solo con Spatium, pericolosa con tutte le altre"},
}
SEED_METAMAGIE = {
    "Ignis": {"name": "Ustionante", "text": "Le bruciature continuano a fare danno"},
    "Aqua": {"name": "Fluente", "text": "L'incantesimo può muoversi e cambiare forma"},
    "Terra": {"name": "Duratura", "text": "Durata lunghissima"},
    "Ventus": {"name": "Rapida", "text": "Tempo di lancio ridotto"},
    "Mens": {"name": "In rete", "text": "Colpisce più bersagli"},
    "Anima": {"name": "Vincolante", "text": "Crea un legame spirituale duraturo"},
    "Vis": {"name": "Sovraccarica", "text": "Potenza molto aumentata"},
    "Vita": {"name": "Adattiva", "text": "Si evolve secondo le circostanze"},
    "Spatium": {"name": "Ancorata", "text": "Non può essere spostata o dissolta"},
    "Tempus": {"name": "Sincronizzata", "text": "Si attiva in un momento preciso"},
}


class SferaNonValida(ValueError):
    pass


# ---------------------------------------------------------------- lettura

def _tutte(db: Session) -> list[Sfera]:
    return list(db.scalars(select(Sfera).order_by(Sfera.voce_id)))


def definizioni(db: Session) -> list[dict]:
    """Tutte le sfere del catalogo come dict, nell'ordine del catalogo, archiviate comprese (chi ha un incantesimo di
    una sfera archiviata lo conserva). La forma è descritta in rules.py («Sfere»)."""
    tutte = _tutte(db)
    flags = catalogo.flag_di(db, [s.voce_id for s in tutte])
    return [{
        "id": s.voce_id, "key": s.codice, "name": s.voce.nome, "it": s.elemento, "field": s.voce.descrizione or "",
        "flags": list(flags.get(s.voce_id, ())), "compat": s.compat_predefinita,
        "giudizi": {g.altra_id: g.giudizio for g in s.giudizi}, "nota": s.nota_compat,
        "meta": {"name": s.metamagia_nome, "text": s.metamagia_testo or ""} if s.metamagia_nome else None,
        "note_gradi": s.note_gradi,
        "archiviata": s.voce.stato == "archiviata"} for s in tutte]


def pubbliche(defs: list[dict]) -> list[dict]:
    """Le sfere che si possono scegliere, come la Forgia le riceve da sempre: {key, it, field} e `pure` solo se lo è."""
    return [{"key": d["key"], "it": d["it"], "field": d["field"], **({"pure": True} if "sfera_pura" in d["flags"] else {})}
            for d in defs if not d["archiviata"]]


def per_forgia(db: Session) -> dict:
    """Ciò che `GET /api/forge/meta` dice delle sfere: l'elenco, le note di compatibilità e le metamagie di sfera."""
    defs = [d for d in definizioni(db) if not d["archiviata"]]
    return {"spheres": pubbliche(defs),
            "compat_notes": {d["key"]: d["nota"] for d in defs if d["nota"]},
            "sphere_meta": {d["key"]: dict(d["meta"]) for d in defs if d["meta"]}}


# ---------------------------------------------------------------- scrittura

def _giudizio(g: str) -> str:
    if g not in GIUDIZI:
        raise SferaNonValida(f"Giudizio di compatibilità sconosciuto: {g}. Valgono {', '.join(GIUDIZI)}.")
    return g


def per_codice(db: Session, codice: str) -> Sfera | None:
    """La sfera con quel codice (maiuscole, minuscole e accenti non contano: la forma di confronto del catalogo).
    Il codice è ciò che le bozze della Forgia mandano e non cambia mai; nel programma una sfera si indica con l'id."""
    n = catalogo.norm(codice)
    return next((s for s in _tutte(db) if catalogo.norm(s.codice) == n), None) if n else None


def per_id(db: Session, sfera_id) -> Sfera | None:
    """La sfera con quell'id (archiviata compresa); None se l'id manca o non è di una sfera."""
    return db.get(Sfera, sfera_id) if isinstance(sfera_id, int) and not isinstance(sfera_id, bool) else None


def crea(db: Session, codice: str, *, nome: str | None = None, elemento: str = "", campo: str | None = None,
         compat_predefinita: str = "N", nota_compat: str | None = None,
         metamagia: tuple[str, str] | None = None, pura: bool = False, creata_da: int | None = None) -> Sfera:
    """Nuova sfera del catalogo (voce + sfera). `campo` è ciò che la sfera governa (la descrizione della voce);
    `metamagia` = (nome, testo) della metamagia propria della sfera; `pura` mette il flag `sfera_pura`."""
    codice = str(codice or "").strip()
    if not codice or len(codice) > CODICE_MAX:
        raise SferaNonValida(f"Il codice di una sfera ha da 1 a {CODICE_MAX} caratteri.")
    doppia = per_codice(db, codice)
    if doppia is not None:
        raise SferaNonValida(f"Esiste già una sfera con il codice {doppia.codice}.")
    compat_predefinita = _giudizio(compat_predefinita)
    try:
        voce = catalogo.crea(db, "sfera", nome or codice, descrizione=campo, creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as e:
        raise SferaNonValida(f"{codice}: {e}") from None
    s = Sfera(voce_id=voce.id, codice=codice, elemento=str(elemento or "").strip(),
              compat_predefinita=compat_predefinita, nota_compat=nota_compat or None,
              metamagia_nome=metamagia[0] if metamagia else None, metamagia_testo=metamagia[1] if metamagia else None,
              voce=voce)
    db.add(s)
    db.flush()
    if pura:
        catalogo.imposta_flag(db, voce, "sfera_pura")
    return s


# ---------------------------------------------------------------- editor del catalogo (Mondo → Magia)

_MANCA = object()  # in `modifica`: campo non indicato


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise SferaNonValida(str(e)) from None


def _esiste(db: Session, sfera_id) -> Sfera:
    s = db.get(Sfera, sfera_id) if isinstance(sfera_id, int) and not isinstance(sfera_id, bool) else None
    if s is None:
        raise SferaNonValida("Sfera non trovata.")
    return s


def per_editor(db: Session) -> list[dict]:
    """Le sfere per l'editor, archiviate comprese: le definizioni più gli altri nomi. I giudizi sono
    {id dell'altra sfera: giudizio}; per le sfere senza riga vale `compat` (il giudizio predefinito)."""
    defs = definizioni(db)
    alias = catalogo.alias_di(db, [d["id"] for d in defs])
    return [{"id": d["id"], "codice": d["key"], "nome": d["name"], "elemento": d["it"], "campo": d["field"],
             "pura": "sfera_pura" in d["flags"], "compat_predefinita": d["compat"],
             "giudizi": {str(k): v for k, v in d["giudizi"].items()}, "nota_compat": d["nota"] or "",
             "metamagia_nome": d["meta"]["name"] if d["meta"] else "", "metamagia_testo": d["meta"]["text"] if d["meta"] else "",
             "note_gradi": d["note_gradi"] or "", "alias": alias.get(d["id"], []), "archiviata": d["archiviata"]}
            for d in defs]


def modifica(db: Session, sfera_id: int, *, nome=_MANCA, elemento=_MANCA, campo=_MANCA, compat_predefinita=_MANCA,
             nota_compat=_MANCA, metamagia_nome=_MANCA, metamagia_testo=_MANCA, pura=_MANCA, note_gradi=_MANCA,
             alias=_MANCA, giudizi=_MANCA) -> Sfera:
    """Cambia una sfera del catalogo. Il codice non cambia mai: è ciò che le bozze della Forgia e le abilità scritte
    sulle schede salvano per indicarla. `giudizi` = {id dell'altra sfera: giudizio, oppure vuoto per tornare al
    giudizio predefinito}: si toccano solo le sfere indicate."""
    s = _esiste(db, sfera_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, s.voce, nome)
    if campo is not _MANCA:
        catalogo.descrivi(db, s.voce, campo)
    if elemento is not _MANCA:
        s.elemento = _voce(catalogo.testo, elemento, 40, "Elemento")
    if compat_predefinita is not _MANCA:
        s.compat_predefinita = _giudizio(compat_predefinita)
    if nota_compat is not _MANCA:
        s.nota_compat = str(nota_compat or "").strip() or None
    if note_gradi is not _MANCA:
        s.note_gradi = str(note_gradi or "").strip() or None
    if metamagia_nome is not _MANCA:
        s.metamagia_nome = _voce(catalogo.testo, metamagia_nome, 80, "Nome della metamagia") or None
    if metamagia_testo is not _MANCA:
        s.metamagia_testo = str(metamagia_testo or "").strip() or None
    if s.metamagia_nome is None:
        s.metamagia_testo = None  # una metamagia senza nome non esiste
    if pura is not _MANCA:
        if pura:
            catalogo.imposta_flag(db, s.voce, "sfera_pura")
        else:
            catalogo.togli_flag(db, s.voce, "sfera_pura")
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, s.voce, alias or ())
    if giudizi is not _MANCA:
        if not isinstance(giudizi, dict):
            raise SferaNonValida("Giudizi: {id dell'altra sfera: giudizio}.")
        for altra, g in giudizi.items():
            if isinstance(altra, bool) or not str(altra).isdigit():
                raise SferaNonValida("Il giudizio riguarda un'altra sfera del catalogo, indicata con il suo id.")
            imposta_giudizio(db, s, int(altra), g)
    db.flush()
    return s


def archivia(db: Session, sfera_id: int, archiviata: bool = True) -> Sfera:
    """Una sfera archiviata non si propone più (Forgia, incantesimi nuovi); gli incantesimi che la usano, la sua
    conoscenza e il suo tipo di danno restano."""
    s = _esiste(db, sfera_id)
    catalogo.imposta_stato(db, s.voce, archiviata)
    return s


def imposta_giudizio(db: Session, sfera: Sfera, altra_id: int, giudizio: str | None) -> None:
    """Come `sfera` giudica la combinazione con la sfera `altra_id`. None toglie la riga: torna a valere il giudizio
    predefinito della sfera."""
    if altra_id == sfera.voce_id or db.get(Sfera, altra_id) is None:
        raise SferaNonValida("Il giudizio riguarda un'altra sfera del catalogo.")
    riga = db.get(SferaCompatibilita, (sfera.voce_id, altra_id))
    if giudizio is None:
        if riga is not None:
            sfera.giudizi.remove(riga)
    elif riga is None:
        sfera.giudizi.append(SferaCompatibilita(sfera_id=sfera.voce_id, altra_id=altra_id, giudizio=_giudizio(giudizio)))
    else:
        riga.giudizio = _giudizio(giudizio)
    db.flush()


def seed_righe() -> list[dict]:
    """I valori di partenza, sfera per sfera, nella forma che `crea` e `imposta_giudizio` ricevono: «forte con tutte»
    e «pericolosa con tutte le altre» diventano il giudizio predefinito, il resto un giudizio per coppia (a pari
    sfera vale il più severo)."""
    out = []
    for s in SEED_SFERE:
        k = s["key"]
        c, m = SEED_COMPAT.get(k, {}), SEED_METAMAGIE.get(k)
        giudizi: dict[str, str] = {}
        for campo, g in (("strong", "S"), ("weak", "W"), ("dangerous", "D")):
            for altra in c.get(campo, ()):
                giudizi[altra] = g
        out.append({"codice": k, "elemento": s["it"], "campo": s["field"],
                    "compat_predefinita": "D" if c.get("dangerous_all") else "S" if c.get("strong_all") else "N",
                    "nota_compat": c.get("note"), "metamagia": (m["name"], m["text"]) if m else None,
                    "pura": bool(s.get("pure")), "giudizi": giudizi})
    return out


def assicura_seed(db: Session) -> None:
    """Le sfere di partenza, create se il catalogo non ne ha (DB di sviluppo o di test appena svuotato)."""
    if _tutte(db):
        return
    righe = seed_righe()
    nate: dict[str, Sfera] = {}
    for r in righe:
        nate[r["codice"]] = crea(db, **{k: v for k, v in r.items() if k != "giudizi"})
        catalogo.aggiungi_alias(db, nate[r["codice"]].voce, r["elemento"])  # «Fuoco» trova Ignis
    for r in righe:
        for altra, giudizio in r["giudizi"].items():
            imposta_giudizio(db, nate[r["codice"]], nate[altra].voce_id, giudizio)
