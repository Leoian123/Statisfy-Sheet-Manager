"""**I preset dei PNG nel catalogo** (D514, D515; studio dei preset, docs/migrazione/STUDIO_PRESET_PNG.md).

Il solo modulo che scrive `preset`, `preset_pezzo`, `preset_ambito`, `npc_preset` e `npc_spunto` (l'import JSON del
catalogo li scrive come ogni altra voce, `app/catalogo_json.py`).

- `assicura_seed`: i preset di partenza (`app/seme/preset.json`) su un DB nuovo, con la revisione 0126.
- `per_motore`: **l'adattatore** (P-3): il catalogo del motore dei PNG (`app/png/dati.Catalogo`) letto dal database,
  nella stessa forma che il motore conosceva dai file YAML, con gli id. Le regole sono le `png_…` del catalogo
  (risposta 5), rimesse nella forma di prima (`dati.regole_dal_catalogo`).
- `al_png`: ciò che un PNG nato riceve per id (P-4): i preset da cui è nato, gli spunti pescati, le abilità dei pezzi
  (il mestiere «Forgia» al suo grado).
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import catalogo, memo
from .models import (Npc, NpcPreset, NpcSpunto, Possedimento, Preset, PresetAmbito, PresetPezzo, Regno, Voce,
                     VoceEtichetta, VoceFlag)
from .png import dati as D

FLAG_BASE = "preset_base"


def _revisione_0126():
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0126_preset.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0126", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> dict:
    """I preset di partenza, con le etichette, gli spunti, «Metropoli», «Forgia» e le righe d'ambito del mondo, su un
    DB che non li ha (revisione 0126). Un preset che c'è già per nome resta com'è."""
    db.flush()
    out = _revisione_0126().semina(db.connection(), dal_seed=True)
    memo.dimentica(db)
    return out


# ---------------------------------------------------------------- l'adattatore (P-3)

def _letto(db: Session) -> dict:
    """Tutto ciò che il motore legge, in valori semplici (si ricorda come definizione del catalogo)."""
    voci = {v.id: (v.tipo, v.sottotipo, v.nome) for v in db.execute(
        select(Voce.id, Voce.tipo, Voce.sottotipo, Voce.nome).where(Voce.tipo.in_(
            ("preset", "spunto", "etichetta", "abilita", "razza", "tipo_possedimento", "oggetto", "status",
             "contesto", "creatura", "classe", "titolo", "talento"))))}
    preset = list(db.execute(select(Preset.voce_id, Preset.eredita_id, Preset.aspetto_id, Preset.dati, Preset.fonti,
                                    Voce.nome, Voce.descrizione)
                             .join(Voce, Voce.id == Preset.voce_id)
                             .where(Voce.stato != "archiviata").order_by(Preset.voce_id)))
    vivi = {r.voce_id for r in preset}
    base = set(db.scalars(select(VoceFlag.voce_id).where(VoceFlag.flag == FLAG_BASE)))
    pezzi: dict[int, list[dict]] = {}
    for x in db.scalars(select(PresetPezzo).order_by(PresetPezzo.preset_id, PresetPezzo.ordine, PresetPezzo.id)):
        tipo, _, nome = voci.get(x.voce_id, (None, None, None))
        if tipo is None:
            continue
        r = {"elenco": x.elenco, "modo": x.modo, "voce_id": x.voce_id, "tipo": tipo}
        r["spunto" if tipo == "spunto" else ("abilita" if tipo == "abilita" else "voce")] = nome
        if x.gruppo:
            r["gruppo"] = x.gruppo
        for k in ("peso", "probabilita"):
            if getattr(x, k) is not None:
                r[k] = getattr(x, k)
        if x.grado_min is not None or x.grado_max is not None:
            r["grado"] = [x.grado_min or x.grado_max, x.grado_max or x.grado_min]
        if x.quantita_min is not None or x.quantita_max is not None:
            r["quantita"] = [x.quantita_min, x.quantita_max]
        pezzi.setdefault(x.preset_id, []).append(r)
    chiavi_regno = dict(db.execute(select(Regno.voce_id, Regno.chiave)).all())
    possedimenti = {p.id: p.nome for p in db.execute(select(Possedimento.id, Possedimento.nome))}
    ambiti: dict[int, list[dict]] = {}
    for a in db.scalars(select(PresetAmbito).order_by(PresetAmbito.preset_id, PresetAmbito.id)):
        if a.voce_id is not None:
            tipo, _, nome = voci.get(a.voce_id) or db.execute(
                select(Voce.tipo, Voce.sottotipo, Voce.nome).where(Voce.id == a.voce_id)).one()
            r = {"tipo": tipo, "nome": nome, "id": a.voce_id}
        elif a.regno_id is not None:
            r = {"regno": chiavi_regno.get(a.regno_id) or f"regno-{a.regno_id}", "id": a.regno_id}
        else:
            r = {"possedimento": possedimenti.get(a.possedimento_id) or "", "id": a.possedimento_id}
        ambiti.setdefault(a.preset_id, []).append(r)
    nomi = {r.voce_id: r.nome for r in preset}
    record = [{"id": r.voce_id, "nome": r.nome, "descrizione": r.descrizione,
               "aspetto": voci.get(r.aspetto_id, (None, None, None))[2] if r.aspetto_id else None,
               "eredita": nomi.get(r.eredita_id) if r.eredita_id in vivi else None,
               "base": r.voce_id in base, "dati": r.dati or {}, "fonti": r.fonti or {},
               "pezzi": pezzi.get(r.voce_id, []), "ambiti": ambiti.get(r.voce_id, [])} for r in preset]
    spunti = {D.chiave(n): i for i, (t, _, n) in voci.items() if t == "spunto"}
    etichette = {n: i for i, (t, _, n) in voci.items() if t == "etichetta"}
    elenchi = {}
    for k, (_, et) in D.TARATURA.items():
        eid = etichette.get(et)
        ids = set(db.scalars(select(VoceEtichetta.voce_id).where(VoceEtichetta.etichetta_id == eid))) if eid else set()
        elenchi[k] = [n for i, (t, _, n) in sorted(voci.items()) if t == "spunto" and i in ids]
    return {"preset": record, "spunti": spunti, "elenchi": elenchi, "numeri": numeri_png(db)}


def numeri_png(db: Session) -> dict[str, float]:
    """Le regole `png_…` che valgono adesso (risposta 5; le legge app/regole.py)."""
    from . import regole
    return regole.png(db)


def per_motore(db: Session) -> D.Catalogo:
    """**Il catalogo del motore dei PNG dal database** (P-3): i preset con le loro righe per id, le regole `png_…`,
    l'identità dei regni (D289). Il motore non ha altra fonte (i file YAML sono stati tolti, P-8)."""
    from . import regni
    letto = memo.di_catalogo(db, "png_preset", lambda: _letto(db))
    mondo = regni.per_generatore(db)
    regole = D.Regole(D.regole_dal_catalogo(letto["numeri"], letto["elenchi"]))
    return D.da_preset(letto["preset"], regole, mondo=mondo, spunti=letto["spunti"], dal_database=True)


