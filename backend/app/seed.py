"""Dati iniziali (da mockup/data.js). Uso: python -m app.seed [--reset]"""
import copy
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo_json, quadro
from . import abilita, backlash, derivate, rarita, tabelle_nomi, calendari, catalogo, classi, concessioni, config, dei, dotazioni, etichette, famigli, fasce_vita, fonti_mondo, gruppi, maledizioni, missioni, modificatori, oggetti, oggetto_parti, presenti, razze, regni, regole, reputazione, risorse, rules, sessioni, sfere, statistiche, status, tempo, tipi_legame, titoli
from .auth import hash_password
from .db import SessionLocal
from .models import Campaign, Character, Issue, Npc, User
from .serialize import rules_input

# D516: il nome del mondo della campagna di esempio, come la revisione 0128 lo scrive sui DB esistenti (seme provvisorio)
MONDO_DI_PARTENZA = "Aethermoor"

USERS = [("master", "Il Narratore", "master")] + [(f"giocatore{i}", f"Giocatore {i}", "player") for i in range(1, 7)]


def stat(code, name, kind, iniziale, creazione, investiti, levelup, altro, titoli, note=None):
    return {"code": code, "name": name, "kind": kind, "iniziale": iniziale, "creazione": creazione,
            "investiti": investiti, "levelup": levelup, "altro": altro, "titoli": titoli, "note": note}


KELVIN = {
    "name": "Kelvin", "classe": "Domatore", "level": 77, "exp_pct": 0, "regno": "Valeria", "pvp": "Bianco",
    "gilda": {"nome": "—", "ruolo": "Nessuna gilda"},
    "stats": [
        stat("STR", "Forza", "base", 10, 0, 84, 76, 0, 0),
        stat("DEX", "Destrezza", "base", 10, 0, 401, 76, 0, 5),
        stat("VIT", "Vitalità", "base", 10, 20, 75, 76, 0, 5),
        stat("INT", "Intelligenza", "base", 10, 0, 0, 76, 0, 0),
        stat("FIN", "Finesse", "avanzata", 0, 0, 200, 35, 354, 60, "Altro = talento Finesse IV: (somma+titoli)×1,2"),
        stat("AUT", "Autorità", "avanzata", 5, 0, 0, 7, 0, 50, "Sbloccata al livello 70"),
    ],
    "resources": {"hp": 2410, "mp": 640, "sp": 2900},
    "titles": [
        {"name": "Artigiano Talentuoso", "rarity": "Raro", "bonus": {"DEX": 5, "VIT": 5, "FIN": 10}},
        {"name": "Il Primo Passo verso l'Artigiano", "rarity": "Raro", "bonus": {"FIN": 50}},
        {"name": "Domatore delle Epoche", "rarity": "Epico", "bonus": {"AUT": 50}},
    ],
    "curses": [
        {"name": "Braccio degli antichi", "desc": "Il braccio destro è posseduto da uno spirito antico.",
         "bonus": "+20% FOR nelle prove con il braccio posseduto", "malus": "−2 livelli di skill nei lavori di precisione"},
    ],
    "reputation": [
        {"scope": "Regionale", "target": "Valeria", "value": 340, "range": 1000, "label": "Benvoluto"},
        {"scope": "PNG", "target": "Marta la Locandiera", "value": 6, "range": 10, "label": "Fiducia"},
        {"scope": "Cosmica", "target": "Luxor", "value": 0, "range": 0, "label": "Neutrale"},
    ],
    "combat": {
        "position": "Media distanza", "turn": 1, "log": [],
    },
}


def quick(name, owner, classe, level, s, str_, dex, vit, int_, **extra):
    return {
        "owner": owner, "name": name, "classe": classe, "level": level, "exp_pct": extra.get("exp_pct", 30),
        "regno": extra.get("regno", "Valeria"), "pvp": extra.get("pvp", "Bianco"),
        "gilda": extra.get("gilda", {"nome": "—", "ruolo": ""}),
        "stats": [
            stat("STR", "Forza", "base", 10, s[0], str_, level - 1, 0, 0),
            stat("DEX", "Destrezza", "base", 10, s[1], dex, level - 1, 0, 0),
            stat("VIT", "Vitalità", "base", 10, s[2], vit, level - 1, 0, 0),
            stat("INT", "Intelligenza", "base", 10, s[3], int_, level - 1, 0, 0),
        ],
    }


