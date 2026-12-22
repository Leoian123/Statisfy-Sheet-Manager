"""Forgia del Master: logica dei wizard (porting di mockup/screens/wizards-master.js e wizards-magia.js).

Ogni wizard ha una bozza libera (`draft`, dict JSON con i campi del modulo) e tre funzioni pure:
  check(d, ctx)   -> un messaggio per passo ("" = passo valido)
  compute(d, ctx) -> valori calcolati per l'anteprima (numeri, formule, requisiti)
  build(d, ctx)   -> voce della libreria {name, summary, ...}
Un titolo, una skill, un incantesimo o un miracolo si assegnano dando al PG la voce del catalogo (app/titoli.py,
app/pg_abilita.py), non scrivendo una copia sulla scheda. Il wizard Oggetto (oggetti, pacchetto C) crea una definizione
del catalogo degli oggetti (app/oggetti.py, l'unico che la scrive) e, se il Master lo chiede, ne dà copie a un PG.
Le formule e le costanti sono in rules.py. `ctx` lo costruisce il router dal DB (vedi routers/forge.py):
  {"chars": [{id, name, level, classe, exp_pct, stats, titles (del catalogo), reputation, ri, derived}],
   "library": {kind: [voce, ...]}, "nomi_catalogo": {tipo di abilità: [nomi già nel catalogo, in forma di confronto]},
   "sfere", "dei": le definizioni di app/sfere.py e app/dei.py, "categorie_skill": le categorie delle skill del catalogo
   (libreria_forgia.categorie_del_wizard), "elenchi": {tipo: voci} degli elenchi del mondo (D535, app/elenchi.py)}

**Le voci indicano le entità per id.** La bozza di un wizard arriva con la chiave del dio («luxor») e il codice delle
sfere («Vis»), che non cambiano mai: qui diventano id (`dio_id`, `sfera_id`, `categoria_id`) e la voce costruita non
porta né nomi né codici. I nomi servono solo a mostrare, e si leggono dal catalogo in quel momento (`riepilogo`).
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Callable

from . import elenchi as EL
from . import mech as MECH
from . import rules as R
from .catalogo import norm
from .png import genera as PNG

KIND_LABEL = {"skills": "Skill", "classes": "Classi", "races": "Razze", "titles": "Titoli", "npcs": "PNG",
              "encounters": "Incontri", "spells": "Incantesimi", "miracles": "Miracoli", "items": "Oggetti"}
# Un singolo elemento («Titolo: «Drago» aggiunto»), non la categoria
KIND_ONE = {"skills": "Skill", "classes": "Classe", "races": "Razza", "titles": "Titolo", "npcs": "PNG",
            "encounters": "Incontro", "spells": "Incantesimo", "miracles": "Miracolo", "items": "Oggetto"}
KIND_FEMININE = {"skills", "classes", "races"}
KINDS = list(KIND_LABEL)


# ---------- Meccanica strutturata (passo «Meccanica» di incantesimi, miracoli e skill) ----------
def resource_codes(ctx: dict | None) -> list[str]:
    """Codici delle risorse del catalogo (ctx["risorse"] = definizioni di app/risorse.py)."""
    return [r["codice"] for r in (ctx or {}).get("risorse") or []]


def mech_catalog_errors(m, ctx: dict | None) -> list[str]:
    """Ciò che di una meccanica si controlla sul catalogo, se il contesto lo porta: le risorse (ctx["risorse"]) e i
    tipi di danno (ctx["tipi_danno"], la tabella di app/status.tipi_danno; D41) e gli status (ctx["status_noto"], la
    funzione che dice se un nome è uno status del catalogo; D4: niente status liberi)."""
    ctx = ctx or {}
    # D368: l'editor indica la risorsa per id (`voce:<id>`); il codice resta accettato
    codici = {r["codice"]: r["id"] for r in ctx.get("risorse") or [] if "id" in r}
    errs = MECH.resource_errors(m, codici or resource_codes(ctx)) if "risorse" in ctx else []
    errs += MECH.damage_type_errors(m, ctx["tipi_danno"]) if "tipi_danno" in ctx else []
    return errs + (MECH.status_errors(m, ctx["status_noto"]) if "status_noto" in ctx else [])


def _con_tipo(raw: Any, tipo: str | None) -> Any:
    """La meccanica della bozza con il tipo che il wizard le darà salvando (`mech_final`): le regole di un tipo (per
    esempio la potenza, solo dei miracoli) si verificano già al passo Meccanica."""
    if not tipo or not isinstance(raw, dict):
        return raw
    return {**raw, "tipo": "passiva" if raw.get("tipo") == "passiva" else tipo}


def mech_msg(d: dict, required: bool = False, ctx: dict | None = None, tipo: str | None = None) -> str:
    """Passo Meccanica: facoltativo per le skill (senza `mech` resta descrittiva), obbligatorio per incantesimi e miracoli.
    Il costo e l'azione «risorsa» devono indicare una risorsa che esiste nel catalogo, e ogni formula un tipo di danno
    che esiste."""
    raw = _con_tipo(d.get("mech"), tipo)
    if not raw:
        return "Definisci la meccanica: parti da un modello o da zero." if required else ""
    m, errs = MECH.parse(raw)
    if m and not errs:
        errs = mech_catalog_errors(m, ctx)
    if errs:
        return errs[0]
    return "Aggiungi almeno un effetto alla meccanica." if required and m and not m.effetti else ""


def mech_final(d: dict, tipo: str, cost: Any = None, res: str = "MP", cd: Any = None, tags: Any = ()) -> dict | None:
    """Meccanica da salvare: costo, ricarica ed etichette del wizard riempiono ciò che il Master non ha indicato."""
    raw = d.get("mech")
    if not raw or not isinstance(raw, dict):
        return None
    m = dict(raw)
    m["tipo"] = "passiva" if m.get("tipo") == "passiva" else tipo
    costi = list(m.get("costi") or [])
    has_launch = any(k.get("per", "lancio") == "lancio" and k.get("risorsa") not in MECH.COSTI_SPECIALI
                     for k in costi if isinstance(k, dict))  # un costo al lancio in una risorsa qualsiasi
    if not has_launch and cost and m["tipo"] != "passiva":  # il costo calcolato dal wizard, se il Master non ne ha messo uno
        res = res if isinstance(res, str) and re.fullmatch(r"[A-Z][A-Z0-9]{0,9}", res) else "MP"
        m["costi"] = [{"risorsa": res, "valore": cost, "per": "lancio"}, *costi][:4]
    if not (m.get("cooldown") or {}).get("valore") and cd:
        m["cooldown"] = {"valore": int(cd), "unita": "turni"}
    et = [str(x) for x in (m.get("etichette") or [])]
    for t in tags:
        if t and t not in et:
            et.append(str(t))
    m["etichette"] = et[:12]
    parsed, errs = MECH.parse(m)
    return MECH.dump(parsed) if parsed else None


def mech_ops(m: dict | None) -> str:
    """Azioni della meccanica senza ripetizioni, es. «Danno · Applica status»: per il riepilogo della libreria."""
    out: list[str] = []
    for e in (m or {}).get("effetti") or []:
        op = MECH.OPS.get(str((e.get("azione") or {}).get("op")), "").split(" (")[0]
        if op and op not in out:
            out.append(op)
    return " · ".join(out[:3])


def with_mech(check: Callable, compute: Callable, at: int = -1, required: bool = False,
              final: Callable | None = None, tipo: str | None = None) -> tuple[Callable, Callable]:
    """Aggiunge il passo Meccanica a un wizard (in posizione `at`, default penultimo) e la sua descrizione
    all'anteprima. `final(d, ctx)` dà la meccanica come verrà salvata (costo e ricarica del wizard compresi).
    `tipo` = il tipo che il wizard dà alla meccanica (incantesimo, miracolo): si valida con quello."""
    def c(d: dict, ctx: dict) -> list[str]:
        msgs = check(d, ctx)
        i = at if at >= 0 else len(msgs) - 1
        return msgs[:i] + [mech_msg(d, required, ctx, tipo)] + msgs[i:]

    def k(d: dict, ctx: dict) -> dict:
        out = compute(d, ctx)
        raw = _con_tipo(d.get("mech"), tipo)
        if raw:
            m, errs = MECH.parse(raw)
            if m and not errs:
                errs = mech_catalog_errors(m, ctx)
            if m and not errs and final:
                done = final(d, ctx)
                m = MECH.parse(done)[0] if done else m
            nomi = ctx.get("con_nomi")  # D356, D368: la bozza indica le voci per id; il riepilogo dice il nome
            if m and nomi:
                m = MECH.parse(nomi(MECH.dump(m)))[0] or m
            out["mech"] = {"text": MECH.describe(m) if m else "", "errors": errs}
        else:
            out["mech"] = None
        return out
    return c, k


# ---------- Helper ----------
def txt(v: Any) -> str:
    return str(v if v is not None else "").strip()


def filled(v: Any, n: int = 1) -> bool:
    return len(txt(v)) >= n


def as_int(v: Any, lo: float, hi: float) -> int | None:
    """Intero tra lo e hi (accetta numeri e stringhe numeriche), altrimenti None."""
    if isinstance(v, bool) or v is None or v == "":
        return None
    try:
        f = float(str(v).replace(",", "."))
    except ValueError:
        return None
    if not f.is_integer() or f < lo or f > hi:
        return None
    return int(f)


def as_num(v: Any) -> float | None:
    if isinstance(v, bool) or v is None or v == "":
        return None
    try:
        f = float(str(v).replace(",", "."))
    except ValueError:
        return None
    return None if f != f else f


def lst(v: Any) -> list:
    return v if isinstance(v, list) else []


def dct(v: Any) -> dict:
    return v if isinstance(v, dict) else {}


def cap(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def signed(v: float) -> str:
    v = R.clean(v)
    return f"+{R.fmt_n(v)}" if v > 0 else f"−{R.fmt_n(abs(v))}" if v < 0 else "±0"


def slug(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s).lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "x"


def lib(ctx: dict, kind: str) -> list[dict]:
    return (ctx.get("library") or {}).get(kind) or []


def name_taken(ctx: dict, kind: str, name: str, extra: list[str] | None = None) -> bool:
    n = txt(name).lower()
    if not n:
        return False
    return any(txt(x.get("name")).lower() == n for x in lib(ctx, kind)) or any(txt(x).lower() == n for x in (extra or []))


CATALOGO_TIPO = {"skills": "skill", "spells": "incantesimo", "miracles": "miracolo"}  # ciò che la Forgia scrive nel catalogo delle abilità


def in_catalogo(ctx: dict, kind: str, name: Any) -> str:
    """Messaggio se nel catalogo delle abilità c'è già una voce di quel tipo con quel nome o alias (D34: il nome è
    unico dentro lo stesso tipo); "" se è libero. ctx["nomi_catalogo"] = app/abilita.nomi_presi."""
    n = norm(name)
    if n and n in ((ctx.get("nomi_catalogo") or {}).get(CATALOGO_TIPO.get(kind, "")) or ()):
        return (f"«{txt(name)}» esiste già nel catalogo delle abilità: scegli un altro nome, oppure modifica quella "
                "che c'è da Mondo → Abilità.")
    return ""


def char_by_id(ctx: dict, cid: Any) -> dict | None:
    i = as_int(cid, 1, 10 ** 9)
    return next((c for c in ctx.get("chars") or [] if c["id"] == i), None) if i else None


def char_brief(c: dict | None) -> dict | None:
    return {"id": c["id"], "name": c["name"], "level": c["level"], "classe": c["classe"]} if c else None


# ======================================================================
# 1. SKILL
# ======================================================================
def _skill_rows(d: dict) -> list[dict]:
    return [r for r in lst(d.get("rows")) if isinstance(r, dict)]


def _categoria_skill(d: dict, ctx: dict) -> dict | None:
    """La categoria che la bozza indica per id (D535); una bozza di prima la indica con il tipo («Combat»), che è un
    nome o un altro nome della categoria."""
    cat = ctx.get("categorie_skill") or []
    if d.get("categoria_id") not in (None, ""):
        return next((c for c in cat if str(c["id"]) == str(d["categoria_id"])), None)
    n = norm(txt(d.get("type")))
    return next((c for c in cat if n in c["nomi"]), None) if n else None


def _dell_elenco(ctx: dict, tipo: str, vid: Any, nome: Any) -> dict | None:
    """La voce di un elenco del mondo (D535) che la bozza indica per id, o per nome se è di prima."""
    return EL.trova((ctx.get("elenchi") or {}).get(tipo) or [], vid, nome)


def _per_id(campo: str, v: dict | None, di_prima: str, testo: Any) -> dict:
    """Ciò che una voce della libreria salva di un elenco del mondo: l'id; il testo di una bozza di prima che non è
    nessuna voce resta com'è."""
    return {campo: v["id"] if v else None, **({di_prima: txt(testo)} if v is None and filled(testo) else {})}


