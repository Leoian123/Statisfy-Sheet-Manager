"""Composizione dei preset (D515): la base e i preset scelti (ruolo, età), poi quelli che si applicano per **ambito**
(razza, regno, insediamento, zona, varianti), dal meno al più specifico; i ritocchi su tutto.

Il risultato non è una persona: è lo stampo composto, con accanto a ogni valore lo strato che l'ha deciso
(«da»), il file e la riga («dove») e il commento FONTE/PROPOSTA («nota»). `genera.py` pesca da qui.

Chi vince (prompt §3): i ritocchi su tutto (il controllo avvisa e obbedisce); la scheda di zona e il regno sui preset
per ciò che nominano; lo strato più specifico sul più generico; fra due fasce di livello l'intersezione, e se è
vuota la più bassa.
"""
from __future__ import annotations

import math
import re
from copy import deepcopy
from typing import Any

from . import dati as D

ORDINE = ["ruolo", "eta", "razza", "luogo", "ritocchi"]
SCALARI = ["corporatura", "addestramento", "ricchezza"]
TUTTI_ELENCHI = D.ROSE + D.ELENCHI


class ErroreStrato(ValueError):
    """Uno strato richiesto non esiste nel catalogo."""


# ---------------------------------------------------------------------------------------------------------------
# Ritocchi: righe libere («ex soldato», «livello 61») o chiavi esplicite. Una riga che non è un campo è un motivo.
# ---------------------------------------------------------------------------------------------------------------
LIVELLO_MAX = 999        # come il wizard della Forgia e le API: oltre non è un PNG ma un dio fuori scala
ANNI_MAX = 10_000        # anni apparenti: un tetto solo per non far esplodere i conti
RITOCCHI_MAX = 20
RITOCCO_LUNGO = 120


def leggi_ritocchi(ritocchi: list | dict | None) -> dict:
    """Le righe libere diventano campi o motivi. I numeri sono riportati nei limiti (livello 1-999, anni 0-10.000);
    una fascia scritta al contrario («livello 40-30») si raddrizza. Ciò che non si può usare finisce in `scartati`."""
    out: dict[str, Any] = {"motivi": [], "profilo": {}, "righe": [], "scartati": []}
    voci = ritocchi if isinstance(ritocchi, list) else [ritocchi] if isinstance(ritocchi, (str, dict)) and ritocchi else []
    if len(voci) > RITOCCHI_MAX:
        out["scartati"].append(f"più di {RITOCCHI_MAX} ritocchi: tengo i primi {RITOCCHI_MAX}")
        voci = voci[:RITOCCHI_MAX]
    for v in voci:
        if isinstance(v, dict):
            v = {str(k): x for k, x in v.items() if isinstance(x, (str, int, float, dict)) and not isinstance(x, bool)}
            for k, x in v.items():
                if k == "motivo":
                    out["motivi"].append(str(x)[:RITOCCO_LUNGO])
                elif k == "profilo" and isinstance(x, dict):
                    out["profilo"].update({str(a): str(b) for a, b in x.items()})
                elif k == "livello" and isinstance(x, (int, float)):
                    out["livello"] = [_lv(x), _lv(x)]
                elif k == "anni" and isinstance(x, (int, float)):
                    out["anni"] = max(0, min(ANNI_MAX, int(x)))
                elif k in ("corporatura", "addestramento", "ricchezza", "conta", "genere", "nome", "mestiere", "grado", "voce"):
                    out[k] = str(x).strip()[:RITOCCO_LUNGO]
                else:
                    out["scartati"].append(f"ritocco «{k}» sconosciuto")
            out["righe"].append(", ".join(f"{k} {x}" for k, x in v.items())[:RITOCCO_LUNGO])
            continue
        if not isinstance(v, (str, int, float)) or isinstance(v, bool):
            continue
        t = " ".join(str(v).split())[:RITOCCO_LUNGO]
        if not t:
            continue
        out["righe"].append(t)
        m = re.fullmatch(r"(?i)livello\s+(-?\d{1,9})(?:\s*-\s*(-?\d{1,9}))?", t)
        if m:
            a, b = _lv(int(m[1])), _lv(int(m[2] or m[1]))
            out["livello"] = [min(a, b), max(a, b)]
            continue
        m = re.fullmatch(r"(?i)anni\s+(-?\d{1,9})", t)
        if m:
            out["anni"] = max(0, min(ANNI_MAX, int(m[1])))
            continue
        m = re.fullmatch(r"(?i)(STR|DEX|VIT|INT)\s+(bassa|media|alta)", t)
        if m:
            out["profilo"][m[1].upper()] = m[2].lower()
            continue
        m = re.fullmatch(r"(?i)grado\s+([IVX]+)", t)
        if m and m[1].upper() in D.GRADI:
            out["grado"] = m[1].upper()
            continue
        m = re.fullmatch(r"(?i)(corporatura|addestramento|ricchezza|conta|genere|nome|mestiere)\s*:?\s+(.+)", t)
        if m:
            out[m[1].lower()] = m[2].strip()
            continue
        m = re.fullmatch(r"(?i)motivo\s*:\s*(.+)", t)
        out["motivi"].append(m[1].strip() if m else t)
    out["motivi"] = list(dict.fromkeys(out["motivi"]))   # «ex soldato» due volte resta un motivo solo
    return out


