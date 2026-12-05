"""I regni, passo 1 (D289–D308; scelte tecniche 4000–4099).

Revisione 0067 (precedente: 0066).
- **Espandi**: `voce.tipo` accetta `regno`, `forma_governo`, `tipo_possedimento`, `tipo_relazione`,
  `legge_successione`, `misura` e `piano`. Tabelle nuove: `regno` (la composizione di pezzi per id: forma di governo,
  culto, moneta; la chiave per il generatore dei PNG; le opportunità di partenza), `regno_popolo`, `regno_mercato`,
  `regno_cambio`, `regno_relazione` (con inizio e fine sull'orologio), `misura_modificatore` (ciò che un pezzo fa a un
  dominio), `tipo_possedimento` (con l'emergenza: N città fanno una provincia, e la portata), `possedimento` (titolare,
  amministratore, contenitore), `possedimento_misura`, `possedimento_posizione` (piano, x, y, da un'ora a un'ora),
  `vassallaggio`, `seggio`, `seggio_elettore`, `innesco_regno`, `regno_evento` (la storia).
- **Il mondo di partenza** (`MONDO`, `semina_mondo`): i pezzi del catalogo e i dodici regni di D289 con i loro seggi,
  popoli, mercato, cambi, relazioni e possedimenti (i Liberi Confini sono una regione senza titolare, terra di
  nessuno). Solo se non c'è ancora un regno e il DB ha dei dati (un utente): un DB nuovo lo semina l'app
  (`app/regni.assicura_seed`), **con questa stessa funzione** (un dato e un caricatore soli).
- **Contrai** (D291, D298): `characters.regno` (un nome) lascia il posto a `regno_di_partenza_id` e `cittadinanza_id`.
  D59 non chiede di convertire, ma il nome scritto si riconosce senza ambiguità fra i regni del seme (nome o altro
  nome): le schede prendono quel regno come partenza e cittadinanza; un nome che non si riconosce resta vuoto, con il
  registro.

Idempotente: il vincolo di `voce.tipo` si ricostruisce solo se non ammette ancora i tipi nuovi, le tabelle si creano
solo se mancano, il mondo si semina solo se non c'è un regno, la colonna di `characters` si toglie solo se c'è.

Tornando indietro: `characters.regno` torna, con il nome della cittadinanza (o della partenza; vuoto se nessuna); le
tabelle nuove si tolgono (il registro dice quanti regni, possedimenti e seggi si perdono) con le voci dei tipi nuovi e
le righe che le nominano (altri nomi, flag, allegati delle missioni). I titoli dei seggi e le monete restano nel
catalogo: sono titoli e oggetti come gli altri.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0067'
down_revision = '0066'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPI_PRIMA = ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza',
              'titolo', 'creatura', 'dominio', 'categoria_skill', 'categoria_oggetto', 'oggetto')
TIPI_NUOVI = ('regno', 'forma_governo', 'tipo_possedimento', 'tipo_relazione', 'legge_successione', 'misura', 'piano')
TIPI_DOPO = TIPI_PRIMA + TIPI_NUOVI
ANNO = 360 * 86400  # D315: l'anno di gioco ha 360 giorni (12 × 30); il calendario resta un contratto (D261)

# ---------------------------------------------------------------- il mondo di partenza (D289)
# Valori di seme (D26): il Master li cambia. Le fonti sono D289–D299, le risposte D309–D318 e i file del generatore
# dei PNG (`backend/png/preset/luoghi/regni.yaml`, da cui l'identità dei regni si è spostata qui). Il caricatore scrive
# ciò che lo schema del momento sa tenere (`semina_mondo`): la revisione 0068 porta i culti con la quota e il baratto,
# e converte i DB seminati prima con il seme di prima.

# D317: i seggi del consiglio di Mysteria, nell'ordine (Aureus è in esilio: nessun seggio)
CASATE_DI_MYSTERIA = (
    ("Casata Nocturn", "Signori dell'Ombra, una dei Tre Supremi: spionaggio, intelligence, diplomazia."),
    ("Casata Argentum", "I Banchieri, una dei Tre Supremi: il sistema bancario e il commercio internazionale."),
    ("Casata Carmesinus", "La Forza Militare, una dei Tre Supremi: l'esercito cittadino e l'industria bellica."),
    ("Casata Viridian", "Maestri dell'Alchimia: medicina, alchimia avanzata, ricerca magica."),
    ("Casata Nix", "Signori del Ghiaccio: conservazione, trasporti, la logistica del freddo."),
    ("Casata Electrum", "Le Comunicazioni: la rete delle comunicazioni magiche della città."),
    ("Casata Obsidian", "Gli Architetti: costruzioni, infrastrutture, monumenti."),
) + tuple((f"Casata da nominare {r}", "Una delle dodici casate: il nome lo darà l'autore (D317).")
          for r in ("I", "II", "III", "IV"))
# D309: le sette torri di Valheim (nome, immagine e storia li darà l'autore)
TORRI_DI_VALHEIM = tuple(f"Torre {r}" for r in ("I", "II", "III", "IV", "V", "VI", "VII"))

MONDO = {
    "piani": [
        ("Continente occidentale", "Il continente dei regni di Valeria, Qadesh, Frostland, Mysteria, Eldermoor e dei "
                                   "Liberi Confini."),
        ("Continente orientale", "Il continente dell'Impero Celeste."),
        ("Profondità marine", "Il fondo del mare, dove sta Abyssos."),
        ("Cieli", "Il cielo, dove vola l'Accademia di Traysimos."),
    ],
    "misure": [
        ("Abitanti", "Quante persone vivono nel possedimento."),
        ("Produzione", "Quanto produce in un anno, in corone di valore."),
        ("Ricchezza", "Il tesoro accumulato, in corone."),
        ("Forza militare", "Quanti armati può schierare."),
        ("Produzione giornaliera", "Quanti elementi produce in un giorno per chi lo tiene (le torri di Valheim, D309)."),
    ],
    "forme": [
        ("Corte Regia", "Un re o una regina e la sua corte; i nobili tengono le terre come vassalli.",
         [("Produzione", "aumenta", 10)]),
        ("Corte Imperiale", "Un sovrano su molti popoli e province, con una corte e i suoi governatori.",
         [("Forza militare", "aumenta", 15)]),
        ("Consiglio", "Un consiglio di pari (famiglie, torri, anziani) governa insieme.",
         [("Ricchezza", "aumenta", 10)]),
        ("Tirannide", "Uno solo governa con la forza.",
         [("Forza militare", "aumenta", 20), ("Produzione", "aumenta", -10)]),
        ("Confederazione", "Clan e comunità alleate, ognuna con i suoi capi.", [("Forza militare", "aumenta", 10)]),
        ("Gilda mercantile", "Una gilda di mercanti governa la città.", [("Ricchezza", "aumenta", 20)]),
        ("Federazione piratesca", "Capitani di navi che si uniscono e si separano, ed eleggono un re dei pirati.",
         [("Forza militare", "aumenta", 10), ("Produzione", "aumenta", -10)]),
        ("Shogunato", "Uno shogun governa con i suoi signori della guerra.", [("Forza militare", "aumenta", 15)]),
        ("Accademia", "Maestri della magia governano un'istituzione del sapere.", [("Ricchezza", "aumenta", 5)]),
    ],
    # (nome, descrizione, portata, emerge da, soglia)
    "tipi_possedimento": [
        ("Città", "Una città, con le sue mura e il suo mercato.", 10, None, None),
        ("Villaggio", "Un villaggio o un paese.", 3, None, None),
        ("Castello", "Una fortezza e le terre attorno.", 5, None, None),
        ("Miniera", "Una miniera.", 2, None, None),
        ("Porto", "Un porto.", 4, None, None),
        ("Zona di interesse", "Un luogo che conta: un passo, un santuario, una rovina.", 2, None, None),
        ("Nave", "Una nave, che si sposta.", 1, None, None),
        ("Orda", "Un'orda in marcia.", 5, None, None),
        ("Torre", "Una torre (le torri di Valheim).", 1, None, None),
        ("Quartiere", "Un quartiere di una città.", None, None, None),
        ("Provincia", "Una provincia: con un nome, o emersa da cinque città tenute dallo stesso titolare.", 50,
         "Città", 5),
        ("Regione", "Una regione: terre ampie, con o senza un governo.", 100, None, None),
    ],
    "tipi_relazione": [
        ("Alleanza", "Due regni alleati."),
        ("Alleanza temporanea", "Un'alleanza di convenienza, finché serve."),
        ("Guerra", "Due regni in guerra."),
        ("Neutralità", "Un regno neutrale verso l'altro."),
        ("Occupazione", "Un regno occupa terre dell'altro."),
        ("Inimicizia", "Nemici naturali, anche senza una guerra aperta."),
    ],
    # (nome, descrizione, flag)
    "leggi": [
        ("Successione ereditaria", "Siede l'erede di chi sedeva, secondo il suo casato.", []),
        ("Elezione", "Gli elettori scelgono chi siede; chi sedeva può essere scelto di nuovo.", ["rieleggibile"]),
        ("Elezione della torre", "I membri della torre eleggono fra loro il loro arcialchimista; chi sedeva può "
                                 "essere rieletto.", ["rieleggibile", "candidati_elettori"]),
        ("Acclamazione dei capitani", "I capitani acclamano uno di loro.", ["candidati_elettori"]),
    ],
    # (nome, valore in corone, descrizione): le monete che non ci sono ancora (D161: oggetti con una quantità)
    "monete": [
        ("Solare", 1.0, "La moneta di Qadesh: vale una corona (D299)."),
        ("Aurum", 1.1, "La moneta di Valheim: vale un po' più di una corona (D299)."),
        ("Perla di corrente", None, "La moneta di Abyssos."),
        ("Tael", None, "La moneta dell'Impero Celeste: il valore cambia da regione a regione."),
    ],
    "regni": [
        {"chiave": "valeria", "nome": "Valeria", "alias": ["Regno di Valeria"],
         "descrizione": "Regno feudale d'oro e grano: un re, le corone, la capitale Lumengarde.",
         "opportunita": "Uno start semplice e frugale: il regno più comune per iniziare. Moneta: la corona.",
         "forma": "Corte Regia", "culti": {"luxor": 100}, "moneta": "Corona", "popoli": {"Umano": 85},
         "produce": ["Cibo e bevande", "Risorse grezze"], "cerca": ["Armi"], "cambi": [],
         "seggi": [("Re", "Re di Valeria", True, "Successione ereditaria", None, 1)]},
        {"chiave": "frostland", "nome": "Frostland", "alias": ["Le Frostland"],
         "descrizione": "Confederazione di clan umani, città naniche, clan di orchi e congreghe di streghe nei "
                        "ghiacci del nord. Si commercia a baratto. Nemici naturali di Valeria, alleati temporanei di "
                        "Qadesh.",
         "opportunita": "Ghiacci del nord e popoli duri: clan, forza e baratto.",
         "forma": "Confederazione", "culti": {}, "moneta": None, "baratto": True, "popoli": {"Umano": 70, "Nano": 25},
         "produce": ["Risorse grezze"], "cerca": ["Cibo e bevande"], "cambi": [],
         "seggi": [("Capo dei clan", "Capo dei clan delle Frostland", True, "Elezione", None, 1)]},
        {"chiave": "qadesh", "nome": "Qadesh", "alias": ["Impero delle Sabbie Dorate"],
         "descrizione": "Impero del sole e della sabbia: la corte dell'imperatrice, manifestazione di Solaria, a "
                        "Solaris Magna. Occupa Tilea, strappata a Valeria.",
         "opportunita": "Terre sconfinate ed esotiche: sole, sabbia e rotte carovaniere.",
         "forma": "Corte Imperiale", "culti": {"solaria": 100}, "moneta": "Solare",
         "popoli": {"Umano": 80, "Elementale minore": 15},
         "produce": ["Essenze elementali"], "cerca": ["Risorse grezze"], "cambi": [("Solare", "Corona", 1.0)],
         "seggi": [("Imperatrice", "Imperatrice di Qadesh", True, "Successione ereditaria", None, 1)]},
        {"chiave": "mysteria", "nome": "Mysteria", "alias": ["Libera Città-Stato di Mysteria"],
         "descrizione": "Città-stato dei Metadrakon, governata dalle dodici casate draconiche. Vi corre ogni moneta e "
                        "vi sta il più grande deposito bancario del continente occidentale. La casata Aureus, un tempo "
                        "dominante, è in esilio dopo il colpo di stato fallito del 1743: non ha seggio nel consiglio.",
         "opportunita": "Essere buttato nella mischia: potere, segreti e dodici casate.",
         # D312: Mysteria usa la corona di Valeria e commercia in ogni moneta
         "forma": "Consiglio", "culti": {}, "moneta": "Corona", "popoli": {},
         "produce": ["Contratti"], "cerca": ["Artefatti antichi"], "cambi": [],
         # D317, D318: i seggi sono delle casate (testo dell'autore in docs/migrazione/allegati/mysteria_casate.md),
         # vuoti; quattro casate non hanno ancora un nome
         "seggi": [(nome, "Capofamiglia di Mysteria", False, "Successione ereditaria", None, i, descr)
                   for i, (nome, descr) in enumerate(CASATE_DI_MYSTERIA, 1)]},
        {"chiave": "boudicca", "nome": "Boudicca", "alias": [],
         "descrizione": "Città-stato di una gilda mercantile, nata su una nave che si sposta lungo la costa.",
         "opportunita": "I commerci lungo la costa, su una città che naviga.",
         "forma": "Gilda mercantile", "culti": {}, "moneta": "Corona", "popoli": {},
         "produce": [], "cerca": [], "cambi": [],
         "seggi": [("Capo della gilda", "Capo della gilda di Boudicca", True, "Elezione", None, 1)]},
        {"chiave": "libertaria", "nome": "Libertaria", "alias": [],
         "descrizione": "Federazione piratesca di navi che si scompongono e si ricompongono; il re dei pirati è "
                        "eletto.",
         "opportunita": "La vita dei pirati: navi, bottini e un re eletto.",
         "forma": "Federazione piratesca", "culti": {}, "moneta": None, "popoli": {},
         "produce": [], "cerca": [], "cambi": [],
         "seggi": [("Re dei pirati", "Re dei pirati", True, "Acclamazione dei capitani", None, 1)]},
        {"chiave": "eldermoor", "nome": "Eldermoor", "alias": ["Confederazione Silvana"],
         "descrizione": "La grande foresta degli elfi, governata dal Consiglio degli Alberi Antichi e dai suoi "
                        "druidi.",
         "opportunita": "Foreste verde e oro, tradizioni antiche.",
         "forma": "Consiglio", "culti": {}, "moneta": None, "popoli": {"Elfo": 60, "Umano": 30, "Halfling": 10},
         "produce": [], "cerca": [], "cambi": [],
         "seggi": [("Gran druido", "Gran druido di Eldermoor", True, "Elezione", None, 1)]},
        {"chiave": "valheim", "nome": "Valheim", "alias": ["Libera Città-Stato di Valheim"],
         "descrizione": "Città-stato dell'alchimia nei Liberi Confini, in neutralità perenne. La governa il "
                        "consiglio dei 7: ogni torre elegge il suo arcialchimista, ogni 7 anni.",
         "opportunita": "L'alchimia e le sue torri, in una città che non prende parte.",
         "forma": "Consiglio", "culti": {"ferrum": 100}, "moneta": "Aurum", "popoli": {},
         "produce": ["Pozioni", "Tinture alchemiche"], "cerca": ["Componenti arcane"],
         "cambi": [("Aurum", "Corona", 1.1)],
         "seggi": [(f"Arcialchimista della torre {r}", "Arcialchimista di Valheim", False, "Elezione della torre",
                    7 * ANNO, i)
                   for i, r in enumerate(("I", "II", "III", "IV", "V", "VI", "VII"), 1)]},
        {"chiave": "abyssos", "nome": "Abyssos", "alias": ["Regno Profondo di Abyssos"],
         "descrizione": "Il regno in fondo al mare.",
         "opportunita": "Il regno sotto il mare.",
         "forma": "Corte Regia", "culti": {"verdania": 100}, "moneta": "Perla di corrente", "popoli": {},
         "produce": [], "cerca": [], "cambi": [],
         "seggi": [("Sovrano", "Sovrano di Abyssos", True, "Successione ereditaria", None, 1)]},
        {"chiave": "raijin", "nome": "Raijin", "alias": ["Impero di Raijin"],
         "descrizione": "L'isola oltre il mare delle nebbie, l'Arcipelago delle Tempeste: uno shogunato.",
         "opportunita": "L'isola oltre le nebbie, e il suo shogun.",
         "forma": "Shogunato", "culti": {}, "moneta": None, "popoli": {},
         "produce": [], "cerca": [], "cambi": [],
         "seggi": [("Shogun", "Shogun di Raijin", True, "Successione ereditaria", None, 1)]},
        {"chiave": "impero_celeste", "nome": "Impero Celeste", "alias": ["Tianlong Diguo"],
         "descrizione": "L'impero del continente orientale. Il Trono di Giada è vuoto; dieci seggi hanno le loro "
                        "capitali.",
         "opportunita": "Il wuxia: le arti marziali e le Tre Vie del continente orientale.",
         "forma": "Corte Imperiale", "culti": {}, "moneta": "Tael", "popoli": {},
         "produce": [], "cerca": [], "cambi": [],
         "seggi": [("Trono di Giada", "Imperatore Celeste", True, "Successione ereditaria", None, 1)]},
        {"chiave": "traysimos", "nome": "Accademia di Traysimos", "alias": ["Traysimos"],
         "descrizione": "L'accademia volante dei tre arcimaghi.",
         "opportunita": "Lo studio della magia, in un'accademia che vola.",
         "forma": "Accademia", "culti": {}, "moneta": None, "popoli": {},
         "produce": [], "cerca": [], "cambi": [],
         "seggi": [(f"Arcimago {r}", "Arcimago di Traysimos", False, "Elezione", None, i)
                   for i, r in enumerate(("I", "II", "III"), 1)]},
    ],
    # (nome, tipo, titolare: chiave del regno o None, contenitore, capitale, {misura: valore}, descrizione)
    "possedimenti": [
        ("Liberi Confini", "Regione", None, None, False, {},
         "Terre di nessuno fra i regni: nessun governo le tiene, e chi può se le prende (D304)."),
        ("Lumengarde", "Città", "valeria", None, True, {"Abitanti": 500000}, "La capitale di Valeria."),
        ("Alba Chiara", "Villaggio", "valeria", None, False, {"Abitanti": 2000}, "Un villaggio di Valeria."),
        ("Tilea", "Provincia", "qadesh", None, False, {},
         "Provincia strappata da Qadesh a Valeria, che la rivendica."),
        ("Ironhold", "Città", "frostland", None, True, {"Abitanti": 200000}, "La capitale delle Frostland."),
        ("Solaris Magna", "Città", "qadesh", None, True, {"Abitanti": 800000}, "La corte dell'imperatrice."),
        ("Mysteria", "Città", "mysteria", None, True, {"Abitanti": 147000}, "La città delle dodici famiglie."),
        ("Boudicca", "Nave", "boudicca", None, True, {}, "La nave su cui è nata la città-stato."),
        ("Ammiraglia del re dei pirati", "Nave", "libertaria", None, True, {}, "La nave di chi siede come re."),
        ("Heartwood", "Città", "eldermoor", None, True, {"Abitanti": 150000}, "Il cuore della foresta."),
        ("Valheim", "Città", "valheim", "Liberi Confini", True, {"Abitanti": 284000},
         "La città delle sette torri dell'alchimia."),
        ("Pelagios", "Città", "abyssos", None, True, {"Abitanti": 400000}, "La capitale in fondo al mare."),
        ("Fujigakure", "Città", "raijin", None, True, {"Abitanti": 300000}, "La capitale dello shogun."),
        ("L'Accademia volante", "Città", "traysimos", None, True, {}, "L'accademia dei tre arcimaghi, nel cielo."),
    ],
    # D309: ogni torre di Valheim è un possedimento del regno, dentro la città, amministrato dal seggio del suo
    # arcialchimista (chi lo elegge è il gruppo della torre: seggio_elettore), con la sua produzione al giorno
    # (nome, seggio che la amministra, {misura: valore}, descrizione)
    "torri": [(nome, f"Arcialchimista della torre {nome.split()[-1]}", {"Produzione giornaliera": 0},
               "Una delle sette torri dell'alchimia di Valheim, e la comunità che la abita. Nome, immagine e storia li "
               "darà l'autore (D309).") for nome in TORRI_DI_VALHEIM],
    # (regno, altro, tipo, nota)
    "relazioni": [
        ("frostland", "valeria", "Inimicizia", "Nemici naturali."),
        ("frostland", "qadesh", "Alleanza temporanea", ""),
        ("qadesh", "valeria", "Occupazione", "Tilea."),
    ],
}

# ---------------------------------------------------------------- le tabelle che la revisione legge e scrive

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
    sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
    sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
    sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
users = sa.Table("users", md, sa.Column("id", sa.Integer, primary_key=True))
campaigns = sa.Table("campaigns", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("ora_gioco", sa.Integer))
dio = sa.Table("dio", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String))
razza = sa.Table("razza", md, sa.Column("voce_id", sa.Integer, primary_key=True))
titolo = sa.Table("titolo", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("rarita", sa.String),
                  sa.Column("unico", sa.Boolean))
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("valore", sa.Float),
                   sa.Column("peso", sa.Float), sa.Column("impilabile", sa.Boolean))
categoria_oggetto = sa.Table("categoria_oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
oggetto_categoria = sa.Table("oggetto_categoria", md, sa.Column("oggetto_id", sa.Integer, primary_key=True),
                             sa.Column("categoria_id", sa.Integer, primary_key=True))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("regno", sa.String),
                      sa.Column("regno_di_partenza_id", sa.Integer), sa.Column("cittadinanza_id", sa.Integer))
missione_allegato = sa.Table("missione_allegato", md, sa.Column("id", sa.Integer, primary_key=True),
                             sa.Column("voce_id", sa.Integer))
missione_ricompensa = sa.Table("missione_ricompensa", md, sa.Column("id", sa.Integer, primary_key=True),
                               sa.Column("voce_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _t(nome: str, *colonne: str) -> sa.Table:
    """Una tabella nuova vista dalla revisione: solo le colonne che il seme scrive."""
    tipi = {"nome": sa.String, "descrizione": sa.Text, "opportunita": sa.Text, "chiave": sa.String, "verso": sa.String,
            "tipo": sa.String, "nota": sa.String, "creato_at": sa.String, "capitale": sa.Boolean, "pubblica": sa.Boolean,
            "vista": sa.Boolean, "valore": sa.Float, "tasso": sa.Float, "portata": sa.Float, "baratto": sa.Boolean}
    return sa.Table(nome, sa.MetaData(), *[sa.Column(c, tipi.get(c, sa.Integer), primary_key=(c == colonne[0]))
                                           for c in colonne])


regno_t = _t("regno", "voce_id", "chiave", "opportunita", "forma_governo_id", "culto_id", "moneta_id", "baratto",
             "tipo_id")
culto_t = _t("regno_culto", "id", "regno_id", "dio_id", "quota")
popolo_t = _t("regno_popolo", "id", "regno_id", "razza_id", "quota")
mercato_t = _t("regno_mercato", "id", "regno_id", "verso", "oggetto_id", "categoria_id", "nota")
cambio_t = _t("regno_cambio", "id", "regno_id", "moneta_id", "in_moneta_id", "tasso")
relazione_t = _t("regno_relazione", "id", "regno_id", "altro_id", "tipo_id", "dall_ora", "pubblica", "vista", "nota")
mod_t = _t("misura_modificatore", "id", "fonte_id", "misura_id", "tipo", "valore")
tipo_poss_t = _t("tipo_possedimento", "voce_id", "emerge_da_id", "emerge_soglia", "portata")
poss_t = _t("possedimento", "id", "nome", "descrizione", "tipo_id", "contenitore_id", "regno_id", "capitale",
            "creato_at", "amm_seggio_id")
poss_misura_t = _t("possedimento_misura", "possedimento_id", "misura_id", "valore")
seggio_t = _t("seggio", "id", "regno_id", "nome", "descrizione", "titolo_id", "legge_id", "mandato_s", "ordine")


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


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


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


# ---------------------------------------------------------------- voce.tipo (come la 0049)

def _tipi_ammessi(conn) -> str:
    for ck in sa.inspect(conn).get_check_constraints("voce"):
        if ck.get("name") == "ck_voce_tipo":
            return str(ck.get("sqltext") or "")
    return ""


def _seq(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


def _ripristina_seq(conn, tabella: str, ultimo) -> None:
    """Il contatore degli id (AUTOINCREMENT) non scende sotto `ultimo`: un id dato non si riusa (D113)."""
    if ultimo is None or conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return
    ora = _seq(conn, tabella)
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


def _tipi_voce(conn, tipi) -> None:
    """Il vincolo su `voce.tipo` diventa quello indicato: la tabella si ricostruisce, le righe restano."""
    ultimo = max(x for x in (conn.scalar(sa.select(sa.func.max(voce.c.id))), _seq(conn, "voce"), 0) if x is not None)
    with op.batch_alter_table('voce', schema=None, copy_from=_riflessa(conn, 'voce', sqlite_autoincrement=True),
                              recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_voce_tipo'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_voce_tipo'), _in('tipo', tipi))
    _ripristina_seq(conn, "voce", ultimo or None)


# ---------------------------------------------------------------- le tabelle nuove

def _fk(t: str, col: str, verso: str, colonna: str = "id", ondelete: str | None = None) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([col], [f"{verso}.{colonna}"], name=op.f(f"fk_{t}_{col}_{verso}"),
                                   ondelete=ondelete)


def _ck(t: str, nome: str, testo: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(testo, name=op.f(f"ck_{t}_{nome}"))


def _uq(t: str, *colonne: str) -> sa.UniqueConstraint:
    return sa.UniqueConstraint(*colonne, name=op.f(f"uq_{t}_{'_'.join(colonne)}"))


def _pk(t: str, *colonne: str) -> sa.PrimaryKeyConstraint:
    return sa.PrimaryKeyConstraint(*(colonne or ("id",)), name=op.f(f"pk_{t}"))


def _indici(t: str, *colonne: str) -> None:
    for c in colonne:
        op.create_index(op.f(f"ix_{t}_{c}"), t, [c], unique=False)


def _id() -> sa.Column:
    return sa.Column("id", sa.Integer(), nullable=False)


def _int(nome: str, nullable: bool = True, predefinito: str | None = None) -> sa.Column:
    return sa.Column(nome, sa.Integer(), server_default=predefinito, nullable=nullable)


def _num(nome: str, nullable: bool = True) -> sa.Column:
    return sa.Column(nome, sa.Float(), nullable=nullable)


def _str(nome: str, n: int) -> sa.Column:
    return sa.Column(nome, sa.String(length=n), server_default="", nullable=False)


def _testo(nome: str) -> sa.Column:
    return sa.Column(nome, sa.Text(), server_default="", nullable=False)


def _vero(nome: str, predefinito: str = "0") -> sa.Column:
    return sa.Column(nome, sa.Boolean(), server_default=predefinito, nullable=False)


UN_TITOLARE = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (regno_id IS NOT NULL) <= 1"

# in ordine di creazione (il contrario per toglierle)
TABELLE = ("regno", "regno_popolo", "regno_mercato", "regno_cambio", "regno_relazione", "misura_modificatore",
           "tipo_possedimento", "seggio", "seggio_elettore", "possedimento", "possedimento_misura",
           "possedimento_posizione", "vassallaggio", "innesco_regno", "regno_evento")


def _crea(t: str) -> None:
    if t == "regno":
        op.create_table(
            t, sa.Column("voce_id", sa.Integer(), nullable=False), sa.Column("chiave", sa.String(length=40), nullable=True),
            _testo("opportunita"), _int("forma_governo_id"), _int("culto_id"), _int("moneta_id"),
            _fk(t, "culto_id", "dio", "voce_id"), _fk(t, "forma_governo_id", "voce"),
            _fk(t, "moneta_id", "oggetto", "voce_id"), _fk(t, "voce_id", "voce"), _pk(t, "voce_id"), _uq(t, "chiave"))
        _indici(t, "culto_id", "forma_governo_id", "moneta_id")
    elif t == "regno_popolo":
        op.create_table(
            t, _id(), _int("regno_id", False), _int("razza_id", False), _int("quota", False),
            _ck(t, "quota", "quota >= 1 AND quota <= 100"),
            _fk(t, "razza_id", "razza", "voce_id"), _fk(t, "regno_id", "regno", "voce_id", "CASCADE"), _pk(t),
            _uq(t, "regno_id", "razza_id"), sqlite_autoincrement=True)
        _indici(t, "razza_id", "regno_id")
    elif t == "regno_mercato":
        op.create_table(
            t, _id(), _int("regno_id", False), sa.Column("verso", sa.String(length=10), nullable=False),
            _int("oggetto_id"), _int("categoria_id"), _str("nota", 300),
            _ck(t, "verso", _in("verso", ("produce", "cerca"))),
            _ck(t, "voce", "(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1"),
            _fk(t, "categoria_id", "categoria_oggetto", "voce_id"), _fk(t, "oggetto_id", "oggetto", "voce_id"),
            _fk(t, "regno_id", "regno", "voce_id", "CASCADE"), _pk(t),
            _uq(t, "regno_id", "verso", "categoria_id"), _uq(t, "regno_id", "verso", "oggetto_id"),
            sqlite_autoincrement=True)
        _indici(t, "regno_id")
    elif t == "regno_cambio":
        op.create_table(
            t, _id(), _int("regno_id", False), _int("moneta_id", False), _int("in_moneta_id", False),
            _num("tasso", False), _ck(t, "tasso", "tasso > 0"), _ck(t, "monete", "moneta_id <> in_moneta_id"),
            _fk(t, "in_moneta_id", "oggetto", "voce_id"), _fk(t, "moneta_id", "oggetto", "voce_id"),
            _fk(t, "regno_id", "regno", "voce_id", "CASCADE"), _pk(t),
            _uq(t, "regno_id", "moneta_id", "in_moneta_id"), sqlite_autoincrement=True)
        _indici(t, "regno_id")
    elif t == "regno_relazione":
        op.create_table(
            t, _id(), _int("regno_id", False), _int("altro_id", False), _int("tipo_id", False),
            _int("dall_ora", False), _int("all_ora"), _vero("pubblica", "1"), _vero("vista"), _str("nota", 500),
            _ck(t, "due_regni", "regno_id <> altro_id"), _ck(t, "fine", "all_ora IS NULL OR all_ora >= dall_ora"),
            _fk(t, "altro_id", "regno", "voce_id", "CASCADE"), _fk(t, "regno_id", "regno", "voce_id", "CASCADE"),
            _fk(t, "tipo_id", "voce"), _pk(t), sqlite_autoincrement=True)
        _indici(t, "altro_id", "regno_id", "tipo_id")
    elif t == "misura_modificatore":
        op.create_table(
            t, _id(), _int("fonte_id", False), _int("misura_id", False),
            sa.Column("tipo", sa.String(length=10), nullable=False), _num("valore", False),
            _ck(t, "tipo", _in("tipo", ("somma", "aumenta"))),
            _fk(t, "fonte_id", "voce"), _fk(t, "misura_id", "voce"), _pk(t), _uq(t, "fonte_id", "misura_id", "tipo"),
            sqlite_autoincrement=True)
        _indici(t, "fonte_id", "misura_id")
    elif t == "tipo_possedimento":
        op.create_table(
            t, sa.Column("voce_id", sa.Integer(), nullable=False), _int("emerge_da_id"), _int("emerge_soglia"),
            _num("portata"),
            _ck(t, "emerge", "(emerge_da_id IS NULL) = (emerge_soglia IS NULL)"),
            _ck(t, "emerge_soglia", "emerge_soglia IS NULL OR emerge_soglia >= 1"),
            _ck(t, "portata", "portata IS NULL OR portata >= 0"),
            _fk(t, "emerge_da_id", "tipo_possedimento", "voce_id"), _fk(t, "voce_id", "voce"), _pk(t, "voce_id"))
    elif t == "seggio":
        op.create_table(
            t, _id(), _int("regno_id", False), sa.Column("nome", sa.String(length=120), nullable=False),
            _testo("descrizione"), _int("titolo_id"), _int("legge_id"), _int("mandato_s"), _int("pg_id"),
            _int("npc_id"), _int("insediato_ora"), _int("ordine", False, "0"),
            _ck(t, "mandato_s", "mandato_s IS NULL OR mandato_s > 0"),
            _ck(t, "occupante", "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) <= 1"),
            _fk(t, "legge_id", "voce"), _fk(t, "npc_id", "npcs", ondelete="SET NULL"),
            _fk(t, "pg_id", "characters", ondelete="SET NULL"), _fk(t, "regno_id", "regno", "voce_id", "CASCADE"),
            _fk(t, "titolo_id", "titolo", "voce_id"), _pk(t), sqlite_autoincrement=True)
        _indici(t, "legge_id", "npc_id", "pg_id", "regno_id", "titolo_id")
    elif t == "seggio_elettore":
        op.create_table(
            t, _id(), _int("seggio_id", False), _int("elettore_seggio_id"), _int("gruppo_id"),
            _ck(t, "elettore", "(elettore_seggio_id IS NOT NULL) + (gruppo_id IS NOT NULL) = 1"),
            _ck(t, "non_se_stesso", "elettore_seggio_id IS NULL OR elettore_seggio_id <> seggio_id"),
            _fk(t, "elettore_seggio_id", "seggio", ondelete="CASCADE"), _fk(t, "gruppo_id", "gruppo", ondelete="CASCADE"),
            _fk(t, "seggio_id", "seggio", ondelete="CASCADE"), _pk(t),
            _uq(t, "seggio_id", "elettore_seggio_id"), _uq(t, "seggio_id", "gruppo_id"), sqlite_autoincrement=True)
        _indici(t, "elettore_seggio_id", "gruppo_id", "seggio_id")
    elif t == "possedimento":
        op.create_table(
            t, _id(), sa.Column("nome", sa.String(length=120), nullable=False), _testo("descrizione"),
            _int("tipo_id", False), _int("contenitore_id"), _int("pg_id"), _int("npc_id"), _int("regno_id"),
            _int("amm_pg_id"), _int("amm_npc_id"), _int("amm_seggio_id"), _vero("capitale"), _num("portata"),
            _str("creato_at", 40),
            _ck(t, "amministratore", "(amm_pg_id IS NOT NULL) + (amm_npc_id IS NOT NULL) + "
                                     "(amm_seggio_id IS NOT NULL) <= 1"),
            _ck(t, "contenitore", "contenitore_id IS NULL OR contenitore_id <> id"),
            _ck(t, "portata", "portata IS NULL OR portata >= 0"), _ck(t, "titolare", UN_TITOLARE),
            _fk(t, "amm_npc_id", "npcs", ondelete="SET NULL"), _fk(t, "amm_pg_id", "characters", ondelete="SET NULL"),
            _fk(t, "amm_seggio_id", "seggio", ondelete="SET NULL"),
            _fk(t, "contenitore_id", "possedimento", ondelete="SET NULL"),
            _fk(t, "npc_id", "npcs", ondelete="SET NULL"), _fk(t, "pg_id", "characters", ondelete="SET NULL"),
            _fk(t, "regno_id", "regno", "voce_id", "SET NULL"), _fk(t, "tipo_id", "tipo_possedimento", "voce_id"),
            _pk(t), sqlite_autoincrement=True)
        _indici(t, "contenitore_id", "npc_id", "pg_id", "regno_id", "tipo_id")
    elif t == "possedimento_misura":
        op.create_table(
            t, _int("possedimento_id", False), _int("misura_id", False), _num("valore", False),
            _fk(t, "misura_id", "voce"), _fk(t, "possedimento_id", "possedimento", ondelete="CASCADE"),
            _pk(t, "possedimento_id", "misura_id"))
    elif t == "possedimento_posizione":
        op.create_table(
            t, _id(), _int("possedimento_id", False), _int("piano_id", False), _num("x", False), _num("y", False),
            _int("da_ora", False), _int("a_ora"), _ck(t, "fine", "a_ora IS NULL OR a_ora >= da_ora"),
            _fk(t, "piano_id", "voce"), _fk(t, "possedimento_id", "possedimento", ondelete="CASCADE"), _pk(t),
            sqlite_autoincrement=True)
        _indici(t, "piano_id", "possedimento_id")
    elif t == "vassallaggio":
        op.create_table(
            t, _id(), _int("vassallo_pg_id"), _int("vassallo_npc_id"), _int("vassallo_regno_id"),
            _int("signore_pg_id"), _int("signore_npc_id"), _int("signore_regno_id"), _int("dall_ora", False),
            _int("all_ora"), _str("nota", 500),
            _ck(t, "fine", "all_ora IS NULL OR all_ora >= dall_ora"),
            _ck(t, "signore", "(signore_pg_id IS NOT NULL) + (signore_npc_id IS NOT NULL) + "
                              "(signore_regno_id IS NOT NULL) = 1"),
            _ck(t, "vassallo", "(vassallo_pg_id IS NOT NULL) + (vassallo_npc_id IS NOT NULL) + "
                               "(vassallo_regno_id IS NOT NULL) = 1"),
            _fk(t, "signore_npc_id", "npcs", ondelete="CASCADE"),
            _fk(t, "signore_pg_id", "characters", ondelete="CASCADE"),
            _fk(t, "signore_regno_id", "regno", "voce_id", "CASCADE"),
            _fk(t, "vassallo_npc_id", "npcs", ondelete="CASCADE"),
            _fk(t, "vassallo_pg_id", "characters", ondelete="CASCADE"),
            _fk(t, "vassallo_regno_id", "regno", "voce_id", "CASCADE"), _pk(t), sqlite_autoincrement=True)
        _indici(t, "signore_npc_id", "signore_pg_id", "signore_regno_id", "vassallo_npc_id", "vassallo_pg_id",
                "vassallo_regno_id")
    elif t == "innesco_regno":
        op.create_table(
            t, _id(), _int("regno_id"), _int("vassallaggio_id"), _str("testo", 500), _int("prossima_ora", False),
            _int("ogni_s"), _vero("attivo", "1"), _int("misura_id"), _num("percentuale"), _num("quantita"),
            _int("missione_id"),
            _ck(t, "dovuto", "(percentuale IS NULL) OR (quantita IS NULL)"),
            _ck(t, "ogni_s", "ogni_s IS NULL OR ogni_s > 0"),
            _ck(t, "proprietario", "(regno_id IS NOT NULL) + (vassallaggio_id IS NOT NULL) = 1"),
            _fk(t, "missione_id", "missione", ondelete="SET NULL"), _fk(t, "misura_id", "voce"),
            _fk(t, "regno_id", "regno", "voce_id", "CASCADE"),
            _fk(t, "vassallaggio_id", "vassallaggio", ondelete="CASCADE"), _pk(t), sqlite_autoincrement=True)
        _indici(t, "regno_id", "vassallaggio_id")
    elif t == "regno_evento":
        op.create_table(
            t, _id(), _int("ora", False), _str("creato_at", 40), sa.Column("genere", sa.String(length=20), nullable=False),
            _int("regno_id"), _int("possedimento_id"), _int("seggio_id"), _int("innesco_id"), _str("da_nome", 160),
            _str("a_nome", 160), sa.Column("dati", sa.JSON(), nullable=True), _str("nota", 500),
            _ck(t, "genere", _in("genere", ("passaggio", "insediamento", "registrazione"))),
            _fk(t, "innesco_id", "innesco_regno", ondelete="SET NULL"),
            _fk(t, "possedimento_id", "possedimento", ondelete="SET NULL"),
            _fk(t, "regno_id", "regno", "voce_id", "SET NULL"), _fk(t, "seggio_id", "seggio", ondelete="SET NULL"),
            _pk(t), sqlite_autoincrement=True)
        _indici(t, "innesco_id", "possedimento_id", "regno_id", "seggio_id")


# ---------------------------------------------------------------- il seme del mondo

def _voce(conn, tipo: str, nome: str, descrizione: str | None, ora: str) -> int:
    """La voce con quel nome (stesso tipo), se c'è già; altrimenti nuova e definita."""
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == "",
                                                 voce.c.nome_norm == norm(nome)))
    if vid is not None:
        return vid
    return conn.execute(voce.insert().values(tipo=tipo, sottotipo="", nome=nome, nome_norm=norm(nome),
                                             descrizione=descrizione, stato="definita", created_at=ora,
                                             updated_at=ora, version=1)).inserted_primary_key[0]


