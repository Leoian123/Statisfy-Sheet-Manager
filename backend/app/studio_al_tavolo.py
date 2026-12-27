"""**Studiare al tavolo** (D719, D719-T; revisione 0181): un oggetto si apre, resta aperto mentre il tempo passa, si chiude.

- **Aperto** (`libro_aperto`, letto da app/libro_aperto.py), vale ciò che l'oggetto, e gli status messi su quella copia, concedono a
  chi lo studia (D703, D714). Non serve altro codice: sono concessioni, e valgono fuori e dentro uno scontro.
- **Il tempo conta** ovunque passi: con `tempo.avanza_tempo` (`_dopo_il_tempo`) e con i turni di uno scontro (`nello_scontro`).
- **Al primo danno** di uno status dell'oggetto il tempo che il Master fa passare si ferma per tutti (`si_ferma`), una volta per
  status: da lì chi studia sa che cosa rischia.
- **Si chiude** quando vuole chi studia, se niente lo trattiene (`trattiene`, D703); il Master sempre; e da sé quando il portatore è a
  terra o non ha più la copia. Allora i punti di ciò che ha studiato diventano una proposta per il Master (D66, D702).
- Chi ha un oggetto aperto non lavora e non salta in avanti nel tempo: prima lo chiude (`lavoro._libero`, `recupero._controlla`).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from typing import NamedTuple

from pydantic import BaseModel, ConfigDict, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import caccia, catalogo, catena, concessioni, decisioni, oggetti, presenti, rules, studio, tempo
from . import libro_aperto as LA
from . import oggetto_insegna as OI
from . import pg_abilita as PA
from . import portatore as PT
from . import progresso_proposto as PP
from . import status_copia as SC
from . import status_istanze as SI
from .models import Character, LibroAperto, LibroApertoColpo, OggettoIstanza, PgAbilita, Ticket

TRATTIENE = caccia.TRATTIENE


class StudioNonValido(ValueError):
    pass


class ApreCorpo(BaseModel):
    """Che cosa si apre: una copia sua (`copia_id`) oppure un oggetto non suo (`oggetto_id`), e che cosa ci studia."""
    model_config = ConfigDict(extra="forbid")
    copia_id: int | None = None
    oggetto_id: int | None = None
    abilita_id: int | None = None

    @model_validator(mode="after")
    def _uno(self):
        if (self.copia_id is None) == (self.oggetto_id is None):
            raise ValueError("indica una copia (copia_id) oppure un oggetto del catalogo (oggetto_id)")
        return self


class Fermata(NamedTuple):
    secondi: int  # fra quanto
    chi: list  # chi studia ed è colpito allora


# ---------------------------------------------------------------- aprire e chiudere

def abilita_da_studiare(db: Session, pg: Character) -> list[dict]:
    """Le abilità del PG che salgono di grado, per nome: [{id, nome}]."""
    out = {x["abilita_id"]: x["nome"] for x in PA.di(db, pg) if x["tipo"] in PA.CON_SPECIALIZZAZIONI}
    return [{"id": i, "nome": n} for i, n in sorted(out.items(), key=lambda x: x[1].casefold())]


def trattenuto(db: Session, p) -> bool:
    return SI.con_flag_addosso(db, p, TRATTIENE)


def apri(db: Session, p, *, copia_id: int | None = None, oggetto_id: int | None = None, abilita_id: int | None = None) -> list[str]:
    """Il portatore apre una copia sua (`copia_id`), oppure un oggetto non suo (`oggetto_id`: una biblioteca, un amico), senza ciò che
    qualcuno ha messo su una copia (D714). `abilita_id` = che cosa ci studia. Ritorna le note."""
    if LA.riga(db, p.portatore_id) is not None:
        raise StudioNonValido(f"{SI.nome_di(p)} ha già qualcosa di aperto: prima lo chiude.")
    if a_terra(p):
        raise StudioNonValido(f"{SI.nome_di(p)} è a terra.")
    if copia_id is not None:
        c = db.get(OggettoIstanza, copia_id)
        if c is None or c.portatore_id != p.portatore_id:
            raise StudioNonValido(f"{SI.nome_di(p)} non ha questo oggetto.")
        oggetto_id = c.oggetto_id
    elif oggetti.definizione(db, oggetto_id) is None:
        raise StudioNonValido("Che cosa apre: una sua copia, o un oggetto del catalogo.")
    if abilita_id is not None and (not isinstance(p, Character) or abilita_id not in {x["id"] for x in abilita_da_studiare(db, p)}):
        raise StudioNonValido("Si studia un'abilità che il personaggio ha e che sale di grado.")
    prima = concessioni.istantanea(db, p)
    ora = presenti.presente(db, p) if isinstance(p, Character) else tempo.ora_di_gioco(db)
    db.add(LibroAperto(portatore_id=p.portatore_id, oggetto_id=oggetto_id, copia_id=copia_id, sua_copia=copia_id is not None,
                       abilita_id=abilita_id, da_ora=ora))
    db.flush()
    return concessioni.dopo_il_cambio(db, p, prima)


def chiudi(db: Session, p, *, forza: bool = False) -> list[str]:
    """Lo studio finisce, e ciò che si è studiato diventa una proposta per il Master. `forza`: anche se qualcosa lo trattiene (il
    Master, chi cade, chi non ha più la copia). Ritorna le note."""
    r = LA.riga(db, p.portatore_id)
    if r is None:
        raise StudioNonValido(f"{SI.nome_di(p)} non ha niente di aperto.")
    if not forza and trattenuto(db, p):
        raise StudioNonValido(f"{SI.nome_di(p)} non riesce a chiudere «{catalogo.nome(db, r.oggetto_id)}»: qualcosa lo trattiene.")
    note = _proponi(db, p, r) if isinstance(p, Character) else []
    db.delete(r)
    db.flush()
    return concessioni.persa(db, p) + note


def a_terra(p) -> bool:
    vita, massimo = caccia.vita_di(p)
    return massimo > 0 and vita <= 0  # chi non ha punti vita (un PNG senza scheda) non è a terra


def _proponi(db: Session, pg: Character, r: LibroAperto) -> list[str]:
    ist = db.scalar(select(PgAbilita).where(PgAbilita.portatore_id == pg.portatore_id, PgAbilita.abilita_id == r.abilita_id)
                    .order_by(PgAbilita.concessione_id.is_not(None), PgAbilita.id)) if r.abilita_id is not None else None
    ist = PA.personale_di(db, PA.nodo_di(db, ist), crea=True) if ist is not None else None
    if ist is None or r.letto_s <= 0:
        return []
    fonti, punti = studio.da_proporre(db, pg, r.abilita_id, {r.oggetto_id: r.letto_s})
    if punti is not None and round(punti, 2) <= 0:  # letto troppo poco, o niente di nuovo: non c'è che cosa decidere
        return []
    autore = PP.autore(db)
    if autore is None:
        return []
    ora = presenti.presente(db, pg)
    quanto = rules.durata_testo(r.letto_s if r.letto_s < 60 else round(r.letto_s / 60) * 60)
    nome, cosa = catalogo.nome(db, r.abilita_id) or "", catalogo.nome(db, r.oggetto_id) or ""
    c = {"pg_id": pg.id, "da": min(r.da_ora, ora), "a": ora, "studio_s": r.letto_s, "righe": [
        {"istanza_id": ist.id, "abilita_id": r.abilita_id, "nome": nome, "usi": 1, "fonti": fonti,
         "punti": min(PP.PUNTI_MAX, round(punti, 2)) if punti is not None else None}]}
    testo = (f"{pg.name} ha studiato «{nome}» con «{cosa}» per {quanto}. "
             + ("I punti scritti sono una proposta, da quanto ne ha capito (D702): accettali così, o cambiali."
                if punti is not None else "L'oggetto non dice quanto è difficile: i punti li scrivi tu (D66)."))
    decisioni.proponi(db, PP.TIPO, c, autore_tipo="sistema", autore_id=autore, titolo=f"Progresso dallo studio: {pg.name}",
                      testo=testo[:5000], char_id=pg.id, destinatario_id=pg.owner_id)
    return [f"Ha studiato per {quanto}: il progresso lo decide il Master."]


def _perso(db: Session, p) -> list[str]:
    nome = catalogo.nome(db, LA.riga(db, p.portatore_id).oggetto_id)
    return [f"{SI.nome_di(p)} non studia più «{nome}»: non ha più quella copia.", *chiudi(db, p, forza=True)]


LA.ALLA_PERDITA.append(_perso)


# ---------------------------------------------------------------- il tempo che passa

def _suoi(db: Session, p, r: LibroAperto) -> set[int]:
    """L'oggetto aperto e gli status messi su quella copia (con ciò da cui derivano): da chi viene ciò che colpisce chi studia."""
    out = {r.oggetto_id}
    if r.copia_id is not None:
        gen = catena.genitori(db)
        out |= {a for x in SC.di(db, [r.copia_id]).get(r.copia_id, []) for a in catena.catena_di(gen, x.status_id)}
    return out


