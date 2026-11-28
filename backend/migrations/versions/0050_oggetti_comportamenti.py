"""Oggetti, pacchetto B: ciò che un oggetto fa (docs/migrazione/archivio/OGGETTI_B.md; D163–D166, D170).

Revisione 0050 (precedente: 0049).
- **Espandi**:
  - `concessione.vale_se` e `fonte_statistica.vale_se` (D164): quando vale una concessione o una riga di statistica
    di una fonte che ha stati (un oggetto: `indossato` o `posseduto`); vuoto per le altre fonti. CHECK sui due valori.
  - `oggetto.uso_id` (l'abilità attiva del catalogo che usare l'oggetto esegue, D166; foreign key e indice),
    `oggetto.uso_consuma` (usarlo consuma una copia) e `oggetto.uso_vale_se` (si usa mentre è indossato o mentre è
    posseduto), con i CHECK: `uso_vale_se` c'è solo con l'uso, e vale uno dei due stati.
- **Converti** (D170): l'equipaggiamento iniziale di ogni classe (`classe.equip_iniziale`, il JSON di prima) diventa
  definizioni del catalogo degli oggetti e concessioni di oggetti della classe, non vincolate, una copia ciascuna.
  Una definizione con lo stesso nome che c'è già si usa com'è; una concessione che c'è già non si ripete. Della
  definizione nuova si portano nome, descrizione (il testo di prima), slot (dal tipo di equipaggiamento: «due mani»
  è un'alternativa con due slot), categoria (dal tipo, solo per classificare: D159), requisiti (codice → id della
  statistica) e peso. Bonus e danno base di prima non diventano nulla: sono un'abilità che il Master scrive (D82,
  D165); il registro dice quali.
- **Contrai**: `classe.equip_iniziale` si toglie.

Idempotente: colonne solo se mancano (o se ci sono, per toglierle), definizioni e concessioni solo se mancano.

Tornando indietro: `classe.equip_iniziale` torna, con l'elenco degli oggetti che ogni classe concede (i dati di prima
per gli oggetti del seed delle quattro classi di partenza, solo il nome per gli altri). Le concessioni di oggetti e
ciò che un oggetto concede o dà (righe di `concessione` e `fonte_statistica` con un oggetto come fonte) si tolgono,
con il registro: il programma di prima non sa che un oggetto concede. Le definizioni restano nel catalogo. Le
colonne nuove si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import copy
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0050'
down_revision = '0049'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

VALE_SE = ("indossato", "posseduto")

# Stessi dati di app/oggetti.py (SLOT_DI_PRIMA, CATEGORIA_DI_PRIMA): una revisione non importa l'app.
SLOT_DI_PRIMA = {
    "elmo": [["testa"]], "amuleto": [["collo"]], "spallacci": [["spalle"]], "mantello": [["mantello"]],
    "corazza": [["torso"]], "bracciali": [["polsi"]], "guanti": [["mani"]], "cintura": [["cintura"]],
    "gambali": [["gambe"]], "stivali": [["piedi"]], "anello": [["anello1"], ["anello2"]],
    "ninnolo": [["ninnolo1"], ["ninnolo2"]], "unaMano": [["manoPrincipale"], ["manoSecondaria"]],
    "manoPrincipale": [["manoPrincipale"]], "dueMani": [["manoPrincipale", "manoSecondaria"]],
    "scudo": [["manoSecondaria"]], "tenuto": [["manoSecondaria"]]}
CATEGORIA_DI_PRIMA = {"Arma": {"unaMano": "Armi a una mano", "dueMani": "Armi a due mani", None: "Armi"},
                      "Armatura": {None: "Armature"}, "Scudo": {None: "Scudi"}, "Accessorio": {None: "Accessori"},
                      "Libro": {None: "Libri"}, "Strumento": {None: "Strumenti"}}
# L'equipaggiamento iniziale delle quattro classi di partenza (app/rules.py `CLASSES`), com'era: serve a tornare
# indietro con i dati di prima.
EQUIP_SEED = {
    "Spada di Ferro": {"name": "Spada di Ferro", "type": "Arma", "equip_type": "unaMano", "weapon_base": 20,
                       "req": {"STR": 15}, "weight": 3, "stats_text": "Una mano · Base 20"},
    "Armatura di Cuoio Rinforzato": {"name": "Armatura di Cuoio Rinforzato", "type": "Armatura",
                                     "equip_type": "corazza", "bonus": {"difesa": 5}, "weight": 5,
                                     "stats_text": "Difesa 5"},
    "Scudo di Legno": {"name": "Scudo di Legno", "type": "Scudo", "equip_type": "scudo", "bonus": {"blocco": 20},
                       "weight": 4, "stats_text": "Blocco 20%"},
    "Bastone di Frassino": {"name": "Bastone di Frassino", "type": "Arma", "equip_type": "dueMani", "weapon_base": 18,
                            "req": {"INT": 15}, "weight": 3, "stats_text": "Due mani · Base 18 · +10% Mana"},
    "Vesti di Stoffa": {"name": "Vesti di Stoffa", "type": "Armatura", "equip_type": "corazza",
                        "bonus": {"difesaMagica": 2}, "weight": 2, "stats_text": "+3 Regen Mana"},
    "Grimorio Basilare": {"name": "Grimorio Basilare", "type": "Libro", "equip_type": None, "weight": 1,
                          "stats_text": "Dardo Magico + 2 slot liberi"},
    "Daga Affilata": {"name": "Daga Affilata", "type": "Arma", "equip_type": "unaMano", "weapon_base": 15,
                      "bonus": {"critico": 5}, "req": {"DEX": 15}, "weight": 1,
                      "stats_text": "Una mano · Base 15 · +5% Critico"},
    "Armatura di Cuoio Morbido": {"name": "Armatura di Cuoio Morbido", "type": "Armatura", "equip_type": "corazza",
                                  "bonus": {"evasione": 10}, "weight": 4, "stats_text": "+10% Evasione"},
    "Kit da Scasso": {"name": "Kit da Scasso", "type": "Strumento", "equip_type": None, "weight": 1,
                      "stats_text": "Grimaldelli e lime"},
    "Mazza Benedetta": {"name": "Mazza Benedetta", "type": "Arma", "equip_type": "unaMano", "weapon_base": 20,
                        "req": {"STR": 12}, "weight": 3, "stats_text": "Una mano · Base 20 · +10% vs non-morti"},
    "Vesti Sacre": {"name": "Vesti Sacre", "type": "Armatura", "equip_type": "corazza", "bonus": {"difesaMagica": 5},
                    "weight": 2, "stats_text": "Difesa magica 5"},
    "Simbolo Sacro": {"name": "Simbolo Sacro", "type": "Accessorio", "equip_type": "tenuto", "weight": 0.5,
                      "stats_text": "Tenuto in mano secondaria · Focus divino"},
}

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
    sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
    sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
    sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
statistica = sa.Table("statistica", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                      sa.Column("codice", sa.String))
categoria_oggetto = sa.Table("categoria_oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("peso", sa.Float),
                   sa.Column("impilabile", sa.Boolean))
oggetto_categoria = sa.Table("oggetto_categoria", md, sa.Column("oggetto_id", sa.Integer, primary_key=True),
                             sa.Column("categoria_id", sa.Integer, primary_key=True))
oggetto_slot = sa.Table("oggetto_slot", md, sa.Column("oggetto_id", sa.Integer, primary_key=True),
                        sa.Column("alternativa", sa.Integer, primary_key=True),
                        sa.Column("slot", sa.String, primary_key=True))
oggetto_requisito = sa.Table("oggetto_requisito", md, sa.Column("oggetto_id", sa.Integer, primary_key=True),
                             sa.Column("statistica_id", sa.Integer, primary_key=True), sa.Column("valore", sa.Float))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("fonte_id", sa.Integer), sa.Column("oggetto_id", sa.Integer),
                       sa.Column("vincolata", sa.Boolean), sa.Column("parametri", sa.JSON))
fonte_statistica = sa.Table("fonte_statistica", md, sa.Column("id", sa.Integer, primary_key=True),
                            sa.Column("fonte_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _classe(con_equip: bool) -> sa.Table:
    colonne = [sa.Column("voce_id", sa.Integer, primary_key=True)]
    return sa.Table("classe", sa.MetaData(), *colonne, *([sa.Column("equip_iniziale", sa.JSON)] if con_equip else []))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _ricrea(conn, tabella: str, fai, *, autoincrement: bool = False) -> None:
    """Ricostruisce la tabella con le modifiche di `fai(batch_op)`. Con AUTOINCREMENT tiene il contatore degli id
    (un id non si riusa mai)."""
    sqlite = conn.dialect.name == "sqlite" and sa.inspect(conn).has_table("sqlite_sequence")
    ultimo = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella)) \
        if sqlite and autoincrement else None
    prima = sa.Table(tabella, sa.MetaData(), autoload_with=conn, **({"sqlite_autoincrement": True} if autoincrement else {}))
    with op.batch_alter_table(tabella, schema=None, copy_from=prima, recreate="always") as batch_op:
        fai(batch_op)
    if ultimo is not None:
        ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
        if ora is None:
            conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
        elif ora < ultimo:
            conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


# ---------------------------------------------------------------- colonne

def espandi(conn) -> None:
    if "vale_se" not in _colonne(conn, "concessione"):
        def fai(b):
            b.add_column(sa.Column("vale_se", sa.String(length=20), nullable=True))
            b.create_check_constraint(b.f("ck_concessione_vale_se"), "vale_se IS NULL OR " + _in("vale_se", VALE_SE))
        _ricrea(conn, "concessione", fai, autoincrement=True)
    if "vale_se" not in _colonne(conn, "fonte_statistica"):
        def fai(b):
            b.add_column(sa.Column("vale_se", sa.String(length=20), nullable=True))
            b.create_check_constraint(b.f("ck_fonte_statistica_vale_se"),
                                      "vale_se IS NULL OR " + _in("vale_se", VALE_SE))
        _ricrea(conn, "fonte_statistica", fai, autoincrement=True)
    if "uso_id" not in _colonne(conn, "oggetto"):
        def fai(b):
            b.add_column(sa.Column("uso_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("uso_consuma", sa.Boolean(), server_default="0", nullable=False))
            b.add_column(sa.Column("uso_vale_se", sa.String(length=20), nullable=True))
            b.create_foreign_key(b.f("fk_oggetto_uso_id_abilita"), "abilita", ["uso_id"], ["voce_id"])
            b.create_check_constraint(b.f("ck_oggetto_uso_vale_se"), "(uso_id IS NULL) = (uso_vale_se IS NULL)")
            b.create_check_constraint(b.f("ck_oggetto_uso_vale_se_valori"),
                                      "uso_vale_se IS NULL OR " + _in("uso_vale_se", VALE_SE))
            b.create_index(b.f("ix_oggetto_uso_id"), ["uso_id"], unique=False)
        _ricrea(conn, "oggetto", fai)


def contrai_nuove(conn) -> None:
    if "uso_id" in _colonne(conn, "oggetto"):
        def fai(b):
            b.drop_index(b.f("ix_oggetto_uso_id"))
            b.drop_constraint(b.f("ck_oggetto_uso_vale_se_valori"), type_="check")
            b.drop_constraint(b.f("ck_oggetto_uso_vale_se"), type_="check")
            b.drop_constraint(b.f("fk_oggetto_uso_id_abilita"), type_="foreignkey")
            b.drop_column("uso_vale_se")
            b.drop_column("uso_consuma")
            b.drop_column("uso_id")
        _ricrea(conn, "oggetto", fai)
    for t in ("fonte_statistica", "concessione"):
        if "vale_se" in _colonne(conn, t):
            def fai(b, t=t):
                b.drop_constraint(b.f(f"ck_{t}_vale_se"), type_="check")
                b.drop_column("vale_se")
            _ricrea(conn, t, fai, autoincrement=True)


# ---------------------------------------------------------------- l'equipaggiamento iniziale (D170)

def _definizione(conn, x: dict, ora: str, note: list[str]) -> int | None:
    """La definizione con il nome dell'oggetto di prima: quella che c'è, oppure una nuova (nome, descrizione, slot,
    categoria, requisiti, peso). None se l'oggetto non ha nome."""
    nome = str(x.get("name") or "").strip()[:120]
    if not nome:
        return None
    oid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "oggetto", voce.c.nome_norm == norm(nome)))
    if oid is not None:
        return oid
    oid = conn.execute(voce.insert().values(
        tipo="oggetto", sottotipo="", nome=nome, nome_norm=norm(nome),
        descrizione=str(x.get("stats_text") or "").strip() or None, stato="definita", created_at=ora, updated_at=ora,
        version=1)).inserted_primary_key[0]
    peso = x.get("weight")
    conn.execute(oggetto.insert().values(voce_id=oid, impilabile=False,
                                         peso=float(peso) if isinstance(peso, (int, float)) and peso >= 0 else None))
    for i, alt in enumerate(SLOT_DI_PRIMA.get(x.get("equip_type") or "", []), 1):
        for s in alt:
            conn.execute(oggetto_slot.insert().values(oggetto_id=oid, alternativa=i, slot=s))
    tipi = CATEGORIA_DI_PRIMA.get(x.get("type")) or {}
    cat_nome = tipi.get(x.get("equip_type")) or tipi.get(None)
    if cat_nome:
        cid = conn.scalar(sa.select(voce.c.id).join(categoria_oggetto, categoria_oggetto.c.voce_id == voce.c.id)
                          .where(voce.c.nome_norm == norm(cat_nome)))
        if cid is not None:
            conn.execute(oggetto_categoria.insert().values(oggetto_id=oid, categoria_id=cid))
    for codice, v in (x.get("req") or {}).items() if isinstance(x.get("req"), dict) else ():
        sid = conn.scalar(sa.select(statistica.c.voce_id).where(statistica.c.codice == str(codice)))
        if sid is not None and isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
            conn.execute(oggetto_requisito.insert().values(oggetto_id=oid, statistica_id=sid, valore=float(v)))
    perso = [k for k in ("bonus", "weapon_base", "stats") if x.get(k)]
    if perso:
        note.append(f"«{nome}» ({', '.join(perso)})")
    return oid