def skill_check(d: dict, ctx: dict) -> list[str]:
    name = txt(d.get("name"))
    att = d.get("mode") == "attiva"
    s0 = ("dai un nome alla skill (almeno 2 caratteri)." if len(name) < 2
          else f"«{name}» esiste già nella libreria." if name_taken(ctx, "skills", name)
          else in_catalogo(ctx, "skills", name))
    if _categoria_skill(d, ctx) is None and ctx.get("categorie_skill"):
        s0 = s0 or "scegli la categoria della skill."
    s1 = ""
    if att and as_int(d.get("cost"), 1, 99999) is None:
        s1 = f"indica il costo in {d.get('res') or 'SP'} (intero ≥ 1)."
    elif att and as_int(d.get("cd"), 0, 99) is None:
        s1 = "indica il cooldown in turni (0–99)."
    elif not filled(d.get("effect"), 5):
        s1 = "descrivi l'effetto (almeno 5 caratteri)."
    s2 = ""
    rows = _skill_rows(d)
    if not rows:
        s2 = "aggiungi almeno una riga a «cosa migliora per Grado»."
    for i, r in enumerate(rows):
        if s2:
            break
        if not filled(r.get("what")):
            s2 = f"riga {i + 1}: scrivi cosa migliora."
            break
        vals = lst(r.get("vals"))
        for g in range(R.SKILL_GRADES):
            if g >= len(vals) or as_num(vals[g]) is None:
                s2 = f"riga {i + 1}: manca il valore del Grado {R.ROMAN[g + 1]}."
                break
    if not s2 and att:
        cr = as_num(d.get("costRed"))
        if cr is None or not 0 <= cr <= 10:
            s2 = "la riduzione del costo per Grado va da 0 a 10%."
    if not s2 and not filled(d.get("passiveX"), 5):
        s2 = "descrivi la passiva sbloccata al Grado X."
    if not s2 and d.get("school") and not filled(d.get("schoolName"), 2):
        s2 = "dai un nome alla scuola oltre il Grado X, o togli la spunta."
    s3 = "" if filled(d.get("grade1"), 5) else "scrivi come si ottiene il Grado I."
    s4 = ""
    c = char_by_id(ctx, d.get("charId"))
    if d.get("charId") not in (None, "") and c is None:
        s4 = "personaggio non trovato."
    # una skill nuova è una definizione nuova del catalogo: il PG non può conoscerla già. Le skill con lo stesso nome
    # scritte sulla scheda prima del catalogo non contano più (D59)
    return [s0, s1, s2, s3, s4]


def _is_weapon_rule(d: dict) -> bool:
    key = lambda rows: [(txt(r.get("what")), r.get("unit"), [as_num(v) for v in lst(r.get("vals"))]) for r in rows]
    return key(_skill_rows(d)) == key(R.weapon_grade_rows())


def skill_compute(d: dict, ctx: dict) -> dict:
    rows = _skill_rows(d)
    cost = as_num(d.get("cost")) or 0
    red = as_num(d.get("costRed")) or 0
    cat, metodo = _categoria_skill(d, ctx), _dell_elenco(ctx, "modo_acquisizione", d.get("metodo_id"), d.get("method"))
    return {
        "grades": [R.grade_text(rows, g) for g in range(1, R.SKILL_GRADES + 1)],
        "grade_names": list(R.GRADES),
        "weapon_rule": _is_weapon_rule(d),
        "cost_x": R.clean(round(cost * (1 - red * 9 / 100), 2)) if d.get("mode") == "attiva" and cost and red else None,
        "char": char_brief(char_by_id(ctx, d.get("charId"))),
        "grade1_rule": (cat or {}).get("primo_grado") or None,
        "categoria": (cat or {}).get("nome"), "metodo": (metodo or {}).get("nome"),
    }


def skill_build(d: dict, ctx: dict) -> dict:
    c = char_by_id(ctx, d.get("charId"))
    att = d.get("mode") == "attiva"
    cat, metodo = _categoria_skill(d, ctx), _dell_elenco(ctx, "modo_acquisizione", d.get("metodo_id"), d.get("method"))
    rows = [{"what": txt(r.get("what")), "unit": r.get("unit") or "%", "vals": [R.clean(as_num(v) or 0) for v in lst(r.get("vals"))[:R.SKILL_GRADES]]}
            for r in _skill_rows(d)]
    e = {
        "name": txt(d.get("name")), "mode": "attiva" if att else "passiva",
        "categoria_id": cat["id"] if cat else None,  # D60, D535: per id
        "res": d.get("res") if att else None, "cost": as_int(d.get("cost"), 1, 99999) if att else None,
        "cd": as_int(d.get("cd"), 0, 99) if att else None, "effect": txt(d.get("effect")), "perGrade": rows,
        "costRedPerGrade": R.clean(as_num(d.get("costRed")) or 0) if att else 0, "passiveX": txt(d.get("passiveX")),
        "school": txt(d.get("schoolName")) if d.get("school") else None, "grade1": txt(d.get("grade1")),
        **_per_id("metodo_id", metodo, "method", d.get("method")), "assignedTo": c["id"] if c else None,
        "mech": mech_final(d, "skill" if att else "passiva", as_int(d.get("cost"), 1, 99999) if att else None,
                           str(d.get("res") or "SP"), as_int(d.get("cd"), 0, 99) if att else None, [cat["etichetta"]] if cat else []),
    }
    return {**e, "summary": riepilogo("skills", {**e, "categoria": (cat or {}).get("nome")})}


# ======================================================================
# 2. CLASSE
# D357: la Forgia chiede solo il nome, come il Catalogo (D6). Ciò che ha un pezzo vero ci va, per id: l'abilità
# iniziale è una **concessione** della classe (un'abilità del catalogo), l'equipaggiamento sono concessioni di oggetti
# (D170), il tipo «base» è `scelta_creazione`. Il resto (focus, sblocco, maestro, livello minimo, statistiche chiave,
# percorso dei talenti) va nella descrizione (app/classi.da_forgia). Le bozze scritte prima (abilità e oggetti come
# testo: `abMode`, `ab`, `equip[].name`) si leggono ancora: il loro testo va nella descrizione.
# ======================================================================
def ids(v: Any) -> list[int]:
    """Gli id (interi positivi, senza doppioni, nell'ordine) di un elenco della bozza; il resto si ignora."""
    out: list[int] = []
    for x in lst(v):
        i = as_int(x, 1, 10 ** 9)
        if i is not None and i not in out:
            out.append(i)
    return out


def _class_skill(d: dict, ctx: dict) -> dict | None:
    """L'abilità iniziale scritta come testo (bozze di prima di D357): solo per la descrizione."""
    if d.get("abId") not in (None, ""):
        return None
    if d.get("abMode") == "lib":
        s = next((x for x in lib(ctx, "skills") if x.get("name") == d.get("abLib")), None)
        return {"name": s["name"], "res": s.get("res"), "cost": s.get("cost"), "cd": s.get("cd"), "effect": s.get("effect", ""),
                "mode": s.get("mode", "attiva"), "fromLibrary": True} if s else None
    ab = dct(d.get("ab"))
    if not filled(ab.get("name")):
        return None
    return {"name": txt(ab.get("name")), "res": ab.get("res") or "SP", "cost": as_int(ab.get("cost"), 1, 99999),
            "cd": as_int(ab.get("cd"), 0, 99), "effect": txt(ab.get("effect")), "mode": "attiva", "fromLibrary": False}


def _skill_line(s: dict | None) -> str:
    if not s:
        return ""
    if s.get("mode") == "attiva":
        costo = f"{R.fmt_n(R.num(s.get('cost')))} {s.get('res')}" if s.get("cost") is not None else ""
        cd = f"cooldown {R.fmt_n(R.num(s.get('cd')))} turni" if s.get("cd") is not None else ""
        return " · ".join(x for x in (costo, txt(s.get("effect")), cd) if x)
    return f"Passiva · {s.get('effect')}"


def _equip(d: dict) -> tuple[list[dict], list[dict]]:
    """L'equipaggiamento della bozza: ([{oggetto_id, qty}] dal catalogo, [{name, note}] scritti come testo prima di
    D357). Una riga senza oggetto si ignora."""
    cat, testo = [], []
    for x in lst(d.get("equip")):
        x = dct(x)
        oid = as_int(x.get("oggetto_id"), 1, 10 ** 9)
        if oid is not None:
            cat.append({"oggetto_id": oid, "qty": as_int(x.get("qty"), 1, 10 ** 6) or 1})
        elif filled(x.get("name")):
            testo.append({"name": txt(x.get("name")), "note": txt(x.get("note"))})
    return cat, testo


