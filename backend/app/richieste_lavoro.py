"""**L'artigiano propone, il Master approva** (D644, D645, D664, D666): due tipi di richiesta di decisione (D13).

- `lavoro`: un giocatore, per un suo personaggio, propone un progetto: da che cosa parte e che cosa promette. Mentre lo
  compone legge dove arriverebbe (`stima`, D708). Scrive le parole e ciò che sa; ciò che lascia vuoto (l'abilità di una promessa, l'oggetto di base) lo mette
  il Master. Accettata, i pezzi nuovi e il progetto nascono nel catalogo e il personaggio ne ha il preset: da lì ci lavora
  quanto vuole senza chiedere di nuovo. Rifiutata, nel catalogo non resta niente. Un mestiere, un materiale o un'abilità che il
  catalogo non ha si nominano lì, e nascono insieme al progetto (D692, app/voci_nuove.py).
- `ricetta`: chi ha già fatto un progetto con le sue mani chiede di farne una ricetta. Il Master dice che cosa serve per
  usarla e che qualità ne esce. Accettata, il personaggio la sa: la rifà col bottone, e la può insegnare con un'offerta (D691).

Difficoltà e difetto di un pezzo e il grado richiesto li scrive solo il Master (D645, D663). Il giocatore indica soltanto ciò
che il suo personaggio conosce o ha in borsa; il resto lo dice a parole. Se parte da un oggetto di cui non ha il preset il
Master lo legge, e giudica lui (D10). Pezzi e progetti li scrive app/pezzi.py, ciò che si sa app/conoscenza.py.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB, al_posto, basi as BA, catalogo, conoscenza as CO, decisioni, segreti_influssi, lavoro as LV, oggetti, pezzi as PZ, pg_abilita as PA, voci_nuove as VN
from . import status_copia as SC
from .models import Abilita, CategoriaOggetto, Character, Lavoro, Movimento, OggettoIstanza, Opera, Progetto, Ticket, User, Voce

LAVORO, RICETTA = "lavoro", "ricetta"
Testo = Field("", max_length=4000)


class RichiestaNonValida(decisioni.DecisioneNonValida):
    pass


class NonPermesso(PermissionError):
    pass


# ---------------------------------------------------------------- il contenuto

class _Corpo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MaterialeProposto(_Corpo):
    oggetto_id: int
    quantita: int = Field(1, ge=1, le=oggetti.QUANTITA_MAX)


class EffettoProposto(_Corpo):
    cosa: Literal[PZ.EFFETTI]
    statistica_id: int | None = None
    abilita_id: int | None = None
    status_id: int | None = None
    valore: float | None = Field(None, gt=0, le=PZ.NUMERO_MAX, allow_inf_nan=False)


class RequisitoProposto(_Corpo):
    statistica_id: int
    valore: float = Field(gt=0, le=PZ.NUMERO_MAX, allow_inf_nan=False)


class PromessaProposta(_Corpo):
    """Un pezzo del catalogo (`pezzo_id`) oppure uno nuovo, con il suo nome. Abilità o statistica vuote = le dice il Master."""
    pezzo_id: int | None = None
    nome: str = Field("", max_length=120)
    descrizione: str = Testo
    abilita_id: int | None = None
    statistica_id: int | None = None
    ausiliarie: list[int] = Field([], max_length=PZ.AUSILIARIE_MAX)
    difficolta: float | None = Field(None, ge=0, le=PZ.NUMERO_MAX, allow_inf_nan=False)
    difetto_id: int | None = None
    deriva_da_id: int | None = None
    effetti: list[EffettoProposto] = Field([], max_length=PZ.EFFETTI_MAX)
    materiali: list[MaterialeProposto] = Field([], max_length=PZ.MATERIALI_MAX)

    @model_validator(mode="after")
    def _una_sola(self):
        self.nome = " ".join(self.nome.split())
        if (self.pezzo_id is None) == (not self.nome):
            raise ValueError("ogni promessa è un pezzo che c'è già oppure uno nuovo, con il suo nome")
        if self.pezzo_id is not None and self.model_fields_set - {"pezzo_id", "nome"} and self != PromessaProposta(pezzo_id=self.pezzo_id):
            raise ValueError("un pezzo che c'è già resta com'è")
        return self

    def campi(self) -> dict:
        """Ciò che ne scrive app/pezzi.py; un'abilità o una statistica ancora da dire non c'è."""
        d = self.model_dump(exclude={"pezzo_id", "nome", "descrizione"})
        return {k: v for k, v in d.items() if v is not None or k not in ("abilita_id", "statistica_id")}


class ContenutoLavoro(_Corpo):
    pg_id: int
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str = Testo
    rielabora: bool = False
    oggetto_id: int | None = None  # vuoto, se non rielabora = lo dice il Master
    categoria_id: int | None = None  # se rielabora: quali oggetti (D716); vuota = qualunque
    livello_richiesto: int | None = Field(None, ge=1, le=9999)
    quanti: int = Field(1, ge=1, le=PZ.COPIE_MAX)
    grado_richiesto: int | None = Field(None, ge=1, le=PZ.GRADO_MAX)
    deriva_da_id: int | None = None
    pezzi: list[PromessaProposta] = Field(min_length=1, max_length=PZ.PEZZI_MAX)
    requisiti: list[RequisitoProposto] = Field([], max_length=50)
    materiali: list[MaterialeProposto] = Field([], max_length=PZ.MATERIALI_MAX)
    nuove: list[VN.VoceNuova] = Field([], max_length=VN.MAX)  # D692: ciò che il catalogo non ha ancora

    @model_validator(mode="before")
    @classmethod
    def _senza_ambizione(cls, d):
        """Le proposte scritte prima di D708 avevano l'ambizione scelta a mano: non conta più."""
        return {k: v for k, v in d.items() if k != "rarita_id"} if isinstance(d, dict) else d

    @model_validator(mode="after")
    def _coerente(self):
        self.nome = " ".join(self.nome.split())
        if not self.nome:
            raise ValueError("dai un nome al progetto")
        if self.rielabora and (self.oggetto_id is not None or self.quanti != 1):
            raise ValueError("chi rielabora parte da una copia che ha già, una sola")
        if self.categoria_id is not None and not self.rielabora:
            raise ValueError("la categoria dice quali oggetti si rielaborano")
        nomi = [catalogo.norm(p.nome) for p in self.pezzi if p.pezzo_id is None]
        if len(set(nomi)) != len(nomi):
            raise ValueError("due promesse nuove hanno lo stesso nome")
        self.nuove = VN.coerenti(self.nuove, self._indicate())
        return self

    def _indicate(self) -> list[tuple[int | None, tuple[str, ...]]]:
        """Ogni id di un'abilità o di un oggetto nella proposta, con i tipi di voce nuova che lì vanno bene."""
        nuovi = [p for p in self.pezzi if p.pezzo_id is None]
        cosa, sa, da, difetto = ("oggetto",), ("skill",), ("skill", "passiva", "attiva"), ("passiva",)
        return [
            (self.oggetto_id, cosa), *((m.oggetto_id, cosa) for x in (self, *nuovi) for m in x.materiali),
            *((a, sa) for p in nuovi for a in (p.abilita_id, *p.ausiliarie)),
            *((e.abilita_id, da) for p in nuovi for e in p.effetti), *((p.difetto_id, difetto) for p in nuovi)]

    def campi(self) -> dict:
        return self.model_dump(include={"oggetto_id", "categoria_id", "livello_richiesto", "quanti", "grado_richiesto",
                                        "deriva_da_id", "requisiti", "materiali"})


