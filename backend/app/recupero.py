"""**Il recupero di chi è indietro** (D541, D541-T; studio del tempo asincrono §2.7, §8).

Un PG indietro recupera giocando il tempo che gli manca, oppure **saltando in avanti a forfait**: vive l'intervallo
riposando, o con le sue routine approvate (R-2). Il salto lo chiede il giocatore e lo approva il Master (una
richiesta di decisione «recupero», D13), che può ritoccare fin dove; il Master lo fa anche da sé. Non costa altro che
il gioco perso.

- **Il salto** (`salta`): dal presente del PG all'ora scelta. I blocchi delle sue routine in quell'intervallo
  (`routine.blocchi_fra`) si vivono con il risolutore dei quanti (`routine.vivi_blocco`); il tempo di un blocco che i
  passi non riempiono resta nel contesto della routine; il tempo fra un blocco e l'altro, e quello dopo uno stop, è
  un riposo (il contesto con il flag `riposo`), che toglie gli status del riposo se dura almeno quanto il riposo
  proposto da quel contesto. Il tempo del tavolo non vive le routine: solo il salto (D541).
- **Il progresso** (D66, D381): gli usi contati nel salto diventano una richiesta «progresso_routine» per il Master,
  con le volte di ogni abilità; il Master scrive quanti punti dà a ciascuna (`pg_abilita.avanza`, D89) e la accetta
  in blocco.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from collections import Counter

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import calendario as CAL
from . import avvisi as AV
from . import caccia as CA
from . import catalogo, decisioni, gruppi, oggetti, presenti, risorse, rules, serialize, tempo
from . import engine as E
from . import gesto as G
from . import inneschi as IN
from . import oggetto_insegna as OI
from . import pg_abilita as PA
from . import portatore_motore as PM
from . import routine as R
from . import routine_esiti as RE
from . import status as STATUS
from . import status_istanze as SI
from . import studio as ST
from . import uso as USO
from .models import Character, PgAbilita, Routine, Ticket, User

TIPO = "recupero"
TIPO_PROGRESSO = "progresso_routine"
PUNTI_MAX = 1000.0


class RecuperoNonValido(ValueError):
    """Il salto non si può fare (422)."""


class ContenutoRecupero(BaseModel):
    """Il salto che il Master approva: il PG e fin dove (un'ora dell'orologio). Ritoccato, vale il nuovo `fino_a`."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    fino_a: int = Field(ge=0)


class FonteProgresso(BaseModel):
    """L'oggetto con cui la routine ha usato l'abilità, fino a che grado la insegna (D699) e quanta parte ne capisce il PG,
    in percentuale (D702); vuoto = l'oggetto non lo dice."""
    model_config = ConfigDict(extra="forbid")
    oggetto_id: int
    nome: str = Field("", max_length=200)  # solo per mostrarlo (D1)
    grado_max: int | None = None
    capito: int | None = None


class RigaProgresso(BaseModel):
    model_config = ConfigDict(extra="forbid")
    istanza_id: int
    abilita_id: int
    nome: str = Field("", max_length=200)  # solo per mostrarla (D1): vale l'id
    usi: int = Field(ge=1)
    fonti: list[FonteProgresso] = Field(default_factory=list, max_length=100)
    punti: float | None = Field(None, ge=0, le=PUNTI_MAX)