# Gli altri PG della campagna: dati reali da Scheda_Personaggio_STATISFY.xlsx (statistiche avanzate e titoli inclusi).
# Le incoerenze dell'Excel restano come sono e sono annotate nella nota della statistica.
OTHERS = [
    {
        "owner": "giocatore2", "name": "Eric", "classe": "Faro della Civiltà", "level": 110, "exp_pct": 0,
        "regno": "Valeria", "pvp": "Bianco",
        "gilda": {"nome": "Eclissi", "ruolo": "Capo"},
        "stats": [
            stat("STR", "Forza", "base", 10, 0, 0, 109, 0, 213),
            stat("DEX", "Destrezza", "base", 10, 5, 0, 109, 0, 220),
            stat("VIT", "Vitalità", "base", 10, 5, 0, 109, 0, 410),
            stat("INT", "Intelligenza", "base", 10, 10, 1000, 109, 30, 283),
            stat("CHA", "Carisma", "avanzata", 5, 0, 90, 109, 0, 265),
            stat("WIS", "Saggezza", "avanzata", 5, 0, 0, 129, 0, 180, "Excel: Punti Level Up 129, più dei 109 level up del livello 110"),
        ],
        "titles": [{"name": "Questo Matrimonio non s'ha da fare", "rarity": "Raro", "bonus": {"STR": 5, "VIT": 10}}, {"name": "Fratello d'Armi del Passo dell'Aquila", "rarity": "Raro", "bonus": {"STR": 8, "VIT": 10}}, {"name": "EROE DELL'ECLISSI", "rarity": "Unico", "bonus": {"VIT": 20, "INT": 25, "CHA": 30}}, {"name": "Primo Erudito", "rarity": "Leggendario", "bonus": {"STR": 50, "DEX": 50, "VIT": 50, "INT": 50, "CHA": 50, "WIS": 50}}, {"name": "Portatore di Eclissi", "rarity": "Epico", "bonus": {"VIT": 12, "INT": 8, "CHA": 10}}, {"name": "Primo Maestro della Sfera del Flusso", "rarity": "Epico", "bonus": {"DEX": 10, "VIT": 8, "INT": 15}}, {"name": "Amico delle scaglie Blu", "rarity": "Raro", "bonus": {"VIT": 5, "INT": 10}}, {"name": "Pionoere di Abyssos", "rarity": "Epico", "bonus": {"VIT": 10, "INT": 10, "CHA": 15}}, {"name": "Cacciatore di Maghi", "rarity": "Epico", "bonus": {"DEX": 5, "VIT": 10, "INT": 5}}, {"name": "Portatore di Calamità", "rarity": "Leggendario", "bonus": {"STR": 50, "DEX": 50, "VIT": 50, "INT": 50, "CHA": 50, "WIS": 50}}, {"name": "Amici dei Draghi", "rarity": "Leggendario", "bonus": {"STR": 50, "DEX": 50, "VIT": 50, "INT": 50, "CHA": 50, "WIS": 50}}, {"name": "Maestro dell'accademia Magica di Valeria", "rarity": "Raro", "bonus": {"INT": 30}}, {"name": "Pioniere di Karak'Ktur", "rarity": "Epico", "bonus": {"VIT": 30}}, {"name": "Uccisore del Corvo", "rarity": "Leggendario", "bonus": {"STR": 30, "DEX": 30, "VIT": 30, "INT": 30, "CHA": 30, "WIS": 30}}, {"name": "Cacciatori degli Abissi", "rarity": "Unico", "bonus": {"STR": 20, "DEX": 25, "VIT": 50}}, {"name": "Mano destra e Mano sinistra del dottore", "rarity": "Raro", "bonus": {"VIT": 15}}, {"name": "Signore dei Nani", "rarity": "Unico", "bonus": {"VIT": 50, "CHA": 30}}],
    },
    {
        "owner": "giocatore3", "name": "Corax", "classe": "Monaco", "level": 181, "exp_pct": 0,
        "regno": "Valeria", "pvp": "Grigio",
        "gilda": {"nome": "Pugno di Raijin", "ruolo": "Ufficiale"},
        "stats": [
            stat("STR", "Forza", "base", 10, -2, 150, 185, 0, 180, "Excel: Punti Level Up 185, al livello 181 sarebbero 180"),
            stat("DEX", "Destrezza", "base", 10, 10, 300, 185, 0, 235, "Excel: Punti Level Up 185, al livello 181 sarebbero 180"),
            stat("VIT", "Vitalità", "base", 10, -3, 100, 185, 20, 193, "Excel: Punti Level Up 185, al livello 181 sarebbero 180"),
            stat("INT", "Intelligenza", "base", 10, 15, 300, 185, 62, 156, "Excel: Punti Level Up 185, al livello 181 sarebbero 180"),
            stat("SHA", "Shadow", "avanzata", 5, 0, 300, 178, 10, 220),
            stat("KI", "KI", "avanzata", 5, 10, 430, 144, 0, 140),
            stat("CHA", "Carisma", "avanzata", 10, 0, 100, 108, 30, 150, "Titoli: +150 dai bonus CHA dei titoli (nell’Excel la cella Punti Titoli era 0 senza formula)"),
        ],
        "titles": [{"name": "La Santa del Mattatoio", "rarity": "Epico", "bonus": {"DEX": 10, "VIT": 8, "INT": 6, "SHA": 10}}, {"name": "Prima Maestra", "rarity": "Epico", "bonus": {"DEX": 25}}, {"name": "Primo Monaco", "rarity": "Epico", "bonus": {"DEX": 15, "VIT": 15, "KI": 10}}, {"name": "Il Primo Agente dei Nocturn", "rarity": "Unico", "bonus": {"VIT": -20, "INT": 15, "SHA": 30, "CHA": 20}}, {"name": "Mano DX e Mano Sx del Doc", "rarity": "Raro", "bonus": {"VIT": 15}}, {"name": "Underdog", "rarity": "Epico", "bonus": {"DEX": 50}}, {"name": "Cacciatore di Maghi", "rarity": "Epico", "bonus": {"DEX": 5, "VIT": 10, "INT": 5}}, {"name": "Portatori di Calamità", "rarity": "Leggendario", "bonus": {"STR": 50, "DEX": 50, "VIT": 50, "INT": 50, "SHA": 50, "KI": 50, "CHA": 50}}, {"name": "Amici dei Draghi", "rarity": "Leggendario", "bonus": {"STR": 50, "DEX": 50, "VIT": 50, "INT": 50, "SHA": 50, "KI": 50, "CHA": 50}}, {"name": "Come Russel", "rarity": "Leggendario", "bonus": {"STR": 30, "DEX": 30, "VIT": 30, "INT": 30, "SHA": 30, "KI": 30, "CHA": 30}}, {"name": "Confessore della Madre", "rarity": "Raro", "bonus": {"SHA": 50}}, {"name": "Sangue di Oni", "rarity": "Epico", "bonus": {"STR": 50, "VIT": 35}}],
    },
    {
        "owner": "giocatore4", "name": "Deniel", "classe": "Guerriero", "level": 110, "exp_pct": 0,
        "regno": "Valeria", "pvp": "Bianco",
        "gilda": {"nome": "—", "ruolo": ""},
        "stats": [
            stat("STR", "Forza", "base", 10, 15, 600, 110, 0, 0, "Excel: Punti Level Up 110, al livello 110 sarebbero 109"),
            stat("DEX", "Destrezza", "base", 10, 5, 100, 110, 0, 0, "Excel: Punti Level Up 110, al livello 110 sarebbero 109"),
            stat("VIT", "Vitalità", "base", 10, 0, 390, 110, 0, 0, "Excel: Punti Level Up 110, al livello 110 sarebbero 109"),
            stat("INT", "Intelligenza", "base", 10, 0, 0, 110, 0, 0, "Excel: Punti Level Up 110, al livello 110 sarebbero 109"),
        ],
        "titles": [],
    },
    {
        "owner": "giocatore5", "name": "Connor", "classe": "Guerriero", "level": 111, "exp_pct": 0,
        "regno": "Qadesh", "pvp": "Bianco",
        "gilda": {"nome": "—", "ruolo": ""},
        "stats": [
            stat("STR", "Forza", "base", 10, 10, 150, 110, 0, 13),
            stat("DEX", "Destrezza", "base", 10, 5, 163, 110, 0, 0),
            stat("VIT", "Vitalità", "base", 10, 5, 731, 110, 0, 40),
            stat("INT", "Intelligenza", "base", 10, 0, 56, 110, 0, 25),
            stat("CHA", "Carisma", "avanzata", 0, 0, 0, 69, 0, 30),
        ],
        "titles": [{"name": "Questo Matrimonio non s'ha da fare", "rarity": "Raro", "bonus": {"STR": 5, "VIT": 10}}, {"name": "Fratello d'Armi del Passo dell'Aquila", "rarity": "Raro", "bonus": {"STR": 8, "VIT": 10}}, {"name": "EROE DELL'ECLISSI", "rarity": "Unico", "bonus": {"VIT": 20, "INT": 25, "CHA": 30}}],
    },
    {
        "owner": "giocatore6", "name": "Dante", "classe": "Ladro", "level": 120, "exp_pct": 0,
        "regno": "Valeria", "pvp": "Rosso",
        "gilda": {"nome": "—", "ruolo": ""},
        "stats": [
            stat("STR", "Forza", "base", 10, 0, 0, 119, 0, 0),
            stat("DEX", "Destrezza", "base", 10, 10, 0, 119, 0, 0),
            stat("VIT", "Vitalità", "base", 10, 0, 0, 119, 0, 0),
            stat("INT", "Intelligenza", "base", 10, 10, 0, 119, 0, 0),
            stat("LCK", "Fortuna", "avanzata", 5, 0, 1190, 113, 25, 0, "Fortuna: la gimmick di Dante. Altro = +25 dal talento Re dei Giochi. Entra nell’Evasione: (DEX + LCK)/20"),
        ],
        "titles": [],
    },
]

