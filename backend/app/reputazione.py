"""**La reputazione** (D333–D336, revisione 0071; scelte tecniche 4220–4239). Il solo modulo che la scrive.

- **Di un PG verso un'entità, per id** (D333): un'organizzazione di qualunque tipo (un regno, un'associazione, un
  party), un PNG, un dio (`reputazione`: una riga per coppia, `valore` intero). Il «tipo» non si scrive: viene dal
  bersaglio.
- **Scala e fasce per tipo di bersaglio** (D334): una voce `scala_reputazione` per i PNG, per i dei e per le
  organizzazioni (per tutte, o per quelle di un tipo: i regni hanno la loro), con la `portata` (il valore sta fra
  −portata e +portata) e le fasce con il nome (`fascia_reputazione`: ognuna dal suo valore in su). L'etichetta emerge
  dal valore (`fascia`); il Master cambia le fasce, non la riga.
- **Da dove cambia** (D335): la rettifica del Master (con il motivo), la ricompensa di una missione (un finale o un
  obiettivo, verso il committente o un'altra entità: app/missioni.py chiama `cambia` alla chiusura) e gli inneschi
  (l'azione «reputazione» degli inneschi unici di app/inneschi.py, D358: avvisi che il Master registra). Ogni cambio resta nella storia
  (`reputazione_evento`). Non per effetto di un'abilità.
- **Il giocatore vede fascia e numero** (D336).

Per le risposte di sempre (`serialize`): `per_scheda` dà le righe nella forma di `reputation` ({scope, target, value,
range, label}, con in più id e bersaglio) e `gilda_di` la gilda nella forma {nome, ruolo}.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, inneschi, memo
from . import organizzazioni as OR
from .accesso import per_id
from .models import (_BERSAGLI_REPUTAZIONE, Character, Dio, FasciaReputazione, Innesco, Npc, Rango, Regno, Reputazione,
                     ReputazioneEvento, ScalaReputazione, Voce)

TIPO_SCALA = "scala_reputazione"
BERSAGLI = _BERSAGLI_REPUTAZIONE
# come le rotte indicano il bersaglio: {tipo: (bersaglio della scala, colonna di `reputazione`, modello)}
TIPI = {"npc": ("png", "npc_id", Npc), "dio": ("dio", "dio_id", Dio), "organizzazione": ("organizzazione", "regno_id",
                                                                                         Regno)}
MOTIVO_MAX = 500
VALORE_MAX = 1_000_000


class ReputazioneNonValida(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- bersagli

def bersaglio(db: Session, tipo: str, bid) -> tuple[str, int, object]:
    """(colonna, id, entità) del bersaglio indicato come {tipo: npc | dio | organizzazione, id}; «regno» e «gruppo»
    valgono «organizzazione» (le parole delle rotte di sempre, scelta 4204)."""
    tipo = "organizzazione" if tipo in ("regno", "gruppo") else tipo
    if tipo not in TIPI:
        raise ReputazioneNonValida("Il bersaglio è un PNG (npc), un dio o un'organizzazione.")
    _b, col, modello = TIPI[tipo]
    x = per_id(db, modello, bid)
    if x is None:
        raise ReputazioneNonValida(f"Bersaglio non trovato: {tipo} {bid}.")
    return col, (x.voce_id if isinstance(x, (Dio, Regno)) else x.id), x


def _di_riga(db: Session, r: Reputazione | ReputazioneEvento) -> tuple[str, int | None, object | None]:
    for tipo, (_b, col, modello) in TIPI.items():
        bid = getattr(r, col)
        if bid is not None:
            return tipo, bid, db.get(modello, bid)
    return "", None, None


def nome_bersaglio(db: Session, x) -> str:
    if isinstance(x, Npc):
        return x.name
    if isinstance(x, (Dio, Regno)):
        return catalogo.nome(db, x.voce_id) or ""
    return ""


# ---------------------------------------------------------------- scale e fasce

def scala_di(db: Session, x) -> ScalaReputazione | None:
    """La scala che vale per il bersaglio (D334): quella del suo tipo; per un'organizzazione quella del suo tipo di
    organizzazione, se c'è, altrimenti quella di tutte le organizzazioni. Letta una volta per sessione finché nessuno
    scrive il catalogo (app/memo.py, scelta 4452)."""
    if isinstance(x, Regno):
        tipo_id = x.tipo_id

        def calcola():
            s = db.scalar(select(ScalaReputazione).where(ScalaReputazione.bersaglio == "organizzazione",
                                                         ScalaReputazione.tipo_organizzazione_id == tipo_id))
            if s is not None:
                return s
            return db.scalar(select(ScalaReputazione).where(ScalaReputazione.bersaglio == "organizzazione",
                                                            ScalaReputazione.tipo_organizzazione_id.is_(None)))
        return memo.di_catalogo(db, ("reputazione.scala", "organizzazione", tipo_id), calcola, copia=False)
    b = "png" if isinstance(x, Npc) else "dio"
    return memo.di_catalogo(db, ("reputazione.scala", b), lambda: db.scalar(
        select(ScalaReputazione).where(ScalaReputazione.bersaglio == b)), copia=False)


def fasce(db: Session, s: ScalaReputazione | None) -> list[FasciaReputazione]:
    """Le fasce della scala, dal basso: lette una volta per sessione finché nessuno scrive il catalogo (app/memo.py,
    scelta 4452)."""
    if s is None:
        return []
    sid = s.voce_id
    return list(memo.di_catalogo(db, ("reputazione.fasce", sid), lambda: list(db.scalars(
        select(FasciaReputazione).where(FasciaReputazione.scala_id == sid).order_by(FasciaReputazione.da))),
        copia=False))


def fascia(db: Session, s: ScalaReputazione | None, valore: int) -> str:
    """Il nome della fascia del valore: l'ultima il cui inizio è sotto il valore (la prima se sta sotto a tutte)."""
    fs = fasce(db, s)
    if not fs:
        return ""
    return next((f.nome for f in reversed(fs) if valore >= f.da), fs[0].nome)


