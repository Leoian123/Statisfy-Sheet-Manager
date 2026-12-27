"""**Gli inneschi: uno solo per tutti i sistemi** (D302, D358; scelte tecniche 4030, 4550–4569). Un innesco scatta a
un'ora dell'orologio della campagna (D261), una volta o ogni tanto («ogni 7 anni»), ed è di qualcuno per id:
un'organizzazione (un regno, una gilda, un party), un vassallaggio (il contratto, D306) o un PG. **L'effetto è
un'azione verso un'entità per id**: ogni sistema porta i suoi tipi di azione (`Azione`, registrati con
`nuova_azione`), non una sua tabella né le sue rotte. Oggi:
- `avviso` (qui): solo il testo e la missione da proporre (D302); registrato, va nella storia dei regni se è di
  un'organizzazione o di un vassallaggio;
- `dovuto` (app/regni.py): il contratto di un vassallaggio, la misura e quanto (D306); una proposta, nessun
  trasferimento;
- `reputazione` (app/reputazione.py): la reputazione del PG verso il bersaglio cambia di `delta` per scatto (D335);
- `evento` (app/eventi.py, D383): un evento del calendario, anche **del mondo** (senza proprietario) o **di un luogo**
  (D641: mentre dura concede ai luoghi, app/eventi_luoghi.py), con una durata;
  quando l'orologio ci passa sopra non succede niente, salvo che il Master chieda di essere avvisato (`avvisa`);
- `routine` (app/routine.py, D390): il blocco di una routine di un PG, con la sua durata; nel calendario la voce è
  «superata» quando in quel blocco prevale un'altra routine del PG (`Azione.stato`);
- `pagamento` (app/scadenze.py, D612): monete o oggetti passano da chi paga (`da`) a chi incassa (`a`), una volta per
  scatto; le parti sono un portatore, un luogo (la sua cassa) o il mondo, e `residuo` dice quanto resta in tutto.
Ogni innesco può essere `pubblico` (lo sanno tutti, D383) e può non avvisare (`avvisa` falso: scattato non è un
avviso e non c'è niente da registrare).
Una tabella (`innesco`), un motore (questo modulo), una rotta (`/api/inneschi`, routers/inneschi.py); le viste dei
regni e della reputazione la filtrano. Le missioni usano solo il nucleo del tempo (`rimasti`, scadenze dei finali).

**Il nucleo del tempo**, funzioni pure:
- `rimasti(ora, adesso)`: quanto manca a un'ora (0 se è passata; None senza ora). Lo usano le scadenze dei finali
  delle missioni (D248) e i mandati dei seggi (D300).
- `scatti(prossima, ogni, adesso)`: quante volte un innesco è scattato fino a adesso (una volta sola se non ricorre).
- `dopo(prossima, ogni, adesso)`: la prossima ora dopo averli registrati (None: l'innesco non ricorre più).

Un innesco scattato è un **avviso** che si calcola in lettura dallo stato (come gli avvisi delle missioni, scelta
3866): nessuna reazione all'orologio e nessuna riga da scrivere quando l'orologio si muove. Così l'orologio che torna
indietro (D269, D270) rimette le cose come stavano a quell'ora senza annullare niente. Il Master lo **registra**
(`registra`): l'azione fa il suo effetto una volta per scatto e la prossima ora va oltre adesso (un innesco che non
ricorre finisce). «Il tempo passa» dice quali inneschi sono scattati in quel passo (`nuovi_scatti`)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo
from . import memo
from . import portatore as PT
from .accesso import per_id
from .models import Character, Dio, Innesco, Missione, Npc, Oggetto, Possedimento, Regno, Vassallaggio

# quante ricorrenze si contano al più in un solo avviso: oltre, l'avviso dice «almeno»
SCATTI_MAX = 10_000


def rimasti(ora: int | None, adesso: int) -> int | None:
    """Quanti secondi di gioco mancano a `ora` (0 se è già passata); None senza ora."""
    return None if ora is None else max(0, int(ora) - int(adesso))


def passata(ora: int | None, adesso: int) -> bool:
    """L'ora è arrivata (o passata)."""
    return ora is not None and int(ora) <= int(adesso)


def fine(inizio: int | None, durata: int | None) -> int | None:
    """L'ora in cui finisce qualcosa che dura `durata` secondi da `inizio`; None se non finisce (a vita, senza
    scadenza) o non è cominciato."""
    return None if inizio is None or durata is None else int(inizio) + int(durata)


