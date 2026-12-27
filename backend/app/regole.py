"""I numeri delle regole che il Master può cambiare (tabella `regola`; D26, D88, D89).

È **il solo modulo che legge e scrive `regola`**. Un valore di seed è un dato, non una costante nel codice (D26):
il programma lo scrive una volta, quando la riga manca, e da lì vale ciò che c'è nella tabella. L'elenco delle regole
è chiuso (`REGOLE`): aggiungerne una è scrivere qui il suo valore di partenza e i suoi limiti.

Le regole:
- `rapporto_gradi` (seed 1,6): il rapporto fra il peso di un grado e quello del grado prima. È il numero della
  **conversione unica** fra gradi di D88 e D89, `peso(g) = rapporto ^ (g − 1)` (app/progresso.py): la usano
  l'insight, il prestito e il blocco.
- `crescita_<rarità>` (D345, revisione 0074), una per rarità della scala: il moltiplicatore della crescita per livello
  delle statistiche di una specie di quella rarità (app/famigli.py). Seed 1 per Comune, +0,25 per ogni gradino.
- `dadi_del_tavolo` (seed 1, sì): se i giocatori possono dare i propri tiri (i dadi veri del tavolo) a un gesto, a
  «Usa» di un'abilità o di un oggetto, a un'azione o a una reazione dello scontro. Con 0 i tiri dei giocatori li fa
  il server; il Master li può dare sempre. È una regola **sì/no** (`si_no`): vale solo 0 o 1 (revisione 0079).
- `visione_partenza_<campo>` (D354, D371), una per campo di un portatore (`entita` = il portatore in sé, poi vita,
  risorse, statistiche, livello, difese, status, abilità): il **grado di partenza** con cui chiunque vede quel campo di
  un altro portatore, quando nessun'altra fonte dà di più (app/visione.py). È una regola **a scala** (`scala`): vale
  l'indice di un grado (0 nulla, 1 esiste, 2 minimo, 3 esatto, 4 intero). Seed: il portatore, la vita (a parole) e il
  livello (la fascia) al minimo, gli status visibili esatti, il resto nulla.
- **Il backlash (D391)**: i pesi dei fattori che il programma ricava dai dati (`backlash_peso_scarto` seed 1, per ogni
  grado di scarto della sfera peggiore; `backlash_peso_sfera_pura` seed 2; `backlash_peso_coppia_pericolosa` seed 2;
  `backlash_peso_coppia_debole` seed 1), le due letture degli stessi punti (`backlash_pct_per_punto` seed 10: la
  probabilità; `backlash_molt_livello` seed 2: quanto pesa la base nella gravità), la base della gravità
  (`backlash_base`, **a scala**: 0 il livello richiesto, 1 il grado, cioè il grado più basso fra le sfere
  dell'incantesimo) e le soglie delle fasce (`backlash_fascia_<fascia>_max`: minore 8, moderato 15, maggiore 20, grave
  25; sopra è catastrofico). Li legge `backlash` e li usa `rules.backlash_esito`.
- **L'EXP (D408, Progressione §2)**: un nemico di pari livello dà `exp_pari_livello` (seed 2) per cento del livello, ogni
  livello di differenza aggiunge o toglie `exp_per_livello` (seed 1), fra `exp_minimo` (0) e `exp_massimo` (10); un
  bersaglio inerme o inattivo vale `exp_inermi_fattore` (0,5); dal livello `exp_scalino1_livello` (10) ogni guadagno
  vale `exp_scalino1_fattore` (0,5), dal livello `exp_scalino2_livello` (50) `exp_scalino2_fattore` (0,25); un nemico
  fuggito vale `exp_fuggiti_fattore` (D506: 0, chi fugge non dà EXP; era 0,5 con D430); uno arreso
  `exp_arresi_fattore` (D553: 1, come abbattuto), l'avversario di un allenamento `exp_allenamento_fattore` (D553: 0,5,
  seme provvisorio). Li legge `exp` e li usa
  `rules.exp_gain`.
- `fusione_fonti_base` (seed 2, D446): quante fonti fonde un personaggio senza la capacità «fusione_ampia».
- La vita vista a parole (D371) non è più la regola `stato_grave_sotto`: sono le fasce del Master (D506, revisione
  0121, app/fasce_vita.py).
- `esponente_rarita` (seed 3, D506): il moltiplicatore delle creature di ogni rarità è grado ^ esponente. Cambiarlo
  riscrive `molt_creatura` di tutta la scala (app/rarita.py, `applica_esponente`): un punto solo.
- **Il bilanciamento** (D506): le regole di `BILANCIAMENTO` stanno nella scheda «Bilanciamento» delle regole del
  Master (`gruppo`), con le fasce della vita.
- **Le costanti diventate dati (D461, revisione 0106)**: `turno_secondi` (6), i valori del motore per chi non li
  scrive (`motore_precisione` 75, `motore_evasione` 10, `motore_critico` 5, `motore_blocco`, `motore_difesa`,
  `motore_difesa_magica` 0, `motore_molt_fisico`, `motore_molt_magico` 1, `motore_iniziativa` 10, `motore_arma_min` e
  `motore_arma_max` 10), `abilita_x_predefinito` (10, D11) e `abilita_usi_per_ricarica` (1, D86).
- **Le ultime costanti (D528)**: `NUMERI_RIMASTI` e le voci nuove di `NUMERI_PNG`. Nessuna revisione le scrive: finché
  la riga manca vale il seme.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math
from typing import Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import adesso
from .models import _GRADI_VISIONE, Rarita, Regola, RegolaCambio, Voce
from .png.dati import ATTEGGIAMENTI, COMPARSE_ETA, CONTA  # D528: i vocabolari dei PNG hanno una fonte sola

RAPPORTO_GRADI = "rapporto_gradi"
DADI_DEL_TAVOLO = "dadi_del_tavolo"
PREFISSO_CRESCITA = "crescita_"
PREFISSO_VISIONE = "visione_partenza_"
ESPONENTE_RARITA = "esponente_rarita"  # D506
LEGAME_PARTENZA = "legame_partenza"  # D377
INTENSITA_PARTENZA = "intensita_partenza"  # D443: l'intensità di una concessione che non la dice
FUSIONE_FONTI_BASE = "fusione_fonti_base"  # D446: quante fonti fonde chi non ha una capacità che ne conceda di più
TEMPO_SCARTO_MASSIMO = "tempo_scarto_massimo_giorni"  # D471: oltre quanti giorni davanti alla frontiera un PG si ferma
LEGAME_SOGLIA = "legame_soglia"
GRADI_VISIONE = tuple(g.capitalize() for g in _GRADI_VISIONE)  # i nomi della scala (models._GRADI_VISIONE)
# D391: il backlash. Le chiavi delle fasce sono quelle di rules.BACKLASH_FASCE (l'ultima non ha soglia)
PREFISSO_BACKLASH = "backlash_"
BACKLASH_PESI = {"scarto": 1.0, "sfera_pura": 2.0, "coppia_pericolosa": 2.0, "coppia_debole": 1.0}
BACKLASH_PCT_PER_PUNTO = "backlash_pct_per_punto"
BACKLASH_MOLT_LIVELLO = "backlash_molt_livello"
BACKLASH_BASE = "backlash_base"
BASI_BACKLASH = ("Livello richiesto", "Grado")  # i nomi della scala di `backlash_base` (rules.BACKLASH_BASI)
BACKLASH_SOGLIE = {"minore": 8.0, "moderato": 15.0, "maggiore": 20.0, "grave": 25.0}
# D398: il divisore del moltiplicatore magico (1 + INT / divisore): base − passo × gradi del nucleo magico, mai sotto
# il minimo. I tre numeri sono regole; il grado è quello della skill con il flag `nucleo_magico` (app/pg_abilita.py)
MAGIA_DIVISORE = {"magia_divisore_base": 100.0, "magia_divisore_passo": 10.0, "magia_divisore_minimo": 10.0}
# D408: i numeri dell'EXP (Progressione_Personaggio_Completo.txt, Sezione 2). Gli stessi della revisione 0100
EXP = {"exp_pari_livello": 2.0, "exp_per_livello": 1.0, "exp_minimo": 0.0, "exp_massimo": 10.0,
       "exp_inermi_fattore": 0.5, "exp_scalino1_livello": 10.0, "exp_scalino1_fattore": 0.5,
       "exp_scalino2_livello": 50.0, "exp_scalino2_fattore": 0.25, "exp_fuggiti_fattore": 0.0,
       # D553: la resa (1: come abbattuto, D506) e l'allenamento (0,5: seme provvisorio, D26) hanno la loro parte
       "exp_arresi_fattore": 1.0, "exp_allenamento_fattore": 0.5}
_NOMI_EXP = {
    "exp_pari_livello": ("EXP: nemico di pari livello", "Quanta EXP (in % del livello) dà un nemico del proprio livello."),
    "exp_per_livello": ("EXP: per livello di differenza",
                        "Quanti punti percentuali aggiunge ogni livello in più del nemico, e toglie ogni livello in meno."),
    "exp_minimo": ("EXP: minimo per nemico", "L'EXP di un nemico non scende sotto questo numero (in %)."),
    "exp_massimo": ("EXP: massimo per nemico", "L'EXP di un nemico non sale sopra questo numero (in %)."),
    "exp_inermi_fattore": ("EXP: bersagli inermi o inattivi", "Un nemico inerme o inattivo vale questa parte dell'EXP."),
    "exp_scalino1_livello": ("EXP: primo scalino, dal livello", "Da questo livello del PG ogni guadagno è ridotto."),
    "exp_scalino1_fattore": ("EXP: primo scalino, fattore", "Quanto vale ogni guadagno dal primo scalino."),
    "exp_scalino2_livello": ("EXP: secondo scalino, dal livello", "Da questo livello del PG ogni guadagno è ridotto di più."),
    "exp_scalino2_fattore": ("EXP: secondo scalino, fattore", "Quanto vale ogni guadagno dal secondo scalino."),
    # D430 (l'autore, 05/12): chi fugge dà una parte dell'EXP; D506 (8/12): chi fugge non dà EXP, il seme è 0
    "exp_fuggiti_fattore": ("EXP: nemici fuggiti", "Un nemico che fugge dallo scontro vale questa parte dell'EXP "
                                                   "(D506: 0, chi fugge non dà EXP; catturato o arreso vale come "
                                                   "abbattuto)."),
    "exp_arresi_fattore": ("EXP: nemici arresi", "Un nemico che si arrende vale questa parte dell'EXP (D553; 1 = come "
                                                 "abbattuto, D506)."),
    "exp_allenamento_fattore": ("EXP: allenamento", "Un avversario di un allenamento, che chiude lo scontro in piedi, "
                                                    "vale questa parte dell'EXP (D553)."),
}
# D515 (studio dei preset dei PNG, risposta 5): i numeri del generatore dei PNG che erano in backend/png/regole.yaml
# (FONTE o PROPOSTA), con il valore di oggi. {chiave: (seed, min, max, nome, descrizione, sì/no)}. Le affinità sotto
# zero si scrivono come distanza da zero (una regola non è mai negativa): «parte da −1» è 1. Le legge app/preset.py
# (`regole_png`), che le rimette nella forma che il motore dei PNG conosce.
NUMERI_PNG: dict[str, tuple] = {
    "png_modello_personaggio": (0.0, 0.0, 1.0, "PNG: numeri dal modello «personaggio»",
                                "Sì: Vita e danno di un PNG vengono dalle statistiche, come un personaggio di pari "
                                "livello. No: da creatura Comune del suo livello (Combat, «Rarità dell'incontro»)", True),
    "png_nessuno_combatte": (0.0, 0.0, 1.0, "PNG: combatte anche senza addestramento",
                             "No: chi non ha addestramento scappa, grida, si arrende (Sistema_PNG §3)", True),
    "png_danno_improvvisato": (0.5, 0.0, 100.0, "PNG: danno con addestramento improvvisato",
                               "Quanto si moltiplica il danno di un PNG che combatte con ciò che ha (un forcone)", False),
    "png_danno_addestrato": (1.0, 0.0, 100.0, "PNG: danno con addestramento",
                             "Quanto si moltiplica il danno di un PNG addestrato", False),
    "png_danno_veterano": (1.0, 0.0, 100.0, "PNG: danno del veterano",
                           "Quanto si moltiplica il danno di un PNG veterano", False),
    "png_veterano_abilita_min": (1.0, 0.0, 100.0, "PNG: abilità del veterano, almeno",
                                 "Quante abilità di combattimento ha almeno un veterano (dal gruppo «Abilità» del "
                                 "preset «Veterano»)", False),
    "png_veterano_abilita_max": (2.0, 0.0, 100.0, "PNG: abilità del veterano, al più",
                                 "Quante abilità di combattimento ha al più un veterano", False),
    "png_profilo_bassa": (0.6, 0.0, 100.0, "PNG: statistica bassa",
                          "Quanto si moltiplica una statistica «bassa» del profilo rispetto al valore automatico di "
                          "un personaggio di pari livello", False),
    "png_profilo_media": (1.0, 0.0, 100.0, "PNG: statistica media",
                          "Quanto si moltiplica una statistica «media» del profilo", False),
    "png_profilo_alta": (1.5, 0.0, 100.0, "PNG: statistica alta",
                         "Quanto si moltiplica una statistica «alta» del profilo", False),
    "png_longevita_umana": (1.0, 0.01, 1000.0, "PNG: longevità umana",
                            "Anni veri = anni apparenti × questo numero, per una razza di longevità umana", False),
    "png_longevita_lunga": (2.0, 0.01, 1000.0, "PNG: longevità lunga",
                            "Anni veri = anni apparenti × questo numero, per una razza longeva", False),
    "png_longevita_lunghissima": (5.0, 0.01, 1000.0, "PNG: longevità lunghissima",
                                  "Anni veri = anni apparenti × questo numero, per una razza longevissima", False),
    "png_anni_massimi": (90.0, 1.0, 10000.0, "PNG: anni apparenti al più",
                         "Il tetto degli anni apparenti di un anziano, per pescarne l'età", False),
    "png_gente_comune_max": (99.0, 1.0, 10000.0, "PNG: livello massimo della gente comune",
                             "Oltre questo livello un PNG non è gente comune (Sistema_PNG §2: 1–99)", False),
    "png_terzo_alto_vuole_motivo": (1.0, 0.0, 1.0, "PNG: il terzo alto della fascia vuole un motivo",
                                    "Sì: un livello nel terzo alto della fascia del ruolo chiede un motivo scritto",
                                    True),
    **{f"png_primo_contatto_{k}": (v, 0.0, 100.0, f"PNG: primo contatto {k.replace('_', ' ')}",
                                   f"Su cento PNG al primo contatto, quanti sono {k.replace('_', ' ')} (Taratura §3)",
                                   False)
       for k, v in zip(ATTEGGIAMENTI, (10.0, 30.0, 35.0, 20.0, 5.0), strict=True)},
    "png_tetto_atteggiamento": (50.0, 0.0, 100.0, "PNG: tetto di un atteggiamento",
                                "Nessun ruolo porta la frequenza di un atteggiamento oltre questa percentuale", False),
    "png_scena_ben_disposti_max": (1.0, 0.0, 100.0, "PNG: ben disposti in una scena affollata",
                                   "Quanti PNG ben disposti al più in una scena affollata (Taratura §3)", False),
    "png_scena_da_quanti_png": (3.0, 1.0, 100.0, "PNG: da quanti PNG una scena è affollata",
                                "Da quanti PNG in scena vale il tetto dei ben disposti (Taratura §3)", False),
    "png_affinita_scala": (10.0, 1.0, 1000.0, "PNG: scala dell'affinità",
                           "L'affinità di un PNG va da meno questo numero a più questo numero (Status Sociale §3)",
                           False),
    "png_affinita_iniziale_normale": (1.0, 0.0, 1000.0, "PNG: affinità iniziale, sotto zero",
                                      "Un PNG parte da meno questo numero di affinità verso un forestiero (Taratura "
                                      "§4)", False),
    "png_affinita_iniziale_malvisti": (2.0, 0.0, 1000.0, "PNG: affinità iniziale dove i forestieri sono malvisti",
                                       "Dove i forestieri sono malvisti un PNG parte da meno questo numero (Taratura "
                                       "§4)", False),
    "png_affinita_max_interazione": (1.0, 0.0, 1000.0, "PNG: affinità al più per interazione",
                                     "Quanta affinità guadagna al più un'interazione (Taratura §4)", False),
    "png_affinita_max_giorno": (1.0, 0.0, 1000.0, "PNG: affinità al più per giorno",
                                "Quanta affinità guadagna al più un PNG in un giorno di gioco (Taratura §4)", False),
    "png_affinita_eccezione_min": (2.0, 0.0, 1000.0, "PNG: eccezione dell'affinità, almeno",
                                   "Una vita salvata o un debito enorme estinto vale almeno tanto, una volta sola "
                                   "(Taratura §4)", False),
    "png_affinita_eccezione_max": (3.0, 0.0, 1000.0, "PNG: eccezione dell'affinità, al più",
                                   "Una vita salvata o un debito enorme estinto vale al più tanto (Taratura §4)",
                                   False),
    "png_affinita_perdita": (2.0, 0.0, 1000.0, "PNG: quanto vale una perdita d'affinità",
                             "Una perdita d'affinità si moltiplica per questo numero, ed è immediata (Taratura §4)",
                             False),
    "png_affinita_prima_impressione": (3.0, 0.0, 1000.0, "PNG: quanto vale la prima impressione",
                                       "La prima impressione si moltiplica per questo numero (Taratura §4)", False),
    **{f"png_conta_{k.replace(' ', '_')}": (v, 0.0, 1000.0, f"PNG: quanto conta {k}",
                                            f"Il peso di un PNG «{k}» nel suo gruppo (Status Sociale §3, "
                                            "«Propagazione»)", False)
       for k, v in zip(CONTA, (3.0, 2.0, 1.0, 0.5, 0.25), strict=True)},
    # D528: i numeri che il generatore aveva ancora nel codice
    "png_cognome": (75.0, 0.0, 100.0, "PNG: con un cognome",
                    "Su cento nomi pescati da uno stile che ha dei cognomi, quanti lo portano (D528)", False),
    "png_adulto_anni_min": (18.0, 0.0, 10000.0, "PNG: anni di chi non li dice, da",
                            "Gli anni apparenti più bassi di un PNG la cui età non scrive una fascia (D528)", False),
    "png_adulto_anni_max": (59.0, 0.0, 10000.0, "PNG: anni di chi non li dice, a",
                            "Gli anni apparenti più alti di un PNG la cui età non scrive una fascia (D528)", False),
    "png_razza_rara": (10.0, 0.0, 100.0, "PNG: razza rara sotto",
                       "Una razza che in un regno è meno di questa percentuale è rara: la scheda chiede perché è lì "
                       "(D528)", False),
    **{f"png_comparsa_{k}": (v, 0.0, 100.0, f"PNG: comparse, {n}",
                             f"Su cento comparse di una scena, quanti sono {n} (D528)", False)
       for k, n, v in zip(COMPARSE_ETA, ("adulti", "anziani", "ragazzi", "bambini"), (70.0, 15.0, 10.0, 5.0),
                          strict=True)},
    "png_affinita_costo_oltre": (4.0, 0.0, 1000.0, "PNG: affinità che costa, oltre",
                                 "Salire oltre questa affinità vuole settimane di gioco e un costo reale per il "
                                 "forestiero: il programma avvisa (Taratura §4, D528)", False),
}
# D410 (TRIZ C2, revisione 0101): i numeri del gioco che erano ancora scritti nel codice. {chiave: (seed, min, max,
# nome, descrizione)}; il seed è il valore di prima, così niente cambia finché il Master non li tocca.
NUMERI_DEL_GIOCO: dict[str, tuple] = {
    # la magia (Magia_Creazione_Incantesimi.txt; app/rules.py spell_cost, cast_turns, spell_cd, spell_levels)
    "magia_costo_coefficiente": (10.0, 0.0, 10000.0, "Magia: Mana per livello",
                                 "Il costo in Mana di un incantesimo è questo numero × L × (L+1), con L il livello di lancio"),
    "magia_combinazione_costo": (1.5, 0.0, 100.0, "Magia: costo di una combinazione",
                                 "Quanto si moltiplica il costo di un incantesimo combinato"),
    "magia_lancio_divisore": (3.0, 1.0, 100.0, "Magia: livelli per turno di lancio",
                              "Il tempo di lancio è ⌈L / questo numero⌉ turni, almeno 1"),
    "magia_combinazione_tempo": (1.5, 0.0, 100.0, "Magia: tempo di una combinazione",
                                 "Quanto si moltiplica il tempo di lancio di un incantesimo combinato"),
    "magia_ricarica_divisore": (2.0, 1.0, 100.0, "Magia: livelli per turno di ricarica",
                                "La ricarica proposta è ⌈L / questo numero⌉ turni"),
    "magia_ricarica_minima": (1.0, 0.0, 1000.0, "Magia: ricarica minima", "La ricarica proposta non scende sotto"),
    "magia_livello_massimo": (10.0, 1.0, 100.0, "Magia: livello di lancio massimo",
                              "Il livello di lancio più alto che un incantesimo può chiedere"),
    "magia_metamagia_sfera": (2.0, 0.0, 100.0, "Magia: livelli di una metamagia di sfera",
                              "Quanti livelli di lancio aggiunge una metamagia di sfera"),
    "magia_zona_sintonia": (2.0, 0.0, 100.0, "Magia: sintonia della zona",
                            "Quanti livelli di efficacia dà (o toglie) una zona alla sua sfera favorita (o sfavorita), "
                            "ed è anche il limite della somma"),
    "miracolo_costo_coefficiente": (12.5, 0.0, 10000.0, "Miracoli: Mana per livello",
                                    "Il costo in Mana di un miracolo è questo numero × L × (L+1)"),
    "miracolo_potenza_grado": (1.0, 0.0, 100.0, "Miracoli: peso del grado sulla potenza",
                               "Quanto il grado moltiplica la potenza di un miracolo che non lo dice (D67): "
                               "1 + questo numero × (grado − 1)"),
    # la morte (Combat; app/rules.py death_penalty)
    "morte_livello_protetto": (2.0, 0.0, 10000.0, "Morte: livello protetto",
                               "Fino a questo livello morire non fa perdere livelli"),
    "morte_livelli_persi": (1.5, 0.0, 10000.0, "Morte: livelli persi", "Quanti livelli si perdono morendo"),
    "morte_livelli_persi_tracotanza": (3.0, 0.0, 10000.0, "Morte: livelli persi con la tracotanza",
                                       "Quanti livelli si perdono morendo per tracotanza"),
    # la creazione e il level up (Creazione personaggio; Progressione)
    "creazione_valore_base": (10.0, 0.0, 10000.0, "Creazione: valore delle statistiche base",
                              "Da quanto parte ogni statistica base di un personaggio nuovo"),
    "creazione_punti_bonus": (20.0, 0.0, 10000.0, "Creazione: punti bonus",
                              "Quanti punti si distribuiscono alla creazione"),
    "creazione_minimo": (1.0, 0.0, 10000.0, "Creazione: minimo di una statistica",
                         "Una statistica base non scende sotto questo numero alla creazione"),
    "livello_aumento_automatico": (1.0, 0.0, 10000.0, "Level up: aumento automatico",
                                   "Quanto sale ogni statistica a ogni livello guadagnato"),
    "livello_punti_liberi": (10.0, 0.0, 10000.0, "Level up: punti liberi",
                             "Quanti punti liberi dà ogni livello guadagnato"),
    # le creature e chi non ha statistiche (Combat, «Creature» e «Taglia»; D233)
    "creatura_danno_base": (10.0, 0.0, 1e6, "Creature: danno di base", "Danno = (questo + L × passo) × rarità"),
    "creatura_danno_per_livello": (6.0, 0.0, 1e6, "Creature: danno per livello",
                                   "Quanto danno aggiunge ogni livello della creatura"),
    "creatura_vita_base": (40.0, 0.0, 1e6, "Creature: vita di base", "Vita = (questo + L × passo) × rarità × taglia"),
    "creatura_vita_per_livello": (20.0, 0.0, 1e6, "Creature: vita per livello",
                                  "Quanta vita aggiunge ogni livello della creatura"),
    "taglia_fragile": (0.5, 0.0, 100.0, "Taglia: Fragile", "Quanto la taglia Fragile moltiplica la vita"),
    "taglia_normale": (1.0, 0.0, 100.0, "Taglia: Normale", "Quanto la taglia Normale moltiplica la vita"),
    "taglia_robusta": (1.5, 0.0, 100.0, "Taglia: Robusta", "Quanto la taglia Robusta moltiplica la vita"),
    "scala_precisione": (75.0, 0.0, 10000.0, "Senza statistiche: precisione",
                         "La precisione di chi combatte senza statistiche (la scala del livello, D233)"),
    "scala_evasione_base": (5.0, 0.0, 10000.0, "Senza statistiche: evasione di base",
                            "Evasione = questo + livello / divisore, fino al massimo"),
    "scala_evasione_divisore": (10.0, 1.0, 10000.0, "Senza statistiche: livelli per punto di evasione",
                                "Ogni quanti livelli sale di 1 l'evasione"),
    "scala_evasione_massima": (40.0, 0.0, 10000.0, "Senza statistiche: evasione massima",
                               "L'evasione della scala non sale sopra"),
    "scala_critico": (5.0, 0.0, 100.0, "Senza statistiche: critico", "La probabilità di critico"),
    "scala_iniziativa_base": (10.0, 0.0, 10000.0, "Senza statistiche: iniziativa di base",
                              "Iniziativa = questo + livello / divisore"),
    "scala_iniziativa_divisore": (10.0, 1.0, 10000.0, "Senza statistiche: livelli per punto di iniziativa",
                                  "Ogni quanti livelli sale di 1 l'iniziativa"),
    "scala_arma_min": (0.8, 0.0, 100.0, "Senza statistiche: arma, minimo", "Il danno minimo dell'arma × il danno della scala"),
    "scala_arma_max": (1.2, 0.0, 100.0, "Senza statistiche: arma, massimo", "Il danno massimo dell'arma × il danno della scala"),
    # le stime della Forgia (proposte; la difficoltà la decide il Master)
    "difficolta_banale_max": (0.1, 0.0, 1e6, "Difficoltà: soglia di Banale", "La stima sotto questo rapporto è Banale"),
    "difficolta_facile_max": (0.3, 0.0, 1e6, "Difficoltà: soglia di Facile", "La stima sotto questo rapporto è Facile"),
    "difficolta_equilibrato_max": (0.7, 0.0, 1e6, "Difficoltà: soglia di Equilibrato",
                                   "La stima sotto questo rapporto è Equilibrato"),
    "difficolta_difficile_max": (1.5, 0.0, 1e6, "Difficoltà: soglia di Difficile",
                                 "La stima sotto questo rapporto è Difficile"),
    "difficolta_mortale_max": (4.0, 0.0, 1e6, "Difficoltà: soglia di Mortale",
                               "La stima sotto questo rapporto è Mortale; sopra è Impossibile"),
    "bottino_tiri_max": (6.0, 0.0, 1000.0, "Bottino: tiri al massimo", "Quanti tiri d100 al più fa un profilo di drop"),
    # il motore di combattimento (app/engine.py)
    "critico_moltiplicatore": (2.0, 0.0, 100.0, "Scontro: moltiplicatore del critico", "Quanto moltiplica il danno un critico"),
    "colpire_minimo": (5.0, 0.0, 100.0, "Scontro: probabilità minima di colpire",
                       "Precisione − evasione non scende sotto questo numero"),
    "colpire_massimo": (95.0, 0.0, 100.0, "Scontro: probabilità massima di colpire",
                        "Precisione − evasione non sale sopra questo numero"),
    "incantesimo_danno_min": (15.0, 0.0, 1e6, "Scontro: danno minimo di un incantesimo per livello",
                              "Un effetto con la base «incantesimo» fa da questo × efficacia…"),
    "incantesimo_danno_max": (30.0, 0.0, 1e6, "Scontro: danno massimo di un incantesimo per livello",
                              "…a questo × efficacia"),
}
# D461 (revisione 0106): le costanti che D410 aveva lasciato nel codice (scelta 5304) diventano regole: la durata del
# turno, i valori del motore per chi non li scrive (le statistiche di combattimento e l'arma), il grado X di una voce
# che non lo dice (D11) e gli usi per ricarica (D86). {chiave: (seed, min, max, nome, descrizione)}; il seed è il
# valore di prima, così niente cambia finché il Master non li tocca.
COSTANTI_COME_DATI: dict[str, tuple] = {
    "turno_secondi": (6.0, 1.0, 86400.0, "Tempo: durata di un turno di scontro",
                      "Quanti secondi di tempo di gioco dura un turno di scontro (D15): le durate e le ricariche in "
                      "turni, la rigenerazione di un turno, l'orologio che avanza con i round"),
    "motore_precisione": (75.0, 0.0, 10000.0, "Scontro: precisione di chi non la scrive",
                          "La precisione di un combattente che non ha una statistica che la dica"),
    "motore_evasione": (10.0, 0.0, 10000.0, "Scontro: evasione di chi non la scrive",
                        "L'evasione di un combattente che non ha una statistica che la dica"),
    "motore_critico": (5.0, 0.0, 100.0, "Scontro: critico di chi non lo scrive",
                       "La probabilità di critico di un combattente che non ha una statistica che la dica"),
    "motore_blocco": (0.0, 0.0, 100.0, "Scontro: blocco di chi non lo scrive",
                      "La probabilità di blocco di un combattente che non ha una statistica che la dica"),
    "motore_difesa": (0.0, 0.0, 1e6, "Scontro: difesa di chi non la scrive",
                      "La difesa di un combattente che non ha una statistica che la dica"),
    "motore_difesa_magica": (0.0, 0.0, 1e6, "Scontro: difesa magica di chi non la scrive",
                             "La difesa magica di un combattente che non ha una statistica che la dica"),
    "motore_molt_fisico": (1.0, 0.0, 10000.0, "Scontro: moltiplicatore fisico di chi non lo scrive",
                           "Il moltiplicatore del danno fisico di un combattente che non ha una statistica che lo dica"),
    "motore_molt_magico": (1.0, 0.0, 10000.0, "Scontro: moltiplicatore magico di chi non lo scrive",
                           "Il moltiplicatore del danno magico di un combattente che non ha una statistica che lo dica"),
    "motore_iniziativa": (10.0, 0.0, 10000.0, "Scontro: iniziativa di chi non la scrive",
                          "L'iniziativa di un combattente che non ha una statistica che la dica"),
    "motore_arma_min": (10.0, 0.0, 1e6, "Scontro: arma di chi non ne ha, minimo",
                        "Il danno minimo dell'attacco base di un combattente senza un'arma scritta"),
    "motore_arma_max": (10.0, 0.0, 1e6, "Scontro: arma di chi non ne ha, massimo",
                        "Il danno massimo dell'attacco base di un combattente senza un'arma scritta"),
    "abilita_x_predefinito": (10.0, 1.0, 1000.0, "Abilità: grado X di partenza",
                              "Il grado X (la fine del ciclo) di una voce che non ne indica uno (D11)"),
    "abilita_usi_per_ricarica": (1.0, 1.0, 1000.0, "Abilità: usi per ricarica",
                                 "Quante volte si usa un'abilità prima che vada in ricarica, finché un modificatore "
                                 "non lo cambia (D86)"),
}
# D528: gli ultimi numeri di regola che stavano nel codice. {chiave: (seed, min, max, nome, descrizione)}; il seed è il
# valore di prima (D26). Nessuna revisione li scrive: finché la riga manca vale il seme.
NUMERI_RIMASTI: dict[str, tuple] = {
    # come nasce un'abilità data dalla Forgia o da una richiesta accettata
    "skill_progresso_iniziale": (0.0, 0.0, 100.0, "Abilità: progresso iniziale di una skill",
                                 "Con che percentuale del Grado I nasce una skill assegnata dalla Forgia"),
    "incantesimo_progresso_iniziale": (1.0, 0.0, 100.0, "Abilità: progresso iniziale di un incantesimo",
                                       "Con che percentuale del Grado I nasce un incantesimo assegnato dalla Forgia o "
                                       "da una richiesta accettata"),
    "miracolo_progresso_iniziale": (1.0, 0.0, 100.0, "Abilità: progresso iniziale di un miracolo",
                                    "Con che percentuale del Grado I nasce un miracolo assegnato dalla Forgia o da una "
                                    "richiesta accettata"),
    "insight_punti": (100.0, 1.0, 1000.0, "Insight: quanto vale",
                      "Quanti punti percentuali, maturati al grado ricevuto, vale un insight (D88: 100 = un grado "
                      "intero)"),
    "skill_arma_precisione": (2.0, 0.0, 1000.0, "Skill d'arma: precisione per grado",
                              "Quanti punti percentuali di precisione la Forgia propone per ogni grado di una skill "
                              "d'arma"),
    "skill_arma_danno": (1.0, 0.0, 1000.0, "Skill d'arma: danno per grado",
                         "Quanti punti percentuali di danno la Forgia propone per ogni grado di una skill d'arma"),
    # lo scontro (app/engine.py)
    "scontro_azioni_principali": (1.0, 0.0, 100.0, "Scontro: azioni principali per turno",
                                  "Quante azioni principali ha un combattente a ogni suo turno, prima degli effetti "
                                  "che ne danno di più"),
    "scontro_azioni_bonus": (1.0, 0.0, 100.0, "Scontro: azioni bonus per turno",
                             "Quante azioni bonus ha un combattente a ogni suo turno"),
    "scontro_reazioni": (1.0, 0.0, 100.0, "Scontro: reazioni per turno",
                         "Quante reazioni ha un combattente fra un suo turno e il successivo, prima degli effetti che "
                         "ne danno di più"),
    "scontro_attacchi_destrezza": (500.0, 1.0, 1e6, "Scontro: Destrezza per un attacco in più",
                                   "Quanti punti di Destrezza valgono un attacco per turno in più: più è alto, meno la "
                                   "Destrezza dà attacchi"),
    "iniziativa_dado": (20.0, 1.0, 1000.0, "Scontro: dado dell'iniziativa",
                        "Le facce del dado che si somma all'Iniziativa per l'ordine dei turni"),
    "cura_eccesso_turni": (3.0, 1.0, 1000.0, "Scontro: durata dello scudo di una cura in eccesso",
                           "Per quanti turni resta lo scudo nato da una cura oltre la vita massima"),
    "danno_cura_quota": (100.0, 0.0, 10000.0, "Scontro: cura di «danno e cura»",
                         "Quanta parte del danno inflitto (in %) cura chi agisce, se l'abilità non lo dice"),
    "resurrezione_vita": (10.0, 0.0, 100.0, "Scontro: vita di chi risorge",
                          "Con quanta vita (in % della massima, almeno 1) torna chi è resuscitato, se l'abilità non "
                          "lo dice"),
    "legame_danno_diviso": (50.0, 0.0, 100.0, "Scontro: danno diviso da un legame",
                            "Quanta parte del danno (in %) passa a chi ha creato il legame, se l'abilità non lo dice"),
    "doma_vita_massima": (25.0, 0.0, 100.0, "Scontro: domare sotto la vita",
                          "Sotto quale vita (in %) una creatura si può domare, se l'abilità non lo dice"),
    "doma_probabilita": (50.0, 0.0, 100.0, "Scontro: probabilità di domare",
                         "La probabilità di domare, se l'abilità non la dice"),
    "rivela_turni": (1.0, 1.0, 1000.0, "Scontro: durata di «rivelato»",
                     "Per quanti turni resta rivelato un bersaglio, se l'abilità non lo dice"),
    "soglia_stack_turni": (1.0, 1.0, 1000.0, "Scontro: durata dello status della soglia",
                           "Per quanti turni resta lo status in cui un altro si trasforma alla sua soglia di stack"),
    # la magia e la morte
    "magia_via_traversa": (1.0, 0.0, 100.0, "Magia: livelli di un uso traverso",
                           "Quanti livelli di lancio aggiunge ogni sfera usata fuori dal suo campo naturale"),
    "morte_rinascita_checkpoint": (50.0, 1.0, 100.0, "Morte: risorse al checkpoint",
                                   "Con quanta parte di ogni risorsa (in % del massimo) si rinasce al checkpoint"),
    "morte_rinascita_sul_posto": (1.0, 1.0, 1e6, "Morte: vita sul posto",
                                  "Con quanta vita si rinasce sul posto (al più il massimo)"),
    # i critici del d100 al tavolo: si dichiara «sopra» o «sotto», conta il naturale
    "tiro_sopra_critico": (91.0, 1.0, 101.0, "Tiri: critico «sopra», da",
                           "Chi ha dichiarato «sopra» fa critico con un naturale da questo numero in su (101: mai)"),
    "tiro_sopra_supercritico": (100.0, 1.0, 101.0, "Tiri: supercritico «sopra», da",
                                "Chi ha dichiarato «sopra» fa supercritico con un naturale da questo numero in su "
                                "(101: mai)"),
    "tiro_sotto_critico": (9.0, 0.0, 100.0, "Tiri: critico «sotto», fino a",
                           "Chi ha dichiarato «sotto» fa critico con un naturale fino a questo numero (0: mai)"),
    "tiro_sotto_supercritico": (1.0, 0.0, 100.0, "Tiri: supercritico «sotto», fino a",
                                "Chi ha dichiarato «sotto» fa supercritico con un naturale fino a questo numero "
                                "(0: mai)"),
    # il bottino proposto dalla Forgia
    "bottino_corone_divisore": (4.0, 0.01, 10000.0, "Bottino: divisore delle Corone",
                                "Le Corone di una creatura sono il quadrato del grado della sua rarità diviso questo "
                                "numero"),
    "bottino_corone_min": (0.5, 0.0, 100.0, "Bottino: Corone, fattore minimo",
                           "Il più piccolo fattore a caso che moltiplica le Corone"),
    "bottino_corone_max": (1.5, 0.0, 100.0, "Bottino: Corone, fattore massimo",
                           "Il più grande fattore a caso che moltiplica le Corone"),
    "bottino_scellini_max": (19.0, 0.0, 10000.0, "Bottino: Scellini al massimo",
                             "Gli Scellini sono a caso, da 0 a questo numero"),
    "bottino_materiali_min": (0.5, 0.0, 100.0, "Bottino: materiali, minimo",
                              "Quanti materiali al meno dà ogni creatura, a caso (almeno 1 per riga)"),
    "bottino_materiali_max": (2.0, 0.0, 100.0, "Bottino: materiali, massimo",
                              "Quanti materiali al più dà ogni creatura, a caso"),
}
_NOMI_PESI = {"scarto": "lo scarto (per grado della sfera peggiore)", "sfera_pura": "una sfera pura",
              "coppia_pericolosa": "una coppia pericolosa", "coppia_debole": "una coppia debole"}
# D605, D606 (tappa 3 del motore economico): i numeri del prezzo e dello scambio. {chiave: (seed, min, max, nome,
# descrizione)}; i seed sono quelli degli esempi di A011, provvisori (D26). Nessuna revisione li scrive: finché la riga
# manca vale il seme. Li legge app/prezzi.py (e app/scambi.py la tolleranza).
ECONOMIA: dict[str, tuple] = {
    "commercio_margine_base": (20.0, 0.0, 1000.0, "Economia: margine di base",
                               "Il margine, in punti percentuali, di una controparte che non ha la statistica del "
                               "Commercio: è lo scarto di uno scambio prima della bravura di chi agisce"),
    "commercio_scarto_minimo": (5.0, 0.0, 100.0, "Economia: scarto minimo",
                                "Sotto questi punti percentuali lo scarto fra le due parti non scende mai, per quanto "
                                "sia bravo chi agisce: comprare e rivendere nello stesso luogo perde almeno due volte "
                                "questo scarto"),
    "prezzo_produce": (20.0, 0.0, 100.0, "Economia: sconto di ciò che il regno produce",
                       "Di quanto, in percentuale, scende il valore di mercato di un oggetto nel regno che lo produce "
                       "(lui o la sua categoria)"),
    "prezzo_cerca": (25.0, 0.0, 1000.0, "Economia: rincaro di ciò che il regno cerca",
                     "Di quanto, in percentuale, sale il valore di mercato di un oggetto nel regno che lo cerca "
                     "(lui o la sua categoria)"),
    "prezzo_pavimento": (10.0, 0.0, 100.0, "Economia: pavimento del prezzo",
                         "Il valore di mercato non scende mai sotto questa percentuale del valore di base "
                         "dell'oggetto, qualunque sconto si sommi"),
    "scambio_tolleranza": (1.0, 0.0, 100.0, "Economia: tolleranza fra anteprima ed esecuzione",
                           "Se fra l'anteprima e l'esecuzione il prezzo è cambiato di più di questa percentuale, lo "
                           "scambio non avviene e serve un'anteprima nuova"),
    # D607 (tappa 6): il mercato che si muove da solo. Valori di partenza provvisori (D26), presi da A011
    "mercato_scorta_giorni": (14.0, 0.01, 3650.0, "Mercato: giorni di scorta",
                              "La scorta di un luogo, per ogni categoria di mercato, è il suo giro d'affari di questi "
                              "giorni: più è grande, meno un ordine sposta il prezzo"),
    "mercato_tetto": (50.0, 0.0, 100.0, "Mercato: tetto dello spostamento",
                      "Di quanto, al massimo e in percentuale, ciò che in un luogo si è comprato e venduto sposta il "
                      "prezzo, in su e in giù"),
    "mercato_taglia_riferimento": (1000.0, 0.000001, 1000000000.0, "Mercato: taglia di riferimento",
                                   "Il giro scritto su una categoria è quello di un luogo di questa taglia: un luogo "
                                   "grande il doppio gira il doppio"),
    # D608, D639 (tappa 8): valore di partenza provvisorio (D26), preso da A011
    "mercato_costo_viaggio": (0.25, 0.0, 100.0, "Mercato: costo di un'ora di viaggio",
                              "In un luogo collegato a un mercato più grande il valore di una merce non si scosta da "
                              "quello del grande più di questa percentuale per ogni ora di viaggio"),
}
# D371: i gradi di partenza per campo (indici di GRADI_VISIONE); `entita` è il campo vuoto (il portatore in sé)
VISIONE_SEED = {"entita": 2, "vita": 2, "risorse": 0, "statistiche": 0, "livello": 2, "difese": 0, "status": 3,
                "abilita": 0, "legame": 0,
                "routine": 0}  # D376: il legame non lo vede nessuno
_NOMI_CAMPO = {"entita": "il portatore", "vita": "la vita", "risorse": "le risorse", "statistiche": "le statistiche",
               "livello": "il livello", "difese": "le difese", "status": "gli status", "abilita": "le abilità",
               "legame": "il legame di un pet", "routine": "le routine"}
# D595: il grado di partenza di ogni parte di un luogo. Zero (D26): si conosce ciò che si è visto o sentito dire
LUOGO_SEED = {"luogo": 0, "luogo_dove": 0, "luogo_governo": 0, "luogo_numeri": 0}
_NOMI_LUOGO = {"luogo": "che un luogo esiste", "luogo_dove": "dove si trova un luogo",
               "luogo_governo": "chi tiene un luogo", "luogo_numeri": "i numeri di un luogo"}
# D345: i valori di partenza (D26) della crescita per rarità; gli stessi che scrive la revisione 0074 (un test li
# confronta)
CRESCITA_SEED = {"comune": 1.0, "non_comune": 1.25, "raro": 1.5, "epico": 1.75, "unico": 2.0, "leggendario": 2.25,
                 "mitico": 2.5, "divino": 2.75}
_NOMI_RARITA = {"comune": "Comune", "non_comune": "Non comune", "raro": "Raro", "epico": "Epico", "unico": "Unico",
                "leggendario": "Leggendario", "mitico": "Mitico", "divino": "Divino"}
# {chiave: {seed, min, max, nome, descrizione}}. `seed` = il valore di partenza, provvisorio (D26).
# D643–D670: i numeri del lavoro dell'artigiano. Seme provvisorio (D26): le formule sono in docs/migrazione/ALGORITMI.md
# (A1–A27), i conti in app/conti_lavoro.py
LAVORO: dict[str, tuple] = {
    "lavoro_tiro_base": (20.0, 0.0, 1e4, "Lavoro: tiro, parte fissa", "Da quanto parte il risultato di un passaggio (A2)"),
    "lavoro_tiro_maestria": (35.0, 0.0, 1e4, "Lavoro: tiro, maestria",
                             "Quanto conta la radice della maestria nel risultato di un passaggio (A2)"),
    "lavoro_caso_sotto": (40.0, 0.0, 1e4, "Lavoro: caso, quanto toglie", "Quanto il caso può togliere a chi non sa nulla (A2)"),
    "lavoro_caso_sotto_grado": (4.0, 0.0, 1e4, "Lavoro: caso, tolto per grado",
                                "Di quanto ogni punto di maestria riduce ciò che il caso toglie (A2)"),
    "lavoro_caso_sopra": (20.0, 0.0, 1e4, "Lavoro: caso, quanto dà", "Quanto il caso può sempre aggiungere (A2)"),
    "lavoro_caso_sopra_extra": (20.0, 0.0, 1e4, "Lavoro: caso, fortuna di chi comincia",
                                "Quanto in più il caso può dare a chi non sa nulla (A2)"),
    "lavoro_caso_sopra_grado": (2.0, 0.0, 1e4, "Lavoro: caso, fortuna tolta per grado",
                                "Di quanto ogni punto di maestria riduce la fortuna di chi comincia (A2)"),
    "lavoro_grado_minimo": (1.0, 0.0, 100.0, "Lavoro: grado di chi non ha l'abilità",
                            "Con quale grado tira i passaggi chi non ha l'abilità del pezzo (0: non riesce quasi mai)"),
    "lavoro_grado_mestiere": (4.0, 0.0, 100.0, "Lavoro: grado di chi è del mestiere",
                              "Da quale grado nell'abilità del pezzo il bottone di una ricetta riesce sempre; sotto, si tira a "
                              "mano (D688)"),
    "lavoro_ricetta_riuscita": (85.0, 1.0, 99.0, "Lavoro: grado suggerito di una ricetta",
                                "Quante volte su cento il lavoro a mano deve riuscire, al grado suggerito (A16)"),
    "lavoro_bottone_passaggi": (20.0, 1.0, 1000.0, "Lavoro: passaggi del bottone, al massimo",
                                "Quanti passaggi conta al più il bottone, per chi a mano ne farebbe moltissimi (A26)"),
    "lavoro_ausiliaria_1": (0.2, 0.0, 1.0, "Lavoro: prima abilità d'aiuto", "Quanto pesa rispetto alla principale (A1)"),
    "lavoro_ausiliaria_2": (0.1, 0.0, 1.0, "Lavoro: seconda abilità d'aiuto", "Quanto pesa rispetto alla principale (A1)"),
    "lavoro_ausiliaria_3": (0.05, 0.0, 1.0, "Lavoro: terza abilità d'aiuto", "Quanto pesa rispetto alla principale (A1)"),
    "lavoro_legame_gemelle": (80.0, 0.0, 100.0, "Lavoro: abilità gemelle",
                              "Quanta parte del grado passa nel tiro, in % (A18)"),
    "lavoro_legame_compatibili": (60.0, 0.0, 100.0, "Lavoro: abilità compatibili",
                                  "Quanta parte del grado passa nel tiro, in % (A18)"),
    "lavoro_legame_diverse": (30.0, 0.0, 100.0, "Lavoro: abilità diverse",
                              "Quanta parte del grado passa nel tiro, in % (A18)"),
    "lavoro_difficolta_base": (30.0, 0.0, 1e4, "Lavoro: difficoltà di partenza", "Difficoltà = questo + il gradino (A3)"),
    "lavoro_difficolta_gradino": (20.0, 0.0, 1e4, "Lavoro: difficoltà per gradino",
                                  "Quanto aggiunge ogni gradino della rarità a cui le promesse arriverebbero (A3)"),
    "lavoro_difficolta_fascia": (20.0, 0.0, 1e4, "Lavoro: difficoltà per chi sta più in basso",
                                 "Quanto aggiunge ogni gradino fra la rarità a cui si arriverebbe e chi userà l'oggetto (A21)"),
    "lavoro_requisito_quota": (40.0, 1.0, 100.0, "Lavoro: punti spesi per un requisito",
                               "Quanta parte dei punti liberi (in %) si pensa spesa per raggiungere un requisito (A20)"),
    "lavoro_tentativo_sconto": (5.0, 0.0, 1e4, "Lavoro: quanto insegna un tentativo perso",
                                "Quanto scende la difficoltà dello stesso pezzo a ogni tentativo perso (A27)"),
    "lavoro_tentativo_tetto": (10.0, 0.0, 1e4, "Lavoro: tentativi persi, al massimo",
                               "Quanto può scendere in tutto la difficoltà per i tentativi persi (A27)"),
    "lavoro_punto_ogni": (20.0, 1.0, 1e4, "Lavoro: margine per un punto in più",
                          "Ogni quanti punti di margine un passaggio dà o toglie un punto in più (A4)"),
    "lavoro_punti_massimi": (3.0, 1.0, 100.0, "Lavoro: punti di un passaggio, al massimo", "Quanti punti dà o toglie al più (A4)"),
    "lavoro_critico": (40.0, 1.0, 1e4, "Lavoro: critico negativo", "Mancare di così tanto perde subito il pezzo (A4)"),
    "lavoro_rischio_difetto": (100.0, 0.0, 100.0, "Lavoro: possibilità di un difetto",
                               "La possibilità (in %) per un pezzo sceso sotto zero, prima di passive e attive (A5)"),
    "lavoro_giornata_ore": (8.0, 0.1, 24.0, "Lavoro: ore di una giornata", "Quante ore di gioco dura una giornata di lavoro"),
    "lavoro_giornata_fatica": (4.0, 0.1, 1e4, "Lavoro: fatica di una giornata",
                               "Quanta fatica regge chi ha la Vitalità di riferimento; un passaggio Comune vale 1 (A13)"),
    "lavoro_giornata_raddoppio": (2.0, 0.0, 1e4, "Lavoro: fatica in più",
                                  "Quanta fatica in più regge chi ha il doppio della Vitalità (A13)"),
    "lavoro_giornata_vitalita": (10.0, 0.1, 1e6, "Lavoro: Vitalità di riferimento",
                                 "La Vitalità con cui si regge la fatica di una giornata (A13)"),
    "lavoro_fatica_passo": (2.0, 1.0, 1000.0, "Lavoro: fatica fra una rarità e l'altra",
                            "Quante volte più fatica costa un passaggio a ogni rarità della forza che si mette (A26)"),
    "lavoro_velocita_statistica": (20.0, 0.01, 1e9, "Lavoro: statistica e velocità",
                                   "Quanti punti della statistica con cui si fa un pezzo valgono l'1% di velocità in più (A34)"),
    "lavoro_malus_stanchezza": (10.0, 0.0, 1e4, "Lavoro: malus di stanchezza",
                                "Quanto toglie al tiro ogni punto di fatica oltre la giornata, prima di passive e attive (A13)"),
    "lavoro_potenza_soglia": (10.0, 0.01, 1e9, "Lavoro: potenza della prima rarità",
                              "Da quale potenza comincia il primo gradino delle rarità (A11)"),
    "lavoro_potenza_passo": (5.0, 1.01, 1000.0, "Lavoro: potenza fra una rarità e l'altra",
                             "Quante volte più potenza chiede ogni rarità (A11)"),
    "lavoro_danno_base": (15.0, 0.0, 1e6, "Lavoro: danno alla prima rarità", "Il danno della potenza più bassa (A8)"),
    "lavoro_durabilita_base": (60.0, 0.0, 1e6, "Lavoro: durabilità alla prima rarità",
                               "La durabilità della potenza più bassa (A22)"),
    "lavoro_raccolta_punti": (3.0, 0.1, 1000.0, "Lavoro: punti per ogni cosa raccolta",
                              "Quanti punti servono, raccogliendo, per trovarne una (A23)"),
    "lavoro_uso_base": (30.0, 0.0, 1e6, "Lavoro: effetto d'uso alla prima rarità",
                        "Quanto fa, quando lo si usa, un oggetto della potenza più bassa: quanto cura una pozione (A33)"),
    "lavoro_numero_passo": (2.0, 1.0, 1000.0, "Lavoro: crescita fra una rarità e l'altra",
                            "Quante volte danno, durabilità, punti ed effetto d'uso crescono da una rarità alla successiva (A8, A22, A33)"),
    "lavoro_danno_per_punto": (6.0, 0.01, 1e6, "Lavoro: danno che vale un punto",
                               "Quanto danno vale un punto a una statistica (A10)"),
    "lavoro_maestria_forza": (5.0, 0.0, 1000.0, "Lavoro: forza per grado di maestria",
                              "Quanto rende di più una promessa, in percentuale, per ogni grado sopra il I di chi la fa. Non la rende più "
                              "difficile né più faticosa (A7)"),
    "lavoro_impara_fatica": (0.9, 0.0, 1000.0, "Lavoro: quanto insegna la fatica",
                             "Quanti punti di progresso si propongono per ogni punto di fatica, a chi fa una promessa che è tutta da "
                             "imparare (A17)"),
    "lavoro_impara_mestiere": (10.0, 0.0, 100.0, "Lavoro: quanto va al mestiere",
                               "Che parte di ciò che si impara va al mestiere, in percentuale; il resto va alla promessa (A17)"),
    "lavoro_impara_nuovo": (50.0, 0.0, 1e4, "Lavoro: premio per una promessa nuova",
                            "Quanto impara in più il mestiere, in percentuale, dal lavoro in cui riesce una promessa mai riuscita "
                            "prima con le proprie mani (A17)"),
    "lavoro_smonta_resa": (50.0, 0.0, 100.0, "Lavoro: quanto si recupera smontando",
                           "Che parte dei materiali torna, in percentuale, a chi smonta bene un oggetto (A23)"),
    "lavoro_smonta_fatica": (10.0, 0.0, 1e6, "Lavoro: quanto insegna un oggetto smontato",
                             "Quanto insegna una base nuova presa da un oggetto della prima rarità, in punti di fatica: è come averci lavorato "
                             "altrettanto (A17)"),
    "lavoro_smonta_passo": (2.0, 1.0, 1000.0, "Lavoro: quanto insegna in più una rarità",
                            "Quante volte cresce ciò che insegna un oggetto smontato, da una rarità alla successiva (A17)"),
    "lavoro_versione_passo": (25.0, 1.0, 90.0, "Lavoro: versione, tempo e materiali",
                              "Quanto tempo o materiale risparmia, in percentuale, una versione migliore di un passo. Peggiorare di un passo è "
                              "il contrario esatto (A29)"),
    "lavoro_versione_requisiti": (20.0, 1.0, 90.0, "Lavoro: versione, requisiti",
                                  "Quanto scendono i requisiti dell'oggetto, in percentuale, con una versione migliore di un passo (A29)"),
    "lavoro_versione_massimo": (2.0, 1.0, 20.0, "Lavoro: versione, passi al massimo",
                                "Di quanti passi una voce si può spostare dalla ricetta originale (A29)"),
}

# D702 (A35): quanto si impara studiando. (seme, minimo, massimo, nome, descrizione)
STUDIO: dict[str, tuple] = {
    "studio_grado": (10.0, 0.0, 1e4, "Studio: quanto vale il grado",
                     "Quanta Comprensione dà ogni grado nell'abilità di cui parla il libro (A35)"),
    "studio_punti_ora": (1.0, 0.0, 1000.0, "Studio: punti in un'ora",
                         "Quanti punti di progresso si propongono per un'ora di studio a chi capisce tutto e parte da zero (A35)"),
}# D706, D707: le prede delle routine. (seme, minimo, massimo, nome, descrizione)
CACCIA: dict[str, tuple] = {
    "caccia_migliore_per_vinta": (0.1, 0.0, 100.0, "Caccia: quanto si avvicina la preda migliore",
                                  "Di quanto sale, in punti percentuali, la probabilità di incontrare una preda di una rarità "
                                  "in più per ogni preda di quella specie già vinta in quel terreno; quando appare si riparte da zero"),
    "caccia_round_max": (100.0, 1.0, 10000.0, "Caccia: round al massimo",
                         "Dopo quanti round una preda di una routine se ne va, se nessuno dei due ha avuto la meglio"),
}

REGOLE: dict[str, dict] = {
    RAPPORTO_GRADI: {
        "seed": 1.6, "min": 1.0, "max": 10.0, "nome": "Rapporto fra i gradi",
        "descrizione": "Quanto pesa un grado rispetto a quello prima: peso(g) = rapporto ^ (g − 1). Decide quanto "
                       "vale un insight (D88) e quanto il progresso è amplificato in un prestito o ridotto in un "
                       "blocco (D89). Con 1 tutti i gradi pesano uguale."},
    **{PREFISSO_CRESCITA + k: {
        "seed": v, "min": 0.01, "max": 100.0, "nome": f"Crescita delle specie: {_NOMI_RARITA[k]}",
        "descrizione": f"Quanto la rarità {_NOMI_RARITA[k]} moltiplica la crescita per livello delle statistiche di "
                       "una specie (D345). Con 1 la specie cresce come scritto nel bestiario."}
       for k, v in CRESCITA_SEED.items()},
    DADI_DEL_TAVOLO: {
        "seed": 1.0, "min": 0.0, "max": 1.0, "si_no": True, "nome": "Dadi del tavolo dei giocatori",
        "descrizione": "Se i giocatori possono scrivere i propri tiri (i dadi veri del tavolo) quando usano "
                       "un'abilità o un oggetto o agiscono in uno scontro. Sì: i tiri che danno valgono, dentro "
                       "l'intervallo della meccanica, e il registro li segna come dati a mano. No: li fa il "
                       "server. Il Master può sempre dare i tiri."},
    **{PREFISSO_VISIONE + k: {
        "seed": float(v), "min": 0.0, "max": float(len(GRADI_VISIONE) - 1), "scala": GRADI_VISIONE,
        "nome": f"Visione di partenza: {_NOMI_CAMPO[k]}",
        "descrizione": f"Con che grado un personaggio vede {_NOMI_CAMPO[k]} di un altro portatore (PG, PNG, "
                       "creatura) quando niente gli dà di più: esserne parte, un compagno di gruppo, il Master che "
                       "rivela (D354). Nulla: niente; Esiste: il nome; Minimo: la "
                       "fascia, lo stato a parole; Esatto: il valore; Intero: tutto."}
       for k, v in VISIONE_SEED.items()},
    **{PREFISSO_VISIONE + k: {
        "seed": float(v), "min": 0.0, "max": float(len(GRADI_VISIONE) - 1), "scala": GRADI_VISIONE,
        "nome": f"Visione di partenza: {_NOMI_LUOGO[k]}",
        "descrizione": f"Con che grado un personaggio sa {_NOMI_LUOGO[k]} quando niente gli dà di più (D595): tenerlo, "
                       "averci la sede, il Master che rivela. Nulla: solo ciò che ha visto o che gli hanno raccontato. "
                       "Vale per tutti i luoghi, ed è sempre aggiornato."}
       for k, v in LUOGO_SEED.items()},
    LEGAME_PARTENZA: {
        "seed": 50.0, "min": 0.0, "max": 100.0, "nome": "Legame: valore di partenza",
        "descrizione": "Il legame (0–100) che un pet ha con il padrone quando viene legato (D375, D377). Poi lo "
                       "cambiano il Master, le abilità e gli status, come ogni risorsa."},
    LEGAME_SOGLIA: {
        "seed": 80.0, "min": 0.0, "max": 100.0, "nome": "Legame: soglia oltre il controllo",
        "descrizione": "Un pet con il legame sopra questa soglia non conta nel controllo del padrone (D353, D375)."},
    ESPONENTE_RARITA: {
        "seed": 3.0, "min": 0.0, "max": 10.0, "nome": "Rarità: esponente delle creature",
        "descrizione": "Il moltiplicatore delle creature di una rarità è il suo grado nella scala elevato a questo "
                       "numero (3: Comune ×1, Non comune ×8, Raro ×27…). Moltiplica vita, danno ed EXP delle "
                       "creature. Cambiarlo riscrive il moltiplicatore di tutta la scala (D506)."},
    **{f"{PREFISSO_BACKLASH}peso_{k}": {
        "seed": v, "min": 0.0, "max": 100.0, "nome": f"Backlash: peso del fattore «{_NOMI_PESI[k]}»",
        "descrizione": f"Quanti punti di rischio di backlash dà {_NOMI_PESI[k]} (D391). Con 0 il fattore non conta."}
       for k, v in BACKLASH_PESI.items()},
    BACKLASH_PCT_PER_PUNTO: {
        "seed": 10.0, "min": 0.0, "max": 100.0, "nome": "Backlash: probabilità per punto",
        "descrizione": "Quanti punti percentuali di probabilità di backlash vale un punto di rischio (D391). Alla "
                       "probabilità si aggiunge il rischio scritto nella meccanica dell'abilità; da 0 in giù non si "
                       "tira."},
    BACKLASH_MOLT_LIVELLO: {
        "seed": 2.0, "min": 0.0, "max": 100.0, "nome": "Backlash: peso della base nella gravità",
        "descrizione": "La gravità del backlash è la base × questo numero + i punti di rischio, mai sotto 0 (D391)."},
    BACKLASH_BASE: {
        "seed": 0.0, "min": 0.0, "max": float(len(BASI_BACKLASH) - 1), "scala": BASI_BACKLASH,
        "nome": "Backlash: la base della gravità",
        "descrizione": "Da che cosa parte la gravità del backlash (D391). Livello richiesto: quello che l'effetto "
                       "chiede (il livello di lancio). Grado: il grado più basso fra le sfere dell'incantesimo nel "
                       "paradigma, cioè l'energia mossa davvero."},
    **{f"{PREFISSO_BACKLASH}fascia_{k}_max": {
        "seed": v, "min": 0.0, "max": 1000.0, "nome": f"Backlash: soglia della fascia {k}",
        "descrizione": f"La gravità più alta che è ancora un backlash {k} (D391). Ogni fascia è uno status del "
                       "catalogo (il flag della fascia); sopra l'ultima soglia è catastrofico."}
       for k, v in BACKLASH_SOGLIE.items()},
    "magia_divisore_base": {
        "seed": MAGIA_DIVISORE["magia_divisore_base"], "min": 1.0, "max": 10000.0,
        "nome": "Moltiplicatore magico: divisore di partenza",
        "descrizione": "Il moltiplicatore del danno magico è 1 + INT / divisore. Il divisore parte da qui e scende con "
                       "i gradi del nucleo magico (D398)."},
    "magia_divisore_passo": {
        "seed": MAGIA_DIVISORE["magia_divisore_passo"], "min": 0.0, "max": 10000.0,
        "nome": "Moltiplicatore magico: quanto toglie un grado del nucleo",
        "descrizione": "Quanto ogni grado del nucleo magico (la skill, con i gradi che le danno i talenti) abbassa il "
                       "divisore del moltiplicatore magico (D398)."},
    "magia_divisore_minimo": {
        "seed": MAGIA_DIVISORE["magia_divisore_minimo"], "min": 1.0, "max": 10000.0,
        "nome": "Moltiplicatore magico: divisore minimo",
        "descrizione": "Il divisore del moltiplicatore magico non scende mai sotto questo numero (D398)."},
    INTENSITA_PARTENZA: {
        "seed": 1.0, "min": 0.0, "max": 10000.0, "nome": "Intensità di una concessione che non la dice",
        "descrizione": "Una riga senza valore di un'abilità passiva vale l'intensità con cui la fonte la concede; se "
                       "la fonte non ne indica una vale questo numero (D443: una protezione dal backlash concessa "
                       "senza intensità vale 1). Con 0 la riga tace finché la concessione non dice l'intensità."},
    FUSIONE_FONTI_BASE: {
        "seed": 2.0, "min": 1.0, "max": 1000.0, "nome": "Fusione: fonti di base",
        "descrizione": "Quante fonti (incantesimi conosciuti e visti) fonde un personaggio in un incantesimo nuovo "
                       "(D446). Di più solo con una capacità concessa da una fonte (il flag «fusione_ampia»)."},
    **{k: {"seed": v, "min": 0.0, "max": 10000.0, "nome": _NOMI_EXP[k][0],
           "descrizione": _NOMI_EXP[k][1] + " (D408, Progressione §2)."} for k, v in EXP.items()},
    **{k: {"seed": v, "min": mn, "max": mx, "nome": nome, "descrizione": descr + " (D410)."}
       for k, (v, mn, mx, nome, descr) in NUMERI_DEL_GIOCO.items()},
    **{k: {"seed": v, "min": mn, "max": mx, "nome": nome, "descrizione": descr + " (D461)."}
       for k, (v, mn, mx, nome, descr) in COSTANTI_COME_DATI.items()},
    TEMPO_SCARTO_MASSIMO: {
        "seed": 0.0, "min": 0.0, "max": 100000.0, "nome": "Tempo: scarto massimo dalla frontiera, in giorni",
        "descrizione": "Un PG che vive più di questi giorni di gioco davanti alla frontiera (il presente più indietro "
                       "fra chi conta) riceve da sé lo status «Fermo nel tempo» (D471). Con 0 lo ferma solo il "
                       "Master."},
    **{k: {"seed": v, "min": mn, "max": mx, "nome": nome, "descrizione": descr + ("." if "D528" in descr else " (D515)."),
           **({"si_no": True} if si_no else {})}
       for k, (v, mn, mx, nome, descr, si_no) in NUMERI_PNG.items()},
    **{k: {"seed": v, "min": mn, "max": mx, "nome": nome, "descrizione": descr + " (D528)."}
       for k, (v, mn, mx, nome, descr) in NUMERI_RIMASTI.items()},
    **{k: {"seed": v, "min": mn, "max": mx, "nome": nome, "descrizione": descr + " (D605, D606)."}
       for k, (v, mn, mx, nome, descr) in ECONOMIA.items()},
    **{k: {"seed": v, "min": mn, "max": mx, "nome": nome, "descrizione": descr + "."}
       for k, (v, mn, mx, nome, descr) in LAVORO.items()},
    **{k: {"seed": v, "min": mn, "max": mx, "nome": nome, "descrizione": descr + "."}
       for k, (v, mn, mx, nome, descr) in STUDIO.items()},
    **{k: {"seed": v, "min": mn, "max": mx, "nome": nome, "descrizione": descr + "."}
       for k, (v, mn, mx, nome, descr) in CACCIA.items()},
}


class RegolaNonValida(ValueError):
    pass


# D420 (TRIZ T6 delle prove al tavolo del 05/12): la crescita di una rarità che il Master aggiunge alla scala (D413)
# nasce come dato, con il valore neutro: la specie cresce come scritto nel bestiario (scelta tecnica 5366)
CRESCITA_NUOVA = 1.0


def _rarita(db: Session) -> dict[str, str]:
    """{chiave: nome} delle rarità del catalogo (D413), nell'ordine della scala."""
    return dict(db.execute(select(Rarita.chiave, Voce.nome).join(Voce, Voce.id == Rarita.voce_id)
                           .order_by(Rarita.ordine, Rarita.voce_id)).all())


