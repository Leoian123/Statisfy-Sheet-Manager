"""Le missioni (D244–D255, revisione 0060; scelte tecniche 3850–3949). È **il solo modulo che legge e scrive** le
tabelle `missione*`: le rotte (routers/missioni.py), il diario (routers/journal.py), il tempo (app/tempo.py) e le
richieste (app/decisioni.py) passano da qui. Tutto per id, mai per nome.

**Definizione e partecipazione (D244).** Una missione è una definizione: titolo, difficoltà sulle 8 rarità (vuota =
da stimare), livello consigliato, descrizione, allegati (entità per id), obiettivi e finali **modello**. Ogni titolare
che la prende (un PG o un gruppo, D125; gilde e regni arriveranno con le loro entità) ha la sua **partecipazione**:
all'apertura gli obiettivi e i finali modello si **copiano** nella partecipazione (come oggetto e copia), e da lì
vivono per conto loro: il Master ne aggiunge in corso d'opera (D245), li spunta, li rivela. Due limiti sulla
definizione: quante partecipazioni si possono chiudere con un finale che non è un fallimento (`max_chiusure`: la
taglia, una sola) e quante partecipazioni può avere lo stesso titolare (`max_per_titolare`: la chiamata alle armi non
si rifà). Vuoti = senza limite.

**Finali (D247, D248).** Un finale ha le sue condizioni (obiettivi della stessa partecipazione da spuntare), il suo
committente (un PG, un PNG, il Mondo o nessuno: D246), le ricompense probabili, ed è visibile o segreto come un
obiettivo. Anche il fallimento è un finale (`fallimento`). **Si chiude una partecipazione con un finale**
(`chiudi`) solo se le sue condizioni sono tutte spuntate e il finale non è scaduto: è il Master che chiude, perché alla
chiusura sceglie le ricompense vere (D252). Un finale può aprire la missione successiva per lo stesso titolare.
Ogni finale può avere una scadenza in tempo di gioco: **i secondi rimasti scalano con il tempo che passa per il
titolare** (`_passa_tempo`, una reazione al passaggio di app/tempo.py: una volta per passaggio, anche se passano in
tanti). A zero si chiude solo quel finale («scaduto»); niente fallisce da solo. Il Master riceve gli avvisi
(`avvisi`): finale scaduto, nessun finale aperto (più evidente), committente morto o sparito (D249).

**Chi conosce (D250).** Senza righe di `missione_conoscenza` vale la regola di partenza: una missione la conoscono i
PG titolari di una sua partecipazione (il PG, o i PG membri del gruppo), il PG che l'ha aperta e, se è pubblica,
tutti; un obiettivo o un finale li conosce chi conosce la sua missione (modello) o chi è titolare della sua
partecipazione, ma uno segreto nessuno finché il Master non lo rivela. Una riga dice per un PG «conosce» o «non
conosce» e vince sulla regola («tutti tranne lui»). Al giocatore arriva solo ciò che i suoi PG conoscono: il resto non
si manda affatto.

**Chi incassa (D251).** All'apertura e alla chiusura si fotografano i membri del titolare (`missione_membro`). Se il
party di un gruppo è cambiato, alla chiusura il Master sceglie se incassano i membri all'apertura o quelli alla
chiusura (`incassano`). Ogni ricompensa è «per ciascuno» o «una sola» (al capogruppo del gruppo, app/gruppi.py).

**Ricompense (D252).** Le probabili sono un indizio (rarità, un testo, una voce del catalogo facoltativa). Alla
chiusura il Master registra quelle vere; il programma registra nel resoconto ciò che servirà alla valutazione:
obiettivi fatti, segreti rivelati, finali scaduti, tempo impiegato, chi incassa. **Non le dà da sé**: darle è una
concessione da una fonte (D112), e le rotte per dare un oggetto, un titolo, un talento ci sono già.

**Concessioni temporanee (D253): punto di estensione.** Le concessioni hanno per fonte una voce del catalogo
(`concessione.fonte_id`), e una missione non lo è. `titolari_aperti` dice già chi «detiene» una missione aperta (la
funzione che `concessioni.registra_fonte` chiederebbe); il resto aspetta la risposta dell'autore (DA_RIVEDERE).

**Chi propone (D254).** Il giocatore propone una missione per un suo PG con una richiesta di decisione `missione`;
il Master la accetta (anche modificata): la missione nasce con origine il PG, con una partecipazione aperta per lui,
e il Master la struttura (obiettivi, finali).

Le scritture sono solo del Master (D246); il giocatore legge ciò che conosce e propone. Nessuna funzione fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from . import decisioni, gruppi, rules
from . import status_istanze as SI
from .models import (Campaign, Character, CreaturaIstanza, Gruppo, Missione, MissioneAllegato, MissioneCondizione,
                     MissioneConoscenza, MissioneFinale, MissioneMembro, MissioneObiettivo, MissionePartecipazione,
                     MissioneRicompensa, Npc, Ticket, User, Voce)

TITOLO_MAX = 120
TESTO_MAX = 300
DESCRIZIONE_MAX = 5000
NOTA_MAX = 200
RICOMPENSA_MAX = 200
RIGHE_MAX = 50
LIMITE_MAX = 999
LIVELLO_MAX = 10000
QUANTITA_MAX = 10 ** 6
SCADENZA_MAX = 100 * 365 * 24 * 3600  # cento anni di gioco, in secondi
TIPO_DECISIONE = "missione"
APERTA, CHIUSA = "aperta", "chiusa"


class MissioneNonValida(ValueError):
    """Dati non ammessi (422)."""


class MissioneNonTrovata(LookupError):
    """La missione, la partecipazione, l'obiettivo o il finale non c'è (404)."""


class MissioneInConflitto(ValueError):
    """Si può fare, ma non adesso: un limite raggiunto, una condizione non spuntata, una partecipazione chiusa (409)."""


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- i dati in ingresso (le rotte li validano)

class Rif(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int


class AllegatoIn(BaseModel):
    """Un'entità allegata (D244): un PG, un PNG, l'esemplare di una creatura o una voce del catalogo, per id."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura", "voce"]
    id: int
    nota: str = Field("", max_length=NOTA_MAX)


class OrigineIn(BaseModel):
    """Chi ha aperto la missione: un PG, un PNG, o il Mondo (senza id)."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "mondo"]
    id: int | None = None


class CommittenteIn(BaseModel):
    """Chi giudica (D246): un PG, un PNG, il Mondo o nessuno (gli ultimi due senza id)."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "mondo", "nessuno"]
    id: int | None = None


class RicompensaIn(BaseModel):
    """Una ricompensa: un testo e/o una voce del catalogo (che cosa è lo dice la voce), la rarità, la quantità, e se
    va a ciascuno o è una sola (D251)."""
    model_config = ConfigDict(extra="forbid")
    testo: str = Field("", max_length=RICOMPENSA_MAX)
    voce_id: int | None = None
    rarita: str | None = Field(None, max_length=20)
    quantita: int | None = Field(None, ge=1, le=QUANTITA_MAX)
    per_ciascuno: bool = True


class MissioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    titolo: str = Field(min_length=1, max_length=TITOLO_MAX)
    rarita: str | None = Field(None, max_length=20)
    livello_consigliato: int | None = Field(None, ge=1, le=LIVELLO_MAX)
    descrizione: str | None = Field(None, max_length=DESCRIZIONE_MAX)
    origine: OrigineIn | None = None  # vuota = il Mondo
    max_chiusure: int | None = Field(None, ge=1, le=LIMITE_MAX)
    max_per_titolare: int | None = Field(None, ge=1, le=LIMITE_MAX)
    pubblica: bool = False
    allegati: list[AllegatoIn] = Field(default_factory=list, max_length=RIGHE_MAX)


class MissioneModifica(BaseModel):
    """Cambiano solo i campi indicati; `allegati` è l'elenco intero."""
    model_config = ConfigDict(extra="forbid")
    titolo: str | None = Field(None, min_length=1, max_length=TITOLO_MAX)
    rarita: str | None = Field(None, max_length=20)
    livello_consigliato: int | None = Field(None, ge=1, le=LIVELLO_MAX)
    descrizione: str | None = Field(None, max_length=DESCRIZIONE_MAX)
    origine: OrigineIn | None = None
    max_chiusure: int | None = Field(None, ge=1, le=LIMITE_MAX)
    max_per_titolare: int | None = Field(None, ge=1, le=LIMITE_MAX)
    pubblica: bool | None = None
    allegati: list[AllegatoIn] | None = Field(None, max_length=RIGHE_MAX)