def class_check(d: dict, ctx: dict) -> list[str]:
    name = txt(d.get("name"))
    s0 = ("dai un nome alla classe." if not name
          else f"la classe «{name}» esiste già: è nel catalogo delle classi (Mondo → Catalogo → Classi)."
          if name_taken(ctx, "classes", name, ctx.get("classi_presi") or [])
          else "scegli un tipo di classe fra quelli proposti, o nessuno." if d.get("ctype") not in (None, "", *R.CLASS_LABEL)
          else "")
    s1 = ("il livello minimo va da 1 a 999, o lascialo vuoto."
          if d.get("minLevel") not in (None, "") and as_int(d.get("minLevel"), 1, 999) is None else "")
    s2 = ("l'abilità iniziale si sceglie dal catalogo, per id." if d.get("abId") not in (None, "")
          and as_int(d.get("abId"), 1, 10 ** 9) is None else "")
    righe = [dct(x) for x in lst(d.get("equip"))]
    eq = _equip(d)[0]
    s3 = ("la quantità di un oggetto è un intero da 1 in su."
          if any(x.get("qty") not in (None, "") and as_int(x.get("qty"), 1, 10 ** 6) is None for x in righe)
          else "un oggetto compare due volte: tienine una riga sola, con la quantità."
          if len(eq) != len({x["oggetto_id"] for x in eq}) else "")
    return [s0, s1, s2, s3]


def class_compute(d: dict, ctx: dict) -> dict:
    sk = _class_skill(d, ctx)
    return {"skill": sk, "skill_line": _skill_line(sk), "label": R.CLASS_LABEL.get(d.get("ctype") or "", ""),
            "from_options": list(ctx.get("classi_catalogo") or [])}  # le classi del catalogo (passo 11)


def class_build(d: dict, ctx: dict) -> dict:
    sk = _class_skill(d, ctx)
    eq, eq_testo = _equip(d)
    name = txt(d.get("name"))
    tal = dct(d.get("tal"))
    ctype = d.get("ctype") if d.get("ctype") in R.CLASS_LABEL else None
    ab_id = as_int(d.get("abId"), 1, 10 ** 9)
    key = [str(k) for k in lst(d.get("keyStats"))]
    parti = [R.CLASS_LABEL.get(ctype or "", ""), "abilità iniziale" if ab_id or sk else "",
             f"{len(eq) + len(eq_testo)} oggett{'o' if len(eq) + len(eq_testo) == 1 else 'i'}" if eq or eq_testo else "",
             f"stat {'/'.join(key)}" if key else ""]
    return {
        "name": name, "type": ctype, "focus": txt(d.get("focus")),
        "unlock": "Disponibile alla creazione" if ctype == "base" else txt(d.get("unlock")),
        "from": d.get("from") or None, "teacher": txt(d.get("teacher")),
        "minLevel": as_int(d.get("minLevel"), 1, 999), "keyStats": key,
        # D357: l'abilità iniziale e l'equipaggiamento sono concessioni della classe, per id
        "abilita_id": ab_id, "equip": eq,
        **({"skill": sk, "skill_text": _skill_line(sk)} if sk else {}), **({"equip_testo": eq_testo} if eq_testo else {}),
        "talents": {str(lv): txt(tal.get(str(lv))) for lv in R.talent_levels() if filled(tal.get(str(lv)))},
        "summary": " · ".join(p for p in parti if p) or "solo il nome",
    }


# ======================================================================
# 3. RAZZA (deciso: statistiche e talenti razziali liberi, senza limiti fissi)
# D357: solo il nome è obbligatorio. I talenti razziali e le lingue sono abilità del catalogo che la razza concede
# (`traitIds`, `langIds`, per id); i modificatori sono la lista di statistiche della razza. Origine, durata della vita,
# rapporti e come la ottiene un Immortale vanno nella descrizione. Le bozze di prima (talenti e lingue come testo:
# `traits`, `langs`) si leggono ancora: il loro testo va nella descrizione.
# ======================================================================
def _race_mods(d: dict) -> dict:
    out: dict[str, float] = {}
    for r in lst(d.get("mods")):
        if isinstance(r, dict) and txt(r.get("code")) and as_num(r.get("val")) is not None:
            k = txt(r.get("code")).upper()
            out[k] = R.clean(out.get(k, 0) + (as_num(r.get("val")) or 0))
    return out


def _langs_testo(d: dict) -> list[str]:
    v = d.get("langs")
    return [s.strip() for s in (v if isinstance(v, str) else ",".join(map(str, lst(v)))).split(",") if s.strip()]


def race_check(d: dict, ctx: dict) -> list[str]:
    name = txt(d.get("name"))
    s0 = ("dai un nome alla razza." if not name
          else f"«{name}» esiste già: è nel catalogo delle razze (Mondo → Catalogo → Razze)."
          if name_taken(ctx, "races", name, ctx.get("razze_presi") or []) else "")
    tr = [t for t in lst(d.get("traits")) if isinstance(t, dict)]
    s1 = ("completa o togli i talenti scritti a metà (nome ed effetto)."
          if any(filled(t.get("effect")) and not filled(t.get("name")) for t in tr) else "")
    s2 = ""
    seen = set()
    for i, r in enumerate(lst(d.get("mods"))):
        r = dct(r)
        code = txt(r.get("code")).upper()
        if not code and r.get("val") in (None, "", 0, "0"):
            continue  # riga vuota: si ignora
        if not re.fullmatch(r"[A-Z]{2,5}", code):
            s2 = f"riga {i + 1}: scegli la statistica."
            break
        if code in seen:
            s2 = f"{code} compare due volte: somma i valori in una riga."
            break
        seen.add(code)
        if r.get("val") not in (None, "") and as_int(r.get("val"), -99999, 99999) is None:
            s2 = f"{code}: scrivi un intero (anche negativo)."
            break
    s3 = ("la durata della vita è un numero intero di anni (da 1 in su), o lasciala vuota."
          if d.get("life") not in (None, "") and as_int(d.get("life"), 1, 100000) is None else "")
    return [s0, s1, s2, s3]


def race_compute(d: dict, ctx: dict) -> dict:
    mods = _race_mods(d)
    race = {"stats": R.race_level1_stats(mods, ctx.get("stat_catalog"))}
    human = {"stats": R.race_level1_stats({}, ctx.get("stat_catalog"))}
    for sheet in (race, human):  # massimi di HP, MP, SP dalle risorse del catalogo
        sheet["risorse"] = R.owned_resources(ctx.get("risorse") or [], sheet["stats"])
    rv = {x["key"]: x for x in R.derived(race)}
    hv = {x["key"]: x for x in R.derived(human)}
    return {"mods": mods, "level1": [{"key": k, "label": rv[k]["label"], "fmt": rv[k]["fmt"], "value": rv[k]["value"],
                                      "human": hv[k]["value"], "formula": rv[k]["formula"], "explain": rv[k]["explain"]}
                                     for k in R.RACE_PREVIEW_KEYS]}


def _rapporto(ctx: dict, r: dict) -> dict:
    """Il rapporto con un'altra razza: la razza è un testo, il rapporto una voce del catalogo, per id (D535)."""
    v = _dell_elenco(ctx, "rapporto_razze", r.get("rapporto_id"), r.get("rel"))
    return {"race": txt(r.get("race")), **_per_id("rapporto_id", v, "rel", r.get("rel"))}


def race_build(d: dict, ctx: dict) -> dict:
    traits = [{"name": txt(t.get("name")), "effect": txt(t.get("effect"))} for t in lst(d.get("traits")) if isinstance(t, dict) and filled(t.get("name"))]
    mods = {k: v for k, v in _race_mods(d).items() if v}
    ms = ", ".join(f"{k} {signed(v)}" for k, v in mods.items())
    life = as_int(d.get("life"), 1, 100000) or 0
    tratti, lingue = ids(d.get("traitIds")), ids(d.get("langIds"))
    parti = [txt(d.get("origin")), f"{len(tratti) + len(traits)} talenti razziali" if tratti or traits else "", ms,
             f"vita {R.fmt_n(life)} anni" if life else ""]
    return {
        "name": txt(d.get("name")), "origin": txt(d.get("origin")), "originNote": txt(d.get("originNote")), "desc": txt(d.get("desc")),
        "acquire": txt(d.get("acquire")), "traits": traits, "mods": mods,
        # D357: talenti razziali e lingue sono abilità del catalogo che la razza concede, per id
        "traitIds": tratti, "langIds": lingue,
        "langs": _langs_testo(d), "lifespan": life,
        "relations": [_rapporto(ctx, dct(r)) for r in lst(d.get("rel")) if filled(dct(r).get("race"))],
        "summary": " · ".join(p for p in parti if p) or "solo il nome",
    }


# ======================================================================
# 4. TITOLO (deciso: l'evoluzione sostituisce il precedente e ne toglie i bonus)
# Passo 9: salvando, il titolo nasce nel catalogo dei titoli (i bonus diventano modificatori `somma`) e assegnarlo
# è dare quel titolo al PG (app/titoli.py); lo fa la rotta. `c["titles"]` sono i titoli del catalogo che il PG
# possiede: quelli scritti sulla scheda prima del catalogo non contano (D59).
# ======================================================================
def known_titles(ctx: dict) -> list[dict]:
    seen: dict[str, str] = {}
    for t in ctx.get("titoli_catalogo") or []:
        seen.setdefault(t["name"], t.get("rarity") or "Comune")
    for t in lib(ctx, "titles"):
        seen.setdefault(t["name"], t.get("rarity", "Comune"))
    for c in ctx.get("chars") or []:
        for t in c["titles"]:
            if txt(t.get("name")):
                seen.setdefault(t["name"], t.get("rarity") or "Comune")
    return [{"name": k, "rarity": v} for k, v in seen.items()]


def _incompat(d: dict) -> list[str]:
    free = [s.strip() for s in txt(d.get("incompatFree")).split(",") if s.strip()]
    return list(dict.fromkeys([*map(str, lst(d.get("incompat"))), *free]))


def _title_clash(d: dict, c: dict | None) -> str:
    if not c:
        return ""
    has = [t.get("name") for t in c["titles"]]
    name = txt(d.get("name"))
    if any(txt(n).lower() == name.lower() for n in has):
        return f"{c['name']} ha già il titolo «{name}»."
    bad = [n for n in _incompat(d) if n in has and n != d.get("prev")]
    return f"{c['name']} ha «{'», «'.join(bad)}», incompatibile con questo titolo." if bad else ""