def _crescita_def(chiave: str, nome: str) -> dict:
    return {"seed": CRESCITA_SEED.get(chiave, CRESCITA_NUOVA), "min": 0.01, "max": 100.0,
            "nome": f"Crescita delle specie: {nome}",
            "descrizione": f"Quanto la rarità {nome} moltiplica la crescita per livello delle statistiche di una "
                           "specie (D345). Con 1 la specie cresce come scritto nel bestiario."}


def _definizione(chiave: str, db: Session | None = None) -> dict:
    """La definizione di una regola. Con `db`, anche `crescita_<rarità>` di una rarità del catalogo che l'elenco non
    ha (D420: una rarità nuova ha la sua regola di crescita, come dato)."""
    d = REGOLE.get(chiave)
    if d is None and db is not None and chiave.startswith(PREFISSO_CRESCITA):
        k = chiave.removeprefix(PREFISSO_CRESCITA)
        nome = _rarita(db).get(k)
        if nome is not None:
            d = _crescita_def(k, nome)
    if d is None:
        raise RegolaNonValida(f"«{chiave}» non è una regola del programma.")
    return d


def esiste(db: Session, chiave: str) -> bool:
    """Se `chiave` è una regola: dell'elenco, o la crescita di una rarità del catalogo (D420)."""
    try:
        _definizione(chiave, db)
    except RegolaNonValida:
        return False
    return True


