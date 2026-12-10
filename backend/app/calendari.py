"""**I calendari** (D261, D379, D380; revisione 0086): come si legge l'orologio della campagna.

L'orologio (`campaign.ora_gioco`, app/tempo.py) conta i secondi di gioco dall'apertura dell'MMO (D269). Un calendario
è una **lettura** di quel numero: Aethermoor (le ere, l'anno 1844) e il mondo reale della finzione (un'ora reale vale
tre ore di gioco) sono due righe di dati, non due codici. Ogni data si scrive in secondi sull'orologio; cambiare i mesi
o spostare l'orologio cambia solo come le date si leggono (studio del calendario, C10).

**La lettura è una funzione pura** (`data`, `secondi`) su una definizione (`definizioni`): la stessa funzione esiste
nello schermo (`frontend/src/lib/calendario.ts`), e i casi di prova comuni (`frontend/tests/calendario.casi.json`)
le tengono identiche (scelta dell'autore del 04/12). Nessun altro punto calcola una data.

Una definizione: {id, nome, descrizione, principale, rapporto: {num, den}, inizio: {anno, giorno, secondi} (il giorno
dell'anno da 0), settimana_scarto, mesi: [{id, nome, giorni}], settimana: [{id, nome}], ere: [{id, nome, dall_anno,
all_anno}], lune: [{id, nome, ciclo_giorni, fase_zero, fasi}]}, mesi e settimana nel loro ordine.

**La luna** (D510) è facoltativa e si legge qui (`fase`, `prossima`, `lune`), solo sul server: la data di un evento
«alla prossima luna nuova» si calcola una volta e resta una data come le altre. Nessun pezzo dipende dalla luna: è
un dato aperto, che la mappa futura potrà incapsulare.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, memo
from .mech import CD_SECONDI
from .models import Calendario, CalendarioEra, CalendarioGiorno, CalendarioLuna, CalendarioMese, Voce

TIPO = "calendario"
GIORNO_S = CD_SECONDI["giorni"]  # D524: le unità di tempo stanno in app/mech.py
MAX_MESI, MAX_GIORNI_MESE, MAX_SETTIMANA, MAX_RAPPORTO, MAX_ANNO = 100, 1000, 30, 1000, 100_000
# D510: le lune di un calendario. I nomi delle fasi di partenza, in ordine dalla luna nuova; il Master ne scrive altri
FASI_LUNA = ("Luna nuova", "Luna crescente", "Primo quarto", "Gibbosa crescente", "Luna piena", "Gibbosa calante",
             "Ultimo quarto", "Luna calante")
MAX_LUNE, MAX_FASI, MAX_CICLO = 10, 30, 100_000
NUOVA, PIENA = 0.0, 0.5  # le frazioni del ciclo della luna nuova e della piena


class CalendarioNonValido(ValueError):
    pass


# ---------------------------------------------------------------- la lettura (funzioni pure)

def anno_s(d: dict) -> int:
    """I secondi di un anno del calendario: la somma dei giorni dei mesi."""
    return sum(int(m["giorni"]) for m in d["mesi"]) * GIORNO_S


def _inizio_s(d: dict) -> int:
    i = d["inizio"]
    return int(i["anno"]) * anno_s(d) + int(i["giorno"]) * GIORNO_S + int(i["secondi"])


def _del_calendario(d: dict, ora: int) -> int:
    """I secondi del calendario dal suo anno 0 all'ora `ora` dell'orologio (secondi di gioco, ≥ 0)."""
    r = d["rapporto"]
    return _inizio_s(d) + (int(ora) * int(r["num"])) // int(r["den"])


def data(d: dict, ora: int) -> dict:
    """**Che giorno è** nel calendario `d` all'ora `ora` dell'orologio: {calendario_id, anno, mese {id, nome, ordine},
    giorno (del mese, da 1), giorno_anno (da 1), settimana {id, nome} | None, era {id, nome} | None, ora, minuto,
    secondo, testo}. Prima dell'apertura (ora < 0) vale l'apertura."""
    cs = _del_calendario(d, max(0, int(ora)))
    a_s = anno_s(d)
    anno, resto = divmod(cs, a_s)
    giorno_anno, nel_giorno = divmod(resto, GIORNO_S)
    resto_g, ordine = giorno_anno, 0
    for ordine, m in enumerate(d["mesi"]):
        if resto_g < int(m["giorni"]):
            break
        resto_g -= int(m["giorni"])
    mese = d["mesi"][ordine]
    sett = None
    if d["settimana"]:
        g = d["settimana"][(cs // GIORNO_S + int(d["settimana_scarto"])) % len(d["settimana"])]
        sett = {"id": g["id"], "nome": g["nome"]}
    era = next(({"id": e["id"], "nome": e["nome"]} for e in d["ere"]
                if int(e["dall_anno"]) <= anno and (e["all_anno"] is None or anno < int(e["all_anno"]))), None)
    h, s = divmod(nel_giorno, 3600)
    mi, se = divmod(s, 60)
    out = {"calendario_id": d["id"], "anno": anno, "mese": {"id": mese["id"], "nome": mese["nome"], "ordine": ordine},
           "giorno": resto_g + 1, "giorno_anno": giorno_anno + 1, "settimana": sett, "era": era,
           "ora": h, "minuto": mi, "secondo": se}
    out["testo"] = testo(out)
    return out


def testo(x: dict) -> str:
    """«domenica 1 gennaio 2045 · 08:05», «1 Primo mese 1844 · 00:00»: una data come si dice al tavolo."""
    sett = f"{x['settimana']['nome']} " if x.get("settimana") else ""
    return f"{sett}{x['giorno']} {x['mese']['nome']} {x['anno']} · {x['ora']:02d}:{x['minuto']:02d}"


def secondi(d: dict, anno: int, mese: int, giorno: int, ora: int = 0, minuto: int = 0) -> int | None:
    """**L'ora dell'orologio** a cui il calendario `d` legge quella data (`mese` = l'ordine, da 0; `giorno` del mese,
    da 1): il primo secondo di gioco che ci arriva. None se la data non esiste nel calendario o viene prima
    dell'apertura dell'MMO."""
    vals = (anno, mese, giorno, ora, minuto)
    if any(isinstance(v, bool) or not isinstance(v, int) for v in vals):
        return None
    if anno < 0 or not 0 <= mese < len(d["mesi"]) or not 1 <= giorno <= int(d["mesi"][mese]["giorni"]) \
            or not 0 <= ora < 24 or not 0 <= minuto < 60:
        return None
    prima = sum(int(m["giorni"]) for m in d["mesi"][:mese])
    cs = anno * anno_s(d) + (prima + giorno - 1) * GIORNO_S + ora * 3600 + minuto * 60
    delta = cs - _inizio_s(d)
    if delta < 0:
        return None
    r = d["rapporto"]
    return -(-(delta * int(r["den"])) // int(r["num"]))


# ---------------------------------------------------------------- la luna (D510)

def fasi_di(luna: dict) -> list[str]:
    """I nomi delle fasi di una luna, dalla luna nuova: i suoi o quelli di partenza."""
    return list(luna.get("fasi") or FASI_LUNA)


def _frazione(d: dict, luna: dict, ora: int) -> float:
    """A che punto del ciclo è la luna all'ora `ora` dell'orologio: da 0 (nuova) a 1 escluso; 0,5 è la piena. Il ciclo
    si conta in giorni del calendario `d` (il suo rapporto con il tempo di gioco) dall'ora zero dell'orologio."""
    r = d["rapporto"]
    giorni = max(0, int(ora)) * int(r["num"]) / int(r["den"]) / GIORNO_S
    return (float(luna["fase_zero"]) + giorni / float(luna["ciclo_giorni"])) % 1.0


def fase(d: dict, luna: dict, ora: int) -> dict:
    """**La fase della luna** all'ora `ora`: {indice, nome, frazione}. Ogni fase è centrata sul suo punto del ciclo
    (con otto fasi la piena va da 7/16 a 9/16)."""
    f = _frazione(d, luna, ora)
    nomi = fasi_di(luna)
    i = int(f * len(nomi) + 0.5) % len(nomi)
    return {"indice": i, "nome": nomi[i], "frazione": round(f, 4)}


def prossima(d: dict, luna: dict, ora: int, punto: float) -> int:
    """**L'ora dell'orologio della prossima volta** che la luna arriva al punto `punto` del ciclo (NUOVA, PIENA), dopo
    `ora` (mai `ora` stessa): il primo secondo di gioco in cui ci è arrivata. Un evento «alla prossima luna nuova» si
    scrive con questa data, come ogni altra data: la luna non è un vincolo dell'evento."""
    ora = max(0, int(ora))
    r = d["rapporto"]
    manca = (float(punto) - _frazione(d, luna, ora)) % 1.0
    if manca <= 1e-12:
        manca = 1.0
    secondi_cal = manca * float(luna["ciclo_giorni"]) * GIORNO_S
    return ora + max(1, math.ceil(secondi_cal * int(r["den"]) / int(r["num"]) - 1e-6))


