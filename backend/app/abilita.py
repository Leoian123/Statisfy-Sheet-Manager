"""Catalogo delle abilità (passo 7a della migrazione a entità, docs/migrazione/SCHEMA.md §3.4 e §3.5; D1, D3, D16,
D20, D34, D41, D59, D60).

È il solo modulo che legge e scrive `abilita`, `incantesimo_sfera` e `categoria_skill`.

Un'abilità del catalogo è la **definizione di base** (D1): una sola per tutti, con id. Chi la conosce (l'istanza del
personaggio, passo 7b) la indica per id e non ne copia mai né il nome né la meccanica.

Regole:
- il tipo (`incantesimo`, `miracolo`, `skill`, `passiva`, `attiva`) è `voce.sottotipo` e non cambia mai; il nome è
  unico dentro lo stesso tipo (D34);
- un miracolo ha sempre il suo dio, per id, e solo lui ha la potenza `a + b × Fede` (D16, D27): qui si salvano i
  due numeri; un effetto della meccanica la usa con la base `potenza` (app/mech.py), e allora i due numeri sono
  obbligatori. La calcola `rules.potenza_miracolo`, il solo punto che lo fa;
- **il tipo di danno di un miracolo deriva dal dominio del suo dio** (D41) e non si scrive a mano: `mech_di_miracolo`
  lo impone quando la meccanica si salva e di nuovo quando si legge (se il dio cambia dominio, cambia per tutti);
- le sfere di un incantesimo sono righe di `incantesimo_sfera`, con `grado_richiesto` vuoto = non stimato (D3);
- la skill «conoscenza della sfera» ha `sfera_id`: una per sfera (D3). «Gravità» è Spatium (D36): è un alias;
- un ramo («Spada: Iaido») è una skill con `deriva_da_id`: una sola definizione per ramo (D20);
- la categoria di una skill è una voce del catalogo, in un elenco curato dal Master (D60): solo per raggruppare;
- **dentro la meccanica salvata i tipi di danno e gli status sono riferimenti** (`fisico`, `voce:<id>`), mai nomi
  (D41). I nomi si accettano solo dove una richiesta entra nel programma e diventano riferimenti in `mech_da_nomi`,
  che per tradurli usa i due soli punti che lo fanno (`tipi_danno.risolvi`, `status.risolvi`). `mech_con_nomi` fa
  il percorso inverso, per mostrare;
- le voci non si cancellano: si archiviano (scelta tecnica 2).
"""
from __future__ import annotations

import copy
import math
from typing import Any, Iterable, Mapping

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalogo, dei, mech as MECH, risorse, rules, sfere, status
from . import tipi_danno as TD
from .models import _TIPI_ABILITA, Abilita, CategoriaSkill, Dio, IncantesimoSfera, Sfera, Voce

TIPI = _TIPI_ABILITA
NOMI_TIPI = {"incantesimo": "Incantesimo", "miracolo": "Miracolo", "skill": "Skill", "passiva": "Passiva (di un titolo)",
             "attiva": "Attiva (di un titolo)"}
MECH_VERSIONE = 1  # la versione dello schema `Mech` con cui si salva oggi (app/mech.py, campo `v`)
X_PREDEFINITO = 10  # il grado X di una voce che non ne indica uno (D11)
# Il tipo scritto dentro la meccanica (app/mech.KINDS) che ogni tipo di abilità ammette; il primo è il predefinito.
_MECH_TIPI = {"incantesimo": ("incantesimo", "passiva"), "miracolo": ("miracolo", "passiva"),
              "skill": ("skill", "attacco", "passiva"), "passiva": ("passiva",), "attiva": ("skill", "attacco")}

