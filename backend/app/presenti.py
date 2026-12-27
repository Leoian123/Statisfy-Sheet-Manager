"""**Il tempo asincrono, il primo passo** (D468–D474; docs/STUDIO_TEMPO_ASINCRONO.md §5; revisione 0108).

- **L'orologio della campagna resta l'ora del mondo** (D468): lo muove il Master per gli eventi del mondo, come prima
  (app/tempo.py). **Ogni PG ha un presente**: la sua riga di `tempo_vissuto` (`pg_id`), fino a che ora ha vissuto.
  Nasce all'ora di adesso; finché nessuno diverge, tutti i presenti sono l'orologio e niente cambia. Un gruppo che
  gioca insieme condivide il presente perché le operazioni di gruppo muovono i presenti dei suoi PG insieme: il
  presente del gruppo è quello comune dei suoi PG (vuoto se divergono, `quadro`). PNG ed esemplari restano pigri e
  vivono fino al presente di chi li legge (`tempo.vivi`, `tempo.leggi_al`).
- **Vivere il tempo muove solo quel presente** (D469): «Il tempo passa», il riposo, il turno di un incontro
  (`tempo.avanza_tempo`, che chiama `avanza`) e i round di uno scontro (`tempo.ha_vissuto`) muovono i presenti dei PG
  che vivono quel tempo, non quelli degli altri. «Annulla» (D270) riporta indietro solo quelli (`indietro`). Quando
  il Master **regola** l'orologio (D269) i presenti che erano all'ora del mondo la seguono (`segui_orologio`).
- **La frontiera** (D470) è il minimo dei presenti dei PG che contano (`frontiera`); il Master toglie e rimette un PG
  dalla conta (`in_conta`). D569: chi rientra ed è indietro riparte dalla frontiera, vivendo riposando il tempo che
  gli manca; solo «Annulla» la riporta indietro. D573: un PG nuovo nasce all'ora del mondo, o alla frontiera se è più
  avanti (`ora_di_nascita`, `nasce`); finito un evento, chi non partecipava torna a contare dal suo presente. Durante un evento con partecipanti (D474) chi non partecipa non conta.
- **Il fermo** (D471) è lo status del flag `fermo_nel_tempo` («Fermo nel tempo»): chi lo porta non vive tempo. Lo
  concede il Master (`ferma`), oppure arriva da sé oltre lo scarto massimo, una regola (`controlla_scarto`).
- **Il contatto** (D473) è solo un avviso: un PG al presente T che agisce su un'entità condivisa che un altro PG ha
  già toccato più avanti di T (o su un PG che ha già vissuto più avanti) lascia una riga in `contatto_tempo`. L'azione
  è già avvenuta: non si vieta mai. Il Master decide (`decidi`): accettarla nel canone, un paradosso, un backlash di
  Tempus della fascia che sceglie (lo status della fascia, D391).
- **D481**: il contatto nasce anche dai regni e dai luoghi (i possedimenti) toccati, dall'oggetto passato di mano e
  dalle letture (`osserva`: il PG guarda un'entità; il tocco resta nel registro con `modo` «lettura», il registro
  minimo delle osservazioni). **D480**: un PG che entra in un gruppo a un presente diverso: chi è indietro raggiunge il
  presente del gruppo; chi è avanti resta dov'è e il Master riceve un avviso (`allinea_al_gruppo`).
- **Gli eventi con partecipanti** (D474): quando il presente di un partecipante arriva all'inizio dell'evento e un
  altro è ancora indietro, un avviso propone di fermare chi è avanti e di mettere in pari chi è indietro
  (`avvisi_eventi`, calcolati in lettura come gli avvisi degli inneschi).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import event, select
from sqlalchemy.orm import Session

from . import libro_aperto as LA
from . import portatore as PT
from . import memo, regole, rules
from .mech import CD_SECONDI
from .models import (_SCELTE_CONTATTO, Character, ContattoTempo, EventoPartecipante, Innesco, Npc, OggettoIstanza,
                     PngAlias, Possedimento, PossedimentoPosizione, Regno, StatusIstanza, TempoVissuto, ToccoTempo, Visione)

FLAG_FERMO = "fermo_nel_tempo"
GIORNO = CD_SECONDI["giorni"]  # D524: le unità di tempo stanno in app/mech.py
NOTA_MAX = 500
SCELTE = _SCELTE_CONTATTO
# l'entità condivisa che un PG tocca, per tipo: la colonna di `tocco_tempo` e di `contatto_tempo`, e il nome nell'API
COLONNA = {**{m: f"su_{PT.CAMPO[t]}" for t, m in PT.MODELLI.items()},
           OggettoIstanza: "su_oggetto_id", Regno: "su_regno_id", Possedimento: "su_possedimento_id"}
TIPO = {**{f"su_{c}": t for c, t in PT.TIPO_DI_CAMPO.items()}, "su_oggetto_id": "oggetto",
        "su_regno_id": "regno", "su_possedimento_id": "luogo"}  # D481: un luogo è un possedimento
TOCCO, LETTURA = "tocco", "lettura"


class PresenteNonValido(ValueError):
    """Una richiesta sui presenti fatta male (422)."""


def _ora_reale() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _orologio(db: Session) -> int:
    from . import tempo  # import locale: tempo usa questo modulo
    return tempo.ora_di_gioco(db)


# ---------------------------------------------------------------- l'ora del mondo nel registro della plancia (D511)

@event.listens_for(Session, "before_flush")
def _ora_del_mondo_nel_registro(session: Session, _ctx, _instances) -> None:
    """**Punto unico di D511** (come D263 in app/missioni.py): le righe nuove del registro della plancia di un PG
    (`rules.add_log`, che non ha il database) ricevono al salvataggio l'ora del mondo, il presente del PG (D468; un PG
    senza la sua riga: l'orologio), come i tiri (D504). Chiunque scriva una riga, una rotta o il motore, la riceve."""
    pgs = [o for o in (*session.new, *session.dirty) if isinstance(o, Character)
           and rules.ORA_GIOCO_DA_SCRIVERE in ((o.combat or {}).get("log_gioco") or [])]
    if not pgs:
        return
    with session.no_autoflush:
        for c in pgs:
            r = session.scalar(select(TempoVissuto).where(TempoVissuto.pg_id == c.id)) if c.id is not None else None
            ora = int(r.ora) if r is not None else _orologio(session)
            combat = dict(c.combat)
            combat["log_gioco"] = [ora if x == rules.ORA_GIOCO_DA_SCRIVERE else x for x in combat["log_gioco"]]
            c.combat = combat