def valore(db: Session, chiave: str) -> float:
    """Il valore che vale adesso: quello scritto nella tabella; se la riga manca (un database appena creato, prima
    del seed), il valore di partenza."""
    d = _definizione(chiave, db)
    v = db.scalar(select(Regola.valore).where(Regola.chiave == chiave))
    return float(v) if v is not None else float(d["seed"])


def rapporto_gradi(db: Session) -> float:
    """Il rapporto fra i pesi di due gradi consecutivi (D88, D89)."""
    return valore(db, RAPPORTO_GRADI)


def crescita(db: Session, rarita: str | None) -> float:
    """Il moltiplicatore della crescita di una specie di quella rarità (D345); 1 per una specie senza rarità."""
    return valore(db, PREFISSO_CRESCITA + rarita) if rarita and esiste(db, PREFISSO_CRESCITA + rarita) else 1.0


def tutte_crescite(db: Session) -> dict[str, float]:
    """{chiave della rarità: moltiplicatore della crescita} per tutta la scala del catalogo (D345, D420), nell'ordine
    della scala; senza catalogo delle rarità, le otto del seme."""
    scritte = dict(db.execute(select(Regola.chiave, Regola.valore)).all())
    scala = list(_rarita(db)) or list(CRESCITA_SEED)
    return {k: float(scritte.get(PREFISSO_CRESCITA + k, CRESCITA_SEED.get(k, CRESCITA_NUOVA))) for k in scala}