def title_check(d: dict, ctx: dict) -> list[str]:
    """D357: solo il nome è obbligatorio. Ciò che è scritto deve però essere sensato (un bonus con un valore che non è
    un intero, un'evoluzione che torna su sé stessa)."""
    name = txt(d.get("name"))
    s0 = ("dai un nome al titolo." if not name
          else f"«{name}» esiste già nella libreria." if name_taken(ctx, "titles", name)
          else f"«{name}» è già nel catalogo dei titoli (Mondo → Catalogo → Titoli): assegnalo da lì."
          if name_taken({}, "titles", name, [t["name"] for t in ctx.get("titoli_catalogo") or []])
          else "scegli la rarità fra quelle della scala, o nessuna." if d.get("rarity") not in (None, "", *R.rarities()) else "")
    rows = [dct(b) for b in lst(d.get("bonus"))]
    s1 = ""
    if any(b.get("val") not in (None, "") and as_int(b.get("val"), -999, 999) is None for b in rows):
        s1 = "ogni bonus vuole un valore intero (o togli la riga)."
    elif any(b.get("val") not in (None, "", 0, "0") and not txt(b.get("code")) for b in rows):
        s1 = "scegli la statistica di ogni bonus."
    elif d.get("abId") not in (None, "") and as_int(d.get("abId"), 1, 10 ** 9) is None:
        s1 = "l'abilità concessa si sceglie dal catalogo, per id."
    s2 = "un titolo segreto vuole il momento in cui si rivela." if d.get("secret") and not filled(d.get("reveal")) else ""
    s3 = ("precedente e successivo non possono coincidere." if d.get("prev") and d.get("prev") == d.get("next")
          else "il titolo non può evolvere da sé stesso." if d.get("prev") and d.get("prev") == name else "")
    c = char_by_id(ctx, d.get("charId"))
    s4 = "personaggio non trovato." if d.get("charId") not in (None, "") and c is None else _title_clash(d, c)
    return [s0, s1, s2, s3, s4]


def title_compute(d: dict, ctx: dict) -> dict:
    bonus = R.expand_title_bonus([dct(b) for b in lst(d.get("bonus"))])
    c = char_by_id(ctx, d.get("charId"))
    out: dict = {"bonus": bonus, "known": known_titles(ctx), "incompat": _incompat(d),
                 "acq": R.TITLE_ACQ.get(d.get("rarity") or ""), "example": R.TITLE_EX.get(d.get("rarity") or ""),
                 "char": char_brief(c), "assign": None}
    if c:
        out["assign"] = {**title_delta(bonus, d.get("prev"), c), "clash": _title_clash(d, c)}
    return out


def title_delta(bonus: dict, prev_name: str | None, c: dict) -> dict:
    """Variazioni della colonna «Titoli» se il PG riceve il titolo (togliendo il precedente se è un'evoluzione)."""
    prev = next((t for t in c["titles"] if prev_name and t.get("name") == prev_name), None)
    delta = dict(bonus)
    for k, v in (dct(prev.get("bonus")) if prev else {}).items():
        delta[k] = R.clean(delta.get(k, 0) - R.num(v))
    lines = []
    for k, v in delta.items():
        if not v:
            continue
        row = next((r for r in c["stats"] if r.get("code") == k), None)
        if row is None:
            lines.append({"code": k, "missing": True, "delta": v})
            continue
        before = R.num(row.get("titoli"))
        tot = R.stat_total(row)
        lines.append({"code": k, "missing": False, "delta": v, "before": R.clean(before), "after": R.clean(before + v),
                      "total_before": tot, "total_after": R.clean(tot + v)})
    return {"replaces": prev["name"] if prev else None, "lines": lines}


def title_build(d: dict, ctx: dict) -> dict:
    """D357: l'abilità che il titolo concede (`abId`) è una concessione, per id; un effetto scritto come testo (bozze
    di prima: `effType`, `effText`) va nella descrizione, con come si ottiene, i requisiti e ciò che sblocca."""
    c = char_by_id(ctx, d.get("charId"))
    rows = [dct(b) for b in lst(d.get("bonus")) if txt(dct(b).get("code")) and as_int(dct(b).get("val"), -999, 999)]
    bonus = R.expand_title_bonus(rows)
    eff = d.get("effType") if d.get("effType") in ("passivo", "attivo") and filled(d.get("effText")) else None
    rarity = d.get("rarity") if d.get("rarity") in R.rarities() else None
    parti = [rarity or "", ", ".join(f"{k} {signed(v)}" for k, v in bonus.items()),
             "abilità concessa" if as_int(d.get("abId"), 1, 10 ** 9) else "", "segreto" if d.get("secret") else "",
             f"assegnato a {c['name']}" if c else ""]
    return {
        "name": txt(d.get("name")), "rarity": rarity, "how": txt(d.get("how")), "bonus": bonus,
        "bonusRows": [{"code": b.get("code"), "val": as_int(b.get("val"), -999, 999)} for b in rows],
        "abilita_id": as_int(d.get("abId"), 1, 10 ** 9),
        "effect": {"type": eff, "text": txt(d.get("effText"))} if eff else None, "unlocks": txt(d.get("unlocks")),
        "trigger": txt(d.get("trigger")), "context": txt(d.get("context")), "witnesses": txt(d.get("witnesses")),
        "secret": bool(d.get("secret")), "reveal": txt(d.get("reveal")) if d.get("secret") else "",
        "incompatible": _incompat(d), "prev": d.get("prev") or None, "next": d.get("next") or None,
        "evoCond": txt(d.get("evoCond")) if d.get("next") else "", "assignedTo": c["id"] if c else None,
        "summary": " · ".join(p for p in parti if p) or "solo il nome",
    }


# ======================================================================
# 5. PNG
# ======================================================================
def _npc(d: dict, ctx: dict) -> dict:
    """La bozza passa dallo stesso motore della sezione PNG (app/png): strati, seme, campi riscritti a mano.
    Il wizard della Forgia produce sempre una scheda completa (Sistema_PNG §4)."""
    key = repr(sorted((k, repr(v)) for k, v in d.items()))
    cache = ctx.setdefault("_png", {})
    if key not in cache:
        try:
            cat = ctx["png_catalogo"]() if callable(ctx.get("png_catalogo")) else None
            cache[key] = PNG.da_bozza({**d, "completa": True}, set(ctx.get("npc_names") or []), cat=cat)
        except PNG.ErroreStrato as e:   # strato sconosciuto: il messaggio dice quali ci sono
            cache[key] = {"scheda": None, "errori": [str(e)], "avvisi": []}
        except (ValueError, TypeError, KeyError, OverflowError):
            cache[key] = {"scheda": None, "errori": ["bozza non valida: ricomincia il wizard"], "avvisi": []}
    return cache[key]


def npc_check(d: dict, ctx: dict) -> list[str]:
    out = _npc(d, ctx)
    s = out["scheda"]
    s0 = ("scegli ruolo, età, razza e luogo." if not filled(d.get("ruolo"), 2)
          else "; ".join(out["errori"]) if s is None else "")
    if s is None:
        return [s0, "", "", "", ""]
    s1 = ("scegli un nome: per questa razza e questo regno i documenti non danno uno stile di nomi."
          if s["nome"] == "[nome da scegliere]" else
          "il livello va da 1 a 999." if filled(d.get("livello")) and as_int(d.get("livello"), 1, 999) is None else "")
    s2 = ("scrivi la contraddizione: in che cosa questa persona smentisce il suo difetto o i suoi tratti?"
          if not filled(s.get("contraddizione"), 3)
          else "scrivi perché è qui: la sua razza è rara nel luogo." if "perche_qui" in s and not filled(s.get("perche_qui"), 3)
          else "")
    return [s0, s1, s2, "", ""]


def npc_compute(d: dict, ctx: dict) -> dict:
    out = _npc(d, ctx)
    s = out["scheda"]
    return {"scheda": s, "avvisi": out.get("avvisi") or [], "errori": out.get("errori") or [],
            "combattimento": out.get("combattimento"), "composizione": out.get("composizione"),
            "rank": R.power_rank(s["livello"]) if s else None}


def npc_build(d: dict, ctx: dict) -> dict:
    s = _npc(d, ctx)["scheda"]
    return {"name": s["nome"], "npc": {**s, "note": txt(d.get("note")),
                                       "secret": txt((d.get("storia") or {}).get("segreto")) or "—"},
            "summary": f"Lv {s['livello']} · {s['ruolo'].replace('_', ' ')} · {s['razza'].replace('_', ' ')} · {s['luogo']}"}


# ======================================================================
# 6. INCONTRO
# ======================================================================
def _creatures(d: dict, ctx: dict | None = None) -> list[dict]:
    """Le righe di creature della bozza. Con il contesto dei wizard ogni riga è completata dal Bestiario (D68,
    `ctx["riga_creatura"]` = `creature.riga_incontro`): `creatura_id` è la specie, e livello e rarità lasciati vuoti
    sono quelli che la specie propone. Ciò che la riga porta vince."""
    completa = (ctx or {}).get("riga_creatura")
    righe = [dct(c) for c in lst(d.get("creatures"))]
    return [completa(c) for c in righe] if completa else righe


def livello_creatura(c: dict) -> int | None:
    """Il livello di una riga di creature, None se non vale: gli estremi sono quelli di uno scontro
    (`routers/scontri.CreatureIn`), così una specie di livello 0 o sopra 999 entra anche da qui."""
    return as_int(c.get("level"), 0, 9999)


def valid_creatures(d: dict, ctx: dict | None = None) -> list[dict]:
    """Le righe valide, come si salvano: la rarità è la chiave della scala e, con il contesto, `creatura_id` è la
    specie del Bestiario (assente se il nome non è ancora di nessuna specie)."""
    out = []
    for c in _creatures(d, ctx):
        lv, n = livello_creatura(c), as_int(c.get("count"), 1, 99)
        if filled(c.get("name")) and lv is not None and n:
            out.append({"name": txt(c.get("name")), "level": lv, "count": n,
                        "rarity": R.rarita_chiave(c.get("rarity")) or R.rarita_chiavi()[0],
                        "size": c.get("size") if c.get("size") in [s["v"] for s in R.sizes()] else "Normale",
                        **({"creatura_id": c["creatura_id"]} if ctx and c.get("creatura_id") is not None else {})})
    return out


def png_incontro(d: dict) -> list[dict]:
    """D508: i PNG dell'archivio che entrano nell'incontro, per id, ognuno dalla sua parte ({id, lato}). Combattono con
    la loro scheda, come un PG (il nucleo, `portatore_motore`): l'incontro non ne copia nulla."""
    out, visti = [], set()
    for x in lst(d.get("png")):
        x = dct(x)
        i = as_int(x.get("id"), 1, 10 ** 9)
        if i is None or i in visti:
            continue
        visti.add(i)
        out.append({"id": i, "lato": "alleati" if x.get("lato") == "alleati" else "nemici"})
    return out


def _png_scelti(d: dict, ctx: dict) -> list[dict]:
    """D512: i PNG dell'incontro con ciò che la stima ne conta (`ctx["png_potenza"]`, per id: nome, livello, potenza
    come `rules.potenza_png`); `manca` = l'id non è di un PNG dell'archivio. Senza il lettore nel contesto: solo
    {id, lato}."""
    leggi = ctx.get("png_potenza")
    out = []
    for x in png_incontro(d):
        p = leggi(x["id"]) if leggi else None
        out.append({**x, **p} if p else {**x, **({"manca": True} if leggi else {})})
    return out