# ---------------------------------------------------------------- il presente di un PG (D468)

def riga(db: Session, pg: Character) -> TempoVissuto:
    """La riga del presente del PG; nasce all'ora di adesso se manca (un PG di prima che si contasse)."""
    r = db.scalar(select(TempoVissuto).where(TempoVissuto.pg_id == pg.id))
    if r is None:
        r = TempoVissuto(pg_id=pg.id, ora=_orologio(db), in_conta=True)
        db.add(r)
        db.flush()
    return r


def ora_di_nascita(db: Session) -> int:
    """D468, D573: il presente di un PG che nasce adesso: l'ora del mondo, o la frontiera se è più avanti (così non
    torna indietro). Si legge **prima** di aggiungere il PG, che altrimenti conterebbe già."""
    ora = _orologio(db)
    f = frontiera(db)
    return ora if f is None else max(ora, f)


def nasce(db: Session, pg: Character, ora: int) -> None:
    """Porta a `ora` (`ora_di_nascita`) il presente di un PG appena creato, nato con lui all'ora del mondo
    (`tempo._nasce`)."""
    riga(db, pg).ora = ora
    db.flush()


def presente(db: Session, pg: Character) -> int:
    """**Il presente del PG**: fino a che ora del mondo ha vissuto."""
    return int(riga(db, pg).ora)


def ora_di(db: Session, p) -> int:
    """L'ora a cui vive chi guarda o ricorda: il presente di un PG; per tutti gli altri l'orologio del mondo."""
    return presente(db, p) if isinstance(p, Character) and p.id is not None else _orologio(db)


def presente_di_id(db: Session, pg_id: int | None) -> int | None:
    pg = db.get(Character, pg_id) if pg_id is not None else None
    return presente(db, pg) if pg is not None else None


def assicura_tutti(db: Session) -> None:
    """Ogni PG ha la sua riga (all'ora di adesso se manca): prima che l'orologio si muova, così chi non vive quel
    tempo resta dov'era."""
    hanno = set(db.scalars(select(TempoVissuto.pg_id).where(TempoVissuto.pg_id.is_not(None))))
    ora = None
    for pid in db.scalars(select(Character.id).order_by(Character.id)):
        if pid not in hanno:
            ora = _orologio(db) if ora is None else ora
            db.add(TempoVissuto(pg_id=pid, ora=ora, in_conta=True))
    db.flush()