def _lv(x: int | float) -> int:
    return max(1, min(LIVELLO_MAX, int(x)))


# ---------------------------------------------------------------------------------------------------------------
# Stato della composizione
# ---------------------------------------------------------------------------------------------------------------
class Composizione:
    def __init__(self, cat: D.Catalogo, strati: dict, ritocchi: dict):
        self.cat = cat
        self.strati = strati
        self.ritocchi = ritocchi
        self.campi: dict[str, dict] = {}
        self.elenchi: dict[str, list[dict]] = {k: [] for k in TUTTI_ELENCHI}
        pc = cat.regole.dati.get("primo_contatto") or {}
        self.atteggiamento = {"pesi": {k: float(pc.get(k, 0)) for k in D.ATTEGGIAMENTI},
                              "storia": [_o("regole", cat.regole, "primo_contatto")]}
        self.bloccati: set[str] = set()
        self.avvisi: list[str] = []
        self.errori: list[str] = []
        self.motivo_richiesto: list[str] = []
        self.canone: list[str] = []
        self.applicati: list[D.Preset] = []   # D515: i preset che si applicano, nell'ordine

    # -- campi singoli --
    def metti(self, campo: str, valore, origine: dict, forza: bool = False) -> None:
        if campo in self.bloccati and not forza:
            return
        prima = self.campi.get(campo)
        self.campi[campo] = {"valore": valore, **origine, "prima": prima["valore"] if prima else None}

    def valore(self, campo: str, default=None):
        c = self.campi.get(campo)
        return c["valore"] if c else default

    # -- applicazione di uno strato --
    def applica(self, etichetta: str, f, base: tuple, d: dict) -> None:
        if not isinstance(d, dict):
            return
        for k, v in d.items():
            p = base + (k,)
            o = _o(etichetta, f, *p)
            if k in SCALARI:
                self._scala(k, v, o, D.SCALE[k], etichetta)
            elif k == "conta":
                self.metti("conta", v, o)
            elif k == "profilo" and isinstance(v, dict):
                for s, x in v.items():
                    self._scala(f"profilo.{s}", x, _o(etichetta, f, *p, s), D.SCALE["profilo"], etichetta)
            elif k == "numeri" and isinstance(v, dict):
                self.applica(etichetta, f, p, v)
            elif k == "mestiere":
                self._mestiere(v, f, p, etichetta)
            elif k in D.TESTI and k != "descrizione":
                self.metti(k, v, o)
            elif k == "rose" and isinstance(v, dict):
                for r, x in v.items():
                    self._lista(r, x, f, p + (r,), etichetta)
            elif k in D.ELENCHI:
                self._lista(k, v, f, p, etichetta)
            elif k == "atteggiamento" and isinstance(v, dict):
                for a, x in v.items():
                    if a in self.atteggiamento["pesi"]:
                        self.atteggiamento["pesi"][a] += float(x or 0)
                if v:
                    self.atteggiamento["storia"].append({**o, "sposta": v})
            elif k == "canone":
                self.canone += [str(x) for x in (v if isinstance(v, list) else [v])]
            elif k == "richiede_motivo":
                self.motivo_richiesto.append(f"{etichetta}: {v}")

    def _scala(self, campo: str, v, o: dict, scala: list, etichetta: str) -> None:
        if isinstance(v, dict) and "sposta" in v:
            att = self.valore(campo)
            if att is None or isinstance(att, list):
                return
            i = scala.index(att) + int(v["sposta"]) if att in scala else None
            if i is None:
                return
            nuovo = scala[max(0, min(len(scala) - 1, i))]
            if campo in self.bloccati:
                return
            self.metti(campo, nuovo, {**o, "sposta": int(v["sposta"])})
        else:
            self.metti(campo, v, o)
            if v == "nessuno" and etichetta.startswith("età"):
                self.bloccati.add(campo)

    def _mestiere(self, v, f, p: tuple, etichetta: str) -> None:
        o = _o(etichetta, f, *p)
        if v == "nessuno" or v is None:
            self.metti("mestiere.nome", None, o)
            self.metti("mestiere.grado", None, o)
            self.metti("mestiere.abilita_id", None, o)
            if etichetta.startswith("età"):
                self.bloccati |= {"mestiere.nome", "mestiere.grado", "mestiere.abilita_id"}
            return
        if not isinstance(v, dict):
            return
        if "nome" in v:
            self.metti("mestiere.nome", v["nome"], _o(etichetta, f, *p, "nome"))
            # D515: il mestiere che è una skill del catalogo (risposta 3) porta il suo id; un testo no
            self.metti("mestiere.abilita_id", v.get("abilita_id"), _o(etichetta, f, *p, "nome"))
        g = v.get("grado")
        if isinstance(g, dict) and "sposta" in g:
            att = self.valore("mestiere.grado")
            if att and "mestiere.grado" not in self.bloccati:
                n = int(g["sposta"])
                nuovo = [_grado(att[0], n), _grado(att[1], n)]
                self.metti("mestiere.grado", nuovo, {**_o(etichetta, f, *p, "grado"), "sposta": n})
        elif isinstance(g, list):
            self.metti("mestiere.grado", [str(x) for x in g], _o(etichetta, f, *p, "grado"))

    def _lista(self, k: str, v, f, p: tuple, etichetta: str) -> None:
        if k not in self.elenchi:
            return
        voci = self.elenchi[k]
        def nuova(x, i):
            return {"voce": str(x), **_o(etichetta, f, *p, *([i] if i is not None else []))}
        if isinstance(v, list):
            gia = {x["voce"] for x in voci}
            voci += [nuova(x, i) for i, x in enumerate(v) if str(x) not in gia]
        elif isinstance(v, dict):
            if "solo" in v:
                voci[:] = [{"voce": str(x), **_o(etichetta, f, *p, "solo", i)} for i, x in enumerate(v["solo"] or [])]
            if "togli" in v:
                via = {str(x) for x in v["togli"] or []}
                voci[:] = [x for x in voci if x["voce"] not in via]
            if "aggiungi" in v:
                gia = {x["voce"] for x in voci}
                voci += [{"voce": str(x), **_o(etichetta, f, *p, "aggiungi", i)}
                         for i, x in enumerate(v["aggiungi"] or []) if str(x) not in gia]
        elif v is not None:
            gia = {x["voce"] for x in voci}
            if str(v) not in gia:
                voci.append(nuova(v, None))


