"""Il tempo (D15): una sola operazione lo fa avanzare, `avanza_tempo`, e tutto ciò che dipende dal tempo reagisce a
quella. Nessun timer, nessun processo in background, nessun uso dell'ora reale.

- La durata è in secondi; il turno di scontro dura `rules.TURNO_SECONDI` (scritto solo lì).
- Il contesto dice cosa fanno i portatori in quel tempo: è una voce aperta del catalogo. Nessun contesto ha un
  trattamento speciale; quello del turno di scontro si trova dal flag `turno_scontro` (`risorse.contesto_turno`).
- Le reazioni sono funzioni registrate in `REAZIONI`: `fn(portatore, dati_regole, secondi, contesto_id) -> esito`.
  Sono tre: la rigenerazione delle risorse (calcolata sul tempo trascorso, con i decimali: D38), la durata degli
  status (passo 6b: uno status a tempo scala ogni volta che per il suo portatore passa del tempo, in qualsiasi
  contesto, e a zero scade) e le ricariche a turni della plancia di un PG (D39: scalano del tempo trascorso e
  l'abilità torna pronta). Altre si aggiungono con `registra`, senza toccare l'operazione.
- Le reazioni **al passaggio** (`registra_passaggio`) scattano una volta sola per ogni chiamata, qualunque sia il numero
  di portatori: `fn(db, portatori, secondi, contesto_id)`. Le usa ciò che ha un suo tempo condiviso da più portatori:
  le scadenze dei finali di una missione (D248, app/missioni.py) scalano una volta, non una per ogni membro del party.
- **Danni e cure a turno (D48)**: chi ha addosso uno status che agisce a ogni turno (Veleno, Rigenerazione…) lo
  subisce anche fuori dagli scontri, una volta per ogni turno trascorso e fino alla scadenza. Per queste persone le
  prime due reazioni si intrecciano (`_con_scatti`): il tempo passa un pezzo alla volta fino al prossimo scatto, e in
  ogni pezzo prima si rigenera e poi lo status scatta. Così il risultato non dipende da come il tempo viene diviso
  (18 secondi in una volta = 6 secondi per tre volte), nemmeno quando una risorsa arriva al massimo o a zero.

Chi la chiama: il Master fuori dagli scontri (routers/tempo.py) e la fine turno sulla scheda (routers/combat.py).
Nello scontro i combattenti vivono nello stato del motore, che a fine turno applica le stesse due reazioni con le
stesse regole (`engine.REAZIONI_TURNO`: la rigenerazione calcolata da `risorse.per_scontro`, le durate con
`status.passa`, la stessa funzione usata qui).
"""
from __future__ import annotations

from typing import Callable

from sqlalchemy.orm import Session, object_session

from . import oggetti, ricariche, risorse, rules, serialize, status_istanze
from .models import Character, Contesto, CreaturaIstanza, Npc


class TempoNonValido(ValueError):
    pass


# Quanti scatti di status si calcolano uno per uno in una sola chiamata, per portatore. Una situazione ferma (HP a
# zero o al massimo, dove ogni turno finisce com'era cominciato) si salta in un passo e non conta. Oltre, il tempo va
# fatto passare in più volte: il risultato è lo stesso.
MAX_SCATTI = 20000


def _rigenerazione(p: Character | Npc, ri: dict, secondi: int, contesto_id: int) -> dict:
    return risorse.rigenera(p, ri, secondi, contesto_id)


def _durata_status(p: Character | Npc, _ri: dict, secondi: int, _contesto_id: int) -> dict:
    """Le durate degli status non dipendono dal contesto: il tempo passa comunque (D15)."""
    return status_istanze.passa_tempo(object_session(p), p, secondi)


def _ricariche(p: Character | Npc, _ri: dict, secondi: int, _contesto_id: int) -> dict:
    """Le ricariche (D39, D73): il tempo passa in qualsiasi contesto. Quelle delle abilità del catalogo sono righe per
    abilità (D86), anche lunghe giorni, mesi o anni (app/ricariche.py), di PG e PNG. Ritorna {pronte: i nomi delle
    abilità tornate pronte}."""
    db = object_session(p)
    # un esemplare di creatura non conosce abilità del catalogo (`pg_abilita` è di PG e PNG): non ha ricariche
    pronte = ricariche.passa(db, p, secondi) if isinstance(p, (Character, Npc)) else []
    # D166: anche la carica sull'istanza di un oggetto si ricarica come ogni ricarica (app/oggetti.py)
    pronte += oggetti.passa_cariche(db, p, secondi)
    return {"pronte": pronte}