def fermi(db: Session) -> set[int]:
    """Gli id dei PG fermi nel tempo: chi porta uno status con il flag `fermo_nel_tempo`, proprio o ereditato."""
    from . import status as ST
    from .models import StatusIstanza
    ids = [d["id"] for d in ST.definizioni(db) if FLAG_FERMO in d["flags"]]
    if not ids:
        return set()
    return set(db.scalars(select(StatusIstanza.pg_id).where(StatusIstanza.status_id.in_(ids),
                                                            StatusIstanza.pg_id.is_not(None))))


def avanza(db: Session, pgs: list[Character], secondi: int, *, anche_fermi: bool = False) -> list[Character]:
    """D469: i PG vivono `secondi`: il loro presente avanza. Chi è fermo (D471) non vive tempo: resta dov'è, tranne
    nei round di uno scontro già aperto (`anche_fermi`, D483: il fermo non ferma uno scontro). Ritorna i PG il cui
    presente si è mosso."""
    if not pgs:
        return []
    fe = set() if anche_fermi else fermi(db)
    mossi = []
    for pg in pgs:
        if pg.id is None or pg.id in fe:
            continue
        r = riga(db, pg)
        r.ora = int(r.ora) + int(secondi)
        mossi.append(pg)
    db.flush()
    _scadenze(db, [p.id for p in mossi])
    return mossi


def _scadenze(db: Session, pg_ids: list[int]) -> None:
    """D482: le scadenze delle missioni dei PG il cui presente si è mosso si rileggono al nuovo presente."""
    if pg_ids:
        from . import missioni  # import locale: le missioni leggono i presenti
        missioni.presenti_mossi(db, pg_ids)


def indietro(db: Session, pg_ids: list[int], secondi: int) -> None:
    """D270, D469: «Annulla» riporta indietro di `secondi` solo i presenti di chi era nello scontro."""
    for pid in pg_ids:
        pg = db.get(Character, pid)
        if pg is not None:
            r = riga(db, pg)
            prima, r.ora = int(r.ora), max(0, int(r.ora) - int(secondi))
            _permessi_indietro(db, Visione.portatore_id == pg.portatore_id, prima, r.ora)
    db.flush()
    _scadenze(db, list(pg_ids))


def allinea_al_gruppo(db: Session, nome: str, restano: list, entrano: list) -> list[dict]:
    """**D480: un PG entra in un gruppo a un presente diverso.** Il presente del gruppo è quello comune dei PG che ne
    erano già membri. Chi entra ed è indietro lo raggiunge: vive il tempo che gli manca riposando (il contesto del
    riposo, come il tempo pigro di D388), senza muovere l'orologio. Chi entra ed è avanti resta dov'è: decide il
    Master, e riceve un avviso. Se i membri di prima divergono (o non ci sono PG), nessun presente comune: chi entra
    resta al suo, con un avviso se i presenti differiscono. Ritorna gli avvisi [{pg {id, nome}, presente, presente_
    gruppo, testo}] (vuoto: niente da dire)."""
    from . import risorse, tempo  # import locali: tempo usa questo modulo
    entrano = [p for p in entrano if isinstance(p, Character) and p.id is not None]
    restano = [p for p in restano if isinstance(p, Character) and p.id is not None]
    if not entrano or not restano:
        return []
    ore = {presente(db, p) for p in restano}
    avvisi: list[dict] = []
    if len(ore) > 1:
        for pg in entrano:
            avvisi.append({"pg": {"id": pg.id, "nome": pg.name}, "presente": presente(db, pg), "presente_gruppo": None,
                           "testo": f"«{nome}»: i presenti dei membri non coincidono; {pg.name} entra e resta al suo "
                                    "presente. Decide il Master."})
        return avvisi
    gruppo = ore.pop()
    fe = fermi(db)
    for pg in entrano:
        t = presente(db, pg)
        if t == gruppo:
            continue
        base = {"pg": {"id": pg.id, "nome": pg.name}, "presente": t, "presente_gruppo": gruppo}
        if t > gruppo:
            avvisi.append({**base, "testo": f"«{nome}»: {pg.name} è avanti rispetto al gruppo di "
                                            f"{_durata(t - gruppo)}"
                                            ". Resta dov'è: decide il Master (fermarlo, o portare avanti il gruppo)."})
            continue
        riposo = risorse.contesto_riposo(db)
        aperto = LA.riga(db, pg.portatore_id) is not None  # D719: riposando non si studia
        if pg.id in fe or riposo is None or aperto:
            perche = "è fermo nel tempo" if pg.id in fe else "ha un oggetto aperto" if aperto else "manca il contesto del riposo"
            avvisi.append({**base, "testo": f"«{nome}»: {pg.name} è indietro rispetto al gruppo di "
                                            f"{_durata(gruppo - t)} ma {perche}: resta dov'è. Decide il Master."})
            continue
        tempo.avanza_tempo(db, [pg], gruppo - t, riposo["id"])
    return avvisi