NPCS = [
    {"name": "Marta la Locandiera", "level": 12, "race": "Umana", "place": "Alba Chiara — Il Gallo Storto",
     "role": "Locandiera, informatrice", "trust": "Buono",
     "knows": "Sa che Kelvin è un Immortale e che cerca uova di Wyrm.",
     "debts": "Kelvin le deve un favore (2 notti non pagate).",
     "last": "Sessione 14 — gli ha venduto una mappa delle grotte.",
     "secret": "Paga una tassa ai contrabbandieri del porto."},
    {"name": "Capitano Orsino", "level": 95, "race": "Umano", "place": "Alba Chiara — Caserma",
     "role": "Capitano della guardia", "trust": "Neutrale", "knows": "Conosce Kelvin solo di nome.", "debts": "—",
     "last": "Sessione 11 — ha multato Dante per rissa.", "secret": "Ha perso il fratello contro un Wyrm del Fuoco."},
    {"name": "Fra' Teodoro", "level": 40, "race": "Umano", "place": "Tempio di Luxor", "role": "Chierico, guaritore",
     "trust": "Eccellente", "knows": "Ha curato la maledizione di Kelvin per due volte.",
     "debts": "Kelvin ha promesso una donazione di 50 Corone.",
     "last": "Sessione 13 — ha studiato il Braccio degli antichi.",
     "secret": "Sospetta che lo spirito nel braccio sia un antico re."},
]

