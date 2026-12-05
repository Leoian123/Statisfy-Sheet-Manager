"""**La lettura di una sessione che racconta la serata** (D409, revisione 0100).

Che cosa è successo in una sessione del tavolo, dai dati che la sessione stessa ha segnato (non da una finestra di
tempo: le sessioni che cominciano alla stessa ora non si mescolano, e il seed di prima non entra):
- **chi era al tavolo** (D406);
- **il tempo passato**: dall'inizio della sessione all'inizio della successiva (o ad adesso), sull'orologio unico;
- **i gesti** fuori dagli scontri (gli usi con la sessione, D224): chi, quale abilità, su chi, con che esito;
- **gli scontri** cominciati nella sessione, con l'esito: vittoria (nessun nemico in piedi), sconfitta (nessun alleato
  in piedi), in corso o chiuso; chi è caduto, chi è fuggito;
- **le pagine del diario** della sessione;
- **l'EXP e il bottino** dati (le righe di `ricompensa`, D408);
- **i cambi di regola** della sessione (D419), solo per il Master.

**Per un giocatore la lettura passa dalla visione** (D354): vede i gesti e gli scontri in cui c'è un suo PG, le
ricompense dei suoi PG, le pagine del diario che può leggere (le sue e quelle «gruppo»), e di chi il suo PG non sa
che esiste non legge il nome («qualcuno»). **D423**: se la sessione dice chi era al tavolo e un suo PG c'era, vede
anche i gesti fatti in sua presenza (non quelli di un PG assente) e gli scontri della sessione, con i nomi e le
abilità che la visione gli concede e senza l'esito dei gesti altrui. Il Master vede tutto; con `come` guarda come quel
PG.

Nessuna funzione qui scrive.
"""
from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import calendari, regole, sessioni, tempo, visione
from . import pg_abilita as PA
from . import status as ST
from . import status_istanze as SI
from .models import (Character, CreaturaIstanza, JournalEntry, Npc, Oggetto, PgAbilita, Ricompensa, Scontro,
                     UsoAbilita, User, Voce)

QUALCUNO = "qualcuno"
UN_ABILITA = "un'abilità"
MAX_GESTI = 500


class SessioneNonTrovata(LookupError):
    pass


def _data(db: Session, ora: int | None) -> dict | None:
    return calendari.leggi(db, ora) if ora is not None else None


class _Vista:
    """Chi legge: il Master (tutto) o un giocatore con i suoi PG (la visione del PG con cui guarda)."""

    def __init__(self, db: Session, user: User, come: int | None):
        self.db = db
        self.master = user.role == "master" and come is None
        if user.role == "master" and come is not None:
            oss = db.get(Character, come)
            self.miei = {oss.id} if oss is not None else set()
        else:
            mie = list(db.scalars(select(Character).where(Character.owner_id == user.id).order_by(Character.id)))
            oss = next((c for c in mie if c.id == come), mie[0] if mie else None)
            self.miei = {c.id for c in mie}
        self.user = user
        self.lettore = visione.Lettore(db, oss) if oss is not None and not self.master else None
        self.presenti: set[int] = set()  # D423: i PG al tavolo nella sessione, se uno dei miei c'era

    def al_tavolo(self, db: Session, numero: int) -> None:
        """D423: se la sessione dice chi era al tavolo (D406) e uno dei PG di chi legge c'era, chi legge vede anche
        ciò che è successo in sua presenza."""
        ids = sessioni.presenza(db, numero)
        if ids is not None and self.miei & set(ids):
            self.presenti = set(ids)

    def assente(self, p) -> bool:
        """Un PG che non era al tavolo (il suo gesto chi legge non l'ha visto)."""
        return isinstance(p, Character) and p.id not in self.presenti

    def abilita(self, p, nome: str) -> str:
        """Il nome di un'abilità usata da `p`, se chi legge vede le abilità di `p` (D354, campo «abilita»)."""
        if self.master or (isinstance(p, Character) and p.id in self.miei):
            return nome
        if self.lettore is None or p is None or self.lettore.grado(p, "abilita") < visione.ESISTE:
            return UN_ABILITA
        return nome

    def nome(self, p) -> str:
        if p is None:
            return QUALCUNO
        if self.master or (isinstance(p, Character) and p.id in self.miei):
            return SI.nome_di(p)
        if self.lettore is None or self.lettore.grado(p, "") < visione.ESISTE:
            return QUALCUNO
        return SI.nome_di(p)