def lune(db: Session, ora: int) -> list[dict]:
    """**Le lune di ogni calendario all'ora `ora`** (D510): [{calendario_id, calendario, luna_id, nome, fase,
    fasi, prossima_nuova, prossima_piena}], il principale per primo. Vuoto se nessun calendario ha una luna."""
    out = []
    for d in definizioni(db):
        for x in d.get("lune") or []:
            out.append({"calendario_id": d["id"], "calendario": d["nome"], "luna_id": x["id"], "nome": x["nome"],
                        "ciclo_giorni": x["ciclo_giorni"], "fasi": fasi_di(x), "fase": fase(d, x, ora),
                        "prossima_nuova": prossima(d, x, ora, NUOVA), "prossima_piena": prossima(d, x, ora, PIENA)})
    return out


# ---------------------------------------------------------------- le definizioni

def _definizione(db: Session, c: Calendario) -> dict:
    mesi = db.scalars(select(CalendarioMese).where(CalendarioMese.calendario_id == c.voce_id)
                      .order_by(CalendarioMese.ordine))
    sett = db.scalars(select(CalendarioGiorno).where(CalendarioGiorno.calendario_id == c.voce_id)
                      .order_by(CalendarioGiorno.ordine))
    ere = db.scalars(select(CalendarioEra).where(CalendarioEra.calendario_id == c.voce_id)
                     .order_by(CalendarioEra.dall_anno))
    return {"id": c.voce_id, "nome": c.voce.nome, "descrizione": c.voce.descrizione,
            "archiviato": c.voce.stato == "archiviata", "principale": bool(c.principale),
            "rapporto": {"num": c.rapporto_num, "den": c.rapporto_den},
            "inizio": {"anno": c.inizio_anno, "giorno": c.inizio_giorno, "secondi": c.inizio_secondi},
            "settimana_scarto": c.settimana_scarto,
            "mesi": [{"id": m.id, "nome": m.nome, "giorni": m.giorni} for m in mesi],
            "settimana": [{"id": g.id, "nome": g.nome} for g in sett],
            "ere": [{"id": e.id, "nome": e.nome, "dall_anno": e.dall_anno, "all_anno": e.all_anno} for e in ere],
            "lune": [_luna_def(x) for x in db.scalars(select(CalendarioLuna)
                                                       .where(CalendarioLuna.calendario_id == c.voce_id)
                                                       .order_by(CalendarioLuna.id))]}