def dadi_del_tavolo(db: Session) -> bool:
    """Se i giocatori possono dare i propri tiri (regola `dadi_del_tavolo`)."""
    return valore(db, DADI_DEL_TAVOLO) >= 0.5


class TiriNonAmmessi(PermissionError):
    pass


def controlla_tiri(db: Session, ruolo: str, tiri: dict | None) -> None:
    """Un giocatore che manda tiri quando la regola `dadi_del_tavolo` è «no»: rifiuto. Il Master può sempre."""
    if tiri and ruolo != "master" and not dadi_del_tavolo(db):
        raise TiriNonAmmessi("Il Master ha stabilito che i tiri li fa il server: lascia vuoti i dadi.")


def imposta(db: Session, chiave: str, v, utente_id: int | None = None) -> float:
    """Il Master cambia il valore di una regola. Vale da subito per ogni calcolo; ciò che è già stato dato non si
    ricalcola. Un valore diverso da quello di prima lascia la sua traccia (D419, `regola_cambio`): prima, dopo, chi
    (`utente_id`; vuoto = il sistema), quando, in quale sessione e a quale ora di gioco."""
    d = _definizione(chiave, db)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not d["min"] <= v <= d["max"]:
        raise RegolaNonValida(f"{d['nome']}: un numero da {_n(d['min'])} a {_n(d['max'])}.")
    if d.get("si_no") and v not in (0, 1):
        raise RegolaNonValida(f"{d['nome']}: 1 (sì) oppure 0 (no).")
    if d.get("scala") and v != int(v):
        raise RegolaNonValida(f"{d['nome']}: uno dei gradi della scala ({', '.join(d['scala'])}).")
    r = db.get(Regola, chiave)
    prima = float(r.valore) if r is not None else None
    if r is None:
        db.add(Regola(chiave=chiave, valore=float(v)))
    else:
        r.valore = float(v)
    if prima != float(v):
        _traccia(db, chiave, prima, float(v), utente_id)
    db.flush()
    if chiave == ESPONENTE_RARITA and prima != float(v):  # D506: un punto solo per tutta la scala
        from . import rarita  # import locale: rarita legge il quadro, che dipende dalle regole
        rarita.applica_esponente(db, float(v))
    return float(v)


