"""Le maledizioni diventano status (D340–D343; scelte tecniche 4300–4319).

Revisione 0073 (precedente: 0072).
- **Il Maleficium** (D340): un dominio radice senza dio (nessun dio lo ha, non deriva da nessun dominio). È un tipo di
  danno come ogni dominio (D41): il danno magico che non viene da una sfera né da un dominio divino.
- **«Maledizione»** (D341, D342): lo status radice del ramo, polarità cattiva, con il tipo di danno Maleficium e i
  flag che ogni maledizione eredita: `maledizione` (la scheda lo mostra fra le Maledizioni), `persiste_alla_morte`,
  `non_dissolvibile` (un «dissolvi» generico non lo toglie). Nessuna durata suggerita (perenne), nessun
  `rimosso_dal_riposo`; `unibile` sì (un PG può portare più maledizioni insieme). Si seminano (`semina`) solo su un DB
  che ha già il catalogo degli status: su un DB vuoto li crea il seed dell'app dopo gli status di partenza.
- **La conversione** (D343): ogni maledizione di `characters.curses` ({name, desc, bonus, malus}) diventa uno status
  derivato da «Maledizione» (nome = name; descrizione = desc, poi «Bonus: …» e «Malus: …» su righe loro) e
  un'istanza addosso al PG (perenne, visibile, `veicolo` = mano: l'aveva scritta il Master). Lo stesso nome su PG
  diversi è lo stesso status. Un nome già preso da uno status fuori dal ramo diventa «nome (maledizione)». Poi la
  colonna `curses` si toglie.
- **La missione che toglie** (D342, come D335 per la reputazione): `missione_ricompensa.toglie` (vero = alla
  chiusura la voce si toglie a chi incassa invece di darla: per uno status, lui e i suoi derivati).

Idempotente: il seme solo se manca, la conversione solo finché la colonna c'è, la colonna nuova solo se manca.

Tornando indietro: `curses` torna dalle istanze del ramo addosso ai PG (nome; la descrizione si riapre in desc, bonus
e malus); il ramo «Maledizione» (con le sue istanze) e il Maleficium si tolgono, con ciò che li indicava (il registro
dice quante righe). Una ricompensa che toglieva una voce diventa un testo («Toglie: …»), la colonna `toglie` si toglie.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0073'
down_revision = '0072'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

MALEFICIUM = "Maleficium"
MALEFICIUM_DESCR = ("Il danno magico che non viene da una sfera né da un dominio divino: l'origine dei malefici e delle "
                    "maledizioni, più antica degli dei. Nessun dio lo ha (D340).")
MALEDIZIONE = "Maledizione"
MALEDIZIONE_DESCR = ("Il ramo delle maledizioni (D341, D342): generalmente un male, che può concedere bonus inattesi. "
                     "Non scade, non la toglie il riposo né la morte, né un «dissolvi» generico: la toglie il Master, "
                     "ciò che rimuove le maledizioni, una missione.")
FLAG_RAMO = "maledizione"  # il flag che dice «è una maledizione» (la radice lo porta, i derivati lo ereditano)
FLAG_MALEDIZIONE = (FLAG_RAMO, "persiste_alla_morte", "non_dissolvibile")
BONUS, MALUS = "Bonus: ", "Malus: "
NOME_MAX = 120

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
dominio = sa.Table("dominio", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("genitore_id", sa.Integer))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                  sa.Column("tipo_danno_sistema", sa.String), sa.Column("tipo_danno_voce_id", sa.Integer),
                  sa.Column("parent_id", sa.Integer), sa.Column("polarita", sa.String),
                  sa.Column("durata_suggerita_s", sa.Integer), sa.Column("diventa_id", sa.Integer),
                  sa.Column("soglia", sa.Integer), sa.Column("dispellabile", sa.Boolean),
                  sa.Column("unibile", sa.Boolean))
status_genitore = sa.Table("status_genitore", md, sa.Column("status_id", sa.Integer, primary_key=True),
                           sa.Column("genitore_id", sa.Integer, primary_key=True))
istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                   sa.Column("status_id", sa.Integer), sa.Column("pg_id", sa.Integer), sa.Column("npc_id", sa.Integer),
                   sa.Column("creatura_id", sa.Integer), sa.Column("durata_s", sa.Integer),
                   sa.Column("stack", sa.Integer), sa.Column("valore", sa.Float), sa.Column("applicata_at", sa.String),
                   sa.Column("visibile_al_giocatore", sa.Boolean), sa.Column("veicolo", sa.String),
                   sa.Column("finche_origine", sa.Boolean), sa.Column("scatto_s", sa.Integer))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String),
                      sa.Column("curses", sa.JSON))
ricompensa = sa.Table("missione_ricompensa", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("testo", sa.String), sa.Column("voce_id", sa.Integer), sa.Column("toglie", sa.Boolean))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0073", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R68 = _revisione("0068_regni_risposte.py")
R70 = _revisione("0070_organizzazioni.py")


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _json(x, vuoto):
    if isinstance(x, str):
        try:
            x = json.loads(x)
        except ValueError:
            return vuoto
    return x if isinstance(x, type(vuoto)) else vuoto


# ---------------------------------------------------------------- il seme: il Maleficium e «Maledizione»

def radice(conn) -> int | None:
    """Lo status radice del ramo «Maledizione»: il primo status senza genitore con il flag `maledizione`."""
    return conn.scalar(sa.select(status.c.voce_id).join(voce_flag, voce_flag.c.voce_id == status.c.voce_id)
                       .where(voce_flag.c.flag == FLAG_RAMO, status.c.parent_id.is_(None))
                       .order_by(status.c.voce_id).limit(1))


def _maleficium(conn, ora: str) -> int:
    """Il dominio Maleficium: quello con quel nome se c'è (nasce se manca), radice e senza dio."""
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "dominio", voce.c.sottotipo == "",
                                                 voce.c.nome_norm == R67.norm(MALEFICIUM)))
    if vid is None:
        vid = R67._voce(conn, "dominio", MALEFICIUM, MALEFICIUM_DESCR, ora)
    if conn.scalar(sa.select(dominio.c.voce_id).where(dominio.c.voce_id == vid)) is None:
        conn.execute(dominio.insert().values(voce_id=vid, genitore_id=None))
    return vid