def converti(conn) -> dict[str, int]:
    """L'equipaggiamento iniziale di ogni classe → definizioni e concessioni di oggetti (D170). {cosa: quante}."""
    fatte = {"classi": 0, "definizioni": 0, "concessioni": 0}
    if "classe" not in _tabelle(conn) or "equip_iniziale" not in _colonne(conn, "classe"):
        return fatte
    classe = _classe(True)
    ora = _ora()
    persi: list[str] = []
    prima = conn.scalar(sa.select(sa.func.count()).select_from(oggetto)) or 0
    for kid, equip in conn.execute(sa.select(classe.c.voce_id, classe.c.equip_iniziale).order_by(classe.c.voce_id)).all():
        if not isinstance(equip, list) or not equip:
            continue
        fatte["classi"] += 1
        for x in equip:
            if not isinstance(x, dict):
                continue
            oid = _definizione(conn, x, ora, persi)
            if oid is None or oid == kid:
                continue
            gia = conn.scalar(sa.select(concessione.c.id).where(concessione.c.fonte_id == kid,
                                                                concessione.c.oggetto_id == oid))
            if gia is None:
                conn.execute(concessione.insert().values(fonte_id=kid, oggetto_id=oid, vincolata=False, parametri=None))
                fatte["concessioni"] += 1
    fatte["definizioni"] = (conn.scalar(sa.select(sa.func.count()).select_from(oggetto)) or 0) - prima
    if persi:
        log.warning("D170 (0050): di questi oggetti dell'equipaggiamento iniziale non si portano bonus e danno base (sono "
                    "un'abilità che il Master scrive, D82, D165): %s.", ", ".join(dict.fromkeys(persi)))
    return fatte