# ---------------------------------------------------------------- il PNG nato (P-4)

def al_png(db: Session, n: Npc, per_id: dict | None) -> list[str]:
    """Ciò che il PNG appena nato riceve per id (P-4), da `scheda["per_id"]` del generatore: i preset da cui è nato
    (`npc_preset`, in ordine), gli spunti pescati (`npc_spunto`) e le abilità dei pezzi (il mestiere al suo grado).
    Riscrive i preset e gli spunti del PNG; un'abilità che conosce già resta com'è. Ritorna gli avvisi."""
    from . import pg_abilita
    if not per_id:
        return []
    db.flush()
    avvisi: list[str] = []
    db.execute(delete(NpcPreset).where(NpcPreset.npc_id == n.id))
    db.execute(delete(NpcSpunto).where(NpcSpunto.npc_id == n.id))
    presenti = set(db.scalars(select(Preset.voce_id).where(Preset.voce_id.in_(per_id.get("preset") or []))))
    for i, pid in enumerate(dict.fromkeys(per_id.get("preset") or [])):
        if pid in presenti:
            db.add(NpcPreset(npc_id=n.id, preset_id=pid, ordine=i))
    visti = set()
    spunti = [(str(e)[:20], int(s)) for e, s in per_id.get("spunti") or []]
    validi = set(db.scalars(select(Voce.id).where(Voce.tipo == "spunto", Voce.id.in_([s for _, s in spunti]))))
    for e, s in spunti:
        if s in validi and (e, s) not in visti:
            visti.add((e, s))
            db.add(NpcSpunto(npc_id=n.id, elenco=e, spunto_id=s))
    db.flush()
    for a in per_id.get("abilita") or []:
        try:
            pg_abilita.dai(db, n, int(a["id"]), grado=int(a.get("grado") or 1))
        except (pg_abilita.IstanzaNonValida, LookupError, ValueError) as ex:
            avvisi.append(str(ex))
    return avvisi