def _traccia(db: Session, chiave: str, prima: float | None, dopo: float, utente_id: int | None) -> None:
    """D419: la riga di `regola_cambio` di un cambio."""
    db.add(RegolaCambio(chiave=chiave, prima=prima, dopo=dopo, utente_id=utente_id, **adesso.quando(db)))


def storia(db: Session, sessione: int | None = None) -> list[dict]:
    """D419: i cambi di regola, dal più recente (con `sessione`: solo quelli di quella sessione):
    [{id, chiave, nome, prima, dopo, utente_id, utente, at, sessione, ora_gioco}]. `nome` = il nome della regola
    (la chiave, se la regola non c'è più); `utente` = il nome di chi l'ha cambiata (vuoto = il sistema)."""
    from .models import User
    q = select(RegolaCambio).order_by(RegolaCambio.id.desc())
    if sessione is not None:
        q = q.where(adesso.nella(RegolaCambio, sessione))
    righe = list(db.scalars(q))
    nomi = dict(db.execute(select(User.id, User.display_name)
                           .where(User.id.in_({r.utente_id for r in righe if r.utente_id}))).all())
    out = []
    for r in righe:
        try:
            nome = _definizione(r.chiave, db)["nome"]
        except RegolaNonValida:
            nome = r.chiave
        out.append({"id": r.id, "chiave": r.chiave, "nome": nome, "prima": r.prima, "dopo": r.dopo,
                    "utente_id": r.utente_id, "utente": nomi.get(r.utente_id), "at": r.at, "sessione": r.sessione,
                    "ora_gioco": r.ora_gioco})
    return out


