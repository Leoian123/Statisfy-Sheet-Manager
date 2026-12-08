"""**Dai file YAML ai preset del catalogo** (D515, passo P-2 dello studio dei preset).

Una funzione pura: legge i preset YAML di oggi (`dati.leggi_file`) e li scrive come preset del catalogo, nella forma del
file di partenza `app/seme/preset.json` (i riferimenti per nome, come nell'import JSON del catalogo, D355):

- un preset per file di ruolo, di età e di razza, uno per regno, per insediamento e per zona; l'«aspetto» (Ruolo, Età,
  Razza, Regno, Insediamento, Zona) è un'etichetta del catalogo, non un tipo (risposta 6);
- ciò che oggi è un cassetto dentro un file diventa un preset con il suo **ambito** (risposta 6, §2.4): la fascia di
  livello di un ruolo per un insediamento («Fabbro (città)»: ambito il preset «Fabbro» e il tipo di possedimento
  «Città»), la variante di razza di un ruolo («Fabbro · variante nano»: il preset e la razza), la fascia di un ruolo
  in un regno («Mysteria · fabbro (metropoli)»);
- le rose e gli elenchi diventano **pezzi** che indicano uno **spunto** del catalogo (risposta 11): una voce condivisa,
  raggiungibile per id; `solo`, `togli`, `aggiungi` diventano il `modo` della riga;
- il mestiere «Forgia» diventa la skill «Forgia» della categoria «Artigianato» (Craft), con il grado (risposta 3);
- gli elenchi di Taratura sono spunti con un'etichetta (§2 difetti, §5 motivi per dire no, §6 malizia); i difetti di
  base stanno nel preset «Taratura», che vale per tutti (flag `preset_base`);
- il gruppo «Veterano» nasce vuoto (risposta 4);
- i commenti FONTE e PROPOSTA diventano `fonti`, accanto al valore (§2.2).

Il motore riusa la stessa costruzione per leggere i file finché ci sono (P-8): `origine` dice da quale file e riga
viene ogni valore (in memoria, non nel file di partenza).
"""
from __future__ import annotations

from typing import Any, Callable

from . import dati as D

ASPETTI = {"ruolo": "Ruolo", "eta": "Età", "razza": "Razza", "regno": "Regno", "insediamento": "Insediamento",
           "zona": "Zona"}
INSEDIAMENTI = {"villaggio": "Villaggio", "citta": "Città", "metropoli": "Metropoli"}
# Risposta 3: il mestiere che è una skill del catalogo, con la sua categoria
SKILL_DEI_MESTIERI = {"Forgia": ("Artigianato", "Lavorare il metallo alla forgia: riparare, affilare, forgiare armi e "
                                                 "attrezzi (statistica artigianale, Progressione §1).")}
TARATURA = D.TARATURA
ETICHETTE = {
    "Ruolo": "Aspetto di un preset dei PNG: il mestiere o il posto che la persona ha (D515).",
    "Età": "Aspetto di un preset dei PNG: la fase della vita (D515).",
    "Razza": "Aspetto di un preset dei PNG: ciò che porta la razza (D515).",
    "Regno": "Aspetto di un preset dei PNG: ciò che porta il regno (D515).",
    "Insediamento": "Aspetto di un preset dei PNG: ciò che porta la taglia del luogo (D515).",
    "Zona": "Aspetto di un preset dei PNG: il canone di una zona scritta (D515).",
    "Addestramento": "Aspetto di un preset dei PNG: come combatte (D515).",
    **{e: f"Spunto narrativo di {e.split(' (')[1][:-1]} (D515)." for _, e in TARATURA.values()},
}
VETERANO = "Veterano"
# Un preset senza ambito non si applica da sé: chi lo sceglie lo sceglie. Il «Veterano» (risposta 4) porta
# l'addestramento e un gruppo di abilità da pescare, vuoto finché l'autore non lo riempie
VETERANO_DATI = {"addestramento": "veterano", "gruppi": {"Abilità": None}}

# chiavi spostate di nome in un preset (il motore le legge così, l'applicazione degli strati non le tocca)
RINOMINA_REGNO = {"conta": "conta_nel_regno", "fascia_gente_comune": "livello_tetto"}
RINOMINA_ZONA = {"usanze": "usanze_del_luogo"}