def del_png(db: Session, npc_id: int) -> dict:
    """{preset: [{id, nome}], spunti: [{elenco, id, nome}]}: da che cosa è nato un PNG, per id."""
    pr = db.execute(select(NpcPreset.preset_id, Voce.nome).join(Voce, Voce.id == NpcPreset.preset_id)
                    .where(NpcPreset.npc_id == npc_id).order_by(NpcPreset.ordine)).all()
    sp = db.execute(select(NpcSpunto.elenco, NpcSpunto.spunto_id, Voce.nome).join(Voce, Voce.id == NpcSpunto.spunto_id)
                    .where(NpcSpunto.npc_id == npc_id).order_by(NpcSpunto.elenco, Voce.nome)).all()
    return {"preset": [{"id": i, "nome": nm} for i, nm in pr],
            "spunti": [{"elenco": e, "id": i, "nome": nm} for e, i, nm in sp]}


# ---------------------------------------------------------------- l'editor (P-6)

class PresetNonValido(ValueError):
    pass


# Che cosa un pezzo può essere (tipo della voce) e dove si applica un preset (tipo della voce d'ambito): ciò che il
# motore legge oggi (`dati.Preset._strato`, `componi.applicabili`). Un'organizzazione e un possedimento sono righe del
# mondo (`regno_id`, `possedimento_id`).
TIPI_PEZZO = ("spunto", "abilita", "oggetto", "status")
TIPI_AMBITO = ("razza", "tipo_possedimento", "preset")
ELENCO_MESTIERE = "mestiere"
MAX_PEZZI = 400
MAX_AMBITI = 10


def _voce_di(db: Session, voce_id, tipi: tuple[str, ...], cosa: str) -> Voce:
    v = db.get(Voce, voce_id) if isinstance(voce_id, int) and not isinstance(voce_id, bool) else None
    if v is None or v.tipo not in tipi:
        raise PresetNonValido(f"{cosa}: voce {voce_id} non trovata (serve {', '.join(tipi)}).")
    return v


def _esiste(db: Session, preset_id) -> Preset:
    p = db.get(Preset, preset_id) if isinstance(preset_id, int) and not isinstance(preset_id, bool) else None
    if p is None:
        raise PresetNonValido("Preset non trovato.")
    return p


def _derivati(d, percorso: str = "") -> None:
    if isinstance(d, dict):
        for k, v in d.items():
            if k in D.DERIVATI:
                raise PresetNonValido(f"«{percorso + k}» è un valore derivato: non si scrive, si calcola (app.rules).")
            _derivati(v, f"{percorso}{k}.")
    elif isinstance(d, list):
        for v in d:
            _derivati(v, percorso)


def _dati(d) -> dict:
    if not isinstance(d, dict):
        raise PresetNonValido("«dati»: un oggetto {campo: valore}.")
    _derivati(d)
    fuori = sorted(set(d) - D.CAMPI_PRESET)
    if fuori:
        import difflib
        forse = [f"«{f}» (forse «{m[0]}»?)" if (m := difflib.get_close_matches(f, sorted(D.CAMPI_PRESET), n=1))
                 else f"«{f}»" for f in fuori]
        raise PresetNonValido(f"Campi sconosciuti in «dati»: {', '.join(forse)}.")
    gruppi = d.get("gruppi")
    if gruppi is not None:
        if not isinstance(gruppi, dict) or not all(
                isinstance(k, str) and k.strip() and (v is None or (isinstance(v, int) and not isinstance(v, bool)
                                                                    and 0 <= v <= 50)) for k, v in gruppi.items()):
            raise PresetNonValido("«gruppi»: {nome del gruppo: righe da pescare (0–50) o vuoto = la regola}.")
    return d