def _portatore_uso(db: Session, u: UsoAbilita):
    if u.istanza_id is not None:
        r = db.get(PgAbilita, u.istanza_id)
        return PA.portatore_di(db, r) if r is not None else None
    for col, modello in (("pg_id", Character), ("npc_id", Npc), ("creatura_id", CreaturaIstanza)):
        if getattr(u, col) is not None:
            return db.get(modello, getattr(u, col))
    return None


def _nome_abilita(db: Session, u: UsoAbilita) -> str:
    if u.definizione:
        return str(u.definizione.get("nome") or "Incantesimo improvvisato")
    r = db.get(PgAbilita, u.istanza_id) if u.istanza_id is not None else None
    v = db.get(Voce, r.abilita_id) if r is not None else None
    return v.nome if v is not None else "?"


def _gesti(db: Session, numero: int, vista: _Vista) -> list[dict]:
    out = []
    q = (select(UsoAbilita).where(UsoAbilita.sessione == numero, UsoAbilita.scontro_id.is_(None))
         .order_by(UsoAbilita.id).limit(MAX_GESTI))
    for u in db.scalars(q):
        chi = _portatore_uso(db, u)
        su = [SI.portatore(db, b) if not b.get("nome") else None for b in u.bersagli or []]
        coinvolti = {p.id for p in [chi, *su] if isinstance(p, Character)}
        # D423: chi legge vede i gesti dei suoi PG e quelli fatti al tavolo mentre un suo PG c'era (di un PNG, di
        # un esemplare o di un PG presente): il nome dell'abilità passa dalla visione, l'esito no
        solo_presente = not vista.master and not (coinvolti & vista.miei)
        if solo_presente and (not vista.presenti or chi is None or vista.assente(chi)):
            continue
        nome = _nome_abilita(db, u)
        out.append({"id": u.id, "ora_gioco": u.ora_gioco, "data": _data(db, u.ora_gioco), "chi": vista.nome(chi),
                    "abilita": vista.abilita(chi, nome) if solo_presente else nome,
                    "bersagli": [vista.nome(p) if b.get("nome") is None else str(b["nome"])
                                 for p, b in zip(su, u.bersagli or [])],
                    "esito": "" if solo_presente else (u.esito or ""),
                    **({"presente": True} if solo_presente else {})})
    return out


def _esito_scontro(s: Scontro) -> str:
    cbs = [c for c in ((s.state or {}).get("combattenti") or {}).values() if not c.get("padrone")]
    in_piedi = lambda lato: [c for c in cbs if (c.get("lato") == "alleati") == lato and c.get("vivo", True)  # noqa
                             and not c.get("uscito")]
    if s.active:
        return "in corso"
    if not in_piedi(False):
        return "vittoria"
    if not in_piedi(True):
        return "sconfitta"
    return "chiuso"


def _scontri(db: Session, numero: int, vista: _Vista) -> list[dict]:
    out = []
    for s in db.scalars(select(Scontro).where(Scontro.sessione == numero).order_by(Scontro.id)):
        cbs = list(((s.state or {}).get("combattenti") or {}).values())
        portatori = {c["id"]: SI.portatore(db, ST.portatore_di(c)) for c in cbs}
        pg = {p.id for p in portatori.values() if isinstance(p, Character)}
        # D423: anche uno scontro della sessione a cui un suo PG assisteva al tavolo (senza PG, o con un PG presente)
        if not vista.master and not (pg & vista.miei) and not (vista.presenti and (not pg or pg & vista.presenti)):
            continue

        def nome(c: dict) -> str:
            p = portatori.get(c["id"])
            return vista.nome(p) if p is not None else str(c.get("nome") or c["id"])
        alleati = [c for c in cbs if c.get("lato") == "alleati"]
        nemici = [c for c in cbs if c.get("lato") != "alleati" and not c.get("padrone")]
        out.append({"id": s.id, "nome": s.name, "esito": _esito_scontro(s), "round": (s.state or {}).get("round"),
                    "ora_inizio": s.ora_inizio, "data_inizio": _data(db, s.ora_inizio),
                    "ora_fine": s.ora_fine, "data_fine": _data(db, s.ora_fine),
                    "durata_s": (s.ora_fine - s.ora_inizio) if s.ora_fine is not None and s.ora_inizio is not None
                    else None,
                    "alleati": [{"nome": nome(c), "a_terra": not c.get("vivo", True), "uscito": bool(c.get("uscito"))}
                                for c in alleati],
                    # B3 del 05/12: chi è a terra è sconfitto anche se poi è uscito; fugge solo chi esce in piedi
                    "sconfitti": [nome(c) for c in nemici if not c.get("vivo", True)],
                    "fuggiti": [nome(c) for c in nemici if c.get("uscito") and c.get("vivo", True)],
                    "in_piedi": [nome(c) for c in nemici if c.get("vivo", True) and not c.get("uscito")]})
    return out