def _durata(secondi: int) -> str:
    """«2 giorni e 3 ore», per gli avvisi."""
    g, resto = divmod(int(secondi), GIORNO)
    h, resto = divmod(resto, 3600)
    m = resto // 60
    parti = [f"{g} giorn{'o' if g == 1 else 'i'}" if g else "", f"{h} or{'a' if h == 1 else 'e'}" if h else "",
             f"{m} minut{'o' if m == 1 else 'i'}" if m and not g else ""]
    parti = [x for x in parti if x]
    return " e ".join(parti) if parti else f"{int(secondi)} secondi"


def segui_orologio(db: Session, prima: int, ora: int) -> None:
    """D269, D468: il Master regola l'orologio (una correzione dell'ora, non tempo vissuto): i presenti che erano
    all'ora del mondo la seguono; chi era avanti o indietro resta dov'era."""
    for r in list(db.scalars(select(TempoVissuto).where(TempoVissuto.pg_id.is_not(None), TempoVissuto.ora == prima))):
        r.ora = ora
        _permessi_indietro(db, Visione.portatore_id == r.portatore_id, prima, ora)
    db.flush()


def mondo_indietro(db: Session, prima: int, ora: int) -> None:
    """L'orologio è tornato indietro: lo seguono i permessi di chi guarda e non è un PG (D592)."""
    _permessi_indietro(db, Visione.pg_id.is_(None), prima, ora)


def _permessi_indietro(db: Session, cond, prima: int, ora: int) -> None:
    from . import visione  # import locale: la visione legge i presenti
    visione.riporta(db, cond, prima, ora)


# ---------------------------------------------------------------- la frontiera (D470) e gli eventi (D474)

def partecipanti(db: Session, innesco_id: int) -> list[int]:
    return list(db.scalars(select(EventoPartecipante.pg_id).where(EventoPartecipante.innesco_id == innesco_id)
                           .order_by(EventoPartecipante.id)))


def _eventi_con_partecipanti(db: Session) -> list[tuple[Innesco, list[int]]]:
    righe = db.execute(select(EventoPartecipante.innesco_id, EventoPartecipante.pg_id)
                       .order_by(EventoPartecipante.id)).all()
    per: dict[int, list[int]] = {}
    for iid, pid in righe:
        per.setdefault(iid, []).append(pid)
    out = []
    for iid, pids in per.items():
        i = db.get(Innesco, iid)
        if i is not None and i.attivo:
            out.append((i, pids))
    return out


def imposta_partecipanti(db: Session, innesco_id: int, pg_ids: list[int]) -> list[int]:
    """D474: i PG che partecipano a un evento (un innesco «evento»), al posto di quelli di prima. Vuoto = nessun
    partecipante dichiarato."""
    i = db.get(Innesco, innesco_id)
    if i is None:
        raise LookupError("Evento non trovato.")
    if i.azione != "evento":
        raise PresenteNonValido("I partecipanti si dichiarano per un evento.")
    voluti = []
    for pid in pg_ids:
        if not isinstance(pid, int) or isinstance(pid, bool) or db.get(Character, pid) is None:
            raise PresenteNonValido(f"Personaggio {pid} non trovato.")
        if pid not in voluti:
            voluti.append(pid)
    for r in db.scalars(select(EventoPartecipante).where(EventoPartecipante.innesco_id == innesco_id)):
        if r.pg_id not in voluti:
            db.delete(r)
    gia = set(partecipanti(db, innesco_id))
    for pid in voluti:
        if pid not in gia:
            db.add(EventoPartecipante(innesco_id=innesco_id, pg_id=pid))
    db.flush()
    return partecipanti(db, innesco_id)


def _periodo(i: Innesco) -> tuple[int, int] | None:
    """[inizio, fine) del periodo di un evento; None se non dura (un istante non esclude nessuno)."""
    return (int(i.prossima_ora), int(i.prossima_ora) + int(i.durata_s)) if i.durata_s else None


