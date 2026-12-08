"""I preset dei PNG come entità del catalogo (D514, D515; studio dei preset, passi P-1 e P-2).

Revisione 0126 (precedente: 0125).
- **`voce.tipo` ammette `preset` e `spunto`** (la tabella `voce` si ricostruisce con il vincolo nuovo, come nella
  0086; le righe e il contatore degli id restano).
- **`preset`**: la voce di un preset (un tipo solo, risposta 6): `eredita_id` (il preset da cui prende tutto),
  `aspetto_id` (un'etichetta: Ruolo, Età, Razza…), `dati` (lo strato e i campi che il motore legge) e `fonti`.
- **`preset_pezzo`**: ciò che un preset porta per id (uno spunto in una rosa o in un elenco, un'abilità con la fascia
  di grado, un oggetto, uno status), con modo, ordine, gruppo, peso e probabilità.
- **`preset_ambito`**: dove un preset si applica (una voce, un'organizzazione o un possedimento; più righe valgono
  tutte insieme).
- **`npc_preset`**, **`npc_spunto`**: da quali preset è nato un PNG e quali spunti ha pescato, per id.
- **Il seme dei preset** (`semina`, dal file `app/seme/preset.json`): le regole `png_…` che mancano (i numeri del
  generatore, con il valore di oggi: risposta 5; dalla sezione `regole` del seme del catalogo), le etichette degli aspetti e degli elenchi di
  Taratura, il tipo di possedimento «Metropoli», la skill «Forgia» (categoria Artigianato, «Craft», risposta 3), gli
  spunti con le loro etichette, i preset di oggi (dai file YAML) con «Taratura» di base (flag `preset_base`) e
  «Veterano» con il gruppo vuoto (risposta 4). Si semina solo su un DB che ha già utenti: su un DB nuovo li crea il
  seed dell'app (app/preset.py, `assicura_seed`) dopo il catalogo del seme. `semina_mondo` aggiunge le righe d'ambito
  che indicano un'organizzazione (per `regno.chiave`) o un possedimento (per nome): sono dati del mondo.
Nessuna conversione: i PNG già nati restano come sono (risposta 10, D59).

Idempotente: ogni passo solo se serve; un preset che c'è già per nome resta come l'ha lasciato il Master.
All'indietro: le tabelle si tolgono, con le voci `preset` e `spunto` e le regole `png_…`, e il vincolo torna quello della 0125. Le
etichette, «Metropoli» e «Forgia» restano (possono essere già usate altrove).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0126'
down_revision = '0125'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPI = ("preset", "spunto")
FLAG_BASE = "preset_base"
FILE = Path(__file__).resolve().parents[2] / "app" / "seme" / "preset.json"
SEME = Path(__file__).resolve().parents[2] / "app" / "seme" / "catalogo.json"
PREFISSO_REGOLE = "png_"
MODI = ("aggiungi", "solo", "togli")


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0126", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R70 = _revisione("0070_organizzazioni.py")
norm = R67.norm

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("voce_id", sa.Integer), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
voce_etichetta = sa.Table("voce_etichetta", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                          sa.Column("etichetta_id", sa.Integer, primary_key=True))
users = sa.Table("users", md, sa.Column("id", sa.Integer, primary_key=True))
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
tipo_possedimento = sa.Table("tipo_possedimento", md, sa.Column("voce_id", sa.Integer, primary_key=True))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("sottotipo", sa.String), sa.Column("categoria_id", sa.Integer),
                   sa.Column("mech_versione", sa.Integer), sa.Column("costo_dalla_regola", sa.Boolean),
                   sa.Column("ricarica_dalla_regola", sa.Boolean))
regno = sa.Table("regno", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String))
possedimento = sa.Table("possedimento", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("nome", sa.String))
npcs = sa.Table("npcs", md, sa.Column("id", sa.Integer, primary_key=True))
preset = sa.Table("preset", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                  sa.Column("eredita_id", sa.Integer), sa.Column("aspetto_id", sa.Integer),
                  sa.Column("dati", sa.JSON), sa.Column("fonti", sa.JSON))
pezzo = sa.Table("preset_pezzo", md, sa.Column("id", sa.Integer, primary_key=True),
                 sa.Column("preset_id", sa.Integer), sa.Column("voce_id", sa.Integer), sa.Column("elenco", sa.String),
                 sa.Column("modo", sa.String), sa.Column("ordine", sa.Integer), sa.Column("gruppo", sa.String),
                 sa.Column("peso", sa.Float), sa.Column("probabilita", sa.Integer),
                 sa.Column("grado_min", sa.Integer), sa.Column("grado_max", sa.Integer),
                 sa.Column("quantita_min", sa.Integer), sa.Column("quantita_max", sa.Integer))
ambito = sa.Table("preset_ambito", md, sa.Column("id", sa.Integer, primary_key=True),
                  sa.Column("preset_id", sa.Integer), sa.Column("voce_id", sa.Integer),
                  sa.Column("regno_id", sa.Integer), sa.Column("possedimento_id", sa.Integer))


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def dati_del_seme() -> dict:
    return json.loads(FILE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- il seme

def _trova(conn, tipo: str, nome: str, sottotipo: str = "") -> int | None:
    return conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == sottotipo,
                                                  voce.c.nome_norm == norm(nome)))


def _nuova(conn, tipo: str, nome: str, descr: str | None, ora: str, sottotipo: str = "") -> int:
    return conn.execute(voce.insert().values(tipo=tipo, sottotipo=sottotipo, nome=nome, nome_norm=norm(nome),
                                             descrizione=descr, stato="definita", created_at=ora, updated_at=ora,
                                             version=1)).inserted_primary_key[0]


def _voce(conn, tipo: str, nome: str, descr: str | None, ora: str, sottotipo: str = "") -> int:
    vid = _trova(conn, tipo, nome, sottotipo)
    return vid if vid is not None else _nuova(conn, tipo, nome, descr, ora, sottotipo)


def _categoria_skill(conn, nome: str) -> int | None:
    vid = _trova(conn, "categoria_skill", nome)
    if vid is None:  # per un altro nome («Craft»)
        vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id).where(
            voce.c.tipo == "categoria_skill", voce_alias.c.testo_norm == norm(nome)))
    return vid


def _riferimento(conn, a: dict) -> int | None:
    """La voce indicata da un riferimento del file ({tipo, nome}); una skill per il suo nome."""
    if a["tipo"] == "abilita":
        return _trova(conn, "abilita", a["nome"], "skill")
    return _trova(conn, a["tipo"], a["nome"])


def semina(conn, dati: dict | None = None, *, dal_seed: bool = False) -> dict[str, int]:
    """I preset di partenza che mancano, con tutto ciò che indicano (vedi la docstring del modulo). Un preset che c'è
    già per nome resta com'è. Ritorna {nome: id} dei preset nati (vuoto se non è il momento). Dalla revisione solo su
    un DB che ha già utenti: su un DB appena creato li scrive il seed dell'app (`dal_seed`, app/preset.py), dopo il
    catalogo del seme, perché le voci nate qui prenderebbero gli id che il file del seme dà ad altre (D467)."""
    t = _tabelle(conn)
    if not {"voce", "preset", "preset_pezzo", "preset_ambito"} <= t:
        return {}
    if not dal_seed and ("users" not in t or conn.scalar(sa.select(users.c.id).limit(1)) is None):
        return {}
    dati = dati if dati is not None else dati_del_seme()
    ora = _ora()
    if "regola" in t:  # D515, risposta 5: i numeri del generatore, con il valore di oggi (sezione `regole` del seme)
        presenti = set(conn.scalars(sa.select(regola.c.chiave)))
        for k, v in json.loads(SEME.read_text(encoding="utf-8"))["regole"].items():
            if k.startswith(PREFISSO_REGOLE) and k not in presenti:
                conn.execute(regola.insert().values(chiave=k, valore=float(v)))
    for e in dati.get("etichette", ()):
        _voce(conn, "etichetta", e["nome"], e.get("descrizione"), ora)
    for tp in dati.get("tipi_possedimento", ()):
        if _trova(conn, "tipo_possedimento", tp["nome"]) is None:
            vid = _nuova(conn, "tipo_possedimento", tp["nome"], tp.get("descrizione"), ora)
            conn.execute(tipo_possedimento.insert().values(voce_id=vid))
    for sk in dati.get("skill", ()):
        if _trova(conn, "abilita", sk["nome"], "skill") is None:
            vid = _nuova(conn, "abilita", sk["nome"], sk.get("descrizione"), ora, "skill")
            conn.execute(abilita.insert().values(voce_id=vid, sottotipo="skill",
                                                 categoria_id=_categoria_skill(conn, sk.get("categoria") or ""),
                                                 mech_versione=1, costo_dalla_regola=False,
                                                 ricarica_dalla_regola=False))
    for s in dati.get("spunti", ()):
        sid = _voce(conn, "spunto", s["nome"], s.get("descrizione"), ora)
        for et in s.get("etichette", ()):
            eid = _trova(conn, "etichetta", et)
            if eid is not None and conn.scalar(sa.select(voce_etichetta.c.voce_id).where(
                    voce_etichetta.c.voce_id == sid, voce_etichetta.c.etichetta_id == eid)) is None:
                conn.execute(voce_etichetta.insert().values(voce_id=sid, etichetta_id=eid))
    nati: dict[str, int] = {}
    for p in dati.get("preset", ()):
        if _trova(conn, "preset", p["nome"]) is not None:
            continue
        pid = _nuova(conn, "preset", p["nome"], p.get("descrizione"), ora)
        conn.execute(preset.insert().values(
            voce_id=pid, eredita_id=None, aspetto_id=_trova(conn, "etichetta", p["aspetto"]) if p.get("aspetto")
            else None, dati=p.get("dati") or {}, fonti=p.get("fonti") or {}))
        if p.get("base"):
            conn.execute(voce_flag.insert().values(voce_id=pid, flag=FLAG_BASE, valore=None))
        for i, x in enumerate(p.get("pezzi", ())):
            if "spunto" in x:
                vid = _trova(conn, "spunto", x["spunto"])
            else:
                vid = _trova(conn, "abilita", x["abilita"], "skill")
            if vid is None:
                log.warning("Revisione 0126: «%s», pezzo senza voce (%s).", p["nome"], x)
                continue
            gr = x.get("grado") or (None, None)
            conn.execute(pezzo.insert().values(preset_id=pid, voce_id=vid, elenco=x.get("elenco"),
                                               modo=x.get("modo") or "aggiungi", ordine=i, gruppo=x.get("gruppo"),
                                               peso=x.get("peso"), probabilita=x.get("probabilita"),
                                               grado_min=gr[0], grado_max=gr[1]))
        for a in p.get("ambiti", ()):
            if "tipo" not in a:
                continue  # un'organizzazione o un possedimento: semina_mondo
            vid = _riferimento(conn, a)
            if vid is None:
                log.warning("Revisione 0126: «%s», ambito senza voce (%s).", p["nome"], a)
                continue
            conn.execute(ambito.insert().values(preset_id=pid, voce_id=vid))
        nati[p["nome"]] = pid
    # l'eredità e gli ambiti verso un altro preset, quando tutti ci sono
    for p in dati.get("preset", ()):
        pid = nati.get(p["nome"])
        if pid is None:
            continue
        if p.get("eredita"):
            conn.execute(preset.update().where(preset.c.voce_id == pid).values(
                eredita_id=_trova(conn, "preset", p["eredita"])))
    semina_mondo(conn, dati)
    return nati


def semina_mondo(conn, dati: dict | None = None) -> int:
    """Le righe d'ambito che indicano un'organizzazione (per `regno.chiave`) o un possedimento (per nome), se mancano
    e se c'è chi indicano: dati del mondo, non viaggiano nell'export del catalogo. Ritorna quante ne nascono."""
    t = _tabelle(conn)
    if not {"preset_ambito", "regno", "possedimento"} <= t:
        return 0
    dati = dati if dati is not None else dati_del_seme()
    fatte = 0
    for p in dati.get("preset", ()):
        pid = _trova(conn, "preset", p["nome"])
        if pid is None:
            continue
        for a in p.get("ambiti", ()):
            if "regno" in a:
                col, rid = ambito.c.regno_id, conn.scalar(sa.select(regno.c.voce_id).where(regno.c.chiave == a["regno"]))
            elif "possedimento" in a:
                col = ambito.c.possedimento_id
                rid = next((r.id for r in conn.execute(sa.select(possedimento.c.id, possedimento.c.nome)
                                                       .order_by(possedimento.c.id))
                            if norm(r.nome) == norm(a["possedimento"])), None)
            else:
                continue
            if rid is None or conn.scalar(sa.select(ambito.c.id).where(ambito.c.preset_id == pid, col == rid)):
                continue
            conn.execute(ambito.insert().values(preset_id=pid, **{col.name: rid}))
            fatte += 1
    return fatte


# ---------------------------------------------------------------- le tabelle

def _crea_tabelle(conn) -> None:
    t = _tabelle(conn)
    fk, pk, uq, ck = R67._fk, R67._pk, R67._uq, R67._ck
    if "preset" not in t:
        n = "preset"
        op.create_table(n, sa.Column("voce_id", sa.Integer(), nullable=False),
                        sa.Column("eredita_id", sa.Integer(), nullable=True),
                        sa.Column("aspetto_id", sa.Integer(), nullable=True),
                        sa.Column("dati", sa.JSON(), nullable=False),
                        sa.Column("fonti", sa.JSON(), nullable=False),
                        fk(n, "aspetto_id", "voce"), fk(n, "eredita_id", "preset", "voce_id", "SET NULL"),
                        fk(n, "voce_id", "voce"), pk(n, "voce_id"))
        R67._indici(n, "aspetto_id", "eredita_id")
    if "preset_pezzo" not in t:
        n = "preset_pezzo"
        op.create_table(n, R67._id(), sa.Column("preset_id", sa.Integer(), nullable=False),
                        sa.Column("voce_id", sa.Integer(), nullable=False),
                        sa.Column("elenco", sa.String(length=20), nullable=True),
                        sa.Column("modo", sa.String(length=10), server_default="aggiungi", nullable=False),
                        sa.Column("ordine", sa.Integer(), server_default="0", nullable=False),
                        sa.Column("gruppo", sa.String(length=40), nullable=True),
                        sa.Column("peso", sa.Float(), nullable=True),
                        sa.Column("probabilita", sa.Integer(), nullable=True),
                        sa.Column("grado_min", sa.Integer(), nullable=True),
                        sa.Column("grado_max", sa.Integer(), nullable=True),
                        sa.Column("quantita_min", sa.Integer(), nullable=True),
                        sa.Column("quantita_max", sa.Integer(), nullable=True),
                        ck(n, "grado", "(grado_min IS NULL OR (grado_min >= 1 AND grado_min <= 10)) AND "
                                       "(grado_max IS NULL OR (grado_max >= 1 AND grado_max <= 10))"),
                        ck(n, "modo", "modo IN ('aggiungi', 'solo', 'togli')"),
                        ck(n, "peso", "peso IS NULL OR peso >= 0"),
                        ck(n, "probabilita", "probabilita IS NULL OR (probabilita >= 0 AND probabilita <= 100)"),
                        ck(n, "quantita", "(quantita_min IS NULL OR quantita_min >= 0) AND "
                                          "(quantita_max IS NULL OR quantita_max >= 0)"),
                        fk(n, "preset_id", "preset", "voce_id", "CASCADE"), fk(n, "voce_id", "voce"), pk(n),
                        uq(n, "preset_id", "elenco", "gruppo", "modo", "voce_id"), sqlite_autoincrement=True)
        R67._indici(n, "preset_id", "voce_id")
    if "preset_ambito" not in t:
        n = "preset_ambito"
        op.create_table(n, R67._id(), sa.Column("preset_id", sa.Integer(), nullable=False),
                        sa.Column("voce_id", sa.Integer(), nullable=True),
                        sa.Column("regno_id", sa.Integer(), nullable=True),
                        sa.Column("possedimento_id", sa.Integer(), nullable=True),
                        ck(n, "ambito", "(voce_id IS NOT NULL) + (regno_id IS NOT NULL) + "
                                        "(possedimento_id IS NOT NULL) = 1"),
                        fk(n, "possedimento_id", "possedimento", "id", "CASCADE"),
                        fk(n, "preset_id", "preset", "voce_id", "CASCADE"),
                        fk(n, "regno_id", "regno", "voce_id", "CASCADE"), fk(n, "voce_id", "voce"), pk(n),
                        uq(n, "preset_id", "possedimento_id"), uq(n, "preset_id", "regno_id"),
                        uq(n, "preset_id", "voce_id"), sqlite_autoincrement=True)
        R67._indici(n, "possedimento_id", "preset_id", "regno_id", "voce_id")
    if "npc_preset" not in t:
        n = "npc_preset"
        op.create_table(n, sa.Column("npc_id", sa.Integer(), nullable=False),
                        sa.Column("preset_id", sa.Integer(), nullable=False),
                        sa.Column("ordine", sa.Integer(), server_default="0", nullable=False),
                        fk(n, "npc_id", "npcs", "id", "CASCADE"), fk(n, "preset_id", "preset", "voce_id", "CASCADE"),
                        pk(n, "npc_id", "preset_id"))
        R67._indici(n, "preset_id")
    if "npc_spunto" not in t:
        n = "npc_spunto"
        op.create_table(n, sa.Column("npc_id", sa.Integer(), nullable=False),
                        sa.Column("elenco", sa.String(length=20), nullable=False),
                        sa.Column("spunto_id", sa.Integer(), nullable=False),
                        fk(n, "npc_id", "npcs", "id", "CASCADE"), fk(n, "spunto_id", "voce"),
                        pk(n, "npc_id", "elenco", "spunto_id"))
        R67._indici(n, "spunto_id")


def upgrade() -> None:
    conn = op.get_bind()
    if "voce" not in _tabelle(conn):
        return
    tipi = R70._tipi_voce_ora(conn)
    mancano = [x for x in TIPI if x not in tipi]
    if tipi and mancano:
        R67._tipi_voce(conn, tipi + mancano)
    _crea_tabelle(conn)
    nati = semina(conn)
    if nati:
        log.info("Revisione 0126: %d preset dei PNG di partenza.", len(nati))


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "voce" not in t:
        return
    for n in ("npc_spunto", "npc_preset", "preset_ambito", "preset_pezzo", "preset"):
        if n in t:
            op.drop_table(n)
    ids = list(conn.scalars(sa.select(voce.c.id).where(voce.c.tipo.in_(TIPI))))
    if ids:
        conn.execute(sa.delete(voce_alias).where(voce_alias.c.voce_id.in_(ids)))
        for tab in (voce_flag, voce_etichetta):
            if tab.name in t:
                conn.execute(sa.delete(tab).where(tab.c.voce_id.in_(ids)))
        conn.execute(sa.delete(voce).where(voce.c.id.in_(ids)))
        log.info("Revisione 0126 all'indietro: tolte %d voci dei preset e degli spunti.", len(ids))
    if "regola" in t:
        conn.execute(sa.delete(regola).where(regola.c.chiave.like(PREFISSO_REGOLE + "%")))
    tipi = R70._tipi_voce_ora(conn)
    if any(x in tipi for x in TIPI):
        R67._tipi_voce(conn, [x for x in tipi if x not in TIPI])
