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

from . import memo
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
    l'identità dei regni (D289). Gli stessi oggetti del motore che leggeva i file YAML (`dati.catalogo`)."""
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