def scatti(prossima: int, ogni: int | None, adesso: int) -> int:
    """Quante volte l'innesco è scattato fino a `adesso`: 0 se `prossima` è nel futuro; 1 se non ricorre; altrimenti
    una volta all'ora `prossima` e una ogni `ogni` secondi dopo (al più `SCATTI_MAX`)."""
    if not passata(prossima, adesso):
        return 0
    if not ogni:
        return 1
    return min(SCATTI_MAX, 1 + (int(adesso) - int(prossima)) // int(ogni))


def dopo(prossima: int, ogni: int | None, adesso: int) -> int | None:
    """La prossima ora dell'innesco dopo aver registrato gli scatti fino a `adesso`; None se non ricorre (è finito)."""
    n = scatti(prossima, ogni, adesso)
    if not ogni:
        return prossima if n == 0 else None
    return int(prossima) + n * int(ogni)


def dura_a(i: Innesco, ora: int) -> bool:
    """**L'evento dura all'ora `ora`?** Una volta comincia a `prossima_ora` (le ricorrenze ogni `ogni_s`) e dura
    `durata_s`; senza durata non dura mai (è un istante). Le ricorrenze sono quelle del calendario, da `prossima_ora`
    in avanti; per un evento che avvisa anche quella appena prima (registrarlo sposta `prossima_ora` oltre adesso, ma
    la volta registrata dura ancora). Un evento fermo non dura, tranne uno che non ricorre e avvisa: registrato si
    ferma, ma la sua volta dura ancora."""
    d = i.durata_s or 0
    if d <= 0:
        return False
    p = int(i.prossima_ora)
    if not i.ogni_s:
        return (bool(i.attivo) or bool(i.avvisa)) and p <= ora < p + d
    if not i.attivo:
        return False
    k = (int(ora) - p) // int(i.ogni_s)
    if k < (-1 if i.avvisa else 0):
        return False
    return ora < p + k * int(i.ogni_s) + d


# ---------------------------------------------------------------- la tabella unica (D358)

TESTO_MAX = 500
VALORE_MAX = 1_000_000
# chi possiede un innesco: {tipo come lo dicono le rotte: colonna}; «mondo» = nessuno (D383: un evento del mondo);
# «luogo» = un possedimento (D641: un evento di un luogo)
PROPRIETARI = {"organizzazione": "regno_id", "vassallaggio": "vassallaggio_id", "pg": "pg_id",
               "luogo": "possedimento_id", "mondo": None}
MONDO = "mondo"
# il bersaglio di un'azione, per id: {tipo: (colonna, modello)}; «regno» e «gruppo» valgono «organizzazione»
BERSAGLI = {"npc": ("bersaglio_npc_id", Npc), "dio": ("bersaglio_dio_id", Dio),
            "organizzazione": ("bersaglio_regno_id", Regno)}
# i dati di un'azione (oltre a quando scatta, il testo e la missione da proporre)
DATI = ("bersaglio", "delta", "misura_id", "percentuale", "quantita", "durata_s", "da", "a", "oggetto_id", "residuo")
# le parti di un pagamento (D612, D627): un portatore per tipo e id, oppure un luogo (la sua cassa); vuoto = il mondo
LUOGO = "luogo"
PARTI = (*PT.TIPI, LUOGO)
LATI = ("da", "a")


class InnescoNonValido(ValueError):
    pass


class InnescoConflitto(InnescoNonValido):
    """Si può fare, ma non adesso (un innesco non ancora scattato, un vassallaggio rotto): 409."""


@dataclass(frozen=True)
class Azione:
    """**Un tipo di azione** (D358): che cosa fa un innesco quando il Master lo registra. `proprietari`: di chi può
    essere (chiavi di `PROPRIETARI`); `dati`: quali dati di `DATI` usa (gli altri restano vuoti); `valida(db, i)`
    rifiuta dati incompleti; `avviso(db, i, scatti)` è il testo dell'avviso; `registra(db, i, scatti, nota)` fa
    l'effetto e ritorna l'esito (chiavi che si aggiungono alla risposta di `registra`); `extra(db, i, scatti)`
    aggiunge alla risposta ciò che l'azione calcola (il dovuto). `avvisa`: se un innesco nuovo di questa azione avvisa
    il Master quando scatta, se chi lo crea non lo dice (D383: un evento no); `genere`: il genere delle sue voci nel
    calendario."""
    nome: str
    proprietari: tuple[str, ...]
    dati: tuple[str, ...]
    valida: Callable[[Session, Innesco], None]
    avviso: Callable[[Session, Innesco, int], str]
    registra: Callable[[Session, Innesco, int, str], dict]
    extra: Callable[[Session, Innesco, int], dict] | None = None
    avvisa: bool = True
    genere: str = "innesco"
    # D385: per un'azione i cui inneschi concedono (un evento): chi ne ha le concessioni adesso. Cambiare o togliere
    # l'innesco riallinea loro e chi le ha dopo (le abilità concesse hanno un'istanza: app/concessioni.py `allinea`)
    chi_tocca: Callable[[Session, Innesco], list] | None = None
    # D390: lo stato di una sua voce del calendario all'ora data (una routine superata da un'altra), se l'azione lo dice
    stato: Callable[[Session, Innesco, int], str] | None = None
    # D695: gli intervalli che il calendario racconta già, a chi guarda, con un esito (un blocco di routine vissuto)
    vissuti: Callable[[Session, Innesco, Any, Any], list[tuple[int, int]]] | None = None
    # D617, D627: l'adesso a cui scatta, se l'azione ne ha uno suo (il presente del PG che paga); vuoto = come gli altri
    adesso: Callable[[Session, Innesco], int | None] | None = None


AZIONI: dict[str, Azione] = {}


def nuova_azione(a: Azione) -> Azione:
    """Un sistema porta il suo tipo di azione (all'import del suo modulo)."""
    AZIONI[a.nome] = a
    return a


def azioni() -> dict[str, Azione]:
    """I tipi di azione, con quelli dei sistemi che li portano (import locali: i sistemi usano questo modulo).
    Il pagamento (`app/scadenze.py`) si registra quando l'applicazione monta le sue rotte (`routers/inneschi.py`,
    `routers/economia.py`): importarlo da qui allargherebbe il ciclo degli import (scelta 5911)."""
    from . import eventi, regni, reputazione, routine  # noqa: F401
    return AZIONI


def _azione(nome) -> Azione:
    a = azioni().get(nome)
    if a is None:
        raise InnescoNonValido(f"Azione sconosciuta: un innesco fa una fra {', '.join(sorted(AZIONI))}.")
    return a


def _adesso(db: Session) -> int:
    from . import tempo  # import locale: il tempo usa molti moduli
    return tempo.ora_di_gioco(db)


def adesso_di(db: Session, i: Innesco, adesso: int | None = None) -> int:
    """**L'adesso di un innesco** (D472): quello di un PG scatta al presente del PG (app/presenti.py); gli altri
    all'adesso dato o all'orologio della campagna. Se tutti i presenti sono l'orologio, è lo stesso. Un'azione può
    avere il suo (`Azione.adesso`: un pagamento scatta al presente del PG che paga, D617)."""
    a = azioni().get(i.azione)
    if a is not None and a.adesso is not None:
        p = a.adesso(db, i)
        if p is not None:
            return p
    if i.pg_id is not None:
        from . import presenti  # import locale: presenti usa il tempo
        p = presenti.presente_di_id(db, i.pg_id)
        if p is not None:
            return p
    return _adesso(db) if adesso is None else adesso


def _intero(v, cosa: str, *, minimo: int = 0) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or v < minimo:
        raise InnescoNonValido(cosa)
    return v


def _ogni(o) -> int | None:
    if o is None:
        return None
    return _intero(o, "La ricorrenza è un numero intero di secondi maggiore di zero (vuota = una volta).", minimo=1)


def _testo(t) -> str:
    t = " ".join(str(t or "").split())
    if len(t) > TESTO_MAX:
        raise InnescoNonValido(f"Il testo: massimo {TESTO_MAX} caratteri.")
    return t


def proprietario(i: Innesco) -> tuple[str, int | None]:
    """(tipo, id) di chi possiede l'innesco; («mondo», None) per un evento del mondo (D383)."""
    return next(((t, getattr(i, c)) for t, c in PROPRIETARI.items() if c and getattr(i, c) is not None),
                (MONDO, None))


def _proprietario_valido(db: Session, tipo: str, pid) -> None:
    if tipo == MONDO:
        return
    if tipo == "organizzazione":
        if per_id(db, Regno, pid) is None:
            raise InnescoNonValido("Organizzazione non trovata.")
    elif tipo == "vassallaggio":
        v = per_id(db, Vassallaggio, pid)
        if v is None:
            raise InnescoNonValido("Vassallaggio non trovato.")
        if v.all_ora is not None:
            raise InnescoConflitto("Il vassallaggio è rotto: il suo contratto non ricorre più.")
    elif tipo == LUOGO:
        if per_id(db, Possedimento, pid) is None:
            raise InnescoNonValido("Luogo non trovato.")
    elif per_id(db, Character, pid) is None:
        raise InnescoNonValido("Personaggio non trovato.")


def bersaglio(i: Innesco) -> tuple[str, int] | tuple[None, None]:
    """(tipo, id) del bersaglio dell'azione, o (None, None)."""
    return next(((t, getattr(i, c)) for t, (c, _m) in BERSAGLI.items() if getattr(i, c) is not None), (None, None))


def _imposta_bersaglio(db: Session, i: Innesco, b) -> None:
    for c, _m in BERSAGLI.values():
        setattr(i, c, None)
    if b is None:
        return
    tipo, bid = (b.get("tipo"), b.get("id")) if isinstance(b, dict) else (None, None)
    tipo = "organizzazione" if tipo in ("regno", "gruppo") else tipo
    if tipo not in BERSAGLI:
        raise InnescoNonValido("Il bersaglio è un PNG (npc), un dio o un'organizzazione.")
    col, modello = BERSAGLI[tipo]
    x = per_id(db, modello, bid)
    if x is None:
        raise InnescoNonValido(f"Bersaglio non trovato: {tipo} {bid}.")
    setattr(i, col, x.id if isinstance(x, Npc) else x.voce_id)


def parte(db: Session, i: Innesco, lato: str) -> tuple[str, int] | tuple[None, None]:
    """(tipo, id) di chi paga (`da`) o di chi incassa (`a`): un portatore con il suo tipo, o («luogo», id); (None,
    None) = il mondo."""
    pid, lid = getattr(i, f"{lato}_portatore_id"), getattr(i, f"{lato}_possedimento_id")
    if lid is not None:
        return LUOGO, lid
    x = PT.entita(db, pid)
    return (PT.tipo_di(x), x.id) if x is not None else (None, None)


def _imposta_parte(db: Session, i: Innesco, lato: str, b) -> None:
    setattr(i, f"{lato}_portatore_id", None)
    setattr(i, f"{lato}_possedimento_id", None)
    if b is None:
        return
    tipo, bid = (b.get("tipo"), b.get("id")) if isinstance(b, dict) else (None, None)
    if tipo == LUOGO:
        x = per_id(db, Possedimento, bid)
        if x is None:
            raise InnescoNonValido(f"Luogo non trovato: {bid}.")
        setattr(i, f"{lato}_possedimento_id", x.id)
        return
    x = PT.prendi(db, tipo, bid)
    if x is None:
        raise InnescoNonValido("Chi paga e chi incassa sono un PG (pg), un PNG (npc), un esemplare (creatura) o un "
                               "luogo con la sua cassa (luogo); vuoto = il mondo.")
    setattr(i, f"{lato}_portatore_id", x.portatore_id)


def nome_entita(db: Session, tipo: str | None, eid) -> str:
    """Il nome di chi possiede un innesco o del bersaglio, per id; "" se non c'è. Letto una volta per sessione finché
    nessuno scrive (app/memo.py): un elenco lo chiede per ogni innesco, e molti hanno lo stesso proprietario."""
    if tipo == MONDO:
        return "il mondo"
    if eid is None:
        return ""
    return memo.di_sessione(db, ("inneschi_nome_entita", tipo, eid), lambda: _nome_entita(db, tipo, eid), copia=False)


def _nome_entita(db: Session, tipo: str | None, eid) -> str:
    if tipo == "pg":
        c = db.get(Character, eid)
        return c.name if c else ""
    if tipo == "npc":
        n = db.get(Npc, eid)
        return n.name if n else ""
    if tipo == "vassallaggio":
        from . import regni  # import locale: i regni usano questo modulo
        return regni.nome_vassallaggio(db, eid)
    if tipo == LUOGO:
        x = db.get(Possedimento, eid)
        return x.nome if x else ""
    if tipo in PT.TIPI:
        x = PT.prendi(db, tipo, eid)
        return x.name if x else ""
    return catalogo.nome(db, eid) or ""


def _imposta(db: Session, i: Innesco, a: Azione, campi: dict) -> None:
    """I campi comuni e i dati dell'azione; un dato che l'azione non usa è rifiutato."""
    for k in DATI:
        if k in campi and k not in a.dati and campi[k] is not None:
            raise InnescoNonValido(f"L'azione «{a.nome}» non usa «{k}».")
    if "testo" in campi:
        i.testo = _testo(campi["testo"])
    if "ogni_s" in campi:
        i.ogni_s = _ogni(campi["ogni_s"])
    if "prossima_ora" in campi and campi["prossima_ora"] is not None:
        i.prossima_ora = _intero(campi["prossima_ora"], "L'ora di un innesco è un numero intero di secondi di gioco.")
    if "attivo" in campi and campi["attivo"] is not None:
        i.attivo = bool(campi["attivo"])
    if "missione_id" in campi:
        if campi["missione_id"] is not None and per_id(db, Missione, campi["missione_id"]) is None:
            raise InnescoNonValido("Missione non trovata.")
        i.missione_id = campi["missione_id"]
    if "bersaglio" in campi:
        _imposta_bersaglio(db, i, campi["bersaglio"])
    if "delta" in campi:
        d = campi["delta"]
        if d is not None and (isinstance(d, bool) or not isinstance(d, int) or d == 0 or abs(d) > VALORE_MAX):
            raise InnescoNonValido("Il cambio è un intero diverso da zero.")
        i.delta = d
    for k in ("misura_id", "percentuale", "quantita", "residuo"):
        if k in campi:
            setattr(i, k, campi[k])
    for lato in LATI:
        if lato in campi:
            _imposta_parte(db, i, lato, campi[lato])
    if "oggetto_id" in campi:
        if campi["oggetto_id"] is not None and per_id(db, Oggetto, campi["oggetto_id"]) is None:
            raise InnescoNonValido("Oggetto non trovato.")
        i.oggetto_id = campi["oggetto_id"]
    if "durata_s" in campi:
        d = campi["durata_s"]
        i.durata_s = None if d is None else _intero(d, "La durata è un numero intero di secondi maggiore di zero.",
                                                    minimo=1)
    for k in ("pubblico", "avvisa"):
        if k in campi and campi[k] is not None:
            setattr(i, k, bool(campi[k]))
    a.valida(db, i)


def crea(db: Session, *, azione: str, proprietario: dict, testo: str = "", prossima_ora=None, tra_s=None,
         ogni_s=None, missione_id=None, pubblico=None, avvisa=None, **dati) -> Innesco:
    """**Un innesco nuovo** (D358): l'azione, chi lo possiede ({tipo: organizzazione | vassallaggio | pg | mondo, id};
    il mondo senza id, D383), quando scatta (`prossima_ora`, oppure fra `tra_s` secondi da adesso; senza nessuno dei
    due, alla prima ricorrenza da adesso), ogni quanto, il testo, la missione da proporre, se è pubblico, se avvisa il
    Master (senza dirlo: come vuole l'azione) e i dati dell'azione."""
    a = _azione(azione)
    proprietario = proprietario or {}
    tipo = proprietario.get("tipo")
    tipo = "organizzazione" if tipo in ("regno", "gruppo") else tipo
    if tipo not in PROPRIETARI:
        raise InnescoNonValido("Un innesco è di un'organizzazione, di un vassallaggio, di un PG, di un luogo o del "
                               "mondo.")
    if tipo not in a.proprietari:
        raise InnescoNonValido(f"Un innesco «{a.nome}» è di: {', '.join(a.proprietari)}.")
    pid = None if tipo == MONDO else proprietario.get("id")
    _proprietario_valido(db, tipo, pid)
    ogni = _ogni(ogni_s)
    if prossima_ora is None:
        if tra_s is None and ogni is None:
            raise InnescoNonValido("Quando scatta: un'ora, fra quanti secondi, o una ricorrenza.")
        prossima_ora = _adesso(db) + _intero(tra_s if tra_s is not None else ogni, "Fra quanti secondi: un intero.")
    i = Innesco(azione=a.nome, attivo=True, prossima_ora=0, testo="",
                **({PROPRIETARI[tipo]: pid} if PROPRIETARI[tipo] else {}))
    _imposta(db, i, a, {"testo": testo, "prossima_ora": prossima_ora, "ogni_s": ogni, "missione_id": missione_id,
                        "pubblico": bool(pubblico), "avvisa": a.avvisa if avvisa is None else avvisa,
                        **{k: dati.get(k) for k in DATI}})
    db.add(i)
    db.flush()
    return i


def innesco(db: Session, iid) -> Innesco:
    i = per_id(db, Innesco, iid)
    if i is None:
        raise InnescoNonValido("Innesco non trovato.")
    return i


def _chi(db: Session, a: Azione, i: Innesco) -> list:
    return list(a.chi_tocca(db, i)) if a.chi_tocca is not None else []


# D641: chi sta sopra questo modulo e vuole (a) aggiungere qualcosa alla risposta degli inneschi di un'azione, o (b)
# sapere che un innesco sta per cambiare o sparire. (b) si chiama prima del cambio e ritorna, se serve, che cosa fare
# dopo: così il mercato rifà la pressione quando cambia un evento che tocca la taglia di un luogo.
_EXTRA: dict[str, list[Callable[[Session, Innesco], dict]]] = {}
_AL_CAMBIO: list[Callable[[Session, Innesco], Callable[[Session], None] | None]] = []


def aggiungi_extra(azione: str, fn: Callable[[Session, Innesco], dict]) -> None:
    if fn not in _EXTRA.setdefault(azione, []):
        _EXTRA[azione].append(fn)


def al_cambio(fn: Callable[[Session, Innesco], Callable[[Session], None] | None]) -> None:
    if fn not in _AL_CAMBIO:
        _AL_CAMBIO.append(fn)


def _prima_del_cambio(db: Session, i: Innesco) -> list[Callable[[Session], None]]:
    return [dopo for fn in _AL_CAMBIO if (dopo := fn(db, i)) is not None]


def _riallinea(db: Session, chi: list) -> None:
    from . import concessioni  # import locale: le concessioni non conoscono gli inneschi
    visti = set()
    for x in chi:
        k = (type(x).__name__, x.id)
        if k not in visti:
            visti.add(k)
            concessioni.allinea(db, x)


def modifica(db: Session, iid, **campi) -> Innesco:
    """Cambia i campi indicati (anche vuoti: `ogni_s` vuota = una volta). L'azione e chi lo possiede non cambiano.
    D385: ciò che l'innesco concede segue (chi lo aveva e chi lo ha dopo si riallineano)."""
    i = innesco(db, iid)
    a = _azione(i.azione)
    if campi.get("attivo") and i.vassallaggio_id is not None:
        _proprietario_valido(db, "vassallaggio", i.vassallaggio_id)
    prima = _chi(db, a, i)
    dopo = _prima_del_cambio(db, i)
    _imposta(db, i, a, campi)
    db.flush()
    _riallinea(db, prima + _chi(db, a, i))
    for fn in dopo:
        fn(db)
    return i


def elimina(db: Session, iid) -> None:
    i = innesco(db, iid)
    prima = _chi(db, _azione(i.azione), i)
    dopo = _prima_del_cambio(db, i)
    db.delete(i)
    db.flush()
    _riallinea(db, prima)
    for fn in dopo:
        fn(db)


def _archiviato(db: Session, i: Innesco) -> bool:
    """D304, D359: un'organizzazione archiviata (un regno sparito, un party sciolto) non dà avvisi."""
    if i.regno_id is None:
        return False
    r = db.get(Regno, i.regno_id)
    return r is not None and r.voce.stato == "archiviata"


def scattato(db: Session, i: Innesco, adesso: int) -> int:
    """Quante volte l'innesco è scattato e aspetta il Master (0 se è fermo, non avvisa o è di un'organizzazione
    archiviata). L'innesco di un PG legge il presente del PG (D472)."""
    if not i.attivo or not i.avvisa or _archiviato(db, i):
        return 0
    return scatti(i.prossima_ora, i.ogni_s, adesso_di(db, i, adesso))


def api(db: Session, i: Innesco, adesso: int | None = None) -> dict:
    """{id, azione, proprietario {tipo, id, nome}, regno_id, vassallaggio_id, pg {id, nome}, testo, prossima_ora,
    calendario, ogni_s, attivo, scattato, secondi_rimasti, missione {id, titolo}, bersaglio {tipo, id, nome}, delta,
    misura {id, nome}, percentuale, quantita, durata_s, pubblico, avvisa, dovuto, da {tipo, id, nome}, a, oggetto
    {id, nome}, residuo}: ciò che un'azione non usa è vuoto (`da` e `a` vuoti = il mondo, per un pagamento)."""
    from . import tempo  # import locale: il tempo usa molti moduli
    adesso = adesso_di(db, i, adesso)  # D472: quello di un PG, al suo presente
    a = _azione(i.azione)
    n = scattato(db, i, adesso)
    pt, pid = proprietario(i)
    bt, bid = bersaglio(i)
    m = db.get(Missione, i.missione_id) if i.missione_id else None
    out = {"id": i.id, "azione": i.azione, "proprietario": {"tipo": pt, "id": pid, "nome": nome_entita(db, pt, pid)},
           "regno_id": i.regno_id, "vassallaggio_id": i.vassallaggio_id,
           "pg": {"id": i.pg_id, "nome": nome_entita(db, "pg", i.pg_id)} if i.pg_id else None,
           "testo": i.testo, "prossima_ora": i.prossima_ora, "calendario": tempo.calendario(db, i.prossima_ora),
           "ogni_s": i.ogni_s, "attivo": bool(i.attivo), "scattato": n,
           "secondi_rimasti": rimasti(i.prossima_ora, adesso) if i.attivo else None,
           "missione": {"id": m.id, "titolo": m.titolo} if m else None,
           "bersaglio": {"tipo": bt, "id": bid, "nome": nome_entita(db, bt, bid)} if bt else None,
           "delta": i.delta,
           "misura": {"id": i.misura_id, "nome": catalogo.nome(db, i.misura_id) or ""} if i.misura_id else None,
           "percentuale": i.percentuale, "quantita": i.quantita, "durata_s": i.durata_s,
           "pubblico": bool(i.pubblico), "avvisa": bool(i.avvisa), "dovuto": None,
           **{lato: ({"tipo": t, "id": x, "nome": nome_entita(db, t, x)} if t else None)
              for lato in LATI for t, x in (parte(db, i, lato),)},
           "oggetto": {"id": i.oggetto_id, "nome": catalogo.nome(db, i.oggetto_id) or ""} if i.oggetto_id else None,
           "residuo": i.residuo}
    if a.extra is not None:
        out.update(a.extra(db, i, max(n, 1)))
    for fn in _EXTRA.get(i.azione, ()):
        out.update(fn(db, i))
    return out


def elenco(db: Session, *, azione: str | None = None, regno_id=None, vassallaggio_id=None, pg_id=None
           ) -> list[Innesco]:
    """Gli inneschi, filtrati per azione e per chi li possiede; per prossima ora."""
    q = select(Innesco)
    for col, v in ((Innesco.azione, azione), (Innesco.regno_id, regno_id), (Innesco.vassallaggio_id, vassallaggio_id),
                   (Innesco.pg_id, pg_id)):
        if v is not None:
            q = q.where(col == v)
    return list(db.scalars(q.order_by(Innesco.prossima_ora, Innesco.id)))


def testo_avviso(db: Session, i: Innesco, n: int) -> str:
    t = _azione(i.azione).avviso(db, i, n)
    m = db.get(Missione, i.missione_id) if i.missione_id else None
    return f"{t} Missione proposta: «{m.titolo}»." if m is not None else t


def avvisi(db: Session, inneschi: list[Innesco] | None = None, adesso: int | None = None) -> list[dict]:
    """**Gli inneschi scattati e non ancora registrati**: avvisi per il Master (come quelli delle missioni, scelta
    3866), calcolati in lettura. Ognuno è l'innesco (`api`) con il testo dell'avviso (`avviso`)."""
    adesso = _adesso(db) if adesso is None else adesso
    out = []
    for i in inneschi if inneschi is not None else elenco(db):
        n = scattato(db, i, adesso)
        if n:
            out.append({**api(db, i, adesso), "avviso": testo_avviso(db, i, n)})
    return out


def volte(n: int) -> str:
    return f" ({n} volte)" if n > 1 else ""


def registra(db: Session, iid, *, nota: str = "") -> dict:
    """**Il Master registra un innesco scattato** (D302, D335, D358): l'azione fa il suo effetto una volta per scatto,
    la prossima ora va oltre adesso (un innesco che non ricorre finisce). {innesco, scatti, …l'esito dell'azione}."""
    i = innesco(db, iid)
    adesso = adesso_di(db, i)  # D472: quello di un PG, al suo presente
    n = scattato(db, i, adesso)
    if n == 0:
        raise InnescoConflitto("L'innesco non è ancora scattato." if i.avvisa or not i.attivo
                               else "L'innesco non avvisa: non c'è niente da registrare.")
    esito = _azione(i.azione).registra(db, i, n, _testo(nota))
    prossima = dopo(i.prossima_ora, i.ogni_s, adesso)
    if prossima is None:
        i.attivo = False
    else:
        i.prossima_ora = prossima
    db.flush()
    return {"innesco": api(db, i), "scatti": n, **esito}


def conta_scatti(db: Session, adesso: int | None = None) -> dict[int, int]:
    """{id: scatti} degli inneschi attivi adesso: «Il tempo passa» li confronta prima e dopo (`nuovi_scatti`)."""
    adesso = _adesso(db) if adesso is None else adesso
    return {i.id: scattato(db, i, adesso)
            for i in db.scalars(select(Innesco).where(Innesco.attivo.is_(True)).order_by(Innesco.id))}


def nuovi_scatti(db: Session, prima: dict[int, int]) -> list[dict]:
    """Gli inneschi scattati da `prima` (`conta_scatti`) a adesso: [{id, azione, scatti, avviso}]."""
    out = []
    for iid, n in conta_scatti(db).items():
        if n > prima.get(iid, 0):
            i = db.get(Innesco, iid)
            out.append({"id": iid, "azione": i.azione, "scatti": n, "avviso": testo_avviso(db, i, n)})
    return out


# ---------------------------------------------------------------- l'azione «avviso» (D302)

def _niente(db: Session, i: Innesco) -> None:
    return None


def _avviso_testo(db: Session, i: Innesco, n: int) -> str:
    pt, pid = proprietario(i)
    return f"{nome_entita(db, pt, pid)}: {i.testo or 'un innesco è scattato'}{volte(n)}."


def _avviso_registra(db: Session, i: Innesco, n: int, nota: str) -> dict:
    """Registrato, l'avviso va nella storia dei regni se è di un'organizzazione o di un vassallaggio (D301)."""
    if i.regno_id is not None or i.vassallaggio_id is not None:
        from . import regni  # import locale: i regni usano questo modulo
        regni.storia_innesco(db, i, n, nota, None)
    return {}


nuova_azione(Azione("avviso", ("organizzazione", "vassallaggio", "pg"), (), _niente, _avviso_testo,
                    _avviso_registra))


# ---------------------------------------------------------------- il calendario (D382)

def _voci_calendario(db: Session, f, lettore) -> list[dict]:
    """La fonte del calendario: ogni volta che un innesco attivo scatta dentro la finestra (le ricorrenze comprese),
    se chi guarda lo conosce. Prima dell'adesso una volta non registrata è «scattato» (se avvisa). Il genere lo dice
    l'azione (un evento è «evento», D383); con una durata la voce è un intervallo e conta anche se è cominciata prima
    della finestra."""
    from . import calendario as CAL
    q = select(Innesco).where(Innesco.attivo.is_(True), Innesco.prossima_ora <= f.a)
    out = []
    for i in db.scalars(q.order_by(Innesco.prossima_ora, Innesco.id)):
        if not lettore.conosce(i):
            continue
        pt, pid = proprietario(i)
        bt, bid = bersaglio(i)
        ents = [{"tipo": "regno" if pt == "organizzazione" else pt, "id": pid,
                 "nome": nome_entita(db, pt, pid)}]
        if bt:
            ents.append({"tipo": "regno" if bt == "organizzazione" else bt, "id": bid, "nome": nome_entita(db, bt, bid)})
        a = _azione(i.azione)
        testo = i.testo or a.nome if pt == MONDO else f"{nome_entita(db, pt, pid)}: {i.testo or a.nome}"
        dur = i.durata_s or 0
        da = CAL.Finestra(max(0, f.da - dur), f.a, f.adesso)  # un evento cominciato prima che dura ancora
        vissuti = a.vissuti(db, i, f, lettore) if a.vissuti is not None else []
        for ora in CAL.ricorrenze(i.prossima_ora, i.ogni_s, da):
            fine = ora + dur
            if any(x < fine and y > ora and (fine <= f.adesso or y >= fine) for x, y in vissuti):
                continue  # D695: quel blocco lo racconta il suo esito; vissuto solo a metà, il resto è in programma
            stato = ("scattato" if ora <= f.adesso and i.avvisa else
                     "ricorre" if ora > f.adesso and i.ogni_s else "")
            if a.stato is not None:
                stato = a.stato(db, i, ora) or stato
            out.append(CAL.voce(db, ora, a.genere, dato=("innesco", i.id), testo=testo, entita=ents, stato=stato,
                                fine=ora + dur if dur else None))
    return out


def _registra_calendario() -> None:
    from . import calendario
    calendario.registra_fonte("inneschi", _voci_calendario)


_registra_calendario()