def _alias(conn, vid: int, testo: str) -> None:
    if conn.scalar(sa.select(voce_alias.c.id).where(voce_alias.c.voce_id == vid,
                                                   voce_alias.c.testo_norm == norm(testo))) is None:
        conn.execute(voce_alias.insert().values(voce_id=vid, testo=testo, testo_norm=norm(testo)))


def _razza(conn, nome: str, ora: str) -> int:
    vid = _voce(conn, "razza", nome, None, ora)
    if conn.scalar(sa.select(razza.c.voce_id).where(razza.c.voce_id == vid)) is None:
        conn.execute(razza.insert().values(voce_id=vid))
    return vid


def _moneta(conn, nome: str, valore, descr: str | None, ora: str) -> int:
    vid = _voce(conn, "oggetto", nome, descr, ora)
    if conn.scalar(sa.select(oggetto.c.voce_id).where(oggetto.c.voce_id == vid)) is None:
        conn.execute(oggetto.insert().values(voce_id=vid, valore=valore, peso=None, impilabile=True))
        monete = conn.scalar(sa.select(voce.c.id).join(categoria_oggetto, categoria_oggetto.c.voce_id == voce.c.id)
                             .where(voce.c.nome_norm == norm("Monete")))
        if monete is not None:
            conn.execute(oggetto_categoria.insert().values(oggetto_id=vid, categoria_id=monete))
    return vid