def _colpiscono(db: Session, p, r: LibroAperto) -> dict[int, int]:
    """{status: fra quanti secondi} dei danni a turno che vengono da ciò che studia."""
    suoi = _suoi(db, p, r)
    return SI.prossimi_danni(db, p, lambda origine: origine in suoi)


def si_ferma(db: Session, portatori: list, secondi: int) -> Fermata | None:
    """**Al primo danno il tempo si ferma** (D719): entro `secondi`, il primo istante in cui uno status dell'oggetto aperto colpisce
    per la prima volta chi lo studia. Lo chiede chi fa passare il tempo per tutti, prima di farlo passare."""
    quando: dict[int, list] = {}
    for p in portatori:
        r = LA.riga(db, p.portatore_id)
        if r is None or LA.di(db, p.portatore_id) is None or a_terra(p):
            continue
        gia = {x.status_id for x in r.colpi}
        nuovi = [s for sid, s in _colpiscono(db, p, r).items() if sid not in gia]
        if nuovi:
            quando.setdefault(min(nuovi), []).append(p)
    primo = min(quando, default=None)
    return Fermata(primo, quando[primo]) if primo is not None and primo < secondi else None


def passa(db: Session, portatori: list, secondi: int, contesto_id: int) -> tuple[list[dict], int, dict | None]:
    """**Il Master fa passare il tempo per tutti**: `tempo.avanza_tempo`, fermandosi al primo danno di un oggetto aperto. Ritorna
    (gli esiti, i secondi passati davvero, `fermata`: {secondi_chiesti, chi: [nomi], testo} o None)."""
    for p in portatori:
        if LA.riga(db, p.portatore_id) is not None and a_terra(p):  # caduto per altre vie: non sta leggendo
            chiudi(db, p, forza=True)
    fe = presenti.fermi(db)
    f = si_ferma(db, [p for p in portatori if not (isinstance(p, Character) and p.id in fe)], secondi)
    passati = f.secondi if f is not None else secondi
    libri = {p.portatore_id: catalogo.nome(db, LA.riga(db, p.portatore_id).oggetto_id) for p in (f.chi if f is not None else [])}
    esiti = tempo.avanza_tempo(db, portatori, passati, contesto_id)
    if f is None:
        return esiti, passati, None
    chi = [SI.nome_di(p) for p in f.chi]
    testo = "; ".join(f"«{libri[p.portatore_id]}» colpisce {SI.nome_di(p)}" for p in f.chi)
    return esiti, passati, {"secondi_chiesti": secondi, "chi": chi,
                            "testo": f"{testo}: il tempo si è fermato dopo {rules.durata_testo(passati)} su {rules.durata_testo(secondi)}."}