def presenti(db: Session) -> list[dict]:
    """Ogni PG con il suo presente: [{pg (l'oggetto), ora, in_conta, fermo, escluso (l'evento per cui non conta, o
    None), conta}], per id."""
    assicura_tutti(db)
    fe = fermi(db)
    eventi = [(i, set(p), _periodo(i)) for i, p in _eventi_con_partecipanti(db)]
    righe = {r.pg_id: r for r in db.scalars(select(TempoVissuto).where(TempoVissuto.pg_id.is_not(None)))}
    out = []
    for pg in db.scalars(select(Character).order_by(Character.id)):
        r = righe[pg.id]
        escluso = next((i for i, parti, per in eventi
                        if per is not None and pg.id not in parti and per[0] <= r.ora < per[1]), None)
        out.append({"pg": pg, "ora": int(r.ora), "in_conta": bool(r.in_conta), "fermo": pg.id in fe,
                    "escluso": escluso, "conta": bool(r.in_conta) and escluso is None})
    return out


def frontiera(db: Session, elenco: list[dict] | None = None) -> int | None:
    """**La frontiera** (D470): il presente più indietro fra i PG che contano. None se nessuno conta."""
    ore = [x["ora"] for x in (elenco if elenco is not None else presenti(db)) if x["conta"]]
    return min(ore) if ore else None


def imposta_conta(db: Session, pg: Character, in_conta: bool) -> None:
    """D470: il Master toglie o rimette un PG dalla conta della frontiera (un assente a lungo: nessuna regola da sé).
    Chi rientra passa da `recupero.rientra` (D569), che prima lo porta alla frontiera."""
    riga(db, pg).in_conta = bool(in_conta)
    db.flush()


def scarto_massimo(db: Session) -> int:
    """D471: lo scarto massimo dalla frontiera, in secondi (0 = solo il Master ferma)."""
    return int(max(0.0, rules.regola(regole.TEMPO_SCARTO_MASSIMO)) * GIORNO)


def controlla_scarto(db: Session) -> list[Character]:
    """D471: chi è avanti alla frontiera più dello scarto massimo (una regola) riceve da sé «Fermo nel tempo».
    Ritorna chi è stato fermato."""
    massimo = scarto_massimo(db)
    if massimo <= 0:
        return []
    el = presenti(db)
    f = frontiera(db, el)
    if f is None:
        return []
    fermati = []
    for x in el:
        if not x["fermo"] and x["ora"] - f > massimo:
            ferma(db, x["pg"])
            fermati.append(x["pg"])
    return fermati


def avvisi_eventi(db: Session, elenco: list[dict] | None = None) -> list[dict]:
    """D474: per ogni evento con partecipanti, se il presente di qualcuno è già all'inizio dell'evento (o oltre) e un
    altro è ancora prima, un avviso: fermare chi è avanti, mettere in pari chi è indietro. Calcolati in lettura."""
    el = {x["pg"].id: x for x in (elenco if elenco is not None else presenti(db))}
    out = []
    for i, pids in _eventi_con_partecipanti(db):
        inizio = int(i.prossima_ora)
        parti = [el[p] for p in pids if p in el]
        avanti = [x for x in parti if x["ora"] >= inizio]
        dietro = [x for x in parti if x["ora"] < inizio]
        if not avanti or not dietro:
            continue
        nomi = lambda xs: ", ".join(x["pg"].name for x in xs)  # noqa: E731
        out.append({"evento": {"id": i.id, "testo": i.testo}, "inizio": inizio,
                    "avanti": [_breve(x) for x in avanti], "indietro": [_breve(x) for x in dietro],
                    "testo": f"«{i.testo or 'Evento'}»: {nomi(avanti)} è già all'inizio; {nomi(dietro)} no. "
                             f"Ferma chi è avanti e metti in pari chi è indietro."})
    return out


def _breve(x: dict) -> dict:
    return {"id": x["pg"].id, "nome": x["pg"].name, "ora": x["ora"], "fermo": x["fermo"]}


# ---------------------------------------------------------------- il fermo (D471)

def status_fermo(db: Session) -> int | None:
    """Lo status che il programma concede per fermare: lo status di base del flag (app/status.py, `FLAG_DI_BASE`)."""
    from . import status_istanze as SI
    d = SI.di_base(db, FLAG_FERMO)
    return d["id"] if d is not None else None


