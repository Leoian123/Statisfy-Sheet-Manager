"""La libreria della Forgia indica le entità per id: `forge_entries.abilita_id` diventa una colonna con foreign key,
`assigned_to` e `npc_id` ricevono la loro, e dentro `data` non restano copie di ciò che è del catalogo
(correzioni dopo l'audit «entità, non stringhe» dei passi 7a–7d: docs/migrazione/archivio/AUDIT_7.md, A1 e A3).

Revisione 0016 (precedente: 0015).
- `forge_entries.abilita_id`: la definizione del catalogo di una skill, di un incantesimo o di un miracolo. Finora
  stava dentro il JSON `data`, senza foreign key. Le abilità non si cancellano (si archiviano): nessun `ondelete`.
- `forge_entries.assigned_to` → `characters.id` e `forge_entries.npc_id` → `npcs.id`, tutte e due `SET NULL`: se il PG
  o il PNG viene eliminato la voce della libreria resta e perde il collegamento (è ciò che il programma faceva a mano
  per i PG). Un id che non corrisponde più a nessuno viene svuotato prima di creare il vincolo, e segnalato.
- Dentro `data`:
  - una voce **con** la sua definizione del catalogo non tiene più copie di ciò che è della definizione: il nome del
    dio e del dominio, la meccanica, l'effetto (la descrizione), i due numeri della potenza. Il riepilogo
    (`summary`), che conteneva quei nomi, si svuota: il programma lo compone quando lo mostra;
  - le sfere di un incantesimo si indicano con `sfera_id` e non più con il codice;
  - una voce **senza** definizione (salvata prima del catalogo delle abilità) indica il dio con `dio_id` e la
    categoria con `categoria_id`, se nel catalogo ci sono; ciò che non si trova resta com'è e viene segnalato;
  - nello storico delle assegnazioni resta l'id del PG, senza il nome (finché il PG esiste).
- Nelle meccaniche del catalogo (`abilita.mech`, `particolarita.mech`) un'etichetta che è il nome di un dio diventa
  il suo riferimento (`voce:<id>`), com'è già per le sfere dal passo 7c. Il wizard del Miracolo scriveva il nome del
  dio fra le etichette: ora il dio di un miracolo è un'etichetta derivata dalla definizione, quando lo si usa.
All'indietro tutto torna com'era: i nomi si rileggono dal catalogo di adesso, il riepilogo si ricompone in forma breve.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati è
idempotente; nessun SQL testuale.
"""
import copy
import logging
import re
import unicodedata

from alembic import op
import sqlalchemy as sa


revision = '0016'
down_revision = '0015'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

CON_DEFINIZIONE = ("skills", "spells", "miracles")
COPIE = ("mech", "god", "domain", "effect", "potenza_a", "potenza_b", "dio_id", "categoria_id")

md = sa.MetaData()
forge_entries = sa.Table(
    "forge_entries", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("kind", sa.String),
    sa.Column("name", sa.String), sa.Column("summary", sa.Text), sa.Column("data", sa.JSON),
    sa.Column("assigned_to", sa.Integer), sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer))
forge_prima = sa.Table(
    "forge_entries", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True), sa.Column("kind", sa.String),
    sa.Column("summary", sa.Text), sa.Column("data", sa.JSON), sa.Column("assigned_to", sa.Integer),
    sa.Column("npc_id", sa.Integer))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String))
npcs = sa.Table("npcs", md, sa.Column("id", sa.Integer, primary_key=True))
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("descrizione", sa.Text))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("dio_id", sa.Integer),
                   sa.Column("potenza_a", sa.Float), sa.Column("potenza_b", sa.Float), sa.Column("mech", sa.JSON))
particolarita = sa.Table("particolarita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("mech", sa.JSON))
PREFISSO = "voce:"
dio = sa.Table("dio", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("dominio_id", sa.Integer))
sfera = sa.Table("sfera", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))