def semina(db: Session, valori: Mapping[str, float]) -> None:
    """Le regole di un DB nuovo: ognuna vale ciò che dice `valori` (la sezione `regole` del file del seme); una che il
    file non nomina ancora vale il suo valore di partenza. Non lascia la traccia di D419: non è un cambio del Master."""
    for k, d in REGOLE.items():
        v = float(valori.get(k, d["seed"]))
        r = db.get(Regola, k)
        if r is None:
            db.add(Regola(chiave=k, valore=v))
        else:
            r.valore = v
    db.flush()


def png(db: Session) -> dict[str, float]:
    """I numeri del generatore dei PNG (D515, `NUMERI_PNG`) che valgono adesso: quelli scritti, il seme per gli altri."""
    scritte = dict(db.execute(select(Regola.chiave, Regola.valore).where(Regola.chiave.in_(NUMERI_PNG))).all())
    return {k: float(scritte.get(k, v[0])) for k, v in NUMERI_PNG.items()}


def backlash(db: Session) -> dict:
    """I numeri del backlash (D391) come li riceve `rules.backlash_fattori` / `rules.backlash_esito`: {pesi {scarto,
    sfera_pura, coppia_pericolosa, coppia_debole}, pct_per_punto, molt_livello, base (`richiesto` o `grado`), fasce
    [{chiave, max}] (l'ultima, catastrofico, senza soglia)}. Gli status delle fasce li aggiunge chi ha il catalogo
    (app/backlash.py, `regole_di`)."""
    return backlash_di(dict(db.execute(select(Regola.chiave, Regola.valore)).all()))


