"""Specie e famigli, passo 1 (D344–D350; scelte tecniche 4320–4339).

Revisione 0074 (precedente: 0073).
- **La specie ha statistiche e crescita** (D345): tabella `specie_statistica` (la specie, una statistica del catalogo,
  il valore al livello di riferimento della specie, quanto cresce per livello). `creatura.cavalcabile` (D344: un pezzo
  della specie). Il moltiplicatore della crescita per rarità è una regola che il Master cambia (`regola`, chiavi
  `crescita_<rarità>`): si scrivono i valori di partenza che mancano.
- **L'esemplare** (D346, D347): `creatura_istanza.exp_pct` (l'esperienza verso il livello dopo, 0–100) e
  `descrizione` (le passive scritte a mano, D349); `pg_abilita.creatura_id`, il terzo portatore di un'istanza di
  abilità (le abilità sue di un esemplare, che crescono come quelle di un PG: supera la scelta 213).
- **Il legame** (D344, D123): lo status «Legame permanente», con il flag `legame_permanente` (più
  `persiste_alla_morte` e `non_dissolvibile`), perenne. Addosso all'esemplare, `usata_da_pg_id` = il padrone.
  Si semina (`semina`) solo su un DB che ha già il catalogo degli status: su un DB vuoto lo crea il seed dell'app.
- **La conversione** (D349): ogni famiglio di `characters.pets` ({name, species, lvl, passive, skills: [{name, lvl,
  pct}]}) diventa un esemplare legato al PG. La specie si cerca per nome (e alias) nel bestiario, altrimenti nasce come
  abbozzo; ogni abilità si cerca per nome fra le abilità del catalogo (una sola: quella; più d'una: la skill, poi la
  prima), altrimenti nasce come abbozzo di skill. Il livello, il grado e la percentuale sono quelli di oggi (il grado
  entro la X dell'abilità); la passiva scritta va nella descrizione dell'esemplare («Passiva: …»). Poi la colonna
  `pets` si toglie.

Idempotente: ogni passo solo se serve (la conversione solo finché la colonna c'è).

Tornando indietro: `pets` torna dagli esemplari legati ai PG (con le abilità sue e la passiva dalla descrizione); gli
esemplari legati, i loro status, risorse e abilità si tolgono con lo status «Legame permanente»; le abilità sue di
altri esemplari si perdono (registro); `specie_statistica`, le colonne nuove e le regole della crescita si tolgono.
Le specie e le abilità nate come abbozzi restano nel catalogo (il programma di prima le conosce).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0074'
down_revision = '0073'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

LEGAME = "Legame permanente"
LEGAME_DESCR = ("Il legame fra un padrone e il suo famiglio, la sua cavalcatura o la sua evocazione (D344, D123): chi "
                "lo porta è dell'esemplare legato, il padrone è chi lo ha applicato. Non scade, non lo toglie la morte "
                "né un «dissolvi»: lo scioglie il Master.")
FLAG_LEGAME = "legame_permanente"
FLAG_STATUS = (FLAG_LEGAME, "persiste_alla_morte", "non_dissolvibile")
# D345: il moltiplicatore della crescita per rarità, valori di partenza (D26): +0,25 per ogni gradino della scala
CRESCITA = {"comune": 1.0, "non_comune": 1.25, "raro": 1.5, "epico": 1.75, "unico": 2.0, "leggendario": 2.25,
            "mitico": 2.5, "divino": 2.75}
PREFISSO_CRESCITA = "crescita_"
PASSIVA = "Passiva: "
NOME_MAX = 120
NOME_ESEMPLARE_MAX = 80
SPECIE_SENZA_NOME = "Creatura"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("x_ciclo", sa.Integer),
                sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                  sa.Column("parent_id", sa.Integer), sa.Column("polarita", sa.String),
                  sa.Column("durata_suggerita_s", sa.Integer), sa.Column("dispellabile", sa.Boolean),
                  sa.Column("unibile", sa.Boolean))
istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                   sa.Column("status_id", sa.Integer), sa.Column("pg_id", sa.Integer), sa.Column("npc_id", sa.Integer),
                   sa.Column("creatura_id", sa.Integer), sa.Column("durata_s", sa.Integer),
                   sa.Column("stack", sa.Integer), sa.Column("valore", sa.Float), sa.Column("applicata_at", sa.String),
                   sa.Column("visibile_al_giocatore", sa.Boolean), sa.Column("veicolo", sa.String),
                   sa.Column("usata_da_pg_id", sa.Integer), sa.Column("finche_origine", sa.Boolean),
                   sa.Column("scatto_s", sa.Integer))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String),
                      sa.Column("pets", sa.JSON))
creatura = sa.Table("creatura", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                    sa.Column("livello_base", sa.Integer), sa.Column("rarita", sa.String))
esemplare = sa.Table("creatura_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                     sa.Column("creatura_id", sa.Integer), sa.Column("nome", sa.String), sa.Column("livello", sa.Integer),
                     sa.Column("scontro_id", sa.Integer), sa.Column("viva", sa.Boolean),
                     sa.Column("created_at", sa.String), sa.Column("exp_pct", sa.Float),
                     sa.Column("descrizione", sa.Text))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech_versione", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("creatura_id", sa.Integer),
                      sa.Column("abilita_id", sa.Integer), sa.Column("grado", sa.Integer), sa.Column("pct", sa.Float),
                      sa.Column("cicli_chiusi", sa.Integer), sa.Column("usi", sa.Integer),
                      sa.Column("acquisita_at", sa.String), sa.Column("provvisoria", sa.Boolean),
                      sa.Column("scatto_s", sa.Integer))
pg_risorsa = sa.Table("pg_risorsa", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("creatura_id", sa.Integer))
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0074", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R68 = _revisione("0068_regni_risposte.py")
R70 = _revisione("0070_organizzazioni.py")
norm = R67.norm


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


def _intero(v, predefinito: int) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return predefinito


# ---------------------------------------------------------------- il seme: «Legame permanente» e la crescita

def legame(conn) -> int | None:
    """Lo status del legame: il primo status con il flag `legame_permanente`."""
    return conn.scalar(sa.select(status.c.voce_id).join(voce_flag, voce_flag.c.voce_id == status.c.voce_id)
                       .where(voce_flag.c.flag == FLAG_LEGAME).order_by(status.c.voce_id).limit(1))


def _nome_libero(conn, tipo: str, sottotipo: str, nome: str, altro: str) -> str:
    for tentativo in (nome, f"{nome[:NOME_MAX - len(altro) - 3]} ({altro})"):
        if conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == sottotipo,
                                                  voce.c.nome_norm == norm(tentativo))) is None:
            return tentativo
    raise RuntimeError(f"Revisione 0074: nessun nome libero per «{nome}».")


def semina(conn) -> int:
    """Lo status «Legame permanente» con i suoi flag, se manca (D344). È anche ciò che usa l'app su un DB nuovo
    (app/famigli.py, `assicura_seed`). Un nome già preso da un altro status diventa «Legame permanente (famigli)».
    Ritorna l'id."""
    sid = legame(conn)
    if sid is not None:
        return sid
    ora = _ora()
    nome = _nome_libero(conn, "status", "", LEGAME, "famigli")
    sid = conn.execute(voce.insert().values(tipo="status", sottotipo="", nome=nome, nome_norm=norm(nome),
                                            descrizione=LEGAME_DESCR, stato="definita", created_at=ora,
                                            updated_at=ora, version=1)).inserted_primary_key[0]
    conn.execute(status.insert().values(voce_id=sid, parent_id=None, polarita="buono", dispellabile=False,
                                        durata_suggerita_s=None, unibile=False))
    for f in FLAG_STATUS:
        conn.execute(voce_flag.insert().values(voce_id=sid, flag=f, valore=None))
    return sid


