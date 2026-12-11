# Passo 6c-3 — Le risposte D55, D56 e D57 applicate al codice: chi tocca gli status, riposo, morire di nuovo

Applica [DECISIONI.md](../DECISIONI.md) D55, D56 e D57. Le scelte di costruzione sono le righe 174–193 di «Scelte tecniche». Completa il [passo 6c-2](PASSO6C2.md).

## Cosa è stato migrato

Revisione `0012`. Nessun valore dei personaggi cambia.

- **Status addosso**: tre campi in più, l'origine (D55).
  - Come è arrivato: «a mano» dal Master, «da un'abilità», «dal programma».
  - Il nome dell'abilità usata. È un testo solo finché le abilità non sono voci del catalogo (passo 7).
  - Il PG che l'ha usata.
- **Contesti**: nasce «Riposo» (D56), riconosciuto da un'etichetta interna e non dal nome. Porta la durata proposta: 8 ore.
- **Rigenerazione nel riposo**: una regola per ogni risorsa che esiste (HP, MP, SP, KI): un ottavo del massimo ogni ora. In 8 ore tutto torna pieno.
- **Etichetta interna nuova per gli status**: «tolto dal riposo» (D56). Nessuno status di partenza la riceve.
- **«Debolezza post-mortem»** non ha più il limite di uno stack (D57). «Slancio di rinascita» resta com'è.

Durata proposta e ritmo del riposo sono valori provvisori: si cambiano nei dati.

## Cosa fa ora il programma

- **D55 — chi tocca gli status.**
  - Dare, togliere e modificare uno status a mano è solo del Master, per qualsiasi portatore. Era già così dal passo 6b: ora lo verificano i test, chiamando il server come giocatore.
  - Un giocatore cambia gli status solo usando le abilità del proprio PG, dalla scheda o in uno scontro, anche su altri.
  - Ciò che l'abilità applica o toglie è scritto nella sua meccanica. La richiesta ha solo l'abilità, il bersaglio e i tiri: un campo in più è rifiutato.
  - Ogni status addosso ricorda da dove viene. Sulla plancia si legge passando sopra allo status.
- **D56 — riposo del gruppo.**
  - Chiede quanto dura (proposto: 8 ore) e fa passare quel tempo nel contesto «Riposo», con la stessa operazione di «Il tempo passa».
  - Ne derivano senza altro codice: la rigenerazione, le durate degli status che scalano e scadono, i veleni e le cure a turno, le ricariche.
  - Poi toglie gli status con l'etichetta «tolto dal riposo». Gli altri restano.
  - Non riporta più le risorse al massimo per conto suo e non azzera più le ricariche.
  - «Al massimo», sulla scheda di un PG nella plancia del Master, resta una correzione a mano: non è un riposo.
- **D57 — morire di nuovo.**
  - Il malus si somma: due morti nell'ora sono due stack. L'ora riparte dall'ultima morte per tutti gli stack.
  - Il messaggio della morte lo dice: «−10% a tutte le statistiche (×2) per 1 ora».
  - Il bonus EXP resta uno solo e si rinnova.

## Cosa cambia al tavolo

L'elenco completo, con i numeri di Kelvin, è in [SCHEMA.md](../SCHEMA.md) §12, punti 51–57. In breve:

1. **«Riposo del gruppo» chiede una durata.** Con 8 ore dà ciò che dava prima; con meno, meno.
2. **Il riposo fa agire e scadere gli status**, e non li toglie se non lo dice lo status.
3. **Le ricariche non si azzerano con il riposo**: scalano con il tempo.
4. **«Al massimo» non lascia più una riga nel registro** e non è un riposo.
5. **Due morti nell'ora danno due volte il malus.**
6. **Ogni status dice da dove viene.**

Per i giocatori i permessi non cambiano.

## Verifica sui dati reali (25/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura alle 00:32, quando era alla revisione 0011.