# Valori di partenza dell'elenco delle categorie (D60), per i DB di sviluppo e di test ricreati da zero: gli stessi
# che la revisione 0013 scrive nei DB esistenti. Vengono dalle categorie libere scritte sulle schede fino al passo 6,
# con i doppioni accorpati come alias. Il Master li cambia dall'editor.
SEED_CATEGORIE = [
    {"nome": "Generale", "alias": ["Utility", "Tecniche e utilità"],
     "descrizione": "Ciò che non ha una categoria più precisa: mestieri di tutti i giorni, tecniche, utilità."},
    {"nome": "Combattimento", "alias": ["Combat", "Marziale"], "descrizione": "Armi, stili e tecniche di combattimento."},
    {"nome": "Difesa", "alias": ["Defense", "Resistenza e sopravvivenza"],
     "descrizione": "Schivare, parare, resistere, sopravvivere."},
    {"nome": "Artigianato", "alias": ["Craft"], "descrizione": "Creare e lavorare oggetti, cibo, pozioni."},
    {"nome": "Raccolta", "alias": ["Gathering"], "descrizione": "Raccogliere materiali e risorse."},
    {"nome": "Conoscenza", "alias": ["Knowledge", "Percezione e conoscenza"],
     "descrizione": "Sapere, riconoscere, analizzare, percepire."},
    {"nome": "Lingua", "alias": ["Language"], "descrizione": "Le lingue parlate e scritte."},
    {"nome": "Sociale", "alias": ["Social"], "descrizione": "Parlare, convincere, trattare."},
    {"nome": "Classe", "alias": ["Passiva di classe"], "descrizione": "Abilità che vengono dalla classe."},
    {"nome": "Sfera della magia", "alias": [], "descrizione": "La conoscenza di una sfera della magia (D3)."},
]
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


def _traduci(m: dict, tipo, st) -> dict:
    """Copia della meccanica con ogni tipo di danno passato da `tipo` e ogni status da `st`."""
    out = copy.deepcopy(m)
    for e in _effetti(out):
        if e.get("formula"):
            e["formula"]["tipo"] = tipo(e["formula"].get("tipo"))
        if (e.get("azione") or {}).get("status"):
            e["azione"]["status"] = st(e["azione"]["status"])
        for c in (e.get("condizioni") or []) + (e.get("scaling") or []):
            if c.get("status"):
                c["status"] = st(c["status"])
    for c in out.get("costi") or []:
        if c.get("status"):
            c["status"] = st(c["status"])
    for i in out.get("interazioni") or []:
        if i.get("consuma_status"):
            i["consuma_status"] = st(i["consuma_status"])
    return out


def mech_da_nomi(db: Session, grezza: Any, tipo_abilita: str) -> dict | None:
    """La meccanica come si salva nel catalogo, a partire da ciò che arriva da una richiesta (editor, Forgia): è
    **l'unico punto in cui i nomi scritti in una meccanica diventano riferimenti**. Valida con `Mech`, controlla sul
    catalogo risorse e tipi di danno, poi scrive ogni tipo di danno come riferimento (`fisico`, `voce:<id>`) e ogni
    status come `voce:<id>`. Un nome di status che non è nel catalogo è rifiutato (D4: niente status liberi; gli
    editor lo scelgono dall'elenco). Chi manda già riferimenti li ritrova uguali. None = meccanica non definita."""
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
    return _traduci(MECH.dump(m), lambda t: TD.risolvi(tab["tipi_danno"], t), st)


def tipo_mech(tipo_abilita: str) -> str:
    """Il tipo scritto dentro la meccanica (app/mech.KINDS) di un'abilità di quel tipo, quando non è indicato."""
    return _MECH_TIPI[tipo_abilita][0]


def mech_con_nomi(tab: Mapping, m: dict | None) -> dict | None:
    """La meccanica del catalogo con i nomi al posto dei riferimenti, per mostrarla e per l'editor delle meccaniche
    (che lavora con i nomi). `tab` = `status.per_scontro`. Un riferimento che non si trova resta com'è."""
    if m is None:
        return None

    def st(testo: str) -> str:
        sid = TD.voce_di(testo)
        return status.definizione(tab, sid).get("nome") or testo if sid is not None else testo
    return _traduci(m, lambda t: TD.nome(tab.get("tipi_danno"), t), st)


def descrivi(tab: Mapping, m: dict | None) -> str:
    """Il riepilogo leggibile della meccanica («Infligge 2d6 Ignis a un nemico…»), con i nomi."""
    parsed = MECH.parse(mech_con_nomi(tab, m))[0] if m else None
    return MECH.describe(parsed) if parsed else ""


# ---------------------------------------------------------------- miracoli: tipo di danno e potenza (D16, D27, D41)

_OP_DANNO = ("danno", "danno_e_cura")