def ferma(db: Session, pg: Character, utente: int | None = None) -> bool:
    """Concede «Fermo nel tempo» al PG, se non è già fermo. Ritorna se lo ha concesso."""
    from . import status_istanze as SI
    if pg.id in fermi(db):
        return False
    sid = status_fermo(db)
    if sid is None:
        raise PresenteNonValido("Nel catalogo non c'è uno status con il flag «fermo_nel_tempo».")
    SI.applica(db, pg, sid, durata_s=None, veicolo="sistema", applicata_da=utente)
    memo.dimentica(db)
    return True


def sblocca(db: Session, pg: Character) -> int:
    """Toglie al PG ogni status che lo ferma. Ritorna quanti ne ha tolti."""
    from . import status as ST
    from . import status_istanze as SI
    from .models import StatusIstanza
    ids = [d["id"] for d in ST.definizioni(db) if FLAG_FERMO in d["flags"]]
    n = 0
    for r in list(db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == pg.id,
                                                         StatusIstanza.status_id.in_(ids or [-1])))):
        SI.rimuovi(db, r)
        n += 1
    db.flush()
    memo.dimentica(db)
    return n


# ---------------------------------------------------------------- il contatto (D473)

def _colonna(ent) -> str | None:
    return next((c for m, c in COLONNA.items() if isinstance(ent, m)), None)


def _id_entita(ent) -> int | None:
    """L'id con cui `tocco_tempo` indica l'entità: il regno per la sua voce, le altre per il loro id."""
    return ent.voce_id if isinstance(ent, Regno) else ent.id


def tocca(db: Session, pg: Character, entita: list, *, modo: str = TOCCO) -> list[ContattoTempo]:
    """**Il PG agisce sulle entità condivise** `entita` (PG, PNG, esemplari, copie di oggetti, regni, luoghi): ogni
    entità che un altro PG ha toccato (o letto) più avanti del presente di chi agisce, o un PG che ha già vissuto più
    avanti, è un contatto (un avviso per il Master, mai un divieto). Poi il PG le ha toccate al suo presente.
    `modo` = «lettura» se il PG le guarda soltanto (D481, `osserva`): il contatto lo dice. Ritorna i contatti nuovi o
    aggiornati."""
    if pg is None or pg.id is None:
        return []
    if modo not in (TOCCO, LETTURA):
        raise PresenteNonValido(f"Modo «{modo}» sconosciuto.")
    t = presente(db, pg)
    out: list[ContattoTempo] = []
    visti = set()
    for ent in entita:
        col = _colonna(ent)
        eid = _id_entita(ent) if col is not None else None
        if col is None or eid is None or ent is pg or (col, eid) in visti:
            continue
        visti.add((col, eid))
        altri: dict[int, int] = {}
        if isinstance(ent, Character):
            oltre = presente(db, ent)
            if oltre > t:
                altri[ent.id] = oltre
        for r in db.scalars(select(ToccoTempo).where(getattr(ToccoTempo, col) == eid,
                                                     ToccoTempo.pg_id != pg.id, ToccoTempo.ora > t)):
            altri[r.pg_id] = max(altri.get(r.pg_id, 0), int(r.ora))
        for altro, ora in altri.items():
            out.append(_contatto(db, pg, t, altro, ora, col, eid, modo))
        mio = db.scalar(select(ToccoTempo).where(getattr(ToccoTempo, col) == eid, ToccoTempo.pg_id == pg.id))
        if mio is None:
            db.add(ToccoTempo(pg_id=pg.id, ora=t, modo=modo, **{col: eid}))
        else:
            mio.ora = max(int(mio.ora), t)
            if modo == TOCCO:  # toccata almeno una volta: non è più solo letta
                mio.modo = TOCCO
    db.flush()
    return out


def osserva(db: Session, pg: Character, entita: list) -> list[ContattoTempo]:
    """D481: **il PG guarda** le entità (legge un regno, un luogo, la scheda di un altro): come `tocca`, in modo
    «lettura». Chi guarda al suo presente ciò che un altro ha già cambiato più avanti vede il futuro: un avviso."""
    return tocca(db, pg, entita, modo=LETTURA)


def entita_del_dato(db: Session, dat) -> list:
    """D542: **l'entità di cui un dato della visione mostra lo stato**: un portatore è sé stesso; un'istanza di status
    il suo portatore; un altro nome di un PNG il PNG; la posizione di un possedimento il luogo; un regno sé stesso. Il
    resto del narrativo (legami, missioni, fatti nel tempo, parti di un testo) non è un'entità condivisa: niente."""
    if _colonna(dat) is not None:
        return [PT.corpo(dat)]  # D590: lo stato di una personalità è del corpo
    if isinstance(dat, StatusIstanza):
        p = PT.entita(db, dat.portatore_id)
        return [p] if p is not None else []
    if isinstance(dat, PngAlias):
        p = PT.corpo(db.get(Npc, dat.npc_id))
        return [p] if p is not None else []
    if isinstance(dat, PossedimentoPosizione):
        p = db.get(Possedimento, dat.possedimento_id)
        return [p] if p is not None else []
    return []


