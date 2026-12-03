"""Schema iniziale: fotografia dello schema al 24/11/2026 (passo 1 della migrazione a entità).

Revisione 0001 (nessuna precedente).
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati
è idempotente; nessun SQL testuale tranne i PRAGMA del runner.
"""
from alembic import op
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def _tabella(nome: str, *parti, indici: list[tuple[str, list[str], bool]]) -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if nome not in insp.get_table_names():
        op.create_table(nome, *parti)
    else:
        presenti = {c["name"] for c in insp.get_columns(nome)}
        nuove = [c for c in parti if isinstance(c, sa.Column) and c.name not in presenti]
        for c in nuove:
            if not c.nullable and c.server_default is None:
                raise RuntimeError(f"{nome}.{c.name} manca e non ha un valore predefinito: il DB è troppo vecchio.")
        if nuove:
            with op.batch_alter_table(nome) as b:
                for c in nuove:
                    b.add_column(c)
    gia = {i["name"] for i in sa.inspect(bind).get_indexes(nome)}
    for ix, cols, unico in indici:
        if ix not in gia:
            op.create_index(ix, nome, cols, unique=unico)


def upgrade() -> None:
    """Crea le tabelle che mancano e aggiunge le colonne che mancano (con default o nullable).
    Su un DB già completo non fa nulla: equivale a `alembic stamp` e sostituisce ensure_columns + create_all."""
    _tabella(
        'admin_log',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('at', sa.String(length=40), nullable=False),
        sa.Column('actor', sa.String(length=100), nullable=False),
        sa.Column('action', sa.String(length=40), nullable=False),
        sa.Column('target', sa.String(length=100), nullable=False),
        sa.Column('detail', sa.String(length=300), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_admin_log')),
        indici=[],
    )
    _tabella(
        'campaigns',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('session', sa.Integer(), nullable=False),
        sa.Column('master_name', sa.String(length=100), nullable=False),
        sa.Column('open_quests', sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_campaigns')),
        indici=[],
    )
    _tabella(
        'forge_entries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('summary', sa.Text(), nullable=False),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.Column('assigned_to', sa.Integer(), nullable=True),
        sa.Column('npc_id', sa.Integer(), nullable=True),
        sa.Column('closed', sa.JSON(), nullable=True),
        sa.Column('session', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_forge_entries')),
        indici=[('ix_forge_entries_kind', ['kind'], False)],
    )
    _tabella(
        'issues',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('text', sa.Text(), nullable=False),
        sa.Column('sev', sa.String(length=10), nullable=False),
        sa.Column('resolved', sa.Boolean(), nullable=False),
        sa.Column('decision', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_issues')),
        indici=[],
    )
    _tabella(
        'journal_entries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('author_id', sa.Integer(), nullable=False),
        sa.Column('char_id', sa.Integer(), nullable=True),
        sa.Column('title', sa.String(length=120), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('tags', sa.JSON(), nullable=False),
        sa.Column('attachments', sa.JSON(), nullable=False),
        sa.Column('visibility', sa.String(length=10), nullable=False),
        sa.Column('pinned', sa.Boolean(), nullable=False),
        sa.Column('session', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.Column('updated_at', sa.String(length=40), nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_journal_entries')),
        indici=[('ix_journal_entries_author_id', ['author_id'], False), ('ix_journal_entries_char_id', ['char_id'], False)],
    )
    _tabella(
        'legami',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('char_id', sa.Integer(), nullable=True),
        sa.Column('autore_id', sa.Integer(), nullable=False),
        sa.Column('da', sa.String(length=30), nullable=False),
        sa.Column('a', sa.String(length=30), nullable=False),
        sa.Column('tipo', sa.String(length=20), nullable=False),
        sa.Column('nota', sa.Text(), nullable=False),
        sa.Column('reciproco', sa.Boolean(), nullable=False),
        sa.Column('visibilita', sa.String(length=10), nullable=False),
        sa.Column('visibile_a', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.Column('updated_at', sa.String(length=40), nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_legami')),
        indici=[('ix_legami_char_id', ['char_id'], False)],
    )
    _tabella(
        'legami_impostazioni',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('tipi', sa.JSON(), nullable=False),
        sa.Column('vis_master', sa.String(length=10), nullable=False),
        sa.Column('vis_giocatori', sa.String(length=10), nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_legami_impostazioni')),
        indici=[],
    )
    _tabella(
        'mappa_disposizioni',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('chiave', sa.String(length=40), nullable=False),
        sa.Column('pos', sa.JSON(), nullable=False),
        sa.Column('updated_at', sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_mappa_disposizioni')),
        indici=[('ix_mappa_disposizioni_user_id', ['user_id'], False)],
    )
    _tabella(
        'mappa_persone',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('char_id', sa.Integer(), nullable=True),
        sa.Column('nome', sa.String(length=80), nullable=False),
        sa.Column('nota', sa.Text(), nullable=False),
        sa.Column('npc_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_mappa_persone')),
        indici=[('ix_mappa_persone_char_id', ['char_id'], False)],
    )
    _tabella(
        'npcs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('level', sa.Integer(), nullable=False),
        sa.Column('race', sa.String(length=100), nullable=False),
        sa.Column('place', sa.String(length=200), nullable=False),
        sa.Column('role', sa.String(length=200), nullable=False),
        sa.Column('trust', sa.String(length=20), nullable=False),
        sa.Column('knows', sa.Text(), nullable=False),
        sa.Column('debts', sa.Text(), nullable=False),
        sa.Column('last', sa.Text(), nullable=False),
        sa.Column('secret', sa.Text(), nullable=False),
        sa.Column('history', sa.JSON(), nullable=False),
        sa.Column('dettaglio', sa.String(length=20), server_default='completa', nullable=False),
        sa.Column('scheda', sa.JSON(), nullable=True),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_npcs')),
        indici=[],
    )
    _tabella(
        'revoked_tokens',
        sa.Column('jti', sa.String(length=64), nullable=False),
        sa.Column('exp', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('jti', name=op.f('pk_revoked_tokens')),
        indici=[('ix_revoked_tokens_exp', ['exp'], False)],
    )
    _tabella(
        'roll_requests',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('char_id', sa.Integer(), nullable=False),
        sa.Column('what', sa.String(length=80), nullable=False),
        sa.Column('note', sa.String(length=200), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False),
        sa.Column('roll_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_roll_requests')),
        indici=[('ix_roll_requests_char_id', ['char_id'], False)],
    )
    _tabella(
        'rolls',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('char_id', sa.Integer(), nullable=True),
        sa.Column('author_id', sa.Integer(), nullable=False),
        sa.Column('reason', sa.String(length=120), nullable=False),
        sa.Column('tens', sa.Integer(), nullable=False),
        sa.Column('units', sa.Integer(), nullable=False),
        sa.Column('natural', sa.Integer(), nullable=False),
        sa.Column('mods', sa.JSON(), nullable=False),
        sa.Column('total', sa.Integer(), nullable=False),
        sa.Column('call', sa.String(length=10), nullable=True),
        sa.Column('crit', sa.String(length=15), nullable=True),
        sa.Column('secret', sa.Boolean(), nullable=False),
        sa.Column('request_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_rolls')),
        indici=[('ix_rolls_char_id', ['char_id'], False)],
    )
    _tabella(
        'scontri',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('encounter_id', sa.Integer(), nullable=True),
        sa.Column('state', sa.JSON(), nullable=False),
        sa.Column('history', sa.JSON(), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.Column('closed_at', sa.String(length=40), nullable=True),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_scontri')),
        indici=[('ix_scontri_active', ['active'], False)],
    )
    _tabella(
        'segreti_legami',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('legame_id', sa.Integer(), nullable=False),
        sa.Column('tipo', sa.String(length=20), nullable=True),
        sa.Column('nota', sa.Text(), nullable=False),
        sa.Column('rivelato_a', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.Column('updated_at', sa.String(length=40), nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_segreti_legami')),
        indici=[('ix_segreti_legami_legame_id', ['legame_id'], True)],
    )
    _tabella(
        'tickets',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('author_id', sa.Integer(), nullable=False),
        sa.Column('char_id', sa.Integer(), nullable=True),
        sa.Column('kind', sa.String(length=12), nullable=False),
        sa.Column('title', sa.String(length=120), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=12), nullable=False),
        sa.Column('answer', sa.Text(), nullable=False),
        sa.Column('messages', sa.JSON(), nullable=False),
        sa.Column('issue_id', sa.Integer(), nullable=True),
        sa.Column('recipient_id', sa.Integer(), nullable=True),
        sa.Column('seen_by_recipient', sa.Boolean(), server_default='1', nullable=False),
        sa.Column('meta', sa.JSON(), nullable=True),
        sa.Column('seen_by_author', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.Column('updated_at', sa.String(length=40), nullable=False),
        sa.Column('closed_at', sa.String(length=40), nullable=True),
        sa.Column('archived_at', sa.String(length=40), nullable=True),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_tickets')),
        indici=[('ix_tickets_archived_at', ['archived_at'], False), ('ix_tickets_author_id', ['author_id'], False), ('ix_tickets_recipient_id', ['recipient_id'], False), ('ix_tickets_status', ['status'], False)],
    )
    _tabella(
        'users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('password_hash', sa.String(length=100), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('role', sa.String(length=10), nullable=False),
        sa.Column('token_version', sa.Integer(), server_default='0', nullable=False),
        sa.Column('active', sa.Boolean(), server_default='1', nullable=False),
        sa.Column('must_change_password', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('created_at', sa.String(length=40), server_default='', nullable=False),
        sa.Column('last_login_at', sa.String(length=40), server_default='', nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
        indici=[('ix_users_username', ['username'], True)],
    )
    _tabella(
        'characters',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('owner_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('name_key', sa.String(length=50), nullable=False),
        sa.Column('classe', sa.String(length=100), nullable=False),
        sa.Column('level', sa.Integer(), nullable=False),
        sa.Column('exp_pct', sa.Float(), nullable=False),
        sa.Column('regno', sa.String(length=100), nullable=False),
        sa.Column('pvp', sa.String(length=10), nullable=False),
        sa.Column('corone', sa.Integer(), nullable=False),
        sa.Column('scellini', sa.Integer(), nullable=False),
        sa.Column('gilda', sa.JSON(), nullable=False),
        sa.Column('profile', sa.JSON(), nullable=True),
        sa.Column('stats', sa.JSON(), nullable=False),
        sa.Column('item_bonus', sa.JSON(), nullable=False),
        sa.Column('equip', sa.JSON(), nullable=False),
        sa.Column('magia', sa.JSON(), nullable=False),
        sa.Column('resources', sa.JSON(), nullable=False),
        sa.Column('titles', sa.JSON(), nullable=False),
        sa.Column('skills', sa.JSON(), nullable=False),
        sa.Column('active_skills', sa.JSON(), nullable=False),
        sa.Column('talents', sa.JSON(), nullable=False),
        sa.Column('inventory', sa.JSON(), nullable=False),
        sa.Column('pets', sa.JSON(), nullable=False),
        sa.Column('curses', sa.JSON(), nullable=False),
        sa.Column('quests', sa.JSON(), nullable=False),
        sa.Column('reputation', sa.JSON(), nullable=False),
        sa.Column('combat', sa.JSON(), nullable=False),
        sa.Column('death', sa.JSON(), nullable=True),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name=op.f('fk_characters_owner_id_users')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_characters')),
        indici=[('ix_characters_name_key', ['name_key'], True)],
    )


def downgrade() -> None:
    with op.batch_alter_table('characters', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_characters_name_key'))

    op.drop_table('characters')
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_users_username'))

    op.drop_table('users')
    with op.batch_alter_table('tickets', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_tickets_status'))
        batch_op.drop_index(batch_op.f('ix_tickets_recipient_id'))
        batch_op.drop_index(batch_op.f('ix_tickets_author_id'))
        batch_op.drop_index(batch_op.f('ix_tickets_archived_at'))

    op.drop_table('tickets')
    with op.batch_alter_table('segreti_legami', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_segreti_legami_legame_id'))

    op.drop_table('segreti_legami')
    with op.batch_alter_table('scontri', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_scontri_active'))

    op.drop_table('scontri')
    with op.batch_alter_table('rolls', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_rolls_char_id'))

    op.drop_table('rolls')
    with op.batch_alter_table('roll_requests', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_roll_requests_char_id'))

    op.drop_table('roll_requests')
    with op.batch_alter_table('revoked_tokens', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_revoked_tokens_exp'))

    op.drop_table('revoked_tokens')
    op.drop_table('npcs')
    with op.batch_alter_table('mappa_persone', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_mappa_persone_char_id'))

    op.drop_table('mappa_persone')
    with op.batch_alter_table('mappa_disposizioni', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_mappa_disposizioni_user_id'))

    op.drop_table('mappa_disposizioni')
    op.drop_table('legami_impostazioni')
    with op.batch_alter_table('legami', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_legami_char_id'))

    op.drop_table('legami')
    with op.batch_alter_table('journal_entries', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_journal_entries_char_id'))
        batch_op.drop_index(batch_op.f('ix_journal_entries_author_id'))

    op.drop_table('journal_entries')
    op.drop_table('issues')
    with op.batch_alter_table('forge_entries', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_forge_entries_kind'))

    op.drop_table('forge_entries')
    op.drop_table('campaigns')
    op.drop_table('admin_log')