def _titolo(conn, nome: str, unico: bool, ora: str) -> int:
    vid = _voce(conn, "titolo", nome, None, ora)
    if conn.scalar(sa.select(titolo.c.voce_id).where(titolo.c.voce_id == vid)) is None:
        conn.execute(titolo.insert().values(voce_id=vid, unico=unico))  # rarità vuota (D464: senza nominare la colonna)
    return vid


def _categoria(conn, nome: str) -> int | None:
    return conn.scalar(sa.select(voce.c.id).join(categoria_oggetto, categoria_oggetto.c.voce_id == voce.c.id)
                       .where(voce.c.nome_norm == norm(nome)))


def semina_mondo(conn, tipo_regno: int | None = None) -> dict[str, int]:
    """**Il mondo di partenza** (D289), se non c'è ancora un regno. La usano questa revisione (sui DB con dei dati) e
    l'app su un DB nuovo (`app/regni.assicura_seed`). Un pezzo che c'è già con quel nome (una razza, una moneta, un
    titolo) si riusa; un dio che non c'è lascia il culto vuoto. `tipo_regno` (D329, revisione 0070): il tipo di
    organizzazione dei regni, sul DB che ha già la colonna `regno.tipo_id` (l'app); qui, sul DB di prima, non serve.
    Ritorna {cosa: quante}."""
    fatte = {"regni": 0, "possedimenti": 0, "seggi": 0}
    if conn.scalar(sa.select(sa.func.count()).select_from(regno_t)):
        return fatte
    ora = _ora()
    adesso = conn.scalar(sa.select(campaigns.c.ora_gioco).order_by(campaigns.c.id).limit(1)) or 0
    for nome, descr in MONDO["piani"]:
        _voce(conn, "piano", nome, descr, ora)
    misure = {nome: _voce(conn, "misura", nome, descr, ora) for nome, descr in MONDO["misure"]}
    forme = {}
    for nome, descr, mods in MONDO["forme"]:
        forme[nome] = _voce(conn, "forma_governo", nome, descr, ora)
        for misura, tipo, valore in mods:  # D467: il seed dal file del seme ha già il catalogo (si riusa)
            if conn.scalar(sa.select(mod_t.c.id).where(mod_t.c.fonte_id == forme[nome], mod_t.c.misura_id == misure[misura],
                                                       mod_t.c.tipo == tipo)) is None:
                conn.execute(mod_t.insert().values(fonte_id=forme[nome], misura_id=misure[misura], tipo=tipo,
                                                   valore=float(valore)))
    tipi = {}
    for nome, descr, portata, _da, _soglia in MONDO["tipi_possedimento"]:
        tipi[nome] = _voce(conn, "tipo_possedimento", nome, descr, ora)
        if conn.scalar(sa.select(tipo_poss_t.c.voce_id).where(tipo_poss_t.c.voce_id == tipi[nome])) is None:
            conn.execute(tipo_poss_t.insert().values(voce_id=tipi[nome], portata=portata))
    for nome, _descr, _portata, da, soglia in MONDO["tipi_possedimento"]:
        if da is not None:
            conn.execute(sa.update(tipo_poss_t).where(tipo_poss_t.c.voce_id == tipi[nome])
                         .values(emerge_da_id=tipi[da], emerge_soglia=soglia))
    relazioni = {nome: _voce(conn, "tipo_relazione", nome, descr, ora) for nome, descr in MONDO["tipi_relazione"]}
    leggi = {}
    for nome, descr, flags in MONDO["leggi"]:
        leggi[nome] = _voce(conn, "legge_successione", nome, descr, ora)
        for f in flags:
            if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == leggi[nome],
                                                                voce_flag.c.flag == f)) is None:
                conn.execute(voce_flag.insert().values(voce_id=leggi[nome], flag=f, valore=None))
    monete = {nome: _moneta(conn, nome, valore, descr, ora) for nome, valore, descr in MONDO["monete"]}
    regni = {}
    colonne_regno = _colonne(conn, "regno")
    con_culti = "regno_culto" in _tabelle(conn)  # D314 (revisione 0068); prima, il solo culto maggioritario
    for r in MONDO["regni"]:
        rid = _voce(conn, "regno", r["nome"], r["descrizione"], ora)
        regni[r["chiave"]] = rid
        for a in r["alias"]:
            _alias(conn, rid, a)
        moneta = None
        if r["moneta"]:
            moneta = monete.get(r["moneta"]) or _moneta(conn, r["moneta"], None, None, ora)
        culti = [(d, q) for k, q in sorted(r["culti"].items(), key=lambda x: -x[1])
                 if (d := conn.scalar(sa.select(dio.c.voce_id).where(dio.c.chiave == k))) is not None]
        valori = {"voce_id": rid, "chiave": r["chiave"], "opportunita": r["opportunita"],
                  "forma_governo_id": forme[r["forma"]], "moneta_id": moneta,
                  "culto_id": culti[0][0] if culti else None, "baratto": bool(r.get("baratto")), "tipo_id": tipo_regno}
        conn.execute(regno_t.insert().values(**{k: v for k, v in valori.items() if k in colonne_regno}))
        if con_culti:
            for d, q in culti:
                conn.execute(culto_t.insert().values(regno_id=rid, dio_id=d, quota=q))
        for nome_razza, quota in r["popoli"].items():
            conn.execute(popolo_t.insert().values(regno_id=rid, razza_id=_razza(conn, nome_razza, ora), quota=quota))
        for verso in ("produce", "cerca"):
            for cat in r[verso]:
                cid = _categoria(conn, cat)
                if cid is not None:
                    conn.execute(mercato_t.insert().values(regno_id=rid, verso=verso, categoria_id=cid, nota=""))
        for da, a, tasso in r["cambi"]:
            da_id = monete.get(da) or _moneta(conn, da, None, None, ora)
            a_id = monete.get(a) or _moneta(conn, a, None, None, ora)
            conn.execute(cambio_t.insert().values(regno_id=rid, moneta_id=da_id, in_moneta_id=a_id, tasso=tasso))
        for nome, nome_titolo, unico, legge, mandato, ordine, *descr in r["seggi"]:
            conn.execute(seggio_t.insert().values(regno_id=rid, nome=nome, descrizione=descr[0] if descr else "",
                                                  titolo_id=_titolo(conn, nome_titolo, unico, ora),
                                                  legge_id=leggi[legge], mandato_s=mandato, ordine=ordine))
            fatte["seggi"] += 1
        fatte["regni"] += 1
    poss = {}
    for nome, tipo, titolare, contenitore, capitale, numeri, descr in MONDO["possedimenti"]:
        pid = conn.execute(poss_t.insert().values(
            nome=nome, descrizione=descr, tipo_id=tipi[tipo], contenitore_id=poss.get(contenitore),
            regno_id=regni.get(titolare) if titolare else None, capitale=capitale,
            creato_at=ora)).inserted_primary_key[0]
        poss[nome] = pid
        for misura, valore in numeri.items():
            conn.execute(poss_misura_t.insert().values(possedimento_id=pid, misura_id=misure[misura],
                                                       valore=float(valore)))
        fatte["possedimenti"] += 1
    fatte["possedimenti"] += semina_torri(conn, regni["valheim"], poss["Valheim"], ora)
    for a, b, tipo, nota in MONDO["relazioni"]:
        conn.execute(relazione_t.insert().values(regno_id=regni[a], altro_id=regni[b], tipo_id=relazioni[tipo],
                                                 dall_ora=adesso, pubblica=True, vista=True, nota=nota))
    return fatte