def _fonti(f) -> dict:
    if not isinstance(f, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in f.items()):
        raise PresetNonValido("«fonti»: {percorso: «FONTE …» o «PROPOSTA …»}.")
    return {k.strip()[:80]: v.strip()[:500] for k, v in f.items() if k.strip() and v.strip()}


def _intero(x, cosa: str, lo: int, hi: int) -> int | None:
    if x is None:
        return None
    if isinstance(x, bool) or not isinstance(x, (int, float)) or int(x) != x or not lo <= int(x) <= hi:
        raise PresetNonValido(f"{cosa}: un intero da {lo} a {hi}.")
    return int(x)


def _pezzi(db: Session, righe, creata_da: int | None) -> list[dict]:
    """Le righe dei pezzi come le manda l'editor, controllate: la voce per id (uno spunto anche per nome: nasce al
    volo, D6), l'elenco, il modo, il gruppo, il peso, la probabilità, la fascia di grado e la quantità."""
    if not isinstance(righe, list) or len(righe) > MAX_PEZZI:
        raise PresetNonValido(f"«pezzi»: un elenco di al più {MAX_PEZZI} righe.")
    elenchi = {*D.ROSE, *D.ELENCHI, ELENCO_MESTIERE}
    out, visti = [], set()
    for i, r in enumerate(righe, 1):
        dove = f"Pezzo {i}"
        if not isinstance(r, dict):
            raise PresetNonValido(f"{dove}: una riga {{voce_id, elenco, …}}.")
        if r.get("voce_id") is None and str(r.get("nome") or "").strip():
            try:
                v = catalogo.trova(db, "spunto", r["nome"]) or catalogo.crea(
                    db, "spunto", str(r["nome"]), creata_da=creata_da, stato="definita")
            except catalogo.VoceNonValida as ex:
                raise PresetNonValido(f"{dove}: {ex}") from None
        else:
            v = _voce_di(db, r.get("voce_id"), TIPI_PEZZO, dove)
        elenco = r.get("elenco") or None
        if elenco is not None and elenco not in elenchi:
            raise PresetNonValido(f"{dove}: elenco «{elenco}» sconosciuto.")
        if v.tipo == "spunto" and elenco is None and not r.get("gruppo"):
            raise PresetNonValido(f"{dove}: uno spunto va in un elenco («vuole», «sa»…) o in un gruppo.")
        if elenco == ELENCO_MESTIERE and v.tipo != "abilita":
            raise PresetNonValido(f"{dove}: il mestiere è un'abilità.")
        modo = r.get("modo") or "aggiungi"
        if modo not in ("aggiungi", "solo", "togli"):
            raise PresetNonValido(f"{dove}: modo «{modo}» (aggiungi, solo, togli).")
        gruppo = str(r.get("gruppo") or "").strip()[:40] or None
        peso = r.get("peso")
        if peso is not None and (isinstance(peso, bool) or not isinstance(peso, (int, float)) or peso < 0):
            raise PresetNonValido(f"{dove}: il peso è un numero da 0 in su.")
        gmin = _intero(r.get("grado_min"), f"{dove}, grado", 1, 10)
        gmax = _intero(r.get("grado_max"), f"{dove}, grado", 1, 10)
        if gmin is not None and gmax is not None and gmin > gmax:
            raise PresetNonValido(f"{dove}: il grado minimo supera il massimo.")
        qmin = _intero(r.get("quantita_min"), f"{dove}, quantità", 0, 9999)
        qmax = _intero(r.get("quantita_max"), f"{dove}, quantità", 0, 9999)
        if qmin is not None and qmax is not None and qmin > qmax:
            raise PresetNonValido(f"{dove}: la quantità minima supera la massima.")
        chiave = (elenco, gruppo, modo, v.id)
        if chiave in visti:
            raise PresetNonValido(f"{dove}: «{v.nome}» c'è già nello stesso elenco e gruppo.")
        visti.add(chiave)
        out.append({"voce_id": v.id, "elenco": elenco, "modo": modo, "gruppo": gruppo,
                    "peso": float(peso) if peso is not None else None,
                    "probabilita": _intero(r.get("probabilita"), f"{dove}, probabilità", 0, 100),
                    "grado_min": gmin, "grado_max": gmax, "quantita_min": qmin, "quantita_max": qmax})
    return out