class ContenutoRicetta(_Corpo):
    pg_id: int
    progetto_id: int
    grado_richiesto: int | None = Field(None, ge=1, le=PZ.GRADO_MAX)
    classe_id: int | None = None
    qualita_id: int | None = None
    opera_id: int | None = None


# ---------------------------------------------------------------- ciò che il giocatore può indicare

def _suo(db: Session, user: User, pg_id: int) -> Character:
    pg = db.get(Character, pg_id)
    if pg is None or pg.owner_id != user.id:  # di un personaggio non suo non deve sapere nulla
        raise NonPermesso()
    return pg


def _pg(db: Session, pg_id: int) -> Character:
    pg = db.get(Character, pg_id)
    if pg is None:
        raise RichiestaNonValida("Il personaggio non c'è più: rifiuta la richiesta.")
    return pg


def _voci(db: Session, ids) -> list[dict]:
    return [{"id": i, "nome": n} for i, n in db.execute(
        select(Voce.id, Voce.nome).where(Voce.id.in_(set(ids)), Voce.stato != "archiviata").order_by(Voce.nome_norm))]


def scelte(db: Session, user: User, pg_id: int) -> dict:
    """Ciò che un giocatore può mettere in una proposta indicandolo: quello che il suo personaggio conosce, sa fare o ha con
    sé. Il catalogo intero non si mostra: ciò che manca si nomina (D692) o si lascia al Master."""
    pg = _suo(db, user, pg_id)
    sa = CO.di(db, pg)
    prog = [p for p in PZ.progetti(db, [k.progetto_id for k in sa if k.progetto_id is not None]) if not p["archiviato"]]
    pz = [p for p in PZ.pezzi(db, [*(k.pezzo_id for k in sa if k.pezzo_id is not None),
                                   *(x["id"] for p in prog for x in p["pezzi"])]) if not p["archiviato"]]
    monete = {o.voce_id for o in oggetti.oggetti_valuta(db)}
    materiali = {m["oggetto_id"] for x in (*prog, *pz) for m in x["materiali"]}
    borsa = {i["oggetto_id"] for i in oggetti.di(db, pg)}
    cose = (borsa | materiali | {p["oggetto_id"] for p in prog if p["oggetto_id"] is not None}) - monete
    cose -= set(db.scalars(select(Opera.oggetto_id).where(Opera.oggetto_id.in_(cose))))
    cose |= {b["id"] for b in BA.di(db, pg) if b["manca"] is None}  # D666: una base che chiede un grado in più si ha e non si usa
    segreti = segreti_influssi.segreti(db)  # D723
    return {"abilita": _voci(db, [*(a["abilita_id"] for a in PA.di(db, pg) if a["abilita_id"] not in segreti), *(p["abilita_id"] for p in pz),
                                  *(a["id"] for p in pz for a in p["ausiliarie"])]),
            "statistiche": _voci(db, [int(s) for s in PA.statistiche_di(db, pg)] + [p["statistica_id"] for p in pz]
                                 + [r["statistica_id"] for p in prog for r in p["requisiti"]]),
            "oggetti": _voci(db, cose),
            "stati": _voci(db, [*(e["status_id"] for p in pz for e in p["effetti"]), *SC.con_flag(db, "soglia_durabilita"),
                                *SC.con_flag(db, "rotto")]),
            "categorie": _voci(db, db.scalars(select(CategoriaOggetto.voce_id))),
            "pezzi": [{"id": p["id"], "nome": p["nome"], "effetti": [e["testo"] for e in p["effetti"]]} for p in pz],
            "progetti": [{k: p[k] for k in ("id", "nome", "oggetto_id", "categoria_id", "livello_richiesto", "quanti", "pezzi",
                                            "requisiti", "materiali")} for p in prog],
            "ricette": sorted(da_chiedere(db, pg))}