def _o(etichetta: str, f, *p) -> dict:
    return {"da": etichetta, "dove": f.dove(*p), "nota": f.nota(*p)}


def _grado(g: str, n: int) -> str:
    i = D.GRADI.index(g) if g in D.GRADI else 0
    return D.GRADI[max(0, min(9, i + n))]


def interseca(a: list | None, b: list | None) -> tuple[list | None, str]:
    """Intersezione di due fasce; se è vuota vince la più bassa (nessuno strato alza un livello sopra un tetto)."""
    if a is None:
        return b, "b"
    if b is None:
        return a, "a"
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    if lo <= hi:
        return [lo, hi], "intersezione"
    return (a, "a") if a[1] <= b[1] else (b, "b")


def fascia_da_anni(anni: list, regola: list) -> list:
    """Livello «fra metà degli anni e gli anni che ha»: dalla fascia di anni a quella di livello."""
    return [max(1, math.ceil(anni[0] * float(regola[0]))), max(1, math.floor(anni[1] * float(regola[1])))]


# ---------------------------------------------------------------------------------------------------------------
# Composizione
# ---------------------------------------------------------------------------------------------------------------
def risolvi_luogo(cat: D.Catalogo, luogo: dict) -> dict:
    """luogo = {regno, insediamento, zona?}: la zona porta regno e insediamento se mancano."""
    zona = luogo.get("zona")
    z = (cat.zone.dati or {}).get(zona) if zona else None
    if zona and z is None:
        raise ErroreStrato(f"zona «{zona}» sconosciuta")
    regno = luogo.get("regno") or (z or {}).get("regno")
    ins = luogo.get("insediamento") or (z or {}).get("insediamento")
    return {"regno": regno, "insediamento": ins, "zona": zona}