class TitolareIn(BaseModel):
    """Il titolare di una partecipazione: un PG o un gruppo (D244, D125)."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "gruppo"]
    id: int


class AperturaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    titolare: TitolareIn
    incassano: Literal["apertura", "chiusura"] | None = None


class ObiettivoIn(BaseModel):
    """Un obiettivo di una missione (modello) o di una partecipazione (esattamente uno dei due)."""
    model_config = ConfigDict(extra="forbid")
    missione_id: int | None = None
    partecipazione_id: int | None = None
    testo: str = Field(min_length=1, max_length=TESTO_MAX)
    conteggio_totale: int | None = Field(None, ge=1, le=QUANTITA_MAX)
    conteggio: int = Field(0, ge=0, le=QUANTITA_MAX)
    segreto: bool = False


class ObiettivoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    testo: str | None = Field(None, min_length=1, max_length=TESTO_MAX)
    conteggio_totale: int | None = Field(None, ge=1, le=QUANTITA_MAX)
    conteggio: int | None = Field(None, ge=0, le=QUANTITA_MAX)
    spuntato: bool | None = None
    rivelato: bool | None = None
    ordine: int | None = Field(None, ge=0, le=RIGHE_MAX * 10)


class FinaleIn(BaseModel):
    """Un finale di una missione (modello) o di una partecipazione (esattamente uno dei due). `condizioni` = id
    degli obiettivi dello stesso proprietario che lo chiudono."""
    model_config = ConfigDict(extra="forbid")
    missione_id: int | None = None
    partecipazione_id: int | None = None
    titolo: str = Field(min_length=1, max_length=TITOLO_MAX)
    descrizione: str | None = Field(None, max_length=DESCRIZIONE_MAX)
    fallimento: bool = False
    committente: CommittenteIn | None = None  # vuoto = nessuno
    segreto: bool = False
    scadenza_s: int | None = Field(None, ge=1, le=SCADENZA_MAX)
    apre_missione_id: int | None = None
    condizioni: list[int] = Field(default_factory=list, max_length=RIGHE_MAX)
    ricompense: list[RicompensaIn] = Field(default_factory=list, max_length=RIGHE_MAX)


class FinaleModifica(BaseModel):
    """Cambiano solo i campi indicati. `secondi_rimasti`: il Master corregge il tempo che resta (in una
    partecipazione); `scadenza_vista`: ha visto l'avviso del finale scaduto."""
    model_config = ConfigDict(extra="forbid")
    titolo: str | None = Field(None, min_length=1, max_length=TITOLO_MAX)
    descrizione: str | None = Field(None, max_length=DESCRIZIONE_MAX)
    fallimento: bool | None = None
    committente: CommittenteIn | None = None
    rivelato: bool | None = None
    scadenza_s: int | None = Field(None, ge=1, le=SCADENZA_MAX)
    secondi_rimasti: int | None = Field(None, ge=0, le=SCADENZA_MAX)
    scadenza_vista: bool | None = None
    apre_missione_id: int | None = None
    condizioni: list[int] | None = Field(None, max_length=RIGHE_MAX)
    ricompense: list[RicompensaIn] | None = Field(None, max_length=RIGHE_MAX)
    ordine: int | None = Field(None, ge=0, le=RIGHE_MAX * 10)


class ChiusuraIn(BaseModel):
    """La chiusura con un finale (D247, D251, D252): chi incassa (solo per un gruppo il cui party è cambiato) e le
    ricompense vere scelte dal Master."""
    model_config = ConfigDict(extra="forbid")
    finale_id: int
    incassano: Literal["apertura", "chiusura"] | None = None
    ricompense: list[RicompensaIn] = Field(default_factory=list, max_length=RIGHE_MAX)