def _solo_cio_che_sa(db: Session, user: User, c: ContenutoLavoro) -> None:
    s = {k: {x["id"] for x in v} for k, v in scelte(db, user, c.pg_id).items() if k != "ricette"}
    if c.grado_richiesto is not None or any(p.difficolta is not None or p.difetto_id is not None for p in c.pezzi):
        raise RichiestaNonValida("Difficoltà, difetti e grado richiesto li decide il Master.")
    usati = {"oggetti": [c.oggetto_id, *(m.oggetto_id for x in (c, *c.pezzi) for m in x.materiali)],
             "abilita": [x for p in c.pezzi for x in (p.abilita_id, *p.ausiliarie, *(e.abilita_id for e in p.effetti))],
             "statistiche": [*(r.statistica_id for r in c.requisiti),
                             *(x for p in c.pezzi for x in (p.statistica_id, *(e.statistica_id for e in p.effetti)))],
             "stati": [e.status_id for p in c.pezzi for e in p.effetti], "categorie": [c.categoria_id],
             "pezzi": [x for p in c.pezzi for x in (p.pezzo_id, p.deriva_da_id)], "progetti": [c.deriva_da_id]}
    if any(v.somiglia for v in c.nuove):
        raise RichiestaNonValida("A quali mestieri somiglia uno nuovo lo dice il Master.")
    nuove = {v.id for v in c.nuove}
    if any(x is not None and x not in s[k] and x not in nuove for k, v in usati.items() for x in v):
        raise RichiestaNonValida("Indica solo ciò che il personaggio conosce o ha con sé: il resto scrivilo a parole, e lo "
                                 "sceglie il Master.")


# ---------------------------------------------------------------- `lavoro`: il progetto proposto

def _da_dire(c: ContenutoLavoro) -> list[str]:
    """Ciò che il giocatore ha lasciato al Master e senza cui il progetto non nasce."""
    out = [] if c.rielabora or c.oggetto_id is not None else ["l'oggetto di base"]
    for p in c.pezzi:
        manca = [n for n, v in (("l'abilità", p.abilita_id), ("la statistica", p.statistica_id)) if v is None]
        if p.pezzo_id is None and manca:
            out.append(f"{' e '.join(manca)} di «{p.nome}»")
    return out


def _con_quelle_che_ci_sono(db: Session, c: ContenutoLavoro, *, tieni: bool) -> ContenutoLavoro:
    """La proposta con le voci nuove che il catalogo ha già al loro posto. Le altre restano (`tieni`) o si tolgono."""
    if not c.nuove:
        return c
    gia = {i: v.id for i, v in VN.gia_nel_catalogo(db, c.nuove).items()}
    d = VN.con_gli_id(c.model_dump(), lambda i: gia.get(i, i if tieni else None))
    return ContenutoLavoro.model_validate({**d, "nuove": [v.model_dump() for v in c.nuove if v.id not in gia] if tieni else []})