ISSUES = [
    {"title": "Moltiplicatore danno magico", "text": "Le schede usano INT/50, INT/60 e INT/80. Serve un divisore unico.",
     "sev": "bad", "resolved": True,
     "decision": "1 + INT/100. Ogni grado di nucleo magico o talento apposito abbassa il divisore di 10 (90, 80, …, minimo 10)."},
    {"title": "Stamina assente nell'Excel",
     "text": "Il regolamento definisce SP = 50 + (STR+DEX)×5, ma nessuna scheda la calcola.", "sev": "warn", "resolved": True,
     "decision": "Confermata SP = 50 + (STR+DEX)×5. Va aggiunta al modello e calcolata in automatico."},
    {"title": "Scala di rarità",
     "text": "Combat unisce Unico/Leggendario, il Crafting li separa e aggiunge Evolutivo; i titoli aggiungono Divino.",
     "sev": "warn", "resolved": True,
     "decision": "Scala unica a 8 gradi: Comune, Non Comune, Raro, Epico, Unico, Leggendario, Mitico, Divino. Base danno arma: Unico 250–500, Leggendario 500–1000, Mitico 1000–2000, Divino 2000+. Moltiplicatore creature = grado³ (fino a ×512). Evolutivo è un tipo di oggetto con rarità effettiva, non un grado."},
    {"title": "Punti Level Up incoerenti", "text": "Corax (lv 181) ha 185 punti invece di 180 su STR, DEX, VIT e INT; Deniel (lv 110) ne ha 110 invece di 109; Eric (lv 110) ha 129 punti su WIS, più dei 109 level up.", "sev": "warn",
     "resolved": True, "decision": "Si tengono come nell'Excel (deciso dal Master il 20/11/2026): i punti restano e sono annotati sulla statistica."},
    {"title": "Formule non definite", "text": "Difesa, iniziativa, probabilità di critico e di blocco non hanno formula.",
     "sev": "bad", "resolved": True,
     "decision": "Difesa = VIT/10 + Difesa equip × (1 + VIT/100); Difesa magica = INT/10 + Difesa magica equip × (1 + INT/100); Iniziativa = 10 + DEX/10; Critico = 5 + DEX/40 % (max 75%); Blocco = Blocco scudo + STR/40 % (solo con scudo, max 75%)."},
]