def upgrade() -> None:
    conn = op.get_bind()
    espandi(conn)
    fatte = converti(conn)
    if any(fatte.values()):
        log.info("D170 (0050): l'equipaggiamento iniziale di %s classi diventa %s definizioni nuove nel catalogo degli "
                 "oggetti e %s concessioni di oggetti, non vincolate.", fatte["classi"], fatte["definizioni"],
                 fatte["concessioni"])
    if "classe" in _tabelle(conn) and "equip_iniziale" in _colonne(conn, "classe"):
        _ricrea(conn, "classe", lambda b: b.drop_column("equip_iniziale"))


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    oggetti = sa.select(voce.c.id).where(voce.c.tipo == "oggetto")
    equip: dict[int, list] = {}
    if "concessione" in tabelle:
        for kid, nome in conn.execute(sa.select(concessione.c.fonte_id, voce.c.nome)
                                      .join(voce, voce.c.id == concessione.c.oggetto_id)
                                      .where(voce.c.tipo == "oggetto").order_by(concessione.c.id)):
            equip.setdefault(kid, []).append(copy.deepcopy(EQUIP_SEED.get(nome) or {"name": nome}))
        via = sa.select(concessione.c.id).where(sa.or_(concessione.c.oggetto_id.in_(oggetti),
                                                       concessione.c.fonte_id.in_(oggetti)))
        ids = list(conn.scalars(via))
        if ids:  # chi indica quelle righe: il conto delle consegne si toglie, un insight e un'istanza restano senza
            for nome, azione in (("consegna", "togli"), ("insight", "svuota"), ("pg_abilita", "svuota")):
                if nome not in tabelle:
                    continue
                t = sa.Table(nome, sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                             sa.Column("concessione_id", sa.Integer))
                q = t.c.concessione_id.in_(ids)
                n = conn.execute(sa.delete(t).where(q) if azione == "togli"
                                 else sa.update(t).where(q).values(concessione_id=None)).rowcount
                if n and nome == "pg_abilita":
                    log.warning("Oggetti (0050): %s abilità concesse da un oggetto restano al personaggio come sue.", n)
        n = conn.execute(sa.delete(concessione).where(concessione.c.id.in_(ids))).rowcount if ids else 0
        if n:
            log.warning("Oggetti (0050): %s concessioni di oggetti o da oggetti si tolgono (il programma di prima non sa "
                        "che un oggetto concede o si concede).", n)
    if "fonte_statistica" in tabelle:
        if "dono_statistica" in tabelle:  # un dono resta, senza la riga da cui viene (come il SET NULL del database)
            dono = sa.Table("dono_statistica", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                            sa.Column("fonte_statistica_id", sa.Integer))
            conn.execute(sa.update(dono).where(dono.c.fonte_statistica_id.in_(
                sa.select(fonte_statistica.c.id).where(fonte_statistica.c.fonte_id.in_(oggetti))))
                .values(fonte_statistica_id=None))
        n = conn.execute(sa.delete(fonte_statistica).where(fonte_statistica.c.fonte_id.in_(oggetti))).rowcount
        if n:
            log.warning("Oggetti (0050): %s righe «Statistiche che dà» degli oggetti si tolgono.", n)
    if "classe" in tabelle and "equip_iniziale" not in _colonne(conn, "classe"):
        _ricrea(conn, "classe", lambda b: b.add_column(sa.Column("equip_iniziale", sa.JSON(), nullable=True)))
        classe = _classe(True)
        for kid, righe in equip.items():
            conn.execute(classe.update().where(classe.c.voce_id == kid).values(equip_iniziale=righe))
    contrai_nuove(conn)