def chiave(nome: str) -> str:
    return D.chiave(nome)


class _Costruzione:
    def __init__(self, cat: D.Catalogo):
        self.cat = cat
        self.preset: list[dict] = []
        self.spunti: dict[str, set[str]] = {}
        self.nomi_ruoli = {k: k.replace("_", " ").capitalize() for k in cat.ruoli}

    # ---- un preset
    def nuovo(self, nome: str, *, aspetto: str | None, f: D.File, d: dict | None, mappa: Callable[[tuple], tuple],
              ambiti: list[dict] | None = None, eredita: str | None = None, descrizione: Any = None,
              dati_extra: dict | None = None, rinomina: dict | None = None, togli: tuple = ()) -> dict:
        rinomina = rinomina or {}
        dati: dict[str, Any] = {}
        pezzi: list[dict] = []
        for k, v in (d or {}).items():
            if k in togli or k == "descrizione":
                continue
            if k in rinomina:
                dati[rinomina[k]] = v
                continue
            if k == "rose" and isinstance(v, dict):
                for r, x in v.items():
                    if r in D.ROSE:
                        pezzi += self._pezzi(r, x)
                    else:
                        dati.setdefault("rose", {})[r] = x   # una rosa fuori schema resta dato: il controllo la vede
                continue
            if k in D.ELENCHI:
                pezzi += self._pezzi(k, v)
                continue
            if k == "mestiere" and isinstance(v, dict) and v.get("nome") in SKILL_DEI_MESTIERI:
                g = v.get("grado")
                p = {"elenco": "mestiere", "abilita": v["nome"]}
                if isinstance(g, list) and len(g) == 2 and all(str(x) in D.GRADI for x in g):
                    p["grado"] = [D.GRADI.index(str(g[0])) + 1, D.GRADI.index(str(g[1])) + 1]
                pezzi.append(p)
                continue
            dati[rinomina.get(k, k)] = v
        dati.update(dati_extra or {})
        inverso = {v: k for k, v in rinomina.items()}
        rec = {"nome": nome, "descrizione": descrizione if descrizione is not None else (d or {}).get("descrizione"),
               "aspetto": aspetto, "eredita": eredita, "base": False, "dati": dati,
               "fonti": {}, "pezzi": pezzi, "ambiti": ambiti or [],
               "_origine": (f, lambda p: mappa((inverso.get(p[0], p[0]),) + tuple(p[1:])) if p else mappa(()))}
        rec["fonti"] = _fonti(rec)
        self.preset.append(rec)
        return rec

    def _pezzi(self, elenco: str, v) -> list[dict]:
        out: list[dict] = []
        def aggiungi(x, modo):
            t = " ".join(str(x).split())
            if not t:
                return
            if any(p["spunto"] == t and p["modo"] == modo for p in out):
                return
            self.spunti.setdefault(t, set())
            out.append({"elenco": elenco, "spunto": t, "modo": modo})
        if isinstance(v, list):
            for x in v:
                aggiungi(x, "aggiungi")
        elif isinstance(v, dict):
            for modo in ("solo", "togli", "aggiungi"):
                for x in v.get(modo) or []:
                    aggiungi(x, modo)
        elif v is not None:
            aggiungi(v, "aggiungi")
        return out

    # ---- i file
    def costruisci(self) -> dict:
        cat = self.cat
        reg = cat.regole.dati or {}
        # la base: i difetti di Taratura §2 valgono per tutti (prima lo strato «regole» della composizione)
        base = self.nuovo("Taratura", aspetto=None, f=cat.regole, d={},
                          mappa=lambda p: ("difetti",) + tuple(p[2:]) if p[:2] == ("rose", "difetto") else p,
                          descrizione="I difetti della scheda minima (Taratura §2): valgono per ogni PNG, gli altri "
                                      "preset aggiungono o tolgono.")
        base["base"] = True
        base["pezzi"] = self._pezzi("difetto", reg.get("difetti") or [])
        base["fonti"] = _fonti(base)
        for k, (_, etichetta) in TARATURA.items():
            for x in reg.get(k) or []:
                self.spunti.setdefault(" ".join(str(x).split()), set()).add(etichetta)
        # i ruoli, con la fascia di livello per insediamento e le varianti di razza come preset con ambito
        for k, f in cat.ruoli.items():
            d = f.dati or {}
            nome = self.nomi_ruoli[k]
            ered = self.nomi_ruoli.get(d.get("eredita")) or (d.get("eredita") or None)
            self.nuovo(nome, aspetto=ASPETTI["ruolo"], f=f, d=d, mappa=lambda p: p, eredita=ered,
                       togli=("eredita", "livello", "varianti_razza"))
        for k, f in cat.ruoli.items():
            nome = self.nomi_ruoli[k]
            liv = (f.dati or {}).get("livello")
            if isinstance(liv, dict):
                for ins, fascia in liv.items():
                    self.nuovo(f"{nome} ({INSEDIAMENTI.get(ins, ins).lower()})", aspetto=None, f=f,
                               d={}, mappa=lambda p, ins=ins: ("livello", ins) + tuple(p[1:]),
                               ambiti=[{"tipo": "preset", "nome": nome},
                                       {"tipo": "tipo_possedimento", "nome": INSEDIAMENTI.get(ins, ins)}],
                               dati_extra={"livello": fascia}, descrizione=f"La fascia di livello di «{nome}» in un "
                                                                             f"insediamento di tipo {INSEDIAMENTI.get(ins, ins)}.")
            elif liv is not None:
                self.nuovo(f"{nome} (livello)", aspetto=None, f=f, d={}, mappa=lambda p: ("livello",) + tuple(p[1:]),
                           ambiti=[{"tipo": "preset", "nome": nome}], dati_extra={"livello": liv})
        # le età
        for k, f in cat.eta.items():
            d = dict(f.dati or {})
            extra = {}
            liv = d.get("livello")
            if isinstance(liv, dict) and "da_anni" in liv:
                extra["livello_da_anni"] = liv["da_anni"]
            elif liv not in (None, "ruolo"):
                extra["livello"] = liv
            self.nuovo(k.capitalize(), aspetto=ASPETTI["eta"], f=f, d=d,
                       mappa=lambda p: ("livello", "da_anni") + tuple(p[1:]) if p and p[0] == "livello_da_anni" else p,
                       togli=("livello",), dati_extra=extra)
        # i regni (l'identità è del database, D289: qui ciò che è del generatore)
        for r, d in (cat.regni.dati or {}).items():
            d = {k: v for k, v in (d or {}).items() if k not in D.IDENTITA_REGNO}
            nome_r = r.replace("_", " ").capitalize()
            self.nuovo(nome_r, aspetto=ASPETTI["regno"], f=cat.regni, d=d,
                       mappa=lambda p, r=r: (r,) + tuple(p), ambiti=[{"regno": r}], rinomina=RINOMINA_REGNO,
                       togli=("fasce_ruoli",), descrizione=f"Ciò che il generatore dei PNG sa del regno «{nome_r}».")
            for ruolo, fasce in (d.get("fasce_ruoli") or {}).items():
                for ins, fascia in (fasce or {}).items():
                    nome = self.nomi_ruoli.get(ruolo, ruolo)
                    self.nuovo(f"{nome_r} · {nome.lower()} ({INSEDIAMENTI.get(ins, ins).lower()})", aspetto=None,
                               f=cat.regni, d={}, mappa=lambda p, r=r, ruolo=ruolo, ins=ins:
                               (r, "fasce_ruoli", ruolo, ins) + tuple(p[1:]),
                               ambiti=[{"regno": r}, {"tipo": "preset", "nome": nome},
                                       {"tipo": "tipo_possedimento", "nome": INSEDIAMENTI.get(ins, ins)}],
                               dati_extra={"livello": fascia},
                               descrizione=f"Il canone locale di «{nome_r}»: vince sulla fascia del ruolo.")
        # gli insediamenti
        for ins, d in (cat.insediamenti.dati or {}).items():
            self.nuovo(INSEDIAMENTI.get(ins, ins.capitalize()), aspetto=ASPETTI["insediamento"], f=cat.insediamenti,
                       d=d or {}, mappa=lambda p, ins=ins: (ins,) + tuple(p),
                       ambiti=[{"tipo": "tipo_possedimento", "nome": INSEDIAMENTI.get(ins, ins.capitalize())}],
                       descrizione=f"Ciò che la taglia del luogo dice della sua gente.")
        # le zone
        for z, d in (cat.zone.dati or {}).items():
            d = d or {}
            nome = d.get("nome") or z
            self.nuovo(nome, aspetto=ASPETTI["zona"], f=cat.zone, d=d, mappa=lambda p, z=z: (z,) + tuple(p),
                       ambiti=[{"possedimento": nome}], rinomina=RINOMINA_ZONA,
                       descrizione=f"Il canone di {nome}: vince sui preset per ciò che nomina.")
        # le razze (per ultime fra i preset di un ambito solo: il loro stile dei nomi vince su quello del regno)
        for k, f in cat.razze.items():
            nome = k.replace("_", " ").capitalize()
            self.nuovo(nome, aspetto=ASPETTI["razza"], f=f, d=f.dati or {}, mappa=lambda p: p,
                       ambiti=[{"tipo": "razza", "nome": nome}])
        # le varianti di razza dei ruoli, dopo le razze
        for k, f in cat.ruoli.items():
            nome = self.nomi_ruoli[k]
            for razza, var in ((f.dati or {}).get("varianti_razza") or {}).items():
                nome_r = razza.replace("_", " ").capitalize()
                self.nuovo(f"{nome} · variante {nome_r.lower()}", aspetto=None, f=f, d=var or {},
                           mappa=lambda p, razza=razza: ("varianti_razza", razza) + tuple(p),
                           ambiti=[{"tipo": "preset", "nome": nome}, {"tipo": "razza", "nome": nome_r}],
                           descrizione=f"«{nome}» quando è {nome_r.lower()}.")
        self.nuovo(VETERANO, aspetto="Addestramento", f=cat.regole, d={},
                   mappa=lambda p: ("addestramento", "veterano") + tuple(p[1:]), dati_extra=dict(VETERANO_DATI),
                   descrizione="Chi ha combattuto davvero. Le sue abilità di combattimento si pescano dal gruppo "
                               "«Abilità», vuoto finché l'autore non lo riempie (risposta 4 dello studio dei preset).")
        return {
            "etichette": [{"nome": n, "descrizione": t} for n, t in ETICHETTE.items()],
            "skill": [{"nome": n, "categoria": c, "descrizione": t} for n, (c, t) in SKILL_DEI_MESTIERI.items()
                      if any(p.get("abilita") == n for r in self.preset for p in r["pezzi"])],
            "tipi_possedimento": [{"nome": n, "descrizione": "Una città grandissima (Status Sociale §3, «Metropoli "
                                                              "(500k)»)."}
                                  for n in ("Metropoli",)],
            "spunti": [{"nome": t, "etichette": sorted(e)} for t, e in self.spunti.items()],
            "preset": self.preset,
        }