def _flag(conn, vid: int, flags) -> None:
    for f in flags:
        if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == vid, voce_flag.c.flag == f)) is None:
            conn.execute(voce_flag.insert().values(voce_id=vid, flag=f, valore=None))


def semina(conn) -> dict:
    """Il Maleficium e lo status «Maledizione» con i suoi flag, se mancano (D340–D342). È anche ciò che usa l'app su
    un DB nuovo (app/maledizioni.py, `assicura_seed`). Ritorna {maleficium, maledizione} (gli id)."""
    ora = _ora()
    mal = _maleficium(conn, ora)
    rid = radice(conn)
    if rid is None:
        rid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "",
                                                     voce.c.nome_norm == R67.norm(MALEDIZIONE)))
        if rid is None:
            rid = R67._voce(conn, "status", MALEDIZIONE, MALEDIZIONE_DESCR, ora)
        if conn.scalar(sa.select(status.c.voce_id).where(status.c.voce_id == rid)) is None:
            conn.execute(status.insert().values(voce_id=rid, parent_id=None, polarita="cattivo", dispellabile=False,
                                                durata_suggerita_s=None, tipo_danno_voce_id=mal, unibile=True))
        _flag(conn, rid, FLAG_MALEDIZIONE)
    return {"maleficium": mal, "maledizione": rid}


# ---------------------------------------------------------------- la conversione

def descrizione(m: dict) -> str:
    """D343: la descrizione dello status di una maledizione scritta sulla scheda: desc, poi «Bonus: …» e «Malus: …»."""
    righe = [str(m.get("desc") or "").strip()]
    for prefisso, chiave in ((BONUS, "bonus"), (MALUS, "malus")):
        testo = str(m.get(chiave) or "").strip()
        if testo:
            righe.append(f"{prefisso}{testo}")
    return "\n".join(r for r in righe if r)


def _ramo(conn, rid: int) -> set[int]:
    """La radice e tutti gli status che ne discendono (primo genitore e genitori in più)."""
    madri: dict[int, set[int]] = {}
    for vid, p in conn.execute(sa.select(status.c.voce_id, status.c.parent_id)).all():
        madri.setdefault(vid, set())
        if p is not None:
            madri[vid].add(p)
    if "status_genitore" in _tabelle(conn):
        for vid, g in conn.execute(sa.select(status_genitore.c.status_id, status_genitore.c.genitore_id)).all():
            madri.setdefault(vid, set()).add(g)
    dentro, cambiato = {rid}, True
    while cambiato:
        cambiato = False
        for vid, gs in madri.items():
            if vid not in dentro and gs & dentro:
                dentro.add(vid)
                cambiato = True
    return dentro