def _png_in_stima(pngs: list[dict]) -> tuple[list[dict], list[dict]]:
    """(alleati, nemici) fra i PNG che la stima conta (D512): con la potenza letta."""
    conta = [p for p in pngs if "hp" in p]
    return [p for p in conta if p["lato"] == "alleati"], [p for p in conta if p["lato"] == "nemici"]


def righe_exp_png(nemici: list[dict]) -> list[dict]:
    """D525: un PNG nemico sconfitto dà EXP come una creatura del suo livello, di rarità quella del livello
    (`rules.rarity_for_level`): la riga di `rules.exp_for` di ogni PNG nemico ({name, level})."""
    return [{"name": p.get("name") or "PNG", "level": p["level"], "count": 1,
             "rarity": R.rarity_for_level(p["level"])} for p in nemici]


def _party(d: dict, ctx: dict) -> list[dict]:
    ids = {as_int(x, 1, 10 ** 9) for x in lst(d.get("party"))}
    return [c for c in ctx.get("chars") or [] if c["id"] in ids]


def avg_level(chars: list[dict]) -> int:
    return R.js_round(sum(c["level"] for c in chars) / len(chars)) if chars else 1


def encounter_check(d: dict, ctx: dict) -> list[str]:
    s0 = ("dai un nome all'incontro." if not filled(d.get("name"), 2)
          else "" if filled(d.get("place"), 2) else "indica il luogo.")
    s1 = ("scegli almeno un PG che partecipa." if not _party(d, ctx)
          else "" if as_int(d.get("level"), 1, 999) else "il livello del gruppo va da 1 a 999.")
    s2 = ""
    cs = _creatures(d, ctx)
    if not cs and not png_incontro(d):
        s2 = "aggiungi almeno una creatura o un PNG."
    for i, c in enumerate(cs):
        if not filled(c.get("name")):
            s2 = f"la creatura {i + 1} non ha un nome."
        elif livello_creatura(c) is None:
            s2 = f"livello della creatura {i + 1}: da 0 a 9999."
        elif as_int(c.get("count"), 1, 99) is None:
            s2 = f"numero della creatura {i + 1}: da 1 a 99."
        elif R.rarita_chiave(c.get("rarity")) is None:
            s2 = f"rarità della creatura {i + 1} non valida."
        if s2:
            break
    if not s2 and any(p.get("manca") for p in _png_scelti(d, ctx)):
        s2 = "un PNG scelto non è più nell'archivio: toglilo."
    s3 = "" if d.get("masterDiff") in (None, "", *R.DIFFICULTY_LABELS) else "difficoltà del Master non valida."
    if not s3:
        s3 = _bottino_errore(d, ctx)
    return [s0, s1, s2, s3]


def _oggetti_nomi(ctx: dict) -> dict:
    return dct(dct(ctx.get("oggetti")).get("nomi"))


def _bottino_errore(d: dict, ctx: dict) -> str:
    """D553: ogni riga del bottino indica un oggetto del catalogo, con una quantità valida."""
    nomi, qmax = _oggetti_nomi(ctx), dct(ctx.get("oggetti")).get("quantita_max") or 9999
    for i, x in enumerate(lst(d.get("bottino"))):
        x = dct(x)
        if as_int(x.get("oggetto_id"), 1, 10 ** 9) not in nomi:
            return f"l'oggetto {i + 1} del bottino non è nel catalogo."
        if as_int(x.get("quantita"), 1, qmax) is None:
            return f"quantità dell'oggetto {i + 1} del bottino: da 1 a {qmax}."
    return ""


def bottino_incontro(d: dict) -> list[dict]:
    """D553: il bottino dell'incontro, oggetti del catalogo per id con la quantità ({oggetto_id, quantita}); le righe
    con lo stesso oggetto si sommano. Il controllo è di `encounter_check`."""
    out: dict[int, int] = {}
    for x in lst(d.get("bottino")):
        x = dct(x)
        i, q = as_int(x.get("oggetto_id"), 1, 10 ** 9), as_int(x.get("quantita"), 1, 10 ** 9)
        if i is not None and q is not None:
            out[i] = out.get(i, 0) + q
    return [{"oggetto_id": i, "quantita": q} for i, q in out.items()]


def encounter_compute(d: dict, ctx: dict) -> dict:
    cs = valid_creatures(d, ctx)
    pcs = _party(d, ctx)
    lv = as_int(d.get("level"), 1, 999) or 1
    rows = [{**R.creature(c.get("level"), c.get("rarity"), c.get("size")), "i": i}
            for i, c in enumerate(_creatures(d, ctx))]
    powers = [{"id": p["id"], "name": p["name"], "level": p["level"], **R.pg_power(p["ri"], p["level"])} for p in pcs]
    pngs = _png_scelti(d, ctx)
    alleati, nemici = _png_in_stima(pngs)
    diff = R.difficulty(cs, powers + alleati, nemici) if (cs or nemici) and pcs else None
    top = R.top_rarity(cs)
    da_exp = cs + righe_exp_png(nemici)  # D525: anche i PNG nemici
    return {
        "creatures": rows, "valid": len(cs), "avg_level": avg_level(pcs), "party": [char_brief(p) for p in pcs],
        "difficulty": diff, "powers": [{**p, "dmg": R.clean(round(p["dmg"], 2))} for p in powers],
        # D512: i PNG dell'archivio, con ciò che la stima ne conta (alleati col gruppo, nemici con le creature)
        "png": [{**p, "dmg": R.clean(round(p["dmg"], 2))} if "dmg" in p else p for p in pngs],
        "exp": R.exp_for(lv, da_exp, ctx.get("regole_exp")), "exp_by_pc": [{"id": p["id"], "name": p["name"], "level": p["level"], "pct": R.exp_for(p["level"], da_exp, ctx.get("regole_exp"))["pct"]} for p in pcs],
        "top_rarity": top, "weapon_base_range": R.weapon_base_range(top),
        "master_tone": R.difficulty_tone(d.get("masterDiff")) if d.get("masterDiff") else None,
    }


def encounter_build(d: dict, ctx: dict) -> dict:
    cs = [{**c, "hp": R.creature(c["level"], c["rarity"], c["size"])["hp"], "dmg": R.creature(c["level"], c["rarity"], c["size"])["dmg"]}
          for c in valid_creatures(d, ctx)]
    pcs = _party(d, ctx)
    powers = [R.pg_power(p["ri"], p["level"]) for p in pcs]
    alleati, nemici = _png_in_stima(_png_scelti(d, ctx))
    diff = R.difficulty(cs, powers + alleati, nemici)
    lv = as_int(d.get("level"), 1, 999) or 1
    da_exp = cs + righe_exp_png(nemici)  # D525: anche i PNG nemici
    exp = R.exp_for(lv, da_exp, ctx.get("regole_exp"))
    top = R.top_rarity(cs)
    label = d.get("masterDiff") or diff["label"]
    profile = d.get("drop") if isinstance(d.get("drop"), dict) else None
    n_cr = sum(c['count'] for c in cs)
    amb = _dell_elenco(ctx, "ambiente", d.get("ambiente_id"), d.get("env"))  # D535: per id
    return {
        "name": txt(d.get("name")), "place": txt(d.get("place")), **_per_id("ambiente_id", amb, "env", d.get("env")), "conditions": txt(d.get("conditions")),
        "party": [p["id"] for p in pcs], "level": lv, "creatures": cs, "png": png_incontro(d),
        "difficulty": {"label": label, "estimate": diff["label"], "ratio": diff["ratio"], "byMaster": bool(d.get("masterDiff"))},
        "expPct": exp["pct"], "expByPc": {str(p["id"]): R.exp_for(p["level"], da_exp, ctx.get("regole_exp"))["pct"] for p in pcs},
        "loot": {"rarity": top, "weaponBase": list(R.rarity_info(top)["weapon_base"]), "profile": profile, "note": txt(d.get("lootNote")),
                 "items": bottino_incontro(d)},  # D553: gli oggetti; `note` resta il testo libero (contratto)
        "hooks": txt(d.get("hooks")),
        "summary": f"{txt(d.get('place'))} · {n_cr} {'creatura' if n_cr == 1 else 'creature'}"
                   f"{f' · {len(png_incontro(d))} PNG' if png_incontro(d) else ''} · {label}{'' if d.get('masterDiff') else ' (stima)'}"
                   f" · EXP {R.fmt_it(exp['pct'])}% a lv {lv}",
    }


# ======================================================================
# 7. INCANTESIMO
# ======================================================================
def _spheres(d: dict) -> list[dict]:
    return [{"s": dct(x).get("s"), "role": txt(dct(x).get("role")), "trav": bool(dct(x).get("trav"))} for x in lst(d.get("spheres"))]


def _sfera_id(ctx: dict, codice: Any) -> int | None:
    """L'id della sfera che la bozza indica con il codice (ctx["sfere"] = definizioni di app/sfere.py)."""
    return next((s["id"] for s in ctx.get("sfere") or [] if s["key"] == codice), None)


def _levels(d: dict) -> dict:
    env = dct(d.get("env"))
    lvl = as_int(d.get("level"), 1, R.spell_max_level())
    return R.spell_levels(_spheres(d), lvl or 0, [str(m) for m in lst(d.get("meta"))], env.get("zone") or "", env.get("ley") or 0)


def _pick(v: Any, default: Any) -> Any:
    return default if v is None else v


def _spell_vals(d: dict) -> dict:
    L = _levels(d)
    combo = bool(d.get("combo"))
    sugg = {"cost": R.spell_cost(L["cast"], combo), "cd": R.spell_cd(L["cast"])}
    return {"L": L, "sugg": sugg, "cost": _pick(d.get("cost"), sugg["cost"]), "cd": _pick(d.get("cd"), sugg["cd"]),
            "turns": R.cast_turns(L["cast"], combo)}


def _spell_char(d: dict, ctx: dict) -> dict | None:
    return char_by_id(ctx, d.get("charId"))


def _spell_state(d: dict, ctx: dict) -> dict:
    V = _spell_vals(d)
    c = _spell_char(d, ctx)
    origin = next((o for o in R.SPELL_ORIGINS if o["key"] == d.get("origin")), None)
    # SCHEMA §7, punto 1: il grado nelle sfere e il confronto con il livello di lancio sono solo informazione. Vengono
    # dalla conoscenza delle sfere che il PG ha nel catalogo (`sfere_gradi`, per id), non dalle skill della scheda.
    reqs = R.sphere_reqs(_spheres(d), V["L"]["cast"], c.get("sfere_gradi") if c else None)
    B = _backlash(d, ctx, V, c, reqs)
    avvisi = [f"{c['name']} non ha ancora studiato {r['s']}" for r in reqs if not r["studiata"]] if c else []
    return {"V": V, "char": c, "origin": origin, "reqs": reqs, "avvisi": avvisi,
            "can_skill": bool(origin and origin["skill"]), "backlash": B, "costo_grado": _costo_grado(V, c, reqs)}