def _controlla(db: Session, c: ContenutoLavoro) -> None:
    """Ciò che app/pezzi.py rifiuterebbe, detto prima di scrivere."""
    c = _con_quelle_che_ci_sono(db, c, tieni=False)
    try:
        campi = c.campi()
        if not c.rielabora and c.oggetto_id is None:  # manca ancora: non è una rielaborazione
            del campi["oggetto_id"], campi["quanti"]
        PZ.controlla_progetto(db, {**campi, "pezzi": [p.pezzo_id for p in c.pezzi if p.pezzo_id is not None]})
        for p in c.pezzi:
            if p.pezzo_id is None:
                PZ.controlla_pezzo(db, p.campi())
    except PZ.PezzoNonValido as ex:
        raise RichiestaNonValida(str(ex)) from None


def _nomi_liberi(db: Session, c: ContenutoLavoro) -> None:
    for nome in VN.archiviate(db, c.nuove):
        raise RichiestaNonValida(f"«{nome}» c'è già nel catalogo ma è archiviata: cambia il nome, o rimettila in uso.")
    for tipo, nome in (("progetto", c.nome), *(("pezzo", p.nome) for p in c.pezzi if p.pezzo_id is None)):
        if catalogo.trova(db, tipo, nome) is not None:
            raise RichiestaNonValida(f"Nel catalogo c'è già un {tipo} «{nome}»: "
                                     + ("cambia il nome." if tipo == "progetto" else "scegli quello, oppure cambia il nome."))


def proponi_lavoro(db: Session, user: User, contenuto: dict, motivazione: str = "") -> Ticket:
    c: ContenutoLavoro = decisioni._valida(decisioni._tipo(LAVORO), contenuto)  # type: ignore[assignment]
    pg = _suo(db, user, c.pg_id)
    _solo_cio_che_sa(db, user, c)
    _controlla(db, c)
    testo = f"{pg.name} propone un progetto: «{c.nome}»." + (f"\n\n{motivazione}" if motivazione else "")
    return decisioni.proponi(db, LAVORO, c.model_dump(mode="json"), autore_tipo="giocatore", autore_id=user.id,
                             titolo=f"Progetto: {c.nome} ({pg.name})", testo=testo[:5000], char_id=pg.id)


def _esegui_lavoro(db: Session, tk: Ticket, c: ContenutoLavoro) -> dict:
    pg = _pg(db, c.pg_id)
    manca = _da_dire(c)
    if manca:
        raise RichiestaNonValida(f"Manca ancora {', '.join(manca)}: scrivilo accettando con modifiche.")
    _nomi_liberi(db, c)
    try:
        mappa, nate = VN.nascono(db, c.nuove, creata_da=tk.author_id)
        for p in c.pezzi:  # un difetto resta un segreto del Master (D663): nella richiesta chiusa ne va l'id, non il nome
            p.difetto_id = mappa.get(p.difetto_id, p.difetto_id)
        c.nuove = VN.coerenti(c.nuove, c._indicate())
        nate = [x for x in nate if x["id"] in {mappa[v.id] for v in c.nuove}]
        c = ContenutoLavoro.model_validate(VN.con_gli_id(c.model_dump(), mappa.get))
        ids = [p.pezzo_id if p.pezzo_id is not None else
               PZ.crea_pezzo(db, p.nome, descrizione=p.descrizione, creata_da=tk.author_id, **p.campi()).voce_id for p in c.pezzi]
        r = PZ.crea_progetto(db, c.nome, descrizione=c.descrizione, creata_da=tk.author_id, pezzi=ids, **c.campi())
        CO.impara_progetto(db, pg, r.voce_id, CO.PRESET)
    except (oggetti.OggettoNonValido, AB.AbilitaNonValida) as ex:
        raise RichiestaNonValida(str(ex)) from None
    return {"progetto_id": r.voce_id, "nome": c.nome, "pezzi": ids, "pg_id": pg.id, "pg": pg.name, "nate": nate}


# ---------------------------------------------------------------- `ricetta`: la creazione che diventa una ricetta

