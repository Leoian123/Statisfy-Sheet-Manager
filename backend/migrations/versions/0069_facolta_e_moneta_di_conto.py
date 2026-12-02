"""Le facoltà del seggio e la moneta di conto (D322, D323; scelte tecniche 4094–4099).

Revisione 0069 (precedente: 0068).
- **Le facoltà del seggio (D322)**: `seggio.facolta`, un elenco di codici (oggi `estende_missioni`: estendere una
  missione al regno, D274). I seggi del seme la ricevono tutti: sono i regnanti (il Re di Valeria, l'Imperatrice di
  Qadesh…) e i consigli che governano da soli (Mysteria, Valheim, Traysimos); nessun seggio del seme è un funzionario.
  Un seggio che il Master ha creato non la riceve: la sceglie lui (`semina_facolta`, che usa anche l'app su un DB
  nuovo).
- **La moneta di conto (D323)**: `campaigns.moneta_conto_id` (un oggetto) e `campaigns.categoria_monete_id` (la
  categoria delle monete, Valori → Monete, D161). Si inizializzano con la Corona e con la categoria «Valori» (D325: una valuta sta in Valori o sotto) dove ci
  sono (`semina_moneta_di_conto`): i valori degli oggetti sono già in corone, quindi nulla da riscalare.

Idempotente: ogni colonna si crea o si toglie solo se serve; le facoltà si scrivono solo sui seggi del seme che non ne
hanno; la moneta e la categoria solo dove sono vuote.

Tornando indietro le tre colonne si tolgono (con il registro, se una moneta di conto diversa dalla Corona o delle
facoltà su seggi non del seme si perdono). I valori degli oggetti restano quelli di adesso: se la moneta di conto era
un'altra, sono espressi in quella.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import json
import logging
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0069'
down_revision = '0068'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

ESTENDE_MISSIONI = "estende_missioni"  # D322: lo stesso codice di app/regni.FACOLTA
CORONA, CATEGORIA_MONETE = "Corona", "Valori"  # D161: app/oggetti.MONETE[0]; D325: la categoria delle valute è Valori

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String))
regno = sa.Table("regno", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String))
seggio = sa.Table("seggio", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("regno_id", sa.Integer),
                  sa.Column("nome", sa.String), sa.Column("facolta", sa.JSON))
campagna = sa.Table("campaigns", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("moneta_conto_id", sa.Integer), sa.Column("categoria_monete_id", sa.Integer))
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
categoria = sa.Table("categoria_oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
oggetto_categoria = sa.Table("oggetto_categoria", md, sa.Column("oggetto_id", sa.Integer),
                             sa.Column("categoria_id", sa.Integer))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _revisione(file: str):
    """Un'altra revisione, da file: la 0067 per i seggi del seme (`MONDO`, un dato solo, scelta 4002), la 0068 per il
    batch che ricostruisce una tabella tenendo il contatore degli id (`_Ricostruita`)."""
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0069", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _lista(x) -> list:
    if isinstance(x, str):
        try:
            x = json.loads(x)
        except ValueError:
            return []
    return list(x) if isinstance(x, list) else []


# ---------------------------------------------------------------- i semi (anche per l'app su un DB nuovo)

def seggi_del_seme(conn) -> list[int]:
    """Gli id dei seggi del seme che ci sono ancora: (chiave del regno, nome del seggio) del mondo di partenza."""
    mondo = _revisione("0067_regni.py").MONDO
    out = []
    for r in mondo["regni"]:
        rid = conn.scalar(sa.select(regno.c.voce_id).where(regno.c.chiave == r["chiave"]))
        if rid is None:
            continue
        nomi = [s[0] for s in r["seggi"]]
        out += conn.scalars(sa.select(seggio.c.id).where(seggio.c.regno_id == rid, seggio.c.nome.in_(nomi))).all()
    return out


def semina_facolta(conn) -> int:
    """D322: i seggi del seme senza facoltà ricevono `estende_missioni`. Quanti."""
    n = 0
    for sid in seggi_del_seme(conn):
        attuali = _lista(conn.scalar(sa.select(seggio.c.facolta).where(seggio.c.id == sid)))
        if not attuali:
            conn.execute(sa.update(seggio).where(seggio.c.id == sid).values(facolta=[ESTENDE_MISSIONI]))
            n += 1
    return n


def semina_moneta_di_conto(conn) -> None:
    """D323: dove sono vuote, la categoria delle monete è la categoria «Valori» (D325) e la moneta di conto la Corona (che
    sta sotto quella categoria). Il seme per nome è il solo punto in cui si cercano per nome."""
    cat = conn.scalar(sa.select(voce.c.id).join(categoria, categoria.c.voce_id == voce.c.id)
                      .where(voce.c.tipo == "categoria_oggetto", voce.c.nome == CATEGORIA_MONETE)
                      .order_by(voce.c.id))
    moneta = conn.scalar(sa.select(voce.c.id).join(oggetto, oggetto.c.voce_id == voce.c.id)
                         .where(voce.c.tipo == "oggetto", voce.c.nome == CORONA).order_by(voce.c.id))
    if cat is not None:
        conn.execute(sa.update(campagna).where(campagna.c.categoria_monete_id.is_(None))
                     .values(categoria_monete_id=cat))
    if moneta is not None:
        conn.execute(sa.update(campagna).where(campagna.c.moneta_conto_id.is_(None)).values(moneta_conto_id=moneta))


# ---------------------------------------------------------------- avanti

def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "seggio" in t and "facolta" not in _colonne(conn, "seggio"):
        with op.batch_alter_table("seggio", schema=None) as b:
            b.add_column(sa.Column("facolta", sa.JSON(), nullable=False, server_default="[]"))
    if "seggio" in t and "regno" in t:
        n = semina_facolta(conn)
        if n:
            log.info("Regni (0069): %s seggi del seme estendono le missioni al regno (D322).", n)
    if "campaigns" in t:
        colonne = _colonne(conn, "campaigns")
        if "moneta_conto_id" not in colonne or "categoria_monete_id" not in colonne:
            with op.batch_alter_table("campaigns", schema=None, recreate="always") as b:
                if "moneta_conto_id" not in colonne:
                    b.add_column(sa.Column("moneta_conto_id", sa.Integer(), nullable=True))
                    b.create_foreign_key(b.f("fk_campaigns_moneta_conto_id_oggetto"), "oggetto",
                                         ["moneta_conto_id"], ["voce_id"], ondelete="SET NULL")
                if "categoria_monete_id" not in colonne:
                    b.add_column(sa.Column("categoria_monete_id", sa.Integer(), nullable=True))
                    b.create_foreign_key(b.f("fk_campaigns_categoria_monete_id_categoria_oggetto"),
                                         "categoria_oggetto", ["categoria_monete_id"], ["voce_id"],
                                         ondelete="SET NULL")
        if "oggetto" in t and "categoria_oggetto" in t:
            semina_moneta_di_conto(conn)


# ---------------------------------------------------------------- indietro

def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "campaigns" in t:
        colonne = _colonne(conn, "campaigns")
        if "moneta_conto_id" in colonne:
            altre = conn.execute(sa.select(voce.c.nome).join(campagna, campagna.c.moneta_conto_id == voce.c.id)
                                 .where(voce.c.nome != CORONA)).scalars().all()
            if altre:
                log.warning("Regni (0069): la moneta di conto (%s) si perde (D323): i valori degli oggetti restano "
                            "espressi in essa.", ", ".join(altre))
        if "moneta_conto_id" in colonne or "categoria_monete_id" in colonne:
            with op.batch_alter_table("campaigns", schema=None, recreate="always") as b:
                if "moneta_conto_id" in colonne:
                    b.drop_constraint(b.f("fk_campaigns_moneta_conto_id_oggetto"), type_="foreignkey")
                    b.drop_column("moneta_conto_id")
                if "categoria_monete_id" in colonne:
                    b.drop_constraint(b.f("fk_campaigns_categoria_monete_id_categoria_oggetto"), type_="foreignkey")
                    b.drop_column("categoria_monete_id")
    if "seggio" in t and "facolta" in _colonne(conn, "seggio"):
        del_seme = set(seggi_del_seme(conn)) if "regno" in t else set()
        altri = [sid for sid, f in conn.execute(sa.select(seggio.c.id, seggio.c.facolta)).all()
                 if _lista(f) and sid not in del_seme]
        if altri:
            log.warning("Regni (0069): le facoltà di %s seggi creati dal Master si perdono (D322).", len(altri))
        with _revisione("0068_regni_risposte.py")._Ricostruita(conn, "seggio") as b:
            b.drop_column("facolta")
