"""Forgia del Master: libreria della campagna, wizard (anteprima e salvataggio), profilo di drop, chiusura incontri.
Solo per il Master. Regole in rules.py, logica dei wizard in forge.py. La libreria (`forge_entries`) la legge e la
scrive solo app/libreria_forgia.py: qui si decide che cosa fare, lì lo si scrive."""
import copy
import random
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, object_session
from sqlalchemy.orm.attributes import flag_modified

from ..accesso import per_id
from .. import abilita, backlash, catalogo, classi, concessioni, creature, dei, elenchi, incontri, forge, gruppi, razze, regni, regole, reputazione, mech, mech_templates, oggetti, pg_abilita, risorse, rules, sfere, statistiche, status, status_istanze, tempo, tipi_danno, titoli, uso
from .. import libreria_forgia as LF
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Abilita, Campaign, Character, ForgeEntry, Npc, User  # ForgeEntry: solo come tipo
from ..png import archivio
from .. import png_nomi, preset, registro
from .. import risposte as RISP
from .. import studio_al_tavolo as SAT
from ..serialize import bearer_input, maxes_of, npc_input, npc_out, resources_of, rules_input
from . import tempo as rotte_tempo

router = APIRouter(prefix="/api/forge", tags=["forge"], dependencies=[Depends(require_master)])

Kind = Literal["skills", "classes", "races", "titles", "npcs", "encounters", "spells", "miracles", "items"]


class DraftIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Kind
    draft: dict[str, Any] = Field(default_factory=dict)


class DropProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    creatures: list[dict[str, Any]]
    kind: str | None = None
    seed: int | None = None


class DropRollIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile: dict[str, Any]
    seed: int | None = None


class AssignIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    char_id: int
    force: bool = False


class LiveIn(BaseModel):
    """`start` = «Avvia» (D234), `stop` = sospendi (D235), `next_turn` = «Turno successivo» (D237). La vita delle
    creature non è più dell'incontro: è di ogni esemplare (gesto e rettifica)."""
    model_config = ConfigDict(extra="forbid")
    action: Literal["start", "stop", "next_turn"]


class RestIn(rotte_tempo.Portatori):
    """`secondi` = quanto dura il riposo, lo indica il Master (D56); senza, vale la durata proposta dal contesto del
    riposo (un valore di partenza del catalogo: 8 ore). Chi riposa: `portatori` (PG, PNG, creature) e/o `char_ids`;
    senza nessuno dei due, i membri del gruppo (D125)."""
    secondi: int | None = Field(None, gt=0, le=rotte_tempo.MAX_SECONDI)
    # D268: falso = il riposo passa solo per chi riposa, l'orologio della campagna resta dov'è
    muove_orologio: bool = True


class CloseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["intera", "divisa"]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _chars(db: Session) -> list[Character]:
    return list(db.scalars(select(Character).order_by(Character.id)).unique())


def _char_ctx(c: Character) -> dict:
    """`sfere_gradi` = il grado del PG in ogni sfera di cui conosce la conoscenza nel catalogo (D3, SCHEMA §7): la
    Forgia lo mostra accanto al livello di lancio, solo come informazione."""
    ri = rules_input(c)
    db = object_session(c)
    return {"id": c.id, "name": c.name, "level": c.level, "classe": classi.nome_attuale(db, c),
            # D83: possiede un'abilità con il flag `incantatore`? Mai la classe, mai un nome: lo mostra il wizard
            # dell'incantesimo
            "incantatore": pg_abilita.ha_flag(db, c, abilita.FLAG_INCANTATORE), "exp_pct": c.exp_pct,
            "sfere_gradi": uso.gradi_sfere(object_session(c), c),
            "stats": ri["stats"],
            "titles": _titoli_ctx(object_session(c), c), "reputation": reputazione.per_scheda(object_session(c), c), "ri": ri,
            "derived": {d["key"]: d["value"] for d in rules.derived(ri)}}


def _titoli_ctx(db: Session, c: Character) -> list[dict]:
    """I titoli del catalogo che il PG possiede, nella forma dei wizard (passo 9)."""
    return [{"name": t["nome"], "titolo_id": t["titolo_id"], "rarity": t["rarita_nome"],
             # i bonus fissi sulle statistiche (per l'anteprima di un'evoluzione, che toglie quelli del precedente)
             "bonus": concessioni.bonus_fissi(t["concessioni"], t.get("statistiche"))}
            for t in titoli.di(db, c)]


def _titoli_catalogo(db: Session) -> list[dict]:
    return [{"name": t["nome"], "rarity": t["rarita_nome"]} for t in titoli.definizioni(db)]


def magia_ctx(db: Session) -> dict:
    """Sfere e dei del catalogo per i wizard Incantesimo e Miracolo (app/sfere.py, app/dei.py), i tipi di danno
    del catalogo per il passo Meccanica (D41) e ciò che la stima del backlash legge dai dati (D391, app/backlash.py). `status_noto` dice se un nome scritto in una meccanica è uno status del
    catalogo: chi non lo è viene rifiutato (D4: negli editor uno status si sceglie, non si scrive)."""
    tab = status.per_scontro(db)
    letta: list[dict] = []

    def _tabella() -> dict:  # i nomi di tutto il catalogo, letti solo se l'anteprima descrive una meccanica
        if not letta:
            letta.append(abilita.tabella(db, tab))
        return letta[0]
    regole_bl = backlash.regole_di(db, tab)
    return {"sfere": sfere.definizioni(db), "dei": dei.definizioni(db), "tipi_danno": tab["tipi_danno"],
            # D391: i numeri del backlash con lo status di ogni fascia (il nome, per mostrarla), e i fattori
            # situazionali: gli status e le passive del catalogo con una riga sul rischio di backlash
            "backlash_regole": regole_bl, "backlash_fonti": backlash.fonti(db),
            "backlash_fasce": {f["status_id"]: status.definizione(tab, f["status_id"]).get("nome")
                               for f in regole_bl["fasce"] if f["status_id"] is not None},
            "status_noto": lambda nome: status.risolvi(tab, nome) is not None,
            # D356, D368: la bozza indica ogni voce per id; il riepilogo dell'anteprima la mostra con il nome
            "con_nomi": lambda m: abilita.mech_con_nomi(_tabella(), m)}