def _vale(a: tuple[str, str], contesto: dict[str, set], attivi: set) -> bool:
    g, k = a
    if g == "preset":
        return k in attivi
    return k in contesto.get(g, set())


def applicabili(cat: D.Catalogo, scelti: list[D.Preset], contesto: dict[str, set]) -> list[D.Preset]:
    """**I preset che si applicano** (D515, studio §2.4), nell'ordine in cui si applicano:
    1. quelli di base (`preset_base`: valgono per tutti), poi quelli scelti con ciò da cui ereditano, dal più generico;
    2. ogni preset il cui **ambito** è tutto soddisfatto: ogni riga indica una razza, un regno, un tipo di
       possedimento, un possedimento del contesto, oppure un preset che si applica (anche per eredità);
    3. fra questi, **il più specifico vince**: si applica dopo chi ha meno righe d'ambito; a pari righe, dopo chi
       dipende da un preset più specifico della catena (la variante del ruolo dopo quella del ruolo da cui eredita),
       poi chi è nato dopo nel catalogo.
    Nessun caso nel codice: che cosa sia «ruolo», «razza» o «luogo» lo dicono i dati (D119)."""
    attivi: list[D.Preset] = [p for p in cat.preset if p.base]
    for p in scelti:
        for x in cat.catena(p):
            if x not in attivi:
                attivi.append(x)
    ids = {p.pid for p in attivi}
    profondita = {p.pid: i for i, p in enumerate(attivi)}
    aggiunti: list[D.Preset] = []
    cambiato = True
    while cambiato:
        cambiato = False
        for p in cat.preset:
            if p.pid in ids or not p.ambiti:
                continue
            if all(_vale(a, contesto, ids) for a in p.ambiti):
                aggiunti.append(p)
                ids.add(p.pid)
                profondita.setdefault(p.pid, len(profondita))
                cambiato = True

    def chiave(p: D.Preset):
        dip = [profondita.get(k, -1) for g, k in p.ambiti if g == "preset"]
        return (len(p.ambiti), max(dip, default=-1), p.ordine)
    return attivi + sorted(aggiunti, key=chiave)


def componi(ruolo: str, eta: str, razza: str, luogo: dict, ritocchi: list | dict | None = None,
            cat: D.Catalogo | None = None) -> Composizione:
    cat = D.serve(cat)
    rf = cat.ruoli.get(ruolo)
    if rf is None:
        raise ErroreStrato(f"ruolo «{ruolo}» sconosciuto (ci sono: {', '.join(cat.ruoli)})")
    ef = cat.eta.get(eta)
    if ef is None:
        raise ErroreStrato(f"età «{eta}» sconosciuta (ci sono: {', '.join(cat.eta)})")
    if razza not in cat.razze:
        raise ErroreStrato(f"razza «{razza}» sconosciuta (ci sono: {', '.join(cat.razze)})")
    lu = risolvi_luogo(cat, luogo)
    regni = cat.regni.dati or {}
    if lu["regno"] not in regni:
        raise ErroreStrato(f"regno «{lu['regno']}» sconosciuto (ci sono: {', '.join(regni)})" if lu["regno"]
                           else f"scegli il regno (ci sono: {', '.join(regni)})")
    tipi = cat.tipi_luogo or list(D.INSEDIAMENTI)
    if lu["insediamento"] not in tipi:
        raise ErroreStrato(f"insediamento «{lu['insediamento']}» sconosciuto ({', '.join(tipi)})" if lu["insediamento"]
                           else f"scegli l'insediamento ({', '.join(tipi)})")
    rit = leggi_ritocchi(ritocchi)
    strati = {"ruolo": ruolo, "eta": eta, "razza": razza, **lu, "ritocchi": rit["righe"]}
    c = Composizione(cat, strati, rit)

    contesto = {"razza": {razza}, "regno": {lu["regno"]}, "insediamento": {lu["insediamento"]},
                "zona": {lu["zona"]} if lu["zona"] else set()}
    if rf.eredita is not None and rf.eredita not in cat.per_pid:
        c.errori.append(f"{rf.rel}: eredita da un preset che non esiste")
    c.applicati = applicabili(cat, [rf, ef], contesto)
    c.strati["preset"] = [p.id for p in c.applicati if p.id is not None]

    # gli strati, nell'ordine: base, ruolo (e da chi eredita), età, poi i preset dell'ambito dal meno specifico
    for p in c.applicati:
        c.applica(p.etichetta, p, (), p.dati)

    # livello, anni, luogo: i campi dei preset che si applicano (il più specifico vince)
    _livello_e_anni(c, cat, lu)
    _luogo(c, cat, lu, razza)

    # i ritocchi: vincono su tutto, il controllo avvisa e obbedisce
    _ritocchi(c, eta)

    # pesi dell'atteggiamento: normalizzati a 100, con il tetto
    c.atteggiamento["frequenze"] = frequenze(c.atteggiamento["pesi"], float(cat.regole.dati.get("tetto_atteggiamento") or 100),
                                             c.avvisi)
    if c.motivo_richiesto and not rit["motivi"]:
        c.errori += [f"serve un motivo — {m}. Scrivilo nei Ritocchi (es. «porta i conti di Tek al mercante»)." for m in c.motivo_richiesto]
    elif c.motivo_richiesto:
        c.avvisi += [f"motivo dato ({'; '.join(rit['motivi'])}) per: {m}" for m in c.motivo_richiesto]
    return c


