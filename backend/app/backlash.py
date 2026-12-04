"""Il backlash dai dati (D391; revisione 0095).

Il calcolo è una funzione sola, pura, in app/rules.py: `backlash_fattori` (lo scarto, la sfera pura, la coppia
peggiore, dai dati del catalogo) e `backlash_esito` (i punti con i modificatori, la probabilità, la gravità, la fascia).
La usano il motore al lancio, l'uso registrato a mano (app/uso.py) e la stima della Forgia (app/forge.py), con gli
stessi pezzi. Qui stanno solo le letture dal database che le servono:

- `regole_di`: i numeri delle regole (`regole.backlash`) con **lo status di ogni fascia**, per id: lo status di base
  del flag `backlash_<fascia>` (app/status.py, `FLAG_DI_BASE`), mai per nome. Una fascia senza status ha `status_id`
  vuoto: il backlash avviene lo stesso, e il registro lo dice.
- `pezzi`: i fattori dei dati per le sfere dell'incantesimo (per id) e il loro grado nel paradigma.
- `fonti`: gli status e le abilità passive del catalogo che portano una riga `rischio_backlash` (D391: i fattori
  situazionali sono modificatori). La Forgia li elenca da qui: nessun elenco scritto nel codice; la stima li conta
  con `rules.backlash_mods_ipotetici`.
- `assicura_seed`: il seme della revisione 0095 (le fasce, gli status situazionali, la protezione), della 0096 (lo
  status «Apoteosi»: solo un dato) e della 0097 (D395: ciò che fa ogni fascia, i malus delle fasce, «Apoteosi» con
  il tetto 0, la protezione che toglie l'intensità) su un DB nuovo.
- **Ciò che fa una fascia** (D395) è il valore del flag della fascia sullo status (`voce_flag.valore`): `regole_di`
  lo mette in `fasce[].effetto`, e `rules.backlash_esito` lo legge con la funzione unica.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import calcolo, memo, regole, rules, sfere
from . import modificatori as MOD
from . import status as ST
from .models import Abilita, Modificatore, Voce, VoceFlag


def _revisione(file: str):
    """Una revisione che porta il seme del backlash (0095, 0096): un dato solo per i DB nuovi e quelli migrati."""
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> dict:
    """Le fasce, gli status situazionali e «Protezione dal backlash» (revisione 0095), poi lo status «Apoteosi»
    (revisione 0096), su un DB che non li ha (dopo gli status di partenza). Ritorna gli id."""
    db.flush()
    ids = _revisione("0095_backlash.py").semina(db.connection())
    ids.update(_revisione("0096_apoteosi.py").semina(db.connection()))
    _revisione("0097_backlash_fasce.py").semina(db.connection())
    memo.dimentica(db)
    return ids


def regole_di(db: Session, tab: Mapping | None = None) -> dict:
    """I numeri del backlash (`regole.backlash`) con lo status di ogni fascia (`fasce[].status_id`), trovato dal flag
    della fascia (lo status di base). `tab` = la tabella degli status del motore, se chi chiama ce l'ha già."""
    base = ((tab if tab is not None else ST.per_scontro(db)).get("base") or {})
    r = regole.backlash(db)
    fasce = []
    for f in r["fasce"]:
        flag = rules.FLAG_FASCIA + f["chiave"]
        sid = base.get(flag)
        riga = db.get(VoceFlag, (sid, flag)) if sid is not None else None
        # D395: ciò che fa la fascia, dal valore del suo flag sullo status (mai dal nome)
        fasce.append({**f, "status_id": sid, "effetto": rules.effetto_fascia(riga.valore if riga is not None else None)})
    return {**r, "fasce": fasce}


def pezzi(db: Session, sfere_gradi: Iterable[tuple[int, Any]], richiesto: Any, regole_bl: Mapping,
          defs: list[dict] | None = None) -> dict:
    """I fattori dei dati (`rules.backlash_fattori`) per le sfere indicate per id, con il loro grado nel paradigma
    (`sfere_gradi` = [(id della sfera, grado o None)]; un grado None = non si sa: niente scarto). Porta anche `sfere`,
    le definizioni delle sole sfere dell'incantesimo: con loro il motore rifà gli stessi conti senza il database."""
    coppie = list(sfere_gradi)
    defs = defs if defs is not None else sfere.definizioni(db)
    per_id = {s["id"]: s for s in defs}
    mie = [per_id[i] for i, _ in coppie if i in per_id]
    spheres = [{"s": s["key"]} for s in mie]
    gradi = None if any(g is None for _, g in coppie) else {per_id[i]["key"]: g for i, g in coppie if i in per_id}
    out = rules.backlash_fattori(spheres, richiesto, gradi, mie, dict(regole_bl))
    return {**out, "sfere": [{k: s[k] for k in ("id", "key", "flags", "compat", "giudizi")} for s in mie]}


def fonti(db: Session) -> list[dict]:
    """Gli status e le abilità passive del catalogo (non archiviati) che portano almeno una riga `rischio_backlash`,
    proprie o ereditate: [{id, tipo (`status` o `abilita`), nome, righe [righe per il calcolo], testo}]. Sono i
    fattori situazionali del backlash (D391): la Forgia li offre da qui, e la stima li conta con la funzione unica."""
    out = []
    for d in ST.definizioni(db):
        righe = [r for r in [*(d.get("modificatori_ereditati") or ()), *(d.get("modificatori") or ())]
                 if r.get("bersaglio_tipo") == calcolo.RISCHIO_BACKLASH]
        if righe and not d["archiviata"]:
            out.append({"id": d["id"], "tipo": "status", "nome": d["nome"], "righe": [_riga(r) for r in righe],
                        "testo": "; ".join(r.get("testo") or "" for r in righe)})
    passive = db.execute(select(Modificatore, Voce.nome).join(Abilita, Abilita.voce_id == Modificatore.voce_id)
                         .join(Voce, Voce.id == Modificatore.voce_id)
                         .where(Modificatore.bersaglio_tipo == calcolo.RISCHIO_BACKLASH, Abilita.sottotipo == "passiva",
                                Voce.stato != "archiviata").order_by(Voce.nome_norm, Modificatore.id)).all()
    per_voce: dict[int, dict] = {}
    for m, nome in passive:
        e = per_voce.setdefault(m.voce_id, {"id": m.voce_id, "tipo": "abilita", "nome": nome, "righe": [], "testo": ""})
        e["righe"].append(_riga(m))
    for e in per_voce.values():
        e["testo"] = "; ".join(MOD.testo(r) for r in e["righe"])
    return out + list(per_voce.values())


def _riga(r: Any) -> dict:
    g = (lambda k: r.get(k)) if isinstance(r, Mapping) else (lambda k: getattr(r, k))
    return {"id": g("id"), "bersaglio_tipo": g("bersaglio_tipo"), "tipo": g("tipo"), "valore": g("valore"),
            "statistica_id": None, "risorsa_id": None, "status_id": None, "derivata": None, "parametro": None,
            "abilita_id": None, "fattore_intensita": g("fattore_intensita")}