def _fonti(rec: dict) -> dict[str, str]:
    """I commenti FONTE/PROPOSTA del file accanto a ogni valore del preset (per percorso «a.b.0»)."""
    f, mappa = rec["_origine"]
    out: dict[str, str] = {}
    chiavi = [(k,) for k in rec["dati"]] + [(("rose", p["elenco"]) if p["elenco"] in D.ROSE else (p["elenco"],))
                                            for p in rec["pezzi"]]
    for k in dict.fromkeys(chiavi):
        base = mappa(k)
        for p, riga in f.righe.items():
            if p[:len(base)] == base and riga not in f.intestazioni and f.commenti.get(riga):
                out[".".join(map(str, k + p[len(base):]))] = f.commenti[riga]
        if not any(x.startswith(".".join(k)) for x in out):
            n = f.nota(*base)
            if n:
                out[".".join(k)] = n
    return out


def costruisci(cat: D.Catalogo | None = None) -> dict:
    """I preset di oggi dai file (il catalogo dei file, `dati.leggi_file`): la forma di `app/seme/preset.json`, più
    `_origine` (file e percorso) per chi li legge in memoria."""
    return _Costruzione(cat or D.leggi_file()).costruisci()


def per_il_seme(cat: D.Catalogo | None = None) -> dict:
    """Come `costruisci`, senza ciò che resta in memoria: il contenuto di `app/seme/preset.json`."""
    out = costruisci(cat)
    out["preset"] = [{k: v for k, v in p.items() if not k.startswith("_")} for p in out["preset"]]
    return out