def mech_di_miracolo(m: dict | None, dominio_id: int | None) -> dict | None:
    """La meccanica di un miracolo con il tipo di danno che le spetta (D41): **quello del dominio del suo dio**, per
    riferimento. Vale per ogni effetto che infligge danno, a qualsiasi profondità. Chi scrive il miracolo non sceglie
    il tipo: qualunque cosa abbia indicato, qui diventa il dominio. Un dio senza dominio lascia la meccanica com'è.
    Non modifica l'originale."""
    if m is None or dominio_id is None:
        return m
    out = copy.deepcopy(m)
    rif = TD.rif_voce(dominio_id)
    for e in _effetti(out):
        if e.get("formula") and (e.get("azione") or {}).get("op") in _OP_DANNO:
            e["formula"]["tipo"] = rif
    return out


def _dominio_di(db: Session, dio_id: int | None) -> int | None:
    g = db.get(Dio, dio_id) if dio_id is not None else None
    return g.dominio_id if g is not None else None


def potenza(a: Abilita | Mapping, fede: float = 0) -> dict | None:
    """La potenza di un miracolo per una certa Fede: {a, b, fede, valore}; None se non è un miracolo o se i due numeri
    non sono definiti. `a` è l'abilità del catalogo, oppure il dict di `definizioni` (`potenza_a`, `potenza_b`)."""
    pa, pb = (a.get("potenza_a"), a.get("potenza_b")) if isinstance(a, Mapping) else (a.potenza_a, a.potenza_b)
    if pa is None and pb is None:
        return None
    return {"a": pa or 0.0, "b": pb or 0.0, "fede": fede, "valore": rules.potenza_miracolo(pa, pb, fede)}


# ---------------------------------------------------------------- categorie delle skill (D60)

def categorie(db: Session) -> list[dict]:
    """Le categorie delle skill, in ordine alfabetico, archiviate comprese: [{id, nome, descrizione, alias,
    archiviata, skill: quante skill del catalogo la usano}]."""
    righe = list(db.scalars(select(CategoriaSkill).join(Voce, Voce.id == CategoriaSkill.voce_id).order_by(Voce.nome_norm)))
    alias = catalogo.alias_di(db, [c.voce_id for c in righe])
    usi = dict(db.execute(select(Abilita.categoria_id, func.count()).where(Abilita.categoria_id.is_not(None))
                          .group_by(Abilita.categoria_id)).all())
    return [{"id": c.voce_id, "nome": c.voce.nome, "descrizione": c.voce.descrizione or "",
             "alias": alias.get(c.voce_id, []), "archiviata": c.voce.stato == "archiviata",
             "skill": usi.get(c.voce_id, 0)} for c in righe]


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


def modifica_categoria(db: Session, categoria_id: int, *, nome=_MANCA, descrizione=_MANCA, alias=_MANCA) -> CategoriaSkill:
    c = _categoria(db, categoria_id)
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
     potenza_a, potenza_b, usa_potenza (la meccanica ha un effetto con base `potenza`),
     mech (riferimenti; per un miracolo con il tipo di danno del dominio), mech_nomi (con i nomi, per mostrarla e modificarla), mech_testo, mech_versione,
     sfere [{id, codice, grado_richiesto}] (incantesimi), tipi_danno [nomi derivati: dalle sfere di un incantesimo,
     dal dominio del dio di un miracolo; D3, D41],
     sfera_id, sfera (codice) per la conoscenza di una sfera; sfera_radice_id = la sfera ereditata dalla radice (D3),
     deriva_da_id, deriva_da (nome), rami (quante skill ne derivano), categoria_id, categoria (nome)}."""
    tab = tab or status.per_scontro(db)
    tutte = _tutte(db)
    per_id = {a.voce_id: a for a in tutte}
    alias = catalogo.alias_di(db, per_id)
    codici = {s.voce_id: s.codice for s in db.scalars(select(Sfera))}
    divinita = {g["id"]: g for g in dei.definizioni(db)}
    nomi_cat = {c.voce_id: c.voce.nome for c in db.scalars(select(CategoriaSkill))}
    rami: dict[int, int] = {}
    for a in tutte:
        if a.deriva_da_id is not None:
            rami[a.deriva_da_id] = rami.get(a.deriva_da_id, 0) + 1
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
        out.append({
            "id": a.voce_id, "nome": a.voce.nome, "tipo": a.sottotipo, "descrizione": a.voce.descrizione or "",
            "stato": a.voce.stato, "archiviata": a.voce.stato == "archiviata", "x_ciclo": a.voce.x_ciclo,
            "alias": alias.get(a.voce_id, []),
            "dio_id": a.dio_id, "dio": dio["name"] if dio else None,
            "dominio_id": dio.get("domain_id") if dio else None,
            "potenza_a": a.potenza_a, "potenza_b": a.potenza_b, "usa_potenza": MECH.usa_potenza(mech),
            "mech": mech, "mech_nomi": mech_con_nomi(tab, mech), "mech_testo": descrivi(tab, mech),
            "mech_versione": a.mech_versione,
            "sfere": [{"id": r.sfera_id, "codice": codici.get(r.sfera_id), "grado_richiesto": r.grado_richiesto}
                      for r in a.sfere],
            "tipi_danno": [TD.nome(tab.get("tipi_danno"), t) for t in tipi],
            "sfera_id": a.sfera_id, "sfera": codici.get(a.sfera_id) if a.sfera_id is not None else None,
            "sfera_radice_id": _radice(per_id, a).sfera_id,
            "deriva_da_id": a.deriva_da_id,
            "deriva_da": per_id[a.deriva_da_id].voce.nome if a.deriva_da_id in per_id else None,
            "rami": rami.get(a.voce_id, 0),
            "categoria_id": a.categoria_id, "categoria": nomi_cat.get(a.categoria_id) if a.categoria_id else None})
    return out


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


def per_nome(db: Session, tipo: str, nome) -> Abilita | None:
    """L'abilità di quel tipo con quel nome o alias (archiviata compresa); None se non c'è. Per ciò che arriva dalle
    API: nel programma un'abilità si indica con il suo id."""
    voce = catalogo.trova(db, "abilita", nome, tipo) if str(nome or "").strip() else None
    return db.get(Abilita, voce.id) if voce else None


