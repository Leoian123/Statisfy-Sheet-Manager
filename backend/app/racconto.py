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
- **i cambi di regola** della sessione (D419), solo per il Master;
- **D450 (l'autore, 05/12)**: **le cadute e i rialzi** degli scontri (chi è rimasto inerme, chi lo ha fatto cadere,
  chi lo ha rialzato: la lista `cadute` che il motore scrive nello stato, `engine.segna_caduta`), **gli incantesimi
  improvvisati** lanciati (gli usi senza istanza, `uso.e_improvvisato`) e **i backlash avvenuti** con la loro fascia
  (il registro del backlash dell'uso). **Una pagina del diario con la data di gioco sta nella sessione di quella data**
  (la sessione la cui finestra la contiene, `sessioni.finestra`); senza data, in quella in cui è stata scritta.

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

from . import calendari, png_nomi, regole, ricordi, sessioni, tempo, visione, viste
from . import portatore as PT
from . import pg_abilita as PA
from . import uso as USO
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
        self.oss = oss if not self.master else None
        self.lettore = visione.Lettore(db, oss) if oss is not None and not self.master else None
        # D511: i PNG con i nomi che il PG con cui guarda conosce (app/png_nomi.py, D508)
        self.nomi = png_nomi.Nomi(db, oss) if self.lettore is not None else None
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

    def abilita(self, p, nome: str, al: str = "") -> str:
        """Il nome di un'abilità usata da `p`, se chi legge vedeva le abilità di `p` (D354, campo «abilita») quando il
        gesto è successo (`al`, D588: lo dice il ricordo; senza, la visione di adesso)."""
        if self.master or (isinstance(p, Character) and p.id in self.miei):
            return nome
        if ricordi.di_allora(self.db, self.oss, p, al=al) is not None:
            r = ricordi.di_allora(self.db, self.oss, p, "abilita", al)
            return nome if r is not None else UN_ABILITA
        if self.lettore is None or p is None or self.lettore.grado(p, "abilita") < visione.ESISTE:
            return UN_ABILITA
        return nome

    def nome(self, p, al: str = "") -> str:
        """Il nome di `p`. `al` = quando il gesto è successo: il nome che il PG conosceva allora (D588), quello del suo
        ricordo o almeno senza gli altri nomi rivelati dopo."""
        if p is None:
            return QUALCUNO
        if self.master or (isinstance(p, Character) and p.id in self.miei):
            return SI.nome_suo(p)
        r = ricordi.di_allora(self.db, self.oss, p, al=al)
        if r is not None:
            return r.nome
        if self.lettore is None or self.lettore.grado(p, "") < visione.ESISTE:
            return QUALCUNO
        if isinstance(p, Npc) and self.nomi is not None:
            return png_nomi.Nomi(self.db, self.oss, al=al)(p) if al else self.nomi(p)
        return SI.nome_suo(p)

    def testo(self, t: str, al: str, *ps) -> str:
        """D511, D588: un testo scritto allora (l'esito di un gesto) con i PNG `ps` come li conosceva chi legge."""
        npcs = [p for p in ps if isinstance(p, Npc)]
        if self.nomi is None or not npcs or not t:
            return t
        return png_nomi.Nomi(self.db, self.oss, fissi={n.id: self.nome(n, al) for n in npcs}).maschera(t, testi=npcs)

    def dello_scontro(self, s: Scontro, cid: str, p) -> str:
        """Il nome di un combattente: a scontro chiuso quello che il PG con cui si guarda conosceva alla fine (D588)."""
        f = viste.ultima(s.state or {}, self.oss.id) if self.oss is not None and not s.active else None
        if f is None or (isinstance(p, Character) and p.id in self.miei):
            return self.nome(p, s.closed_at or "")
        if cid in f["ignoti"]:
            return QUALCUNO
        return viste.nomi(f).get(p.id) or SI.nome_suo(p) if isinstance(p, Npc) else SI.nome_suo(p)


def _portatore_uso(db: Session, u: UsoAbilita):
    """Chi ha agito: di un PNG, la personalità che era in scena (D590)."""
    return PT.visto(db, {"volto": u.volto_id}, _corpo_uso(db, u))


def _corpo_uso(db: Session, u: UsoAbilita):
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
    q = (select(UsoAbilita).where(sessioni.nella(UsoAbilita, numero), UsoAbilita.scontro_id.is_(None))
         .order_by(UsoAbilita.id).limit(MAX_GESTI))
    for u in db.scalars(q):
        chi = _portatore_uso(db, u)
        su = [PT.visto(db, {"volto": b.get("volto_id")}, SI.portatore(db, b)) if not b.get("nome") else None
              for b in u.bersagli or []]
        # D717: chi ha ricevuto solo qualcosa di nascosto non se n'è accorto, nemmeno se era al tavolo
        ignari = {p.id for p, b in zip(su, u.bersagli or []) if isinstance(p, Character) and b.get("ignaro")}
        if not vista.master and ignari & vista.miei and not (isinstance(chi, Character) and chi.id in vista.miei):
            continue
        coinvolti = {p.id for p in [chi, *su] if isinstance(p, Character)}
        # D423: chi legge vede i gesti dei suoi PG e quelli fatti al tavolo mentre un suo PG c'era (di un PNG, di
        # un esemplare o di un PG presente): il nome dell'abilità passa dalla visione, l'esito no
        solo_presente = not vista.master and not (coinvolti & vista.miei)
        if solo_presente and (not vista.presenti or chi is None or vista.assente(chi)):
            continue
        nome = _nome_abilita(db, u)
        out.append({"id": u.id, "ora_gioco": u.ora_gioco, "data": _data(db, u.ora_gioco), "chi": vista.nome(chi, u.at),
                    "abilita": vista.abilita(chi, nome, u.at) if solo_presente else nome,
                    "bersagli": [vista.nome(p, u.at) if b.get("nome") is None else str(b["nome"])
                                 for p, b in zip(su, u.bersagli or [])],
                    "esito": "" if solo_presente else vista.testo(u.esito or "", u.at, chi, *su),
                    **({"presente": True} if solo_presente else {})})
    return out


def _esito_scontro(s: Scontro) -> str:
    cbs = [c for c in ((s.state or {}).get("combattenti") or {}).values() if not c.get("padrone")]
    in_piedi = lambda lato: [c for c in cbs if (c.get("lato") == "alleati") == lato and c.get("vivo", True)  # noqa
                             and not c.get("uscito")]
    if s.active:
        return "in corso"
    if s.closed_at is None:  # D706: nato da una routine, aspetta di essere giocato
        return "in attesa"
    if not in_piedi(False):
        return "vittoria"
    if not in_piedi(True):
        return "sconfitta"
    return "chiuso"


def _scontri(db: Session, numero: int, vista: _Vista) -> list[dict]:
    out = []
    for s in db.scalars(select(Scontro).where(sessioni.nella(Scontro, numero)).order_by(Scontro.id)):
        cbs = list(((s.state or {}).get("combattenti") or {}).values())
        portatori = {c["id"]: PT.visto(db, c, SI.portatore(db, ST.portatore_di(c))) for c in cbs}
        pg = {p.id for p in portatori.values() if isinstance(p, Character)}
        # D423: anche uno scontro della sessione a cui un suo PG assisteva al tavolo (senza PG, o con un PG presente)
        if not vista.master and not (pg & vista.miei) and not (vista.presenti and (not pg or pg & vista.presenti)):
            continue

        def nome(c: dict) -> str:
            p = portatori.get(c["id"])
            return vista.dello_scontro(s, c["id"], p) if p is not None else str(c.get("nome") or c["id"])
        alleati = [c for c in cbs if c.get("lato") == "alleati"]
        nemici = [c for c in cbs if c.get("lato") != "alleati" and not c.get("padrone")]
        out.append({"id": s.id, "nome": s.name, "esito": _esito_scontro(s), "round": (s.state or {}).get("round"),
                    "ora_inizio": s.ora_inizio, "data_inizio": _data(db, s.ora_inizio),
                    "ora_fine": s.ora_fine, "data_fine": _data(db, s.ora_fine),
                    "durata_s": (s.ora_fine - s.ora_inizio) if s.ora_fine is not None and s.ora_inizio is not None
                    else None,
                    "alleati": [{"nome": nome(c), "a_terra": not c.get("vivo", True), "uscito": bool(c.get("uscito"))}
                                for c in alleati],
                    # B3 del 05/12: chi è inerme è sconfitto anche se poi è uscito; fugge solo chi esce in piedi
                    "sconfitti": [nome(c) for c in nemici if not c.get("vivo", True)],
                    "fuggiti": [nome(c) for c in nemici if c.get("uscito") and c.get("vivo", True)],
                    "in_piedi": [nome(c) for c in nemici if c.get("vivo", True) and not c.get("uscito")]})
    return out


def _sessione_della_data(db: Session, ora: int) -> int | None:
    """D450: la sessione a cui appartiene un'ora di gioco: quella la cui finestra la contiene (la più recente, se
    l'orologio è tornato indietro e due finestre si sovrappongono). None se nessuna la contiene."""
    for n in range(sessioni.corrente(db), 0, -1):
        f = sessioni.finestra(db, n)
        if f is not None and f[0] <= ora <= f[1]:
            return n
    return None


def _diario(db: Session, numero: int, vista: _Vista) -> list[dict]:
    """Le pagine della sessione che chi legge può leggere (le sue e quelle «gruppo»). D450: una pagina con la data di
    gioco è della sessione di quella data; senza data (o con una data che nessuna sessione contiene), di quella in cui
    è stata scritta."""
    q = select(JournalEntry).where(or_(JournalEntry.author_id == vista.user.id, JournalEntry.visibility == "gruppo"))
    nomi = {c.id: c.name for c in db.scalars(select(Character))}
    out = []
    for e in db.scalars(q):
        di = _sessione_della_data(db, e.ora_gioco) if e.ora_gioco is not None else None
        if (di if di is not None else e.sessione) != numero:
            continue
        out.append({"id": e.id, "titolo": e.title, "pg": nomi.get(e.char_id) if e.char_id else None,
                    "ora_gioco": e.ora_gioco, "data": _data(db, e.ora_gioco), "visibilita": e.visibility,
                    **({"scritta_nella_sessione": e.sessione} if e.sessione != numero else {})})
    return sorted(out, key=lambda x: (x["ora_gioco"] is None, x["ora_gioco"] or 0, x["id"]))


def _ricompense(db: Session, numero: int, vista: _Vista) -> list[dict]:
    out = []
    for r in db.scalars(select(Ricompensa).where(sessioni.nella(Ricompensa, numero)).order_by(Ricompensa.id)):
        if not vista.master and r.pg_id not in vista.miei:
            continue
        c = db.get(Character, r.pg_id)
        o = db.get(Oggetto, r.oggetto_id) if r.oggetto_id is not None else None
        s = db.get(Scontro, r.scontro_id) if r.scontro_id is not None else None
        out.append({"id": r.id, "pg_id": r.pg_id, "pg": c.name if c else "?", "exp_pct": r.exp_pct,
                    "oggetto_id": r.oggetto_id, "oggetto": o.voce.nome if o else None, "quantita": r.quantita,
                    "scontro_id": r.scontro_id, "scontro": s.name if s else None, "incontro_id": r.incontro_id,
                    "partecipazione_id": r.partecipazione_id,  # D509: l'EXP di una missione chiusa
                    "ora_gioco": r.ora_gioco})
    return out


def _cadute(db: Session, numero: int, vista: _Vista) -> list[dict]:
    """D450: chi è rimasto inerme e chi è stato rialzato negli scontri della sessione, nell'ordine in cui è successo,
    con chi l'ha fatto (vuoto se non si sa). Per un giocatore solo gli scontri che vede (`_scontri`), con i nomi della
    visione."""
    visibili = {x["id"] for x in _scontri(db, numero, vista)}
    out = []
    for s in db.scalars(select(Scontro).where(sessioni.nella(Scontro, numero)).order_by(Scontro.id)):
        if s.id not in visibili:
            continue
        cbs = (s.state or {}).get("combattenti") or {}

        def nome(cid: str | None) -> str | None:
            if not cid:
                return None
            c = cbs.get(cid)
            if c is None:
                return QUALCUNO
            p = PT.visto(db, c, SI.portatore(db, ST.portatore_di(c))) if ST.portatore_di(c) else None
            return vista.dello_scontro(s, cid, p) if p is not None else str(c.get("nome") or cid)
        for x in (s.state or {}).get("cadute") or []:
            out.append({"scontro_id": s.id, "scontro": s.name, "round": x.get("r"), "evento": x.get("ev"),
                        "chi": nome(x.get("chi")), "da": nome(x.get("da"))})
    return out


def _usi_magici(db: Session, numero: int, vista: _Vista) -> tuple[list[dict], list[dict]]:
    """D450: gli incantesimi improvvisati lanciati nella sessione e i backlash avvenuti (con la fascia). Chi legge li
    vede come i gesti (D423): quelli dei suoi PG per intero; quelli fatti al tavolo mentre un suo PG c'era (di chi non
    è un PG assente), con i nomi della visione; negli scontri, quelli degli scontri che vede."""
    visibili = None if vista.master else {x["id"] for x in _scontri(db, numero, vista)}
    nomi_fasce = _nomi_fasce(db)
    improvvisati, backlash = [], []
    q = select(UsoAbilita).where(sessioni.nella(UsoAbilita, numero)).order_by(UsoAbilita.id).limit(MAX_GESTI)
    for u in db.scalars(q):
        imp = USO.e_improvvisato(u)
        bl = u.backlash if isinstance(u.backlash, dict) else None
        avvenuto = bool(bl and bl.get("avvenuto") and (bl.get("fascia_chiave") or bl.get("fascia")))
        if not imp and not avvenuto:
            continue
        chi = _portatore_uso(db, u)
        mio = isinstance(chi, Character) and chi.id in vista.miei
        if not vista.master and not mio:
            if u.scontro_id is not None:
                if u.scontro_id not in (visibili or set()):
                    continue
            elif not vista.presenti or chi is None or vista.assente(chi):
                continue
        pieno = vista.master or mio
        nome = _nome_abilita(db, u)
        base = {"id": u.id, "ora_gioco": u.ora_gioco, "data": _data(db, u.ora_gioco), "chi": vista.nome(chi, u.at),
                "scontro_id": u.scontro_id, "abilita": nome if pieno else vista.abilita(chi, nome, u.at)}
        if imp:
            d = u.definizione or {}
            improvvisati.append({**base, **({"livello": d.get("livello_lancio")} if pieno else {})})
        if avvenuto:
            k = bl.get("fascia_chiave")
            backlash.append({**base, "fascia": k, "fascia_nome": nomi_fasce.get(k) or (k or "").capitalize(),
                             **({"gravita": bl.get("gravita"), "tiro": bl.get("tiro")} if pieno else {})})
    return improvvisati, backlash


def _nomi_fasce(db: Session) -> dict[str, str]:
    """{chiave della fascia: nome del suo status} (trovato dal flag, D391)."""
    from . import backlash as BL
    out = {}
    for f in BL.regole_di(db)["fasce"]:
        v = db.get(Voce, f["status_id"]) if f.get("status_id") is not None else None
        out[f["chiave"]] = v.nome if v is not None else f["chiave"].capitalize()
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
    improvvisati, backlash = _usi_magici(db, numero, vista)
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
            # D450: cadute e rialzi, improvvisati, backlash avvenuti
            "cadute": _cadute(db, numero, vista), "improvvisati": improvvisati, "backlash": backlash,
            # D419: i cambi di regola della sessione, solo per il Master
            **({"regole": regole.storia(db, numero)} if vista.master else {})}
