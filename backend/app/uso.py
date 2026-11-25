"""L'uso delle abilità (passo 7c della migrazione a entità, docs/migrazione/SCHEMA.md §4.7, §4.7b e §7; D2, D10,
D30, D59).

È il solo modulo che scrive `uso_abilita`, `uso_nodo` e `roll_nodo`.

- **Si usa solo ciò che viene dal catalogo (D59)**: `per_motore` prepara per il motore di combattimento le abilità
  che un personaggio conosce (`pg_abilita`), con la meccanica effettiva (base più varianti) e le specializzazioni
  come passive sempre attive. Le abilità scritte sulle schede non passano di qui: non si usano più.
- **Il paradigma (D10)**: quando usa un'abilità il giocatore sceglie con quale nodo dell'albero la esegue. Più nodi
  dello stesso albero si combinano solo se ciascuno è padroneggiato, e i gradi si sommano. Lo verifica `paradigma`,
  l'unico punto che lo fa, con le tre letture del grado di app/pg_abilita.py.
  - Una **skill** si esegue con un nodo del suo albero: lei stessa (predefinito) o un altro nodo.
  - Un **incantesimo** si esegue, per ogni sua sfera, con un nodo dell'albero della conoscenza di quella sfera
    (`abilita.sfera_id`, D3: mai per nome): la radice se il giocatore non sceglie. Chi non conosce la sfera lancia
    lo stesso (D30), con grado 0 in quella sfera.
  - Un **miracolo** e le abilità dei titoli non hanno un albero: il nodo è l'istanza stessa.
- **L'overcast (D30)** si calcola qui, al lancio: il grado del paradigma di una sfera è sotto il livello di lancio
  dell'incantesimo. È una conseguenza, non un permesso: non blocca nulla. Si registra con l'uso e il Master lo può
  togliere dopo (`correggi_overcast`). Vale allo stesso modo per gli incantesimi combinati: `COMBO_GRADE` non c'è più.
- **Lo storico (D2)**: ogni uso è una riga di `uso_abilita` con i suoi nodi in `uso_nodo`, e l'istanza conta un uso
  in più. Ogni tiro con un bonus da un'abilità ha i suoi nodi in `roll_nodo`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB
from . import mech as MECH
from . import pg_abilita as PA
from . import richieste_abilita as RA
from . import status as ST
from . import tipi_danno as TD
from .models import PgAbilita, Roll, RollNodo, UsoAbilita, UsoNodo

Portatore = PA.Portatore
PREFISSO = "ist:"       # la chiave nel motore di un'abilità del catalogo: "ist:<id dell'istanza>"
PREFISSO_SPEC = "spec:"  # la chiave nel motore di una specializzazione: "spec:<id della particolarità>"
MAX_ESITO = 2000
MAX_NODI = 12
BACKLASH_OVERCAST = 2  # ciò che l'overcast aggiunge alla gravità del backlash (rules.backlash)


class UsoNonValido(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def chiave(istanza_id: int) -> str:
    return f"{PREFISSO}{int(istanza_id)}"


def istanza_di_chiave(testo) -> int | None:
    """L'id dell'istanza indicata dalla chiave di un'abilità nel motore; None se non è un'abilità del catalogo."""
    t = str(testo or "")
    return int(t[len(PREFISSO):]) if t.startswith(PREFISSO) and t[len(PREFISSO):].isdigit() else None


# ---------------------------------------------------------------- gli alberi e il paradigma (D10)

def _nodo(db: Session, r: PgAbilita, profondita: int = 0) -> dict:
    a = AB.per_id(db, r.abilita_id)
    return {"id": r.id, "abilita_id": r.abilita_id, "nome": a.voce.nome, "parent_id": r.parent_id,
            "profondita": profondita, "grado": PA.grado_nodo(r), "x": PA.x_di(a),
            "padroneggiato": PA.padroneggiato(db, r)}


def _nodi_albero(db: Session, radice: PgAbilita) -> list[dict]:
    """I nodi di un albero come si mostrano: la radice e sotto i rami, ognuno con il suo grado e la padronanza."""
    out: list[dict] = []

    def scendi(r: PgAbilita, profondita: int) -> None:
        out.append(_nodo(db, r, profondita))
        for f in PA._figli(db, r):
            scendi(f, profondita + 1)
    scendi(radice, 0)
    return out


def alberi(db: Session, p: Portatore, r: PgAbilita) -> list[dict]:
    """Gli alberi fra i cui nodi si sceglie il paradigma per usare l'istanza `r` (D10).
    [{sfera_id, sfera (codice, per mostrarla), radice_id (None = il personaggio non conosce quella sfera), nodi[…],
      predefinito[id…] (ciò che vale se il giocatore non sceglie), complessivo (grado complessivo dell'albero: solo
      un'informazione)}].
    Skill: il suo albero, predefinito lei stessa. Incantesimo: un albero per sfera, quello della conoscenza della
    sfera, predefinita la radice. Miracolo e abilità dei titoli: l'istanza da sola."""
    a = AB.per_id(db, r.abilita_id)
    if a.sottotipo == "incantesimo" and a.sfere:
        out = []
        tipi = ST.tipi_danno(db)
        for riga in a.sfere:
            conoscenza = AB.conoscenza_della_sfera(db, riga.sfera_id)
            radice = PA.conosce(db, p, conoscenza.voce_id) if conoscenza is not None else None
            out.append({"sfera_id": riga.sfera_id, "sfera": TD.nome(tipi, TD.rif_voce(riga.sfera_id)),
                        "radice_id": radice.id if radice else None,
                        "nodi": _nodi_albero(db, radice) if radice else [],
                        "predefinito": [radice.id] if radice else [],
                        "complessivo": PA.grado_complessivo(db, radice) if radice else 0})
        return out
    if a.sottotipo == "skill":
        radice = PA.radice_di(db, r)
        return [{"sfera_id": None, "sfera": None, "radice_id": radice.id, "nodi": _nodi_albero(db, radice),
                 "predefinito": [r.id], "complessivo": PA.grado_complessivo(db, radice)}]
    return [{"sfera_id": None, "sfera": None, "radice_id": r.id, "nodi": [_nodo(db, r)], "predefinito": [r.id],
             "complessivo": PA.grado_nodo(r)}]


def paradigma(db: Session, p: Portatore, r: PgAbilita, nodi: Iterable[int] | None = None) -> dict:
    """**Il paradigma con cui l'istanza `r` viene usata** (D10), verificato. `nodi` = gli id dei nodi scelti dal
    giocatore; vuoto = quelli predefiniti. È l'unico punto che applica le regole di D10:
    - ogni nodo scelto appartiene a uno degli alberi dell'abilità (`alberi`);
    - più nodi dello stesso albero si combinano solo se ciascuno è padroneggiato (`pg_abilita.padroneggiato`); in quel
      caso i gradi si sommano;
    - un albero per cui non si è scelto nulla vale con il suo predefinito.
    Ritorna {nodi[id…] (tutti, da registrare), alberi[{sfera_id, sfera, nodi[id…], nomi[…], grado}],
    grado (il grado con cui l'abilità viene eseguita), efficacia, livello_lancio, overcast, note[righe per il registro]}.
    **Il grado usato**: per una skill, quello del paradigma del suo albero; per un incantesimo, un miracolo o
    un'abilità di un titolo, quello della sua istanza: il paradigma delle sfere serve all'overcast (SCHEMA §7).
    **L'efficacia** è quella della definizione, se la indica; altrimenti il grado usato.
    Non concede e non vieta nulla in base al grado (D10): rifiuta solo un paradigma scritto male."""
    a = AB.per_id(db, r.abilita_id)
    trees = alberi(db, p, r)
    scelti = list(dict.fromkeys(nodi or []))
    if len(scelti) > MAX_NODI or any(isinstance(n, bool) or not isinstance(n, int) for n in scelti):
        raise UsoNonValido("Paradigma: indica i nodi con il loro id.")
    dove = {n["id"]: i for i, t in enumerate(trees) for n in t["nodi"]}
    fuori = [n for n in scelti if n not in dove]
    if fuori:
        raise UsoNonValido(f"Paradigma: il nodo scelto non appartiene all'albero di «{a.voce.nome}». Si combinano "
                           "solo nodi dello stesso albero.")
    out_alberi, tutti, note = [], [], []
    for i, t in enumerate(trees):
        miei = [n for n in scelti if dove[n] == i] or list(t["predefinito"])
        per_id = {n["id"]: n for n in t["nodi"]}
        if len(miei) > 1:
            deboli = [per_id[n] for n in miei if not per_id[n]["padroneggiato"]]
            if deboli:
                d = deboli[0]
                raise UsoNonValido(f"Paradigma: «{d['nome']}» è al grado {d['grado']} e non è padroneggiato (serve il "
                                   f"grado {d['x']}): più nodi si combinano solo se ciascuno è padroneggiato.")
        grado = sum(per_id[n]["grado"] for n in miei)
        out_alberi.append({"sfera_id": t["sfera_id"], "sfera": t["sfera"], "nodi": miei,
                           "nomi": [per_id[n]["nome"] for n in miei], "grado": grado})
        tutti += miei
    if a.sottotipo == "skill":
        grado = out_alberi[0]["grado"]
        if out_alberi[0]["nodi"] != [r.id]:
            note.append(f"Paradigma: {' + '.join(out_alberi[0]['nomi'])} (grado {grado}).")
    else:
        grado = PA.grado_nodo(r)
    livello = a.livello_lancio if a.sottotipo == "incantesimo" else None
    overcast = False
    for t in out_alberi:
        if t["sfera_id"] is None:
            continue
        come = " + ".join(t["nomi"]) if t["nomi"] else f"{t['sfera']} non studiata"
        note.append(f"Paradigma: {come} (grado {t['grado']}).")
        if livello is not None and t["grado"] < livello:
            overcast = True
            note.append(f"Overcast: {t['sfera']} grado {t['grado']}, sotto il livello di lancio {livello} "
                        f"(+{BACKLASH_OVERCAST} al backlash). Il Master può toglierlo.")
    return {"nodi": list(dict.fromkeys(tutti)), "alberi": out_alberi, "grado": grado,
            "efficacia": a.efficacia or grado, "livello_lancio": livello, "overcast": overcast, "note": note}


def per_anteprima(par: Mapping) -> dict:
    """Ciò che del paradigma si mostra prima di confermare: i gradi per albero, il livello di lancio, l'overcast."""
    return {k: par[k] for k in ("alberi", "grado", "efficacia", "livello_lancio", "overcast", "note")}


def per_azione(par: Mapping) -> dict:
    """Ciò che del paradigma serve al motore (`azione["uso"]`): il grado, l'efficacia e le righe per il registro."""
    return {"grado": par["grado"], "efficacia": par["efficacia"], "note": list(par["note"])}


def gradi_sfere(db: Session, p: Portatore) -> dict[str, dict]:
    """Il grado del personaggio nelle sfere che ha studiato: {codice della sfera: {istanza_id, grado, complessivo,
    pct}}. La sfera si trova per id sulla skill che ne è la conoscenza (`abilita.sfera_id`, D3), mai per nome né
    cercando «knowledge» nel tipo. `grado` = quello della radice (`grado_nodo`), `complessivo` = l'ampiezza dell'albero
    (`grado_complessivo`). Solo informazione (D10): lo mostrano la Forgia e le richieste di incantesimo (SCHEMA §7)."""
    righe = PA._righe(db, p)
    if not righe:
        return {}
    tipi = ST.tipi_danno(db)
    out = {}
    for r in righe:
        if r.parent_id is not None:
            continue
        a = AB.per_id(db, r.abilita_id)
        if a.sfera_id is None:
            continue
        out[TD.nome(tipi, TD.rif_voce(a.sfera_id))] = {
            "istanza_id": r.id, "grado": PA.grado_nodo(r), "complessivo": PA.grado_complessivo(db, r),
            "pct": int(r.pct) if float(r.pct).is_integer() else round(float(r.pct), 2)}
    return out


# ---------------------------------------------------------------- le abilità di un personaggio per il motore (D59)

def _citate(m: Mapping, tab: Mapping) -> dict:
    """{riferimento: nome} di ciò che la meccanica cita (dopo quale abilità, combo, fusione): il motore lo usa solo
    per scrivere il registro con i nomi."""
    rifs: list[str] = []
    for e in AB._effetti(dict(m)):
        tr = e.get("trigger") or {}
        if tr.get("evento") == "dopo_abilita" and tr.get("abilita"):
            rifs.append(tr["abilita"])
    rifs += [i.get("dopo") for i in m.get("interazioni") or [] if i.get("dopo")]
    rifs += list(m.get("fusione") or [])
    nomi = tab.get("abilita_nomi") or {}
    out = {}
    # la statistica modificata e la specie evocata, per chi scrive il registro e l'etichetta dello status
    for e in AB._effetti(dict(m)):
        az = e.get("azione") or {}
        vid = TD.voce_di(az.get("stat"))
        if vid is not None:
            out[az["stat"]] = (tab.get("statistiche_codici") or {}).get(vid) or TD.nome(tab.get("tipi_danno"), az["stat"])
        vid = TD.voce_di(az.get("nome")) if az.get("op") == "evoca" else None
        if vid is not None and (tab.get("creature_nomi") or {}).get(vid):
            out[az["nome"]] = tab["creature_nomi"][vid]
    for r in rifs:
        if str(r).startswith("#"):
            out[r] = "#" + TD.nome(tab.get("tipi_danno"), str(r)[1:])
        elif r == AB.RIF_ATTACCO:
            out[r] = "Attacco"
        elif TD.voce_di(r) is not None and nomi.get(TD.voce_di(r)):
            out[r] = nomi[TD.voce_di(r)]
    return out


def per_motore(db: Session, p: Portatore) -> list[dict]:
    """**Le abilità che il personaggio può usare**, nella forma che il motore riceve (engine.py, «Abilità»): solo
    quelle del catalogo che conosce (D59) e che hanno una meccanica. Di ognuna la meccanica effettiva (base più
    varianti); ogni specializzazione è una passiva sempre attiva a sé.
    Le etichette di un incantesimo comprendono sempre le sue sfere, per riferimento (D3: si derivano, non si scrivono
    a mano); quelle di un miracolo il suo dio, allo stesso modo (il dio è della definizione: non si scrive il suo nome
    fra le etichette). `mostra` e `citate` portano i nomi letti adesso dal catalogo, per la plancia e per il registro: il
    motore ragiona solo con gli id. `paradigma` = gli alberi fra cui scegliere il nodo (`alberi`)."""
    conosciute = PA.di(db, p)
    if not conosciute:
        return []
    tab = AB.tabella(db)
    righe = {r.id: r for r in PA._righe(db, p)}
    potenze = PA.potenza_per_motore(db, p, conosciute)
    out: list[dict] = []
    for x in conosciute:
        r = righe[x["id"]]
        base = {"istanza_id": x["id"], "abilita_id": x["abilita_id"], "tipo_abilita": x["tipo"], "fonte": "catalogo",
                "grado": x["grado"], "efficacia": x["efficacia"] or x["grado"], "livello_lancio": x["livello_lancio"],
                # la potenza di un miracolo per chi lo invoca ({a, b, fede, mods}: D16, D27): il motore la legge da
                # qui per gli effetti con base `potenza`. Senza, un effetto così varrebbe 0. `mods` = i modificatori
                # che lo scontro non ricalcola da solo (passo 8); quelli degli status li aggiunge il motore, dal vivo
                **({"potenza": potenze[x["id"]]} if x["id"] in potenze else {})}
        if x["mech"]:
            grezza = dict(x["mech"])
            if x["tipo"] == "incantesimo":
                grezza["etichette"] = list(dict.fromkeys([*(grezza.get("etichette") or []),
                                                          *(TD.rif_voce(s) for s in x["sfere_ids"])]))[:12]
            elif x["tipo"] == "miracolo" and x.get("dio_id") is not None:
                grezza["etichette"] = list(dict.fromkeys([*(grezza.get("etichette") or []),
                                                          TD.rif_voce(x["dio_id"])]))[:12]
            m, errori = MECH.parse(grezza)
            if m is not None and not errori:
                salvata = MECH.dump(m)
                nomi = AB.mech_con_nomi(tab, salvata) or {}
                out.append({**base, "id": chiave(x["id"]), "nome": x["nome"], "mech": salvata,
                            "descrizione": (x["mech_testo"] or x["descrizione"] or "")[:300],
                            "citate": _citate(salvata, tab),
                            "mostra": {"etichette": list(nomi.get("etichette") or []), "costi": list(nomi.get("costi") or [])},
                            "paradigma": alberi(db, p, r)})
        for s in x["specializzazioni"]:
            m, errori = MECH.parse(PA.come_passiva(s["mech"]))
            if m is None or errori:
                continue
            salvata = MECH.dump(m)
            out.append({**base, "id": f"{PREFISSO_SPEC}{s['id']}", "particolarita_id": s["id"],
                        "nome": f"{x['nome']}: specializzazione del ciclo {s['ciclo']}", "mech": salvata,
                        "descrizione": (s["mech_testo"] or "")[:300], "citate": _citate(salvata, tab)})
    return out


# ---------------------------------------------------------------- lo storico d'uso (D2)

def insieme_a(db: Session, r: PgAbilita, scontro_id: int | None, turno: int | None) -> list[dict]:
    """Con che cosa l'abilità è stata usata: le altre istanze dello stesso personaggio usate nello stesso round dello
    stesso scontro, in ordine. [{uso_id, istanza_id, abilita_id}]. Fuori dagli scontri: niente."""
    if scontro_id is None or turno is None:
        return []
    col = PgAbilita.pg_id if r.pg_id is not None else PgAbilita.npc_id
    chi = r.pg_id if r.pg_id is not None else r.npc_id
    righe = db.execute(select(UsoAbilita.id, UsoAbilita.istanza_id, PgAbilita.abilita_id)
                       .join(PgAbilita, PgAbilita.id == UsoAbilita.istanza_id)
                       .where(UsoAbilita.scontro_id == scontro_id, UsoAbilita.turno == turno, col == chi)
                       .order_by(UsoAbilita.id)).all()
    return [{"uso_id": u, "istanza_id": i, "abilita_id": a} for u, i, a in righe]


def registra(db: Session, r: PgAbilita, par: Mapping, *, scontro_id: int | None = None, turno: int | None = None,
             bersagli: Iterable[Mapping] = (), esito: str | None = None, usata_da: int | None = None) -> UsoAbilita:
    """**Registra un uso** dell'istanza con il paradigma `par` (quello ritornato da `paradigma`): la riga dello
    storico, i suoi nodi, e un uso in più sull'istanza. `bersagli` = su chi ([{pg_id}|{npc_id}|{creatura_id}|{nome}]),
    `turno` = il round dello scontro."""
    u = UsoAbilita(istanza_id=r.id, scontro_id=scontro_id, turno=turno, bersagli=[dict(b) for b in bersagli][:40],
                   insieme_a=insieme_a(db, r, scontro_id, turno), esito=(str(esito)[:MAX_ESITO] or None) if esito else None,
                   at=_ora(), grado=max(0, int(par["grado"])), livello_lancio=par.get("livello_lancio"),
                   overcast=bool(par.get("overcast")), overcast_calcolato=bool(par.get("overcast")), usata_da=usata_da)
    db.add(u)
    db.flush()
    for n in par["nodi"]:
        db.add(UsoNodo(uso_id=u.id, istanza_id=n))
    grado_prima = r.grado
    PA.segna_uso(db, r, 1)
    db.flush()
    if r.grado != grado_prima:
        # Oggi l'uso conta e basta: non fa salire né la percentuale né il grado (nessuna regola lo dice: vedi
        # DOMANDE_IN_SOSPESO, «Passo 7c»). Il giorno in cui lo farà, il cambio di grado passa di qui: se l'abilità
        # arriva al grado X nasce la richiesta di specializzazione (D2, passo 7d)
        RA.alla_chiusura(db, r)
    return u


def uso(db: Session, uso_id) -> UsoAbilita | None:
    return db.get(UsoAbilita, uso_id) if isinstance(uso_id, int) and not isinstance(uso_id, bool) else None


def aggiungi_esito(db: Session, u: UsoAbilita, testo: str) -> None:
    """Completa l'esito di un uso rimasto in sospeso (una finestra di reazione che si chiude)."""
    u.esito = ((u.esito + " " if u.esito else "") + str(testo))[:MAX_ESITO]
    db.flush()


def correggi_overcast(db: Session, u: UsoAbilita, overcast: bool) -> UsoAbilita:
    """Il Master toglie (o rimette) l'overcast di un uso dopo il lancio (D30). Ciò che il programma aveva calcolato
    resta in `overcast_calcolato`."""
    u.overcast = bool(overcast)
    db.flush()
    return u


def annulla(db: Session, scontro_id: int, restano: Iterable[int]) -> list[int]:
    """«Annulla» in uno scontro: gli usi di quello scontro che lo stato tornato indietro non conosce si tolgono, e le
    loro istanze contano un uso in meno. Ritorna gli id tolti."""
    tieni = set(restano)
    via = [u for u in db.scalars(select(UsoAbilita).where(UsoAbilita.scontro_id == scontro_id)) if u.id not in tieni]
    for u in via:
        r = db.get(PgAbilita, u.istanza_id)
        if r is not None:
            PA.segna_uso(db, r, -1)
        for n in db.scalars(select(UsoNodo).where(UsoNodo.uso_id == u.id)):
            db.delete(n)
        db.flush()
        db.delete(u)
    db.flush()
    return [u.id for u in via]


def _uso_out(db: Session, u: UsoAbilita, nomi: Mapping[int, str]) -> dict:
    nodi = list(db.scalars(select(UsoNodo.istanza_id).where(UsoNodo.uso_id == u.id).order_by(UsoNodo.istanza_id)))
    return {"id": u.id, "istanza_id": u.istanza_id, "scontro_id": u.scontro_id, "turno": u.turno,
            "bersagli": u.bersagli or [], "insieme_a": u.insieme_a or [], "esito": u.esito or "", "at": u.at,
            "grado": u.grado, "livello_lancio": u.livello_lancio, "overcast": bool(u.overcast),
            "overcast_calcolato": bool(u.overcast_calcolato), "usata_da": u.usata_da,
            "nodi": [{"istanza_id": n, "nome": nomi.get(n, "")} for n in nodi]}


def _nomi_istanze(db: Session, ids: Iterable[int]) -> dict[int, str]:
    ids = set(ids)
    if not ids:
        return {}
    out = {}
    for r in db.scalars(select(PgAbilita).where(PgAbilita.id.in_(ids))):
        out[r.id] = AB.per_id(db, r.abilita_id).voce.nome
    return out


def uso_out(db: Session, u: UsoAbilita) -> dict:
    nodi = list(db.scalars(select(UsoNodo.istanza_id).where(UsoNodo.uso_id == u.id)))
    return _uso_out(db, u, _nomi_istanze(db, [*nodi, u.istanza_id]))


def storico(db: Session, r: PgAbilita, limite: int = 50) -> list[dict]:
    """Gli ultimi usi dell'istanza, dal più recente: il materiale su cui il Master costruisce la specializzazione
    (D2). Di ognuno i nodi del paradigma, con il nome letto adesso dal catalogo."""
    righe = list(db.scalars(select(UsoAbilita).where(UsoAbilita.istanza_id == r.id).order_by(UsoAbilita.id.desc())
                            .limit(max(1, min(200, limite)))))
    ids = list(db.scalars(select(UsoNodo.istanza_id).where(UsoNodo.uso_id.in_([u.id for u in righe])))) if righe else []
    nomi = _nomi_istanze(db, ids)
    return [_uso_out(db, u, nomi) for u in righe]


# ---------------------------------------------------------------- i nodi allegati a un tiro (D10)

def allega(db: Session, tiro: Roll, p: Portatore, voci: Iterable[Mapping[str, Any]]) -> list[RollNodo]:
    """Allega a un tiro i bonus che vengono da abilità del personaggio: `voci` = [{istanza_id, mod, testo}]. Ogni
    voce è un nodo. Vale la regola di D10: più nodi **dello stesso albero** si allegano insieme solo se ciascuno è
    padroneggiato. Nodi di alberi diversi sono abilità diverse allegate allo stesso tiro, come è sempre stato
    possibile."""
    voci = [dict(v) for v in voci]
    if not voci:
        return []
    visti: dict[int, list[PgAbilita]] = {}
    righe = []
    for v in voci:
        r = PA.istanza(db, v.get("istanza_id"))
        if r is None or PA.chiave_di(p) != {k: getattr(r, k) for k in PA.chiave_di(p)}:
            raise UsoNonValido(f"{p.name} non conosce l'abilità allegata al tiro.")
        if any(r.id == x.id for gruppo in visti.values() for x in gruppo):
            raise UsoNonValido("La stessa abilità è allegata due volte al tiro.")
        visti.setdefault(PA.radice_di(db, r).id, []).append(r)
        righe.append((r, v))
    for gruppo in visti.values():
        if len(gruppo) > 1:
            debole = next((r for r in gruppo if not PA.padroneggiato(db, r)), None)
            if debole is not None:
                a = AB.per_id(db, debole.abilita_id)
                raise UsoNonValido(f"«{a.voce.nome}» è al grado {PA.grado_nodo(debole)} e non è padroneggiato (serve il "
                                   f"grado {PA.x_di(a)}): più nodi dello stesso albero si combinano solo se ciascuno è "
                                   "padroneggiato.")
    out = []
    for r, v in righe:
        n = RollNodo(roll_id=tiro.id, istanza_id=r.id, mod=int(v.get("mod") or 0), testo=str(v.get("testo") or "").strip()[:200])
        db.add(n)
        out.append(n)
    db.flush()
    return out


def allegati(db: Session, roll_ids: Iterable[int]) -> dict[int, list[dict]]:
    """I nodi allegati a quei tiri: {roll_id: [{istanza_id, abilita_id, nome, grado, mod, testo}]}. Il nome e il grado
    si leggono adesso dal catalogo e dall'istanza."""
    ids = list(roll_ids)
    if not ids:
        return {}
    out: dict[int, list[dict]] = {}
    for n in db.scalars(select(RollNodo).where(RollNodo.roll_id.in_(ids)).order_by(RollNodo.roll_id, RollNodo.istanza_id)):
        r = db.get(PgAbilita, n.istanza_id)
        a = AB.per_id(db, r.abilita_id)
        out.setdefault(n.roll_id, []).append({"istanza_id": r.id, "abilita_id": r.abilita_id, "nome": a.voce.nome,
                                              "grado": PA.grado_nodo(r), "mod": n.mod, "testo": n.testo})
    return out