def _costo_grado(V: dict, c: dict | None, reqs: list[dict]) -> dict | None:
    """**Il Mana che il PG pagherebbe** (D395: si paga sul grado): il costo dell'incantesimo al livello richiesto, fermo
    al grado più basso che il PG ha oggi fra le sfere (la radice, come `sphere_reqs`), con le stesse funzioni del
    lancio (`rules.livello_del_costo`, `fattore_del_costo`, `costo_sul_grado`). Senza un PG: None."""
    if c is None:
        return None
    livello = R.livello_del_costo(V["L"]["cast"], [r["has"] for r in reqs])
    if livello is None:
        return None
    return {"livello": livello,
            "valore": R.costo_sul_grado(V["cost"], R.fattore_del_costo(V["L"]["cast"], livello))}


def _backlash(d: dict, ctx: dict, V: dict, c: dict | None, reqs: list[dict]) -> dict:
    """**La stima del backlash** (D391) con la stessa funzione del lancio (`rules.backlash_fattori`,
    `rules.backlash_esito`), su ingressi ipotetici: il livello richiesto del wizard (il livello di lancio), il grado
    che il PG ha oggi in ogni sfera (la radice, come `sphere_reqs`: senza un PG lo scarto si vede al lancio), le
    regole del backlash (`ctx["backlash_regole"]`) e i fattori situazionali scelti fra quelli del catalogo
    (`risk.fonti` = [{tipo, id, n}] fra `ctx["backlash_fonti"]`: status e passive con una riga sul rischio). Il rischio %
    della meccanica scritta nella bozza entra nei punti (`rules.backlash_esito`). Nessun numero è scritto qui."""
    risk = dct(d.get("risk"))
    regole_bl = ctx.get("backlash_regole") or None
    gradi = {r["s"]: r["has"] for r in reqs} if c else None
    pezzi = R.backlash_fattori(_spheres(d), V["L"]["cast"], gradi, ctx.get("sfere"), regole_bl)
    mods = R.backlash_mods_ipotetici(lst(risk.get("fonti")), ctx.get("backlash_fonti"))
    esito = R.backlash_esito(pezzi, regole_bl, mods, dct(d.get("mech")).get("rischio"))
    return {**esito, "fascia_nome": dct(ctx.get("backlash_fasce")).get(esito["fascia"]),
            "overcast": bool(pezzi["scarto"]), "senza_pg": c is None,
            "fonti": [{k: f[k] for k in ("id", "tipo", "nome", "testo")} for f in ctx.get("backlash_fonti") or []]}


def spell_check(d: dict, ctx: dict) -> list[str]:
    name = txt(d.get("name"))
    s0 = ("Dai un nome all'incantesimo (almeno 2 caratteri)." if len(name) < 2
          else "Nome troppo lungo: massimo 40 caratteri." if len(name) > 40
          else in_catalogo(ctx, "spells", name) if in_catalogo(ctx, "spells", name)
          else "Descrivi l'effetto dichiarato dal giocatore." if not filled(d.get("effect"), 5)
          else "Scegli l'origine." if d.get("origin") not in [o["key"] for o in R.SPELL_ORIGINS] else "")
    sph = _spheres(d)
    keys = [x["s"] for x in sph]
    s1 = ("Scegli almeno una sfera." if not sph
          else "Sfera sconosciuta." if any(k not in R.sphere_keys(ctx.get("sfere")) for k in keys)
          else "Ogni sfera una sola volta." if len(set(keys)) != len(keys) else "")
    if not s1:
        empty = next((x for x in sph if not x["role"]), None)
        s1 = f"Indica il ruolo di {empty['s']} (es. forma, innesco)." if empty else ""
    lvl = as_int(d.get("level"), 1, R.spell_max_level())
    L = _levels(d)
    s2 = (f"Il livello base va da 1 a {R.spell_max_level()}." if lvl is None
          else f"Livello richiesto (livello di lancio) {L['cast']}: oltre {R.spell_max_level()}. Togli metamagia o abbassa il livello."
          if L["cast"] > R.spell_max_level() else "")
    V = _spell_vals(d)
    risk = dct(d.get("risk"))
    s3 = ("Il costo Mana deve essere un intero ≥ 1." if as_int(V["cost"], 1, 10 ** 7) is None
          else "La ricarica deve essere un intero ≥ 0." if as_int(V["cd"], 0, 999) is None
          else "Fattori del backlash: ognuno da 1 a 99 volte." if any(
              as_int(dct(x).get("n"), 1, 99) is None for x in lst(risk.get("fonti"))) else "")
    s4 = ""
    if d.get("assign"):
        A = _spell_state(d, ctx)
        if not A["char"]:
            s4 = "Nessun PG da assegnare."
        # SCHEMA §7, punto 2: nessun blocco se manca una sfera e nessuna opzione «forza» (D30). Resta l'avviso
        # «non ha ancora studiato…», che arriva con i valori calcolati (`avvisi`).
    return [s0, s1, s2, s3, s4]


def spell_compute(d: dict, ctx: dict) -> dict:
    A = _spell_state(d, ctx)
    c = A["char"]
    note = R.sphere_keys(ctx.get("sfere"))  # le sfere del catalogo (ctx["sfere"] = definizioni di app/sfere.py)
    pairs = R.compat_pairs([x["s"] for x in _spheres(d) if x["s"] in note], ctx.get("sfere"))
    return {
        "levels": A["V"]["L"], "sugg": A["V"]["sugg"], "cost": A["V"]["cost"], "cd": A["V"]["cd"], "turns": A["V"]["turns"],
        "costo_grado": A["costo_grado"],  # D395: il Mana che il PG pagherebbe, sul grado
        "backlash": A["backlash"], "reqs": A["reqs"], "avvisi": A["avvisi"],
        "can_skill": A["can_skill"], "pairs": pairs, "worst": R.worst_pair(pairs),
        "meta_names": R.spell_meta_names([str(m) for m in lst(d.get("meta"))], ctx.get("sfere")),
        "char": {**char_brief(c), "mp": c["derived"].get("mp", 0), "molt_mag": c["derived"].get("moltMag", 1),
                 "mage": bool(c.get("incantatore"))} if c else None,
        "name_taken": name_taken(ctx, "spells", d.get("name")),
        "ley_surge": next((x["surge"] for x in R.ley_lines() if x["v"] == A["V"]["L"]["ley"]), 0),
    }


def spell_build(d: dict, ctx: dict) -> dict:
    A = _spell_state(d, ctx)
    V, B = A["V"], A["backlash"]
    assign = bool(d.get("assign") and A["can_skill"] and A["char"])
    sph = _spheres(d)
    mech = _spell_mech(d, ctx)
    e = {
        "name": txt(d.get("name")),
        "type": "Incantesimo", "effect": txt(d.get("effect")), "origin": d.get("origin"),
        "spheres": [{"sfera_id": _sfera_id(ctx, x["s"]), "role": x["role"], "traverso": x["trav"]} for x in sph],
        "combo": bool(d.get("combo")),
        "level": V["L"]["base"], "castLevel": V["L"]["cast"], "efficacy": V["L"]["eff"],
        "metamagic": R.spell_meta_names([str(m) for m in lst(d.get("meta"))], ctx.get("sfere")), "env": dct(d.get("env")),
        "cost": int(V["cost"]), "castTurns": V["turns"], "cd": int(V["cd"]),
        # D391: la stima del backlash, con la fascia per id (lo status)
        "backlash": {"punti": B["punti"], "probabilita": B["probabilita"], "gravita": B["gravita"],
                     "fascia": B["fascia"]},
        "assignedTo": A["char"]["id"] if assign else None,
        "mech": mech,
    }
    return {**e, "summary": riepilogo("spells", {**e, "spheres": [{"sphere": x["s"]} for x in sph]})}


def _backlash_breve(b: dict) -> str:
    """Il backlash stimato in una riga del riepilogo (D391): la probabilità e la gravità."""
    if b.get("probabilita") is None:
        return ""
    gravita = f", gravità {R.fmt_n(R.num(b['gravita']))}" if b.get("gravita") is not None else ""
    return f" · backlash {R.fmt_n(R.num(b['probabilita']))}%{gravita}"


def _spell_mech(d: dict, ctx: dict) -> dict | None:
    """Meccanica dell'incantesimo con il costo Mana e la ricarica del wizard, le sfere come etichette."""
    V = _spell_vals(d)
    return mech_final(d, "incantesimo", as_int(V["cost"], 1, 10 ** 7), "MP", as_int(V["cd"], 0, 999), [x["s"] for x in _spheres(d)])


# ======================================================================
# 8. MIRACOLO
# ======================================================================
def _god(d: dict, ctx: dict) -> dict | None:
    """Il dio della bozza (ctx["dei"] = definizioni di app/dei.py); un dio archiviato non si sceglie più."""
    g = R.god_of(ctx.get("dei"), key=d.get("god") or "")
    return g if g and not g.get("archiviata") else None


def _potenza_num(v: Any) -> float | None:
    """Uno dei due numeri della potenza scritto nel wizard: un numero finito, altrimenti None (non indicato)."""
    if isinstance(v, bool) or v in (None, ""):
        return None
    try:
        n = float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None
    return n if math.isfinite(n) and abs(n) <= 1e9 else None


def _miracle_vals(d: dict, ctx: dict) -> dict:
    """I numeri del wizard. La potenza `(1 + c × (grado − 1)) × (a + b × Fede)` (D16, D67): `a` e `b` non hanno
    valori suggeriti né predefiniti e si decidono qui; `c` (quanto il grado la moltiplica) vale 1 se non indicato.
    Costo e ricarica hanno un suggerimento per livello; il costo può essere 0 (nessun costo)."""
    L = as_int(d.get("level"), 1, R.spell_max_level()) or 0
    god = _god(d, ctx)
    affine = bool(god and d.get("nature") in god["affine"])
    sugg = {"cost": R.miracle_cost(L), "cd": R.spell_cd(L)}
    c = _potenza_num(d.get("potenzaC"))
    return {"L": L, "god": god, "affine": affine, "sugg": sugg, "a": _potenza_num(d.get("potenzaA")),
            "b": _potenza_num(d.get("potenzaB")), "c": R.potenza_c() if c is None else c, "cost": _pick(d.get("cost"), sugg["cost"]), "cd": _pick(d.get("cd"), sugg["cd"])}


