"""**Creare più cose insieme** (D496, proposta 1 della prima serata del tavolo): in una richiesta sola il Master (o
l'assistente che lavora per lui, oggi un subagente, domani un modello nel programma) crea PNG, persone segnaposto,
legami fra loro e con chi c'è già, e iscrizioni alle organizzazioni.

È uno **strumento strutturato**, non un testo da interpretare: chi chiama ha già deciso nomi, ruoli e legami; il
programma li controlla con le stesse regole della creazione una alla volta. I PNG nascono dal generatore (gli strati:
ruolo, età, razza, luogo), con i campi scritti che vincono su quelli pescati, come nella scheda «Nuovo».

- **Riferimenti nella richiesta:** ogni PNG e ogni persona ha un `rif` (es. «madre»); legami e membri li indicano con
  `@rif`. Chi c'era già si indica con la sua chiave della mappa (`pg:3`, `png:12`, `per:4`, `org:7`, `pos:2`).
- **Tutto o niente:** se una riga è rifiutata non nasce niente, e il rifiuto dice quale («Legame 3 di 5: …»).
- **Prova:** con `prova` tutto viene controllato e mostrato, poi annullato: nessuna riga resta.
- **Segnaposto (D496, risposta 1):** una persona scritta dal Master è un nodo della mappa senza scheda; quando serve
  diventa un PNG dalla mappa («Crea il PNG»), con i suoi legami.
- **Parentele (risposta 5):** sono un tipo di legame come gli altri; il tipo si crea nella gestione dei legami.
"""
from __future__ import annotations

import re
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Legame, MappaPersona

MAX_RIGHE = 60
RIF = re.compile(r"^[a-z0-9][a-z0-9_-]{0,29}$")


class CreaNonValido(ValueError):
    """Il rifiuto: niente è stato creato."""


def _msg(ex: Exception) -> str:
    return str(ex.detail) if isinstance(ex, HTTPException) else str(ex)


def strati_per_id(db: Session, r: dict[str, Any], cat) -> dict[str, str]:
    """**Gli strati di un PNG indicati per id** (D515, P-4, P-6) come le chiavi del generatore: `ruolo_id` ed `eta_id`
    sono preset, `razza_id` una razza, `regno_id` un regno, `insediamento_id` un tipo di possedimento;
    `possedimento_id` (o `zona_id`, che non colloca il PNG) dà il regno, il tipo di luogo e la zona che la riga non
    scrive. Un id che non indica niente è un rifiuto. Le rotte di Mondo › PNG (`/api/png/componi`, `nuovo`, `comparse`) lo usano allo stesso modo."""
    from ..models import Possedimento, Voce
    from ..png import dati as D
    out: dict[str, str] = {}
    for campo, chiave, elenco in (("ruolo_id", "ruolo", cat.ruoli), ("eta_id", "eta", cat.eta)):
        if r.get(campo) is not None:
            k = next((k for k, p in elenco.items() if p.id == r[campo]), None)
            if k is None:
                raise CreaNonValido(f"{campo} {r[campo]}: non è un preset di questo aspetto.")
            out[chiave] = k
    if r.get("razza_id") is not None:
        k = next((k for k, i in cat.razze_id.items() if i == r["razza_id"] and k in cat.razze), None)
        if k is None:
            raise CreaNonValido(f"razza_id {r['razza_id']}: nessun preset per questa razza.")
        out["razza"] = k
    regni = {(v or {}).get("id"): k for k, v in (cat.regni.dati or {}).items()}
    if r.get("regno_id") is not None:
        if r["regno_id"] not in regni:
            raise CreaNonValido(f"regno_id {r['regno_id']}: il regno non ha una chiave dei preset.")
        out["regno"] = regni[r["regno_id"]]
    if r.get("insediamento_id") is not None:
        k = next((k for p in cat.preset for (g, k), (_, i) in zip(p.ambiti, p.ambiti_id)
                  if g == "insediamento" and i == r["insediamento_id"]), None)
        if k is None:
            raise CreaNonValido(f"insediamento_id {r['insediamento_id']}: nessun preset per questo tipo di luogo.")
        out["insediamento"] = k
    campo = "possedimento_id" if r.get("possedimento_id") is not None else "zona_id"
    if r.get(campo) is not None:
        p = db.get(Possedimento, r[campo])
        if p is None:
            raise CreaNonValido(f"{campo} {r[campo]}: non trovato.")
        zona = D.slug(p.nome)
        if not (r.get("zona") or r.get("regno") or "regno" in out):
            if zona in (cat.zone.dati or {}):
                out["zona"] = zona
            elif p.regno_id in regni:
                out["regno"] = regni[p.regno_id]
        v = db.get(Voce, p.tipo_id)
        tipo = D.chiave(v.nome) if v is not None else None
        if not (r.get("insediamento") or "insediamento" in out) and tipo in cat.tipi_luogo and "zona" not in out:
            out["insediamento"] = tipo
    return out