def _fatto_a_mano(db: Session, pg: Character, progetto_id: int) -> list[int]:
    """Gli oggetti usciti dai lavori a mano di quel personaggio con quel progetto, confermati dal Master. Se il progetto aggiusta
    soltanto non nasce niente di nuovo: sono quelli aggiustati (D716)."""
    fatti = list(db.scalars(select(Opera.oggetto_id).join(Lavoro, Lavoro.id == Opera.lavoro_id)
                           .where(Lavoro.portatore_id == pg.portatore_id, Lavoro.progetto_id == progetto_id,
                                  Lavoro.stato == "concluso", Lavoro.bottone.is_(False)).order_by(Opera.oggetto_id)))
    if not fatti:  # ciò che si è raccolto è l'oggetto del catalogo, com'è
        fatti = sorted(set(db.scalars(select(Movimento.oggetto_id).join(Lavoro, Lavoro.id == Movimento.lavoro_id).where(
            Lavoro.portatore_id == pg.portatore_id, Lavoro.progetto_id == progetto_id, Lavoro.stato == "concluso",
            Lavoro.bottone.is_(False), Lavoro.rielabora.is_(False), Movimento.causa == "lavoro", Movimento.a_portatore_id.is_not(None)))))
    if not fatti:  # smontando la copia non c'è più (D718): resta ciò che è uscito
        fatti = sorted(set(db.scalars(select(Movimento.oggetto_id).join(Lavoro, Lavoro.id == Movimento.lavoro_id).where(
            Lavoro.portatore_id == pg.portatore_id, Lavoro.progetto_id == progetto_id, Lavoro.stato == "concluso", Lavoro.bottone.is_(False),
            Lavoro.rielabora.is_(True), Lavoro.istanza_id.is_(None), Movimento.causa == "lavoro", Movimento.a_portatore_id.is_(None)))))
    return fatti or sorted(set(db.scalars(
        select(OggettoIstanza.oggetto_id).join(Lavoro, Lavoro.istanza_id == OggettoIstanza.id)
        .where(Lavoro.portatore_id == pg.portatore_id, Lavoro.progetto_id == progetto_id, Lavoro.rielabora.is_(True),
               Lavoro.stato == "concluso", Lavoro.bottone.is_(False)))))


def _aperta(db: Session, pg_id: int, progetto_id: int) -> bool:
    return any((t.contenuto or {}).get("progetto_id") == progetto_id for t in db.scalars(
        select(Ticket).where(Ticket.decisione_tipo == RICETTA, Ticket.char_id == pg_id, Ticket.status.in_(decisioni.APERTE))))


def da_chiedere(db: Session, pg: Character) -> set[int]:
    """I progetti di cui il personaggio può chiedere la ricetta adesso."""
    presi = [k.progetto_id for k in CO.di(db, pg) if k.come == CO.PRESET]
    return {p["id"] for p in PZ.progetti(db, presi) if not p["archiviato"] and _fatto_a_mano(db, pg, p["id"])
            and not _aperta(db, pg.id, p["id"])}


def proponi_ricetta(db: Session, user: User, pg_id: int, progetto_id: int, motivazione: str = "") -> Ticket:
    """I valori di partenza li mette il programma: il grado consigliato (A16), mai sopra quello di chi la inventa, che
    altrimenti non potrebbe più lavorare al suo progetto; il resto com'è già scritto sul progetto."""
    pg = _suo(db, user, pg_id)
    k = CO.del_progetto(db, pg, progetto_id)
    if k is None:
        raise RichiestaNonValida("Il personaggio non conosce questo progetto.")
    pr = PZ.progetti(db, [progetto_id])[0]
    if k.come == CO.RICETTA:
        raise RichiestaNonValida(f"{pg.name} sa già la ricetta «{pr['nome']}».")
    if pr["archiviato"]:
        raise RichiestaNonValida(f"«{pr['nome']}» è archiviato.")
    if not _fatto_a_mano(db, pg, progetto_id):
        raise RichiestaNonValida(f"Prima fai «{pr['nome']}» a mano: una ricetta nasce da una creazione riuscita.")
    if _aperta(db, pg.id, progetto_id):
        raise RichiestaNonValida(f"La ricetta di «{pr['nome']}» è già stata chiesta: aspetta il Master.")
    grado = pr["grado_richiesto"]
    if grado is None and pr["grado_suggerito"] is not None and pr["mestiere_id"] is not None:
        grado = min(pr["grado_suggerito"], PA.grado_proprio(db, pg, pr["mestiere_id"])) or None
    c = ContenutoRicetta(pg_id=pg.id, progetto_id=progetto_id, grado_richiesto=grado, classe_id=pr["classe_id"],
                         qualita_id=pr["qualita_id"], opera_id=pr["opera_id"])
    testo = f"{pg.name} vuole fare di «{pr['nome']}» una ricetta." + (f"\n\n{motivazione}" if motivazione else "")
    return decisioni.proponi(db, RICETTA, c.model_dump(mode="json"), autore_tipo="giocatore", autore_id=user.id,
                             titolo=f"Ricetta: {pr['nome']} ({pg.name})", testo=testo[:5000], char_id=pg.id)