def _ambiti(db: Session, righe, preset_id: int | None) -> list[dict]:
    if not isinstance(righe, list) or len(righe) > MAX_AMBITI:
        raise PresetNonValido(f"«ambiti»: un elenco di al più {MAX_AMBITI} righe.")
    out, visti = [], set()
    for i, r in enumerate(righe, 1):
        dove = f"Ambito {i}"
        r = {k: r.get(k) for k in ("voce_id", "regno_id", "possedimento_id")} if isinstance(r, dict) else {}
        pieni = [k for k, v in r.items() if v is not None]
        if len(pieni) != 1:
            raise PresetNonValido(f"{dove}: indica una cosa sola (una voce, un'organizzazione o un possedimento).")
        k = pieni[0]
        if k == "voce_id":
            v = _voce_di(db, r[k], TIPI_AMBITO, dove)
            if v.id == preset_id:
                raise PresetNonValido(f"{dove}: un preset non è l'ambito di sé stesso.")
        elif k == "regno_id" and db.get(Regno, r[k]) is None:
            raise PresetNonValido(f"{dove}: organizzazione {r[k]} non trovata.")
        elif k == "possedimento_id" and db.get(Possedimento, r[k]) is None:
            raise PresetNonValido(f"{dove}: possedimento {r[k]} non trovato.")
        if (k, r[k]) in visti:
            raise PresetNonValido(f"{dove}: c'è già.")
        visti.add((k, r[k]))
        out.append({k: r[k]})
    return out


def _scrivi(db: Session, p: Preset, campi: dict, creata_da: int | None) -> None:
    if "aspetto_id" in campi:
        a = campi["aspetto_id"]
        p.aspetto_id = None if a is None else _voce_di(db, a, ("etichetta",), "Aspetto").id
    if "eredita_id" in campi:
        e = campi["eredita_id"]
        if e is not None:
            _voce_di(db, e, ("preset",), "Eredita da")
            x, visti = e, {p.voce_id}
            while x is not None:
                if x in visti:
                    raise PresetNonValido("«Eredita da» farebbe un giro: un preset non eredita da chi eredita da lui.")
                visti.add(x)
                x = db.scalar(select(Preset.eredita_id).where(Preset.voce_id == x))
        p.eredita_id = e
    if "dati" in campi:
        p.dati = _dati(campi["dati"] or {})
    if "fonti" in campi:
        p.fonti = _fonti(campi["fonti"] or {})
    if "base" in campi:
        try:
            if campi["base"]:
                if FLAG_BASE not in catalogo.flag_di(db, [p.voce_id]).get(p.voce_id, []):
                    catalogo.imposta_flag(db, p.voce, FLAG_BASE)
            else:
                db.execute(delete(VoceFlag).where(VoceFlag.voce_id == p.voce_id, VoceFlag.flag == FLAG_BASE))
        except catalogo.VoceNonValida as ex:
            raise PresetNonValido(str(ex)) from None
    if "pezzi" in campi:
        righe = _pezzi(db, campi["pezzi"] or [], creata_da)
        db.execute(delete(PresetPezzo).where(PresetPezzo.preset_id == p.voce_id))
        for i, r in enumerate(righe):
            db.add(PresetPezzo(preset_id=p.voce_id, ordine=i, **r))
    if "ambiti" in campi:
        righe = _ambiti(db, campi["ambiti"] or [], p.voce_id)
        db.execute(delete(PresetAmbito).where(PresetAmbito.preset_id == p.voce_id))
        for r in righe:
            db.add(PresetAmbito(preset_id=p.voce_id, **r))
    db.flush()