def _segna(db: Session, r: LibroAperto, colpiti: set[int]) -> None:
    gia = {x.status_id for x in r.colpi}
    r.colpi += [LibroApertoColpo(status_id=i) for i in sorted(colpiti - gia)]


def _dopo_il_tempo(db: Session, p, secondi: int, esito: dict, caduto: int | None) -> None:
    """Il tempo è passato per chi studia: si conta, si ricorda che cosa l'ha colpito, e chi è caduto ha finito lì, anche se poi
    ha recuperato qualche punto vita."""
    r = LA.riga(db, p.portatore_id)
    if r is None or LA.di(db, p.portatore_id) is None:
        return
    d = esito.get("durata_status") or {}
    suoi = _colpiscono(db, p, r)
    _segna(db, r, {t["status_id"] for t in d.get("scatti") or [] if t["status_id"] in suoi})
    r.letto_s += int(secondi if caduto is None else caduto)  # da terra non si legge
    db.flush()
    if caduto is not None or a_terra(p):
        chiudi(db, p, forza=True)


tempo.DOPO.append(_dopo_il_tempo)


def nello_scontro(db: Session, portatori: list, secondi: int) -> None:
    """Dopo un'azione di uno scontro: i round passati contano per chi studia, e chi è a terra ha finito. In uno scontro il tempo passa
    un turno alla volta e non c'è niente da fermare; ciò che ha già colpito non lo fermerà nemmeno dopo."""
    for p in portatori:
        r = LA.riga(db, getattr(p, "portatore_id", None))
        if r is None:
            continue
        if secondi > 0:
            r.letto_s += int(secondi)
            _segna(db, r, set(_colpiscono(db, p, r)))
            db.flush()
        if a_terra(p):
            chiudi(db, p, forza=True)