def scala_api(db: Session, s: ScalaReputazione) -> dict:
    return {"id": s.voce_id, "nome": catalogo.nome(db, s.voce_id), "bersaglio": s.bersaglio,
            "tipo_organizzazione": OR.tipo_breve(db, s.tipo_organizzazione_id) if s.tipo_organizzazione_id else None,
            "portata": s.portata, "fasce": [{"nome": f.nome, "da": f.da} for f in fasce(db, s)]}


def scale(db: Session) -> list[ScalaReputazione]:
    return list(db.scalars(select(ScalaReputazione).join(Voce, Voce.id == ScalaReputazione.voce_id)
                           .order_by(Voce.nome_norm)))


def _fasce_valide(righe: list[dict], portata: int) -> list[tuple[str, int]]:
    out, nomi, da = [], set(), set()
    for x in righe or []:
        nome = " ".join(str(x.get("nome") or "").split())[:40]
        v = x.get("da")
        if not nome or isinstance(v, bool) or not isinstance(v, int):
            raise ReputazioneNonValida("Una fascia ha un nome e il valore da cui comincia (un intero).")
        if abs(v) > portata:
            raise ReputazioneNonValida(f"La fascia «{nome}» comincia fuori dalla scala (±{portata}).")
        if nome.casefold() in nomi or v in da:
            raise ReputazioneNonValida("Due fasce con lo stesso nome o lo stesso inizio.")
        nomi.add(nome.casefold())
        da.add(v)
        out.append((nome, v))
    if not out:
        raise ReputazioneNonValida("Una scala ha almeno una fascia.")
    return sorted(out, key=lambda t: t[1])