def osserva_dato(db: Session, oss, dat, grado: int) -> list[ContattoTempo]:
    """D542: **ciò che il Master mostra a un PG con la visione** è un'osservazione: se il grado non è «nulla», il PG
    osserva al suo presente l'entità di cui il dato mostra lo stato (`entita_del_dato`). Chi guarda e non è un PG (un
    PNG, un'organizzazione) non ha un presente: niente."""
    if not isinstance(oss, Character) or not grado:
        return []
    return osserva(db, oss, entita_del_dato(db, dat))


def _contatto(db: Session, pg: Character, t: int, altro: int, ora: int, col: str, eid: int,
              modo: str = TOCCO) -> ContattoTempo:
    """Un avviso da decidere per la stessa coppia sulla stessa entità si aggiorna (una lettura diventa tocco se poi
    il PG tocca); altrimenti ne nasce uno."""
    from . import sessioni
    c = db.scalar(select(ContattoTempo).where(ContattoTempo.pg_id == pg.id, ContattoTempo.altro_pg_id == altro,
                                              getattr(ContattoTempo, col) == eid, ContattoTempo.scelta.is_(None)))
    if c is None:
        c = ContattoTempo(pg_id=pg.id, altro_pg_id=altro, presente=t, presente_altro=ora, modo=modo,
                          **sessioni.quando(db), **{col: eid})
        db.add(c)
    else:
        c.presente, c.presente_altro, c.at = t, max(int(c.presente_altro), ora), _ora_reale()
        if modo == TOCCO:
            c.modo = TOCCO
    return c


def contatti(db: Session, *, tutti: bool = False) -> list[ContattoTempo]:
    """Gli avvisi di contatto: da decidere (o tutti), i più recenti prima."""
    q = select(ContattoTempo)
    if not tutti:
        q = q.where(ContattoTempo.scelta.is_(None))
    return list(db.scalars(q.order_by(ContattoTempo.id.desc())))


def _entita_di(c) -> tuple[str, int] | tuple[None, None]:
    for col, tipo in TIPO.items():
        v = getattr(c, col)
        if v is not None:
            return tipo, v
    return None, None


def _nome_entita(db: Session, tipo: str | None, eid: int | None) -> str:
    from . import status_istanze as SI
    if tipo in PT.TIPI:
        p = PT.prendi(db, tipo, eid)
        return SI.nome_di(p) if p is not None else ""
    if tipo == "oggetto":
        o = db.get(OggettoIstanza, eid)
        return o.oggetto.voce.nome if o is not None else ""
    if tipo == "regno":
        r = db.get(Regno, eid)
        return r.voce.nome if r is not None else ""
    if tipo == "luogo":
        p = db.get(Possedimento, eid)
        return p.nome if p is not None else ""
    return ""


def contatto_api(db: Session, c: ContattoTempo) -> dict:
    """{id, pg {id, nome}, presente, altro {id, nome}, presente_altro, scarto, entita {tipo (pg, npc, creatura, oggetto, regno, luogo), id, nome}, modo (tocco o lettura, D481), sessione, at,
    scelta, fascia, status_istanza_id, nota, decisa_at, calendario {presente, presente_altro}}."""
    from . import tempo
    tipo, eid = _entita_di(c)
    pg, altro = db.get(Character, c.pg_id), db.get(Character, c.altro_pg_id)
    return {"id": c.id, "pg": {"id": c.pg_id, "nome": pg.name if pg else ""}, "presente": c.presente,
            "altro": {"id": c.altro_pg_id, "nome": altro.name if altro else ""}, "presente_altro": c.presente_altro,
            "scarto": c.presente_altro - c.presente,
            "entita": {"tipo": tipo, "id": eid, "nome": _nome_entita(db, tipo, eid)}, "modo": c.modo,
            "sessione": c.sessione, "at": c.at, "scelta": c.scelta, "fascia": c.fascia,
            "status_istanza_id": c.status_istanza_id, "nota": c.nota, "decisa_at": c.decisa_at,
            "calendario": {"presente": tempo.calendario(db, c.presente)["testo"],
                           "presente_altro": tempo.calendario(db, c.presente_altro)["testo"]}}


