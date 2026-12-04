"""Il tempo pigro di PNG ed esemplari (D388, il calendario passo 7; D205, D379).

Revisione 0092 (precedente: 0091).
- **Nuova** `tempo_vissuto`: fino a che ora del mondo ha vissuto un PNG (`npc_id`) o un esemplare di creatura
  (`creatura_id`), una riga per portatore. Chi lo legge con l'orologio più avanti gli fa vivere il tempo che manca,
  come un riposo.
- **Converti**: ogni PNG ed esemplare che c'è ha vissuto fino all'ora di adesso della campagna (nessun tempo
  arretrato: prima nessuno lo contava).

Idempotente: con la tabella già presente non fa nulla. All'indietro la tabella si toglie.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0092'
down_revision = '0091'
branch_labels = None
depends_on = None

TAB = "tempo_vissuto"
md = sa.MetaData()
campaigns = sa.Table("campaigns", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("ora_gioco", sa.Integer))
npcs = sa.Table("npcs", md, sa.Column("id", sa.Integer, primary_key=True))
creatura_istanza = sa.Table("creatura_istanza", md, sa.Column("id", sa.Integer, primary_key=True))
tempo_vissuto = sa.Table(TAB, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("npc_id", sa.Integer),
                         sa.Column("creatura_id", sa.Integer), sa.Column("ora", sa.Integer))


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    if insp.has_table(TAB):
        return
    op.create_table(
        TAB,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("npc_id", sa.Integer(), nullable=True),
        sa.Column("creatura_id", sa.Integer(), nullable=True),
        sa.Column("ora", sa.Integer(), nullable=False),
        sa.CheckConstraint("(npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1", name=op.f("ck_tempo_vissuto_portatore")),
        sa.CheckConstraint("ora >= 0", name=op.f("ck_tempo_vissuto_ora")),
        sa.ForeignKeyConstraint(["npc_id"], ["npcs.id"], name=op.f("fk_tempo_vissuto_npc_id_npcs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["creatura_id"], ["creatura_istanza.id"],
                                name=op.f("fk_tempo_vissuto_creatura_id_creatura_istanza"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tempo_vissuto")),
        sa.UniqueConstraint("npc_id", name=op.f("uq_tempo_vissuto_npc_id")),
        sa.UniqueConstraint("creatura_id", name=op.f("uq_tempo_vissuto_creatura_id")),
        sqlite_autoincrement=True)
    ora = 0
    if insp.has_table("campaigns"):
        ora = conn.scalar(sa.select(campaigns.c.ora_gioco).order_by(campaigns.c.id).limit(1)) or 0
    righe = []
    if insp.has_table("npcs"):
        righe += [{"npc_id": i, "creatura_id": None, "ora": int(ora)} for i in conn.scalars(sa.select(npcs.c.id))]
    if insp.has_table("creatura_istanza"):
        righe += [{"npc_id": None, "creatura_id": i, "ora": int(ora)}
                  for i in conn.scalars(sa.select(creatura_istanza.c.id))]
    if righe:
        conn.execute(sa.insert(tempo_vissuto), righe)


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table(TAB):
        op.drop_table(TAB)