def crea_scala(db: Session, nome: str, bersaglio_: str, portata: int, righe: list[dict], *,
               tipo_organizzazione_id: int | None = None) -> ScalaReputazione:
    if bersaglio_ not in BERSAGLI:
        raise ReputazioneNonValida(f"Il bersaglio di una scala è uno fra {', '.join(BERSAGLI)}.")
    if tipo_organizzazione_id is not None:
        if bersaglio_ != "organizzazione":
            raise ReputazioneNonValida("Solo una scala delle organizzazioni vale per un tipo di organizzazione.")
        OR._tipo(db, tipo_organizzazione_id)
    q = select(ScalaReputazione.voce_id).where(ScalaReputazione.bersaglio == bersaglio_)
    q = q.where(ScalaReputazione.tipo_organizzazione_id.is_(None) if tipo_organizzazione_id is None
                else ScalaReputazione.tipo_organizzazione_id == tipo_organizzazione_id)
    if db.scalar(q) is not None:
        raise ReputazioneNonValida("C'è già una scala per questo bersaglio.")
    if isinstance(portata, bool) or not isinstance(portata, int) or portata < 1:
        raise ReputazioneNonValida("La portata è un intero da 1 in su.")
    fs = _fasce_valide(righe, portata)
    try:
        v = catalogo.crea(db, TIPO_SCALA, nome, stato="definita")
    except catalogo.VoceNonValida as e:
        raise ReputazioneNonValida(str(e)) from None
    s = ScalaReputazione(voce_id=v.id, bersaglio=bersaglio_, tipo_organizzazione_id=tipo_organizzazione_id,
                         portata=portata)
    db.add(s)
    db.flush()
    for n, d in fs:
        db.add(FasciaReputazione(scala_id=s.voce_id, nome=n, da=d))
    db.flush()
    return s


def modifica_scala(db: Session, sid: int, *, portata: int | None = None, righe: list[dict] | None = None
                   ) -> ScalaReputazione:
    """Il Master cambia la portata o le fasce (D334): le righe di reputazione non cambiano, cambia la loro etichetta."""
    s = per_id(db, ScalaReputazione, sid)
    if s is None:
        raise ReputazioneNonValida("Scala non trovata.")
    if portata is not None:
        if isinstance(portata, bool) or not isinstance(portata, int) or portata < 1:
            raise ReputazioneNonValida("La portata è un intero da 1 in su.")
        s.portata = portata
    if righe is not None or portata is not None:
        fs = _fasce_valide(righe if righe is not None else [{"nome": f.nome, "da": f.da} for f in fasce(db, s)],
                           s.portata)
        for f in fasce(db, s):
            db.delete(f)
        db.flush()
        for n, d in fs:
            db.add(FasciaReputazione(scala_id=s.voce_id, nome=n, da=d))
    db.flush()
    return s


# ---------------------------------------------------------------- le righe

def righe(db: Session, pg: Character) -> list[Reputazione]:
    return list(db.scalars(select(Reputazione).where(Reputazione.pg_id == pg.id).order_by(Reputazione.id)))


def riga_api(db: Session, r: Reputazione) -> dict:
    """Una reputazione per le risposte: il bersaglio, il valore, la scala e la fascia (D336), con i nomi di sempre
    (`scope`, `target`, `value`, `range`, `label`) che la scheda legge."""
    tipo, bid, x = _di_riga(db, r)
    s = scala_di(db, x) if x is not None else None
    nome = nome_bersaglio(db, x)
    scope = ("PNG" if tipo == "npc" else "Dio" if tipo == "dio"
             else catalogo.nome(db, x.tipo_id) if x is not None else "")
    label = fascia(db, s, r.valore)
    portata = s.portata if s is not None else 0
    # scelta 4260: la fascia successiva (la prima che comincia sopra il valore) per il dettaglio della scheda
    # (sotto la prima fascia l'etichetta è già la prima: la successiva è quella dopo)
    dopo = next((f for f in fasce(db, s) if f.da > r.valore and f.nome != label), None)
    return {"id": str(r.id), "bersaglio": {"tipo": tipo, "id": bid, "nome": nome}, "valore": r.valore,
            "portata": portata, "fascia": label,
            "prossima_fascia": {"nome": dopo.nome, "da": dopo.da} if dopo is not None else None,
            "scope": scope, "target": nome, "value": r.valore, "range": portata, "label": label}