class ConoscenzaIn(BaseModel):
    """Il PG conosce (vero) o non conosce (falso) una missione, un obiettivo o un finale (esattamente uno); null =
    torna la regola di partenza (D250)."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    missione_id: int | None = None
    obiettivo_id: int | None = None
    finale_id: int | None = None
    conosce: bool | None


# ---------------------------------------------------------------- lettura

def missione(db: Session, mid: int) -> Missione:
    m = db.get(Missione, mid)
    if m is None:
        raise MissioneNonTrovata("Missione non trovata.")
    return m


def partecipazione(db: Session, pid: int) -> MissionePartecipazione:
    p = db.get(MissionePartecipazione, pid)
    if p is None:
        raise MissioneNonTrovata("Partecipazione non trovata.")
    return p


def obiettivo(db: Session, oid: int) -> MissioneObiettivo:
    o = db.get(MissioneObiettivo, oid)
    if o is None:
        raise MissioneNonTrovata("Obiettivo non trovato.")
    return o


def finale(db: Session, fid: int) -> MissioneFinale:
    f = db.get(MissioneFinale, fid)
    if f is None:
        raise MissioneNonTrovata("Finale non trovato.")
    return f


def tutte(db: Session) -> list[Missione]:
    return list(db.scalars(select(Missione).order_by(Missione.id)))


def partecipazioni(db: Session, m: Missione) -> list[MissionePartecipazione]:
    return list(db.scalars(select(MissionePartecipazione).where(MissionePartecipazione.missione_id == m.id)
                           .order_by(MissionePartecipazione.id)))


def obiettivi_di(db: Session, *, missione_id: int | None = None, partecipazione_id: int | None = None
                 ) -> list[MissioneObiettivo]:
    col = MissioneObiettivo.missione_id if missione_id is not None else MissioneObiettivo.partecipazione_id
    return list(db.scalars(select(MissioneObiettivo).where(col == (missione_id if missione_id is not None
                                                                   else partecipazione_id))
                           .order_by(MissioneObiettivo.ordine, MissioneObiettivo.id)))


def finali_di(db: Session, *, missione_id: int | None = None, partecipazione_id: int | None = None
              ) -> list[MissioneFinale]:
    col = MissioneFinale.missione_id if missione_id is not None else MissioneFinale.partecipazione_id
    return list(db.scalars(select(MissioneFinale).where(col == (missione_id if missione_id is not None
                                                                else partecipazione_id))
                           .order_by(MissioneFinale.ordine, MissioneFinale.id)))


def _condizioni(db: Session, f: MissioneFinale) -> list[MissioneObiettivo]:
    return list(db.scalars(select(MissioneObiettivo).join(MissioneCondizione,
                                                          MissioneCondizione.obiettivo_id == MissioneObiettivo.id)
                           .where(MissioneCondizione.finale_id == f.id).order_by(MissioneObiettivo.ordine,
                                                                                 MissioneObiettivo.id)))


def _ricompense(db: Session, *, finale_id: int | None = None, partecipazione_id: int | None = None
                ) -> list[MissioneRicompensa]:
    col = MissioneRicompensa.finale_id if finale_id is not None else MissioneRicompensa.partecipazione_id
    return list(db.scalars(select(MissioneRicompensa).where(col == (finale_id if finale_id is not None
                                                                    else partecipazione_id))
                           .order_by(MissioneRicompensa.ordine, MissioneRicompensa.id)))


def _allegati(db: Session, m: Missione) -> list[MissioneAllegato]:
    return list(db.scalars(select(MissioneAllegato).where(MissioneAllegato.missione_id == m.id)
                           .order_by(MissioneAllegato.ordine, MissioneAllegato.id)))


def titolare(db: Session, p: MissionePartecipazione) -> Character | Gruppo:
    return db.get(Character, p.pg_id) if p.pg_id is not None else db.get(Gruppo, p.gruppo_id)


def membri_del_titolare(db: Session, p: MissionePartecipazione) -> list:
    """I portatori del titolare adesso: il PG, o i membri del gruppo (PG, PNG, esemplari)."""
    t = titolare(db, p)
    return [t] if isinstance(t, Character) else gruppi.membri(db, t)


def _pg_titolari(db: Session, p: MissionePartecipazione) -> set[int]:
    return {x.id for x in membri_del_titolare(db, p) if isinstance(x, Character)}


def titolari_aperti(db: Session, m: Missione) -> list:
    """**Punto di estensione di D253**: i portatori che detengono la missione adesso (i membri dei titolari delle sue
    partecipazioni aperte). È ciò che `concessioni.registra_fonte` chiederebbe a una missione fonte."""
    out, visti = [], set()
    for p in partecipazioni(db, m):
        if p.stato != APERTA:
            continue
        for x in membri_del_titolare(db, p):
            k = (type(x), x.id)
            if k not in visti:
                visti.add(k)
                out.append(x)
    return out


def _chiusure_riuscite(db: Session, m: Missione, tranne: int | None = None) -> int:
    """Quante partecipazioni sono chiuse con un finale che non è un fallimento (il limite `max_chiusure`)."""
    q = (select(func.count()).select_from(MissionePartecipazione)
         .join(MissioneFinale, MissioneFinale.partecipazione_id == MissionePartecipazione.id)
         .where(MissionePartecipazione.missione_id == m.id, MissionePartecipazione.stato == CHIUSA,
                MissioneFinale.raggiunto_at.is_not(None), MissioneFinale.fallimento.is_(False)))
    if tranne is not None:
        q = q.where(MissionePartecipazione.id != tranne)
    return db.scalar(q) or 0


def _partecipazioni_del(db: Session, m: Missione, t: TitolareIn) -> int:
    col = MissionePartecipazione.pg_id if t.tipo == "pg" else MissionePartecipazione.gruppo_id
    return db.scalar(select(func.count()).select_from(MissionePartecipazione)
                     .where(MissionePartecipazione.missione_id == m.id, col == t.id)) or 0


# ---------------------------------------------------------------- chi conosce (D250)

class _Lettore:
    """Le domande «questo PG conosce…?» per un insieme di PG, con il gruppo di ognuno letto una volta."""

    def __init__(self, db: Session, pgs: list[Character]):
        self.db, self.pgs = db, pgs
        self.gruppo = {pg.id: (g.id if (g := gruppi.gruppo_di(db, pg)) is not None else None) for pg in pgs}
        self.righe: dict[tuple[str, int, int], bool] = {}
        ids = [pg.id for pg in pgs]
        if ids:
            for r in db.scalars(select(MissioneConoscenza).where(MissioneConoscenza.pg_id.in_(ids))):
                for k in ("missione_id", "obiettivo_id", "finale_id"):
                    if getattr(r, k) is not None:
                        self.righe[(k, getattr(r, k), r.pg_id)] = r.conosce

    def tiene(self, pg: Character, p: MissionePartecipazione) -> bool:
        """Il PG è (o è fra) il titolare della partecipazione, adesso."""
        return p.pg_id == pg.id or (p.gruppo_id is not None and self.gruppo.get(pg.id) == p.gruppo_id)

    def conosce_missione(self, pg: Character, m: Missione) -> bool:
        r = self.righe.get(("missione_id", m.id, pg.id))
        if r is not None:
            return r
        if m.pubblica or m.origine_pg_id == pg.id:
            return True
        return any(self.tiene(pg, p) for p in partecipazioni(self.db, m))

    def _conosce_elemento(self, pg: Character, chiave: str, el, m: Missione) -> bool:
        if not self.conosce_missione(pg, m):
            return False
        r = self.righe.get((chiave, el.id, pg.id))
        if r is not None:
            return r
        if el.segreto and el.rivelato_at is None:
            return False
        if el.partecipazione_id is not None:
            return self.tiene(pg, self.db.get(MissionePartecipazione, el.partecipazione_id))
        return True

    def conosce_obiettivo(self, pg: Character, o: MissioneObiettivo, m: Missione) -> bool:
        return self._conosce_elemento(pg, "obiettivo_id", o, m)

    def conosce_finale(self, pg: Character, f: MissioneFinale, m: Missione) -> bool:
        return self._conosce_elemento(pg, "finale_id", f, m)

    def qualcuno(self, fn, *args) -> bool:
        return any(fn(pg, *args) for pg in self.pgs)


def conosce(db: Session, pg: Character, m: Missione) -> bool:
    """Il PG conosce la missione? (D250)"""
    return _Lettore(db, [pg]).conosce_missione(pg, m)


def pg_dell_utente(db: Session, user: User) -> list[Character]:
    return list(db.scalars(select(Character).where(Character.owner_id == user.id).order_by(Character.id)))


def note(db: Session, user: User, pg: Character | None = None) -> list[Missione]:
    """Le missioni che l'utente conosce: il Master tutte; il giocatore quelle che un suo PG conosce (solo `pg`, se
    si indica)."""
    if user.role == "master":
        return tutte(db)
    pgs = [pg] if pg is not None else pg_dell_utente(db, user)
    let = _Lettore(db, pgs)
    return [m for m in tutte(db) if let.qualcuno(let.conosce_missione, m)]


# ---------------------------------------------------------------- per le API

def _nome_portatore(p) -> str:
    return SI.nome_di(p)


def _entita(db: Session, tipo: str, eid: int | None) -> dict:
    """{tipo, id, nome, presente} di un PG, un PNG, un esemplare, un gruppo o una voce."""
    modello = {"pg": Character, "npc": Npc, "creatura": CreaturaIstanza, "gruppo": Gruppo, "voce": Voce}[tipo]
    x = db.get(modello, eid) if eid is not None else None
    if x is None:
        return {"tipo": tipo, "id": eid, "nome": "", "presente": False}
    nome = x.nome if isinstance(x, (Gruppo, Voce)) else _nome_portatore(x)
    out = {"tipo": tipo, "id": eid, "nome": nome, "presente": True}
    if isinstance(x, Voce):
        out["voce_tipo"] = x.tipo
    return out


def _origine_api(db: Session, m: Missione) -> dict:
    if m.origine_pg_id is not None:
        return _entita(db, "pg", m.origine_pg_id)
    if m.origine_npc_id is not None:
        return _entita(db, "npc", m.origine_npc_id)
    if m.origine_nome:  # c'era un'origine e non c'è più
        return {"tipo": "assente", "id": None, "nome": m.origine_nome, "presente": False}
    return {"tipo": "mondo", "id": None, "nome": "il Mondo", "presente": True}


def _png_vivo(db: Session, n: Npc) -> bool:
    """D249: un PNG è morto se la sua scheda lo dice per la partita della campagna (app/png, Sistema_PNG §1)."""
    camp = db.scalar(select(Campaign).order_by(Campaign.id))
    partita = str(camp.id) if camp else "1"
    st = ((n.scheda or {}).get("stato") or {}).get(partita) if isinstance(n.scheda, dict) else None
    return not (isinstance(st, dict) and st.get("vivo", True) is False)


def _committente_api(db: Session, f: MissioneFinale) -> dict:
    if f.committente_pg_id is not None:
        return {**_entita(db, "pg", f.committente_pg_id), "vivo": True}
    if f.committente_npc_id is not None:
        n = db.get(Npc, f.committente_npc_id)
        return {**_entita(db, "npc", f.committente_npc_id), "vivo": n is not None and _png_vivo(db, n)}
    if f.committente_mondo:
        return {"tipo": "mondo", "id": None, "nome": "il Mondo", "presente": True, "vivo": True}
    if f.committente_nome:  # c'era un committente e non c'è più (D249)
        return {"tipo": "assente", "id": None, "nome": f.committente_nome, "presente": False, "vivo": False}
    return {"tipo": "nessuno", "id": None, "nome": "", "presente": True, "vivo": True}


def _ricompensa_api(db: Session, r: MissioneRicompensa) -> dict:
    v = db.get(Voce, r.voce_id) if r.voce_id is not None else None
    return {"id": r.id, "testo": r.testo, "voce": ({"id": v.id, "nome": v.nome, "tipo": v.tipo} if v else None),
            "rarita": r.rarita, "rarita_nome": rules.rarita_nome(r.rarita), "quantita": r.quantita,
            "per_ciascuno": r.per_ciascuno}


def _obiettivo_api(o: MissioneObiettivo) -> dict:
    return {"id": o.id, "testo": o.testo, "ordine": o.ordine, "conteggio": o.conteggio,
            "conteggio_totale": o.conteggio_totale, "segreto": o.segreto, "rivelato": o.rivelato_at is not None,
            "spuntato": o.spuntato_at is not None, "spuntato_at": o.spuntato_at}


def _stato_finale(f: MissioneFinale) -> str:
    return "raggiunto" if f.raggiunto_at else "scaduto" if f.scaduto_at else "aperto"


def _finale_api(db: Session, f: MissioneFinale, missioni_note=None) -> dict:
    cond = _condizioni(db, f)
    succ = db.get(Missione, f.apre_missione_id) if f.apre_missione_id is not None else None
    if succ is not None and missioni_note is not None and succ.id not in missioni_note:
        succ = None  # il giocatore non sa nulla della missione successiva che non conosce
    return {"id": f.id, "titolo": f.titolo, "descrizione": f.descrizione, "ordine": f.ordine,
            "fallimento": f.fallimento, "committente": _committente_api(db, f), "segreto": f.segreto,
            "rivelato": f.rivelato_at is not None, "scadenza_s": f.scadenza_s, "secondi_rimasti": f.secondi_rimasti,
            "stato": _stato_finale(f), "scadenza_vista": f.scadenza_vista,
            "condizioni": [o.id for o in cond],
            "pronto": _stato_finale(f) == "aperto" and all(o.spuntato_at for o in cond),
            "ricompense": [_ricompensa_api(db, r) for r in _ricompense(db, finale_id=f.id)],
            "apre_missione": {"id": succ.id, "titolo": succ.titolo} if succ is not None else None}


def _membri_api(db: Session, p: MissionePartecipazione, momento: str) -> list[dict]:
    out = []
    for r in db.scalars(select(MissioneMembro).where(MissioneMembro.partecipazione_id == p.id,
                                                     MissioneMembro.momento == momento).order_by(MissioneMembro.id)):
        col = next(c for c in SI.MODELLO if getattr(r, c) is not None)
        out.append({"tipo": {"pg_id": "pg", "npc_id": "npc", "creatura_id": "creatura"}[col], "id": getattr(r, col),
                    "nome": r.nome})
    return out


def _partecipazione_api(db: Session, p: MissionePartecipazione, filtro=None) -> dict:
    """`filtro` = (lettore, missione, missioni note) per il giocatore: solo gli obiettivi e i finali che conosce."""
    t = titolare(db, p)
    obs = obiettivi_di(db, partecipazione_id=p.id)
    fins = finali_di(db, partecipazione_id=p.id)
    note_ids = None
    if filtro is not None:
        let, m, note_ids = filtro
        obs = [o for o in obs if let.qualcuno(let.conosce_obiettivo, o, m)]
        fins = [f for f in fins if let.qualcuno(let.conosce_finale, f, m)]
    raggiunto = next((f for f in finali_di(db, partecipazione_id=p.id) if f.raggiunto_at), None)
    capo = gruppi.capogruppo(db, t) if isinstance(t, Gruppo) else None
    out = {"id": p.id, "missione_id": p.missione_id,
           "titolare": _entita(db, "pg" if p.pg_id is not None else "gruppo", p.pg_id or p.gruppo_id),
           "stato": p.stato, "aperta_at": p.aperta_at, "chiusa_at": p.chiusa_at,
           "secondi_trascorsi": p.secondi_trascorsi, "incassano": p.incassano,
           "capogruppo": gruppi.chiave_api(capo) if capo is not None else None,
           "obiettivi": [_obiettivo_api(o) for o in obs],
           "finali": [_finale_api(db, f, note_ids) for f in fins],
           "finale_raggiunto": ({"id": raggiunto.id, "titolo": raggiunto.titolo, "fallimento": raggiunto.fallimento}
                                if raggiunto is not None and (filtro is None or raggiunto in fins) else None),
           "membri_apertura": _membri_api(db, p, "apertura"), "membri_chiusura": _membri_api(db, p, "chiusura"),
           "ricompense": [_ricompensa_api(db, r) for r in _ricompense(db, partecipazione_id=p.id)]}
    if filtro is None:
        out["resoconto"] = p.resoconto
    return out


def _allegato_api(db: Session, a: MissioneAllegato) -> dict:
    tipo, eid = next((t, getattr(a, c)) for t, c in (("pg", "pg_id"), ("npc", "npc_id"), ("creatura", "creatura_id"),
                                                     ("voce", "voce_id")) if getattr(a, c) is not None)
    return {"id": a.id, **_entita(db, tipo, eid), "nota": a.nota}


def _base_api(db: Session, m: Missione) -> dict:
    return {"id": m.id, "titolo": m.titolo, "rarita": m.rarita, "rarita_nome": rules.rarita_nome(m.rarita),
            "livello_consigliato": m.livello_consigliato, "descrizione": m.descrizione,
            "origine": _origine_api(db, m), "max_chiusure": m.max_chiusure, "max_per_titolare": m.max_per_titolare,
            "pubblica": m.pubblica, "creata_at": m.creata_at, "chiusure": _chiusure_riuscite(db, m),
            "allegati": [_allegato_api(db, a) for a in _allegati(db, m)]}


def per_master(db: Session, m: Missione) -> dict:
    """Tutto della missione: modello, partecipazioni, chi conosce (le righe che cambiano la regola di partenza)."""
    obs = obiettivi_di(db, missione_id=m.id)
    fins = finali_di(db, missione_id=m.id)
    pars = partecipazioni(db, m)
    ob_ids = [o.id for o in obs] + [o.id for p in pars for o in obiettivi_di(db, partecipazione_id=p.id)]
    fi_ids = [f.id for f in fins] + [f.id for p in pars for f in finali_di(db, partecipazione_id=p.id)]
    righe = db.scalars(select(MissioneConoscenza).where(or_(
        MissioneConoscenza.missione_id == m.id, MissioneConoscenza.obiettivo_id.in_(ob_ids or [-1]),
        MissioneConoscenza.finale_id.in_(fi_ids or [-1]))).order_by(MissioneConoscenza.id))
    return {**_base_api(db, m), "obiettivi": [_obiettivo_api(o) for o in obs],
            "finali": [_finale_api(db, f) for f in fins],
            "partecipazioni": [_partecipazione_api(db, p) for p in pars],
            "conoscenza": [{"id": r.id, "pg": _entita(db, "pg", r.pg_id), "missione_id": r.missione_id,
                            "obiettivo_id": r.obiettivo_id, "finale_id": r.finale_id, "conosce": r.conosce}
                           for r in righe]}


def per_giocatore(db: Session, m: Missione, pgs: list[Character], note_ids: set[int] | None = None) -> dict | None:
    """Ciò che i PG del giocatore conoscono della missione (D250), o None se nessuno la conosce. Le partecipazioni
    sono solo quelle di cui un suo PG è titolare; obiettivi e finali solo quelli conosciuti."""
    let = _Lettore(db, pgs)
    if not let.qualcuno(let.conosce_missione, m):
        return None
    if note_ids is None:
        note_ids = {x.id for x in tutte(db) if let.qualcuno(let.conosce_missione, x)}
    filtro = (let, m, note_ids)
    return {**_base_api(db, m),
            "obiettivi": [_obiettivo_api(o) for o in obiettivi_di(db, missione_id=m.id)
                          if let.qualcuno(let.conosce_obiettivo, o, m)],
            "finali": [_finale_api(db, f, note_ids) for f in finali_di(db, missione_id=m.id)
                       if let.qualcuno(let.conosce_finale, f, m)],
            "partecipazioni": [_partecipazione_api(db, p, filtro) for p in partecipazioni(db, m)
                               if any(let.tiene(pg, p) for pg in pgs)]}


def elenco(db: Session, user: User) -> list[dict]:
    """Le missioni per chi chiede: il Master tutte, il giocatore quelle che i suoi PG conoscono."""
    if user.role == "master":
        return [per_master(db, m) for m in tutte(db)]
    pgs = pg_dell_utente(db, user)
    let = _Lettore(db, pgs)
    note_ids = {m.id for m in tutte(db) if let.qualcuno(let.conosce_missione, m)}
    return [x for m in tutte(db) if m.id in note_ids and (x := per_giocatore(db, m, pgs, note_ids)) is not None]


def dettaglio(db: Session, user: User, mid: int) -> dict:
    m = missione(db, mid)
    if user.role == "master":
        return per_master(db, m)
    out = per_giocatore(db, m, pg_dell_utente(db, user))
    if out is None:
        raise MissioneNonTrovata("Missione non trovata.")  # di ciò che non conosce non sa nemmeno che esiste
    return out


# ---------------------------------------------------------------- scrittura (solo il Master, D246)

def _rarita(v: str | None) -> str | None:
    if v is None or v == "":
        return None
    k = rules.rarita_chiave(v)
    if k is None:
        raise MissioneNonValida(f"Rarità sconosciuta: {v}.")
    return k


def _testo_pulito(s: str | None) -> str | None:
    if s is None:
        return None
    t = s.strip()
    return t or None


def _titolo(s: str) -> str:
    t = " ".join(str(s or "").split())
    if not t:
        raise MissioneNonValida("Il titolo non può essere vuoto.")
    return t[:TITOLO_MAX]


def _imposta_origine(db: Session, m: Missione, o: OrigineIn | None) -> None:
    m.origine_pg_id = m.origine_npc_id = None
    m.origine_nome = ""
    if o is None or o.tipo == "mondo":
        return
    modello = Character if o.tipo == "pg" else Npc
    x = db.get(modello, o.id) if o.id is not None else None
    if x is None:
        raise MissioneNonValida(f"Origine non trovata: {o.tipo} {o.id}.")
    setattr(m, "origine_pg_id" if o.tipo == "pg" else "origine_npc_id", x.id)
    m.origine_nome = x.name[:TITOLO_MAX]


def imposta_allegati(db: Session, m: Missione, righe: list[AllegatoIn]) -> None:
    """Gli allegati diventano esattamente questi (D244), nell'ordine dato, senza doppioni."""
    modelli = {"pg": Character, "npc": Npc, "creatura": CreaturaIstanza, "voce": Voce}
    nuovi, visti = [], set()
    for a in righe:
        if (a.tipo, a.id) in visti:
            continue
        if db.get(modelli[a.tipo], a.id) is None:
            raise MissioneNonValida(f"Allegato non trovato: {a.tipo} {a.id}.")
        visti.add((a.tipo, a.id))
        nuovi.append(a)
    for r in _allegati(db, m):
        db.delete(r)
    db.flush()
    for i, a in enumerate(nuovi):
        col = {"pg": "pg_id", "npc": "npc_id", "creatura": "creatura_id", "voce": "voce_id"}[a.tipo]
        db.add(MissioneAllegato(missione_id=m.id, ordine=i, nota=a.nota.strip(), **{col: a.id}))
    db.flush()