def oggetti_ctx(db: Session) -> dict:
    """Ciò che il wizard Oggetto controlla (app/forge.py, `item_check`): le categorie per id (archiviata o no), le
    statistiche per id, gli slot del vocabolario chiuso, i nomi e gli altri nomi già usati da un oggetto del catalogo
    (forma di confronto), i limiti del dare (app/oggetti.py)."""
    defs = oggetti.definizioni(db)
    return {"categorie": {c["id"]: c["archiviata"] for c in oggetti.categorie(db)},
            "statistiche": {s["id"]: s["codice"] for s in statistiche.definizioni(db) if not s["archiviata"]},
            "slot": [s["key"] for s in rules.slots()], "presi": sorted({catalogo.norm(n) for d in defs for n in (d["nome"], *d["alias"])}),
            "quantita_max": oggetti.QUANTITA_MAX, "copie_max": oggetti.COPIE_MAX,
            # D553: gli oggetti che il bottino di un incontro può indicare (non archiviati), per id
            "nomi": {d["id"]: d["nome"] for d in defs if not d["archiviata"]}}


def _png_potenza(db: Session):
    """D512: per id, un PNG dell'archivio come lo conta la stima dell'incontro (`rules.potenza_png`), con il nome che
    vede il Master (`png_nomi`: «Merren (Merrow)»); None se non c'è. Si legge solo il PNG che la bozza indica, e
    senza scrivere (`npc_input`, non `bearer_input`: l'anteprima non fa vivere il tempo pigro)."""
    nomi: list[png_nomi.Nomi] = []

    def potenza(i: int) -> dict | None:
        n = per_id(db, Npc, i)
        if n is None:
            return None
        if not nomi:
            nomi.append(png_nomi.Nomi(db, master=True))
        lv = int(n.level or 0)
        return {"name": nomi[0](n), "level": lv, **rules.potenza_png(npc_input(n), lv)}
    return potenza


def _ctx(db: Session, *, nomi_catalogo: bool = True) -> dict:
    """Il contesto dei wizard (app/forge.py). `library` = le voci come si mostrano (con i nomi letti ora dal catalogo);
    `categorie_skill` = le categorie delle skill, `elenchi` = gli elenchi del mondo (D535), per id."""
    return {"chars": [_char_ctx(c) for c in _chars(db)], "library": LF.per_contesto(db),
            "npc_names": sorted(archivio.nomi_usati(db)),
            # D515: il wizard PNG compone dai preset del catalogo (letti solo se serve)
            "png_catalogo": lambda: preset.per_motore(db),
            "stat_catalog": statistiche.mappa(db), "risorse": risorse.definizioni(db),
            "categorie_skill": LF.categorie_del_wizard(db), "elenchi": elenchi.per_forgia(db),
            "titoli_catalogo": _titoli_catalogo(db),
            # D68: una riga di creature di un incontro è completata dal Bestiario (specie per id, livello e rarità
            # proposti); un id che non è di una specie si ignora e conta il nome
            "riga_creatura": lambda riga: creature.riga_incontro(db, riga, rigida=False),
            # D512: i PNG dell'archivio dell'incontro, per la stima della difficoltà
            "png_potenza": _png_potenza(db),
            # passo 11: le classi fra cui il wizard sceglie la classe di provenienza, e i nomi già presi nei due
            # cataloghi (due classi, o due razze, non hanno lo stesso nome)
            "classi_catalogo": classi.nomi(db), "classi_presi": classi.nomi_presi(db), "razze_presi": razze.nomi_presi(db),
            "nomi_catalogo": abilita.nomi_presi(db) if nomi_catalogo else {}, "oggetti": oggetti_ctx(db), **magia_ctx(db),
            "regole_exp": regole.exp(db)}  # D408: i numeri dell'EXP sono regole


def entry_out(db: Session, e: ForgeEntry) -> dict:
    """Una voce come esce dalle API: con i nomi letti adesso dal catalogo (`libreria_forgia.esposta`)."""
    return LF.esposte(db, [e])[0]


def _rng(seed: int | None) -> random.Random:
    return random.Random(seed) if seed is not None else random.SystemRandom()


def _set_json(obj: Any, field: str, value: Any) -> None:
    setattr(obj, field, value)
    flag_modified(obj, field)


def concedibili_forgia(db: Session) -> dict:
    """Da dove i wizard Classe, Razza e Titolo scelgono ciò che la voce concede (D357): le abilità e gli oggetti del
    catalogo (`concessioni.per_editor`), più la categoria delle lingue (D60, «Lingua») e le skill che vi stanno."""
    cat = concessioni.per_editor(db)
    lingua = abilita.categoria_per_nome(db, "Lingua")
    lid = lingua.voce_id if lingua is not None and lingua.voce.stato != "archiviata" else None
    lingue = set(db.scalars(select(Abilita.voce_id).where(Abilita.categoria_id == lid))) if lid is not None else set()
    return {"abilita": [{**a, "lingua": a["id"] in lingue} for a in cat["abilita"]], "oggetti": cat["oggetti"],
            "lingua": lid}