def _luna_def(x: CalendarioLuna) -> dict:
    return {"id": x.id, "nome": x.nome, "ciclo_giorni": x.ciclo_giorni, "fase_zero": x.fase_zero,
            "fasi": list(x.fasi) if x.fasi else None}


def definizioni(db: Session, *, archiviati: bool = False) -> list[dict]:
    """I calendari, il principale per primo e poi per nome; senza gli archiviati, salvo `archiviati`. Si leggono una
    volta finché il catalogo non cambia (app/memo.py, `di_catalogo`)."""
    def calcola() -> list[dict]:
        cs = db.scalars(select(Calendario).join(Voce, Voce.id == Calendario.voce_id).order_by(Voce.nome_norm))
        out = [_definizione(db, c) for c in cs]
        return sorted(out, key=lambda d: not d["principale"])
    tutte = memo.di_catalogo(db, "calendari.definizioni", calcola)
    return tutte if archiviati else [d for d in tutte if not d["archiviato"]]


def leggi(db: Session, ora: int) -> dict:
    """**L'ora `ora` dell'orologio letta da ogni calendario** (D380): {secondi, testo (del principale), date: [data
    di ogni calendario, il principale per primo]}. Senza calendari (un DB prima della revisione 0086) il testo è
    «Giorno N · hh:mm», come si leggeva prima."""
    ora = int(ora)
    date = [data(d, ora) for d in definizioni(db)]
    if date:
        return {"secondi": ora, "testo": date[0]["testo"], "date": date}
    g, s = divmod(max(0, ora), GIORNO_S)
    return {"secondi": ora, "testo": f"Giorno {g} · {s // 3600:02d}:{s % 3600 // 60:02d}", "date": []}