def crea(db: Session, dati: MissioneIn) -> Missione:
    m = Missione(titolo=_titolo(dati.titolo), rarita=_rarita(dati.rarita), livello_consigliato=dati.livello_consigliato,
                 descrizione=_testo_pulito(dati.descrizione), max_chiusure=dati.max_chiusure,
                 max_per_titolare=dati.max_per_titolare, pubblica=dati.pubblica, creata_at=_ora())
    _imposta_origine(db, m, dati.origine)
    db.add(m)
    db.flush()
    imposta_allegati(db, m, dati.allegati)
    return m


def modifica(db: Session, m: Missione, dati: MissioneModifica) -> Missione:
    campi = dati.model_fields_set
    if "titolo" in campi and dati.titolo is not None:
        m.titolo = _titolo(dati.titolo)
    if "rarita" in campi:
        m.rarita = _rarita(dati.rarita)
    if "livello_consigliato" in campi:
        m.livello_consigliato = dati.livello_consigliato
    if "descrizione" in campi:
        m.descrizione = _testo_pulito(dati.descrizione)
    if "origine" in campi:
        _imposta_origine(db, m, dati.origine)
    if "max_chiusure" in campi:
        m.max_chiusure = dati.max_chiusure
    if "max_per_titolare" in campi:
        m.max_per_titolare = dati.max_per_titolare
    if "pubblica" in campi and dati.pubblica is not None:
        m.pubblica = dati.pubblica
    if "allegati" in campi and dati.allegati is not None:
        imposta_allegati(db, m, dati.allegati)
    db.flush()
    return m