def backlash_di(scritte: Mapping) -> dict:
    """I numeri del backlash (vedi `backlash`) da {chiave: valore}; una regola che manca vale il suo seed (D26)."""
    from . import rules  # import locale: le chiavi delle fasce e delle basi

    def v(chiave: str) -> float:
        return float(scritte.get(chiave, REGOLE[chiave]["seed"]))
    base = int(v(BACKLASH_BASE))
    return {"pesi": {k: v(f"{PREFISSO_BACKLASH}peso_{k}") for k in BACKLASH_PESI},
            "pct_per_punto": v(BACKLASH_PCT_PER_PUNTO), "molt_livello": v(BACKLASH_MOLT_LIVELLO),
            "base": rules.BACKLASH_BASI[max(0, min(len(rules.BACKLASH_BASI) - 1, base))],
            "fasce": [{"chiave": k, "max": v(f"{PREFISSO_BACKLASH}fascia_{k}_max") if k in BACKLASH_SOGLIE else None}
                      for k in rules.BACKLASH_FASCE]}


def magia(db: Session) -> dict[str, float]:
    """I numeri del divisore magico (D398): {base, passo, minimo}, come li legge `rules.magic_divisor`."""
    scritte = dict(db.execute(select(Regola.chiave, Regola.valore).where(Regola.chiave.in_(MAGIA_DIVISORE))).all())
    return {k.removeprefix("magia_divisore_"): float(scritte.get(k, v)) for k, v in MAGIA_DIVISORE.items()}