def norm(testo) -> str:
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _forge(dopo: bool) -> sa.Table:
    """`forge_entries` com'è prima (`dopo` falso) e dopo questa revisione: la ricostruzione parte da qui e non da ciò
    che SQLite sa dire di lei, così vincoli e indici conservano il loro nome."""
    m = sa.MetaData()
    sa.Table('characters', m, sa.Column('id', sa.Integer, primary_key=True))
    sa.Table('npcs', m, sa.Column('id', sa.Integer, primary_key=True))
    sa.Table('abilita', m, sa.Column('voce_id', sa.Integer, primary_key=True))
    t = sa.Table(
        'forge_entries', m,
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
        *([sa.Column('abilita_id', sa.Integer(), nullable=True),
           sa.ForeignKeyConstraint(['assigned_to'], ['characters.id'], name='fk_forge_entries_assigned_to_characters',
                                   ondelete='SET NULL'),
           sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name='fk_forge_entries_npc_id_npcs', ondelete='SET NULL'),
           sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name='fk_forge_entries_abilita_id_abilita')]
          if dopo else []),
        sa.PrimaryKeyConstraint('id', name='pk_forge_entries'))
    for col in ('kind', *(['assigned_to', 'npc_id', 'abilita_id'] if dopo else [])):
        sa.Index(f'ix_forge_entries_{col}', t.c[col])
    return t


# ---------------------------------------------------------------- il catalogo, come lo leggono le due direzioni

def _catalogo(conn) -> dict:
    voci = conn.execute(sa.select(voce.c.id, voce.c.tipo, voce.c.nome, voce.c.nome_norm, voce.c.descrizione)).all()
    per_nome: dict[tuple[str, str], int] = {}
    for vid, tipo, _nome, nn, _d in voci:
        per_nome.setdefault((tipo, nn), vid)
    tipo_di = {v[0]: v[1] for v in voci}
    for vid, testo in conn.execute(sa.select(voce_alias.c.voce_id, voce_alias.c.testo_norm)):
        per_nome.setdefault((tipo_di.get(vid), testo), vid)
    return {
        "per_nome": per_nome,
        "nome": {v[0]: v[2] for v in voci},
        "descrizione": {v[0]: v[4] for v in voci},
        "abilita": {r.voce_id: r for r in conn.execute(sa.select(abilita))},
        "dominio_di": dict(conn.execute(sa.select(dio.c.voce_id, dio.c.dominio_id)).all()),
        "sfera_per_codice": {c: i for i, c in conn.execute(sa.select(sfera.c.voce_id, sfera.c.codice))},
        "codice_sfera": dict(conn.execute(sa.select(sfera.c.voce_id, sfera.c.codice)).all()),
        "pg": dict(conn.execute(sa.select(characters.c.id, characters.c.name)).all()),
    }


def _intero(v) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) else None


# ---------------------------------------------------------------- avanti

def _avanti(kind: str, dati: dict, aid: int | None, cat: dict, resti: list[str], dove: str) -> dict:
    """`data` di una voce con i soli riferimenti. `aid` = la sua definizione del catalogo (già verificata)."""
    d = copy.deepcopy(dati)
    d.pop("abilita_id", None)
    for a in d.get("assignments") or []:
        if isinstance(a, dict) and _intero(a.get("char_id")) in cat["pg"]:
            a.pop("name", None)
    if kind not in CON_DEFINIZIONE:
        return d
    for x in d.get("spheres") or []:
        if isinstance(x, dict) and "sphere" in x and "sfera_id" not in x:
            sid = cat["sfera_per_codice"].get(x.get("sphere"))
            if sid is None:
                resti.append(f"{dove}: la sfera «{x.get('sphere')}» non è nel catalogo")
                continue
            x.pop("sphere")
            x["sfera_id"] = sid
    if aid is not None:
        for k in COPIE:
            d.pop(k, None)
        return d
    if kind == "miracles" and "god" in d and "dio_id" not in d:
        gid = cat["per_nome"].get(("dio", norm(d.get("god"))))
        if gid is None:
            resti.append(f"{dove}: il dio «{d.get('god')}» non è nel catalogo")
        else:
            d.pop("god")
            d.pop("domain", None)
            d["dio_id"] = gid
    if kind == "skills" and "categoria_id" not in d:
        cid = cat["per_nome"].get(("categoria_skill", norm(d.get("type"))))
        if cid is not None:
            d["categoria_id"] = cid
    return d


# ---------------------------------------------------------------- indietro

def _riepilogo(kind: str, d: dict) -> str:
    """Il riepilogo di una voce in forma breve, per il programma di prima (che lo leggeva dalla colonna)."""
    if kind == "miracles":
        return " · ".join(x for x in (str(d.get("god") or ""), f"Lv {d.get('level')}" if d.get("level") else "",
                                      f"{d.get('cost')} MP" if d.get("cost") else "") if x)
    if kind == "spells":
        sf = "+".join(str(x.get("sphere")) for x in d.get("spheres") or [] if isinstance(x, dict) and x.get("sphere"))
        return " · ".join(x for x in (f"Lv {d.get('castLevel')}" if d.get("castLevel") else "", sf,
                                      f"{d.get('cost')} MP" if d.get("cost") else "") if x)
    return " · ".join(x for x in (str(d.get("type") or ""), str(d.get("mode") or "")) if x)


