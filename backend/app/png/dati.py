"""I preset dei PNG come li legge il motore (D515): **preset del catalogo**, ognuno con il suo ambito.

Il motore non conosce ruoli, età, razze né luoghi (studio dei preset, §2.1): conosce `Preset`, una voce che porta uno
strato (scale, rose, elenchi, testi, atteggiamento) e dei campi suoi (anni, fascia di livello, longevità, stile dei
nomi…), e che **si applica** perché è scelto (un ruolo, un'età) o perché il PNG sta nel suo **ambito** (una razza, un
regno, un tipo di possedimento, un possedimento, un altro preset). Fra due preset che dicono la stessa cosa vince il
più specifico (`componi.applicabili`). L'«aspetto» (Ruolo, Età, Razza…) è un'etichetta, un dato: serve a nominare lo
strato e a elencare i preset da scegliere, mai a decidere un caso.

Due fonti danno gli stessi preset, nella forma del file di partenza `app/seme/preset.json` (i riferimenti per nome):
- **il database** (`app/preset.py`, `per_motore`): è quella che usano le rotte;
- **i file YAML** di `backend/png/` (`catalogo()`, costruiti da `da_yaml`), finché ci sono (P-8): ogni valore sa da
  quale riga viene e quale commento ha accanto (FONTE o PROPOSTA).

Le **chiavi** con cui le rotte e le schede di oggi indicano un preset («fabbro», «alba-chiara») si ricavano dal nome in
un punto solo (`chiave`, `slug`), come la creazione al volo di D6: il motore le tratta come segni opachi. Nessun valore
derivato vive qui: Vita, danno, scala di potere e punti di level up si leggono da `app.rules`.
"""
from __future__ import annotations

import os
import re
import unicodedata
from copy import deepcopy
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

import yaml

RADICE = Path(os.environ.get("STATISFY_PNG_DIR") or Path(__file__).resolve().parents[2] / "png")
DOCUMENTI = Path(__file__).resolve().parents[3] / "statisfy"

# ---------------------------------------------------------------------------------------------------------------
# Schema: le chiavi ammesse per ogni genere di file. Una chiave fuori schema è un errore (di solito un refuso).
# ---------------------------------------------------------------------------------------------------------------
ROSE = ["vuole", "teme", "difetto", "forestieri", "prezzo", "vita", "tratti", "intercalare"]
ELENCHI = ["dove", "sa", "dicerie", "puo_dare", "no_tipici", "malizia", "segni", "limiti", "usanze", "capacita",
           "legami_tipici"]
TESTI = ["descrizione", "giornata", "voce", "compito", "note"]
SCALE = {
    "corporatura": ["fragile", "normale", "robusta"],
    "addestramento": ["nessuno", "improvvisato", "addestrato", "veterano"],
    "profilo": ["bassa", "media", "alta"],
    "ricchezza": ["povero", "modesto", "agiato", "ricco"],
}
STATISTICHE = ["STR", "DEX", "VIT", "INT"]
ATTEGGIAMENTI = ["ostile", "diffidente", "indifferente", "interessato", "ben_disposto"]
INSEDIAMENTI = ["villaggio", "citta", "metropoli"]
GRADI = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

STRATO = {"rose", *ELENCHI, *TESTI, "corporatura", "addestramento", "profilo", "mestiere", "ricchezza", "conta",
          "atteggiamento", "canone"}