def elimina(db: Session, m: Missione) -> None:
    """La missione non c'è più, con le sue partecipazioni (anche chiuse) e tutto ciò che le riguarda. Un finale di
    un'altra missione che la apriva non apre più nulla."""
    db.delete(m)
    db.flush()


# ---- partecipazioni

def _fotografa(db: Session, p: MissionePartecipazione, momento: str) -> list:
    chi = membri_del_titolare(db, p)
    for x in chi:
        db.add(MissioneMembro(partecipazione_id=p.id, momento=momento, nome=_nome_portatore(x)[:120],
                              **{SI.COLONNA[type(x)]: x.id}))
    db.flush()
    return chi


def _copia_ricompense(db: Session, da: list[MissioneRicompensa], **verso) -> None:
    for r in da:
        db.add(MissioneRicompensa(ordine=r.ordine, testo=r.testo, voce_id=r.voce_id, rarita=r.rarita,
                                  quantita=r.quantita, per_ciascuno=r.per_ciascuno, **verso))


def apri(db: Session, m: Missione, t: TitolareIn, incassano: str | None = None) -> MissionePartecipazione:
    """**Un titolare prende la missione** (D244): nasce la partecipazione, con la copia degli obiettivi e dei finali
    modello (con le loro condizioni e ricompense; ogni scadenza parte piena) e l'istantanea dei membri. Rifiutata se
    un limite è raggiunto."""
    x = db.get(Character if t.tipo == "pg" else Gruppo, t.id)
    if x is None:
        raise MissioneNonValida(f"Titolare non trovato: {t.tipo} {t.id}.")
    if incassano is not None and t.tipo != "gruppo":
        raise MissioneNonValida("Chi incassa si sceglie solo per un gruppo (D251).")
    if m.max_per_titolare is not None and _partecipazioni_del(db, m, t) >= m.max_per_titolare:
        raise MissioneInConflitto(f"«{m.titolo}»: {x.name if isinstance(x, Character) else x.nome} l'ha già presa "
                                  f"{m.max_per_titolare} volte, il massimo per lo stesso titolare.")
    if m.max_chiusure is not None and _chiusure_riuscite(db, m) >= m.max_chiusure:
        raise MissioneInConflitto(f"«{m.titolo}» è già stata chiusa {m.max_chiusure} volte, il massimo.")
    ora = _ora()
    p = MissionePartecipazione(missione_id=m.id, stato=APERTA, aperta_at=ora, incassano=incassano,
                               **{"pg_id" if t.tipo == "pg" else "gruppo_id": x.id})
    db.add(p)
    db.flush()
    copie: dict[int, int] = {}
    for o in obiettivi_di(db, missione_id=m.id):
        c = MissioneObiettivo(partecipazione_id=p.id, ordine=o.ordine, testo=o.testo,
                              conteggio_totale=o.conteggio_totale, conteggio=o.conteggio, segreto=o.segreto,
                              creato_at=ora)
        db.add(c)
        db.flush()
        copie[o.id] = c.id
    for f in finali_di(db, missione_id=m.id):
        c = MissioneFinale(partecipazione_id=p.id, ordine=f.ordine, titolo=f.titolo, descrizione=f.descrizione,
                           fallimento=f.fallimento, committente_pg_id=f.committente_pg_id,
                           committente_npc_id=f.committente_npc_id, committente_mondo=f.committente_mondo,
                           committente_nome=f.committente_nome, segreto=f.segreto, scadenza_s=f.scadenza_s,
                           secondi_rimasti=f.scadenza_s, apre_missione_id=f.apre_missione_id)
        db.add(c)
        db.flush()
        for o in _condizioni(db, f):
            db.add(MissioneCondizione(finale_id=c.id, obiettivo_id=copie[o.id]))
        _copia_ricompense(db, _ricompense(db, finale_id=f.id), finale_id=c.id)
    db.flush()
    _fotografa(db, p, "apertura")
    return p