def _character(db: Session, data: dict, owner: User) -> Character:
    # D291, D298: il regno scritto nell'esempio («Valeria») è un regno del catalogo, per id: partenza e cittadinanza
    regno = catalogo.trova(db, "regno", data["regno"]) if data.get("regno") else None
    rid = regno.id if regno is not None else None
    c = Character(
        owner_id=owner.id, name=data["name"], name_key=data["name"].lower(),
        level=data["level"], exp_pct=data["exp_pct"], regno_di_partenza_id=rid, cittadinanza_id=rid, pvp=data["pvp"],
        combat=data.get("combat", {"position": "Mischia", "turn": 1, "log": []}),
        death=None,
    )
    db.add(c)
    # Statistiche: voci del catalogo (trovate o create per codice) e righe della scheda (passo 3)
    statistiche.salva(db, c, copy.deepcopy(data["stats"]))
    db.flush()
    _titoli_di_esempio(db, c, data.get("titles") or [])  # prima delle risorse: i loro massimi ne tengono conto
    # Solo per i dati di esempio (sviluppo e test), mai per un DB reale (D59): la classe scritta nell'esempio è una
    # classe del catalogo (nasce se non c'è) e il PG la possiede.
    classe = classi.trova_o_crea(db, data["classe"])[0]
    classi.dai(db, c, classe.voce_id, livello=1)
    if classe.scelta_creazione:  # D527: nato con una classe di partenza, ha la dotazione (gli altri sono di prima)
        for d in fonti_mondo.dotazioni_attive(db):
            concessioni.acquisita(db, c, d)
    # Risorse (passo 4): quelle che la scheda possiede, ai valori del seed oppure al massimo
    ri = rules_input(c)
    risorse.scrivi(c, data.get("resources") or rules.resource_maxes(ri), ri)
    return c