SCHEMA = {
    "ruoli": STRATO | {"eredita", "livello", "varianti_razza"},
    "variante": STRATO | {"richiede_motivo"},
    "eta": STRATO | {"anni", "livello"},
    "razze": STRATO | {"nome_nei_documenti", "dove_vive", "longevita", "fase_della_vita", "numeri",
                       "conta_per_i_suoi", "nomi", "tacciono"},
    "regole": {"modello_numeri_png", "rarita_png", "corporatura", "addestramento", "profilo", "arma_modello_personaggio",
               "longevita", "gente_comune_max", "livello", "primo_contatto", "tetto_atteggiamento", "scena",
               "affinita", "conta", "difetti", "motivi_no", "malizia", "ricchezza", "valute", "ranghi_mestiere",
               "dettaglio", "promozione", "anni_massimi"},
    "insediamenti": {"abitanti", "voci", "esempio"},
    # D289 (revisione 0067): nome, capitale, moneta, culto e popoli sono l'identità del regno e stanno nel database
    # (app/regni.py, `per_generatore`); il file tiene solo ciò che è del generatore, con la chiave del regno
    "regni": {"conta", "fascia_gente_comune", "fasce_ruoli", "nomi"},
    "zone": {"nome", "fonte", "regno", "insediamento", "forestieri", "affinita_iniziale", "luoghi", "usanze", "prezzi",
             "nomi_usati"},
}
OBBLIGATORI = {
    "ruoli": ["descrizione", "livello"],
    "eta": ["descrizione", "anni", "livello"],
    "razze": ["dove_vive", "longevita", "tacciono"],
}
# D515: le chiavi del campo `dati` di un preset del catalogo. Una sola lista per tutti i preset (risposta 6: nessun
# tipo): lo strato (sopra) e i campi che il motore legge da qualunque preset si applichi.
CAMPI_PRESET = STRATO | {
    "anni", "livello", "livello_da_anni", "livello_tetto", "longevita", "fase_della_vita", "nomi", "tacciono",
    "dove_vive", "nome_nei_documenti", "conta_per_i_suoi", "conta_nel_regno", "abitanti", "voci", "esempio",
    "nome", "fonte", "regno", "insediamento", "forestieri", "affinita_iniziale", "luoghi", "usanze_del_luogo",
    "prezzi", "nomi_usati", "richiede_motivo", "gruppi", "numeri"}
# D515, risposta 5: le parole chiuse di `regole.yaml` restano il telaio del motore (i numeri sono regole del catalogo,
# `png_…`): il modello dei numeri, la rarità con cui un PNG si conta, la taglia di ogni corporatura, la rarità dell'arma
# del modello «personaggio», i nomi delle longevità e del peso nel gruppo.
MODELLI_NUMERI = ("creatura", "personaggio")
RARITA_PNG = "Comune"
TAGLIE = {"fragile": "Fragile", "normale": "Normale", "robusta": "Robusta"}
CONTA = ("capo", "rispettato", "qualunque", "nuovo arrivato", "caduto in disgrazia")
ARMA_MODELLO_PERSONAGGIO = "Comune"
# Chiavi che sarebbero valori derivati: non si scrivono mai a mano (si calcolano da app.rules).
DERIVATI = {"Vita", "Mana", "Stamina", "danno", "Danno", "hp", "mp", "sp", "HP", "MP", "SP", "difesa"}


@dataclass
class File:
    """Un file YAML letto: dati, riga di ogni chiave e commento di ogni riga."""
    rel: str
    dati: Any
    righe: dict[tuple, int] = field(default_factory=dict)
    commenti: dict[int, str] = field(default_factory=dict)
    intestazioni: set[int] = field(default_factory=set)   # righe fatte solo di commento (spiegazioni, non note)

    def riga(self, *percorso) -> int | None:
        p = tuple(percorso)
        while p:
            if p in self.righe:
                return self.righe[p]
            p = p[:-1]
        return None

    def dove(self, *percorso) -> str:
        r = self.riga(*percorso)
        return f"{self.rel}:{r}" if r else self.rel

    def nota(self, *percorso) -> str:
        """FONTE o PROPOSTA scritta accanto alla chiave (o sulla chiave che la contiene)."""
        p = tuple(percorso)
        while p:
            r = self.righe.get(p)
            if r and self.commenti.get(r):
                return self.commenti[r]
            p = p[:-1]
        return ""


def _commento(riga: str) -> str:
    """Testo dopo il primo # che non sta fra virgolette doppie ed è preceduto da uno spazio (o a inizio riga)."""
    dentro = False
    for i, ch in enumerate(riga):
        if ch == '"':
            dentro = not dentro
        elif ch == "#" and not dentro and (i == 0 or riga[i - 1] in " \t"):
            return riga[i + 1:].strip()
    return ""


def _righe(nodo, percorso: tuple, out: dict) -> None:
    if isinstance(nodo, yaml.MappingNode):
        for k, v in nodo.value:
            p = percorso + (k.value,)
            out[p] = k.start_mark.line + 1
            _righe(v, p, out)
    elif isinstance(nodo, yaml.SequenceNode):
        for i, v in enumerate(nodo.value):
            p = percorso + (i,)
            out[p] = v.start_mark.line + 1
            _righe(v, p, out)


def leggi(percorso: Path) -> File:
    testo = percorso.read_text(encoding="utf-8")
    rel = percorso.relative_to(RADICE).as_posix()
    f = File(rel=rel, dati=yaml.safe_load(testo) or {})
    nodo = yaml.compose(testo)
    if nodo is not None:
        _righe(nodo, (), f.righe)
    righe = testo.splitlines()
    f.commenti = {i + 1: c for i, r in enumerate(righe) if (c := _commento(r))}
    f.intestazioni = {i + 1 for i, r in enumerate(righe) if r.lstrip().startswith("#")}
    return f