def modifica_partecipazione(db: Session, p: MissionePartecipazione, incassano: str | None) -> None:
    if p.gruppo_id is None and incassano is not None:
        raise MissioneNonValida("Chi incassa si sceglie solo per un gruppo (D251).")
    p.incassano = incassano
    db.flush()


def annulla(db: Session, p: MissionePartecipazione) -> None:
    """Il Master toglie una partecipazione aperta per errore, con i suoi obiettivi e finali."""
    db.delete(p)
    db.flush()


def _salva_ricompense(db: Session, righe: list[RicompensaIn], **verso) -> None:
    for i, r in enumerate(righe):
        testo = " ".join(r.testo.split())
        if r.voce_id is not None and db.get(Voce, r.voce_id) is None:
            raise MissioneNonValida(f"Voce del catalogo non trovata: {r.voce_id}.")
        if not testo and r.voce_id is None:
            raise MissioneNonValida("Una ricompensa ha un testo o una voce del catalogo.")
        db.add(MissioneRicompensa(ordine=i, testo=testo, voce_id=r.voce_id, rarita=_rarita(r.rarita),
                                  quantita=r.quantita, per_ciascuno=r.per_ciascuno, **verso))
    db.flush()


def _resoconto(db: Session, p: MissionePartecipazione, f: MissioneFinale, incassano: list) -> dict:
    """Ciò che la valutazione degli sforzi avrà a disposizione (D252)."""
    obs = obiettivi_di(db, partecipazione_id=p.id)
    fins = finali_di(db, partecipazione_id=p.id)
    t = titolare(db, p)
    capo = gruppi.capogruppo(db, t) if isinstance(t, Gruppo) else None
    return {"finale_id": f.id, "finale": f.titolo, "fallimento": f.fallimento,
            "obiettivi": len(obs), "obiettivi_fatti": [o.id for o in obs if o.spuntato_at],
            "segreti": {"obiettivi": [o.id for o in obs if o.segreto], "finali": [x.id for x in fins if x.segreto]},
            "segreti_rivelati": {"obiettivi": [o.id for o in obs if o.segreto and o.rivelato_at],
                                 "finali": [x.id for x in fins if x.segreto and x.rivelato_at]},
            "finali_scaduti": [x.id for x in fins if x.scaduto_at],
            "secondi_impiegati": p.secondi_trascorsi,
            "incassano": incassano,
            "capogruppo": gruppi.chiave_api(capo) if capo is not None else None}


def chiudi(db: Session, p: MissionePartecipazione, dati: ChiusuraIn) -> dict:
    """**La partecipazione si chiude con un finale** (D247): le sue condizioni sono tutte spuntate e non è scaduto.
    Il Master registra le ricompense vere (D252); il programma fotografa i membri e scrive il resoconto. Se il finale
    apre una missione successiva, si apre per lo stesso titolare (se un limite lo impedisce lo dice `note`).
    Ritorna {note: [testo], successiva: id della partecipazione aperta o null}."""
    if p.stato != APERTA:
        raise MissioneInConflitto("La partecipazione è già chiusa.")
    f = db.get(MissioneFinale, dati.finale_id)
    if f is None or f.partecipazione_id != p.id:
        raise MissioneNonValida("Il finale non è di questa partecipazione.")
    if f.scaduto_at:
        raise MissioneInConflitto(f"Il finale «{f.titolo}» è scaduto (D248): non si raggiunge più.")
    mancanti = [o.testo for o in _condizioni(db, f) if o.spuntato_at is None]
    if mancanti:
        raise MissioneInConflitto(f"Il finale «{f.titolo}» chiede ancora: " + "; ".join(f"«{t}»" for t in mancanti)
                                  + ".")
    m = db.get(Missione, p.missione_id)
    if not f.fallimento and m.max_chiusure is not None and _chiusure_riuscite(db, m) >= m.max_chiusure:
        raise MissioneInConflitto(f"«{m.titolo}» è già stata chiusa {m.max_chiusure} volte, il massimo: chiudila con "
                                  "un finale di fallimento.")
    apertura = _membri_api(db, p, "apertura")
    adesso = [gruppi.chiave_api(x) for x in membri_del_titolare(db, p)]
    if p.gruppo_id is not None:
        scelta = dati.incassano or p.incassano
        cambiato = {(x["tipo"], x["id"]) for x in apertura} != {(x["tipo"], x["id"]) for x in adesso}
        if cambiato and scelta is None:
            raise MissioneInConflitto("Il party è cambiato dall'apertura: scegli se incassano i membri all'apertura "
                                      "o quelli di adesso (D251).")
        p.incassano = scelta
    elif dati.incassano is not None:
        raise MissioneNonValida("Chi incassa si sceglie solo per un gruppo (D251).")
    _fotografa(db, p, "chiusura")
    incassano = apertura if p.incassano == "apertura" else adesso
    _salva_ricompense(db, dati.ricompense, partecipazione_id=p.id)
    ora = _ora()
    f.raggiunto_at = ora
    p.stato, p.chiusa_at = CHIUSA, ora
    p.resoconto = _resoconto(db, p, f, [{"tipo": x["tipo"], "id": x["id"], "nome": x["nome"]} for x in incassano])
    db.flush()
    note: list[str] = []
    successiva = None
    if f.apre_missione_id is not None:
        nuova = db.get(Missione, f.apre_missione_id)
        t = TitolareIn(tipo="pg" if p.pg_id is not None else "gruppo", id=p.pg_id or p.gruppo_id)
        try:
            successiva = apri(db, nuova, t, p.incassano if t.tipo == "gruppo" else None).id
            note.append(f"Si apre la missione successiva: «{nuova.titolo}».")
        except (MissioneInConflitto, MissioneNonValida) as e:
            note.append(f"La missione successiva «{nuova.titolo}» non si apre: {e}")
    return {"note": note, "successiva": successiva}


# ---- obiettivi e finali

def _proprietario(db: Session, missione_id: int | None, partecipazione_id: int | None) -> dict:
    if (missione_id is None) == (partecipazione_id is None):
        raise MissioneNonValida("Indica la missione (modello) oppure la partecipazione, una sola.")
    if missione_id is not None:
        missione(db, missione_id)
        return {"missione_id": missione_id}
    p = partecipazione(db, partecipazione_id)
    if p.stato != APERTA:
        raise MissioneInConflitto("La partecipazione è chiusa.")
    return {"partecipazione_id": partecipazione_id}


def _aperto(db: Session, el) -> None:
    """Un elemento di una partecipazione chiusa non si tocca più (il resoconto lo ha registrato)."""
    if el.partecipazione_id is not None and db.get(MissionePartecipazione, el.partecipazione_id).stato != APERTA:
        raise MissioneInConflitto("La partecipazione è chiusa.")


def _prossimo(db: Session, modello, prop: dict) -> int:
    col = getattr(modello, next(iter(prop)))
    return (db.scalar(select(func.max(modello.ordine)).where(col == next(iter(prop.values())))) or 0) + 1


def aggiungi_obiettivo(db: Session, dati: ObiettivoIn) -> MissioneObiettivo:
    prop = _proprietario(db, dati.missione_id, dati.partecipazione_id)
    o = MissioneObiettivo(**prop, ordine=_prossimo(db, MissioneObiettivo, prop), testo=" ".join(dati.testo.split()),
                          conteggio_totale=dati.conteggio_totale, conteggio=dati.conteggio, segreto=dati.segreto,
                          creato_at=_ora())
    if not o.testo:
        raise MissioneNonValida("L'obiettivo ha un testo.")
    db.add(o)
    db.flush()
    return o


def modifica_obiettivo(db: Session, o: MissioneObiettivo, dati: ObiettivoModifica) -> MissioneObiettivo:
    """Il Master cambia il testo o il conteggio, spunta o toglie la spunta, rivela (D245, D246). Spuntare è solo
    suo: il conteggio non spunta da sé."""
    _aperto(db, o)
    campi = dati.model_fields_set
    if "testo" in campi and dati.testo is not None:
        o.testo = " ".join(dati.testo.split()) or o.testo
    if "conteggio_totale" in campi:
        o.conteggio_totale = dati.conteggio_totale
    if "conteggio" in campi and dati.conteggio is not None:
        o.conteggio = dati.conteggio
    if "spuntato" in campi and dati.spuntato is not None:
        o.spuntato_at = (o.spuntato_at or _ora()) if dati.spuntato else None
    if "rivelato" in campi and dati.rivelato is not None:
        o.rivelato_at = (o.rivelato_at or _ora()) if dati.rivelato else None
    if "ordine" in campi and dati.ordine is not None:
        o.ordine = dati.ordine
    db.flush()
    return o