# ---------------------------------------------------------------- il Master

def _intero(v, cosa: str, minimo: int, massimo: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= massimo:
        raise CalendarioNonValido(f"{cosa}: un intero fra {minimo} e {massimo}.")
    return v


def _nome_riga(v, cosa: str, lung: int) -> str:
    n = " ".join(str(v or "").split())
    if not n:
        raise CalendarioNonValido(f"{cosa}: il nome è vuoto.")
    if len(n) > lung:
        raise CalendarioNonValido(f"{cosa}: il nome è lungo al più {lung} caratteri.")
    return n


def _unici(nomi: list[str], cosa: str) -> None:
    visti = set()
    for n in nomi:
        k = catalogo.norm(n)
        if k in visti:
            raise CalendarioNonValido(f"Due {cosa} con lo stesso nome: «{n}».")
        visti.add(k)


def _mesi_validi(righe) -> list[dict]:
    if not isinstance(righe, list) or not 1 <= len(righe) <= MAX_MESI:
        raise CalendarioNonValido(f"Un calendario ha da 1 a {MAX_MESI} mesi.")
    out = [{"id": x.get("id"), "nome": _nome_riga(x.get("nome"), "Un mese", 40),
            "giorni": _intero(x.get("giorni"), "I giorni di un mese", 1, MAX_GIORNI_MESE)} for x in righe]
    _unici([m["nome"] for m in out], "mesi")
    return out


def _settimana_valida(righe) -> list[dict]:
    if not isinstance(righe, list) or len(righe) > MAX_SETTIMANA:
        raise CalendarioNonValido(f"Una settimana ha al più {MAX_SETTIMANA} giorni (anche nessuno).")
    out = [{"id": x.get("id"), "nome": _nome_riga(x.get("nome"), "Un giorno della settimana", 40)} for x in righe]
    _unici([g["nome"] for g in out], "giorni della settimana")
    return out


def _ere_valide(righe) -> list[dict]:
    if not isinstance(righe, list):
        raise CalendarioNonValido("Le ere sono un elenco.")
    out = []
    for x in righe:
        da = _intero(x.get("dall_anno"), "L'anno da cui comincia un'era", 0, MAX_ANNO)
        a = x.get("all_anno")
        a = None if a is None else _intero(a, "L'anno in cui finisce un'era", da + 1, MAX_ANNO)  # escluso: lì comincia la dopo
        out.append({"id": x.get("id"), "nome": _nome_riga(x.get("nome"), "Un'era", 80), "dall_anno": da,
                    "all_anno": a})
    _unici([e["nome"] for e in out], "ere")
    out.sort(key=lambda e: e["dall_anno"])
    for prima, dopo in zip(out, out[1:]):
        if prima["all_anno"] is None or prima["all_anno"] > dopo["dall_anno"]:
            raise CalendarioNonValido(f"Le ere «{prima['nome']}» e «{dopo['nome']}» si sovrappongono.")
    return out


def _lune_valide(righe) -> list[dict]:
    """D510: le lune di un calendario, anche nessuna. Il ciclo in giorni (anche con i decimali), la fase all'ora zero
    come frazione del ciclo (0 nuova, 0,5 piena), i nomi delle fasi (vuoto: quelli di partenza)."""
    if not isinstance(righe, list) or len(righe) > MAX_LUNE:
        raise CalendarioNonValido(f"Un calendario ha al più {MAX_LUNE} lune (anche nessuna).")
    out = []
    for x in righe:
        nome = _nome_riga(x.get("nome"), "Una luna", 40)
        ciclo = x.get("ciclo_giorni")
        if isinstance(ciclo, bool) or not isinstance(ciclo, (int, float)) or not 0 < ciclo <= MAX_CICLO:
            raise CalendarioNonValido(f"«{nome}»: il ciclo è un numero di giorni maggiore di zero (al più {MAX_CICLO}).")
        f0 = x.get("fase_zero", 0)
        if isinstance(f0, bool) or not isinstance(f0, (int, float)) or not 0 <= f0 < 1:
            raise CalendarioNonValido(f"«{nome}»: la fase all'apertura è una frazione del ciclo da 0 a 1 escluso.")
        fasi = x.get("fasi")
        if fasi is not None:
            if not isinstance(fasi, list) or not 2 <= len(fasi) <= MAX_FASI:
                raise CalendarioNonValido(f"«{nome}»: le fasi sono da 2 a {MAX_FASI} nomi (o nessuno: quelle di partenza).")
            fasi = [_nome_riga(n, "Una fase della luna", 40) for n in fasi]
            _unici(fasi, "fasi della luna")
        out.append({"id": x.get("id"), "nome": nome, "ciclo_giorni": float(ciclo), "fase_zero": float(f0),
                    "fasi": fasi or None})
    _unici([x["nome"] for x in out], "lune")
    return out


def _sostituisci(db: Session, modello, cid: int, righe: list[dict], campi: tuple[str, ...], *,
                 ordinate: bool) -> None:
    """Le righe figlie del calendario diventano `righe`: quelle con un id del calendario si aggiornano (l'id resta, è
    il riferimento), le altre nascono, quelle che mancano si tolgono. L'ordine (se `ordinate`) è quello dell'elenco."""
    vecchie = {r.id: r for r in db.scalars(select(modello).where(modello.calendario_id == cid))}
    tenute = {x["id"] for x in righe if x.get("id") in vecchie}
    for rid, r in vecchie.items():
        if rid not in tenute:
            db.delete(r)
    # prima nomi e ordini provvisori, poi quelli veri: i vincoli di unicità non vedono mai due righe uguali
    for i, rid in enumerate(tenute):
        vecchie[rid].nome = f"~provvisorio {i}~"
        if ordinate:
            vecchie[rid].ordine = MAX_MESI * 10 + i
        if modello is CalendarioEra:
            vecchie[rid].dall_anno, vecchie[rid].all_anno = MAX_ANNO + 1 + i, None
    db.flush()
    for i, x in enumerate(righe):
        valori = {k: x[k] for k in campi}
        if ordinate:
            valori["ordine"] = i
        r = vecchie.get(x.get("id")) if x.get("id") in tenute else None
        if r is None:
            db.add(modello(calendario_id=cid, **valori))
        else:
            for k, v in valori.items():
                setattr(r, k, v)
    db.flush()


def _calendario(db: Session, cid) -> Calendario:
    c = db.get(Calendario, cid) if isinstance(cid, int) and not isinstance(cid, bool) else None
    if c is None:
        raise CalendarioNonValido("Calendario non trovato.")
    return c


def _imposta_inizio(d: dict, inizio: dict) -> dict:
    """La data dell'apertura dell'MMO scritta dal Master ({anno, mese (ordine), giorno (da 1), ora, minuto}) nella
    forma della definizione ({anno, giorno dell'anno da 0, secondi})."""
    if not isinstance(inizio, dict):
        raise CalendarioNonValido("La data dell'apertura è {anno, mese, giorno, ora, minuto}.")
    anno = _intero(inizio.get("anno"), "L'anno dell'apertura", 0, MAX_ANNO)
    mese = _intero(inizio.get("mese"), "Il mese dell'apertura", 0, len(d["mesi"]) - 1)
    giorno = _intero(inizio.get("giorno"), "Il giorno dell'apertura", 1, int(d["mesi"][mese]["giorni"]))
    ora = _intero(inizio.get("ora", 0), "L'ora dell'apertura", 0, 23)
    minuto = _intero(inizio.get("minuto", 0), "Il minuto dell'apertura", 0, 59)
    prima = sum(int(m["giorni"]) for m in d["mesi"][:mese])
    return {"anno": anno, "giorno": prima + giorno - 1, "secondi": ora * 3600 + minuto * 60}


def _scarto(d: dict, apertura: int) -> int:
    """Lo scarto della settimana perché all'apertura dell'MMO sia il giorno `apertura` (indice) della settimana."""
    n = len(d["settimana"])
    return 0 if n == 0 else (apertura - _del_calendario(d, 0) // GIORNO_S) % n


def _scrivi(db: Session, c: Calendario, dati: dict, nuovo: bool) -> Calendario:
    d = _definizione(db, c) if not nuovo else {"id": c.voce_id, "mesi": [], "settimana": [], "ere": [],
                                               "rapporto": {"num": 1, "den": 1}, "settimana_scarto": 0,
                                               "inizio": {"anno": 0, "giorno": 0, "secondi": 0}}
    apertura_prima = data(d, 0)["settimana"] if d["mesi"] and d["settimana"] else None
    if "mesi" in dati or nuovo:
        d["mesi"] = _mesi_validi(dati.get("mesi"))
    if "settimana" in dati:
        d["settimana"] = _settimana_valida(dati["settimana"])
    if "ere" in dati:
        d["ere"] = _ere_valide(dati["ere"])
    if "lune" in dati:
        d["lune"] = _lune_valide(dati["lune"])
    if "rapporto" in dati or nuovo:
        r = dati.get("rapporto") or {}
        if not isinstance(r, dict):
            raise CalendarioNonValido("Il rapporto è {num, den}: secondi del calendario per secondi di gioco.")
        d["rapporto"] = {"num": _intero(r.get("num"), "Il rapporto (numeratore)", 1, MAX_RAPPORTO),
                         "den": _intero(r.get("den"), "Il rapporto (denominatore)", 1, MAX_RAPPORTO)}
    if "inizio" in dati or nuovo:
        d["inizio"] = _imposta_inizio(d, dati.get("inizio"))
    elif d["inizio"]["giorno"] >= anno_s(d) // GIORNO_S:
        raise CalendarioNonValido("Con i mesi nuovi la data dell'apertura non c'è più: indicala di nuovo.")
    if "settimana_apertura" in dati and dati["settimana_apertura"] is not None:
        idx = _intero(dati["settimana_apertura"], "Il giorno della settimana dell'apertura", 0,
                      max(0, len(d["settimana"]) - 1))
    elif apertura_prima is not None and any(g["id"] == apertura_prima["id"] for g in d["settimana"]):
        # il giorno della settimana dell'apertura resta lo stesso, se c'è ancora
        idx = next(i for i, g in enumerate(d["settimana"]) if g["id"] == apertura_prima["id"])
    else:
        idx = 0
    c.rapporto_num, c.rapporto_den = d["rapporto"]["num"], d["rapporto"]["den"]
    c.inizio_anno, c.inizio_giorno, c.inizio_secondi = (d["inizio"]["anno"], d["inizio"]["giorno"],
                                                         d["inizio"]["secondi"])
    db.flush()
    if "mesi" in dati or nuovo:
        _sostituisci(db, CalendarioMese, c.voce_id, d["mesi"], ("nome", "giorni"), ordinate=True)
    if "settimana" in dati:
        _sostituisci(db, CalendarioGiorno, c.voce_id, d["settimana"], ("nome",), ordinate=True)
    if "ere" in dati:
        _sostituisci(db, CalendarioEra, c.voce_id, d["ere"], ("nome", "dall_anno", "all_anno"), ordinate=False)
    if "lune" in dati:
        _sostituisci(db, CalendarioLuna, c.voce_id, d["lune"], ("nome", "ciclo_giorni", "fase_zero", "fasi"),
                     ordinate=False)
    c.settimana_scarto = _scarto(d, idx)
    db.flush()
    return c


def _diventa_principale(db: Session, c: Calendario) -> None:
    for altro in db.scalars(select(Calendario).where(Calendario.principale.is_(True))):
        altro.principale = False
    db.flush()
    c.principale = True
    db.flush()


def crea(db: Session, dati: dict) -> Calendario:
    """Un calendario nuovo (D380): nome, descrizione, rapporto, data dell'apertura, mesi, settimana, ere. Il primo è
    principale; un altro lo diventa solo se lo si chiede."""
    try:
        v = catalogo.crea(db, TIPO, dati.get("nome") or "", descrizione=catalogo.testo(dati.get("descrizione"), 2000,
                                                                                         "La descrizione") or None,
                          stato="definita")
    except catalogo.VoceNonValida as e:
        raise CalendarioNonValido(str(e)) from None
    nessuno = db.scalar(select(Calendario.voce_id)) is None
    c = Calendario(voce_id=v.id, principale=False)
    db.add(c)
    db.flush()
    _scrivi(db, c, dati, nuovo=True)
    if nessuno or dati.get("principale"):
        _diventa_principale(db, c)
    memo.dimentica(db)
    return c


def modifica(db: Session, cid, dati: dict) -> Calendario:
    """Il Master cambia un calendario: nome, descrizione, rapporto, data dell'apertura, mesi, settimana, ere,
    principale, archiviato. Le date scritte sull'orologio non cambiano: cambia come si leggono (C10). Il principale
    non si archivia e non smette di esserlo da sé: si fa principale un altro."""
    c = _calendario(db, cid)
    try:
        if "nome" in dati:
            catalogo.rinomina(db, c.voce, dati["nome"] or "")
        if "descrizione" in dati:
            catalogo.descrivi(db, c.voce, catalogo.testo(dati["descrizione"], 2000, "La descrizione") or None)
    except catalogo.VoceNonValida as e:
        raise CalendarioNonValido(str(e)) from None
    if dati.get("principale") is False and c.principale:
        raise CalendarioNonValido("Un calendario resta principale finché non fai principale un altro.")
    if dati.get("archiviato") is True and (c.principale or dati.get("principale")):
        raise CalendarioNonValido("Il calendario principale non si archivia: fai principale un altro.")
    if dati.get("principale") is True and c.voce.stato == "archiviata" and dati.get("archiviato") is not False:
        raise CalendarioNonValido("Un calendario archiviato non diventa principale.")
    _scrivi(db, c, dati, nuovo=False)
    if "archiviato" in dati:
        catalogo.imposta_stato(db, c.voce, bool(dati["archiviato"]))
    if dati.get("principale") is True and not c.principale:
        _diventa_principale(db, c)
    memo.dimentica(db)
    return c


def api(db: Session, cid: int) -> dict:
    """La definizione di un calendario per le rotte, con la data dell'apertura dell'MMO già letta."""
    d = next(x for x in definizioni(db, archiviati=True) if x["id"] == cid)
    return {**d, "apertura": data(d, 0)}


# ---------------------------------------------------------------- il seme

def _revisione_0086():
    """La revisione 0086, che porta i calendari di partenza: un dato solo per i DB nuovi e quelli migrati."""
    import importlib.util
    from pathlib import Path
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0086_calendari.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0086", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> int:
    """I calendari di partenza (D380) su un DB che non li ha: quelli della revisione 0086."""
    db.flush()
    fatti = _revisione_0086().semina_calendari(db.connection())
    memo.dimentica(db)
    return fatti
