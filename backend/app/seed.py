"""Dati iniziali (da mockup/data.js). Uso: python -m app.seed [--reset]"""
import copy
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import (catalogo, catalogo_json, classi, concessioni, config, consegne, fonti_mondo, gruppi, guadagno,  # noqa: F401
               maledizioni, missioni, mondo, oggetti, pezzi, presenti, quadro, razze, regole, reputazione, risorse, rules,
               sessioni, statistiche, tempo, titoli)
# `guadagno` non è chiamato qui: importarlo lo registra nel registro dei movimenti, che gli fa tenere il costo di ciò
# che i personaggi ricevono. Il server lo carica dalle sue rotte, il seme parte da solo
from .auth import hash_password
from .db import SessionLocal
from .models import Campaign, Character, Issue, Npc, User, Voce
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
     "role": "Locandiera, informatrice",
     "note": "Fiducia: Buono\nSa: che Kelvin è un Immortale e che cerca uova di Wyrm.\nDebiti: Kelvin le deve un favore (2 notti non pagate).",
     "last": "Sessione 14 — gli ha venduto una mappa delle grotte.",
     "secret": "Paga una tassa ai contrabbandieri del porto."},
    {"name": "Capitano Orsino", "level": 95, "race": "Umano", "place": "Alba Chiara — Caserma",
     "role": "Capitano della guardia", "note": "Sa: conosce Kelvin solo di nome.",
     "last": "Sessione 11 — ha multato Dante per rissa.", "secret": "Ha perso il fratello contro un Wyrm del Fuoco."},
    {"name": "Fra' Teodoro", "level": 40, "race": "Umano", "place": "Tempio di Luxor", "role": "Chierico, guaritore",
     "note": "Fiducia: Eccellente\nSa: ha curato la maledizione di Kelvin per due volte.\n"
             "Debiti: Kelvin ha promesso una donazione di 50 Corone.",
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
    razze.alla_nascita(db, c)  # D538: ogni PG ha la razza di partenza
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


def _dotazione_gia_avuta(db: Session, pgs: list[Character]) -> None:
    """D527: i PG di esempio che non nascono da una classe di partenza sono di prima della dotazione, e per loro conta
    come già ricevuta: ciò che concede non arriva al primo riallineamento."""
    for r in sorted(fonti_mondo.concesse_alla_nascita(db), key=lambda r: r["id"]):
        for c in pgs:
            if not consegne.quante(db, c, r["id"]):
                consegne.segna(db, c, r["id"])


def semina_catalogo(db: Session, file: dict | None = None) -> None:
    """Il catalogo di un DB nuovo, tutto dal file del seme (`app/seme/catalogo.json`, D414, D467, D529): voci, regole,
    rarità, derivate, tabelle di nomi, con gli id che le voci hanno nel file. Fa `commit` (l'import è una transazione).
    Le regole prima, senza traccia: l'import le trova già."""
    file = file if file is not None else quadro.file_del_seme()
    regole.semina(db, file["regole"])
    esito = catalogo_json.importa(db, file, applica=True, con_id=True)  # creata_da vuoto: le voci sono del programma
    if not esito.get("applicato"):
        raise RuntimeError(f"Il file del seme non si importa: {esito.get('errori')}")


def catalogo_se_manca(db: Session) -> None:
    """Il catalogo di un DB senza nessuna voce (D539: le revisioni fanno solo lo schema)."""
    if db.scalar(select(Voce.id).limit(1)) is None:
        semina_catalogo(db)


def _campagna(db: Session, nome: str, nome_mondo: str | None, sessione: int, ora: int, master_name: str) -> None:
    """Una campagna nuova alla sessione `sessione`, che comincia all'ora di gioco `ora` (D389). D323, D325: la moneta
    di conto è la Corona, le valute stanno sotto «Valori»."""
    with oggetti.se_cambiano_le_monete(db):
        db.add(Campaign(name=nome, mondo=nome_mondo, session=sessione, master_name=master_name, ora_gioco=ora,
                        moneta_conto_id=oggetti.per_nome(db, "Corona").voce_id,
                        categoria_monete_id=oggetti.categoria_per_nome(db, oggetti.CATEGORIA_VALUTE).voce_id))
    sessioni.semina(db, sessione, ora)


def partenza(db: Session) -> None:
    """**La partenza di un server vero** (D726): il catalogo, il mondo e la campagna (`campagna` in
    `app/seme/mondo.json`), senza utenti, PG o PNG di esempio. Il mondo nasce insieme alla campagna, una volta sola:
    ciò che il Master toglie dopo non ricompare al riavvio. Una partenza interrotta riprende da dov'era."""
    catalogo_se_manca(db)
    if db.scalar(select(Campaign.id).limit(1)) is None:
        mondo.semina(db)
        c = quadro.file_del_mondo()["campagna"]
        _campagna(db, c["nome"], c["mondo"], c["sessione"], c["ora_gioco"], "")
    nome_del_master(db)
    db.commit()


def nome_del_master(db: Session) -> None:
    """La campagna di un server nuovo nasce prima del suo Master: ne prende il nome quando c'è. Non salva."""
    c = db.scalar(select(Campaign).order_by(Campaign.id))
    if c is not None and not c.master_name:
        c.master_name = db.scalar(select(User.display_name).where(User.role == "master", User.active)
                                  .order_by(User.id).limit(1)) or ""


def seed(db: Session) -> None:
    """I dati di partenza di un DB nuovo (D529): il catalogo dal file del seme (`semina_catalogo`), il mondo dal suo
    file (app/mondo.py), i pezzi e i progetti d'esempio dal loro (app/pezzi.py), e qui i dati di esempio: utenti, PG, PNG, gruppo, campagna, missioni."""
    semina_catalogo(db)
    mondo.semina(db)
    pezzi.semina(db, quadro.file_del_lavoro())  # D692: solo esempi, il Master e i giocatori ne fanno altri
    users = {}
    for username, display, role in USERS:
        u = User(username=username, password_hash=hash_password(username), display_name=display, role=role)
        db.add(u)
        users[username] = u
    db.flush()
    master = users["master"]
    pcs = {id(KELVIN): _character(db, KELVIN, users["giocatore1"])}
    for o in OTHERS:
        pcs[id(o)] = _character(db, o, users[o["owner"]])
    db.flush()
    _dotazione_gia_avuta(db, list(pcs.values()))
    gruppi.seed(db, list(pcs.values()))  # D125: il gruppo dei PG, come la revisione 0043 lo crea sui dati veri
    # D269: l'orologio parte dall'apertura dell'MMO nella finzione; la campagna di esempio è al giorno 100
    _campagna(db, "Campagna di Alba Chiara", MONDO_DI_PARTENZA, 15, tempo.ORA_DI_PARTENZA, master.display_name)
    png = [_png_di_esempio(db, n) for n in NPCS]
    db.flush()
    # D330, D333 (revisione 0071): la gilda e la reputazione dell'esempio diventano un'appartenenza e righe per id
    reputazione.semina_esempio(db, [(pcs[id(d)], d.get("reputation", []), d.get("gilda") or {})
                                    for d in [KELVIN, *OTHERS]])
    # D341, D343 (revisione 0073): le maledizioni dell'esempio come status addosso
    maledizioni.semina_esempio(db, [(pcs[id(d)], d.get("curses", [])) for d in [KELVIN, *OTHERS]])
    # D244: le missioni di esempio, entità come sui dati veri (le quest scritte di prima non ci sono più, D59)
    missioni.seed(db, {c.name: c for c in pcs.values()}, png[0] if png else None)
    for i in ISSUES:
        db.add(Issue(**i))
    presenti.assicura_tutti(db)  # D468: i presenti dei PG nascono all'ora della campagna
    db.commit()


def seed_if_empty(db: Session) -> bool:
    """Dati iniziali su un DB vuoto, migrazione dei dati JSON su uno esistente. Lo schema lo prepara prima
    `migrations.runner.prepara` (passo 1: niente più create_all all'avvio)."""
    senza_utenti = db.scalar(select(User).limit(1)) is None
    if config.PRODUCTION:
        # Mai gli utenti di sviluppo (password = nome utente) in produzione: il Master si crea da terminale
        partenza(db)
        if senza_utenti:
            print("STATISFY: nessun utente, e in produzione non si creano quelli di esempio. "
                  "Crea il Master con: python -m app.users create <nome> --role master", flush=True)
        return False
    if not senza_utenti:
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