def semina_crescita(conn) -> int:
    """I moltiplicatori della crescita per rarità che mancano (D345), con il valore di partenza. Quanti ne scrive."""
    if "regola" not in _tabelle(conn):
        return 0
    presenti = set(conn.scalars(sa.select(regola.c.chiave)))
    nuove = [{"chiave": PREFISSO_CRESCITA + k, "valore": v} for k, v in CRESCITA.items()
             if PREFISSO_CRESCITA + k not in presenti]
    if nuove:
        conn.execute(regola.insert(), nuove)
    return len(nuove)


# ---------------------------------------------------------------- lo schema

def _specie_statistica(conn) -> None:
    if "specie_statistica" in _tabelle(conn):
        return
    op.create_table(
        "specie_statistica",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creatura_id", sa.Integer(), nullable=False),
        sa.Column("statistica_id", sa.Integer(), nullable=False),
        sa.Column("base", sa.Float(), server_default="0", nullable=False),
        sa.Column("crescita", sa.Float(), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(["creatura_id"], ["creatura.voce_id"],
                                name=op.f("fk_specie_statistica_creatura_id_creatura"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["statistica_id"], ["statistica.voce_id"],
                                name=op.f("fk_specie_statistica_statistica_id_statistica")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_specie_statistica")),
        sa.UniqueConstraint("creatura_id", "statistica_id", name=op.f("uq_specie_statistica_creatura_id_statistica_id")),
        sqlite_autoincrement=True)
    op.create_index(op.f("ix_specie_statistica_creatura_id"), "specie_statistica", ["creatura_id"], unique=False)
    op.create_index(op.f("ix_specie_statistica_statistica_id"), "specie_statistica", ["statistica_id"], unique=False)


def _colonne_nuove(conn) -> None:
    if "cavalcabile" not in _colonne(conn, "creatura"):
        with R68._Ricostruita(conn, "creatura", autoincremento=False) as b:
            b.add_column(sa.Column("cavalcabile", sa.Boolean(), server_default="0", nullable=False))
    if "exp_pct" not in _colonne(conn, "creatura_istanza"):
        with R68._Ricostruita(conn, "creatura_istanza") as b:
            b.add_column(sa.Column("exp_pct", sa.Float(), server_default="0", nullable=False))
            b.add_column(sa.Column("descrizione", sa.Text(), nullable=True))
            b.create_check_constraint(b.f("ck_creatura_istanza_exp_pct"), "exp_pct >= 0 AND exp_pct < 100")
    if "creatura_id" not in _colonne(conn, "pg_abilita"):
        with R68._Ricostruita(conn, "pg_abilita") as b:
            b.add_column(sa.Column("creatura_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_pg_abilita_creatura_id_creatura_istanza"), "creatura_istanza",
                                 ["creatura_id"], ["id"], ondelete="CASCADE")
            b.create_unique_constraint(b.f("uq_pg_abilita_id_creatura_id"), ["id", "creatura_id"])
            b.create_foreign_key("fk_pg_abilita_parent_id_creatura_id_pg_abilita", "pg_abilita",
                                 ["parent_id", "creatura_id"], ["id", "creatura_id"], ondelete="CASCADE")
            b.create_foreign_key("fk_pg_abilita_fuso_in_id_creatura_id_pg_abilita", "pg_abilita",
                                 ["fuso_in_id", "creatura_id"], ["id", "creatura_id"], ondelete="CASCADE")
            b.create_index(b.f("ix_pg_abilita_creatura_id"), ["creatura_id"], unique=False)
            b.drop_constraint(b.f("ck_pg_abilita_portatore"), type_="check")
            b.create_check_constraint(b.f("ck_pg_abilita_portatore"),
                                      "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1")


# ---------------------------------------------------------------- la conversione

def _specie(conn, nome: str, ora: str, conti: dict) -> int:
    """La specie del bestiario con quel nome (o alias); se manca nasce come abbozzo (D6, D349)."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "creatura", voce.c.nome_norm == n)
                      .order_by(voce.c.id).limit(1))
    if vid is None:
        vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                          .where(voce.c.tipo == "creatura", voce_alias.c.testo_norm == n).order_by(voce.c.id).limit(1))
    if vid is None:
        vid = conn.execute(voce.insert().values(tipo="creatura", sottotipo="", nome=nome, nome_norm=n, descrizione=None,
                                                stato="abbozzo", created_at=ora, updated_at=ora,
                                                version=1)).inserted_primary_key[0]
        conti["specie_nuove"] += 1
        log.info("Revisione 0074: la specie «%s» nasce come abbozzo nel bestiario.", nome)
    if conn.scalar(sa.select(creatura.c.voce_id).where(creatura.c.voce_id == vid)) is None:
        conn.execute(creatura.insert().values(voce_id=vid, livello_base=None))  # rarità vuota (D464: senza nominare la colonna)
    return vid


def _abilita(conn, nome: str, ora: str, conti: dict) -> tuple[int, int]:
    """L'abilità del catalogo con quel nome (D349): una sola, quella; più d'una, la skill o la prima; nessuna, nasce
    come abbozzo di skill. Ritorna (id, X)."""
    righe = conn.execute(sa.select(voce.c.id, voce.c.sottotipo, voce.c.x_ciclo)
                         .join(abilita, abilita.c.voce_id == voce.c.id)
                         .where(voce.c.tipo == "abilita", voce.c.nome_norm == norm(nome)).order_by(voce.c.id)).all()
    if righe:
        scelta = next((r for r in righe if r.sottotipo == "skill"), righe[0])
        if len(righe) > 1:
            log.warning("Revisione 0074: «%s» è il nome di %s abilità: il famiglio riceve quella di tipo %s (id %s).",
                        nome, len(righe), scelta.sottotipo, scelta.id)
        return scelta.id, scelta.x_ciclo or 10
    vid = conn.execute(voce.insert().values(tipo="abilita", sottotipo="skill", nome=nome, nome_norm=norm(nome),
                                            descrizione=None, stato="abbozzo", created_at=ora, updated_at=ora,
                                            version=1)).inserted_primary_key[0]
    conn.execute(abilita.insert().values(voce_id=vid, sottotipo="skill", mech_versione=1))
    conti["abilita_nuove"] += 1
    log.info("Revisione 0074: l'abilità «%s» nasce come abbozzo di skill nel catalogo.", nome)
    return vid, 10


def _pct(v) -> float:
    if isinstance(v, str) and v.strip().upper() == "MAX":
        return 100.0
    try:
        x = float(v)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(100.0, x))


def converti(conn, sid: int) -> dict:
    """I famigli di `characters.pets` diventano esemplari legati (vedi in cima)."""
    conti = {"famigli": 0, "specie_nuove": 0, "abilita_nuove": 0, "abilita": 0, "senza_nome": 0}
    ora = _ora()
    for c in conn.execute(sa.select(characters.c.id, characters.c.name, characters.c.pets)
                          .order_by(characters.c.id)).all():
        for p in _json(c.pets, []):
            if not isinstance(p, dict):
                continue
            nome = " ".join(str(p.get("name") or "").split())[:NOME_ESEMPLARE_MAX]
            nome_specie = " ".join(str(p.get("species") or "").split())[:NOME_MAX]
            if not nome and not nome_specie:
                conti["senza_nome"] += 1
                log.warning("Revisione 0074: un famiglio di %s senza nome né specie si salta.", c.name)
                continue
            vid = _specie(conn, nome_specie or SPECIE_SENZA_NOME, ora, conti)
            passiva = str(p.get("passive") or "").strip()
            eid = conn.execute(esemplare.insert().values(
                creatura_id=vid, nome=nome if nome and norm(nome) != norm(nome_specie) else None,
                livello=max(0, _intero(p.get("lvl"), 1)), scontro_id=None, viva=True, created_at=ora, exp_pct=0.0,
                descrizione=f"{PASSIVA}{passiva}" if passiva else None)).inserted_primary_key[0]
            conn.execute(istanza.insert().values(status_id=sid, creatura_id=eid, durata_s=None, stack=1, valore=0,
                                                 applicata_at=ora, visibile_al_giocatore=True, veicolo="mano",
                                                 usata_da_pg_id=c.id, finche_origine=False, scatto_s=0))
            conti["famigli"] += 1
            viste: set[int] = set()
            for s in p.get("skills") or []:
                if not isinstance(s, dict) or not str(s.get("name") or "").strip():
                    continue
                aid, x = _abilita(conn, " ".join(str(s["name"]).split())[:NOME_MAX], ora, conti)
                if aid in viste:
                    log.warning("Revisione 0074: «%s» compare due volte fra le abilità di %s: si tiene la prima.",
                                s["name"], nome or nome_specie)
                    continue
                viste.add(aid)
                grado = _intero(s.get("lvl"), 1)
                if not 1 <= grado <= x:
                    log.warning("Revisione 0074: «%s» di %s al grado %s: diventa %s (da 1 a X = %s).", s["name"],
                                nome or nome_specie, grado, min(max(grado, 1), x), x)
                conn.execute(pg_abilita.insert().values(creatura_id=eid, abilita_id=aid, grado=min(max(grado, 1), x),
                                                        pct=_pct(s.get("pct")), cicli_chiusi=0, usi=0,
                                                        acquisita_at=ora, provvisoria=False, scatto_s=0))
                conti["abilita"] += 1
            log.info("Revisione 0074: %s di %s («%s», livello %s) è un esemplare legato.", nome or nome_specie,
                     c.name, nome_specie or SPECIE_SENZA_NOME, _intero(p.get("lvl"), 1))
    log.info("Revisione 0074: %s famigli convertiti (%s specie nuove, %s abilità date, %s abilità nuove).",
             conti["famigli"], conti["specie_nuove"], conti["abilita"], conti["abilita_nuove"])
    return conti


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "characters" not in t or "creatura" not in t or "pg_abilita" not in t:
        return
    _specie_statistica(conn)
    _colonne_nuove(conn)
    semina_crescita(conn)
    catalogo_pieno = "status" in t and conn.scalar(sa.select(sa.func.count()).select_from(status)) > 0
    if "pets" in _colonne(conn, "characters"):
        if catalogo_pieno:
            converti(conn, semina(conn))
        with R68._Ricostruita(conn, "characters", autoincremento=False) as b:
            b.drop_column("pets")
    elif catalogo_pieno:
        semina(conn)


# ---------------------------------------------------------------- indietro

def _togli_esemplari(conn, ids: list[int]) -> None:
    """Gli esemplari se ne vanno con le loro righe (le chiavi esterne sono spente durante la migrazione)."""
    if not ids:
        return
    md2 = sa.MetaData()
    for tab, c, nullable, ondelete in R70._riferimenti(conn, "creatura_istanza", "id"):
        t = sa.Table(tab, md2, autoload_with=conn, extend_existing=True)
        if nullable and (ondelete or "").upper() == "SET NULL":
            conn.execute(sa.update(t).where(t.c[c].in_(ids)).values({c: None}))
        else:
            conn.execute(sa.delete(t).where(t.c[c].in_(ids)))
    conn.execute(sa.delete(esemplare).where(esemplare.c.id.in_(ids)))


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "characters" not in t:
        return
    sid = legame(conn) if "status" in t else None
    con_creatura = "pg_abilita" in t and "creatura_id" in _colonne(conn, "pg_abilita")
    if "pets" not in _colonne(conn, "characters"):
        with R68._Ricostruita(conn, "characters", autoincremento=False) as b:
            b.add_column(sa.Column("pets", sa.JSON(), server_default="[]", nullable=False))
        per_pg: dict[int, list[dict]] = {}
        legati: list[int] = []
        if sid is not None:
            q = (sa.select(istanza.c.usata_da_pg_id, esemplare.c.id, esemplare.c.nome, esemplare.c.livello,
                           esemplare.c.descrizione, voce.c.nome.label("specie"))
                 .join(esemplare, esemplare.c.id == istanza.c.creatura_id)
                 .join(voce, voce.c.id == esemplare.c.creatura_id)
                 .where(istanza.c.status_id == sid).order_by(istanza.c.id))
            for r in conn.execute(q).all():
                legati.append(r.id)
                if r.usata_da_pg_id is None:
                    log.warning("Revisione 0074 indietro: %s non ha più un padrone e si perde.", r.nome or r.specie)
                    continue
                skills = []
                if con_creatura:
                    for a in conn.execute(sa.select(voce.c.nome, pg_abilita.c.grado, pg_abilita.c.pct)
                                          .join(voce, voce.c.id == pg_abilita.c.abilita_id)
                                          .where(pg_abilita.c.creatura_id == r.id).order_by(pg_abilita.c.id)).all():
                        skills.append({"name": a.nome, "lvl": a.grado, "pct": a.pct})
                descr = r.descrizione or ""
                passiva = descr[len(PASSIVA):] if descr.startswith(PASSIVA) else descr
                per_pg.setdefault(r.usata_da_pg_id, []).append(
                    {"name": r.nome or r.specie, "species": r.specie, "lvl": max(1, r.livello or 1),
                     "passive": passiva, "skills": skills, "id": f"el-fam{r.id}"})
        for pg, lista in per_pg.items():
            conn.execute(sa.update(characters).where(characters.c.id == pg).values(pets=lista))
        if legati:
            log.warning("Revisione 0074 indietro: %s esemplari legati tornano famigli scritti sulla scheda.", len(legati))
        if con_creatura:
            altri = conn.scalar(sa.select(sa.func.count()).select_from(pg_abilita).where(
                pg_abilita.c.creatura_id.is_not(None), pg_abilita.c.creatura_id.not_in(legati or [-1]))) or 0
            if altri:
                log.warning("Revisione 0074 indietro: %s abilità di esemplari non legati si perdono.", altri)
        _togli_esemplari(conn, legati)
    if sid is not None:
        conn.execute(sa.delete(istanza).where(istanza.c.status_id == sid))
        md2 = sa.MetaData()
        for verso, col in (("status", "voce_id"), ("voce", "id")):
            for tab, c, nullable, ondelete in R70._riferimenti(conn, verso, col):
                if (tab, c) == ("status", "voce_id"):
                    continue
                tt = sa.Table(tab, md2, autoload_with=conn, extend_existing=True)
                if nullable and (ondelete or "").upper() == "SET NULL":
                    conn.execute(sa.update(tt).where(tt.c[c] == sid).values({c: None}))
                else:
                    conn.execute(sa.delete(tt).where(tt.c[c] == sid))
        conn.execute(sa.delete(status).where(status.c.voce_id == sid))
        conn.execute(sa.delete(voce).where(voce.c.id == sid))
    if con_creatura:
        conn.execute(sa.delete(pg_abilita).where(pg_abilita.c.creatura_id.is_not(None)))
        with R68._Ricostruita(conn, "pg_abilita") as b:
            b.drop_constraint(b.f("ck_pg_abilita_portatore"), type_="check")
            b.create_check_constraint(b.f("ck_pg_abilita_portatore"), "(pg_id IS NULL) <> (npc_id IS NULL)")
            b.drop_index(b.f("ix_pg_abilita_creatura_id"))
            b.drop_constraint("fk_pg_abilita_fuso_in_id_creatura_id_pg_abilita", type_="foreignkey")
            b.drop_constraint("fk_pg_abilita_parent_id_creatura_id_pg_abilita", type_="foreignkey")
            b.drop_constraint(b.f("uq_pg_abilita_id_creatura_id"), type_="unique")
            b.drop_constraint(b.f("fk_pg_abilita_creatura_id_creatura_istanza"), type_="foreignkey")
            b.drop_column("creatura_id")
    if "creatura_istanza" in t and "exp_pct" in _colonne(conn, "creatura_istanza"):
        with R68._Ricostruita(conn, "creatura_istanza") as b:
            b.drop_constraint(b.f("ck_creatura_istanza_exp_pct"), type_="check")
            b.drop_column("descrizione")
            b.drop_column("exp_pct")
    if "creatura" in t and "cavalcabile" in _colonne(conn, "creatura"):
        with R68._Ricostruita(conn, "creatura", autoincremento=False) as b:
            b.drop_column("cavalcabile")
    if "specie_statistica" in t:
        n = conn.scalar(sa.select(sa.func.count()).select_from(sa.table("specie_statistica"))) or 0
        if n:
            log.warning("Revisione 0074 indietro: %s statistiche delle specie si perdono.", n)
        op.drop_index(op.f("ix_specie_statistica_statistica_id"), table_name="specie_statistica")
        op.drop_index(op.f("ix_specie_statistica_creatura_id"), table_name="specie_statistica")
        op.drop_table("specie_statistica")
    if "regola" in t:
        conn.execute(sa.delete(regola).where(regola.c.chiave.in_([PREFISSO_CRESCITA + k for k in CRESCITA])))