def _titoli_di_esempio(db: Session, c: Character, scritti: list[dict]) -> None:
    """Solo per i dati di esempio (sviluppo e test), mai per un DB reale (D59): i titoli elencati nell'esempio
    (`titles`) nascono nel catalogo, e il PG li possiede; sulla scheda non si scrive nulla (D107). I loro bonus sono
    **le statistiche che il titolo dà** (D113 §3): righe della sua lista, vincolate (il bonus vale finché il PG ha il
    titolo, D21, come per i titoli della Forgia). La colonna «Titoli» calcolata (D21) dà gli stessi numeri di prima.
    La revisione 0038 porta allo stesso modo nella lista le passive di soli bonus fissi di un DB di prima."""
    from . import statistiche_fonte  # import locale: D113 §3 (pacchetto C)
    for t in scritti:
        righe = [{"statistica_id": statistiche.per_codice(db, k).voce_id, "valore": float(v), "vincolata": True}
                 for k, v in (t.get("bonus") or {}).items()]
        voluti = {(r["statistica_id"], r["valore"]) for r in righe}
        nome = t["name"]
        tit = titoli.per_nome(db, nome)
        if tit is not None and {(r["statistica_id"], r["valore"])
                                for r in statistiche_fonte.di_fonte(db, tit.voce_id)} != voluti:
            nome = f"{nome} ({c.name})"  # stesso nome, bonus diversi su due schede di esempio
            tit = titoli.per_nome(db, nome)  # D467: dal file del seme c'è già
        if tit is None:
            tit = titoli.crea(db, nome, rarita=rules.rarita_chiave(t.get("rarity")), statistiche=righe)
        titoli.dai(db, c, tit.voce_id)


def _png_di_esempio(db: Session, n: dict) -> Npc:
    """Solo per i dati di esempio: la razza scritta nell'esempio («Umana») è una razza del catalogo, per id."""
    png = Npc(**{k: v for k, v in n.items() if k != "race"}, history=[])
    db.add(png)
    db.flush()
    razza = razze.per_nome(db, n.get("race"))
    if razza is not None:
        razze.assegna(db, png, razza.voce_id)
    return png