def per_scheda(db: Session, pg: Character) -> list[dict]:
    return [riga_api(db, r) for r in righe(db, pg)]


def _riga(db: Session, pg: Character, col: str, bid: int) -> Reputazione | None:
    return db.scalar(select(Reputazione).where(Reputazione.pg_id == pg.id, getattr(Reputazione, col) == bid))


def cambia(db: Session, pg: Character, tipo: str, bid, *, delta: int | None = None, valore: int | None = None,
           motivo: str = "", origine: str = "master", partecipazione_id: int | None = None) -> dict:
    """**La reputazione del PG verso il bersaglio cambia** (D335): di `delta`, o diventa `valore`; resta dentro la
    scala (±portata). Ogni cambio resta nella storia con il motivo e l'origine (master, missione, innesco). Ritorna
    la riga per le risposte."""
    if (delta is None) == (valore is None):
        raise ReputazioneNonValida("Indica di quanto cambia (`delta`) oppure il valore nuovo (`valore`), uno solo.")
    for n in (delta, valore):
        if n is not None and (isinstance(n, bool) or not isinstance(n, int) or abs(n) > VALORE_MAX):
            raise ReputazioneNonValida("La reputazione è un numero intero.")
    col, bid, x = bersaglio(db, tipo, bid)
    s = scala_di(db, x)
    r = _riga(db, pg, col, bid)
    prima = r.valore if r is not None else 0
    nuovo = prima + delta if delta is not None else valore
    if s is not None:
        nuovo = max(-s.portata, min(s.portata, nuovo))
    if r is None:
        r = Reputazione(pg_id=pg.id, valore=0, **{col: bid})
        db.add(r)
    r.valore = nuovo
    from . import tempo  # import locale: il tempo conosce molti moduli
    db.add(ReputazioneEvento(pg_id=pg.id, **{col: bid}, bersaglio_nome=nome_bersaglio(db, x)[:120],
                             delta=nuovo - prima, valore_dopo=nuovo, motivo=" ".join(str(motivo or "").split())[:MOTIVO_MAX],
                             origine=origine, partecipazione_id=partecipazione_id, creato_at=_ora(),
                             ora=tempo.ora_di_gioco(db)))
    db.flush()
    memo.dimentica(db)
    return riga_api(db, r)


def togli(db: Session, pg: Character, rid: int, motivo: str = "") -> None:
    """Il Master toglie una riga (la reputazione torna a non esserci, che vale zero): la storia la ricorda."""
    r = db.get(Reputazione, rid)
    if r is None or r.pg_id != pg.id:
        raise ReputazioneNonValida("Reputazione non trovata.")
    tipo, bid, x = _di_riga(db, r)
    col = TIPI[tipo][1]
    from . import tempo
    db.add(ReputazioneEvento(pg_id=pg.id, **{col: bid}, bersaglio_nome=nome_bersaglio(db, x)[:120], delta=-r.valore,
                             valore_dopo=0, motivo=(" ".join(str(motivo or "").split()) or "Tolta")[:MOTIVO_MAX],
                             origine="master", creato_at=_ora(), ora=tempo.ora_di_gioco(db)))
    db.delete(r)
    db.flush()


def storia(db: Session, pg: Character) -> list[dict]:
    out = []
    for e in db.scalars(select(ReputazioneEvento).where(ReputazioneEvento.pg_id == pg.id)
                        .order_by(ReputazioneEvento.id.desc())):
        tipo, bid, _x = _di_riga(db, e)
        out.append({"id": e.id, "bersaglio": {"tipo": tipo, "id": bid, "nome": e.bersaglio_nome}, "delta": e.delta,
                    "valore": e.valore_dopo, "motivo": e.motivo, "origine": e.origine,
                    "partecipazione_id": e.partecipazione_id, "creato_at": e.creato_at, "ora": e.ora})
    return out



# ---------------------------------------------------------------- nel tempo (D382)