def _controlla(db: Session, p: Preset) -> list[str]:
    """Il preset come lo legge il motore (`controlla.controlla_preset`): gli errori che lo riguardano fermano il
    salvataggio (PresetNonValido), gli avvisi tornano come note. FONTE e PROPOSTA non sono avvisi qui: sono il dato."""
    from .png import controlla as K
    memo.dimentica(db)
    e = K.controlla_preset(per_motore(db))
    mio = f"preset «{p.voce.nome}»"
    errori = [x["testo"] for x in e.errori if x["dove"].startswith(mio)]
    if errori:
        raise PresetNonValido("; ".join(errori[:5]) + (f" (e altri {len(errori) - 5})" if len(errori) > 5 else ""))
    return [x["testo"] for x in e.avvisi if x["dove"].startswith(mio) and x.get("genere") == "avviso"][:10]


def crea(db: Session, nome: str, *, descrizione: str | None = None, creata_da: int | None = None,
         **campi) -> tuple[Preset, list[str]]:
    """Un preset nuovo (voce + preset) con i suoi pezzi e il suo ambito, per id. Il motore lo legge subito."""
    try:
        v = catalogo.crea(db, "preset", nome, descrizione=str(descrizione or "").strip() or None,
                          creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as ex:
        raise PresetNonValido(str(ex)) from None
    p = Preset(voce_id=v.id, voce=v, dati={}, fonti={})
    db.add(p)
    db.flush()
    _scrivi(db, p, campi, creata_da)
    return p, _controlla(db, p)


def modifica(db: Session, preset_id: int, *, creata_da: int | None = None, **campi) -> tuple[Preset, list[str]]:
    """Cambia un preset: cambiano solo i campi indicati; pezzi e ambiti si mandano interi. I PNG già nati restano come
    sono (la loro scheda è la loro); i prossimi nascono dal preset nuovo."""
    p = _esiste(db, preset_id)
    try:
        if "nome" in campi:
            catalogo.rinomina(db, p.voce, campi.pop("nome"))
        if "descrizione" in campi:
            catalogo.descrivi(db, p.voce, str(campi.pop("descrizione") or "").strip() or None)
    except catalogo.VoceNonValida as ex:
        raise PresetNonValido(str(ex)) from None
    _scrivi(db, p, campi, creata_da)
    catalogo.definisci(db, p.voce)
    return p, _controlla(db, p)


def archivia(db: Session, preset_id: int, archiviata: bool = True) -> Preset:
    """Un preset archiviato non si applica più a chi nasce (il motore legge solo i preset vivi); chi ne è nato lo
    ricorda (`npc_preset`)."""
    p = _esiste(db, preset_id)
    catalogo.imposta_stato(db, p.voce, archiviata)
    return p


def definizioni(db: Session) -> list[dict]:
    """I preset per l'editor (archiviati compresi), per id: aspetto, eredità, base, `dati`, `fonti`, pezzi e ambiti
    con il nome accanto all'id, e quanti PNG ne sono nati."""
    from sqlalchemy import func
    righe = list(db.scalars(select(Preset).join(Voce, Voce.id == Preset.voce_id).order_by(Voce.nome_norm)))
    ids = [p.voce_id for p in righe]
    base = set(db.scalars(select(VoceFlag.voce_id).where(VoceFlag.flag == FLAG_BASE, VoceFlag.voce_id.in_(ids))))
    nomi = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.tipo.in_(
        ("preset", "spunto", "etichetta", "abilita", "oggetto", "status", "razza", "tipo_possedimento")))).all())
    tipi = dict(db.execute(select(Voce.id, Voce.tipo).where(Voce.tipo.in_(
        ("preset", "spunto", "abilita", "oggetto", "status", "razza", "tipo_possedimento")))).all())
    regni = dict(db.execute(select(Regno.voce_id, Voce.nome).join(Voce, Voce.id == Regno.voce_id)).all())
    posse = dict(db.execute(select(Possedimento.id, Possedimento.nome)).all())
    nati = dict(db.execute(select(NpcPreset.preset_id, func.count()).group_by(NpcPreset.preset_id)).all())
    pezzi: dict[int, list[dict]] = {}
    for x in db.scalars(select(PresetPezzo).where(PresetPezzo.preset_id.in_(ids))
                        .order_by(PresetPezzo.preset_id, PresetPezzo.ordine, PresetPezzo.id)):
        pezzi.setdefault(x.preset_id, []).append({
            "voce_id": x.voce_id, "tipo": tipi.get(x.voce_id), "nome": nomi.get(x.voce_id), "elenco": x.elenco,
            "modo": x.modo, "gruppo": x.gruppo, "peso": x.peso, "probabilita": x.probabilita,
            "grado_min": x.grado_min, "grado_max": x.grado_max,
            "quantita_min": x.quantita_min, "quantita_max": x.quantita_max})
    ambiti: dict[int, list[dict]] = {}
    for a in db.scalars(select(PresetAmbito).where(PresetAmbito.preset_id.in_(ids)).order_by(PresetAmbito.id)):
        if a.voce_id is not None:
            r = {"voce_id": a.voce_id, "tipo": tipi.get(a.voce_id), "nome": nomi.get(a.voce_id)}
        elif a.regno_id is not None:
            r = {"regno_id": a.regno_id, "tipo": "organizzazione", "nome": regni.get(a.regno_id)}
        else:
            r = {"possedimento_id": a.possedimento_id, "tipo": "possedimento", "nome": posse.get(a.possedimento_id)}
        ambiti.setdefault(a.preset_id, []).append(r)
    return [{"id": p.voce_id, "nome": p.voce.nome, "alias": [], "descrizione": p.voce.descrizione,
             "archiviata": p.voce.stato == "archiviata", "stato": p.voce.stato,
             "aspetto_id": p.aspetto_id, "aspetto": nomi.get(p.aspetto_id) if p.aspetto_id else None,
             "eredita_id": p.eredita_id, "eredita": nomi.get(p.eredita_id) if p.eredita_id else None,
             "base": p.voce_id in base, "dati": p.dati or {}, "fonti": p.fonti or {},
             "pezzi": pezzi.get(p.voce_id, []), "ambiti": ambiti.get(p.voce_id, []),
             "nati": nati.get(p.voce_id, 0)} for p in righe]


