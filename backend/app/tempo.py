"""Il tempo (D15): una sola operazione lo fa avanzare, `avanza_tempo`, e tutto ciò che dipende dal tempo reagisce a
quella. Nessun timer, nessun processo in background, nessun uso dell'ora reale.

- La durata è in secondi; il turno di scontro dura `rules.turno_secondi()` (la regola `turno_secondi`, D461).
- Il contesto dice cosa fanno i portatori in quel tempo: è una voce aperta del catalogo. Nessun contesto ha un
  trattamento speciale; quello del turno di scontro si trova dal flag `turno_scontro` (`risorse.contesto_turno`).
- Le reazioni sono funzioni registrate in `REAZIONI`: `fn(portatore, dati_regole, secondi, contesto_id) -> esito`.
  Sono tre: la rigenerazione delle risorse (calcolata sul tempo trascorso, con i decimali: D38), la durata degli
  status (passo 6b: uno status a tempo scala ogni volta che per il suo portatore passa del tempo, in qualsiasi
  contesto, e a zero scade) e le ricariche a turni della plancia di un PG (D39: scalano del tempo trascorso e
  l'abilità torna pronta). Altre si aggiungono con `registra`, senza toccare l'operazione.
- **L'orologio della campagna (D261)** è un'altra cosa: un solo «adesso» in secondi di gioco
  (`campaigns.ora_gioco`), uguale per tutti. Non si muove con `avanza_tempo` (che è il tempo **di qualcuno**) ma con
  `avanza_orologio`, che chiama chi tiene il tempo del tavolo: il Master che fa passare il tempo («Il tempo passa»,
  il «Riposo del gruppo»), il «Turno successivo» di un incontro (D237) e i round dello scontro strutturato. La fine
  turno sulla plancia di un PG no: è il turno di un solo personaggio, e sei giocatori che la premono nello stesso
  round non fanno passare 36 secondi al mondo. Chi dipende dall'orologio si registra con `registra_orologio`
  (`fn(db, ora)`, dopo ogni movimento): le scadenze dei finali delle missioni (D248, app/missioni.py).
  **Lo zero è l'apertura dell'MMO nella finzione** (D269): la campagna di esempio parte da `ORA_DI_PARTENZA` (il
  giorno 100), quella di un server nuovo da zero (D726, `app/seme/mondo.json`). **Il Master può fare passare il tempo per qualcuno senza muovere il mondo** (D268): chi dorme mentre gli altri
  combattono; allora chi chiama non tocca l'orologio. **Il Master può regolarlo** (`imposta_orologio`, D269), avanti o
  indietro, e lo fa anche «Annulla» di uno scontro (D270), che riporta indietro il tempo che l'azione annullata aveva
  fatto passare. Le reazioni ricevono solo l'ora nuova: dicono come stanno le cose a quell'ora, nei due versi.
  **Il calendario** (giorni, mesi, stagioni) è un contratto (D261): `calendario` è il punto in cui entrerà.
- **Danni e cure a turno (D48)**: chi ha addosso uno status che agisce a ogni turno (Veleno, Rigenerazione…) lo
  subisce anche fuori dagli scontri, una volta per ogni turno trascorso e fino alla scadenza. Per queste persone le
  prime due reazioni si intrecciano (`_con_scatti`): il tempo passa un pezzo alla volta fino al prossimo scatto, e in
  ogni pezzo prima si rigenera e poi lo status scatta. Così il risultato non dipende da come il tempo viene diviso
  (18 secondi in una volta = 6 secondi per tre volte), nemmeno quando una risorsa arriva al massimo o a zero.

**Il tempo pigro** (D205, D379, D388; studio del calendario, passo 7): PNG ed esemplari di creature ricordano fino a
che ora del mondo hanno vissuto (`TempoVissuto`). Chi legge uno di loro (i dati per le regole, `serialize.bearer_input`,
e gli status addosso) quando l'orologio è più avanti gli fa vivere il tempo che manca **come un riposo** (il contesto
del «Riposo del gruppo»), con `avanza_tempo`: `vivi`. Vale per tutti quelli rimasti indietro, anche i membri del
gruppo che il Master non ha scelto; chi il tempo l'ha già vissuto (scelto in «Il tempo passa», o in uno scontro) non lo
rivive. Un esemplare morto non vive. L'orologio che torna indietro non toglie il tempo vissuto: si riprende a vivere
quando l'orologio lo supera di nuovo. I PG restano come prima: vivono il tempo che il Master fa passare per loro.

**Il presente di ogni PG** (D468–D474, revisione 0108; app/presenti.py): l'orologio resta l'ora del mondo; ogni PG ha
la sua riga di `TempoVissuto`, il suo presente. `avanza_tempo` muove il presente dei PG che vivono quel tempo (chi è
fermo nel tempo non lo vive, D471), `ha_vissuto` quello dei PG di uno scontro; quando l'orologio si muove, chi non ha
vissuto quel tempo resta dov'era. Quando il Master **regola** l'orologio (`imposta_orologio(segue=True)`, D269) i
presenti che erano all'ora del mondo la seguono. PNG ed esemplari vivono fino al **presente di chi li legge**
(`leggi_al`; senza un lettore, l'orologio): il gesto di un PG li legge al presente del PG.

Chi la chiama: il Master fuori dagli scontri (routers/tempo.py) e la fine turno sulla scheda (routers/combat.py).
Nello scontro i combattenti vivono nello stato del motore, che a fine turno applica le stesse due reazioni con le
stesse regole (`engine.REAZIONI_TURNO`: la rigenerazione calcolata da `risorse.per_scontro`, le durate con
`status.passa`, la stessa funzione usata qui).
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Callable

from sqlalchemy import event, select
from sqlalchemy.orm import Session, object_session

from . import istantanee, memo, oggetti, portatore_motore, ricariche, risorse, rules, serialize, status_istanze, testimoni
from . import portatore as PT
from .adesso import ora_di_gioco  # noqa: F401 (l'adesso della campagna, D261: sta in app/adesso.py)
from .models import Campaign, Character, Contesto, CreaturaIstanza, Npc, TempoVissuto


class TempoNonValido(ValueError):
    pass


# Quanti scatti di status si calcolano uno per uno in una sola chiamata, per portatore. Una situazione ferma (HP a
# zero o al massimo, dove ogni turno finisce com'era cominciato) si salta in un passo e non conta. Oltre, il tempo va
# fatto passare in più volte: il risultato è lo stesso.
MAX_SCATTI = 20000


def _rigenerazione(p: Character | Npc, ri: dict, secondi: int, contesto_id: int) -> dict:
    if portatore_motore.morto(p, ri):  # D527: un morto non rigenera finché non rinasce
        return {}
    return risorse.rigenera(p, ri, secondi, contesto_id)


def _durata_status(p: Character | Npc, _ri: dict, secondi: int, _contesto_id: int) -> dict:
    """Le durate degli status non dipendono dal contesto: il tempo passa comunque (D15)."""
    return status_istanze.passa_tempo(object_session(p), p, secondi)


def _ricariche(p: Character | Npc, _ri: dict, secondi: int, _contesto_id: int) -> dict:
    """Le ricariche (D39, D73): il tempo passa in qualsiasi contesto. Quelle delle abilità del catalogo sono righe per
    abilità (D86), anche lunghe giorni, mesi o anni (app/ricariche.py), di ogni portatore. Ritorna {pronte: i nomi delle
    abilità tornate pronte}."""
    db = object_session(p)
    pronte = ricariche.passa(db, p, secondi)
    # D166: anche la carica sull'istanza di un oggetto si ricarica come ogni ricarica (app/oggetti.py)
    pronte += oggetti.passa_cariche(db, p, secondi)
    from . import uso  # import locale: D442, le idee improvvisate in ricarica
    pronte += uso.passa_idee(db, p, secondi)
    return {"pronte": pronte}


# D703: chi fa passare il tempo può fermarlo a uno scatto: (risorse {chiave: valore}, status addosso nella forma del motore)
Fermati = Callable[[dict, list], bool]

# Registro delle reazioni al tempo: (nome, funzione). L'ordine è quello in cui si applicano, lo stesso della fine
# turno di uno scontro: prima la rigenerazione, poi le durate, poi le ricariche.
REAZIONI: list[tuple[str, Callable]] = [("rigenerazione", _rigenerazione), ("durata_status", _durata_status),
                                        ("ricariche", _ricariche)]


def _con_scatti(db: Session, p: Character | Npc, secondi: int, contesto_id: int, fermati: Fermati | None = None) -> dict | None:
    """Rigenerazione e status di chi ha addosso un danno o una cura a turno (D48), intrecciati nel tempo. None se il
    portatore non ne ha: allora le due reazioni si applicano una dopo l'altra, come sempre.
    Con `fermati` (D703) il tempo si ferma al primo scatto dopo il quale è vero.
    Ritorna {"rigenerazione": …, "durata_status": …}, nella stessa forma delle due reazioni, `secondi`: quanti ne
    sono passati, e `caduto_s` (D719): dopo quanti è arrivato a zero punti vita la prima volta, o None."""
    sc = status_istanze.scorrere(db, p)
    if sc is None:
        return None
    ri = serialize.bearer_input(p)
    morto = portatore_motore.morto(p, ri)  # D527
    valori = dict(rules.resource_values(ri))
    partenza = dict(valori)
    regen: dict[str, dict] = {}
    turno = rules.turno_secondi()
    visto: tuple | None = None  # (momento, situazione, rigenerato fin lì, scatti fin lì) all'ultimo scatto
    t = giri = 0
    caduto: int | None = None
    while t < secondi:
        prossimo = sc.prossimo()
        pezzo = min(secondi - t, prossimo) if prossimo is not None else secondi - t
        for k, g in ({} if morto else rules.regenerate(ri, pezzo, contesto_id, valori)).items():
            valori[k] = g["value"]
            regen[k] = {"gain": regen.get(k, {}).get("gain", 0) + g["gain"], "value": g["value"], "label": g["label"]}
        # le risorse dopo gli scatti e gli inneschi (pacchetto F: un innesco cambia anche MP, SP e le altre)
        valori = {k: rules.clean(v) for k, v in sc.passa(pezzo, valori).items()}
        for k, g in regen.items():
            g["value"] = valori.get(k, g["value"])
        t += pezzo
        if caduto is None and valori.get("hp", 1) <= 0:
            caduto = t
        if prossimo is None or pezzo < prossimo:
            continue  # nessuno scatto in questo pezzo (era l'ultimo)
        if fermati is not None and fermati(valori, sc.cb["status"]):
            break
        giri += 1
        if giri > MAX_SCATTI:
            raise TempoNonValido(f"Troppo tempo in una volta per {status_istanze.nome_di(p)}, che ha addosso un danno "
                                 f"o una cura a turno: fai passare il tempo in più volte (il risultato è lo stesso).")
        # Situazione ferma: se dopo un turno intero risorse e status sono identici, lo saranno anche nei turni
        # seguenti finché uno status non scade. Quei turni si saltano in un passo, sommando ciò che ognuno fa.
        ora = (tuple(sorted(valori.items())), sc.impronta())
        guadagni = {k: g["gain"] for k, g in regen.items()}
        scatti = {k: (x["scatti"], x["hp"]) for k, x in sc.totali.items()}
        if visto is not None and visto[0] == t - turno and visto[1] == ora:
            durata = sc.durata_minima()
            n = min((secondi - t) // turno, (durata - 1) // turno if durata is not None else secondi)
            if n > 0:
                for k, g in regen.items():
                    g["gain"] += n * (g["gain"] - visto[2].get(k, 0))
                for k, x in sc.totali.items():
                    x["scatti"] += n * (x["scatti"] - visto[3].get(k, (0, 0))[0])
                    x["hp"] += n * (x["hp"] - visto[3].get(k, (0, 0))[1])
                sc.salta(n * turno)
                t += n * turno
                visto = None
                continue
        if visto is None or visto[0] <= t - turno:
            visto = (t, ora, guadagni, scatti)
    cambiati = {k: v for k, v in valori.items() if v != partenza.get(k)}
    if cambiati:
        risorse.scrivi(p, cambiati, ri)
    return {"rigenerazione": {k: {**g, "gain": rules.clean(g["gain"])} for k, g in regen.items()},
            "durata_status": sc.salva(), "secondi": t, "caduto_s": caduto}


# D719: chi reagisce dopo che il tempo è passato per un portatore e i suoi esiti sono scritti: `fn(db, portatore, secondi, esito,
# caduto)`, con `caduto` = dopo quanti secondi è arrivato a zero punti vita, o None
DOPO: list[Callable] = []


def registra(nome: str, fn: Callable) -> None:
    """Aggiunge una reazione al tempo (es. la durata degli status, passo 6)."""
    if any(n == nome for n, _ in REAZIONI):
        raise ValueError(f"Reazione già registrata: {nome}.")
    REAZIONI.append((nome, fn))


# ---------------------------------------------------------------- l'orologio della campagna (D261)

# D269: lo zero dell'orologio è l'apertura dell'MMO nella finzione; la campagna di esempio parte dal giorno 100.
# Quella di un server nuovo parte da zero: è un dato di `app/seme/mondo.json` (D726)
ORA_DI_PARTENZA = 100 * 86400
# il più grande valore a cui il Master regola l'orologio: mille anni di gioco
ORA_MAX = 1000 * 366 * 86400

# Chi reagisce all'orologio: (nome, funzione `fn(db, ora)`), dopo ogni movimento, in avanti o indietro
OROLOGIO: list[tuple[str, Callable]] = []
# le reazioni che vogliono anche l'ora di prima (D385: un evento che comincia o smette di durare)
_CON_PRIMA: set[str] = set()


def registra_orologio(nome: str, fn: Callable, *, prima: bool = False) -> None:
    """Aggiunge una reazione all'orologio della campagna: `fn(db, ora)` dopo ogni movimento; con `prima`,
    `fn(db, ora, prima)` (l'ora da cui si è mosso)."""
    if any(n == nome for n, _ in OROLOGIO):
        raise ValueError(f"Reazione all'orologio già registrata: {nome}.")
    OROLOGIO.append((nome, fn))
    if prima:
        _CON_PRIMA.add(nome)


def _reazioni_orologio() -> list[tuple[str, Callable]]:
    from . import eventi, missioni  # noqa: F401  import locale: caricandosi si registrano (D248, D261, D385)
    return OROLOGIO


def _campagna(db: Session) -> Campaign | None:
    return db.scalar(select(Campaign).order_by(Campaign.id))


def avanza_orologio(db: Session, secondi: int) -> int:
    """**L'orologio della campagna avanza di `secondi`** (D261), e chi ne dipende reagisce (le scadenze dei finali:
    si valutano ogni volta che l'orologio si muove). Lo chiama solo chi tiene il tempo del tavolo (vedi sopra), e il
    Master può scegliere di non muoverlo (D268); non salva. Ritorna l'ora nuova."""
    if isinstance(secondi, bool) or not isinstance(secondi, int) or secondi <= 0:
        raise TempoNonValido("L'orologio avanza di un numero intero di secondi maggiore di zero.")
    c = _campagna(db)
    if c is None:
        return 0
    return _sposta(db, c, int(c.ora_gioco or 0) + secondi)


def _sposta(db: Session, c: Campaign, ora: int, segue: bool = False) -> int:
    from . import presenti  # import locale: presenti legge l'orologio da qui
    prima = int(c.ora_gioco or 0)
    presenti.assicura_tutti(db)  # D469: chi non vive questo tempo resta dov'era
    c.ora_gioco = ora
    db.flush()
    if segue:  # D269, D468: una correzione dell'ora; i presenti all'ora del mondo la seguono
        presenti.segui_orologio(db, prima, ora)
    presenti.mondo_indietro(db, prima, ora)
    for nome, fn in _reazioni_orologio():
        if nome in _CON_PRIMA:
            fn(db, ora, prima)
        else:
            fn(db, ora)
    return ora


def imposta_orologio(db: Session, ora: int, *, segue: bool = False) -> int:
    """**L'orologio della campagna va a `ora`** (D269: lo regola il Master; D270: «Annulla» di uno scontro lo riporta
    indietro), in avanti o indietro, e chi ne dipende reagisce come a ogni movimento: le reazioni dicono come stanno
    le cose a quell'ora (un finale la cui scadenza è passata è scaduto, uno la cui scadenza torna nel futuro è di nuovo
    aperto: app/missioni.py). `segue` (D468): la regola il Master, e i presenti dei PG che erano all'ora del mondo la
    seguono; «Annulla» no (riporta indietro da sé i presenti di chi era nello scontro). Non salva. Ritorna l'ora
    nuova."""
    if isinstance(ora, bool) or not isinstance(ora, int) or ora < 0 or ora > ORA_MAX:
        raise TempoNonValido(f"L'ora della campagna è un numero intero di secondi fra 0 e {ORA_MAX}.")
    c = _campagna(db)
    if c is None:
        return 0
    return _sposta(db, c, ora, segue)


def calendario(db: Session, secondi: int) -> dict:
    """**Il punto del calendario** (D261, D380): l'ora `secondi` dell'orologio letta da ogni calendario della
    campagna, {secondi, testo (del principale), date: [una per calendario]} (app/calendari.py, `leggi`). Chi mostra
    un'ora (le scadenze, la plancia) passa da qui o dalla funzione gemella dello schermo; nessuno calcola date per
    conto suo."""
    from . import calendari
    return calendari.leggi(db, secondi)


def avanza_tempo(db: Session, portatori: list[Character | Npc | CreaturaIstanza], secondi: int,
                 contesto_id: int, *, muove_presente: bool = True, fermati: Fermati | None = None,
                 accanto: int | None = None) -> list[dict]:
    """Fa passare `secondi` per i portatori dati (PG, PNG ed esemplari di creature, D15, D29), che in quel tempo fanno ciò che dice il contesto. È l'unico punto in
    cui il tempo passa. Non salva: chi chiama conferma la transazione.
    Ritorna, per ogni portatore, {portatore, <nome reazione>: esito}. L'esito di `durata_status` è
    {scaduti, rimasti, scatti, a_terra}: `scatti` dice quali status hanno agito e di quanto hanno cambiato gli HP
    (D48).
    **Il presente** (D469): i PG fra i portatori vivono questo tempo e il loro presente avanza di altrettanto; un PG
    fermo nel tempo (D471) non lo vive (non è fra gli esiti). `muove_presente` falso: il
    turno sulla plancia di un PG, dentro il round che l'orologio del tavolo conta (routers/combat.py).
    **Fermarsi prima (D703)**: con `fermati`, per un portatore solo, il tempo si ferma al primo danno o cura a turno
    dopo cui è vero, e quello che resta non passa. Allora l'esito ha anche `secondi`: quanti ne sono passati davvero.
    **Accanto a un PG** (D711): `accanto` = il presente a cui è arrivato il PG con cui questi portatori (un pet, un PNG) hanno
    vissuto il tempo: hanno vissuto fino a lì, non fino all'orologio."""
    if fermati is not None and len(portatori) != 1:
        raise TempoNonValido("Il tempo si ferma a uno scatto solo per un portatore alla volta.")
    if isinstance(secondi, bool) or not isinstance(secondi, int) or secondi <= 0:
        raise TempoNonValido("La durata è un numero intero di secondi maggiore di zero.")
    ctx = db.get(Contesto, contesto_id) if contesto_id is not None else None
    if ctx is None:
        raise TempoNonValido("Contesto sconosciuto.")
    from . import presenti  # import locale: presenti legge l'orologio da qui
    pgs = [p for p in portatori if isinstance(p, Character)]
    if muove_presente and pgs:
        fe = presenti.fermi(db)
        portatori = [p for p in portatori if not (isinstance(p, Character) and p.id in fe)]
        pgs = [p for p in pgs if p.id not in fe]
    # D388: chi è rimasto indietro vive prima il tempo che gli manca (riposando), poi questo; e lo ha vissuto
    adesso = ora_di_gioco(db)
    for p in portatori:
        if accanto is None:
            vivi(db, p)
        riga = _riga(db, p)
        if riga is not None:  # D561-T: com'era prima di vivere questo tempo, per chi è indietro
            istantanee.seme(db, p, riga.ora, max(riga.ora, adesso) + secondi if accanto is None else max(riga.ora, accanto))
    from . import fonti_mondo  # D515: chi vive questo tempo è nell'attività, e il contesto concede (se lo dice)
    with fonti_mondo.in_attivita(db, portatori, contesto_id):
        out = _avanza(db, portatori, secondi, contesto_id, fermati)
    if fermati is not None and out:
        secondi = out[0]["secondi"]
    for p in portatori:
        riga = _riga(db, p)
        if riga is not None:
            riga.ora = max(riga.ora, adesso) + secondi if accanto is None else max(riga.ora, accanto)
            _visti(db)[_chiave(p)] = None  # da rileggere: l'orologio di chi chiama si muove dopo
    if muove_presente and pgs:
        presenti.avanza(db, pgs, secondi)
        presenti.controlla_scarto(db)  # D471: oltre lo scarto massimo, il fermo arriva da sé
    return out


def vissuto_altrove(db: Session, p: Character | Npc | CreaturaIstanza, secondi: int, *, accanto: int | None = None) -> None:
    """**Un portatore ha vissuto `secondi` senza `avanza_tempo`** (D706: il combattimento di una routine, dove i turni li fa passare il
    motore): quel tempo non si rivive. Il presente di un PG lo fa avanzare chi chiama. `accanto`: come in `avanza_tempo`."""
    riga = _riga(db, p)
    if riga is not None:
        riga.ora = max(riga.ora, ora_di_gioco(db)) + secondi if accanto is None else max(riga.ora, accanto)
        _visti(db)[_chiave(p)] = None


def _avanza(db: Session, portatori: list, secondi: int, contesto_id: int, fermati: Fermati | None = None) -> list[dict]:
    out = []
    for p in portatori:
        testimoni.segue(db, p)  # D717: chi lo segue lo ricorda com'era prima, e com'è dopo se lo segue ancora
        intreccio = _con_scatti(db, p, secondi, contesto_id, fermati) or {}
        passati = intreccio.get("secondi", secondi)
        esito: dict = {"portatore": p, **({"secondi": passati} if fermati is not None else {})}
        for nome, fn in REAZIONI:
            esito[nome] = intreccio[nome] if nome in intreccio else fn(p, serialize.bearer_input(p), passati, contesto_id)
        for fn in DOPO:
            fn(db, p, passati, esito, intreccio.get("caduto_s"))
        testimoni.segue(db, p)
        out.append(esito)
    return out


# ---------------------------------------------------------------- il tempo pigro (D205, D379, D388)

_VISTI = "tempo.vissuti"
_SCONTRO = "tempo.scontro"
_LETTORE = "tempo.lettore"


def _visti(db: Session) -> dict:
    """{(tipo, id): ora a cui il portatore è già stato messo in pari in questa transazione}: chi legge spesso lo
    stesso portatore (la scheda lo legge più volte) non rifà il conto."""
    return db.info.setdefault(_VISTI, {})


@event.listens_for(Session, "after_transaction_end")
def _dimentica(session: Session, _transazione) -> None:
    session.info.pop(_VISTI, None)
    session.info.pop(_SCONTRO, None)
    session.info.pop(_LETTORE, None)


def leggi_al(db: Session, ora: int | None) -> None:
    """D468: chi legge PNG ed esemplari in questa transazione è a questo presente (il PG che agisce): vivono fino a
    lì. None = l'orologio (il Master)."""
    if ora is None:
        db.info.pop(_LETTORE, None)
    else:
        db.info[_LETTORE] = int(ora)


@contextmanager
def leggendo_al(db: Session, ora: int):
    """Come `leggi_al`, finché dura: poi chi legge torna al presente di prima."""
    prima = db.info.get(_LETTORE)
    leggi_al(db, ora)
    try:
        yield
    finally:
        leggi_al(db, prima)


def adesso_di(db: Session) -> int:
    """Il presente di chi legge (`leggi_al`), oppure l'orologio della campagna."""
    ora = db.info.get(_LETTORE)
    return int(ora) if ora is not None else ora_di_gioco(db)


def _chiave(p) -> tuple[str, int]:
    return (type(p).__name__, p.id)


def _riga(db: Session, p) -> TempoVissuto | None:
    """La riga del tempo vissuto di un PNG o di un esemplare (None per un PG, o se il portatore non è ancora scritto)."""
    if not isinstance(p, (Npc, CreaturaIstanza)) or p.id is None:
        return None
    riga = db.scalar(select(TempoVissuto).where(TempoVissuto.portatore_id == p.portatore_id))
    if riga is None:  # un portatore di prima che si contasse (non dovrebbe esserci): vive da adesso
        riga = TempoVissuto(portatore_id=p.portatore_id, ora=ora_di_gioco(db))
        db.add(riga)
    return riga


def vivi(db: Session, p) -> dict | None:
    """**Il tempo pigro** (vedi il modulo): se l'orologio è più avanti di dove il PNG o l'esemplare ha vissuto, gli fa
    vivere il tempo che manca nel contesto del riposo, e ora ha vissuto fino ad adesso. Un esemplare morto non vive
    (ha vissuto lo stesso: da morto). Senza contesto del riposo resta indietro finché il Master non ne indica uno.
    Ritorna l'esito di `avanza_tempo` per lui, o None se non c'era niente da vivere. Non salva.
    D468: vive fino al presente di chi lo legge (`adesso_di`)."""
    p = PT.corpo(p)  # D590: il tempo lo vive il corpo
    if not isinstance(p, (Npc, CreaturaIstanza)) or p.id is None:
        return None
    ora = adesso_di(db)
    visti = _visti(db)
    if visti.get(_chiave(p)) == ora:
        return None
    visti[_chiave(p)] = ora  # prima del conto: il conto rilegge il portatore
    riga = _riga(db, p)
    if riga.ora >= ora:
        return None
    if (isinstance(p, CreaturaIstanza) and not p.viva) or _combatte(db, p):
        # un morto ha vissuto da morto; chi è nello scontro aperto vive i turni dello scontro, non un riposo
        istantanee.seme(db, p, riga.ora, ora)  # D561-T: lo stato non cambia, ma l'intervallo resta senza buchi
        riga.ora = ora
        return None
    riposo = risorse.contesto_riposo(db)
    if riposo is None:
        return None
    manca = ora - riga.ora
    istantanee.seme(db, p, riga.ora, ora)  # D561-T: il seme, prima che viva oltre la frontiera
    riga.ora = ora
    return _avanza(db, [p], manca, riposo["id"])[0]


def leggi_a(db: Session, p, ora: int) -> dict:
    """**Un PNG o un esemplare com'era all'ora `ora`** (D561-T; studio del tempo asincrono §9), per chi è indietro (e
    per il Master, a qualunque ora sopra la frontiera: D561). Se la sua marca è già oltre `ora`, si parte dalla copia
    che vale a quell'ora (`istantanee.di_ora`); altrimenti dal portatore vero. In un punto di salvataggio la partenza
    si rimette sulle righe, il tempo pigro la fa vivere fino a `ora`, si fotografa e si annulla: lo stato vero non cambia
    e non nasce nessuna copia.
    Ritorna {ora, fonte: "vera" | "copia" | "buco", da, a, stato (`istantanee.fotografa`)}. «buco»: la marca è oltre
    `ora` e nessuna copia la copre (prima della revisione 0142, o una marca spostata senza seme): si legge il portatore
    vero com'è, senza tempo pigro."""
    if not isinstance(p, (Npc, CreaturaIstanza)) or p.id is None:
        raise TempoNonValido("Si legge a un'ora solo un PNG o un esemplare.")
    marca = int(_riga(db, p).ora)
    copia = istantanee.di_ora(db, p.portatore_id, ora) if ora < marca else None
    fonte = "vera" if ora >= marca else "copia" if copia is not None else "buco"
    lettore, visti = db.info.get(_LETTORE), dict(_visti(db))
    da, a = (copia.da, copia.a) if copia is not None else (None, None)
    sp = db.begin_nested()
    db.info[istantanee.IN_LETTURA] = True
    try:
        if copia is not None:
            istantanee.rimetti(db, p, copia)
        if fonte != "buco":
            _visti(db).pop(_chiave(p), None)
            leggi_al(db, ora)
            vivi(db, p)
        stato = istantanee.fotografa(db, p)
    finally:
        sp.rollback()
        db.info.pop(istantanee.IN_LETTURA, None)
        leggi_al(db, lettore)
        db.info[_VISTI] = visti
        db.expire_all()
        memo.dimentica(db)
    return {"ora": int(ora), "fonte": fonte, "da": da, "a": a, "stato": stato}


def _combatte(db: Session, p) -> bool:
    """Il portatore è un combattente dello scontro aperto? (uno stato letto una volta per transazione)"""
    from . import status_istanze as SI  # import locale: status_istanze legge `tempo`
    if _SCONTRO not in db.info:
        db.info[_SCONTRO] = SI.scontro_attivo(db)
    return SI.in_scontro(db.info[_SCONTRO], p) is not None


def ha_vissuto(db: Session, portatori: list, secondi: int = 0) -> list[int]:
    """D388: questi portatori hanno vissuto fino ad adesso in un altro modo (uno scontro: il motore ha fatto passare
    i loro turni). Chi li legge dopo non fa rivivere quel tempo. D469: i PG fra loro hanno vissuto `secondi` (i round
    dello scontro): il loro presente avanza di altrettanto, e solo il loro, anche se uno è fermo nel tempo (D483).
    Ritorna gli id dei PG il cui presente si è
    mosso (per «Annulla», D270)."""
    from . import presenti  # import locale: presenti legge l'orologio da qui
    ora = ora_di_gioco(db)
    for p in portatori:
        riga = _riga(db, p)
        if riga is not None:
            riga.ora = ora
            _visti(db)[_chiave(p)] = ora
    pgs = [p for p in portatori if isinstance(p, Character)]
    if secondi <= 0 or not pgs:
        return []
    # D483: il fermo non ferma uno scontro già aperto: chi combatte vive i round, fermo o no
    mossi = [p.id for p in presenti.avanza(db, pgs, secondi, anche_fermi=True)]
    presenti.controlla_scarto(db)
    return mossi


@event.listens_for(Session, "before_flush")
def _nasce(session: Session, _ctx, _istanze) -> None:
    """Un PNG o un esemplare nuovo ha vissuto fino all'ora di gioco a cui nasce. D468: un PG nuovo nasce con il suo
    presente all'ora di adesso (senza una campagna ancora, la riga nasce quando serve: `presenti.riga`)."""
    nuovi = [o for o in session.new if isinstance(o, (Npc, CreaturaIstanza, Character))]
    if not nuovi:
        return
    ora = ora_di_gioco(session)
    campagna = None
    for o in nuovi:
        if isinstance(o, Character):
            campagna = _campagna(session) is not None if campagna is None else campagna
            if campagna:
                session.add(TempoVissuto(portatore_id=o.portatore_id, ora=ora, in_conta=True))
            continue
        session.add(TempoVissuto(portatore_id=o.portatore_id, ora=ora))