@router.get("/meta", responses=RISP.forma(RISP.ForgeMeta))
def meta(db: Session = Depends(get_db)):
    """Opzioni dei wizard: costanti della Forgia, PG, contenuti già creati, regni e classi base."""
    chars = _chars(db)
    nomi_classe = classi.nomi_attuali(db)
    lib = LF.per_contesto(db)
    ctx_like = {"chars": [{"titles": _titoli_ctx(db, c)} for c in chars], "library": {"titles": lib["titles"]},
                "titoli_catalogo": _titoli_catalogo(db)}
    stats = statistiche.elenco(db)  # le quattro di sistema più tutte le emergenti del catalogo (D9)
    tab = status.per_scontro(db)

    def flag_di(rif) -> list[str]:  # i flag che il catalogo dà allo status scritto in un modello (nome → id → flag)
        return status.definizione(tab, status.risolvi(tab, rif)).get("flags") or []
    codes = [s["code"] for s in stats]
    return {
        **rules.forge_config(stats, sfere.per_forgia(db), dei.pubblici(dei.definizioni(db))),
        # D535: le categorie delle skill e gli elenchi del mondo, per id
        "categorie_skill": [{k: c[k] for k in ("id", "nome", "primo_grado", "nomi")} for c in LF.categorie_del_wizard(db)],
        "elenchi": elenchi.per_forgia(db),
        "kinds": [{"key": k, "label": v} for k, v in forge.KIND_LABEL.items()],
        "steps": {k: list(w["steps"]) for k, w in forge.WIZARDS.items()},
        # D68: ciò che ogni specie del Bestiario propone a una riga di creature di un incontro
        "bestiario": creature.per_incontro(db),
        "rarities": [{"name": r["name"], "key": rules.rarity_key(r["name"]), "chiave": r["key"], "grade": r["grade"],
                      "weapon_base": list(r["weapon_base"])} for r in rules.rarity_scale()],
        "roman": list(rules.ROMAN), "grades": list(rules.GRADES),
        "stat_codes": codes,
        "characters": [{"id": c.id, "name": c.name, "level": c.level, "classe": nomi_classe.get(c.id, ""),
                        "exp_pct": rules.clean(rules.num(c.exp_pct))} for c in chars],
        # D502: i PG del gruppo (o quelli al tavolo, D406), per «Tutto il gruppo» del wizard Incontro; mai tutti i PG
        "gruppo": [p.id for p in gruppi.proposti_portatori(db) if isinstance(p, Character)],
        # D512: i PNG dell'archivio fra cui il wizard Incontro sceglie, per id; `nome` come lo vede il Master
        # («Merren (Merrow)», png_nomi), `alias` per la ricerca
        "png": _png_meta(db),
        "known_titles": forge.known_titles(ctx_like),
        "classes": classi.nomi(db),  # dal catalogo (passo 11): non più l'elenco del programma
        "races": razze.nomi(db),
        "kingdoms": regni.nomi(db),  # D289: i regni del catalogo (le bozze tengono il nome: sono testi)
        "session": LF.sessione(db),
        "assignable": list(forge.ASSIGNABLE),
        # D357: ciò che i wizard Classe, Razza e Titolo concedono si sceglie dal catalogo, per id (abilità e oggetti);
        # le lingue sono le skill della categoria «Lingua» (`lingua`: il suo id, None se non c'è)
        "concedibili": concedibili_forgia(db),
        # il wizard Oggetto (pacchetto C): categorie, slot e statistiche fra cui sceglie, per id
        "oggetti": {"categorie": [{k: c[k] for k in ("id", "nome", "genitori", "archiviata")} for c in oggetti.categorie(db)],
                    "slot": rules.slots(),
                    "statistiche": [{"id": x["id"], "codice": x["codice"], "nome": x["nome"]}
                                    for x in statistiche.definizioni(db) if not x["archiviata"]],
                    "quantita_max": oggetti.QUANTITA_MAX, "copie_max": oggetti.COPIE_MAX},
        "mech": {**mech.vocabulary({r["codice"]: r["codice"] for r in risorse.definizioni(db) if not r["archiviata"]},
                                   tipi_danno.scelte(status.tipi_danno(db))),
                 # D368: ogni voce che una meccanica indica, per riferimento (la chiave), con nome e altri nomi
                 "voci": abilita.voci_editor(db),
                 "status": status.per_forgia(db), "templates": _modelli_per_id(tab, mech_templates.templates(flag_di))},
    }


def _png_meta(db: Session) -> list[dict]:
    nomi = png_nomi.Nomi(db, master=True)
    out = []
    for n in db.scalars(select(Npc).order_by(Npc.id)):
        tutti = nomi.noti(n)
        out.append({"id": n.id, "nome": nomi(n), "alias": tutti[1:], "level": int(n.level or 0)})
    return out


def _modelli_per_id(tab, modelli: list[dict]) -> list[dict]:
    """I modelli della galleria con gli status per id (D1, D4, D356): l'editor delle meccaniche sceglie gli status per
    id; i modelli li scrivono con il nome di partenza, che diventa il riferimento dello status del catalogo (un nome
    che non c'è resta, e l'editor lo segna)."""
    return [{**t, "mech": abilita.status_per_riferimento(tab, t["mech"]),
             "miracolo": ({**t["miracolo"], "mech": abilita.status_per_riferimento(tab, t["miracolo"]["mech"])}
                          if t.get("miracolo") else t.get("miracolo"))} for t in modelli]


@router.get("/library", responses=RISP.forma(list[RISP.ForgeEntry]))
def library(kind: Kind | None = None, db: Session = Depends(get_db)):
    return LF.esposte(db, LF.voci(db, kind))


@router.post("/preview", responses=RISP.forma(RISP.ForgePreview))
def preview(data: DraftIn, db: Session = Depends(get_db)):
    """Validazione per passo e valori calcolati della bozza (non salva niente)."""
    return forge.preview(data.kind, data.draft, _ctx(db))