# Registro delle reazioni al tempo: (nome, funzione). L'ordine è quello in cui si applicano, lo stesso della fine
# turno di uno scontro: prima la rigenerazione, poi le durate, poi le ricariche.
REAZIONI: list[tuple[str, Callable]] = [("rigenerazione", _rigenerazione), ("durata_status", _durata_status),
                                        ("ricariche", _ricariche)]


def _con_scatti(db: Session, p: Character | Npc, secondi: int, contesto_id: int) -> dict | None:
    """Rigenerazione e status di chi ha addosso un danno o una cura a turno (D48), intrecciati nel tempo. None se il
    portatore non ne ha: allora le due reazioni si applicano una dopo l'altra, come sempre.
    Ritorna {"rigenerazione": …, "durata_status": …}, nella stessa forma delle due reazioni."""
    sc = status_istanze.scorrere(db, p)
    if sc is None:
        return None
    ri = serialize.bearer_input(p)
    valori = dict(rules.resource_values(ri))
    partenza = dict(valori)
    regen: dict[str, dict] = {}
    turno = rules.TURNO_SECONDI
    visto: tuple | None = None  # (momento, situazione, rigenerato fin lì, scatti fin lì) all'ultimo scatto
    t = giri = 0
    while t < secondi:
        prossimo = sc.prossimo()
        pezzo = min(secondi - t, prossimo) if prossimo is not None else secondi - t
        for k, g in rules.regenerate(ri, pezzo, contesto_id, valori).items():
            valori[k] = g["value"]
            regen[k] = {"gain": regen.get(k, {}).get("gain", 0) + g["gain"], "value": g["value"], "label": g["label"]}
        # le risorse dopo gli scatti e gli inneschi (pacchetto F: un innesco cambia anche MP, SP e le altre)
        valori = {k: rules.clean(v) for k, v in sc.passa(pezzo, valori).items()}
        for k, g in regen.items():
            g["value"] = valori.get(k, g["value"])
        t += pezzo
        if prossimo is None or pezzo < prossimo:
            continue  # nessuno scatto in questo pezzo (era l'ultimo)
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
            "durata_status": sc.salva()}


def registra(nome: str, fn: Callable) -> None:
    """Aggiunge una reazione al tempo (es. la durata degli status, passo 6)."""
    if any(n == nome for n, _ in REAZIONI):
        raise ValueError(f"Reazione già registrata: {nome}.")
    REAZIONI.append((nome, fn))


# Le reazioni al passaggio: (nome, funzione), una volta per chiamata di `avanza_tempo`, dopo quelle dei portatori
PASSAGGI: list[tuple[str, Callable]] = []


def registra_passaggio(nome: str, fn: Callable) -> None:
    """Aggiunge una reazione che scatta una volta per ogni passaggio di tempo (non per portatore)."""
    if any(n == nome for n, _ in PASSAGGI):
        raise ValueError(f"Reazione al passaggio già registrata: {nome}.")
    PASSAGGI.append((nome, fn))


def _passaggi() -> list[tuple[str, Callable]]:
    from . import missioni  # noqa: F401  import locale: caricandosi si registra (D248)
    return PASSAGGI


def avanza_tempo(db: Session, portatori: list[Character | Npc | CreaturaIstanza], secondi: int,
                 contesto_id: int) -> list[dict]:
    """Fa passare `secondi` per i portatori dati (PG, PNG ed esemplari di creature, D15, D29), che in quel tempo fanno ciò che dice il contesto. È l'unico punto in
    cui il tempo passa. Non salva: chi chiama conferma la transazione.
    Ritorna, per ogni portatore, {portatore, <nome reazione>: esito}. L'esito di `durata_status` è
    {scaduti, rimasti, scatti, a_terra}: `scatti` dice quali status hanno agito e di quanto hanno cambiato gli HP
    (D48)."""
    if isinstance(secondi, bool) or not isinstance(secondi, int) or secondi <= 0:
        raise TempoNonValido("La durata è un numero intero di secondi maggiore di zero.")
    ctx = db.get(Contesto, contesto_id) if contesto_id is not None else None
    if ctx is None:
        raise TempoNonValido("Contesto sconosciuto.")
    out = []
    for p in portatori:
        esito: dict = {"portatore": p}
        intreccio = _con_scatti(db, p, secondi, contesto_id) or {}
        for nome, fn in REAZIONI:
            esito[nome] = intreccio[nome] if nome in intreccio else fn(p, serialize.bearer_input(p), secondi, contesto_id)
        out.append(esito)
    for _nome, fn in _passaggi():
        fn(db, portatori, secondi, contesto_id)
    return out
