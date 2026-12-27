# Specie e creature: tre proposte

File: `creature.json` (21 voci: 3 specie, 12 abilità, 6 materiali). Tutti i numeri sono valori di partenza (D26).

Come si leggono i numeri. Una specie con statistiche ha vita = 100 + 15 × Vitalità. Precisione, evasione e danno dell'arma vengono invece dalla scala del livello, uguale per tutti i mostri (`backend/app/portatore_motore.py:82`, D205, D233). Le altre statistiche contano solo dove un'abilità le nomina: per questo ogni specie ha solo quelle che usa, e le altre restano **non definite** (D6). Tutte e tre sono di rarità Comune, come i sei mostri del seme.

Come ho provato. Quattro PG del seme (Kelvin, Eric, Corax, Deniel) portati allo stesso livello del mostro: metà dei punti in Forza, 30% in Vitalità, 20% in Destrezza, senza titoli, talenti, abilità né oggetti, e solo l'attacco base. È un gruppo più debole di uno vero: i numeri servono per il **confronto** con il mostro del seme nella stessa situazione. Sei scontri interi per riga, attraverso le rotte vere.

## 1. Iena delle dune

Animale da branco delle Dune Cantanti (Qadesh). Livello 8, Normale, fugge sotto il 25% di vita.

| | Valore | Da dove viene |
|---|---|---|
| Vitalità | 7, +1,3 a livello | vita 205 al livello 8: quella del Lupo di prateria (200) |
| Forza | 14, +1,5 a livello | serve solo alle due abilità |
| Morso che strappa | danno dell'arma; 60%: Sanguinamento 12 s, 0,8 × Forza a turno; ricarica 2 turni | status del seme |
| Addosso al ferito | danno dell'arma; + 1 × Forza se il bersaglio sanguina | condizione «ha lo status» |
| Bottino | Pelle di iena 1 (valore 9); Molare di iena 1–2 al 40% (valore 6) | Pelle di lupo 8, Zanna di cinghiale 5 |

**Prove.** Il sanguinamento toglie 11,2 per due turni e poi finisce. Addosso al ferito fa 53,6 su chi è sano e 63,2 su chi sanguina. Il Morso ripetuto nel turno dopo è rifiutato («è in ricarica»).

| Scontro | Vita | Colpisce un PG | Danno a colpo | Round | Danno al gruppo | PG a terra |
|---|---|---|---|---|---|---|
| 4 iene, liv. 8 | 205 | 73% | 42–66 | 9,7 | 1075 su 3040 (35%) | 0,5 |
| 4 lupi di prateria, liv. 8 | 200 | 73% | 42–66 | 8,5 | 845 (28%) | 0 |
| 4 iene, liv. 28 | 595 | 70% | 130–202 | 7,0 | 2413 su 7828 (31%) | 0,3 |
| 4 lupi di prateria, liv. 28 | 600 | 70% | 130–202 | 7,2 | 1933 (25%) | 0 |

**Cambiato dopo le prove.** Sanguinamento da 0,3 a 0,8 × Forza: toglieva 4,2 a turno contro i circa 54 di un morso, non si sentiva.

## 2. Annegato di torba

Non morto delle Paludi di Mistral (Valeria), sta davanti e trattiene. Livello 14, Robusta, etichetta Non-morto come il Custode d'ossa.

| | Valore | Da dove viene |
|---|---|---|
| Vitalità | 21, +1,8 a livello | vita 415: sotto i 480 della scala per un mostro Robusto, perché ha anche la resistenza |
| Presa nel fango | danno dell'arma; 50%: Immobilizzato 12 s; ricarica 3 turni | status del seme |
| Corpo senza sangue | immune a Veleno e Sanguinamento | |
| Pelle conciata dalla torba | −25% danno fisico | |
| Non regge la luce | +50% danno da Luce | |
| Non molla chi lo colpisce | chi lo colpisce è Provocato per 12 s | innesco «quando colpito» |
| Bottino | Torba da ardere 1–3 (valore 1); Cuoio di palude 1 al 35% (valore 14) | |

**Prove.** Di 100 danni ne passano 75 se fisici, 150 se di Luce, 100 se puri. Veleno e Sanguinamento non si attaccano. La provocazione arriva al turno dopo: il PG sceglie l'altro annegato e il colpo va su chi l'ha provocato. Presa nel fango immobilizza per 12 s.

| Scontro | Vita | Colpisce un PG | Danno a colpo | Round | Danno al gruppo | PG a terra |
|---|---|---|---|---|---|---|
| 2 annegati, liv. 14 | 415 | 72% | 68–106 | 9,0 | 771 su 4480 (17%) | 0 |
| 2 custodi d'ossa, liv. 14 | 320 | 72% | 68–106 | 6,0 | 602 (13%) | 0 |
| 2 annegati, liv. 34 | 955 | 69% | 156–242 | 6,0 | 1165 su 9280 (13%) | 0 |
| 2 custodi d'ossa, liv. 34 | 720 | 69% | 156–242 | 4,3 | 710 (8%) | 0 |