def _progetto_di(db: Session, c: ContenutoRicetta) -> dict:
    pr = next(iter(PZ.progetti(db, [c.progetto_id])), None)
    if pr is None or pr["archiviato"]:
        raise RichiestaNonValida("Il progetto non c'è più, o è archiviato: rifiuta la richiesta.")
    return pr


def _esegui_ricetta(db: Session, tk: Ticket, c: ContenutoRicetta) -> dict:
    pg, pr = _pg(db, c.pg_id), _progetto_di(db, c)
    campi = {"grado_richiesto": c.grado_richiesto, "classe_id": c.classe_id, "qualita_id": c.qualita_id}
    # con un'altra qualità l'opera di prima non vale più: resta solo se il Master ne ha scelta un'altra
    if c.qualita_id == pr["qualita_id"] or c.opera_id != pr["opera_id"]:
        campi["opera_id"] = c.opera_id
    try:
        PZ.modifica_progetto(db, c.progetto_id, **campi)
        CO.impara_progetto(db, pg, c.progetto_id, CO.RICETTA)
    except oggetti.OggettoNonValido as ex:
        raise RichiestaNonValida(str(ex)) from None
    return {"progetto_id": c.progetto_id, "nome": pr["nome"], "pg_id": pg.id, "pg": pg.name}


# ---------------------------------------------------------------- ciò che serve per decidere (D13)

def _quote(righe, nomi) -> str:
    return ", ".join(f"{m.quantita} {nomi.get(m.oggetto_id, '?')}" for m in righe)


def _nomi_di(db: Session, c: ContenutoLavoro) -> dict[int, str]:
    ids = [c.oggetto_id, *(r.statistica_id for r in c.requisiti)]
    for x in (c, *c.pezzi):
        ids += [m.oggetto_id for m in x.materiali]
    for p in c.pezzi:
        ids += [p.abilita_id, p.statistica_id, *p.ausiliarie, *(e.statistica_id or e.abilita_id or e.status_id for e in p.effetti)]
    return {**PZ._nomi(db, ids), **{v.id: v.nome for v in c.nuove}}


def _valgono(db: Session, c: ContenutoLavoro) -> dict[int, int | None]:
    """D697: a quale rarità vale ogni abilità che una promessa dà all'oggetto."""
    return dict(db.execute(select(Abilita.voce_id, Abilita.rarita_id).where(
        Abilita.voce_id.in_({e.abilita_id for p in c.pezzi for e in p.effetti if e.abilita_id is not None}))).tuples().all())


def _promessa(p: PromessaProposta, nomi: dict[int, str], valgono: dict[int, int | None]) -> dict:
    """Una promessa con i nomi accanto agli id, come la manda `pezzi.pezzi`."""
    return {"nome": p.nome, "descrizione": p.descrizione, "abilita_id": p.abilita_id, "statistica_id": p.statistica_id,
            "abilita_nome": nomi.get(p.abilita_id), "statistica_nome": nomi.get(p.statistica_id), "difficolta": p.difficolta,
            "ausiliarie": [{"id": a, "nome": nomi.get(a, "?")} for a in p.ausiliarie],
            "effetti": [{**e.model_dump(), "rarita_id": valgono.get(e.abilita_id), "testo": PZ.testo_effetto({**e.model_dump(), "nome": nomi.get(e.statistica_id or e.abilita_id or e.status_id, "")})}
                        for e in p.effetti],
            "materiali": [{"oggetto_id": m.oggetto_id, "nome": nomi.get(m.oggetto_id, "?"), "quantita": m.quantita} for m in p.materiali]}