class ContenutoProgresso(BaseModel):
    """Il progresso che le routine del salto propongono: per ogni abilità le volte che il PG l'ha usata. I punti di ciò che ha
    studiato li propone il programma (D702); il Master li cambia, scrive gli altri e accetta in blocco."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    da: int
    a: int
    righe: list[RigaProgresso] = Field(min_length=1, max_length=200)


def _durata(s: int) -> str:
    return R.durata_testo(s)


def _controlla(db: Session, pg: Character, fino_a) -> int:
    if isinstance(fino_a, bool) or not isinstance(fino_a, int):
        raise RecuperoNonValido("Fin dove: un'ora dell'orologio, in secondi di gioco.")
    p0 = presenti.presente(db, pg)
    if fino_a <= p0:
        raise RecuperoNonValido(f"{pg.name} è già a quell'ora: si recupera solo in avanti.")
    if pg.id in presenti.fermi(db):
        raise RecuperoNonValido(f"{pg.name} è fermo nel tempo: il Master lo sblocca prima del salto.")
    if (s := CA.in_sospeso(db, pg)) is not None:  # D706: prima si finisce, poi si vive il resto
        raise RecuperoNonValido(f"{pg.name} è in uno scontro («{s.name}»): prima si finisce di giocarlo al tavolo.")
    if risorse.contesto_riposo(db) is None:
        raise RecuperoNonValido("Nel catalogo non c'è un contesto per il riposo: il salto non sa come far riposare.")
    return p0


def chiedi(db: Session, user: User, pg: Character, fino_a, motivazione: str = "") -> dict:
    """**Il giocatore chiede il salto** (D541): una richiesta «recupero» per il Master; una richiesta di prima ancora
    aperta per lo stesso PG si ritira. Il Master salta subito. Ritorna {richiesta_id} oppure {esito} (`salta`)."""
    p0 = _controlla(db, pg, fino_a)
    if user.role == "master":
        return {"richiesta_id": None, "esito": salta(db, user, pg, fino_a)}
    for tk in db.scalars(select(Ticket).where(Ticket.decisione_tipo == TIPO, Ticket.char_id == pg.id,
                                              Ticket.status.in_(decisioni.APERTE))):
        decisioni.ritira(db, tk, "Superata: c'è una richiesta di recupero nuova.")
    testo = (f"{pg.name} è indietro e chiede di saltare in avanti di {_durata(fino_a - p0)}: vive quel tempo "
             "riposando o con le sue routine approvate, e ne ha gli esiti (D541). Il Master può cambiare fin dove."
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else ""))
    tk = decisioni.proponi(db, TIPO, {"pg_id": pg.id, "fino_a": int(fino_a)}, autore_tipo="giocatore",
                           autore_id=user.id, titolo=f"Recupero: {pg.name}", testo=testo[:5000], char_id=pg.id)
    return {"richiesta_id": tk.id, "esito": None}


# ---------------------------------------------------------------- R-2: vivere un blocco di routine (D541)

def blocchi_fra(db: Session, pg: Character, da: int, a: int) -> list[tuple[Routine, int, int]]:
    """**I blocchi che il PG vive in [da, a)** (D541): quelli delle sue routine approvate e pianificate, tagliati
    sull'intervallo, senza quelli superati da un'altra routine (D390). In ordine; due blocchi che si sovrappongono
    ancora (stessa priorità) non si vivono due volte: chi viene dopo parte dalla fine di chi viene prima."""
    out = []
    for r, i in R._pianificate(db, pg.id):
        if R.stato(db, r) != "approvata":
            continue
        dur = int(i.durata_s)
        for ora in CAL.ricorrenze(i.prossima_ora, i.ogni_s, CAL.Finestra(max(0, da - dur), a, IN._adesso(db))):
            ini, fin = max(ora, da), min(ora + dur, a)
            if fin > ini and R._superata_da(db, r, ora, ora + dur) is None:
                out.append((r, ini, fin))
    out.sort(key=lambda x: (x[1], x[0].id))
    fuori, fine = [], da
    for r, ini, fin in out:
        ini = max(ini, fine)
        if fin > ini:
            fuori.append((r, ini, fin))
            fine = fin
    return fuori


def _risorse(db: Session, pg: Character) -> dict[int, dict]:
    return {x["id"]: x for x in risorse.pubbliche(db, serialize.bearer_input(pg))}


def _sotto(valori: dict[int, dict], stop: list[dict]) -> dict | None:
    """La prima condizione di stop che scatta (D381): {risorsa_id, sotto_pct, testo}."""
    for s in stop:
        x = valori.get(s["risorsa_id"])
        if x is not None and x["max"] and float(x["value"]) * 100 < float(x["max"]) * s["sotto_pct"]:
            return {"risorsa_id": s["risorsa_id"], "sotto_pct": s["sotto_pct"],
                    "testo": f"{x['name']} sotto il {s['sotto_pct']}%"}
    return None


def _senza_meccanica(db: Session, pg: Character) -> dict[int, dict]:
    """**Le abilità del PG che non hanno una meccanica** (D693), per id: il motore non le riceve, ma usarle conta. Mai
    una passiva, che non si usa (D112)."""
    out: dict[int, dict] = {}
    for x in PA.di(db, pg):
        if x["tipo"] != "passiva" and not x["mech"]:
            out.setdefault(x["abilita_id"], x)
    return out


def abilita_usabili(db: Session, user: User, pg: Character) -> list[dict]:
    """Le abilità che un passo di una routine può usare, per nome: quelle con una meccanica e quelle senza (D693). [{id,
    nome, descrizione, nemico, preda}]: `nemico` = va su un nemico, e senza una preda non si usa (D541); `preda` = si usa in
    combattimento, contro una preda (D706)."""
    out: dict[int, dict] = {}
    for a in G.abilita_di(db, user, {"tipo": "pg", "id": pg.id}):
        aid = USO.abilita_di_chiave(a["uso"])
        if aid is not None and not a.get("oggetto"):
            out.setdefault(aid, {"id": aid, "nome": a["nome"], "descrizione": a.get("descrizione") or "",
                                 "nemico": (a.get("bersaglio") or {}).get("lato") == "nemico", "preda": True})
    for aid, x in _senza_meccanica(db, pg).items():
        out.setdefault(aid, {"id": aid, "nome": x["nome"], "descrizione": x["descrizione"] or "", "nemico": False,
                             "preda": False})
    return sorted(out.values(), key=lambda x: x["nome"].casefold())


def _usa(db: Session, user: User, pg: Character, abilita_id: int) -> tuple[int | None, str | None]:
    """Un passo usa la sua abilità con il gesto unico (D224), su di sé: (l'istanza personale che conta l'uso, None)
    oppure (None, il perché non l'ha usata). Un'abilità che si usa su un nemico, senza una preda, non si usa.
    Una senza meccanica non passa dal motore: l'uso si registra e basta, senza costi né effetti (D693)."""
    nome = catalogo.nome(db, abilita_id) or "l'abilità"
    chi = {"tipo": "pg", "id": pg.id}
    try:
        chiave = next((a["id"] for a in G.abilita_di(db, user, chi) if USO.abilita_di_chiave(a["uso"]) == abilita_id),
                      None)
        if chiave is None:
            x = _senza_meccanica(db, pg).get(abilita_id)
            if x is None:
                return None, f"{pg.name} non ha «{nome}»"
            r = PA.istanza(db, x["id"])
            return USO.registra(db, r, USO.paradigma(db, pg, r), usata_da=user.id).istanza_id, None
        g = G.prepara(db, user, chi, chiave, [])
        if G._lato_abilita(g.ab) == "nemico":
            return None, f"«{nome}» si usa su un nemico: senza una preda non si usa"
        G.applica(db, user, g)
    except (G.GestoNonValido, USO.UsoNonValido) as ex:
        return None, f"«{nome}» non usata: {ex}"
    ist = PA.personale_di(db, PA.nodo_di(db, g.istanza), crea=True) if g.istanza is not None else None
    return (ist.id if ist is not None else None), None


HP = E.CAMPI_SISTEMA["HP"]
TRATTIENE = CA.TRATTIENE


def _vita(valori: dict[int, dict]) -> float | None:
    x = next((x for x in valori.values() if x["code"] == HP), None)
    return float(x["value"]) if x is not None else None


def _caduta(db: Session, pg: Character, r: Routine, *, scatti: list[dict] | None = None, oggetto_id: int | None = None,
            abilita_id: int | None = None) -> dict:
    """**Il PG è arrivato a terra** (D703): {status_id, oggetto_id, testo, per_il_master}. La causa è lo status che gli ha
    tolto più vita in questo passo; uno nascosto (D53) lo legge solo il Master."""
    x = min((t for t in scatti or [] if t["hp"] < 0), key=lambda t: t["hp"], default=None)
    dove = f" mentre studiava «{catalogo.nome(db, oggetto_id)}»" if oggetto_id is not None else ""
    if x is None and abilita_id is not None:
        dove = f" usando «{catalogo.nome(db, abilita_id)}»" + dove
    base = f"{pg.name} resta a terra{dove}"
    pieno = base + (f": «{x['nome']}» ({x['scatti']} turni)" if x is not None else "")
    visto = x is not None and not x["nascosto"]
    return {"status_id": x["status_id"] if visto else None, "oggetto_id": oggetto_id, "testo": pieno if visto else base,
            "per_il_master": f"«{r.nome}»: {pieno}"}


def _passa(db: Session, pg: Character, r: Routine, secondi: int, stop: list[dict], *,
           oggetto_id: int | None = None) -> tuple[int, dict | None, dict | None]:
    """Il PG vive `secondi` della routine: (quanti ne ha vissuti, lo stop che l'ha fermato, la caduta). A ogni turno in cui
    uno status gli toglie o gli dà vita si guardano la vita e le condizioni di stop (D703): chi arriva a zero, o sotto una
    soglia, si ferma lì. Uno status che trattiene chi lo porta (`trattiene`) spegne le condizioni di stop, non la caduta."""
    prima = _risorse(db, pg)
    vivo = (_vita(prima) or 0) > 0
    legati = {d["id"] for d in STATUS.definizioni(db) if TRATTIENE in d["flags"]}

    def fermati(valori: dict, addosso: list[dict]) -> bool:
        if vivo and float(valori.get(HP) or 0) <= 0:
            return True
        ora = {k: {**x, "value": valori.get(x["code"], x["value"])} for k, x in prima.items()}
        return not any(st.get("status_id") in legati for st in addosso) and _sotto(ora, stop) is not None
    esito = next(iter(tempo.avanza_tempo(db, [pg], secondi, r.contesto_id, fermati=fermati)), None)
    vissuti = esito["secondi"] if esito is not None else secondi
    dopo = _risorse(db, pg)
    if vivo and (_vita(dopo) or 0) <= 0:
        return vissuti, None, _caduta(db, pg, r, scatti=(esito or {}).get("durata_status", {}).get("scatti"),
                                      oggetto_id=oggetto_id)
    return vissuti, None if SI.con_flag_addosso(db, pg, TRATTIENE) else _sotto(dopo, stop), None


def vivi_blocco(db: Session, user: User, pg: Character, r: Routine, secondi: int) -> dict:
    """**Il risolutore dei quanti** (R-2, R-4; D381, D541, D706): il PG ripete i passi della routine finché
    il blocco ha tempo per il passo dopo. Un passo usa la sua abilità con il gesto unico (costi, ricariche, uso
    contato nello storico al presente del PG, D540) e poi fa passare la sua durata nel contesto della routine
    (`tempo.avanza_tempo`: rigenerazione, status, ricariche). Un passo con una preda la cerca e ci combatte (`caccia.vivi_passo`).
    Le condizioni di stop si guardano dopo ogni passo e a ogni danno a turno (`_passa`, D703): se una scatta la routine si
    ferma lì. Chi arriva a zero punti vita cade, e il blocco finisce in quell'istante (`caduta`). Mentre un passo studia un
    oggetto vale ciò che l'oggetto concede a chi lo studia (`oggetti.mentre_studia`). Se un passo studia un
    oggetto che il PG ha già finito (D699), la routine non comincia: il progresso arriva dopo il salto, quindi dentro un
    blocco un oggetto non finisce.
    Uno scontro che passa al tavolo (`scontro`) ferma la routine in quell'istante, come una caduta.
    Ritorna {routine_id, nome, giri, vissuto (i secondi vissuti dai passi), usi {istanza_id: volte}, fermata (il
    perché, o None), caduta (`_caduta`, o None), avvisi, fonti {istanza_id: {oggetto_id: secondi di studio}}, stop (ciò che l'ha fermata, o
    None), risorse [{risorsa_id, spesa, prima, dopo}] (solo quelle spese o cambiate, D695), prede (`caccia.Caccia.prede`), bottino
    {oggetto_id: quantità}, scontro (o None)}. Il tempo che resta del blocco lo fa vivere chi chiama."""
    passi = sorted(r.passi, key=lambda p: p.ordine)
    utili = [p for p in passi if p.specie_id is not None or p.durata_s]
    avvisi: list[str] = []
    prede: dict[tuple, list] = {}
    bottino: Counter = Counter()
    scontro = None
    usi: Counter = Counter()
    fonti: dict[int, Counter] = {}
    restano, giri = int(secondi), 0
    fermata = next(filter(None, (OI.finito(db, pg, p.oggetto_id, p.abilita_id) for p in utili)), None)
    prima = valori = _risorse(db, pg)
    spese: Counter = Counter()
    caduta = None
    while utili and fermata is None:
        prima_del_giro = restano
        for p in utili:
            if p.specie_id is not None:
                x = CA.vivi_passo(db, user, pg, p, restano, sotto=lambda v: _sotto(v, list(r.stop or [])),
                                  passa=lambda s: _passa(db, pg, r, s, list(r.stop or []), oggetto_id=p.oggetto_id))
                if x is None:
                    break
                restano -= x.vissuti
                usi.update(x.usi)
                spese.update(x.spese)
                bottino.update(x.bottino)
                for k, (n, e) in x.prede.items():
                    t = prede.setdefault(k, [0, 0.0])
                    t[0], t[1] = t[0] + n, t[1] + e
                avvisi += [a for a in x.avvisi if a not in avvisi]
                fermata, caduta, scontro = x.fermata, x.caduta, x.scontro
                valori = _risorse(db, pg)
                if fermata is not None or caduta is not None or scontro is not None:
                    break
                continue
            if int(p.durata_s) > restano:
                break
            ist = None
            with oggetti.mentre_studia(db, pg, p.oggetto_id):
                if p.abilita_id is not None:
                    vivo = (_vita(valori) or 0) > 0
                    ist, perche = _usa(db, user, pg, p.abilita_id)
                    if ist is not None:
                        usi[ist] += 1
                        dopo = _risorse(db, pg)
                        for k, x in dopo.items():
                            if k in valori:
                                spese[k] += max(0.0, float(valori[k]["value"]) - float(x["value"]))
                        if vivo and (_vita(dopo) or 0) <= 0:  # l'abilità stessa l'ha messo a terra (un backlash)
                            caduta = _caduta(db, pg, r, oggetto_id=p.oggetto_id, abilita_id=p.abilita_id)
                    elif perche and perche not in avvisi:
                        avvisi.append(perche)
                if caduta is None:
                    vissuti, fermata, caduta = _passa(db, pg, r, int(p.durata_s), list(r.stop or []),
                                                      oggetto_id=p.oggetto_id)
                    restano -= vissuti
                    if ist is not None and p.oggetto_id is not None:
                        fonti.setdefault(ist, Counter())[p.oggetto_id] += vissuti
            valori = _risorse(db, pg)
            if fermata is not None or caduta is not None:
                break
        else:  # un giro intero: si ricomincia
            giri += 1
            if restano < prima_del_giro:
                continue
        break  # il passo dopo non entra nel blocco, o la routine si è fermata
    if fermata is not None:
        avvisi.append(f"«{r.nome}» si è fermata: {fermata['testo']}")
    if caduta is not None:
        avvisi.append(caduta["testo"])
    return {"routine_id": r.id, "nome": r.nome, "giri": giri, "vissuto": int(secondi) - restano, "usi": dict(usi),
            "fermata": fermata["testo"] if fermata else None, "avvisi": avvisi, "stop": fermata, "caduta": caduta, "fonti": fonti,
            "prede": prede, "bottino": dict(bottino), "scontro": scontro,
            "risorse": [{"risorsa_id": k, "spesa": spese[k], "prima": float(prima[k]["value"]),
                         "dopo": float(x["value"])} for k, x in valori.items()
                        if k in prima and (spese[k] or float(x["value"]) != float(prima[k]["value"]))]}


# ---------------------------------------------------------------- il salto

def mete(db: Session, pg: Character) -> dict:
    """Ciò che il giocatore vede per scegliere fin dove saltare: il presente del PG e le mete proposte, l'ora del mondo
    e il presente più avanti fra gli altri del suo gruppo, se sono più avanti di lui. Senza i presenti degli altri PG
    uno per uno: quelli sono del Master (D470). {presente {ora, calendario}, mete [{nome, ora, calendario}],
    in_attesa (la richiesta di recupero aperta, se c'è)}."""
    p0 = presenti.presente(db, pg)
    mete = []
    ora = tempo.ora_di_gioco(db)
    if ora > p0:
        mete.append(("L'ora del mondo", ora))
    g = gruppi.gruppo_di(db, pg)
    if g is not None:
        altri = [x["ora"] for x in presenti.presenti(db) if x["pg"].id != pg.id and gruppi.gruppo_di(db, x["pg"]) is not None
                 and gruppi.gruppo_di(db, x["pg"]).voce_id == g.voce_id]
        if altri and max(altri) > p0 and max(altri) != ora:  # se coincide con l'ora del mondo, basta quella
            mete.append((f"Il gruppo ({g.voce.nome})", max(altri)))
    aperta = db.scalar(select(Ticket.id).where(Ticket.decisione_tipo == TIPO, Ticket.char_id == pg.id,
                                               Ticket.status.in_(decisioni.APERTE)))
    cal = lambda t: tempo.calendario(db, t)["testo"]  # noqa: E731
    return {"presente": {"ora": p0, "calendario": cal(p0)},
            "mete": [{"nome": n, "ora": t, "calendario": cal(t)} for n, t in mete], "in_attesa": aperta}


def _riposa(db: Session, pg: Character, secondi: int, rip: dict) -> list[str]:
    if secondi <= 0:
        return []
    tempo.avanza_tempo(db, [pg], secondi, rip["id"])
    if secondi < rip["secondi"]:
        return []
    return [x["nome"] for x in SI.dopo_riposo(db, pg) if not x.get("nascosto")]  # D53: i nascosti non si dicono


def rientra(db: Session, pg: Character) -> None:
    """**D569**: il PG rientra nella conta della frontiera. Se era fuori ed è indietro riparte da lì: vive riposando il
    tempo che gli manca, solo sulla sua scheda (niente routine e niente progresso, a differenza di `salta`:
    agirebbero in una storia già fissata), così la frontiera non torna indietro. Se nessun altro conta non c'è una
    frontiera da raggiungere, e il PG resta al suo presente."""
    f = None if presenti.riga(db, pg).in_conta else presenti.frontiera(db)  # lui è fuori: è quella degli altri
    if f is not None and presenti.presente(db, pg) < f:
        p0 = _controlla(db, pg, f)
        _riposa(db, pg, f - p0, risorse.contesto_riposo(db))
        PM.annota(pg, f"Rientra nella conta del tempo: {_durata(f - p0)} vissuti riposando.")
    presenti.imposta_conta(db, pg, True)


def salta(db: Session, user: User, pg: Character, fino_a: int) -> dict:
    """**Il salto a forfait** (D541): il PG vive dal suo presente a `fino_a` con le sue routine e riposando. `user` è
    chi lo fa accadere (il Master che approva): agisce per il PG nei passi delle routine.
    **Chi cade durante una routine resta a terra a quell'ora** (D703): il salto si ferma lì, e il Master riceve un avviso.
    Allo stesso modo si ferma quando **uno scontro passa al tavolo** (D706).
    Ritorna {pg_id, da, a, caduta (testo, o None), scontro ({id, nome, attivo}, o None), routine: [esiti di `routine.vivi_blocco` con inizio e fine], riposo_s, tolti (gli status
    tolti dal riposo), avvisi, richiesta_progresso_id}."""
    p0 = _controlla(db, pg, fino_a)
    rip = risorse.contesto_riposo(db)
    ora, riposo, tolti, esiti, avvisi = p0, 0, [], [], []
    usi: Counter = Counter()
    fonti: dict[int, Counter] = {}
    scritti = []
    caduta = scontro = None
    for r, ini, fin in blocchi_fra(db, pg, p0, fino_a):
        ini = max(ini, ora)  # l'ultimo scontro di un blocco può finire qualche turno dopo
        if ini >= fin:
            continue
        if ini > ora:
            tolti += _riposa(db, pg, ini - ora, rip)
            riposo += ini - ora
        e = vivi_blocco(db, user, pg, r, fin - ini)
        resto = fin - ini - e["vissuto"]
        scontro = e["scontro"]
        if e["caduta"] is not None or scontro is not None:
            pass
        elif resto > 0 and e["fermata"] is not None:  # fermata dallo stop: riposa
            tolti += _riposa(db, pg, resto, rip)
            riposo += resto
        elif resto > 0:  # i passi non riempiono il blocco: il resto è ancora la routine
            _, _, e["caduta"] = _passa(db, pg, r, resto, [])
            if e["caduta"] is not None:
                e["avvisi"].append(e["caduta"]["testo"])
        fin_vera = min(fin, presenti.presente(db, pg))  # fermato dallo scarto (D471) o a terra: solo il tempo vissuto davvero
        caduta = e["caduta"]
        if caduta is not None or scontro is not None:  # anche appena cominciato: l'esito c'è lo stesso
            fin = fin_vera = max(fin_vera, ini + 1)
        if fin_vera > ini:
            scritti.append(RE.registra(db, pg, r, ini, fin_vera, e))
        usi.update(e["usi"])
        for k, v in e["fonti"].items():
            fonti.setdefault(k, Counter()).update(v)
        avvisi += [a for a in e["avvisi"] if a not in avvisi]
        esiti.append({**{k: v for k, v in e.items() if k not in ("stop", "risorse", "fonti", "caduta", "prede", "bottino", "scontro")}, "inizio": ini, "fine": fin,
                      "usi": [{"istanza_id": k, "volte": v} for k, v in e["usi"].items()]})
        ora = max(fin, presenti.presente(db, pg))
        if caduta is not None or scontro is not None:
            break
    if caduta is None and scontro is None and fino_a > ora:
        tolti += _riposa(db, pg, fino_a - ora, rip)
        riposo += fino_a - ora
    arrivato = presenti.presente(db, pg)
    if caduta is not None:
        AV.avvisa_master(db, f"{pg.name} è a terra", f"{caduta['per_il_master']}. È successo {tempo.calendario(db, arrivato)['testo']}, "
                         "e il salto si è fermato lì: i giorni dopo non li ha vissuti.\n\nDecidi tu: se è una morte, segnala sulla sua "
                         "scheda; se qualcuno lo trova in tempo, rimettigli dei punti vita. Poi chiudi questo avviso.", char_id=pg.id)
    elif scontro is not None:
        AV.avvisa_master(db, f"{pg.name} ha uno scontro da giocare", f"«{scontro.name}»: durante una routine lo scontro è passato al "
                         f"tavolo, {tempo.calendario(db, arrivato)['testo']}. "
                         + ("È aperto adesso nella pagina «Scontro»." if scontro.active else
                            "Al tavolo ce n'è già uno: quando finisce, questo si apre dalla pagina «Scontro».")
                         + f"\n\nFinché non si chiude, {pg.name} non vive i giorni dopo.", char_id=pg.id)
    elif arrivato < fino_a:  # lo scarto massimo lo ha fermato a metà (D471)
        avvisi.append(f"{pg.name} si è fermato nel tempo a metà del salto: lo scarto dalla frontiera è troppo grande.")
    PM.annota(pg, f"Recupero a forfait: {_durata(arrivato - p0)} vissuti"
                  + (f", {len(esiti)} blocchi di routine" if esiti else "") + "."
                  + (f" {caduta['testo']}." if caduta is not None else "") + _caccia_in_breve(db, scritti))
    tk = _proponi_progresso(db, user, pg, p0, arrivato, usi, fonti) if usi else None
    for x in scritti:
        if x.usi:
            x.richiesta_id = tk.id if tk is not None else None
    db.flush()
    return {"pg_id": pg.id, "da": p0, "a": arrivato, "caduta": caduta["testo"] if caduta is not None else None,
            "scontro": {"id": scontro.id, "nome": scontro.name, "attivo": bool(scontro.active)} if scontro is not None else None, "routine": esiti, "riposo_s": riposo,
            "tolti": list(dict.fromkeys(tolti)), "avvisi": avvisi,
            "richiesta_progresso_id": tk.id if tk is not None else None}


def _caccia_in_breve(db: Session, esiti: list) -> str:
    """« A caccia: 12 prede vinte, +3,5% EXP.», per il registro della plancia; vuoto se non ne ha vinte."""
    prede = [x for e in esiti for x in e.prede if x.finale == CA.VINTA]
    n, exp = sum(x.quante for x in prede), sum(x.exp_pct for x in prede)
    return f" A caccia: {n} pred{'a vinta' if n == 1 else 'e vinte'}, +{rules.fmt_it(exp)}% EXP." if n else ""


def _proponi_progresso(db: Session, user: User, pg: Character, da: int, a: int, usi: Counter,
                       fonti: dict[int, Counter]) -> Ticket:
    righe = []
    for iid, volte in sorted(usi.items()):
        r = db.get(PgAbilita, iid)
        if r is None:
            continue
        studiati, proposti = [], []
        for o, secondi in sorted(fonti.get(iid, {}).items()):
            x, c = OI.riga(db, o, r.abilita_id), ST.capito(db, pg, o, r.abilita_id)
            studiati.append({"oggetto_id": o, "nome": catalogo.nome(db, o) or "",
                             "grado_max": x.grado_max if x is not None else None,
                             "capito": round(c * 100) if c is not None else None})
            proposti.append(ST.punti(db, pg, o, r.abilita_id, secondi) or 0.0)
        righe.append({"istanza_id": iid, "abilita_id": r.abilita_id, "nome": catalogo.nome(db, r.abilita_id) or "",
                      "usi": int(volte), "punti": min(PUNTI_MAX, round(sum(proposti), 2)) or None, "fonti": studiati})
    elenco = "; ".join(f"«{x['nome'] or 'abilità'}» {x['usi']} volte" for x in righe)
    testo = (f"Nel recupero di {pg.name} ({_durata(a - da)}) le routine hanno usato: {elenco}. "
             + ("I punti scritti sono una proposta, da quanto ha capito di ciò che ha studiato (D702): accettali così, o con "
                "«Accetta con modifiche» cambiali e scrivi quelli che mancano." if any(x["punti"] for x in righe) else
                "Scrivi i punti di progresso di ciascuna (accetta con modifiche) e accetta tutto insieme (D66, D381)."))
    return decisioni.proponi(db, TIPO_PROGRESSO, {"pg_id": pg.id, "da": da, "a": a, "righe": righe},
                             autore_tipo="sistema", autore_id=user.id, titolo=f"Progresso dalle routine: {pg.name}",
                             testo=testo[:5000], char_id=pg.id, destinatario_id=pg.owner_id)


def _decisore(db: Session, tk: Ticket) -> User:
    u = db.get(User, tk.deciso_da) if tk.deciso_da is not None else None
    if u is None:
        raise decisioni.DecisioneNonValida("Manca chi decide.")
    return u


def _esegui(db: Session, tk: Ticket, c: ContenutoRecupero) -> dict:
    pg = db.get(Character, c.pg_id)
    if pg is None or pg.id != tk.char_id:
        raise decisioni.DecisioneNonValida("Il personaggio della richiesta non c'è più.")
    try:
        return salta(db, _decisore(db, tk), pg, c.fino_a)
    except RecuperoNonValido as e:
        raise decisioni.DecisioneNonValida(str(e)) from None


def _esegui_progresso(db: Session, tk: Ticket, c: ContenutoProgresso) -> dict:
    date = [x for x in c.righe if x.punti]
    if not date:
        raise decisioni.DecisioneNonValida("Scrivi i punti di almeno un'abilità, o rifiuta la richiesta.")
    out = []
    for x in date:
        r = db.get(PgAbilita, x.istanza_id)
        if r is None or r.pg_id != c.pg_id or r.abilita_id != x.abilita_id:
            raise decisioni.DecisioneNonValida("Un'abilità della richiesta non è più del personaggio.")
        try:
            out.append(PA.avanza(db, r, x.punti))
        except PA.IstanzaNonValida as e:
            raise decisioni.DecisioneNonValida(str(e)) from None
    return {"avanzamenti": out}


decisioni.registra(TIPO, ContenutoRecupero, _esegui)
decisioni.registra(TIPO_PROGRESSO, ContenutoProgresso, _esegui_progresso)