def elimina_obiettivo(db: Session, o: MissioneObiettivo) -> None:
    _aperto(db, o)
    db.delete(o)
    db.flush()


def _imposta_committente(db: Session, f: MissioneFinale, c: CommittenteIn | None) -> None:
    f.committente_pg_id = f.committente_npc_id = None
    f.committente_mondo = False
    f.committente_nome = ""
    if c is None or c.tipo == "nessuno":
        return
    if c.tipo == "mondo":
        f.committente_mondo = True
        return
    x = db.get(Character if c.tipo == "pg" else Npc, c.id) if c.id is not None else None
    if x is None:
        raise MissioneNonValida(f"Committente non trovato: {c.tipo} {c.id}.")
    setattr(f, "committente_pg_id" if c.tipo == "pg" else "committente_npc_id", x.id)
    f.committente_nome = x.name[:TITOLO_MAX]


def _imposta_condizioni(db: Session, f: MissioneFinale, ids: list[int]) -> None:
    for r in db.scalars(select(MissioneCondizione).where(MissioneCondizione.finale_id == f.id)):
        db.delete(r)
    db.flush()
    for oid in dict.fromkeys(ids):
        o = db.get(MissioneObiettivo, oid)
        if o is None or (o.missione_id, o.partecipazione_id) != (f.missione_id, f.partecipazione_id):
            raise MissioneNonValida(f"La condizione {oid} non è un obiettivo dello stesso proprietario del finale.")
        db.add(MissioneCondizione(finale_id=f.id, obiettivo_id=oid))
    db.flush()


def _apre(db: Session, mid: int | None) -> int | None:
    if mid is None:
        return None
    missione(db, mid)
    return mid


def aggiungi_finale(db: Session, dati: FinaleIn) -> MissioneFinale:
    prop = _proprietario(db, dati.missione_id, dati.partecipazione_id)
    f = MissioneFinale(**prop, ordine=_prossimo(db, MissioneFinale, prop), titolo=_titolo(dati.titolo),
                       descrizione=_testo_pulito(dati.descrizione), fallimento=dati.fallimento, segreto=dati.segreto,
                       scadenza_s=dati.scadenza_s,
                       secondi_rimasti=dati.scadenza_s if "partecipazione_id" in prop else None,
                       apre_missione_id=_apre(db, dati.apre_missione_id))
    _imposta_committente(db, f, dati.committente)
    db.add(f)
    db.flush()
    _imposta_condizioni(db, f, dati.condizioni)
    _salva_ricompense(db, dati.ricompense, finale_id=f.id)
    return f


def modifica_finale(db: Session, f: MissioneFinale, dati: FinaleModifica) -> MissioneFinale:
    """Il Master cambia un finale (D246): anche il committente (D249: lo eredita qualcuno), la scadenza, il tempo
    che resta. Cambiare la scadenza di un finale di una partecipazione la fa ripartire piena; un finale scaduto che
    riceve dei secondi (`secondi_rimasti` o `scadenza_s`) torna aperto."""
    _aperto(db, f)
    campi = dati.model_fields_set
    if "titolo" in campi and dati.titolo is not None:
        f.titolo = _titolo(dati.titolo)
    if "descrizione" in campi:
        f.descrizione = _testo_pulito(dati.descrizione)
    if "fallimento" in campi and dati.fallimento is not None:
        f.fallimento = dati.fallimento
    if "committente" in campi:
        _imposta_committente(db, f, dati.committente)
    if "rivelato" in campi and dati.rivelato is not None:
        f.rivelato_at = (f.rivelato_at or _ora()) if dati.rivelato else None
    if "scadenza_s" in campi:
        f.scadenza_s = dati.scadenza_s
        if f.partecipazione_id is not None:
            f.secondi_rimasti = dati.scadenza_s
            if dati.scadenza_s is not None or f.scaduto_at:
                f.scaduto_at, f.scadenza_vista = None, False
    if "secondi_rimasti" in campi and f.partecipazione_id is not None:
        if f.scadenza_s is None and dati.secondi_rimasti is not None:
            raise MissioneNonValida("Il finale non ha una scadenza: dagliene una con «scadenza_s».")
        f.secondi_rimasti = dati.secondi_rimasti
        if dati.secondi_rimasti:
            f.scaduto_at, f.scadenza_vista = None, False
    if "scadenza_vista" in campi and dati.scadenza_vista is not None:
        f.scadenza_vista = dati.scadenza_vista
    if "apre_missione_id" in campi:
        f.apre_missione_id = _apre(db, dati.apre_missione_id)
    if "ordine" in campi and dati.ordine is not None:
        f.ordine = dati.ordine
    if "condizioni" in campi and dati.condizioni is not None:
        _imposta_condizioni(db, f, dati.condizioni)
    if "ricompense" in campi and dati.ricompense is not None:
        for r in _ricompense(db, finale_id=f.id):
            db.delete(r)
        db.flush()
        _salva_ricompense(db, dati.ricompense, finale_id=f.id)
    db.flush()
    return f


def elimina_finale(db: Session, f: MissioneFinale) -> None:
    _aperto(db, f)
    db.delete(f)
    db.flush()


# ---- chi conosce

def imposta_conoscenza(db: Session, dati: ConoscenzaIn) -> None:
    """Il PG conosce o non conosce l'elemento (D250); `conosce` null = torna la regola di partenza."""
    elementi = {k: v for k, v in (("missione_id", dati.missione_id), ("obiettivo_id", dati.obiettivo_id),
                                  ("finale_id", dati.finale_id)) if v is not None}
    if len(elementi) != 1:
        raise MissioneNonValida("Indica una missione, un obiettivo o un finale, uno solo.")
    if db.get(Character, dati.pg_id) is None:
        raise MissioneNonValida(f"PG non trovato: {dati.pg_id}.")
    (col, eid), = elementi.items()
    {"missione_id": missione, "obiettivo_id": obiettivo, "finale_id": finale}[col](db, eid)
    r = db.scalar(select(MissioneConoscenza).where(MissioneConoscenza.pg_id == dati.pg_id,
                                                   getattr(MissioneConoscenza, col) == eid))
    if dati.conosce is None:
        if r is not None:
            db.delete(r)
    elif r is None:
        db.add(MissioneConoscenza(pg_id=dati.pg_id, conosce=dati.conosce, **{col: eid}))
    else:
        r.conosce = dati.conosce
    db.flush()


# ---------------------------------------------------------------- il tempo (D248)

def _passa_tempo(db: Session, portatori: list, secondi: int, _contesto_id: int) -> None:
    """**Reazione al passaggio del tempo** (una volta per chiamata di `tempo.avanza_tempo`): per ogni partecipazione
    aperta il cui titolare è fra chi il tempo lo ha passato (il PG, o il gruppo di uno di loro), il tempo impiegato
    cresce e le scadenze dei finali aperti scalano di `secondi`, una volta sola anche se passano in tanti. A zero il
    finale è scaduto: si chiude solo lui (niente fallisce da solo)."""
    pg_ids = {p.id for p in portatori if isinstance(p, Character)}
    gruppi_ids = {g.id for p in portatori if (g := gruppi.gruppo_di(db, p)) is not None}
    if not pg_ids and not gruppi_ids:
        return
    ora = _ora()
    for p in db.scalars(select(MissionePartecipazione).where(
            MissionePartecipazione.stato == APERTA,
            or_(MissionePartecipazione.pg_id.in_(pg_ids or [-1]),
                MissionePartecipazione.gruppo_id.in_(gruppi_ids or [-1])))):
        p.secondi_trascorsi += secondi
        for f in finali_di(db, partecipazione_id=p.id):
            if f.secondi_rimasti is None or f.scaduto_at or f.raggiunto_at:
                continue
            f.secondi_rimasti = max(0, f.secondi_rimasti - secondi)
            if f.secondi_rimasti == 0:
                f.scaduto_at = ora
    db.flush()