def seed(db: Session, *, dal_codice: bool = False) -> None:
    """I dati di partenza di un DB nuovo. D467: il catalogo viene dal file del seme (`app/seme/catalogo.json`, D414),
    importato con gli id che le voci hanno nel file; poi i passi di sempre, che lo trovano già (ogni `assicura_*` non
    riscrive ciò che c'è) e aggiungono ciò che non è catalogo: utenti, PG, PNG, gruppo, campagna, missioni, regni.
    `dal_codice` = il catalogo lo scrivono i passi del codice, come prima di D467: solo per `scripts/seme_json`, che
    rigenera il file, e per il test che controlla che le due vie diano lo stesso DB."""
    users = {}
    for username, display, role in USERS:
        u = User(username=username, password_hash=hash_password(username), display_name=display, role=role)
        db.add(u)
        users[username] = u
    db.flush()
    master = users["master"]
    regole.semina(db)          # i numeri delle regole che il Master può cambiare (D26, D88, D89)
    rarita.semina(db)          # D413: la scala delle rarità (revisione 0101)
    derivate.semina(db)        # D412: le derivate con la formula come dato (revisione 0101)
    tabelle_nomi.semina(db)    # D462: le tabelle di nomi del gioco (revisione 0106)
    if not dal_codice:  # D467: dopo le sezioni che i passi qui sopra leggono dallo stesso file (nessun cambio da registrare)
        # creata_da vuoto, come le voci che nascono dai passi del codice
        esito = catalogo_json.importa(db, quadro.file_del_seme(), applica=True, con_id=True)
        if not esito.get("applicato"):
            raise RuntimeError(f"Il file del seme non si importa: {esito.get('errori')}")
    statistiche.assicura_sistema(db)
    risorse.assicura_seed(db)  # contesti, HP/MP/SP e KI con le loro formule (passo 4)
    sfere.assicura_seed(db)    # le sfere della magia con compatibilità e metamagie (passo 5)
    dei.assicura_seed(db)      # gli dei (passo 5)
    status.assicura_seed(db)   # gli status del motore di combattimento (passo 6a)
    modificatori.assicura_seed(db)  # ciò che i due status della morte fanno ai numeri (passo 8, D50)
    backlash.assicura_seed(db)  # D391: le fasce, gli status situazionali e la protezione (0095); «Apoteosi» (0096)
    risorse.assicura_riposo(db)  # il contesto del riposo, per ultimo come nei DB migrati (passo 6c-3)
    abilita.assicura_seed(db)  # le categorie delle skill e la conoscenza di ogni sfera (passo 7a)
    titoli.assicura_seed(db)   # «Re dei Giochi» con la passiva e l'attiva «All In» (passo 9, D9): non lo ha nessuno
    # le categorie degli oggetti e le monete (D159, D169, D161), come la revisione 0049: prima delle classi, che
    # concedono il loro equipaggiamento iniziale come oggetti del catalogo (D170, revisione 0050)
    oggetti.assicura_seed(db)
    classi.assicura_seed(db)   # le quattro classi che si scelgono alla creazione (passo 11, D6)
    oggetto_parti.togli_difesa_dal_seme(db)  # D507: «Difesa N» non è più nei testi degli oggetti del seme
    classi.assicura_mago(db)   # D397, D398: «Dardo arcano», ciò che il Mago concede, «Nucleo magico» (revisione 0098)
    classi.assicura_grimorio(db)  # D404: i 2 slot del «Grimorio Basilare» (revisione 0099)
    razze.assicura_seed(db)    # le razze che il programma già nominava (passo 11, D6)
    regni.assicura_seed(db)    # D289: il mondo di partenza, lo stesso della revisione 0067 (dopo dei, monete e razze)
    calendari.assicura_seed(db)  # D380: Aethermoor e il mondo reale, come la revisione 0086
    pcs = {id(KELVIN): _character(db, KELVIN, users["giocatore1"])}
    for o in OTHERS:
        pcs[id(o)] = _character(db, o, users[o["owner"]])
    db.flush()
    # D407 (revisione 0100): le abilità iniziali delle classi e il bestiario della Valle, dopo i PG di esempio; chi
    # di loro ha Guerriero o Ladro le riceve come in un DB migrato
    classi.assicura_partenza(db)
    gruppi.seed(db, list(pcs.values()))  # D125: il gruppo dei PG, come la revisione 0043 lo crea sui dati veri
    # D269: l'orologio parte dall'apertura dell'MMO nella finzione; la campagna di esempio è al giorno 100
    db.add(Campaign(name="Campagna di Alba Chiara", mondo=MONDO_DI_PARTENZA, session=15, master_name=master.display_name,
                    ora_gioco=tempo.ORA_DI_PARTENZA))
    sessioni.semina(db, 15, tempo.ORA_DI_PARTENZA)  # D389: le sessioni del tavolo, come la revisione 0093
    oggetti.assicura_moneta_di_conto(db)  # D323: la Corona e la categoria «Monete», come la revisione 0069
    png = [_png_di_esempio(db, n) for n in NPCS]
    db.flush()
    # D330, D333 (revisione 0071): la gilda e la reputazione dell'esempio diventano un'appartenenza e righe per id
    reputazione.semina_esempio(db, [(pcs[id(d)], d.get("reputation", []), d.get("gilda") or {})
                                    for d in [KELVIN, *OTHERS]])
    # D341, D343 (revisione 0073): il Maleficium, «Maledizione» e le maledizioni dell'esempio come status addosso
    maledizioni.semina_esempio(db, [(pcs[id(d)], d.get("curses", [])) for d in [KELVIN, *OTHERS]])
    # D344 (revisione 0074): lo status «Legame permanente». I dati di esempio non hanno pet legati: gli esemplari
    # contano negli scontri e nel bestiario (scelta 4336); i famigli di Kelvin li ha la conversione dei dati veri
    famigli.assicura_seed(db)
    famigli.assicura_posti(db)  # D376: la misura «Posti per pet»
    famigli.assicura_legame(db)  # D377: la risorsa «Legame»
    # D244: le missioni di esempio, entità come sui dati veri (le quest scritte di prima non ci sono più, D59)
    missioni.seed(db, {c.name: c for c in pcs.values()}, png[0] if png else None)
    for i in ISSUES:
        db.add(Issue(**i))
    classi.assicura_regole_magia(db)  # D418: costo e ricarica degli incantesimi dalla regola (revisione 0102)
    # D455–D459 (revisione 0105): l'arma che colpisce, ciò che la dotazione dà, il kit comune, i drop. Per ultimo, come
    # nei DB migrati: i PG di esempio non ricevono il kit, e gli id delle voci di prima non cambiano
    classi.assicura_dotazione(db)
    # D471 (revisione 0108): lo status «Fermo nel tempo» e la regola dello scarto massimo. Per ultimo, come nei DB
    # migrati: gli id delle voci di prima non cambiano. I presenti dei PG nascono all'ora della campagna (D468)
    presenti.assicura_seed(db)
    presenti.assicura_tutti(db)
    # D476, D477 (revisione 0109): l'etichetta «Non-morto» e ciò che «Vesti di Stoffa» e «Mazza Benedetta» danno. Per
    # ultimo, come nei DB migrati
    etichette.assicura_seed(db)
    # D506 (revisione 0121): lo status «Privo di sensi» e le fasce della vita. Per ultimo, come nei DB migrati
    fasce_vita.assicura_seed(db)
    # D510 (revisione 0124): le attività «Veglia» e «Viaggio» e i mezzi di viaggio. Per ultimo, come nei DB migrati
    risorse.assicura_attivita(db)
    # D508 (revisione 0125): gli status «In custodia», «In arresto», «Fuggito». Per ultimo, come nei DB migrati
    from . import persone
    persone.assicura_seed(db)
    # D515 (revisione 0126): i preset dei PNG, gli spunti, «Metropoli», «Forgia». Per ultimo, come nei DB migrati
    from . import preset
    preset.assicura_seed(db)
    # D519 (revisione 0129): i tipi di legame della mappa. Per ultimo, come nei DB migrati
    tipi_legame.assicura_seed(db)
    # D521 (revisione 0130): Vesti di Stoffa e Simbolo Sacro, il buono della locanda, il valore per rarità. Per
    # ultimo, come nei DB migrati
    classi.assicura_risposte_10_12(db)
    # D527 (revisione 0131): «Dotazione comune» prende il kit dalle classi, «Incantatore» del Mago è vincolata
    dotazioni.assicura_seed(db)
    db.commit()