def _vows(d: dict, ctx: dict) -> list[str]:
    god = _god(d, ctx)
    own = [str(v) for v in lst(d.get("vows")) if god and v in god["vows"]]
    return own + [s.strip() for s in txt(d.get("customVows")).split("\n") if s.strip()]


FEDE_ANTEPRIMA = (0, 100, 500, 1000)  # D16: l'anteprima della potenza per alcuni valori di Fede
GRADI_ANTEPRIMA = (1, 5, 10)  # D67: e per alcuni gradi


def griglia_potenza(a: Any, b: Any, c: Any) -> list[dict]:
    """L'anteprima della potenza per grado e per Fede (D67): [{grado, valori: [{fede, valore}]}]."""
    return [{"grado": g, "valori": [{"fede": f, "valore": R.potenza_miracolo(a, b, f, c=c, grado=g)} for f in FEDE_ANTEPRIMA]}
            for g in GRADI_ANTEPRIMA]


def _miracle_state(d: dict, ctx: dict) -> dict:
    """Il PG scelto e la potenza del miracolo con la sua Fede (letta dal flag `fede`). **Nessun requisito** (D16): né
    Fede minima, né classe, né favore del dio. `issues` resta nella forma di sempre ed è sempre vuoto."""
    V = _miracle_vals(d, ctx)
    c = char_by_id(ctx, d.get("charId"))
    fede = R.char_fede(c["stats"]) if c else 0
    definita = V["a"] is not None and V["b"] is not None
    return {"V": V, "char": c, "fede": fede, "issues": [],
            "power": {"a": V["a"], "b": V["b"], "c": V["c"], "definita": definita,
                      "anteprima": [{"fede": f, "valore": R.potenza_miracolo(V["a"], V["b"], f)} for f in FEDE_ANTEPRIMA]
                      if definita else [],
                      # D67: anche per grado (il miracolo nasce al grado I, dove vale `anteprima`)
                      "per_grado": griglia_potenza(V["a"], V["b"], V["c"]) if definita else [],
                      "valore": R.potenza_miracolo(V["a"], V["b"], fede) if definita and c else None}}


def miracle_check(d: dict, ctx: dict) -> list[str]:
    s0 = "" if _god(d, ctx) else "Scegli la divinità che concede il miracolo."
    name = txt(d.get("name"))
    s1 = ("Dai un nome al miracolo (almeno 2 caratteri)." if len(name) < 2
          else "Nome troppo lungo: massimo 40 caratteri." if len(name) > 40
          else in_catalogo(ctx, "miracles", name) if in_catalogo(ctx, "miracles", name)
          else "Scegli la natura del miracolo." if d.get("nature") not in [n["key"] for n in R.MIRACLE_NATURES]
          else "" if filled(d.get("effect"), 5) else "Descrivi l'effetto del miracolo.")
    V = _miracle_vals(d, ctx)
    usa = MECH.usa_potenza(d.get("mech") if isinstance(d.get("mech"), dict) else None)
    indicati = [k for k in ("potenzaA", "potenzaB") if d.get(k) not in (None, "")]
    s2 = (f"Il livello va da 1 a {R.spell_max_level()}." if not V["L"]
          else "La potenza: indica due numeri, quanto fa senza Fede (a) e quanto aggiunge ogni punto di Fede (b)."
          if any(_potenza_num(d.get(k)) is None for k in indicati) or len(indicati) == 1
          else "La meccanica usa la potenza del miracolo: indica a e b. Non hanno un valore predefinito."
          if usa and not indicati
          else "Quanto il grado moltiplica la potenza (c): un numero da 0 in su (0 = il grado non conta), oppure vuoto "
          f"(vale {R.fmt_it(R.potenza_c())})."
          if d.get("potenzaC") not in (None, "") and (_potenza_num(d.get("potenzaC")) is None or _potenza_num(d.get("potenzaC")) < 0)
          else "Il costo Mana deve essere un intero ≥ 0 (0 = nessun costo)." if as_int(V["cost"], 0, 10 ** 7) is None
          else "La ricarica deve essere un intero ≥ 0." if as_int(V["cd"], 0, 999) is None else "")
    s3 = ("Indica almeno una condizione, un voto o un tabù del dio." if not _vows(d, ctx)
          else "" if d.get("against") in [a["key"] for a in R.MIRACLE_AGAINST] else "Scegli cosa succede se usato contro la volontà del dio.")
    s4 = "Nessun PG da assegnare." if d.get("assign") and not _miracle_state(d, ctx)["char"] else ""
    return [s0, s1, s2, s3, s4]


def miracle_compute(d: dict, ctx: dict) -> dict:
    A = _miracle_state(d, ctx)
    V, c = A["V"], A["char"]
    return {
        "level": V["L"], "affine": V["affine"], "sugg": V["sugg"], "cost": V["cost"], "cd": V["cd"],
        "power": A["power"], "char_fede": A["fede"],
        "issues": A["issues"], "vows": _vows(d, ctx), "name_taken": name_taken(ctx, "miracles", d.get("name")),
        "char": {**char_brief(c), "mp": c["derived"].get("mp", 0)} if c else None,
    }


def miracle_build(d: dict, ctx: dict) -> dict:
    A = _miracle_state(d, ctx)
    V = A["V"]
    assign = bool(d.get("assign") and A["char"])
    mech = _miracle_mech(d, ctx)
    e = {
        "name": txt(d.get("name")),
        "type": "Miracolo", "dio_id": V["god"]["id"], "nature": d.get("nature"), "effect": txt(d.get("effect")),
        "level": V["L"], "potenza_a": V["a"], "potenza_b": V["b"],
        "potenza_c": V["c"] if V["a"] is not None or V["b"] is not None else None,
        "cost": int(V["cost"]), "cd": int(V["cd"]), "vows": _vows(d, ctx), "against": d.get("against"), "againstNote": txt(d.get("againstNote")),
        "assignedTo": A["char"]["id"] if assign else None, "forced": False,
        "mech": mech,
    }
    return {**e, "summary": riepilogo("miracles", {**e, "god": V["god"]["name"]})}


def _miracle_mech(d: dict, ctx: dict) -> dict | None:
    """Meccanica del miracolo con il costo Mana e la ricarica del wizard. Il dio non si scrive fra le etichette: è
    della definizione (`dio_id`), e chi usa il miracolo lo riceve come etichetta derivata (app/uso.py)."""
    V = _miracle_vals(d, ctx)
    return mech_final(d, "miracolo", as_int(V["cost"], 0, 10 ** 7), "MP", as_int(V["cd"], 0, 999))


# ======================================================================
# 9. OGGETTO (oggetti, pacchetto C: D6, D163): una definizione del catalogo degli oggetti (app/oggetti.py)
# ======================================================================
# Basta il nome (D6): ogni altro campo vuoto vuol dire «non definito». Qui si controlla la forma, per dirlo al passo
# giusto; ciò che è valido lo decide app/oggetti.py quando la definizione nasce. ctx["oggetti"] (routers/forge.py):
# {categorie: {id: archiviata}, statistiche: {id: codice}, slot: [chiave], presi: [nomi in forma di confronto],
#  quantita_max, copie_max}. Nessuna categoria decide qualcosa (D159): si scelgono per id e classificano soltanto.
def _ogg_ctx(ctx: dict) -> dict:
    return dct(ctx.get("oggetti"))


def _ogg_ids(v: Any) -> list[int]:
    out: list[int] = []
    for x in lst(v):
        i = as_int(x, 1, 10 ** 12)
        if i is not None and i not in out:
            out.append(i)
    return out


def _ogg_slot(d: dict, ctx: dict) -> tuple[list[list[str]], str]:
    """Le alternative di slot della bozza (scelta 3010) e il primo problema ("" = nessuno). Un'alternativa vuota non
    conta (l'editor ne lascia una da riempire); due alternative uguali sono una sola."""
    validi = {str(s) for s in lst(_ogg_ctx(ctx).get("slot"))}
    out: list[list[str]] = []
    viste: set[frozenset] = set()
    for i, a in enumerate(lst(d.get("slot")), 1):
        a = [str(s) for s in lst(a)]
        if not a:
            continue
        ignoti = [s for s in a if s not in validi]
        if ignoti:
            return out, f"lo slot «{ignoti[0]}» non c'è: scegli fra quelli dell'elenco."
        if len(set(a)) != len(a):
            return out, f"l'alternativa {i} ripete uno slot."
        if frozenset(a) not in viste:
            viste.add(frozenset(a))
            out.append(a)
    return out, ""


def _ogg_requisiti(d: dict, ctx: dict) -> tuple[list[dict], str]:
    stat = {str(k) for k in dct(_ogg_ctx(ctx).get("statistiche"))}
    out: list[dict] = []
    for r in lst(d.get("requisiti")):
        r = dct(r)
        if not filled(r.get("statistica_id")) and not filled(r.get("valore")):
            continue  # riga vuota: non conta
        sid = as_int(r.get("statistica_id"), 1, 10 ** 12)
        if sid is None or str(sid) not in stat:
            return out, "ogni requisito indica una statistica dell'elenco."
        if any(x["statistica_id"] == sid for x in out):
            return out, "una statistica compare due volte fra i requisiti."
        v = as_num(r.get("valore"))
        if v is None or v <= 0:
            return out, "il valore minimo di un requisito è un numero maggiore di 0."
        out.append({"statistica_id": sid, "valore": v})
    return out, ""


def _ogg_numero(v: Any, *, intero: bool, minimo: float) -> tuple[float | int | None, bool]:
    """(numero, valido): vuoto = non definito (D6), mai zero al suo posto."""
    if not filled(v):
        return None, True
    n = as_num(v)
    if n is None or n < minimo or n > 10 ** 12 or (intero and not float(n).is_integer()):
        return None, False
    return (int(n) if intero else n), True


def _ogg_vals(d: dict, ctx: dict) -> dict:
    o = _ogg_ctx(ctx)
    liv, liv_ok = _ogg_numero(d.get("livello"), intero=True, minimo=1)
    val, val_ok = _ogg_numero(d.get("valore"), intero=False, minimo=0)
    peso, peso_ok = _ogg_numero(d.get("peso"), intero=False, minimo=0)
    dur, dur_ok = _ogg_numero(d.get("durabilita"), intero=True, minimo=1)
    slot, slot_err = _ogg_slot(d, ctx)
    req, req_err = _ogg_requisiti(d, ctx)
    alias = [a.strip() for a in txt(d.get("alias")).split(",") if a.strip()][:20]
    return {"livello": liv, "livello_ok": liv_ok, "valore": val, "valore_ok": val_ok, "peso": peso, "peso_ok": peso_ok,
            "durabilita": dur, "durabilita_ok": dur_ok, "slot": slot, "slot_err": slot_err, "requisiti": req,
            "req_err": req_err, "categorie": _ogg_ids(d.get("categorie")), "alias": alias,
            "impilabile": bool(d.get("impilabile")), "char": char_by_id(ctx, d.get("assignTo")),
            "qty": as_int(d.get("qty") if filled(d.get("qty")) else 1, 1, int(o.get("quantita_max") or 10 ** 9))}