# ---------------------------------------------------------------- «Annulla» di uno scontro (D228)

_CAMPI = ("oggetto_id", "copia_id", "sua_copia", "abilita_id", "letto_s", "da_ora")


def fotografa(db: Session, p) -> dict:
    """{aperto (la riga, o None), colpi, ultima (la richiesta più recente di quel PG)}."""
    r = LA.riga(db, p.portatore_id)
    return {"aperto": {k: getattr(r, k) for k in _CAMPI} if r is not None else None,
            "colpi": [x.status_id for x in r.colpi] if r is not None else [], "ultima": _ultima(db, p)}


def _richieste(p):
    return select(Ticket).where(Ticket.decisione_tipo == PP.TIPO, Ticket.char_id == p.id)


def _ultima(db: Session, p) -> int:
    return db.scalar(_richieste(p).with_only_columns(func.max(Ticket.id))) or 0 if isinstance(p, Character) else 0


def ripristina(db: Session, p, foto: dict) -> None:
    """Ciò che era aperto torna com'era; la proposta nata chiudendolo, se il Master non l'ha ancora decisa, si ritira."""
    r, x = LA.riga(db, p.portatore_id), foto.get("aperto")
    if x is None and r is None:
        return
    if r is not None:
        db.delete(r)
        db.flush()
    if x is not None and (x["copia_id"] is None or db.get(OggettoIstanza, x["copia_id"]) is not None):
        db.add(LibroAperto(portatore_id=p.portatore_id, **x, colpi=[LibroApertoColpo(status_id=i) for i in foto.get("colpi") or []]))
        db.flush()
    if r is None and isinstance(p, Character):
        for tk in db.scalars(_richieste(p).where(Ticket.id > foto.get("ultima", 0), Ticket.status.in_(decisioni.APERTE))):
            if (tk.contenuto or {}).get("studio_s"):
                decisioni.ritira(db, tk, "L'azione che ha chiuso il libro è stata annullata.")
    concessioni.allinea(db, p)


# ---------------------------------------------------------------- leggere

def api(db: Session, p, *, master: bool) -> dict | None:
    """Ciò che il portatore ha aperto, per chi lo gioca e per il Master; None se non ha niente. Quanto manca alla fine di ciò che lo
    colpisce non si dice (D354), e che qualcosa lo trattiene il giocatore lo scopre provando a chiudere."""
    r = LA.riga(db, p.portatore_id)
    if r is None:
        return None
    pg = p if isinstance(p, Character) else None
    c = studio.capito(db, pg, r.oggetto_id, r.abilita_id) if pg is not None else None
    fin = OI.finito(db, pg, r.oggetto_id, r.abilita_id) if pg is not None else None
    return {"portatore": {"tipo": PT.tipo_di(p), "id": p.id, "nome": SI.nome_di(p)}, "oggetto_id": r.oggetto_id,
            "oggetto": catalogo.nome(db, r.oggetto_id) or "", "copia_id": r.copia_id, "abilita_id": r.abilita_id,
            "abilita": catalogo.nome(db, r.abilita_id) if r.abilita_id is not None else None, "letto_s": r.letto_s,
            "trattenuto": master and trattenuto(db, p), "capito": round(c * 100) if c is not None else None,
            "finito": fin["testo"] if fin else None}


def scelte(db: Session, pg: Character, *, master: bool) -> dict:
    """{pg_id, aperto, copie: [{id, nome, quantita}], abilita: [{id, nome}]}: che cosa ha aperto e che cosa può aprire."""
    return {"pg_id": pg.id, "aperto": api(db, pg, master=master), "copie": oggetti.copie(db, pg), "abilita": abilita_da_studiare(db, pg)}


def aperti(db: Session) -> list[dict]:
    """Chi ha qualcosa di aperto adesso, per il Master."""
    chi = [PT.entita(db, i) for i in db.scalars(select(LibroAperto.portatore_id).order_by(LibroAperto.portatore_id))]
    return [api(db, p, master=True) for p in chi if p is not None]