def _status_della_maledizione(conn, rid: int, ramo: set[int], nome: str, descr: str, ora: str, chi: str = "") -> int:
    """Lo status derivato da «Maledizione» con quel nome: quello che c'è nel ramo, o nuovo."""
    nome = nome[:NOME_MAX]
    for tentativo in (nome, f"{nome[:NOME_MAX - 15]} (maledizione)"):
        vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "",
                                                     voce.c.nome_norm == R67.norm(tentativo)))
        if vid is not None and vid in ramo:
            if descr and descr != (conn.scalar(sa.select(voce.c.descrizione).where(voce.c.id == vid)) or ""):
                log.warning("Revisione 0073: «%s» di %s ha una descrizione diversa da quella dello status con lo "
                            "stesso nome: resta la prima (%r).", nome, chi, descr)
            return vid
        if vid is None:
            vid = R67._voce(conn, "status", tentativo, descr or None, ora)
            conn.execute(status.insert().values(voce_id=vid, parent_id=rid, polarita="cattivo", dispellabile=False))
            ramo.add(vid)
            if tentativo != nome:
                log.warning("Revisione 0073: «%s» è già uno status fuori dal ramo Maledizione: la maledizione si "
                            "chiama «%s».", nome, tentativo)
            return vid
    raise RuntimeError(f"Revisione 0073: nessun nome libero per la maledizione «{nome}».")


def converti(conn, rid: int) -> dict:
    """Le maledizioni di `characters.curses` diventano status del ramo e istanze addosso (vedi in cima)."""
    conti = {"maledizioni": 0, "status_nuovi": 0, "gia_addosso": 0}
    ora = _ora()
    ramo = _ramo(conn, rid)
    prima = set(ramo)
    for c in conn.execute(sa.select(characters.c.id, characters.c.name, characters.c.curses)
                          .order_by(characters.c.id)).all():
        for m in _json(c.curses, []):
            if not isinstance(m, dict) or not str(m.get("name") or "").strip():
                continue
            nome = " ".join(str(m["name"]).split())
            sid = _status_della_maledizione(conn, rid, ramo, nome, descrizione(m), ora, c.name)
            if conn.scalar(sa.select(istanza.c.id).where(istanza.c.pg_id == c.id, istanza.c.status_id == sid)):
                conti["gia_addosso"] += 1
                log.warning("Revisione 0073: %s ha già addosso «%s»: la maledizione doppia non si ripete.", c.name, nome)
                continue
            conn.execute(istanza.insert().values(status_id=sid, pg_id=c.id, durata_s=None, stack=1, valore=0,
                                                 applicata_at=ora, visibile_al_giocatore=True, veicolo="mano",
                                                 finche_origine=False, scatto_s=0))
            conti["maledizioni"] += 1
            log.info("Revisione 0073: «%s» di %s è uno status del ramo Maledizione, addosso.", nome, c.name)
    conti["status_nuovi"] = len(ramo - prima)
    log.info("Revisione 0073: %s maledizioni convertite (%s status nuovi nel ramo Maledizione).",
             conti["maledizioni"], conti["status_nuovi"])
    return conti


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "characters" not in t or "status" not in t or "dominio" not in t:
        return
    if "missione_ricompensa" in t and "toglie" not in _colonne(conn, "missione_ricompensa"):
        op.add_column("missione_ricompensa", sa.Column("toglie", sa.Boolean(), server_default="0", nullable=False))
    catalogo_pieno = conn.scalar(sa.select(sa.func.count()).select_from(status)) > 0
    if "curses" in _colonne(conn, "characters"):
        if catalogo_pieno:
            converti(conn, semina(conn)["maledizione"])
        with R68._Ricostruita(conn, "characters", autoincremento=False) as b:
            b.drop_column("curses")
    elif catalogo_pieno:
        semina(conn)


# ---------------------------------------------------------------- indietro

def da_descrizione(testo: str) -> dict:
    """Il contrario di `descrizione`: {desc, bonus, malus}."""
    out, resto = {"bonus": "", "malus": ""}, []
    for r in str(testo or "").split("\n"):
        if r.startswith(BONUS) and not out["bonus"]:
            out["bonus"] = r[len(BONUS):]
        elif r.startswith(MALUS) and not out["malus"]:
            out["malus"] = r[len(MALUS):]
        else:
            resto.append(r)
    return {"desc": "\n".join(resto).strip(), **out}