def _righe_lavoro(db: Session, c: ContenutoLavoro, *, master: bool = False) -> list[tuple[str, str]]:
    """Con `master`, anche i conti: quanto è difficile ogni promessa e quante volte il personaggio ce la fa."""
    nuove = _righe_nuove(db, c, master=master)
    if master:
        c = _con_quelle_che_ci_sono(db, c, tieni=True)
    pg = db.get(Character, c.pg_id)
    cat = {p["id"]: p for p in PZ.pezzi(db, [p.pezzo_id for p in c.pezzi if p.pezzo_id is not None])}
    nomi = _nomi_di(db, c)
    base = "rielabora un oggetto che ha già" + (f", di «{nomi.get(c.categoria_id, '?')}»" if c.categoria_id is not None else "") if c.rielabora else "un oggetto da scegliere" if c.oggetto_id is None else nomi.get(c.oggetto_id, "un oggetto che non c'è più")
    if pg is not None and c.oggetto_id is not None and c.oggetto_id > 0:
        suoi = [k.progetto_id for k in CO.di(db, pg) if k.progetto_id is not None]
        if db.scalar(select(Progetto.voce_id).where(Progetto.voce_id.in_(suoi), Progetto.oggetto_id == c.oggetto_id).limit(1)) is None \
                and all(k.base_id != c.oggetto_id for k in CO.di(db, pg)):
            base += f" ({pg.name} non ne ha il preset)"
    righe = [("Per", pg.name if pg else "un personaggio che non c'è più"), ("Progetto", c.nome)]
    if c.descrizione.strip():
        righe.append(("Descrizione", c.descrizione.strip()))
    righe.append(("Parte da", base))
    if c.quanti > 1:
        righe.append(("Ne escono", str(c.quanti)))
    if c.livello_richiesto or c.requisiti:
        righe.append(("Per chi", ", ".join([*([f"livello {c.livello_richiesto}"] if c.livello_richiesto else []),
                                             *(f"{nomi.get(r.statistica_id, '?')} {PZ.n(r.valore)}" for r in c.requisiti)])))
    if c.materiali:
        righe.append(("Materiali della base", _quote(c.materiali, nomi)))
    pz = [cat.get(p.pezzo_id) if p.pezzo_id is not None else _promessa(p, nomi, _valgono(db, c)) for p in c.pezzi]
    senza = ("un'abilità da scegliere", "una statistica da scegliere")
    conti = {}
    if master and pg is not None:
        s = _stima(db, pg, c, pz)
        conti = {x["pezzo_id"]: x for x in s["promesse"]}
        righe.append(("Arriverebbe a", testo_stima(s)))
    for i, (x, p) in enumerate(zip(pz, c.pezzi)):
        if x is None:
            righe.append(("Pezzo", "uno che non c'è più"))
            continue
        aiuti = ", ".join(a["nome"] for a in x["ausiliarie"])
        parti = [x["descrizione"].strip(), f"si fa con {x['abilita_nome'] or senza[0]} e {x['statistica_nome'] or senza[1]}",
                 f"aiutano {aiuti}" if aiuti else "", *(e["testo"] for e in x["effetti"]),
                 "consuma " + ", ".join(f"{m['quantita']} {m['nome']}" for m in x["materiali"]) if x["materiali"] else ""]
        if (s := conti.get(i)) is not None and not s["manca"]:
            parti.append(f"difficoltà {PZ.n(s['difficolta'])}; {pg.name} è al grado {PA.grado_proprio(db, pg, x['abilita_id'])}: "
                         f"riesce {s['riesce']} volte su 100")
        righe.append(("Pezzo che c'è già" if p.pezzo_id is not None else "Promessa", " · ".join([f"«{x['nome']}»", *filter(None, parti)])))
    return righe + nuove


def _righe_nuove(db: Session, c: ContenutoLavoro, *, master: bool) -> list[tuple[str, str]]:
    """D692: ciò che nascerebbe con il progetto. Se c'è già, o se ha nomi vicini, lo si dice solo al Master."""
    gia = VN.gia_nel_catalogo(db, c.nuove) if master else {}
    nomi = PZ._nomi(db, [s.abilita_id for v in c.nuove for s in v.somiglia])
    righe = []
    for v in c.nuove:
        testo = f"«{v.nome}», {VN.TIPI[v.tipo][2].lower()}"
        if v.id in gia:
            righe.append(("C'è già nel catalogo", f"{testo}: vale «{gia[v.id].nome}»"))
            continue
        vicini = VN.simili(db, v) if master else []
        righe.append(("Nasce nel catalogo", " · ".join(filter(None, [
            testo, v.descrizione.strip(), *(f"{PZ.NOMI_LEGAMI[s.legame].lower()} con {nomi.get(s.abilita_id, '?')}" for s in v.somiglia),
            "nomi vicini: " + ", ".join(vicini) if vicini else ""]))))
    return righe


def _stima(db: Session, pg: Character, c: ContenutoLavoro, pz: list[dict | None]) -> dict:
    """D708: dove arriverebbe la proposta, nelle mani di quel personaggio. Ogni promessa ha per id il suo posto nell'elenco."""
    nomi = {**PZ._nomi(db, [m.oggetto_id for m in c.materiali]), **{v.id: v.nome for v in c.nuove}}
    return LV.stima_di(db, pg, pezzi=[{**x, "id": i, "noto": c.pezzi[i].pezzo_id} for i, x in enumerate(pz) if x is not None], oggetto_id=c.oggetto_id,
                       requisiti={r.statistica_id: r.valore for r in c.requisiti}, livello=c.livello_richiesto, quanti=c.quanti,
                       materiali=[{"oggetto_id": m.oggetto_id, "nome": nomi.get(m.oggetto_id, "?"), "quantita": m.quantita} for m in c.materiali])