def crea(db: Session, data: dict[str, Any], *, cat, usati: set[str], partita: str) -> dict:
    """Crea tutto o niente. `data`: {png: [...], persone: [...], legami: [...], membri: [...], prova?: bool}.
    → {png, persone, legami, membri, testo, prova}."""
    from ..png import archivio
    from ..png import genera as G
    from ..png.componi import ErroreStrato
    from . import legami as L
    from . import organizzazioni as RO
    from .. import organizzazioni as OR
    from ..serialize import npc_out

    png_in, per_in = data.get("png") or [], data.get("persone") or []
    leg_in, mem_in = data.get("legami") or [], data.get("membri") or []
    if not (png_in or per_in or leg_in or mem_in):
        raise CreaNonValido("Niente da creare: scrivi almeno un PNG, una persona, un legame o un membro.")
    if max(len(png_in), len(per_in), len(leg_in), len(mem_in)) > MAX_RIGHE:
        raise CreaNonValido(f"Al più {MAX_RIGHE} righe per sezione.")
    rif: dict[str, str] = {}
    for sez, righe in (("PNG", png_in), ("Persona", per_in)):
        for i, r in enumerate(righe, 1):
            k = str(r.get("rif") or "")
            if not RIF.match(k):
                raise CreaNonValido(f"{sez} {i}: il rif è fatto di lettere minuscole, cifre, - e _ (es. «madre»).")
            if k in rif:
                raise CreaNonValido(f"{sez} {i}: il rif «{k}» è già usato nella richiesta.")
            rif[k] = ""

    def chiave(x: str, dove: str) -> str:
        x = str(x or "").strip()
        if x.startswith("@"):
            if x[1:] not in rif:
                raise CreaNonValido(f"{dove}: «{x}» non è un rif della richiesta.")
            return rif[x[1:]]
        return x

    out: dict[str, list] = {"png": [], "persone": [], "legami": [], "membri": []}
    sp = db.begin_nested()
    sezione, n_riga, tot = "PNG", 0, len(png_in)
    try:
        # 1. i PNG, dal generatore
        for n_riga, r in enumerate(png_in, 1):
            r = {**r, **strati_per_id(db, r, cat)}
            if not r.get("ruolo"):
                raise CreaNonValido("scrivi il ruolo (`ruolo` o `ruolo_id`).")
            bozza = {k: r.get(k) for k in ("ruolo", "eta", "razza", "regno", "insediamento", "zona", "ritocchi", "seme",
                                            "nome", "livello", "genere", "campi") if r.get(k) is not None}
            bozza.setdefault("eta", "adulto")
            bozza.setdefault("razza", "umano")
            g = G.da_bozza(bozza, usati, cat=cat)
            if g["scheda"] is None:
                raise CreaNonValido("; ".join(g["errori"]))
            s = g["scheda"]
            s["stato"] = {partita: dict(s["stato_iniziale"])}
            n = archivio.salva(db, s)
            usati.add(n.name)
            if r.get("possedimento_id") is not None:
                archivio.colloca(db, n, r["possedimento_id"])
            rif[r["rif"]] = f"png:{n.id}"
            o = npc_out(n)
            out["png"].append({"rif": r["rif"], "key": f"png:{n.id}", "id": n.id, "nome": n.name, "livello": n.level,
                               "ruolo": n.role, "razza": o.get("race", ""), "possedimento": o.get("possedimento"),
                               "avvisi": g.get("avvisi", [])})
        # 2. le persone segnaposto del Master
        sezione, tot = "Persona", len(per_in)
        gia = {p.nome.lower() for p in db.scalars(select(MappaPersona).where(MappaPersona.char_id.is_(None)))}
        for n_riga, r in enumerate(per_in, 1):
            nome = " ".join(str(r.get("nome") or "").split())[:L.NOME_MAX]
            if not nome:
                raise CreaNonValido("dai un nome alla persona.")
            if nome.lower() in gia:
                raise CreaNonValido(f"«{nome}» c'è già nella mappa del Master.")
            if len(gia) >= L.MAX_PERSONE_MASTER:
                raise CreaNonValido("il Master ha già scritto troppe persone.")
            gia.add(nome.lower())
            p = MappaPersona(char_id=None, nome=nome, nota=" ".join(str(r.get("nota") or "").split())[:L.NOTA_MAX],
                             created_at=L.now())
            db.add(p)
            db.flush()
            rif[r["rif"]] = f"per:{p.id}"
            out["persone"].append({"rif": r["rif"], "key": f"per:{p.id}", "id": p.id, "nome": p.nome})
        # 3. i legami, del Master, visibili a nessuno salvo `visibile_a`
        sezione, tot = "Legame", len(leg_in)
        ctx = L.Ctx(db)
        for n_riga, r in enumerate(leg_in, 1):
            da, a = chiave(r.get("da"), "da"), chiave(r.get("a"), "a")
            da, a = L.controlla_capi(ctx, None, da, a)
            tipo = r.get("tipo_id")  # D519: un tipo del catalogo, per id
            if isinstance(tipo, bool) or not isinstance(tipo, int):
                raise CreaNonValido("scrivi il tipo del legame (`tipo_id`).")
            L.tipo_ok(ctx.tipi, tipo)
            if L._uguale(ctx, None, da, a, tipo):
                raise CreaNonValido("questo legame c'è già.")
            nota = " ".join(str(r.get("nota") or "").split())[:L.NOTA_MAX]
            l = Legame(char_id=None, autore_id=data["autore_id"], da=da, a=a, tipo_id=tipo, nota=nota,
                       reciproco=bool(r.get("reciproco", False)), created_at=L.now(), updated_at=L.now())
            db.add(l)
            db.flush()
            quali = [int(x) for x in r.get("visibile_a") or []]
            L._applica_visibilita(ctx, l, "alcuni" if quali else "nessuno", L.pg_validi(ctx, quali) if quali else None)
            ctx.legami.append(l)
            out["legami"].append({"id": l.id, "da": da, "a": a, "tipo": tipo,
                                  "da_nome": L.nodo(ctx, ctx.canon(da, None), None)["nome"],
                                  "a_nome": L.nodo(ctx, ctx.canon(a, None), None)["nome"]})
        # 4. i membri delle organizzazioni
        sezione, tot = "Membro", len(mem_in)
        for n_riga, r in enumerate(mem_in, 1):
            k = chiave(r.get("chi"), "chi")
            m = re.match(r"^(pg|png):([1-9][0-9]{0,9})$", k)
            if not m:
                raise CreaNonValido("un membro è un PG (pg:N) o un PNG (png:N o @rif).")
            org = OR.org(db, r.get("organizzazione_id"))
            chi = OR.risolvi_portatore(db, {"tipo": "pg" if m.group(1) == "pg" else "npc", "id": int(m.group(2))})
            OR.entra(db, org, chi, rango_id=r.get("rango_id"))
            RO._dopo(db, org, chi)
            out["membri"].append({"chi": k, "nome": chi.name, "organizzazione": org.voce.nome,
                                  "organizzazione_id": org.voce_id})
    except (CreaNonValido, ErroreStrato, ValueError, LookupError, OverflowError, HTTPException,
            OR.Conflitto, OR.OrganizzazioneNonValida, archivio.LuogoNonValido) as ex:
        sp.rollback()
        raise CreaNonValido(f"Niente è stato creato. {sezione} {n_riga} di {tot}: {_msg(ex)}") from None
    # D515 (risposta 2): ciò che le fonti del contesto (il luogo, il suo tipo, le organizzazioni, i ranghi) danno a
    # ogni PNG nato qui; con la prova è la proposta, che il Master vede prima di salvare
    from .. import fonti_mondo
    from ..models import Npc
    for x in out["png"]:
        n = db.get(Npc, x["id"])
        x["dal_contesto"] = fonti_mondo.del_portatore(db, n) if n is not None else []
    parti = [f"{len(v)} {k}" for k, v in (("PNG", out["png"]), ("persone", out["persone"]), ("legami", out["legami"]),
                                          ("membri", out["membri"])) if v]
    if data.get("prova"):
        sp.rollback()
        out["testo"] = "Prova riuscita, niente salvato: " + ", ".join(parti)
    else:
        sp.commit()
        out["testo"] = "Creati " + ", ".join(parti)
    out["prova"] = bool(data.get("prova"))
    return out