def semina_torri(conn, valheim: int, citta: int | None, ora: str) -> int:
    """**Le torri di Valheim** (D309): un possedimento «Torre» per ognuna, del regno di Valheim, dentro la città,
    amministrato dal seggio del suo arcialchimista, con la sua produzione al giorno (0: i numeri li darà l'autore).
    La usano `semina_mondo` e la revisione 0068 (sui DB seminati prima). Ritorna quante ne ha seminate."""
    tipo = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "tipo_possedimento",
                                                  voce.c.nome_norm == norm("Torre")))
    if tipo is None:
        return 0
    misure = {nome: _voce(conn, "misura", nome, descr, ora) for nome, descr in MONDO["misure"]}
    fatte = 0
    for nome, seggio, numeri, descr in MONDO["torri"]:
        sid = conn.scalar(sa.select(seggio_t.c.id).where(seggio_t.c.regno_id == valheim, seggio_t.c.nome == seggio))
        pid = conn.execute(poss_t.insert().values(
            nome=nome, descrizione=descr, tipo_id=tipo, contenitore_id=citta, regno_id=valheim, capitale=False,
            creato_at=ora, amm_seggio_id=sid)).inserted_primary_key[0]
        for misura, valore in numeri.items():
            conn.execute(poss_misura_t.insert().values(possedimento_id=pid, misura_id=misure[misura],
                                                       valore=float(valore)))
        fatte += 1
    return fatte