def testo_stima(s: dict) -> str:
    """«Non comune, riesce 72 volte su 100, non sa ancora che cosa portano: Mithril»."""
    return ", ".join(filter(None, [s["rarita"] or "nessuna rarità", f"tutte riescono {s['riesce']} volte su 100" if s["riesce"] is not None else "",
                                   f"non sa ancora che cosa portano: {', '.join(s['incognite'])}" if s["incognite"] else ""]))


def stima(db: Session, user: User, contenuto: dict) -> dict:
    """La stima mentre si compone, senza mandare niente: al giocatore con le stesse regole di una proposta."""
    c: ContenutoLavoro = decisioni._valida(decisioni._tipo(LAVORO), contenuto)  # type: ignore[assignment]
    if user.role == "master":
        pg = _pg(db, c.pg_id)
    else:
        pg = _suo(db, user, c.pg_id)
        _solo_cio_che_sa(db, user, c)
    c = _con_quelle_che_ci_sono(db, c, tieni=True)
    cat = {p["id"]: p for p in PZ.pezzi(db, [p.pezzo_id for p in c.pezzi if p.pezzo_id is not None])}
    return _stima(db, pg, c, [cat.get(p.pezzo_id) if p.pezzo_id is not None else _promessa(p, _nomi_di(db, c), _valgono(db, c)) for p in c.pezzi])


def _righe_ricetta(db: Session, c: ContenutoRicetta) -> list[tuple[str, str]]:
    pg = db.get(Character, c.pg_id)
    pr = next(iter(PZ.progetti(db, [c.progetto_id])), None)
    if pg is None or pr is None:
        return [("Ricetta", "il personaggio o il progetto non c'è più")]
    fatti = _fatto_a_mano(db, pg, c.progetto_id)
    nomi, qual = PZ._nomi(db, [*fatti, c.classe_id, c.qualita_id, c.opera_id]), al_posto.qualita(db, fatti)
    grado = "nessuno" if c.grado_richiesto is None else f"{c.grado_richiesto} in {pr['mestiere_nome']}"
    if pr["grado_suggerito"] is not None and pr["grado_suggerito"] != c.grado_richiesto:
        grado += f" (il programma consiglia {pr['grado_suggerito']})"
    return [("Per", pg.name), ("Progetto", pr["nome"]),
            ("Pezzi", ", ".join(x["nome"] for x in pr["pezzi"])),
            ("Fatti a mano", ", ".join(f"{nomi.get(x, '?')}{f' ({qual[x]})' if x in qual else ''}" for x in fatti) or "nessuno"),
            ("Grado per usarla", grado), ("Classe per usarla", nomi.get(c.classe_id, "nessuna")),
            ("Qualità che ne esce", nomi.get(c.qualita_id, "quella di base")),
            *([("Ne esce", nomi.get(c.opera_id, "?"))] if c.opera_id is not None else [])]


def contesto(db: Session, tk: Ticket, *, master: bool) -> dict:
    """{righe [[etichetta, valore]…], avviso ("" oppure perché così com'è non si può accettare)}, con i nomi accanto agli id.
    Di una richiesta accettata con modifiche si spiega il contenuto eseguito."""
    if tk.decisione_tipo not in (LAVORO, RICETTA):
        raise RichiestaNonValida("Non è la richiesta di un artigiano.")
    lavoro = tk.decisione_tipo == LAVORO
    try:
        c = (ContenutoLavoro if lavoro else ContenutoRicetta).model_validate((tk.esito or {}).get("contenuto") or tk.contenuto or {})
    except ValueError:
        return {"righe": [], "avviso": "Il contenuto non rispetta più lo schema: rifiuta la richiesta."}
    aperta, avviso = tk.status in decisioni.APERTE, ""
    if aperta and master:
        try:
            _pg(db, c.pg_id)
            if not lavoro:
                _progetto_di(db, c)
            else:
                _controlla(db, c)
                manca = _da_dire(c)
                if manca:
                    avviso = f"Da scegliere: {', '.join(manca)}."
                _nomi_liberi(db, c)
        except RichiestaNonValida as ex:
            avviso = " ".join(filter(None, (avviso, str(ex))))
    return {"righe": _righe_lavoro(db, c, master=master and aperta) if lavoro else _righe_ricetta(db, c), "avviso": avviso}


decisioni.registra(LAVORO, ContenutoLavoro, _esegui_lavoro)
decisioni.registra(RICETTA, ContenutoRicetta, _esegui_ricetta)