# ---------------------------------------------------------------------------------------------------------------
# I file YAML così come sono (letti finché ci sono, P-8): la materia prima di `da_yaml`
# ---------------------------------------------------------------------------------------------------------------
@dataclass
class Cartelle:
    regole: File
    eta: dict[str, File]
    ruoli: dict[str, File]
    razze: dict[str, File]
    insediamenti: File
    regni: File
    zone: File
    errori_lettura: list[str]


def _cartella(nome: str, errori: list[str]) -> dict[str, File]:
    out = {}
    for p in sorted((RADICE / "preset" / nome).glob("*.yaml")):
        try:
            out[p.stem] = leggi(p)
        except yaml.YAMLError as e:
            errori.append(f"{p.relative_to(RADICE).as_posix()}: YAML non valido — {e}")
    return out


def _uno(rel: str, errori: list[str]) -> File:
    p = RADICE / rel
    try:
        return leggi(p)
    except FileNotFoundError:
        errori.append(f"{rel}: file mancante")
    except yaml.YAMLError as e:
        errori.append(f"{rel}: YAML non valido — {e}")
    return File(rel=rel, dati={})


def _firma() -> tuple:
    """Data di modifica di tutti i file: se uno cambia, il catalogo si rilegge (ritocchi a caldo)."""
    return tuple(sorted((str(p), p.stat().st_mtime_ns) for p in RADICE.rglob("*.yaml")))


@lru_cache(maxsize=4)
def _carica(firma: tuple) -> Cartelle:
    errori: list[str] = []
    return Cartelle(
        regole=_uno("regole.yaml", errori),
        eta=_cartella("eta", errori), ruoli=_cartella("ruoli", errori), razze=_cartella("razze", errori),
        insediamenti=_uno("preset/luoghi/insediamenti.yaml", errori),
        regni=_uno("preset/luoghi/regni.yaml", errori),
        zone=_uno("preset/luoghi/zone.yaml", errori),
        errori_lettura=errori,
    )


def leggi_file() -> Cartelle:
    """I file YAML di `backend/png/` come sono."""
    return _carica(_firma())


# l'identità di un regno: viene dal database, mai dai file (D289)
IDENTITA_REGNO = ("id", "nome", "capitale", "moneta", "culto", "popoli")
# Gli elenchi di Taratura (risposta 11): {chiave delle regole di prima: (elenco del preset, etichetta degli spunti)}
TARATURA = {"difetti": ("difetto", "Difetto (Taratura §2)"),
            "motivi_no": ("no_tipici", "Motivo per dire no (Taratura §5)"),
            "malizia": ("malizia", "Malizia ordinaria (Taratura §6)")}