def _diario(db: Session, numero: int, vista: _Vista) -> list[dict]:
    q = select(JournalEntry).where(JournalEntry.session == numero,
                                   or_(JournalEntry.author_id == vista.user.id, JournalEntry.visibility == "gruppo"))
    nomi = {c.id: c.name for c in db.scalars(select(Character))}
    out = [{"id": e.id, "titolo": e.title, "pg": nomi.get(e.char_id) if e.char_id else None,
            "ora_gioco": e.ora_gioco, "data": _data(db, e.ora_gioco), "visibilita": e.visibility}
           for e in db.scalars(q)]
    return sorted(out, key=lambda x: (x["ora_gioco"] is None, x["ora_gioco"] or 0, x["id"]))


def _ricompense(db: Session, numero: int, vista: _Vista) -> list[dict]:
    out = []
    for r in db.scalars(select(Ricompensa).where(Ricompensa.sessione == numero).order_by(Ricompensa.id)):
        if not vista.master and r.pg_id not in vista.miei:
            continue
        c = db.get(Character, r.pg_id)
        o = db.get(Oggetto, r.oggetto_id) if r.oggetto_id is not None else None
        s = db.get(Scontro, r.scontro_id) if r.scontro_id is not None else None
        out.append({"id": r.id, "pg_id": r.pg_id, "pg": c.name if c else "?", "exp_pct": r.exp_pct,
                    "oggetto_id": r.oggetto_id, "oggetto": o.voce.nome if o else None, "quantita": r.quantita,
                    "scontro_id": r.scontro_id, "scontro": s.name if s else None, "incontro_id": r.incontro_id,
                    "ora_gioco": r.ora_gioco})
    return out


def leggi(db: Session, numero: int, user: User, *, come: int | None = None) -> dict:
    """Il racconto della sessione `numero`: {numero, corrente, ora_inizio, data, fine, data_fine, tempo_passato_s,
    presenti [{id, nome}], gesti, scontri, diario, ricompense}. `come` = il PG con cui guarda (un suo PG; il Master
    qualunque)."""
    n = sessioni.corrente(db)
    if not 1 <= numero <= n:
        raise SessioneNonTrovata(f"La sessione {numero} non c'è ancora (siamo alla {n}).")
    vista = _Vista(db, user, come)
    vista.al_tavolo(db, numero)
    f = sessioni.finestra(db, numero)
    fine = f[1] if f is not None and numero < n else None
    ids = sessioni.presenza(db, numero) or []
    presenti = [{"id": c.id, "nome": c.name} for c in db.scalars(select(Character).where(Character.id.in_(ids))
                                                                     .order_by(Character.id))]
    return {"numero": numero, "corrente": numero == n,
            "ora_inizio": f[0] if f else None, "data": _data(db, f[0] if f else None),
            "fine": fine, "data_fine": _data(db, fine),
            "tempo_passato_s": (f[1] - f[0] + (1 if numero < n else 0)) if f else None,
            "adesso": tempo.ora_di_gioco(db),
            "presenti": presenti, "gesti": _gesti(db, numero, vista), "scontri": _scontri(db, numero, vista),
            "diario": _diario(db, numero, vista), "ricompense": _ricompense(db, numero, vista),
            # D419: i cambi di regola della sessione, solo per il Master
            **({"regole": regole.storia(db, numero)} if vista.master else {})}