**Cambiato dopo le prove.** Vitalità da 25 +2 a 21 +1,8: con 475 di vita lo scontro al livello 14 durava 10,5 round, il 75% più del Custode. Ora 9,0, il 50% in più.

## 3. Grumo di brina

Creatura di ghiaccio delle Montagne di Ghiaccio Eterno (Frostland), attacca da lontano. Livello 20, Fragile. Il ghiaccio è della sfera Aqua, come dice la sua voce nel seme.

| | Valore | Da dove viene |
|---|---|---|
| Vitalità | 8, +0,7 a livello | vita 220: quella del Goblin esploratore (220) |
| Intelligenza | 26, +1,2 a livello | serve solo alle due abilità |
| Scheggia di ghiaccio | a distanza, 3–4 × Intelligenza da Aqua, 1 strato di Gelo (18 s) | al terzo strato il seme mette Congelato |
| Sbuffo gelido | fino a 3 bersagli, 1–2 × Intelligenza da Aqua, 1 strato di Gelo; ricarica 4 turni | |
| Fatto di ghiaccio | immune a Gelo e Congelato | |
| Regge l'acqua e il freddo | −75% danno da Aqua | |
| Si scioglie al fuoco | +50% danno da Ignis | |
| Bottino | Ghiaccio duro 1–2 (valore 3); Nocciolo di brina 1 al 35% (valore 25) | |

**Prove.** Di 100 danni ne passano 25 da Aqua e 150 da Ignis; il Gelo non gli si attacca. Lo Sbuffo su quattro bersagli ne prende tre. Tre schegge a segno: Congelato, un turno perso, poi gli strati ripartono da zero.

| Scontro | Vita | Colpisce un PG | Danno a colpo | Round | Danno al gruppo | PG a terra |
|---|---|---|---|---|---|---|
| 3 grumi, liv. 20 | 220 | 71% | Scheggia 75–101, Sbuffo 23–49 | 7,2 | 984 su 5920 (17%) | 0 |
| 3 goblin esploratori, liv. 20 | 220 | 71% | 95–147 | 5,5 | 878 (15%) | 0 |
| 3 grumi, liv. 40 | 430 | 68% | Scheggia 145–195, Sbuffo 45–95 | 3,2 | 548 su 10720 (5%) | 0 |
| 3 goblin esploratori, liv. 40 | 420 | 68% | 183–283 | 3,2 | 645 (6%) | 0 |

**Caso limite.** Tre grumi tutti sullo stesso PG: in 6–7 round ha perso 3 turni. Non resta bloccato di continuo, ma quasi un turno su due.

**Cambiato dopo le prove.** Niente. Il suo attacco base resta più forte della Scheggia (circa 120 contro 88): se il Master usa solo quello, il Gelo non arriva.

## Bottino

Calcolato dal resoconto dello scontro, su 120 abbattuti per specie (tre giri da 40). Pelle di iena, Torba e Ghiaccio duro arrivano sempre. Gli altri: Molare di iena 56 volte (atteso 48), Cuoio di palude 43 (atteso 42), Nocciolo di brina 32 (atteso 42). Il Nocciolo è un po' sotto, ma ancora dentro il caso di 120 tiri.

## Che cosa non ho provato

- La fuga della iena e l'ordine delle mosse: il programma li usa solo quando un gruppo va a caccia (D706), non in uno scontro al tavolo. Nelle prove le mosse le sceglieva lo script, con lo stesso ordine.
- Che «Immobilizzato» impedisca di muoversi e schivare: è lo status del seme, ho visto solo che si applica e dura 12 s.
- Scontri con PG che usano abilità, cure e oggetti.
- I materiali nel crafting: hanno categoria e valore, nessuna proprietà.

## Difetto del programma (corretto il 28/12, scelte 6131–6132)

L'etichetta Non-morto non arriva allo scontro quando il mostro entra dal catalogo. `creature_da_righe` (`backend/app/portatore_motore.py:176-188`) costruisce il combattente senza `etichette`; le scrive solo `carica` (`:324-326`). Così la Mazza Benedetta non dà il suo +10% né contro l'Annegato (33,41 con o senza) né contro il Custode d'ossa del seme (44,55). Scrivendo l'etichetta a mano nello stato, il bonus c'è (36,75 e 49,00).

## Da confermare

1. **Iena più pericolosa del lupo**: circa il 25% di danno in più a parità di livello, e a volte un PG a terra. Alternativa: Sanguinamento a 0,5 × Forza.
2. **Annegato**: scontri lunghi una volta e mezza quelli del Custode. Alternativa: resistenza al 15%.
3. **Annegato, provocazione sicura**: chiunque lo colpisca, anche da lontano, è costretto su di lui per il turno dopo. Alternativa: probabilità 50%.
4. **Grumo, congelamento**: in tre sullo stesso PG gli tolgono quasi un turno su due. Alternativa: Gelo al 70% invece che a ogni colpo.
5. **Valori in denaro** dei sei materiali, in particolare Nocciolo di brina a 25 e Cuoio di palude a 14.