def chiave(nome: str) -> str:
    """La chiave con cui le rotte di oggi indicano un ruolo, un'età, una razza o un tipo di luogo: il nome in forma di
    confronto, con «_» al posto degli spazi (come i popoli di `regni.per_generatore`). Un punto solo (D6)."""
    t = unicodedata.normalize("NFKD", str(nome or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold().replace(" ", "_")


def slug(testo: str) -> str:
    t = testo.lower()
    for a, b in (("à", "a"), ("è", "e"), ("é", "e"), ("ì", "i"), ("ò", "o"), ("ù", "u"), ("'", "-")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


# ---------------------------------------------------------------------------------------------------------------
# Il modello del motore: i preset
# ---------------------------------------------------------------------------------------------------------------
class Preset:
    """Un preset come lo legge la composizione: lo strato nella forma di sempre (`dati`: scale, `rose`, elenchi,
    `mestiere`…, più i campi del preset), l'ambito (`ambiti`: coppie (genere, chiave), genere fra `preset`, `razza`,
    `regno`, `insediamento`, `zona` o il tipo di un'altra voce), e da dove viene ogni valore (`dove`, `nota`)."""

    def __init__(self, rec: dict, pid, ordine: int):
        self.pid = pid
        self.id: int | None = rec.get("id")
        self.ordine = ordine
        self.nome: str = rec["nome"]
        self.aspetto: str | None = rec.get("aspetto")
        self.descrizione = rec.get("descrizione")
        self.base: bool = bool(rec.get("base"))
        self.eredita = None   # il pid del preset da cui eredita (risolto dal catalogo)
        self.fonti: dict[str, str] = dict(rec.get("fonti") or {})
        self.ambiti: list[tuple[str, str]] = []
        self.ambiti_id: list[tuple[str, int | None]] = []
        self.gruppi: dict[str, list[dict]] = {}   # i pezzi da pescare per gruppo (il «Veterano», risposta 4)
        self.abilita: list[dict] = []             # i pezzi che sono abilità, fuori dal mestiere: {id, nome, grado}
        self.chiave: str = chiave(self.nome)
        self._origine = rec.get("_origine")
        self.rel = (self._origine[0].rel if self._origine else f"preset «{self.nome}»")
        self.dati = self._strato(rec)

    def _strato(self, rec: dict) -> dict:
        d = deepcopy(rec.get("dati") or {})
        liste: dict[str, dict[str, list]] = {}
        for p in rec.get("pezzi") or []:
            if p.get("gruppo"):
                self.gruppi.setdefault(p["gruppo"], []).append(dict(p))
                continue
            el = p.get("elenco")
            if el == "mestiere" and p.get("abilita"):
                m = {"nome": p["abilita"]}
                g = p.get("grado")
                if g:
                    m["grado"] = [GRADI[max(1, min(10, int(g[0]))) - 1], GRADI[max(1, min(10, int(g[1]))) - 1]]
                if p.get("voce_id") is not None:
                    m["abilita_id"] = p["voce_id"]
                d["mestiere"] = m
                continue
            if p.get("abilita"):
                self.abilita.append({"id": p.get("voce_id"), "nome": p["abilita"], "grado": p.get("grado")})
                continue
            if el is None or p.get("spunto") is None:
                continue
            liste.setdefault(el, {}).setdefault(p.get("modo") or "aggiungi", []).append(p["spunto"])
        for el, modi in liste.items():
            v: Any = modi["aggiungi"] if set(modi) == {"aggiungi"} else modi
            if el in ROSE:
                d.setdefault("rose", {})[el] = v
            else:
                d[el] = v
        return d

    @property
    def etichetta(self) -> str:
        """Il nome dello strato accanto a ogni valore («ruolo fabbro», «razza nano», «fabbro · variante nano»)."""
        if self.aspetto and self.aspetto.lower() == "razza":
            razze = [k for g, k in self.ambiti if g == "razza"]
            return f"razza {razze[0] if razze else self.chiave}"
        return f"{self.aspetto.lower()} {self.chiave}" if self.aspetto else self.nome.lower()

    def _mappa(self, p: tuple) -> tuple:
        return self._origine[1](tuple(p)) if self._origine else tuple(p)

    def dove(self, *p) -> str:
        if self._origine:
            return self._origine[0].dove(*self._mappa(p))
        return self.rel

    def nota(self, *p) -> str:
        if self._origine:
            return self._origine[0].nota(*self._mappa(p))
        q = list(map(str, p))
        while q:
            n = self.fonti.get(".".join(q))
            if n:
                return n
            q.pop()
        return ""

    def note(self) -> list[tuple[str, str]]:
        """(dove, testo) di ogni FONTE e PROPOSTA del preset, una volta sola."""
        return [(f"{self.rel} · {k}", v) for k, v in sorted(self.fonti.items())]


class _Vista:
    """Una vista con la forma di un file di oggi ({chiave: {...}}), per le letture che non compongono (l'elenco delle
    zone, i popoli di un regno, lo stile dei nomi): dati per chiave, e da dove viene ciascuno."""

    def __init__(self, rel: str, dati: dict, fonti: dict[str, Preset] | None = None):
        self.rel = rel
        self.dati = dati
        self._fonti = fonti or {}

    def dove(self, *p) -> str:
        f = self._fonti.get(p[0]) if p else None
        return f.dove(*p[1:]) if f is not None else self.rel

    def nota(self, *p) -> str:
        f = self._fonti.get(p[0]) if p else None
        return f.nota(*p[1:]) if f is not None else ""


@dataclass
class Catalogo:
    """Ciò che il motore sa: i preset (in ordine: chi nasce prima, prima), le regole (`regole.dati` nella forma di
    `regole.yaml`) e l'identità dei regni (`mondo`, dal database, D289)."""
    regole: Any
    preset: list[Preset]
    errori_lettura: list[str] = field(default_factory=list)
    mondo: dict | None = None
    spunti: dict[str, int] = field(default_factory=dict)     # testo → id dello spunto (dal database)
    razze_id: dict[str, int] = field(default_factory=dict)   # chiave della razza → id della voce
    dal_database: bool = False

    def __post_init__(self):
        self.per_pid = {p.pid: p for p in self.preset}
        self.ruoli = self._scelti("ruolo")
        self.eta = self._scelti("età")
        self.razze = {k: p for p in self.preset for g, k in p.ambiti
                      if g == "razza" and len(p.ambiti) == 1}
        ins = [p for p in self.preset if len(p.ambiti) == 1 and p.ambiti[0][0] == "insediamento"]
        self.insediamenti = _Vista("insediamenti", {p.ambiti[0][1]: _senza(p.dati, "rose") for p in ins},
                                   {p.ambiti[0][1]: p for p in ins})
        self.tipi_luogo = list(dict.fromkeys([k for p in self.preset for g, k in p.ambiti if g == "insediamento"]))
        zone = [p for p in self.preset if len(p.ambiti) == 1 and p.ambiti[0][0] == "zona"]
        self.zone = _Vista("zone", {p.ambiti[0][1]: {**{k: v for k, v in p.dati.items() if k != "usanze_del_luogo"},
                                                     **({"usanze": p.dati["usanze_del_luogo"]}
                                                        if "usanze_del_luogo" in p.dati else {})} for p in zone},
                           {p.ambiti[0][1]: p for p in zone})
        regni = [p for p in self.preset if len(p.ambiti) == 1 and p.ambiti[0][0] == "regno"]
        viste = {p.ambiti[0][1]: {"conta": p.dati.get("conta_nel_regno"),
                                  "fascia_gente_comune": p.dati.get("livello_tetto"), "nomi": p.dati.get("nomi")}
                 for p in regni}
        if self.mondo is not None:
            viste = {k: {**{c: v for c, v in (viste.get(k) or {}).items() if c not in IDENTITA_REGNO},
                         **{c: v for c, v in (self.mondo.get(k) or {}).items() if c in IDENTITA_REGNO}}
                     for k in self.mondo}
        self.regni = _Vista("regni", viste, {p.ambiti[0][1]: p for p in regni})

    def _scelti(self, aspetto: str) -> dict[str, Preset]:
        return {p.chiave: p for p in self.preset if not p.ambiti and not p.base and (p.aspetto or "").lower() == aspetto}

    def catena(self, p: Preset) -> list[Preset]:
        """Il preset e quelli da cui eredita, dal più generico (senza cicli)."""
        out: list[Preset] = []
        x: Preset | None = p
        while x is not None and x not in out and len(out) < 10:
            out.insert(0, x)
            x = self.per_pid.get(x.eredita) if x.eredita is not None else None
        return out


class Regole:
    """Le regole del motore lette dal catalogo (D515, risposta 5): `dati` nella forma di `regole.yaml`, ricostruita
    dalle regole `png_…` (`regole_dal_catalogo`); `dove` dice la regola."""
    rel = "regole del gioco"

    def __init__(self, dati: dict):
        self.dati = dati

    def dove(self, *p) -> str:
        return f"{self.rel} · {'.'.join(map(str, p))}" if p else self.rel

    def nota(self, *p) -> str:
        return ""


def _n(x: float) -> int | float:
    x = float(x)
    return int(x) if x.is_integer() else x


def regole_dal_catalogo(v: Mapping[str, float], elenchi: Mapping[str, list[str]] | None = None) -> dict:
    """Le regole del motore nella forma di `regole.yaml` dai numeri `png_…` del catalogo (app/regole.py,
    `NUMERI_PNG`) e dagli elenchi di Taratura (i nomi degli spunti con la loro etichetta, `TARATURA`). Le parole chiuse
    (modello, rarità, taglie, arma) sono le costanti di qui."""
    g = lambda k: _n(v[f"png_{k}"])  # noqa: E731
    veterano = {"danno": g("danno_veterano"), "abilita": [g("veterano_abilita_min"), g("veterano_abilita_max")]}
    return {
        "modello_numeri_png": MODELLI_NUMERI[1] if g("modello_personaggio") else MODELLI_NUMERI[0],
        "rarita_png": RARITA_PNG,
        "corporatura": dict(TAGLIE),
        "addestramento": {"nessuno": {} if g("nessuno_combatte") else {"blocco": False},
                          "improvvisato": {"danno": g("danno_improvvisato")},
                          "addestrato": {"danno": g("danno_addestrato")}, "veterano": veterano},
        "profilo": {k: g(f"profilo_{k}") for k in ("bassa", "media", "alta")},
        "arma_modello_personaggio": ARMA_MODELLO_PERSONAGGIO,
        "longevita": {k: g(f"longevita_{k}") for k in ("umana", "lunga", "lunghissima")},
        "anni_massimi": g("anni_massimi"),
        "gente_comune_max": g("gente_comune_max"),
        "livello": {"terzo_alto_vuole_motivo": bool(g("terzo_alto_vuole_motivo"))},
        "primo_contatto": {k: g(f"primo_contatto_{k}") for k in ATTEGGIAMENTI},
        "tetto_atteggiamento": g("tetto_atteggiamento"),
        "scena": {"ben_disposti_max": g("scena_ben_disposti_max"), "da_quanti_png": g("scena_da_quanti_png")},
        "affinita": {"scala": [-g("affinita_scala"), g("affinita_scala")],
                     "iniziale": {"normale": -g("affinita_iniziale_normale"),
                                  "forestieri_malvisti": -g("affinita_iniziale_malvisti")},
                     "max_per_interazione": g("affinita_max_interazione"),
                     "max_per_giorno": g("affinita_max_giorno"),
                     "eccezione": [g("affinita_eccezione_min"), g("affinita_eccezione_max")],
                     "perdita": g("affinita_perdita"), "prima_impressione": g("affinita_prima_impressione")},
        "conta": {k: g(f"conta_{k.replace(' ', '_')}") for k in CONTA},
        **{k: list((elenchi or {}).get(k) or []) for k in TARATURA},
    }


def _senza(d: dict, *chiavi) -> dict:
    return {k: v for k, v in (d or {}).items() if k not in chiavi}


def _ambito(a: dict, per_nome: dict[str, Any]) -> tuple[tuple[str, str], tuple[str, int | None]]:
    """Una riga d'ambito del file di partenza (o del database) come la legge il motore: (genere, chiave)."""
    if "regno" in a and "tipo" not in a:
        return ("regno", str(a["regno"])), ("regno", a.get("id"))
    if "possedimento" in a:
        return ("zona", slug(str(a["possedimento"]))), ("possedimento", a.get("id"))
    tipo, nome = a.get("tipo"), str(a.get("nome") or "")
    if tipo == "preset":
        return ("preset", per_nome.get(chiave(nome), f"?{nome}")), ("preset", a.get("id"))
    if tipo == "tipo_possedimento":
        return ("insediamento", chiave(nome)), (tipo, a.get("id"))
    return (str(tipo), chiave(nome)), (str(tipo), a.get("id"))


def da_preset(preset: list[dict], regole: Any, *, mondo: dict | None = None, errori: list[str] | None = None,
              spunti: dict[str, int] | None = None, dal_database: bool = False) -> Catalogo:
    """Il catalogo del motore da una lista di preset nella forma del file di partenza (nome, aspetto, eredita, base,
    dati, fonti, pezzi, ambiti; `id` se vengono dal database)."""
    per_nome: dict[str, Any] = {}
    out: list[Preset] = []
    for i, rec in enumerate(preset):
        pid = rec.get("id") if rec.get("id") is not None else i
        per_nome.setdefault(chiave(rec["nome"]), pid)
        out.append(Preset(rec, pid, i))
    razze_id: dict[str, int] = {}
    for rec, p in zip(preset, out):
        if rec.get("eredita"):
            p.eredita = per_nome.get(chiave(rec["eredita"]), f"?{rec['eredita']}")
        for a in rec.get("ambiti") or []:
            g, i = _ambito(a, per_nome)
            p.ambiti.append(g)
            p.ambiti_id.append(i)
            if g[0] == "razza" and a.get("id") is not None:
                razze_id[g[1]] = a["id"]
    return Catalogo(regole=regole, preset=out, errori_lettura=list(errori or []), mondo=mondo,
                    spunti=dict(spunti or {}), razze_id=razze_id, dal_database=dal_database)


def catalogo(mondo: dict | None = None) -> Catalogo:
    """I preset dai file YAML (finché ci sono, P-8), con lo stesso modello del database; con `mondo`
    (app/regni.per_generatore) i regni sono quelli del database (D289). Le rotte leggono il database
    (`app/preset.py`, `per_motore`)."""
    from . import da_yaml
    f = leggi_file()
    return da_preset(da_yaml.costruisci(f)["preset"], f.regole, mondo=mondo, errori=f.errori_lettura)