def _regno_per_nome(conn, nome: str) -> int | None:
    """Il regno il cui nome, o un altro nome, è quello scritto sulla scheda (D59: riconosciuto, non indovinato)."""
    n = norm(nome)
    if not n:
        return None
    rid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "regno", voce.c.nome_norm == n))
    if rid is None:
        trovati = set(conn.scalars(sa.select(voce_alias.c.voce_id).join(voce, voce.c.id == voce_alias.c.voce_id)
                                   .where(voce.c.tipo == "regno", voce_alias.c.testo_norm == n)))
        rid = trovati.pop() if len(trovati) == 1 else None
    return rid


# ---------------------------------------------------------------- upgrade / downgrade

def upgrade() -> None:
    conn = op.get_bind()
    if "'piano'" not in _tipi_ammessi(conn):
        _tipi_voce(conn, TIPI_DOPO)
    presenti = _tabelle(conn)
    for t in TABELLE:
        if t not in presenti:
            _crea(t)
    if conn.scalar(sa.select(sa.func.count()).select_from(users)):  # un DB nuovo lo semina l'app (app/regni.py)
        fatte = semina_mondo(conn)
        if fatte["regni"]:
            log.info("Regni (0067): seminati %s regni, %s possedimenti, %s seggi.", fatte["regni"],
                     fatte["possedimenti"], fatte["seggi"])
    if "regno" in _colonne(conn, "characters"):
        with op.batch_alter_table("characters", schema=None, recreate="always") as b:
            b.add_column(sa.Column("regno_di_partenza_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("cittadinanza_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_characters_regno_di_partenza_id_regno"), "regno",
                                 ["regno_di_partenza_id"], ["voce_id"], ondelete="SET NULL")
            b.create_foreign_key(b.f("fk_characters_cittadinanza_id_regno"), "regno", ["cittadinanza_id"],
                                 ["voce_id"], ondelete="SET NULL")
            b.create_index(b.f("ix_characters_regno_di_partenza_id"), ["regno_di_partenza_id"], unique=False)
            b.create_index(b.f("ix_characters_cittadinanza_id"), ["cittadinanza_id"], unique=False)
        persi = []
        for cid, scritto in conn.execute(sa.select(characters.c.id, characters.c.regno)).all():
            rid = _regno_per_nome(conn, scritto)
            if rid is None:
                if norm(scritto):
                    persi.append(f"{cid}: «{scritto}»")
                continue
            conn.execute(sa.update(characters).where(characters.c.id == cid)
                         .values(regno_di_partenza_id=rid, cittadinanza_id=rid))
        if persi:
            log.warning("Regni (0067): %s schede con un regno scritto che non si riconosce restano senza regno: %s.",
                        len(persi), "; ".join(persi))
        with op.batch_alter_table("characters", schema=None, recreate="always") as b:
            b.drop_column("regno")


def downgrade() -> None:
    conn = op.get_bind()
    presenti = _tabelle(conn)
    if "regno" not in _colonne(conn, "characters"):
        with op.batch_alter_table("characters", schema=None, recreate="always") as b:
            b.add_column(sa.Column("regno", sa.String(length=100), nullable=False, server_default=""))
        nomi = dict(conn.execute(sa.select(voce.c.id, voce.c.nome).where(voce.c.tipo == "regno")).all())
        for cid, cit, par in conn.execute(sa.select(characters.c.id, characters.c.cittadinanza_id,
                                                    characters.c.regno_di_partenza_id)).all():
            conn.execute(sa.update(characters).where(characters.c.id == cid)
                         .values(regno=nomi.get(cit) or nomi.get(par) or ""))
        with op.batch_alter_table("characters", schema=None, recreate="always") as b:
            b.drop_index(b.f("ix_characters_cittadinanza_id"))
            b.drop_index(b.f("ix_characters_regno_di_partenza_id"))
            b.drop_constraint(b.f("fk_characters_cittadinanza_id_regno"), type_="foreignkey")
            b.drop_constraint(b.f("fk_characters_regno_di_partenza_id_regno"), type_="foreignkey")
            b.drop_column("cittadinanza_id")
            b.drop_column("regno_di_partenza_id")
            b.alter_column("regno", existing_type=sa.String(length=100), existing_nullable=False, server_default=None)
    conti = {t: conn.scalar(sa.select(sa.func.count()).select_from(sa.table(t))) or 0
             for t in ("regno", "possedimento", "seggio", "vassallaggio") if t in presenti}
    if any(conti.values()):
        log.warning("Regni (0067): si perdono %s regni, %s possedimenti, %s seggi e %s vassallaggi (il programma di "
                    "prima non ha i regni).", conti.get("regno", 0), conti.get("possedimento", 0),
                    conti.get("seggio", 0), conti.get("vassallaggio", 0))
    for t in reversed(TABELLE):
        if t in presenti:
            op.drop_table(t)
    ids = sa.select(voce.c.id).where(voce.c.tipo.in_(TIPI_NUOVI))
    for tabella in (missione_allegato, missione_ricompensa):
        if tabella.name in presenti:
            n = conn.execute(sa.delete(tabella).where(tabella.c.voce_id.in_(ids))).rowcount
            if n:
                log.warning("Regni (0067): %s righe di %s nominavano un regno o un suo pezzo e si tolgono.", n,
                            tabella.name)
    conn.execute(sa.delete(voce_alias).where(voce_alias.c.voce_id.in_(ids)))
    conn.execute(sa.delete(voce_flag).where(voce_flag.c.voce_id.in_(ids)))
    conn.execute(sa.delete(voce).where(voce.c.tipo.in_(TIPI_NUOVI)))
    if "'piano'" in _tipi_ammessi(conn):
        _tipi_voce(conn, TIPI_PRIMA)