def nome_evento(db: Session, e: ReputazioneEvento) -> str:
    """Il nome di un cambio di reputazione per la visione e il calendario: «Kelvin verso Abysso +10»."""
    pg = db.get(Character, e.pg_id)
    return f"{pg.name if pg else 'un PG'} verso {e.bersaglio_nome or 'qualcuno'} {e.delta:+d}"


def parte_di(db: Session, pg: Character, e: ReputazioneEvento) -> str:
    """D382: il PG è parte dei cambi della sua reputazione."""
    return "È la sua reputazione" if e.pg_id == pg.id else ""


def voci_calendario(db: Session, finestra, lettore) -> list[dict]:
    """La fonte del calendario (D382): i cambi di reputazione nella finestra, che chi guarda conosce."""
    from . import calendario as CAL
    q = select(ReputazioneEvento).where(ReputazioneEvento.ora >= finestra.da, ReputazioneEvento.ora <= finestra.a)
    out = []
    for e in db.scalars(q.order_by(ReputazioneEvento.ora, ReputazioneEvento.id)):
        if not lettore.conosce(e):
            continue
        verso = (("npc", e.npc_id) if e.npc_id is not None else ("dio", e.dio_id) if e.dio_id is not None
                 else ("regno", e.regno_id) if e.regno_id is not None else (None, None))
        out.append(CAL.voce(db, e.ora, "reputazione", dato=("evento_reputazione", e.id),
                            testo=nome_evento(db, e) + (f": {e.motivo}" if e.motivo else ""),
                            entita=[{"tipo": "pg", "id": e.pg_id}],
                            delta=[{"entita": {"tipo": "pg", "id": e.pg_id}, "misura": "reputazione",
                                    "verso": {"tipo": verso[0], "id": verso[1], "nome": e.bersaglio_nome or "qualcuno"},
                                    "valore": e.delta}]))
    return out


def _registra_calendario() -> None:
    from . import calendario
    calendario.registra_fonte("reputazione", voci_calendario)


_registra_calendario()


# ---------------------------------------------------------------- la gilda di sempre (compatibilità)

def gilda_di(db: Session, pg: Character) -> dict:
    """La «gilda» della scheda di sempre ({nome, ruolo}): la prima organizzazione del PG il cui tipo non fa viaggiare
    insieme e non dà la cittadinanza (una gilda, un'associazione), con il suo rango; «—» se non ne ha. Le
    organizzazioni del PG per intero: `GET /api/organizzazioni/pg/{id}`."""
    for r in OR.di(db, pg):
        if OR.ha(db, r, OR.INSIEME) or OR.ha(db, r, OR.CITTADINANZA):
            continue
        a = OR.riga_di(db, r, pg)
        x = db.get(Rango, a.rango_id) if a is not None and a.rango_id else None
        return {"nome": r.voce.nome, "ruolo": x.nome if x else ""}
    return {"nome": "—", "ruolo": ""}


# ---------------------------------------------------------------- gli inneschi (D335, D358)
# Gli inneschi sono uno solo per tutti i sistemi (app/inneschi.py, la rotta `/api/inneschi`): qui il tipo di azione
# «reputazione», la reputazione del PG che possiede l'innesco verso il bersaglio cambia di `delta` per ogni scatto.

def _reputazione_valida(db: Session, i: Innesco) -> None:
    if i.delta is None or inneschi.bersaglio(i)[0] is None:
        raise ReputazioneNonValida("Un innesco di reputazione dice verso chi (un PNG, un dio o un'organizzazione) e "
                                   "di quanto cambia (un intero diverso da zero).")


def _reputazione_testo(db: Session, i: Innesco, n: int) -> str:
    bt, bid = inneschi.bersaglio(i)
    d = i.delta * n
    t = (f"{inneschi.nome_entita(db, 'pg', i.pg_id)}: reputazione verso {inneschi.nome_entita(db, bt, bid)} "
         f"{'+' if d > 0 else ''}{d}{inneschi.volte(n)}.")
    return f"{t} {i.testo}" if i.testo else t