def _togli(conn, ids: set[int], cosa: str) -> None:
    """Le voci (status del ramo, dominio) se ne vanno con ciò che le indicava. Le chiavi esterne sono spente durante la
    migrazione: si fa qui ciò che farebbe il database, ma il tipo di danno di chi resta diventa «magico» e una
    ricompensa diventa un testo, invece di sparire."""
    if not ids:
        return
    ids = list(ids)
    if "missione_ricompensa" in _tabelle(conn):
        for r in conn.execute(sa.select(ricompensa.c.id, ricompensa.c.testo, voce.c.nome)
                              .join(voce, voce.c.id == ricompensa.c.voce_id).where(ricompensa.c.voce_id.in_(ids))).all():
            conn.execute(sa.update(ricompensa).where(ricompensa.c.id == r.id)
                         .values(testo=(r.testo or r.nome or "Maledizione")[:200]))
    conn.execute(sa.update(status).where(status.c.tipo_danno_voce_id.in_(ids), status.c.voce_id.not_in(ids))
                 .values(tipo_danno_voce_id=None, tipo_danno_sistema="magico"))
    md2 = sa.MetaData()
    for verso, col in (("status", "voce_id"), ("dominio", "voce_id"), ("voce", "id")):
        for tab, c, nullable, ondelete in R70._riferimenti(conn, verso, col):
            if (tab, c) in (("status", "voce_id"), ("dominio", "voce_id")):
                continue
            t = sa.Table(tab, md2, autoload_with=conn, extend_existing=True)
            q = t.c[c].in_(ids)
            if nullable and ((ondelete or "").upper() == "SET NULL" or c.endswith("tipo_danno_voce_id")
                             or (tab, c) in (("missione_ricompensa", "voce_id"), ("status", "parent_id"),
                                             ("status", "diventa_id"))):
                n = conn.execute(sa.update(t).where(q).values({c: None})).rowcount
            else:
                n = conn.execute(sa.delete(t).where(q)).rowcount
            if n:
                log.warning("Revisione 0073 indietro: %s righe di %s.%s su %s tolte o svuotate.", n, tab, c, cosa)
    conn.execute(sa.delete(status).where(status.c.voce_id.in_(ids)))
    conn.execute(sa.delete(dominio).where(dominio.c.voce_id.in_(ids)))
    conn.execute(sa.delete(voce).where(voce.c.id.in_(ids)))


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "characters" not in t:
        return
    rid = radice(conn) if "status" in t else None
    ramo = _ramo(conn, rid) if rid is not None else set()
    if "curses" not in _colonne(conn, "characters"):
        with R68._Ricostruita(conn, "characters", autoincremento=False) as b:
            b.add_column(sa.Column("curses", sa.JSON(), server_default="[]", nullable=False))
        per_pg: dict[int, list[dict]] = {}
        if ramo:
            q = (sa.select(istanza.c.id, istanza.c.pg_id, istanza.c.npc_id, istanza.c.creatura_id, voce.c.nome,
                           voce.c.descrizione)
                 .join(voce, voce.c.id == istanza.c.status_id).where(istanza.c.status_id.in_(ramo))
                 .order_by(istanza.c.id))
            for r in conn.execute(q).all():
                if r.pg_id is None:
                    log.warning("Revisione 0073 indietro: la maledizione «%s» di un PNG o di una creatura si perde.",
                                r.nome)
                    continue
                per_pg.setdefault(r.pg_id, []).append({"name": r.nome, **da_descrizione(r.descrizione),
                                                       "id": f"el-mal{r.id}"})
        for pg, lista in per_pg.items():
            conn.execute(sa.update(characters).where(characters.c.id == pg).values(curses=lista))
    con_toglie = "missione_ricompensa" in t and "toglie" in _colonne(conn, "missione_ricompensa")
    if con_toglie:
        for r in conn.execute(sa.select(ricompensa.c.id, ricompensa.c.testo, voce.c.nome)
                              .join(voce, voce.c.id == ricompensa.c.voce_id, isouter=True)
                              .where(ricompensa.c.toglie.is_(True))).all():
            log.warning("Revisione 0073 indietro: la ricompensa %s toglieva «%s»: diventa un testo.", r.id, r.nome)
            conn.execute(sa.update(ricompensa).where(ricompensa.c.id == r.id)
                         .values(testo=(r.testo or f"Toglie: {r.nome or ''}")[:200], voce_id=None))
    if ramo or "dominio" in t:
        mal = conn.scalar(sa.select(voce.c.id).join(dominio, dominio.c.voce_id == voce.c.id)
                          .where(voce.c.nome_norm == R67.norm(MALEFICIUM))) if "dominio" in t else None
        _togli(conn, ramo | ({mal} if mal is not None else set()), "il ramo Maledizione e il Maleficium")
    if con_toglie:
        with R68._Ricostruita(conn, "missione_ricompensa") as b:
            b.drop_column("toglie")