- **Migrazione**, tre copie: dalla 0011, dalla 0010 e dal database com'era prima di ogni revisione. In tutti e tre i casi fino alla `0012`, e `python -m migrations verifica` risponde «Tutto a posto».
- **Confronto delle risposte**, stesso copione dei passi 6a–6c-2 (schede, Forgia, simulatore, uso di abilità, uno scontro via API, i 74 modelli e un copione nel motore). Prima = programma di prima alla `0011`, dopo = programma nuovo alla `0012`. Le differenze sono solo queste:

  | Differenza | Quante | Decisione |
  |---|---|---|
  | status nello stato di uno scontro: in più il nome dell'abilità da cui nasce | 735 | D55 |
  | status sulla scheda: in più i quattro campi dell'origine | 108 | D55 |
  | «Debolezza post-mortem» senza il limite di uno stack, nell'elenco dell'editor delle meccaniche | 1 | D57 |

  Nessun'altra differenza: danni, tiri, risorse, registri, ordine dei turni, simulatore, schede dei personaggi sono identici.
- **Le differenze volute**, su un'altra copia, con Kelvin (massimi: 2.890 HP, 910 MP, 3.360 SP):

  | Passo | Risultato |
  |---|---|
  | Un'ora di riposo da 100 HP, 0 MP, 0 SP, con Veleno 25 (3 turni), Marchio perenne, Stordito di 2 ore | +361,25 HP, +113,75 MP, +420 SP; Veleno −82,5 e terminato; restano Marchio e Stordito (1 ora) |
  | Riposo senza indicare la durata, tutto il gruppo | 8 ore; gli 8 PG al massimo; lo Stordito è terminato, il Marchio resta |
  | Il giocatore di Kelvin chiama applica (sul suo PG e su Eric), modifica e rimuovi | quattro rifiuti: «Operazione riservata al Master.» |
  | Lo stesso giocatore usa un'abilità con un campo «durata» in più; usa un'abilità con il PG di Eric | rifiutata; «Personaggio non trovato.» |
  | Usa «T-Tossina» di Kelvin su Eric | Eric ha Veleno, 3 turni: da un'abilità, «T-Tossina», usata da Kelvin |
  | Tre morti di Kelvin, la seconda venti minuti dopo la prima | malus ×1, ×2, ×3, ogni volta 1 ora; bonus sempre uno, 30 minuti; origine «dal programma» |

- **Il database reale non è più alla 0010.** Mentre il passo era in corso, un server del programma avviato sul database reale lo ha portato alla 0011 (00:30) e poi alla 0012 (00:42) con una bozza di questa revisione. Non sono stati i comandi di questo passo, che hanno lavorato solo su copie. I dettagli e le due copie datate sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 6c-3», punto 1. Poi ripristinato alla 0011 dalla copia di prima della bozza, con l'ok dell'autore.

## Prova nel browser

Su un database di prova, come Master, guardando la pagina:

- «☾ Riposo del gruppo» apre una riga: «Quanto riposa il gruppo?», il numero già a 8, l'unità «ore», «Riposa» e «Annulla».
- Con 1 ora: Kelvin passa da 2.410 a 2.771 HP. Il messaggio dice «Riposo di 1 ora: Kelvin, Eric, Corax, Deniel, Connor, Dante. Non al massimo: Kelvin (HP 2771, MP 753, SP 3320).»
- «Al massimo» sulla scheda di Kelvin: 2.890 / 2.890, nessun errore.

Non provati nel browser: il testo dell'origine passando sopra a uno status e il messaggio della morte con «×2». Sono coperti dai test.

## Test

- Backend: 693 test (682 di prima, una decina aggiornati, più 11 in `tests/test_passo6c3.py`).
- Frontend: controllo dei tipi senza errori, 69 test (66 di prima più 3 su durata del riposo, messaggio e origine).

## Rimane da fare

- **Una domanda sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 6c-3»: se anche il bonus EXP della morte si somma.
- **Decidere cosa fare del database reale** (DA_RIVEDERE, passo 6c-3, punto 1).
- **Il nome dell'abilità nell'origine diventa un riferimento** quando le abilità sono voci (passo 7).
- **Nessuno status ha ancora l'etichetta «tolto dal riposo»**: la riceverà il primo che ne ha bisogno, dall'editor del catalogo quando ci sarà.
- **Schermata per le regole di rigenerazione** (anche quelle del riposo) e per la durata proposta.
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 6c-3».