def avvisi(db: Session) -> list[dict]:
    """Gli avvisi per la plancia del Master (D248, D249), per ogni partecipazione aperta: un finale scaduto (finché
    il Master non l'ha visto), nessun finale aperto (evidente se c'erano finali e sono scaduti tutti), un committente
    morto o sparito su un finale aperto. [{tipo, evidente, missione_id, partecipazione_id, finale_id, testo}]."""
    out = []
    for p in db.scalars(select(MissionePartecipazione).where(MissionePartecipazione.stato == APERTA)
                        .order_by(MissionePartecipazione.id)):
        m = db.get(Missione, p.missione_id)
        chi = _entita(db, "pg" if p.pg_id is not None else "gruppo", p.pg_id or p.gruppo_id)["nome"]
        base = {"missione_id": m.id, "partecipazione_id": p.id}
        fins = finali_di(db, partecipazione_id=p.id)
        aperti = [f for f in fins if _stato_finale(f) == "aperto"]
        for f in fins:
            if f.scaduto_at and not f.scadenza_vista:
                out.append({**base, "tipo": "finale_scaduto", "evidente": False, "finale_id": f.id,
                            "testo": f"«{m.titolo}» ({chi}): il finale «{f.titolo}» è scaduto."})
        if not aperti:
            out.append({**base, "tipo": "nessun_finale_aperto", "evidente": bool(fins), "finale_id": None,
                        "testo": f"«{m.titolo}» ({chi}): nessun finale aperto. Aggiungine uno o falla fallire."})
        for f in aperti:
            c = _committente_api(db, f)
            if not c["vivo"]:
                out.append({**base, "tipo": "committente_morto", "evidente": False, "finale_id": f.id,
                            "testo": f"«{m.titolo}» ({chi}): il committente del finale «{f.titolo}», {c['nome']}, "
                                     "è morto o non c'è più. Qualcuno lo eredita, o il finale fallisce."})
    return out


# ---------------------------------------------------------------- la proposta del giocatore (D254)

class ContenutoMissione(BaseModel):
    """La missione che un giocatore propone per un suo PG (D254): solo il titolo e ciò che racconta. Il Master la
    accetta (anche modificata) e la struttura."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    titolo: str = Field(min_length=1, max_length=TITOLO_MAX)
    descrizione: str = Field("", max_length=DESCRIZIONE_MAX)
    rarita: str | None = Field(None, max_length=20)
    livello_consigliato: int | None = Field(None, ge=1, le=LIVELLO_MAX)


class NonPermesso(Exception):
    """Il PG non è di chi propone."""


def proponi(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    try:
        c = ContenutoMissione.model_validate(contenuto)
    except ValidationError as e:
        dove = "; ".join(f"{'.'.join(map(str, x['loc'])) or 'contenuto'}: {x['msg']}" for x in e.errors()[:5])
        raise decisioni.DecisioneNonValida(f"Contenuto non valido: {dove}.") from None
    pg = db.get(Character, c.pg_id)
    if pg is None or (user.role != "master" and pg.owner_id != user.id):
        raise NonPermesso()
    _rarita(c.rarita)
    titolo = _titolo(c.titolo)
    testo = (f"{pg.name} si prende un incarico: «{titolo}»."
             + (f"\n{c.descrizione.strip()}" if c.descrizione.strip() else "")
             + (f"\n\nMotivazione: {motivazione.strip()}" if motivazione.strip() else "")
             + "\n\nSe accetti la missione nasce (origine: il PG) con una partecipazione aperta per lui; poi la "
               "strutturi con obiettivi e finali.")
    return decisioni.proponi(db, TIPO_DECISIONE, {**c.model_dump(mode="json"), "titolo": titolo},
                             autore_tipo="master" if user.role == "master" else "giocatore", autore_id=user.id,
                             titolo=f"Missione: {titolo} ({pg.name})", testo=testo[:5000], char_id=pg.id,
                             destinatario_id=pg.owner_id if user.role == "master" else None)


def _esegui_proposta(db: Session, _tk: Ticket, c: ContenutoMissione) -> dict:
    pg = db.get(Character, c.pg_id)
    if pg is None:
        raise decisioni.DecisioneNonValida("Il personaggio non c'è più.")
    try:
        m = crea(db, MissioneIn(titolo=c.titolo, descrizione=c.descrizione or None, rarita=c.rarita,
                                livello_consigliato=c.livello_consigliato, origine=OrigineIn(tipo="pg", id=pg.id)))
        p = apri(db, m, TitolareIn(tipo="pg", id=pg.id))
    except (MissioneNonValida, MissioneInConflitto) as e:
        raise decisioni.DecisioneNonValida(str(e)) from None
    return {"missione_id": m.id, "partecipazione_id": p.id, "titolo": m.titolo, "pg_id": pg.id}


decisioni.registra(TIPO_DECISIONE, ContenutoMissione, _esegui_proposta)


def _registra_tempo() -> None:
    from . import tempo
    if not any(n == "missioni" for n, _ in tempo.PASSAGGI):
        tempo.registra_passaggio("missioni", _passa_tempo)


_registra_tempo()


# ---------------------------------------------------------------- dati di esempio

def seed(db: Session, pg: dict[str, Character], png: Npc | None = None) -> None:
    """Le missioni di esempio, come le quest dei dati di esempio di prima (`pg` = i PG per nome, solo qui):
    «Il Wyrm che non brucia» presa da Kelvin (un obiettivo a conteggio, uno segreto, un finale con la ricompensa
    probabile), «Ambasceria a Qadesh» presa da Eric (Kelvin non la conosce) e «Taglia su Dante», pubblica e senza
    partecipazioni, che Dante non conosce (D250: «tutti tranne lui»)."""
    if tutte(db) or not {"Kelvin", "Eric", "Dante"} <= set(pg):
        return
    wyrm = crea(db, MissioneIn(titolo="Il Wyrm che non brucia", rarita="raro", livello_consigliato=70,
                               descrizione="Un wyrm del fuoco che non brucia: qualcuno lo ha visto sopra le paludi.",
                               origine=OrigineIn(tipo="npc", id=png.id) if png is not None else None))
    o = aggiungi_obiettivo(db, ObiettivoIn(missione_id=wyrm.id, testo="Raccogli gli indizi sul wyrm",
                                           conteggio_totale=3))
    aggiungi_obiettivo(db, ObiettivoIn(missione_id=wyrm.id, testo="Scopri chi protegge il nido", segreto=True))
    aggiungi_finale(db, FinaleIn(missione_id=wyrm.id, titolo="L'uovo di wyrm", condizioni=[o.id],
                                 committente=CommittenteIn(tipo="npc", id=png.id) if png is not None else None,
                                 ricompense=[RicompensaIn(testo="Uovo di Wyrm", rarita="raro", per_ciascuno=False)]))
    p = apri(db, wyrm, TitolareIn(tipo="pg", id=pg["Kelvin"].id))
    next(x for x in obiettivi_di(db, partecipazione_id=p.id) if x.conteggio_totale).conteggio = 2
    qadesh = crea(db, MissioneIn(titolo="Ambasceria a Qadesh", rarita="raro",
                                 descrizione="Portare il messaggio del regno di Valeria alla corte di Qadesh."))
    aggiungi_finale(db, FinaleIn(missione_id=qadesh.id, titolo="Il messaggio consegnato",
                                 committente=CommittenteIn(tipo="mondo")))
    apri(db, qadesh, TitolareIn(tipo="pg", id=pg["Eric"].id))
    taglia = crea(db, MissioneIn(titolo="Taglia su Dante", rarita="epico", pubblica=True, max_chiusure=1,
                                 descrizione="Chi porta Dante alla caserma di Alba Chiara riceve la taglia."))
    aggiungi_finale(db, FinaleIn(missione_id=taglia.id, titolo="Dante consegnato",
                                 committente=CommittenteIn(tipo="mondo"), scadenza_s=24 * 3600,
                                 ricompense=[RicompensaIn(testo="La taglia", rarita="epico", per_ciascuno=False)]))
    imposta_conoscenza(db, ConoscenzaIn(pg_id=pg["Dante"].id, missione_id=taglia.id, conosce=False))
    db.flush()