def decidi(db: Session, cid: int, scelta: str, *, fascia: str | None = None, nota: str = "",
           utente: int | None = None) -> ContattoTempo:
    """**Il Master decide un contatto** (D473): `canone` (la contraddizione si accetta), `paradosso` (resta un
    paradosso), `backlash` (un backlash di Tempus della fascia scelta: lo status della fascia, D391, addosso a chi ha
    agito). Nessun altro effetto automatico in questo passo. Un contatto già deciso non si decide di nuovo."""
    c = db.get(ContattoTempo, cid)
    if c is None:
        raise LookupError("Avviso di contatto non trovato.")
    if c.scelta is not None:
        raise PresenteNonValido("Questo contatto è già deciso.")
    if scelta not in SCELTE:
        raise PresenteNonValido(f"La decisione è una fra: {', '.join(SCELTE)}.")
    nota = " ".join(str(nota or "").split())[:NOTA_MAX]
    if scelta == "backlash":
        from . import backlash as BL
        from . import status_istanze as SI
        fasce = {f["chiave"]: f for f in BL.regole_di(db)["fasce"]}
        if fascia not in fasce:
            raise PresenteNonValido(f"La fascia del backlash è una fra: {', '.join(fasce)}.")
        sid = fasce[fascia].get("status_id")
        pg = db.get(Character, c.pg_id)
        if sid is not None and pg is not None:
            # come il motore al lancio (engine.backlash_al_lancio): lo status della fascia, per la sua durata suggerita
            r = SI.applica(db, pg, sid, durata_s=_durata_status(db, sid), veicolo="sistema", applicata_da=utente)
            c.status_istanza_id = r.id
        c.fascia = fascia
    else:
        fascia = None
    c.scelta, c.nota, c.decisa_at, c.decisa_da = scelta, nota, _ora_reale(), utente
    db.flush()
    return c


def _durata_status(db: Session, sid: int) -> int | None:
    from .models import Status
    s = db.get(Status, sid)
    return s.durata_suggerita_s if s is not None else None


# ---------------------------------------------------------------- la plancia del Master (D470)

def quadro(db: Session) -> dict:
    """Ciò che la plancia del Master mostra: l'orologio, la frontiera, i presenti come cursori sullo stesso asse, i
    gruppi con il loro presente comune, gli avvisi degli eventi e i contatti da decidere."""
    from . import gruppi, tempo
    el = presenti(db)
    f = frontiera(db, el)
    ora = tempo.ora_di_gioco(db)
    out_pg = []
    per_gruppo: dict[int, list[dict]] = {}
    for x in el:
        g = gruppi.gruppo_di(db, x["pg"])
        voce = {"id": x["pg"].id, "nome": x["pg"].name, "ora": x["ora"],
                "calendario": tempo.calendario(db, x["ora"])["testo"],
                "scarto": x["ora"] - f if f is not None else None, "in_conta": x["in_conta"], "conta": x["conta"],
                "fermo": x["fermo"],
                "escluso_da": {"id": x["escluso"].id, "testo": x["escluso"].testo} if x["escluso"] else None,
                "gruppo": {"id": g.voce_id, "nome": g.voce.nome} if g is not None else None}
        out_pg.append(voce)
        if g is not None:
            per_gruppo.setdefault(g.voce_id, []).append(voce)
    out_g = []
    for gid, membri in per_gruppo.items():
        ore = {m["ora"] for m in membri}
        out_g.append({"id": gid, "nome": membri[0]["gruppo"]["nome"], "ora": ore.pop() if len(ore) == 1 else None,
                      "membri": [m["id"] for m in membri]})
    eventi = []
    for i, pids in _eventi_con_partecipanti(db):
        eventi.append({"id": i.id, "testo": i.testo, "inizio": int(i.prossima_ora), "durata_s": i.durata_s,
                       "partecipanti": pids})
    return {"orologio": {"ora": ora, "calendario": tempo.calendario(db, ora)["testo"]},
            "frontiera": {"ora": f, "calendario": tempo.calendario(db, f)["testo"]} if f is not None else None,
            "scarto_massimo_s": scarto_massimo(db), "presenti": out_pg, "gruppi": out_g, "eventi": eventi,
            "avvisi_eventi": avvisi_eventi(db, el), "contatti": [contatto_api(db, c) for c in contatti(db)]}