def per_editor(db: Session) -> dict:
    """Ciò fra cui l'editor sceglie, per id: le etichette (l'aspetto), gli spunti con le loro etichette, le voci che
    un pezzo o un ambito può indicare; e il telaio del motore (elenchi, scale, campi, gradi, atteggiamenti, conta)."""
    from . import regole as RG

    def voci(*tipi):
        return [{"id": i, "nome": n, "tipo": t} for i, n, t in db.execute(
            select(Voce.id, Voce.nome, Voce.tipo).where(Voce.tipo.in_(tipi), Voce.stato != "archiviata")
            .order_by(Voce.nome_norm))]
    etichette_di: dict[int, list[int]] = {}
    for v, e in db.execute(select(VoceEtichetta.voce_id, VoceEtichetta.etichetta_id)
                           .join(Voce, Voce.id == VoceEtichetta.voce_id).where(Voce.tipo == "spunto")):
        etichette_di.setdefault(v, []).append(e)
    spunti = [{**s, "etichette": etichette_di.get(s["id"], [])} for s in voci("spunto")]
    conta = list(D.regole_dal_catalogo(RG.png(db)).get("conta") or {})
    return {
        "etichette": voci("etichetta"), "spunti": spunti,
        "pezzi": voci("abilita", "oggetto", "status"),
        "ambiti": voci(*TIPI_AMBITO) + [
            {"regno_id": i, "nome": n, "tipo": "organizzazione"} for i, n in db.execute(
                select(Regno.voce_id, Voce.nome).join(Voce, Voce.id == Regno.voce_id)
                .where(Voce.stato != "archiviata").order_by(Voce.nome_norm))] + [
            {"possedimento_id": i, "nome": n, "tipo": "possedimento"} for i, n in db.execute(
                select(Possedimento.id, Possedimento.nome).order_by(Possedimento.nome))],
        "telaio": {"rose": D.ROSE, "elenchi": D.ELENCHI, "testi": D.TESTI, "scale": D.SCALE,
                   "statistiche": D.STATISTICHE, "atteggiamenti": D.ATTEGGIAMENTI, "gradi": D.GRADI,
                   "campi": sorted(D.CAMPI_PRESET), "conta": conta, "mestiere": ELENCO_MESTIERE},
    }