def _reputazione_registra(db: Session, i: Innesco, n: int, nota: str) -> dict:
    """Il Master registra l'innesco scattato: la reputazione cambia di `delta` per ogni scatto (D335)."""
    bt, bid = inneschi.bersaglio(i)
    riga = cambia(db, db.get(Character, i.pg_id), bt, bid, delta=i.delta * n, motivo=nota or i.testo or "Innesco",
                  origine="innesco")
    return {"riga": riga}


inneschi.nuova_azione(inneschi.Azione("reputazione", ("pg",), ("bersaglio", "delta"), _reputazione_valida,
                                      _reputazione_testo, _reputazione_registra))


# ---------------------------------------------------------------- il seme

def _revisione_0071():
    """La revisione 0071, che porta le scale di partenza: un dato solo per i DB nuovi e quelli migrati (scelta
    4002)."""
    import importlib.util
    from pathlib import Path
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0071_reputazione.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0071", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> int:
    """Le scale di partenza (D334) su un DB che non le ha: quelle della revisione 0071."""
    db.flush()
    fatte = _revisione_0071().semina_scale(db.connection())
    memo.dimentica(db)
    return fatte


def per_nome(db: Session, nome: str, scope: str = "") -> tuple[str, int] | None:
    """(tipo, id) del bersaglio con quel nome (un PNG, un dio, un'organizzazione; nome o alias), se è uno solo.
    L'ambito di prima («PNG», «Cosmica») dice dove cercare prima."""
    k = catalogo.norm(nome)
    if not k:
        return None
    trovati = {"npc": [n.id for n in db.scalars(select(Npc).order_by(Npc.id)) if catalogo.norm(n.name) == k],
               "dio": [v.id for v in (catalogo.trova(db, "dio", nome),) if v is not None],
               "organizzazione": [v.id for v in (catalogo.trova(db, "regno", nome),) if v is not None]}
    s = catalogo.norm(scope)
    prima = "npc" if s in ("png", "npc") else "dio" if s in ("cosmica", "dio") else None
    if prima and len(trovati[prima]) == 1:
        return prima, trovati[prima][0]
    tutti = [(t, i) for t, ids in trovati.items() for i in ids]
    return tutti[0] if len(tutti) == 1 else None


def semina_esempio(db: Session, righe: list[tuple[Character, list[dict], dict]]) -> None:
    """I dati di esempio (app/seed.py): la gilda scritta sulla scheda diventa l'appartenenza a una gilda (che nasce,
    del tipo «Gilda di giocatori», con il rango del ruolo) e ogni reputazione una riga per id (il bersaglio che non c'è
    nasce come associazione), come la revisione 0071 fa sui dati veri."""
    assicura_seed(db)
    gilde = next((v.id for v in OR.tipi(db) if v.nome == "Gilda di giocatori"), OR.primo_tipo_con(db, OR.ESCLUSIVA))
    associazioni = next((v.id for v in OR.tipi(db) if v.nome == "Associazione"), gilde)
    for pg, reps, gilda in righe:
        nome, ruolo = str(gilda.get("nome") or "").strip(), str(gilda.get("ruolo") or "").strip()
        if catalogo.norm(nome) not in ("", "—", "-", "nessuna", "nessuna gilda"):
            v = catalogo.trova(db, "regno", nome)
            org = db.get(Regno, v.id) if v is not None else OR.crea(db, nome, gilde)
            rid = None
            if ruolo:
                x = next((x for x in OR.ranghi(db, org) if x.nome == ruolo), None) or OR.crea_rango(
                    db, org.voce_id, ruolo)
                rid = x.id
            OR.entra(db, org, pg, rango_id=rid, forza=True)
        for r in reps:
            t = per_nome(db, str(r.get("target") or ""), str(r.get("scope") or ""))
            if t is None:
                t = ("organizzazione", OR.crea(db, str(r["target"]), associazioni).voce_id)
            cambia(db, pg, t[0], t[1], valore=int(round(float(r.get("value") or 0))), motivo="Dati di esempio",
                   origine="conversione")
    db.flush()