def conoscenza_della_sfera(db: Session, sfera_id: int) -> Abilita | None:
    """La skill che è la conoscenza di quella sfera (D3): si cerca per `sfera_id`, mai per nome."""
    return db.scalar(select(Abilita).where(Abilita.sfera_id == sfera_id))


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


def _controlla(db: Session, a: Abilita, sfere_ids: list[int] | None) -> None:
    """Le regole di un'abilità, verificate sul suo stato finale (le stesse che il database impone, con un messaggio
    leggibile, più quelle che il database non può esprimere)."""
    tipo = a.sottotipo
    if tipo == "miracolo":
        if a.dio_id is None:
            raise AbilitaNonValida("Un miracolo ha sempre il dio che lo concede.")
        if db.get(Dio, a.dio_id) is None:
            raise AbilitaNonValida("Il dio indicato non è nel catalogo.")
        if MECH.usa_potenza(a.mech) and (a.potenza_a is None or a.potenza_b is None):
            raise AbilitaNonValida("La meccanica usa la potenza del miracolo: indica i due numeri, quanto fa senza Fede "
                                   "(a) e quanto aggiunge ogni punto di Fede (b). Non hanno un valore predefinito (D16).")
    else:
        if a.dio_id is not None:
            raise AbilitaNonValida("Solo un miracolo ha un dio.")
        if a.potenza_a is not None or a.potenza_b is not None:
            raise AbilitaNonValida("Solo un miracolo ha la potenza che dipende dalla Fede.")
    if tipo != "skill" and (a.sfera_id is not None or a.categoria_id is not None or a.deriva_da_id is not None):
        raise AbilitaNonValida("Categoria, conoscenza di una sfera e derivazione sono solo delle skill.")
    if tipo != "incantesimo" and sfere_ids:
        raise AbilitaNonValida("Solo un incantesimo ha le sue sfere.")
    if a.sfera_id is not None:
        if db.get(Sfera, a.sfera_id) is None:
            raise AbilitaNonValida("La sfera indicata non è nel catalogo.")
        if a.deriva_da_id is not None:
            raise AbilitaNonValida("Un ramo eredita la sfera dalla skill da cui deriva: non ne indica una sua.")
        altra = conoscenza_della_sfera(db, a.sfera_id)
        if altra is not None and altra.voce_id != a.voce_id:
            raise AbilitaNonValida(f"La conoscenza di quella sfera esiste già: «{altra.voce.nome}». Ce n'è una per sfera.")
    if a.categoria_id is not None and db.get(CategoriaSkill, a.categoria_id) is None:
        raise AbilitaNonValida("La categoria indicata non è nel catalogo.")
    if a.deriva_da_id is not None:
        visti, cur = {a.voce_id}, a.deriva_da_id
        while cur is not None:
            madre = db.get(Abilita, cur)
            if madre is None or madre.sottotipo != "skill":
                raise AbilitaNonValida("Un ramo deriva da una skill del catalogo.")
            if cur in visti:
                raise AbilitaNonValida("Una skill non può derivare da se stessa, nemmeno passando da altri rami.")
            visti.add(cur)
            cur = madre.deriva_da_id
    for sid in sfere_ids or []:
        if db.get(Sfera, sid) is None:
            raise AbilitaNonValida("Una delle sfere indicate non è nel catalogo.")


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