def _indietro(kind: str, dati: dict, aid: int | None, cat: dict) -> dict:
    d = copy.deepcopy(dati)
    for a in d.get("assignments") or []:
        if isinstance(a, dict) and "name" not in a and _intero(a.get("char_id")) in cat["pg"]:
            a["name"] = cat["pg"][a["char_id"]]
    if kind not in CON_DEFINIZIONE:
        return d
    for x in d.get("spheres") or []:
        if isinstance(x, dict) and "sfera_id" in x:
            codice = cat["codice_sfera"].get(x.get("sfera_id"))
            if codice is not None:
                x.pop("sfera_id")
                x["sphere"] = codice
    d.pop("categoria_id", None)
    gid = d.pop("dio_id", None)
    if aid is not None:
        a = cat["abilita"].get(aid)
        d["abilita_id"] = aid
        d.setdefault("effect", cat["descrizione"].get(aid) or "")
        if kind == "miracles" and a is not None:
            gid = a.dio_id
            d.setdefault("potenza_a", a.potenza_a)
            d.setdefault("potenza_b", a.potenza_b)
    if kind == "miracles" and gid is not None and "god" not in d:
        d["god"] = cat["nome"].get(gid, "")
        d["domain"] = cat["nome"].get(cat["dominio_di"].get(gid), "")
    return d


# ---------------------------------------------------------------- le etichette che sono un dio

def _etichette(m: dict, f) -> dict:
    """Copia della meccanica con ogni etichetta (quelle dell'abilità e quella di ogni rider) passata da `f`."""
    out = copy.deepcopy(m)
    if isinstance(out.get("etichette"), list):
        out["etichette"] = list(dict.fromkeys(f(x) for x in out["etichette"]))
    for r in out.get("rider") or []:
        if isinstance(r, dict) and r.get("etichetta"):
            r["etichetta"] = f(r["etichetta"])
    return out