def exp(db: Session) -> dict[str, float]:
    """I numeri dell'EXP (D408): {chiave senza `exp_`: valore}, come li legge `rules.exp_gain`."""
    scritte = dict(db.execute(select(Regola.chiave, Regola.valore).where(Regola.chiave.in_(EXP))).all())
    return {k.removeprefix("exp_"): float(scritte.get(k, v)) for k, v in EXP.items()}


def visione_partenza(db: Session, campo: str) -> int:
    """Il grado di partenza della visione su un campo di un altro portatore (`""` = il portatore in sé; D371)."""
    return int(valore(db, PREFISSO_VISIONE + (campo or "entita")))


# D506: le regole della scheda «Bilanciamento»: la rarità delle creature, i numeri del combattimento e dell'EXP
BILANCIAMENTO = frozenset((
    ESPONENTE_RARITA, "colpire_minimo", "colpire_massimo", "critico_moltiplicatore", "incantesimo_danno_min",
    "incantesimo_danno_max", "creatura_danno_base", "creatura_danno_per_livello", "creatura_vita_base",
    "creatura_vita_per_livello", "taglia_fragile", "taglia_normale", "taglia_robusta", *EXP))


def _out(k: str, d: Mapping, scritte: Mapping) -> dict:
    return {"chiave": k, "nome": d["nome"], "descrizione": d["descrizione"],
            "valore": float(scritte.get(k, d["seed"])), "seed": d["seed"], "min": d["min"], "max": d["max"],
            "si_no": bool(d.get("si_no")), "scala": list(d["scala"]) if d.get("scala") else None,
            "gruppo": "bilanciamento" if k in BILANCIAMENTO else None}


def tutte(db: Session) -> list[dict]:
    """[{chiave, nome, descrizione, valore, seed, min, max, si_no, scala}], nell'ordine dell'elenco, poi la crescita
    delle rarità che il Master ha aggiunto alla scala (D420). `scala`: i nomi dei gradi per una regola a scala (il
    valore è l'indice), altrimenti null."""
    scritte = dict(db.execute(select(Regola.chiave, Regola.valore)).all())
    nuove = {PREFISSO_CRESCITA + k: _crescita_def(k, n) for k, n in _rarita(db).items()
             if PREFISSO_CRESCITA + k not in REGOLE}
    return [_out(k, d, scritte) for k, d in {**REGOLE, **nuove}.items()]


def una(db: Session, chiave: str) -> dict:
    """La regola `chiave` come in `tutte` (D419: ciò che `PUT /api/regole/{chiave}` ritorna)."""
    scritte = dict(db.execute(select(Regola.chiave, Regola.valore).where(Regola.chiave == chiave)).all())
    return _out(chiave, _definizione(chiave, db), scritte)


def _n(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x).replace(".", ",")