def crea(db: Session, tipo: str, nome: str, *, descrizione: str | None = None, mech: Any = None,
         dio_id: int | None = None, potenza_a: float | None = None, potenza_b: float | None = None,
         sfere: list[int] | None = None, sfera_id: int | None = None, deriva_da_id: int | None = None,
         categoria_id: int | None = None, x_ciclo: int | None = None, alias: Iterable[str] = (),
         creata_da: int | None = None) -> Abilita:
    """Nuova abilità del catalogo (voce + abilità): l'unico modo in cui una definizione nasce. `mech` è la meccanica
    come arriva da una richiesta (nomi o riferimenti: `mech_da_nomi`); `sfere` = gli id delle sfere di un
    incantesimo. Tutto il resto si indica per id."""
    if tipo not in TIPI:
        raise AbilitaNonValida(f"Tipo di abilità sconosciuto: {tipo}. Valgono: {', '.join(TIPI)}.")
    sfere_ids = _lista_sfere(sfere)
    salvata = mech_da_nomi(db, mech, tipo)
    try:
        voce = catalogo.crea(db, "abilita", nome, sottotipo=tipo, descrizione=str(descrizione or "").strip() or None,
                             creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as e:
        raise AbilitaNonValida(str(e)) from None
    catalogo.imposta_x(db, voce, _x(x_ciclo))
    a = Abilita(voce_id=voce.id, sottotipo=tipo, dio_id=_id(dio_id, "Dio"),
                potenza_a=_numero(potenza_a, "Potenza senza Fede"), potenza_b=_numero(potenza_b, "Potenza per punto di Fede"),
                mech=salvata, mech_versione=MECH_VERSIONE, sfera_id=_id(sfera_id, "Sfera"),
                deriva_da_id=_id(deriva_da_id, "Skill da cui deriva"), categoria_id=_id(categoria_id, "Categoria"),
                voce=voce)
    _controlla(db, a, sfere_ids)
    if tipo == "miracolo":
        a.mech = mech_di_miracolo(a.mech, _dominio_di(db, a.dio_id))
    db.add(a)
    db.flush()
    _imposta_sfere(a, sfere_ids)
    db.flush()
    _imposta_alias(db, voce, alias)
    return a


def modifica(db: Session, abilita_id: int, *, nome=_MANCA, descrizione=_MANCA, mech=_MANCA, dio_id=_MANCA,
             potenza_a=_MANCA, potenza_b=_MANCA, sfere=_MANCA, sfera_id=_MANCA, deriva_da_id=_MANCA,
             categoria_id=_MANCA, x_ciclo=_MANCA, alias=_MANCA) -> Abilita:
    """Cambia la definizione: vale subito per tutti quelli che la conoscono (D1). Cambiano solo i campi indicati; il
    tipo non cambia mai. L'id resta: nessun riferimento si rompe."""
    a = _esiste(db, abilita_id)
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
    sfere_ids = _lista_sfere(sfere) if sfere is not _MANCA else None
    _controlla(db, a, sfere_ids)
    if a.sottotipo == "miracolo" and (mech is not _MANCA or dio_id is not _MANCA):
        a.mech = mech_di_miracolo(a.mech, _dominio_di(db, a.dio_id))
    if sfere_ids is not None:
        _imposta_sfere(a, sfere_ids)
    db.flush()
    if alias is not _MANCA:
        _imposta_alias(db, a.voce, alias or ())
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

TIPO_FORGIA = {"skills": "skill", "spells": "incantesimo", "miracles": "miracolo"}


def da_forgia(db: Session, kind: str, entry: Mapping, *, creata_da: int | None = None) -> Abilita:
    """La definizione di catalogo di una skill, di un incantesimo o di un miracolo appena creati nella Forgia.
    La voce della Forgia indica sfere, dio e categoria come li scrive il wizard (codice della sfera, nome del dio,
    tipo della skill): diventano id qui, passando dai punti che lo fanno per ciascuno."""
    tipo = TIPO_FORGIA[kind]
    extra: dict = {}
    if tipo == "incantesimo":
        defs = sfere.definizioni(db)
        ids = []
        for x in entry.get("spheres") or []:
            codice = x.get("sphere") if isinstance(x, Mapping) else x
            s = next((d for d in defs if d["key"] == codice), None)
            if s is None:
                raise AbilitaNonValida(f"La sfera «{codice}» non è nel catalogo.")
            ids.append(s["id"])
        extra["sfere"] = ids
    elif tipo == "miracolo":
        g = next((d for d in dei.definizioni(db) if d["name"] == entry.get("god")), None)
        if g is None:
            raise AbilitaNonValida(f"Il dio «{entry.get('god')}» non è nel catalogo.")
        extra["dio_id"] = g["id"]
        extra["potenza_a"], extra["potenza_b"] = entry.get("potenza_a"), entry.get("potenza_b")
    else:
        c = categoria_per_nome(db, entry.get("type"))
        extra["categoria_id"] = c.voce_id if c is not None and c.voce.stato != "archiviata" else None
    return crea(db, tipo, entry.get("name") or "", descrizione=entry.get("effect"), mech=entry.get("mech"),
                creata_da=creata_da, **extra)


# ---------------------------------------------------------------- valori di partenza

# I miracoli di partenza (D16: uno solo, «Cura», a = 50, b = 0,1; un solo effetto: cura = 100% della potenza).
# `dio` è la chiave del dio che lo concede (app/dei.py, `Dio.chiave`): **quale dio conceda «Cura» è una regola del
# gioco non ancora decisa** (docs/migrazione/DOMANDE_IN_SOSPESO.md, «Passo 7a»), quindi è vuoto e il miracolo non
# nasce. Il giorno in cui si decide basta scrivere qui la chiave: `assicura_miracoli` lo crea al primo avvio su un DB
# nuovo, e una revisione lo scrive nei DB esistenti con gli stessi valori (contratto provato da un test).
SEED_MIRACOLI = [
    {"nome": "Cura", "dio": None, "potenza_a": 50.0, "potenza_b": 0.1,
     "descrizione": "Il dio chiude le ferite di un alleato.",
     "mech": {"v": 1, "tipo": "miracolo", "tiro_colpire": False,
              "effetti": [{"bersaglio": {"lato": "alleato"}, "azione": {"op": "cura"},
                           "formula": {"base": "potenza", "pct": 100}}]}},
]


def assicura_miracoli(db: Session, seed: Iterable[Mapping] | None = None) -> list[Abilita]:
    """Crea i miracoli di partenza che hanno un dio indicato e non esistono ancora. Uno senza dio (`dio` vuoto) si
    salta: non si inventa chi lo concede. Un dio indicato che non è nel catalogo è un errore del seed."""
    nati = []
    for s in SEED_MIRACOLI if seed is None else seed:
        if not s.get("dio") or per_nome(db, "miracolo", s["nome"]) is not None:
            continue
        g = dei.per_chiave(db, s["dio"])
        if g is None:
            raise AbilitaNonValida(f"Seed dei miracoli: il dio «{s['dio']}» di «{s['nome']}» non è nel catalogo.")
        nati.append(crea(db, "miracolo", s["nome"], descrizione=s.get("descrizione"), mech=s.get("mech"),
                         dio_id=g.voce_id, potenza_a=s.get("potenza_a"), potenza_b=s.get("potenza_b")))
    return nati


def assicura_seed(db: Session) -> None:
    """Le categorie di partenza, se l'elenco è vuoto, e la conoscenza di ogni sfera che non ce l'ha ancora (D3: ne
    esiste una per sfera). DB di sviluppo o di test appena svuotato; la revisione 0013 fa lo stesso sui DB esistenti."""
    if db.scalar(select(func.count()).select_from(CategoriaSkill)) == 0:
        for c in SEED_CATEGORIE:
            crea_categoria(db, c["nome"], descrizione=c["descrizione"], alias=c["alias"])
    assicura_conoscenze(db)
    assicura_miracoli(db)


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