def item_check(d: dict, ctx: dict) -> list[str]:
    o = _ogg_ctx(ctx)
    V = _ogg_vals(d, ctx)
    name = txt(d.get("name"))
    presi = {str(x) for x in lst(o.get("presi"))}
    cats = {str(k): bool(v) for k, v in dct(o.get("categorie")).items()}
    s0 = ("dai un nome all'oggetto." if not name
          else "il nome è lungo al massimo 120 caratteri." if len(name) > 120
          else f"«{name}» è già nel catalogo degli oggetti: scegli un altro nome, oppure modificalo da Mondo → Catalogo → Oggetti."
          if norm(name) in presi
          else "un altro nome è già usato da un oggetto del catalogo." if any(norm(a) in presi for a in V["alias"])
          else "una categoria scelta non c'è più nel catalogo." if any(str(c) not in cats for c in V["categorie"])
          else "una categoria scelta è archiviata: riportala nel catalogo o toglila." if any(cats[str(c)] for c in V["categorie"])
          else "")
    s1 = (V["slot_err"] or V["req_err"]
          or ("" if V["livello_ok"] else "il livello richiesto è un intero da 1 in su, oppure vuoto."))
    s2 = ("il valore è un numero da 0 in su, oppure vuoto." if not V["valore_ok"]
          else "il peso è un numero da 0 in su, oppure vuoto." if not V["peso_ok"]
          else "la durabilità massima è un intero da 1 in su, oppure vuota." if not V["durabilita_ok"] else "")
    s3 = ""
    if filled(d.get("assignTo")):
        copie_max = int(o.get("copie_max") or 100)
        s3 = ("scegli un personaggio dell'elenco, oppure nessuno." if V["char"] is None
              else "la quantità è un intero da 1 in su." if V["qty"] is None
              else f"un oggetto che non si impila si dà al più in {copie_max} copie per volta."
              if not V["impilabile"] and V["qty"] > copie_max else "")
    return [s0, s1, s2, s3]


def item_compute(d: dict, ctx: dict) -> dict:
    V = _ogg_vals(d, ctx)
    return {"slot": V["slot"], "requisiti": V["requisiti"], "char": char_brief(V["char"]), "qty": V["qty"]}


def item_build(d: dict, ctx: dict) -> dict:
    """La voce della libreria con i campi della definizione da creare (`oggetto`, per app/oggetti.crea). La voce poi
    non ne tiene copia: indica l'oggetto per id (`oggetto_id`, scritto da chi lo crea, routers/forge.py)."""
    V = _ogg_vals(d, ctx)
    name = txt(d.get("name"))
    assign = V["char"] is not None and filled(d.get("assignTo"))
    return {"name": name, "summary": "",
            "oggetto": {"nome": name, "descrizione": txt(d.get("desc")) or None, "categorie": V["categorie"],
                        "slot": V["slot"], "requisiti": V["requisiti"], "livello_richiesto": V["livello"],
                        "valore": V["valore"], "peso": V["peso"], "durabilita_max": V["durabilita"],
                        "impilabile": V["impilabile"], "alias": V["alias"]},
            "assignedTo": V["char"]["id"] if assign else None, "qty": V["qty"] if assign else None}


# ======================================================================
# Il riepilogo di una skill, di un incantesimo o di un miracolo
# ======================================================================
def riepilogo(kind: str, e: dict) -> str:
    """La riga che riassume una voce. Non si salva: si compone quando la voce si mostra, da ciò che il wizard ha
    raccolto e dai **nomi letti in quel momento dal catalogo**, che chi chiama mette accanto agli id: `god` (il nome
    del dio), `spheres[].sphere` (il codice di ogni sfera), `mech` (la meccanica della definizione)."""
    ops = mech_ops(e.get("mech"))
    if kind == "skills":
        att = e.get("mode") == "attiva"
        g1 = R.grade_text(lst(e.get("perGrade")), 1) or "—"
        uso = (f"attiva, {R.fmt_n(R.num(e.get('cost')))} {e.get('res')}, cd {R.fmt_n(R.num(e.get('cd')))}" if att
               else "passiva")
        return " · ".join(x for x in (txt(e.get("categoria") or e.get("type")), uso, f"Grado I: {g1}") if x)
    if kind == "spells":
        sfere = "+".join(str(x.get("sphere")) for x in lst(e.get("spheres")) if dct(x).get("sphere"))
        return (f"Lv {e.get('castLevel')} · {sfere} · {R.fmt_n(R.num(e.get('cost')))} MP" + (f" · {ops}" if ops else "")
                + _backlash_breve(dct(e.get("backlash"))))
    if kind == "miracles":
        nat = next((n["name"] for n in R.MIRACLE_NATURES if n["key"] == e.get("nature")), "")
        a, b = e.get("potenza_a"), e.get("potenza_b")
        costo = R.num(e.get("cost"))
        return (" · ".join(x for x in (txt(e.get("god")), nat, f"Lv {e.get('level')}") if x)
                + (f" · {R.fmt_n(costo)} MP" if costo else "") + (f" · {ops}" if ops else "")
                + (f" · potenza {R.fmt_dec(a)} + {R.fmt_dec(b)} × Fede" if a is not None and b is not None else ""))
    return txt(e.get("summary"))


# ======================================================================
# Assegnare a un PG una voce già nella libreria
# ======================================================================
ASSIGNABLE = ["titles", "skills", "spells", "miracles"]


def assign_preview(kind: str, e: dict, c: dict, conosce: bool = False) -> dict:
    """Esito dell'assegnazione di una voce della libreria al PG `c` (dict di contesto):
    {error, issues (servono force), info (solo da leggere), lines/replaces (titoli), text}.
    `e` = la voce come si mostra (`libreria_forgia.dati`: con i codici delle sfere letti dal catalogo). `conosce` = il PG conosce già la
    definizione del catalogo di questa skill, incantesimo o miracolo (lo dice chi chiama, per id: passo 7b)."""
    out: dict = {"error": "", "issues": [], "info": [], "lines": [], "replaces": None}
    name = txt(e.get("name"))
    if conosce and kind in CATALOGO_TIPO:
        out["error"] = f"{c['name']} conosce già «{name}»."
        return out
    if kind == "titles":
        if any(txt(t.get("name")).lower() == name.lower() for t in c["titles"]):
            out["error"] = f"{c['name']} ha già il titolo «{name}»."
        bad = [n for n in lst(e.get("incompatible")) if n in [t.get("name") for t in c["titles"]] and n != e.get("prev")]
        if bad and not out["error"]:
            out["error"] = f"{c['name']} ha «{'», «'.join(bad)}», incompatibile con questo titolo."
        out.update(title_delta(dct(e.get("bonus")), e.get("prev"), c))
    elif kind == "skills":
        pass  # nessun altro controllo: conta solo se la conosce già
    elif kind == "spells":
        if e.get("origin") == "improvvisato":
            out["error"] = "Un incantesimo improvvisato non diventa una skill."
        else:
            # SCHEMA §7, punto 3: il grado complessivo e quello della radice, solo come informazione. Nessun effetto.
            sph = [{"s": x.get("sphere")} for x in lst(e.get("spheres"))]
            reqs = R.sphere_reqs(sph, int(R.num(e.get("castLevel"))), c.get("sfere_gradi"))
            out["info"] = [f"{r['s']}: complessivo {r['complessivo']}, radice {r['has']} (livello di lancio {r['rec']})"
                           if r["studiata"] else f"{c['name']} non ha ancora studiato {r['s']}" for r in reqs]
    elif kind == "miracles":
        pass  # nessun requisito (D16): né Fede, né classe, né favore del dio. Conta solo se lo conosce già
    else:
        out["error"] = "Questo tipo di voce non si assegna a un PG."
    return out


# ======================================================================
# Registro dei wizard
# ======================================================================
_SK = with_mech(skill_check, skill_compute)
_SP = with_mech(spell_check, spell_compute, at=1, required=True, final=_spell_mech, tipo="incantesimo")
_MI = with_mech(miracle_check, miracle_compute, at=2, required=True, final=_miracle_mech, tipo="miracolo")

WIZARDS: dict[str, dict[str, Any]] = {
    "skills": {"steps": ["Identità", "Effetto", "Gradi", "Ottenimento", "Meccanica", "Assegna"],
               "check": _SK[0], "compute": _SK[1], "build": skill_build},
    "classes": {"steps": ["Identità", "Sblocco", "Abilità iniziale", "Equipaggiamento e talenti"], "check": class_check,
                "compute": class_compute, "build": class_build},
    "races": {"steps": ["Identità", "Talenti razziali", "Statistiche", "Lingue e rapporti"], "check": race_check,
              "compute": race_compute, "build": race_build},
    "titles": {"steps": ["Identità", "Effetti", "Requisiti", "Evoluzione", "Assegna"], "check": title_check,
               "compute": title_compute, "build": title_build},
    "npcs": {"steps": ["Strati", "Persona", "Sette campi", "Storia", "Rapporto con i PG"], "check": npc_check,
             "compute": npc_compute, "build": npc_build},
    "encounters": {"steps": ["Scena", "Gruppo", "Creature", "Bottino e ganci"], "check": encounter_check,
                   "compute": encounter_compute, "build": encounter_build},
    "spells": {"steps": ["Concetto", "Meccanica", "Sfere", "Potenza", "Costo e rischi", "Anteprima"],
               "check": _SP[0], "compute": _SP[1], "build": spell_build},
    "miracles": {"steps": ["Divinità", "Natura", "Meccanica", "Potenza e costo", "Voti e tabù", "Anteprima"],
                 "check": _MI[0], "compute": _MI[1], "build": miracle_build},
    "items": {"steps": ["Identità", "Slot e requisiti", "Valore, peso e durabilità", "Assegna"], "check": item_check,
              "compute": item_compute, "build": item_build},
}


def preview(kind: str, draft: dict, ctx: dict) -> dict:
    w = WIZARDS[kind]
    steps = [cap(m) for m in w["check"](draft, ctx)]
    return {"kind": kind, "steps": steps, "first_bad": next((i for i, m in enumerate(steps) if m), -1),
            "computed": w["compute"](draft, ctx)}


def build(kind: str, draft: dict, ctx: dict) -> tuple[dict | None, str | None]:
    """Voce pronta da salvare, o (None, motivo) se un passo non è valido."""
    w = WIZARDS[kind]
    msgs = w["check"](draft, ctx)
    bad = next((i for i, m in enumerate(msgs) if m), -1)
    if bad != -1:
        return None, f"Passo {bad + 1} ({w['steps'][bad]}): {msgs[bad]}"
    return w["build"](draft, ctx), None