def seed_if_empty(db: Session) -> bool:
    """Dati iniziali su un DB vuoto, migrazione dei dati JSON su uno esistente. Lo schema lo prepara prima
    `migrations.runner.prepara` (passo 1: niente più create_all all'avvio)."""
    if db.scalar(select(User).limit(1)) is not None:
        return False
    if config.PRODUCTION:
        # Mai gli utenti di sviluppo (password = nome utente) in produzione: il Master si crea da terminale
        print("STATISFY: database vuoto in produzione, nessun dato di esempio creato. "
              "Crea il Master con: python -m app.users create <nome> --role master", flush=True)
        return False
    seed(db)
    return True


def reset(*, anche_il_db_vero: bool = False) -> None:
    """DB ricreato da zero con i dati di seed (sviluppo e test). Si ferma, prima di toccare qualsiasi cosa, se
    punterebbe al DB vero (`config.proteggi_db_vero`), salvo `anche_il_db_vero`."""
    from migrations.runner import prepara, svuota
    config.proteggi_db_vero("ricreare il DB con i dati di seed", anche_il_db_vero=anche_il_db_vero)
    svuota(config.DATABASE_URL, anche_il_db_vero=anche_il_db_vero)
    prepara(config.DATABASE_URL, copia=False)
    with SessionLocal() as db:
        seed_if_empty(db)


def main(argv: list[str]) -> int:
    """`python -m app.seed [--reset] [--anche-il-db-vero]`: senza STATISFY_DB_URL si ferma (codice 2)."""
    vero = config.FLAG_DB_VERO in argv
    try:
        if "--reset" in argv:
            reset(anche_il_db_vero=vero)
            print("Database ricreato con i dati di seed.")
            return 0
        config.proteggi_db_vero("seminare il DB", anche_il_db_vero=vero)
    except config.DBVeroProtetto as e:
        print(e, file=sys.stderr)
        return 2
    with SessionLocal() as db:
        print("Seed eseguito." if seed_if_empty(db) else "Database già popolato: nessuna modifica (usa --reset).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