@router.post("/entries", status_code=201, responses=RISP.forma(RISP.ForgeEntriesNuovoEsito, 201))
def create_entry(data: DraftIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Salva la bozza nella libreria; se il wizard assegna a un PG (skill, titolo, incantesimo, miracolo) lo modifica.
    Una skill, un incantesimo o un miracolo diventano anche una **definizione del catalogo delle abilità** (passo 7a,
    app/abilita.py): la voce della libreria ne porta l'id in `abilita_id`. Un nome già nel catalogo per quel tipo
    ferma il wizard al passo del nome (D34). Assegnarla a un PG vuol dire dargli quella definizione (passo 7b,
    app/pg_abilita.py): nasce la sua istanza al Grado I, e sulla scheda non si scrive più nessuna copia."""
    return salva_voce(db, data, user)


def salva_voce(db: Session, data: DraftIn, user: User, *, riusa: bool = False) -> dict:
    """Il salvataggio di `POST /api/forge/entries`. `riusa` (richieste di incantesimo approvate): se nel catalogo
    delle abilità c'è già una definizione di quel tipo con quel nome non è un errore, e la voce indica quella.
    Decide che cosa nasce (la definizione del catalogo, l'istanza del PG, il PNG); la voce la scrive
    `libreria_forgia.crea`, con gli id di ciò che è nato."""
    ctx = _ctx(db, nomi_catalogo=not riusa)
    entry, err = forge.build(data.kind, data.draft, ctx)
    if entry is None:
        raise HTTPException(422, err)
    messages = [f"{forge.KIND_ONE[data.kind]}: «{entry['name']}» {'aggiunta' if data.kind in forge.KIND_FEMININE else 'aggiunto'} alla libreria."]
    definizione = None
    if data.kind in abilita.TIPO_FORGIA:
        # `riusa`: il nome arriva dalla bozza della richiesta e diventa una definizione nel punto che lo fa (`per_nome`)
        definizione = abilita.per_nome(db, abilita.TIPO_FORGIA[data.kind], entry["name"]) if riusa else None
        if definizione is not None:
            messages.append(f"«{definizione.voce.nome}» era già nel catalogo delle abilità: la definizione resta quella.")
        else:
            try:
                definizione = abilita.da_forgia(db, data.kind, entry, creata_da=user.id)
            except abilita.AbilitaNonValida as ex:
                raise HTTPException(422, f"Catalogo delle abilità: {ex}") from None
            messages.append(f"«{entry['name']}» è nel catalogo delle abilità (Mondo → Abilità).")
    titolo = None
    if data.kind == LF.TITOLI:
        # passo 9: il titolo nasce nel catalogo dei titoli, con i bonus come modificatori (D18, D25)
        try:
            titolo, note = titoli.da_forgia(db, entry, creata_da=user.id)
        except titoli.TitoloNonValido as ex:
            raise HTTPException(422, f"Catalogo dei titoli: {ex}") from None
        messages += [f"«{titolo.voce.nome}» è nel catalogo dei titoli (Mondo → Catalogo → Titoli).", *note]
    classe = razza = None
    if data.kind == LF.CLASSI:
        # passo 11: la classe nasce nel catalogo delle classi; la classe di provenienza diventa la madre, per id
        try:
            classe, note = classi.da_forgia(db, entry, creata_da=user.id)
        except classi.ClasseNonValida as ex:
            raise HTTPException(422, f"Catalogo delle classi: {ex}") from None
        messages += [f"«{classe.voce.nome}» è nel catalogo delle classi (Mondo → Catalogo → Classi).", *note]
    if data.kind == LF.RAZZE:
        # passo 11: la razza nasce nel catalogo delle razze, con i modificatori come righe `somma` (D25)
        try:
            razza, note = razze.da_forgia(db, entry, creata_da=user.id)
        except razze.RazzaNonValida as ex:
            raise HTTPException(422, f"Catalogo delle razze: {ex}") from None
        messages += [f"«{razza.voce.nome}» è nel catalogo delle razze (Mondo → Catalogo → Razze).", *note]
    target = entry.get("assignedTo")
    c = None
    if target and (definizione is not None or titolo is not None):
        c = db.get(Character, target)
        if c is None:
            raise HTTPException(404, "Personaggio non trovato.")
        messages += (_dai(db, c, data.kind, definizione, entry) if definizione is not None
                     else _dai_titolo(db, c, titolo, entry, user))
    oggetto = None
    if data.kind == LF.OGGETTI:
        # oggetti, pacchetto C: la definizione nasce nel catalogo degli oggetti (D6, D163); la voce la indica per id
        campi = entry.pop("oggetto")
        try:
            oggetto = oggetti.crea(db, campi.pop("nome"), **campi, creata_da=user.id)
        except (oggetti.OggettoNonValido, catalogo.VoceNonValida) as ex:
            raise HTTPException(422, f"Catalogo degli oggetti: {ex}") from None
        entry["oggetto_id"] = oggetto.voce_id
        messages.append(f"«{oggetto.voce.nome}» è nel catalogo degli oggetti (Mondo → Catalogo → Oggetti).")
        if target:
            c = db.get(Character, target)
            if c is None:
                raise HTTPException(404, "Personaggio non trovato.")
            try:
                oggetti.dai(db, c, oggetto.voce_id, entry.get("qty") or 1,
                            causa=registro.Causa("forgia", autore_id=user.id))  # D609
            except oggetti.OggettoNonValido as ex:
                raise HTTPException(422, str(ex)) from None
            messages.append(f"{c.name} riceve «{oggetto.voce.nome}» ×{entry.get('qty') or 1}.")
    npc_id = None
    if data.kind == "npcs":
        n = entry["npc"]
        try:
            npc = archivio.salva(db, {k: v for k, v in n.items() if k not in ("note", "secret")})
        except archivio.PngNonValido as ex:
            raise HTTPException(422, str(ex)) from None
        npc.note, npc.secret = n["note"], n["secret"]
        npc.last = f"Sessione {LF.sessione(db)} — creato nella Forgia del Master."
        db.flush()
        npc_id = npc.id
        entry["npc"]["id"] = npc.id
        messages.append(f"«{n['nome']}» aggiunto all'archivio PNG (Mondo → PNG).")
    try:
        e = LF.crea(db, data.kind, entry, abilita_id=definizione.voce_id if definizione is not None else None,
                    titolo_id=titolo.voce_id if titolo is not None else None,
                    classe_id=classe.voce_id if classe is not None else None,
                    razza_id=razza.voce_id if razza is not None else None, assegnata_a=c, npc_id=npc_id, messaggi=messages)
    except LF.VoceNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    db.refresh(e)
    return {"entry": entry_out(db, e), "messages": messages}


@router.put("/entries/{entry_id}", responses=RISP.forma(RISP.ForgeEntriesNuovoEsito))
def update_entry(entry_id: int, data: DraftIn, db: Session = Depends(get_db)):
    """D502: «Apri / Modifica» della libreria. Riscrive la voce con la bozza del wizard, validata e costruita come in
    `POST /entries` (`forge.build`); l'id resta, e resta la storia della voce (eventi e assegnazioni). Si riscrivono
    gli incontri (`libreria_forgia.MODIFICABILI`): le altre voci indicano una definizione di un catalogo, che si
    modifica dal suo editor. Un incontro chiuso, in corso o già avviato una volta (ha i suoi esemplari, con le loro
    ferite) non si riscrive: le sue righe di creature sono già al tavolo, e riscriverle le staccherebbe da ciò che
    combatte. Il tipo non cambia."""
    e = _entry(db, entry_id)
    if data.kind != e.kind:
        raise HTTPException(422, "Il tipo della voce non cambia: crea una voce nuova.")
    if e.kind not in LF.MODIFICABILI:
        raise HTTPException(422, "Questa voce si modifica dal suo catalogo (Mondo → Catalogo), non dalla Forgia.")
    if e.closed:
        raise HTTPException(409, "Incontro già chiuso: non si modifica più.")
    if incontri.in_corso(e) or _live(e) or incontri.esemplari(db, e):
        raise HTTPException(409, "L'incontro è già stato avviato: le sue creature sono al tavolo e non si riscrive. "
                                 "Crea un incontro nuovo.")
    entry, err = forge.build(data.kind, data.draft, _ctx(db))
    if entry is None:
        raise HTTPException(422, err)
    messages = [f"{forge.KIND_ONE[data.kind]}: «{entry['name']}» "
                f"{'modificata' if data.kind in forge.KIND_FEMININE else 'modificato'} nella libreria."]
    try:
        LF.aggiorna(db, e, entry, messages[0])
    except LF.VoceNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    db.refresh(e)
    return {"entry": entry_out(db, e), "messages": messages}


@router.delete("/entries/{entry_id}", status_code=204)
def delete_entry(entry_id: int, db: Session = Depends(get_db)):
    """Toglie la voce dalla libreria. Non annulla le assegnazioni già fatte ai PG né cancella il PNG creato, e non
    tocca il catalogo delle abilità: la definizione resta (si archivia dal suo editor)."""
    LF.elimina(db, _entry(db, entry_id))
    db.commit()
    return Response(status_code=204)


@router.post("/drop-profile", responses=RISP.forma(RISP.DropProfile))
def drop_profile(data: DropProfileIn, db: Session = Depends(get_db)):
    """Profilo di drop generato al momento (tabella d100) per le creature indicate."""
    cs = forge.valid_creatures({"creatures": data.creatures})
    if not cs:
        raise HTTPException(422, "Servono creature valide (nome, livello 1–999, numero 1–99) per il profilo di drop.")
    if data.kind is not None and data.kind not in [k["name"] for k in rules.drop_kinds()]:
        raise HTTPException(422, f"Tipo di profilo sconosciuto: {data.kind}.")
    return rules.make_drop_profile(cs, _rng(data.seed), data.kind, elenchi.attive(db, "categoria_bottino"))


@router.post("/drop-roll", responses=RISP.forma(RISP.ForgeDropRollNuovoEsito))
def drop_roll(data: DropRollIn):
    """«Tira il bottino»: tira i d100 del profilo e scrive il risultato, che il Master può correggere."""
    rows = data.profile.get("rows")
    if not isinstance(rows, list) or not rows:
        raise HTTPException(422, "Profilo di drop non valido: manca la tabella d100.")
    return rules.roll_drop(data.profile, _rng(data.seed))


# D528: con che percentuale del Grado I nasce ciò che la Forgia assegna (nel seme 0 una skill, 1 il resto)
_PCT_INIZIALE = {"skills": "skill_progresso_iniziale", "spells": "incantesimo_progresso_iniziale",
                 "miracles": "miracolo_progresso_iniziale"}


def _dai(db: Session, c: Character, kind: str, definizione, entry: dict) -> list[str]:
    """Dà al PG la definizione del catalogo di una skill, di un incantesimo o di un miracolo: nasce la sua istanza al
    Grado I (passo 7b) e sulla scheda non si scrive nessuna copia."""
    pct = regole.valore(db, _PCT_INIZIALE[kind])
    try:
        pg_abilita.dai(db, c, definizione.voce_id, pct=pct)
    except pg_abilita.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    if kind == "spells":
        return [f"Aggiunto al grimorio di {c.name}: Grado I · {rules.fmt_n(pct)}%."]
    if kind == "miracles":
        return [f"Assegnato a {c.name}: Grado I · {rules.fmt_n(pct)}%."]
    return [f"{c.name}: nuova skill{' attiva' if entry.get('mode') == 'attiva' else ''} «{definizione.voce.nome}», Grado I · {rules.fmt_n(pct)}%."]


def _dai_titolo(db: Session, c: Character, titolo, entry: dict, user: User) -> list[str]:
    """Dà al PG il titolo del catalogo (passo 9). Se il wizard dice che evolve da un titolo che il PG possiede
    (`prev`, scelto per nome nel wizard: diventa un titolo qui, con `titoli.per_nome`), quello si toglie prima."""
    msgs = []
    prev = titoli.per_nome(db, entry.get("prev")) if entry.get("prev") else None
    try:
        if prev is not None and prev.voce_id != titolo.voce_id and titoli.possiede(db, c, prev.voce_id) is not None:
            msgs += [f"Sostituisce «{prev.voce.nome}»: i suoi bonus non valgono più.", *titoli.togli(db, c, prev.voce_id)]
        _, note = titoli.dai(db, c, titolo.voce_id, applicata_da=user.id)
    except titoli.TitoloNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    return [f"{c.name}: nuovo titolo «{titolo.voce.nome}»"
            + (f" ({rules.rarita_nome(titolo.rarita)})." if titolo.rarita else "."), *msgs, *note]


def _entry(db: Session, entry_id: int) -> ForgeEntry:
    e = LF.voce(db, entry_id)
    if e is None:
        raise HTTPException(404, "Voce della libreria non trovata.")
    return e


def _char(db: Session, char_id: int) -> Character:
    c = per_id(db, Character, char_id)
    if c is None:
        raise HTTPException(404, "Personaggio non trovato.")
    return c


@router.get("/entries/{entry_id}/assign-preview", responses=RISP.forma(RISP.AssignPreview))
def assign_preview(entry_id: int, char_id: int, db: Session = Depends(get_db)):
    """Cosa succede assegnando la voce al PG: errore bloccante, avvisi (servono `force`), variazioni dei titoli,
    requisiti degli oggetti non soddisfatti."""
    e = _entry(db, entry_id)
    if e.kind not in forge.ASSIGNABLE:
        raise HTTPException(422, "Questo tipo di voce non si assegna a un PG.")
    return _anteprima(db, e, _char(db, char_id))


def _anteprima(db: Session, e: ForgeEntry, c: Character) -> dict:
    """L'esito dell'assegnazione. Per skill, incantesimi e miracoli conta se il PG conosce già la definizione del
    catalogo (per id): le abilità con lo stesso nome scritte sulla scheda prima del catalogo non contano (D59)."""
    a = LF.definizione(db, e)  # senza crearla: per una voce scritta prima del catalogo può non esserci ancora
    conosce = a is not None and pg_abilita.conosce(db, c, a.voce_id) is not None
    pv = forge.assign_preview(e.kind, LF.dati(e, LF.catalogo_per(db, [e])), _char_ctx(c), conosce=conosce)
    t, _ = LF.titolo(db, e)
    if t is not None and not pv["error"]:
        if titoli.possiede(db, c, t.voce_id) is not None:
            pv["error"] = f"{c.name} ha già il titolo «{t.voce.nome}»."
        elif t.unico and any(x["id"] != c.id for x in titoli.possessori(db, t.voce_id)):
            pv["error"] = f"«{t.voce.nome}» è un titolo unico e ha già un possessore."
    return pv


@router.post("/entries/{entry_id}/assign", responses=RISP.forma(RISP.ForgeEntriesNuovoEsito))
def assign_entry(entry_id: int, data: AssignIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Assegna a un PG una voce già salvata (titolo, oggetto, skill, incantesimo, miracolo) con le regole del wizard:
    i bonus dei titoli vanno nella colonna «Titoli» e l'evoluzione sostituisce il precedente; l'oggetto va nella borsa.
    Una skill, un incantesimo o un miracolo: il PG riceve la definizione del catalogo al Grado I (passo 7b); una voce
    salvata prima che esistesse il catalogo ci entra adesso."""
    e = _entry(db, entry_id)
    if e.kind not in forge.ASSIGNABLE:
        raise HTTPException(422, "Questo tipo di voce non si assegna a un PG.")
    c = _char(db, data.char_id)
    pv = _anteprima(db, e, c)
    if pv["error"]:
        raise HTTPException(422, pv["error"])
    if pv["issues"] and not data.force:
        raise HTTPException(422, f"{pv['issues'][0]}: conferma per forzare l'assegnazione.")
    campi = None
    if e.kind in abilita.TIPO_FORGIA:
        try:  # la definizione che la voce indica; una voce scritta prima del catalogo ci entra adesso
            definizione = LF.definizione(db, e, creata_da=user.id)
        except LF.VoceNonValida as ex:
            raise HTTPException(422, str(ex)) from None
        messages = _dai(db, c, e.kind, definizione, e.data or {})
    elif e.kind == LF.TITOLI:
        try:  # il titolo del catalogo che la voce indica; una voce scritta prima del catalogo ci entra adesso
            t, note = LF.titolo(db, e, creata_da=user.id)
        except LF.VoceNonValida as ex:
            raise HTTPException(422, str(ex)) from None
        messages = _dai_titolo(db, c, t, e.data or {}, user) + note
    else:  # pragma: no cover: ASSIGNABLE contiene solo titoli e abilità
        raise HTTPException(422, "Questo tipo di voce non si assegna a un PG.")
    LF.assegna(db, e, c, forzata=bool(pv["issues"]), messaggio=messages[0], campi=campi)
    db.commit()
    db.refresh(e)
    return {"entry": entry_out(db, e), "messages": messages}


@router.post("/party/rest", responses=RISP.forma(RISP.RestEsito))
def party_rest(data: RestIn, db: Session = Depends(get_db)):
    """Riposo del gruppo (D56): **fa passare il tempo** per i portatori scelti (senza indicarli, i membri del gruppo,
    PG, PNG ed esemplari di creature: D15, D29, D125; tutti i PG se nessun gruppo ha membri; D406: se la sessione dice
    chi è al tavolo, solo i PG presenti e gli altri membri che non sono pet di un assente), nel contesto del riposo e per la durata indicata dal Master. È costruito su due cose che esistono già, senza regole proprie:
    1. `tempo.avanza_tempo` nel contesto con il flag `riposo`: le risorse si rigenerano con le regole di quel contesto
       (dati del catalogo), le durate degli status scalano e a zero scadono, danni e cure a turno agiscono, le
       ricariche della plancia scalano;
    2. poi `status_istanze.dopo_riposo` toglie, con `rimuovi`, gli status la cui definizione ha il flag
       `rimosso_dal_riposo`. Gli altri restano: un PG avvelenato resta avvelenato, se il Veleno non è scaduto.
    Non riporta più le risorse al massimo per conto suo e non svuota le ricariche: ci pensa il tempo, con le regole
    del contesto (i valori di partenza danno tutto al massimo in 8 ore). Il turno della plancia torna a 1 e l'esito
    della morte sparisce, come prima. Una riga nel registro del combattimento di ognuno. L'orologio della campagna
    avanza della durata del riposo, a meno che il Master non scelga di farlo passare solo per chi riposa
    (`muove_orologio` falso, D268).
    Ritorna {rested: [{id, name}], secondi, contesto: {id, nome}, personaggi: [come `POST /api/tempo/avanza`, più
    `tolti`: i nomi degli status tolti dal riposo]}."""
    # D125: senza indicarli riposano i membri del gruppo (PG, PNG, creature: D15, D29); tutti i PG se non c'è un gruppo
    if data.char_ids is not None or data.portatori is not None:
        chars = rotte_tempo.portatori_di(db, data.chiavi())
    else:
        chars = gruppi.proposti_portatori(db) or _chars(db)
    ctx = risorse.contesto_riposo(db)
    if ctx is None:
        raise HTTPException(409, "Nel catalogo non c'è un contesto per il riposo: usa «Il tempo passa» e scegli tu "
                                 "il contesto.")
    secondi = data.secondi or ctx["secondi"]
    try:
        esiti, passati, fermata = SAT.passa(db, chars, secondi, ctx["id"])  # D719
        if data.muove_orologio:  # D261: il riposo è tempo del tavolo; D268: il Master può fermare il mondo
            tempo.avanza_orologio(db, passati)
    except tempo.TempoNonValido as e:
        raise HTTPException(422, str(e)) from None
    personaggi = []
    for e in esiti:
        c = e["portatore"]
        tolti = status_istanze.dopo_riposo(db, c) if fermata is None else []  # interrotto: non è stato un riposo
        visti = [x["nome"] for x in tolti if not x["nascosto"]]  # il registro lo legge anche il giocatore (D53)
        voce = rotte_tempo.racconta(e, f"Riposo di {rotte_tempo.durata(passati)}",
                                    ["tolti dal riposo: " + ", ".join(visti)] if visti else None, sempre=True)
        if isinstance(c, Character):  # la plancia e l'esito della morte sono di un PG
            c.combat = {**(c.combat or {}), "turn": 1}
            c.death = None  # l'esito della morte resta visibile solo fino all'azione successiva
        personaggi.append({**voce, "tolti": [x["nome"] for x in tolti]})
    db.commit()
    return {"rested": [{"tipo": p["tipo"], "id": p["id"], "name": p["name"]} for p in personaggi], "secondi": passati, "fermata": fermata,
            "contesto": {"id": ctx["id"], "nome": ctx["nome"]}, "personaggi": personaggi}


def _live(e: ForgeEntry) -> dict:
    return dict((e.data or {}).get("live") or {})


def _creature_rows(e: ForgeEntry) -> list[dict]:
    return [{"name": c.get("name"), "count": c.get("count", 1), "rarity": rules.rarity_info(c.get("rarity"))["name"],
             "level": c.get("level")}
            for c in (e.data or {}).get("creatures") or []]


def _esemplare_out(x) -> dict:
    """Un esemplare dell'incontro per la plancia: la vita e le risorse per id del catalogo (per la rettifica, D225)."""
    ri = bearer_input(x)
    mx, val = rules.resource_maxes(ri), rules.resource_values(ri)
    return {"id": x.id, "nome": creature.nome_di(x), "specie": x.creatura.voce.nome, "livello": x.livello,
            "viva": bool(x.viva), "hp": rules.clean(rules.num(val.get("hp"))), "hp_max": rules.clean(rules.num(mx.get("hp"))),
            "risorse": [{"id": r["id"], "codice": r["codice"], "cur": rules.clean(rules.num(val.get(r["code"]))),
                         "max": rules.clean(rules.num(mx.get(r["code"])))} for r in ri.get("risorse") or []]}


@router.post("/encounters/{entry_id}/live", responses=RISP.forma(RISP.ForgeEncountersLiveNuovoEsito))
def encounter_live(entry_id: int, data: LiveIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """L'incontro al tavolo (D234–D237): «Avvia» (uno alla volta; la prima volta nasce un esemplare per creatura),
    sospensione (gli esemplari lasciano il tavolo e tornano alla ripresa con le stesse ferite), «Turno successivo»
    (passano 6 secondi per i PG del gruppo e gli esemplari: `personaggi`, come `POST /api/tempo/avanza`)."""
    e = _encounter(db, entry_id)
    if e.closed:
        raise HTTPException(409, "Incontro già chiuso.")
    personaggi: list[dict] = []
    try:
        if data.action == "start":
            text = incontri.avvia(db, e, user.id)
        elif not incontri.in_corso(e):
            raise HTTPException(409, "L'incontro non è in corso: avvialo prima.")
        elif data.action == "stop":
            LF.imposta_live(db, e, {**_live(e), "active": False})
            text = f"Incontro «{e.name}» sospeso al turno {_live(e).get('turn', 1)}."
            LF.evento(db, e, text)
        else:
            turno, esiti = incontri.turno_successivo(db, e)
            text = f"«{e.name}»: turno {turno}."
            personaggi = [rotte_tempo.racconta(x, f"Turno {turno} di «{e.name}»") for x in esiti]
            LF.evento(db, e, text)
    except incontri.IncontroNonValido as ex:
        raise HTTPException(409, str(ex)) from None
    except tempo.TempoNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    db.refresh(e)
    return {"entry": entry_out(db, e), "message": text, "personaggi": personaggi}


@router.get("/board", responses=RISP.forma(RISP.Board))
def board(db: Session = Depends(get_db)):
    """Tutto ciò che serve alla plancia di comando del Master in una chiamata."""
    camp = db.scalar(select(Campaign).order_by(Campaign.id))
    session = camp.session if camp else 1
    party = []
    nomi_classe = classi.nomi_attuali(db)
    from .. import sessioni  # import locale: D406, chi è al tavolo
    al_tavolo = sessioni.presenza(db)
    for c in _chars(db):
        ri = rules_input(c)
        mx = maxes_of(ri)
        party.append({"id": c.id, "name": c.name, "classe": nomi_classe.get(c.id, ""), "owner_name": c.owner.display_name if c.owner else "",
                      "level": c.level, "exp_pct": rules.clean(rules.num(c.exp_pct)), "power_rank": rules.power_rank(c.level),
                      "presente": al_tavolo is None or c.id in al_tavolo,
                      "resources": rules.clamp_resources(resources_of(ri), mx), "maxes": mx, "dead": bool(c.death),
                      # D225: le risorse per id del catalogo, per la rettifica del Master
                      "risorse": [{"id": r["id"], "codice": r["codice"], "cur": rules.clean(rules.num(resources_of(ri).get(r["code"]))),
                                  "max": rules.clean(rules.num(mx.get(r["code"])))} for r in ri.get("risorse") or []],
                      # gli status addosso (D52), anche quelli nascosti al giocatore: la plancia è del Master
                      "status": [{k: x[k] for k in ("id", "nome", "polarita", "durata_s", "turni", "stack", "visibile")}
                                 for x in status_istanze.di(db, c, nascosti=True)]})
    entries = LF.voci(db)
    cat = LF.catalogo_per(db, entries)
    encounters = []
    for e in entries:
        if e.kind != "encounters" or e.closed:
            continue
        # D234: la vita è di ogni esemplare nato all'«Avvia» (prima dell'«Avvia» non ce ne sono)
        encounters.append({**LF.esposta(e, cat), "live": _live(e), "creatures": _creature_rows(e),
                           "esemplari": [_esemplare_out(x) for x in incontri.esemplari(db, e)]})
    log = sorted(((ev, e) for e in entries for ev in (e.data or {}).get("events") or [] if ev.get("session") == session),
                 key=lambda x: x[0].get("at") or "", reverse=True)[:20]
    return {
        "campaign": {"name": camp.name, "session": session, "master_name": camp.master_name} if camp else None,
        "party": party,
        "npcs": [npc_out(n) for n in db.scalars(select(Npc).order_by(Npc.id))],
        "encounters": encounters,
        "active_encounter_id": next((x["id"] for x in encounters if x["live"].get("active")), None),
        "library": [LF.esposta(e, cat) for e in entries if e.kind in forge.ASSIGNABLE],
        "counts": {k: sum(1 for e in entries if e.kind == k) for k in forge.KINDS},
        "log": [{"at": ev.get("at"), "text": ev.get("text"), "entry_id": e.id, "kind": e.kind} for ev, e in log],
    }


def _encounter(db: Session, entry_id: int) -> ForgeEntry:
    e = LF.voce(db, entry_id, "encounters")
    if e is None:
        raise HTTPException(404, "Incontro non trovato.")
    return e


def _exp_rows(db: Session, e: ForgeEntry, mode: str) -> list[dict]:
    """EXP di ogni PG che partecipa, ricalcolata sul suo livello attuale (Progressione, Sezione 2, × grado³)."""
    creatures = list((e.data or {}).get("creatures") or [])
    # D525: un PNG nemico dà EXP come una creatura del suo livello, di rarità quella del livello
    leggi = _png_potenza(db)
    nemici = [p for p in (leggi(x["id"]) for x in forge.png_incontro(e.data or {}) if x["lato"] == "nemici") if p]
    creatures += forge.righe_exp_png(nemici)
    pcs = [c for c in (db.get(Character, int(i)) for i in (e.data or {}).get("party") or []) if c is not None]
    full = {c.id: rules.exp_for(c.level, creatures, regole.exp(db))["pct"] for c in pcs}
    from .. import ricompense  # D527: il Bonus EXP, come alla chiusura di uno scontro
    share = {c.id: ricompense.con_bonus(c, v) for c in pcs for v in [rules.exp_share(full, mode)[c.id]]}
    rows = []
    for c in pcs:
        g = rules.gain_exp(c.level, c.exp_pct, share[c.id])
        rows.append({"id": c.id, "name": c.name, "level": c.level, "exp_pct": rules.clean(rules.num(c.exp_pct)),
                     "full": full[c.id], "pct": share[c.id], "after_level": g["level"], "after_exp": g["exp_pct"], "ups": g["ups"]})
    return rows


@router.get("/encounters/{entry_id}/exp", responses=RISP.forma(RISP.ForgeEncountersExpEsito))
def encounter_exp(entry_id: int, mode: Literal["intera", "divisa"] = "intera", db: Session = Depends(get_db)):
    """Anteprima della chiusura: EXP intera o divisa per ogni PG e chi sale di livello."""
    e = _encounter(db, entry_id)
    return {"mode": mode, "party": len((e.data or {}).get("party") or []), "rows": _exp_rows(db, e, mode)}


@router.post("/encounters/{entry_id}/close", responses=RISP.forma(RISP.ForgeEncountersCloseNuovoEsito))
def close_encounter(entry_id: int, data: CloseIn, db: Session = Depends(get_db)):
    """Chiude l'incontro: assegna l'EXP (intera o divisa) e applica i level up (+1 automatico a ogni statistica
    per livello, come POST /characters/{id}/level-up)."""
    e = _encounter(db, entry_id)
    if e.closed:
        raise HTTPException(409, "Incontro già chiuso.")
    rows = _exp_rows(db, e, data.mode)
    lines = []
    from .. import ricompense  # D408: la stessa EXP della chiusura di uno scontro, registrata per la sessione
    for r in rows:
        c = db.get(Character, r["id"])
        lines.append(ricompense.dai_exp(db, c, r["pct"], f"Incontro «{e.name}» chiuso")["riga"])
        if r["pct"] > 0:
            ricompense.registra_exp(db, c, r["pct"], incontro_id=e.id)
    LF.chiudi(db, e, {"mode": data.mode, "at": _now(), "session": LF.sessione(db), "results": rows, "text": "\n".join(lines)})
    LF.evento(db, e, f"Incontro «{e.name}» chiuso, EXP {data.mode}.")
    db.commit()
    db.refresh(e)
    head = f"Incontro «{e.name}» chiuso, EXP {'divisa nel gruppo' if data.mode == 'divisa' else 'intera a ogni PG'}."
    return {"entry": entry_out(db, e), "results": rows, "messages": [head, *lines]}