def _ultimo(c: Composizione, campo: str) -> D.Preset | None:
    """Il preset più specifico fra quelli applicati che scrive il campo (anche vuoto)."""
    for p in reversed(c.applicati):
        if campo in (p.dati or {}):
            return p
    return None


def _livello_e_anni(c: Composizione, cat: D.Catalogo, lu: dict) -> None:
    ins = lu["insediamento"]
    # la fascia di livello: la scrive il preset più specifico (il ruolo nell'insediamento, il canone del regno)
    p = next((x for x in reversed(c.applicati) if "livello" in x.dati and not isinstance(x.dati["livello"], (str, dict))),
             None)
    fascia = p.dati["livello"] if p is not None else None
    if fascia is None:
        c.errori.append(f"la fascia di livello del ruolo «{c.strati['ruolo']}» per «{ins}» non è scritta: "
                        f"serve un ritocco «livello N» o una zona che la scriva")
    o = _o(p.etichetta, p, "livello") if p is not None else {"da": "ruolo", "dove": cat.ruoli[c.strati["ruolo"]].rel,
                                                               "nota": ""}
    c.metti("livello", fascia, o)
    # il tetto della gente comune di un luogo (Mysteria, l'Impero Celeste): intersezione
    for t in c.applicati:
        fgc = t.dati.get("livello_tetto")
        if fgc and c.valore("livello"):
            nuova, chi = interseca(c.valore("livello"), fgc)
            if nuova != c.valore("livello"):
                c.metti("livello", nuova, _o(f"{t.etichetta} (gente comune)", t, "livello_tetto"))

    # anni dell'età; longevità della razza
    pa = _ultimo(c, "anni")
    anni = list((pa.dati.get("anni") if pa else None) or cat.regole.dati["anni_adulto"])
    if anni[1] is None:
        anni[1] = int(cat.regole.dati.get("anni_massimi") or 90)
    c.metti("anni", anni, _o(pa.etichetta, pa, "anni") if pa else {"da": "regole", "dove": "", "nota": ""})
    pl = _ultimo(c, "longevita")
    lon = pl.dati.get("longevita") if pl else None
    fattori = cat.regole.dati.get("longevita") or {}
    o = _o(pl.etichetta, pl, "longevita") if pl else {"da": f"razza {c.strati['razza']}", "dove": "", "nota": ""}
    if lon is None:
        c.avvisi.append(f"razza {c.strati['razza']}: la longevità non è scritta; uso quella umana")
        c.metti("longevita", None, o)
    else:
        c.metti("longevita", {"tipo": lon, "fattore": fattori.get(lon, 1)}, o)
    pf = next((x for x in reversed(c.applicati) if x.dati.get("fase_della_vita")), None)
    if pf is not None:
        c.metti("fase_della_vita", True, _o(pf.etichetta, pf, "fase_della_vita"))

    # livello che segue gli anni (bambini, ragazzi): intersezione con la fascia del ruolo, se vuota la più bassa
    pd = _ultimo(c, "livello_da_anni")
    regola = pd.dati.get("livello_da_anni") if pd else None
    if regola:
        da_anni = fascia_da_anni(anni, regola)
        c.metti("livello_da_anni", regola, _o(pd.etichetta, pd, "livello_da_anni"))
        nuova, chi = interseca(c.valore("livello"), da_anni)
        if chi != "a":
            c.metti("livello", nuova, _o(f"{pd.etichetta} (segue gli anni)", pd, "livello_da_anni"))