def traduci_etichette(conn, avanti: bool = True) -> int:
    """Avanti: il nome (o un altro nome) di un dio scritto come etichetta diventa `voce:<id>`. Indietro: il
    riferimento a un dio torna il suo nome. Idempotente; ritorna quante meccaniche sono cambiate."""
    cat = _catalogo(conn)
    per_nome = {n: vid for (tipo, n), vid in cat["per_nome"].items() if tipo == "dio"}
    dei_ids = set(per_nome.values())

    def avanti_f(x):
        t = str(x or "").lstrip("#").strip()
        vid = per_nome.get(norm(t)) if not t.startswith(PREFISSO) else None
        return f"{PREFISSO}{vid}" if vid is not None else x

    def indietro_f(x):
        t = str(x or "").lstrip("#").strip()
        vid = int(t[len(PREFISSO):]) if t.startswith(PREFISSO) and t[len(PREFISSO):].isdigit() else None
        return cat["nome"].get(vid, x) if vid in dei_ids else x
    cambiate = 0
    for tabella, chiave in ((abilita, abilita.c.voce_id), (particolarita, particolarita.c.id)):
        if not sa.inspect(conn).has_table(tabella.name):
            continue
        for rid, m in conn.execute(sa.select(chiave, tabella.c.mech)).all():
            if not isinstance(m, dict):
                continue
            nuova = _etichette(m, avanti_f if avanti else indietro_f)
            if nuova != m:
                conn.execute(sa.update(tabella).where(chiave == rid).values(mech=nuova))
                cambiate += 1
    return cambiate


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    colonne = {c["name"] for c in sa.inspect(conn).get_columns('forge_entries')}
    if 'abilita_id' not in colonne:
        # un collegamento che non porta più a nessuno si svuota: il vincolo che nasce non lo accetterebbe
        vivi_pg = sa.select(characters.c.id)
        vivi_png = sa.select(npcs.c.id)
        for col, vivi, cosa in ((forge_prima.c.assigned_to, vivi_pg, "PG"), (forge_prima.c.npc_id, vivi_png, "PNG")):
            orfane = conn.execute(sa.select(forge_prima.c.id, col).where(col.is_not(None), col.not_in(vivi))).all()
            for eid, rif in orfane:
                log.warning("Libreria della Forgia: la voce %s indicava il %s %s, che non esiste più. Collegamento tolto.",
                            eid, cosa, rif)
                conn.execute(sa.update(forge_prima).where(forge_prima.c.id == eid).values({col.name: None}))
        with op.batch_alter_table('forge_entries', schema=None, copy_from=_forge(False), recreate='always') as batch_op:
            batch_op.add_column(sa.Column('abilita_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(batch_op.f('fk_forge_entries_assigned_to_characters'), 'characters',
                                        ['assigned_to'], ['id'], ondelete='SET NULL')
            batch_op.create_foreign_key(batch_op.f('fk_forge_entries_npc_id_npcs'), 'npcs', ['npc_id'], ['id'],
                                        ondelete='SET NULL')
            batch_op.create_foreign_key(batch_op.f('fk_forge_entries_abilita_id_abilita'), 'abilita', ['abilita_id'],
                                        ['voce_id'])
            batch_op.create_index(batch_op.f('ix_forge_entries_assigned_to'), ['assigned_to'], unique=False)
            batch_op.create_index(batch_op.f('ix_forge_entries_npc_id'), ['npc_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_forge_entries_abilita_id'), ['abilita_id'], unique=False)

    cat = _catalogo(conn)
    resti: list[str] = []
    cambiate = 0
    for r in conn.execute(sa.select(forge_entries)).all():
        dati = r.data if isinstance(r.data, dict) else {}
        aid = r.abilita_id
        if aid is None and r.kind in CON_DEFINIZIONE:
            scritto = _intero(dati.get("abilita_id"))
            if scritto is not None and scritto not in cat["abilita"]:
                resti.append(f"voce {r.id}: l'abilità {scritto} non è nel catalogo, collegamento tolto")
                scritto = None
            aid = scritto
        nuovi = _avanti(r.kind, dati, aid, cat, resti, f"voce {r.id}")
        valori: dict = {}
        if nuovi != dati:
            valori["data"] = nuovi
        if aid != r.abilita_id:
            valori["abilita_id"] = aid
        if aid is not None and r.kind in CON_DEFINIZIONE and r.summary:
            valori["summary"] = ""  # conteneva i nomi del dio e delle sfere: il programma lo compone quando lo mostra
        if valori:
            conn.execute(sa.update(forge_entries).where(forge_entries.c.id == r.id).values(**valori))
            cambiate += 1
    if cambiate:
        log.info("Libreria della Forgia: %s voci passate ai riferimenti.", cambiate)
    for x in resti:
        log.warning("Libreria della Forgia, lasciato com'è (%s).", x)
    etichette = traduci_etichette(conn, avanti=True)
    if etichette:
        log.info("Meccaniche del catalogo: in %s l'etichetta con il nome di un dio è diventata il suo riferimento.", etichette)


def downgrade() -> None:
    conn = op.get_bind()
    traduci_etichette(conn, avanti=False)
    cat = _catalogo(conn)
    for r in conn.execute(sa.select(forge_entries)).all():
        dati = r.data if isinstance(r.data, dict) else {}
        vecchi = _indietro(r.kind, dati, r.abilita_id, cat)
        valori: dict = {}
        if vecchi != dati:
            valori["data"] = vecchi
        if r.kind in CON_DEFINIZIONE and not r.summary:
            valori["summary"] = _riepilogo(r.kind, vecchi)
        if valori:
            conn.execute(sa.update(forge_entries).where(forge_entries.c.id == r.id).values(**valori))
    with op.batch_alter_table('forge_entries', schema=None, copy_from=_forge(True), recreate='always') as batch_op:
        batch_op.drop_index(batch_op.f('ix_forge_entries_abilita_id'))
        batch_op.drop_index(batch_op.f('ix_forge_entries_npc_id'))
        batch_op.drop_index(batch_op.f('ix_forge_entries_assigned_to'))
        batch_op.drop_constraint(batch_op.f('fk_forge_entries_abilita_id_abilita'), type_='foreignkey')
        batch_op.drop_constraint(batch_op.f('fk_forge_entries_npc_id_npcs'), type_='foreignkey')
        batch_op.drop_constraint(batch_op.f('fk_forge_entries_assigned_to_characters'), type_='foreignkey')
        batch_op.drop_column('abilita_id')
