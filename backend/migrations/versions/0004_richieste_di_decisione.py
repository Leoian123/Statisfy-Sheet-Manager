"""Richieste di decisione (passo 2, D13): colonne nuove di `tickets` e foreign key vere sui riferimenti.

Revisione 0004 (precedente: 0003). Solo «espandi»: colonne nuove e vuote, nessun dato da trasformare.
`meta` (evoluzioni delle skill, con nomi) resta com'è: passa a `contenuto` con gli id al passo delle abilità.
Se un riferimento esistente fosse orfano, il controllo delle foreign key a fine migrazione la fa fallire senza
cambiare nulla.
"""
from alembic import op
import sqlalchemy as sa


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None

TIPI = ("combinazione_status", "evoluzione", "variante", "specializzazione", "voce_catalogo", "miracolo", "class_up")
AUTORI = ("giocatore", "master", "sistema", "modello")


def _in(col: str, valori: tuple[str, ...]) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def upgrade() -> None:
    with op.batch_alter_table('tickets', schema=None) as b:
        b.add_column(sa.Column('decisione_tipo', sa.String(length=30), nullable=True))
        b.add_column(sa.Column('autore_tipo', sa.String(length=12), nullable=True))
        b.add_column(sa.Column('contenuto', sa.JSON(), nullable=True))
        b.add_column(sa.Column('contenuto_versione', sa.Integer(), nullable=True))
        b.add_column(sa.Column('esito', sa.JSON(), nullable=True))
        b.add_column(sa.Column('deciso_da', sa.Integer(), nullable=True))
        b.add_column(sa.Column('deciso_da_tipo', sa.String(length=12), nullable=True))
        b.add_column(sa.Column('deciso_at', sa.String(length=40), nullable=True))
        b.create_index(b.f('ix_tickets_decisione_tipo'), ['decisione_tipo'], unique=False)
        b.create_foreign_key(b.f('fk_tickets_author_id_users'), 'users', ['author_id'], ['id'])
        b.create_foreign_key(b.f('fk_tickets_recipient_id_users'), 'users', ['recipient_id'], ['id'])
        b.create_foreign_key(b.f('fk_tickets_deciso_da_users'), 'users', ['deciso_da'], ['id'])
        b.create_foreign_key(b.f('fk_tickets_char_id_characters'), 'characters', ['char_id'], ['id'])
        b.create_foreign_key(b.f('fk_tickets_issue_id_issues'), 'issues', ['issue_id'], ['id'])
        b.create_check_constraint('decisione_tipo', "decisione_tipo IS NULL OR " + _in("decisione_tipo", TIPI))
        b.create_check_constraint('autore_tipo', "autore_tipo IS NULL OR " + _in("autore_tipo", AUTORI))
        b.create_check_constraint('decisione_kind', "(decisione_tipo IS NULL) = (kind <> 'decisione')")


def downgrade() -> None:
    with op.batch_alter_table('tickets', schema=None) as b:
        for ck in ('decisione_kind', 'autore_tipo', 'decisione_tipo'):
            b.drop_constraint(b.f(f'ck_tickets_{ck}'), type_='check')
        for fk in ('issue_id_issues', 'char_id_characters', 'deciso_da_users', 'recipient_id_users', 'author_id_users'):
            b.drop_constraint(b.f(f'fk_tickets_{fk}'), type_='foreignkey')
        b.drop_index(b.f('ix_tickets_decisione_tipo'))
        for c in ('deciso_at', 'deciso_da_tipo', 'deciso_da', 'esito', 'contenuto_versione', 'contenuto',
                  'autore_tipo', 'decisione_tipo'):
            b.drop_column(c)