def _luogo(c: Composizione, cat: D.Catalogo, lu: dict, razza: str) -> None:
    reg = (cat.regni.dati or {}).get(lu["regno"]) or {}
    pr = next((x for x in reversed(c.applicati) if ("regno", lu["regno"]) in x.ambiti), None)
    def o_regno(campo: str) -> dict:
        return _o(pr.etichetta, pr, campo) if pr is not None else {"da": f"regno {lu['regno']}", "dove": "regni",
                                                                    "nota": ""}
    popoli = reg.get("popoli")
    if popoli is None:
        c.avvisi.append(f"regno {lu['regno']}: le proporzioni dei popoli non sono scritte; non so se «{razza}» è rara")
    else:
        quota = popoli.get(razza)
        if quota is None or quota < cat.regole.dati["razza_rara"]:
            c.metti("rara_nel_luogo", True, o_regno("popoli"))
            if not c.ritocchi["motivi"]:
                c.avvisi.append(f"razza rara nel luogo: {razza} a {reg.get('nome') or lu['regno']} "
                                f"({'non elencata' if quota is None else f'{quota} su cento'}); scrivi perché è lì nel campo «Perché è qui»")
    c.metti("moneta", reg.get("moneta"), o_regno("moneta"))
    pc = _ultimo(c, "conta_nel_regno")
    c.metti("conta_nel_regno", pc.dati.get("conta_nel_regno") if pc else None,
            _o(pc.etichetta, pc, "conta_nel_regno") if pc else o_regno("conta_nel_regno"))
    pv = _ultimo(c, "voci")
    c.metti("voci_girano", pv.dati.get("voci") if pv else None,
            _o(pv.etichetta, pv, "voci") if pv else {"da": f"insediamento {lu['insediamento']}", "dove": "", "nota": ""})
    aff = (cat.regole.dati.get("affinita") or {}).get("iniziale") or {}
    pz = _ultimo(c, "affinita_iniziale")
    if pz is not None:
        tipo = pz.dati.get("affinita_iniziale") or "normale"
        c.metti("affinita_iniziale", aff.get(tipo, -1), _o(pz.etichetta, pz, "affinita_iniziale"))
    else:
        c.metti("affinita_iniziale", aff.get("normale", -1), _o("regole", cat.regole, "affinita", "iniziale", "normale"))
    if lu.get("zona"):
        z = (cat.zone.dati or {}).get(lu["zona"]) or {}
        if z.get("regno") and z["regno"] != lu["regno"]:
            c.avvisi.append(f"la zona {lu['zona']} è in {z['regno']}, non in {lu['regno']}")


def _ritocchi(c: Composizione, eta: str) -> None:
    r = c.ritocchi
    o = {"da": "ritocco", "dove": "", "nota": ""}
    if "livello" in r:
        fascia = c.valore("livello")
        c.metti("livello", r["livello"], o, forza=True)
        if fascia and (r["livello"][0] < fascia[0] or r["livello"][1] > fascia[1]):
            c.avvisi.append(f"ritocco: livello {_fmt_f(r['livello'])} fuori dalla fascia composta {_fmt_f(fascia)}")
        tetto = int(c.cat.regole.dati.get("gente_comune_max") or 99)
        if r["livello"][1] > tetto:
            c.avvisi.append(f"ritocco: livello {_fmt_f(r['livello'])} oltre la gente comune (1-{tetto}, Sistema_PNG §2)")
    if "anni" in r:
        c.metti("anni", [int(r["anni"]), int(r["anni"])], o, forza=True)
        regola = c.valore("livello_da_anni")
        if regola and "livello" not in r:
            nuova, _ = interseca(c.campi["livello"]["valore"], fascia_da_anni(c.valore("anni"), regola))
            c.metti("livello", nuova, {"da": f"età {eta} (anni del ritocco)", "dove": "", "nota": ""})
    c.avvisi += [f"ritocco ignorato: {x}" for x in r.get("scartati") or []]
    # un ritocco con un valore che la scala non conosce non entra nella scheda: avvisa e lascia il valore composto
    ammessi = {**{k: D.SCALE[k] for k in ("corporatura", "addestramento", "ricchezza")},
               "conta": list((c.cat.regole.dati or {}).get("conta") or {}), "genere": ["m", "f"]}
    for k, ok in ammessi.items():
        if k in r and str(r[k]).lower() not in ok:
            c.avvisi.append(f"ritocco ignorato: {k} «{r[k]}» (si può: {', '.join(ok)})")
            r.pop(k)
        elif k in r:
            r[k] = str(r[k]).lower()
    for k in ("corporatura", "addestramento", "ricchezza", "conta", "voce"):
        if k in r:
            c.metti(k, r[k], o, forza=True)
    for s, v in list((r.get("profilo") or {}).items()):
        if s.upper() not in D.STATISTICHE or str(v).lower() not in D.SCALE["profilo"]:
            c.avvisi.append(f"ritocco ignorato: profilo {s} «{v}»")
            r["profilo"].pop(s)
            continue
        c.metti(f"profilo.{s.upper()}", str(v).lower(), o, forza=True)
    if "mestiere" in r:
        c.metti("mestiere.nome", r["mestiere"], o, forza=True)
        if not c.valore("mestiere.grado"):
            c.metti("mestiere.grado", ["I", "I"], o, forza=True)
    if "grado" in r:
        if str(r["grado"]).upper() in D.GRADI:
            g = str(r["grado"]).upper()
            c.metti("mestiere.grado", [g, g], o, forza=True)
        else:
            c.avvisi.append(f"ritocco ignorato: grado «{r['grado']}» (i gradi vanno da I a X)")
    if eta == "bambino":
        if c.valore("mestiere.nome"):
            c.avvisi.append("ritocco: un bambino con un mestiere (un bambino non è un adulto piccolo)")
        if c.valore("addestramento") not in (None, "nessuno"):
            c.avvisi.append("ritocco: un bambino che combatte (non è un bersaglio)")


def _fmt_f(f: list | None) -> str:
    if not f:
        return "—"
    return str(f[0]) if f[0] == f[1] else f"{f[0]}-{f[1]}"


def frequenze(pesi: dict, tetto: float, avvisi: list | None = None) -> dict:
    """Pesi → percentuali intere che sommano a 100, nessuna oltre il tetto (il resto va agli altri in proporzione)."""
    p = {k: max(0.0, float(v)) for k, v in pesi.items()}
    tot = sum(p.values()) or 1.0
    p = {k: v * 100 / tot for k, v in p.items()}
    for _ in range(10):
        sopra = {k: v for k, v in p.items() if v > tetto + 1e-9}
        if not sopra:
            break
        if avvisi is not None:
            avvisi += [f"atteggiamento «{k}» al {round(v)}%: ridotto al tetto del {round(tetto)}%" for k, v in sopra.items()]
        eccesso = sum(v - tetto for v in sopra.values())
        sotto = {k: v for k, v in p.items() if k not in sopra}
        base = sum(sotto.values()) or 1.0
        p = {k: (tetto if k in sopra else v + eccesso * (v / base)) for k, v in p.items()}
    interi = {k: math.floor(v) for k, v in p.items()}
    resto = 100 - sum(interi.values())
    for k in sorted(p, key=lambda k: p[k] - interi[k], reverse=True)[:resto]:
        interi[k] += 1
    return interi


def vista(c: Composizione) -> dict:
    """La composizione per l'API e per la riga di comando: valori con lo strato accanto."""
    return {
        "strati": c.strati,
        "campi": {k: {kk: vv for kk, vv in v.items() if kk != "prima" or vv is not None} for k, v in c.campi.items()},
        "elenchi": {k: v for k, v in c.elenchi.items() if v},
        "atteggiamento": {"frequenze": c.atteggiamento["frequenze"], "storia": c.atteggiamento["storia"]},
        "canone": c.canone,
        "motivo_richiesto": c.motivo_richiesto,
        "avvisi": c.avvisi,
        "errori": c.errori,
    }


def copia(c: Composizione) -> Composizione:
    return deepcopy(c)
