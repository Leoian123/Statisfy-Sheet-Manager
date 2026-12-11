# Passo 7d — Le richieste sulle abilità e la potenza dei miracoli

Quarta parte del [piano del passo 7](PASSO7_PIANO.md). Applica [DECISIONI.md](../DECISIONI.md) D2, D13, D16, D27, D32, D41 e D59. Le scelte di costruzione sono le righe 400–426 di «Scelte tecniche».

## Cosa è stato migrato

**Nessuna revisione.** Le tabelle c'erano già: i quattro tipi di richiesta erano nell'elenco chiuso dal passo 2, la potenza `a`/`b` sul miracolo dal passo 7a, la richiesta di origine sulle particolarità dal passo 7b. Nessun valore dei personaggi cambia.

## Cosa fa ora il programma

- **Quattro tipi di richiesta di decisione**, tutti con lo stesso percorso: proposta → controllo con lo schema → decisione del Master → effetto. Il contenuto indica ogni entità per id: l'istanza, l'abilità, il dio, il PG, la categoria. Sono testo il nome e la descrizione di ciò che la richiesta propone di creare, il rapporto con il dio, i voti; sono chiavi di elenchi chiusi delle regole la natura del miracolo e «contro la volontà del dio» (precisato dopo l'audit: [AUDIT_7.md](AUDIT_7.md), A9).

  | Tipo | Chi la apre | Accettandola |
  |---|---|---|
  | Evoluzione | il giocatore, per una skill del suo PG che chiude un ciclo; il Master | nasce il ramo sotto la skill madre, al grado I. Se la skill proposta non era nel catalogo, nasce anche lì |
  | Variante | incantesimo: il giocatore o il Master. Miracolo: solo il Master. Skill: nessuno | la variante si aggiunge a come quel personaggio usa l'abilità |
  | Specializzazione | il programma, da solo, quando un'abilità arriva al grado X; oppure il Master | nasce la specializzazione, il ciclo si chiude, l'abilità riparte dal grado I |
  | Miracolo | il giocatore, per un suo PG (dal wizard della Forgia); il Master | il miracolo nasce nel catalogo e, se chiesto, il PG lo conosce al grado I |

- **Tre esiti per ogni richiesta**: accetta, accetta con modifiche, rifiuta. Finché non è accettata non esiste nulla. Se l'effetto non si può applicare, la richiesta resta aperta e non cambia niente.
- **Evoluzione (D2).**
  - Si propone solo alla chiusura di un ciclo: con la skill al grado X, oppure dopo, se quel ciclo non ha ancora il suo ramo.
  - Un ramo per ciclo. Per aprirne un secondo la skill madre ricomincia il ciclo e lo chiude di nuovo.
  - Alla stessa chiusura nascono sia il ramo (lo propone il giocatore) sia la specializzazione (la definisce il Master).
- **Specializzazione (D2, D32).**
  - La richiesta nasce senza contenuto: il Master la accetta «con modifiche» scrivendo che cosa aggiunge.
  - Il giocatore la vede e può scrivere nei messaggi come la vorrebbe. Non la propone.
- **Il vecchio «Definisci evoluzione» non c'è più** (D59): né il pulsante «Apri evoluzione» sulle skill vecchie, né le due richieste che nascevano al grado X di una skill scritta sulla scheda.
- **Potenza dei miracoli (D16, D27).**
  - Un effetto usa la potenza con una percentuale: `pct% × (a + b × Fede)`, 100% se non indicata. `a` e `b` sono del miracolo, nel catalogo.
  - La Fede è la statistica con il flag «fede» di chi lo invoca. Senza Fede la potenza è `a`.
  - Via il moltiplicatore `1 + Fede/100`, la Fede richiesta, il blocco «non è un chierico», il favore richiesto, il moltiplicatore del favore e «il dio nega il miracolo».
  - Un miracolo non usa il moltiplicatore magico o fisico di chi lo invoca: un effetto è una percentuale della potenza oppure un valore fisso.
  - I conteggi («Azione extra», «Reazione extra») non crescono più con la Fede.
  - Il Master può aumentare o diminuire la potenza dei miracoli di un personaggio con uno status (modificatore «potenza dei miracoli», valore in percentuale, anche negativo). È l'unico modo in cui il favore può contare.
  - Il tipo di danno di un miracolo è il dominio del suo dio (D41): non si sceglie.
- **La Forgia.**
  - Il wizard del miracolo chiede `a` e `b` al posto di Fede e favore richiesti. Mostra la potenza con Fede 0, 100, 500, 1000 e con la Fede del PG scelto.
  - Il costo può essere 0: nessun costo.
  - Scegliendo un modello per un miracolo arriva già convertito (vedi sotto) e riempie `a` e `b`.
  - Il wizard del giocatore manda una richiesta di tipo miracolo. Qualsiasi personaggio può chiederlo.
- **Sulla scheda** ogni miracolo mostra la sua potenza con la Fede del personaggio: «50 + 0,1 × Fede 120 = 62».
- **Nelle Richieste** una decisione mostra il contesto con i nomi (chi, quale abilità, a che grado, che cosa aggiunge) e i tre pulsanti. C'è il gruppo «Decisioni». Vale anche per le combinazioni di status, che finora non avevano una schermata per essere decise.

## Il modello della Forgia convertito (D27)

Regola: il primo valore del modello è il principale `V` → `a = V`, `b = V / 100`, effetto al 100%. Ogni altro valore `Vi` → percentuale `Vi / V`. Durate e conteggi restano fissi.

Esempio, modello «Cura» usato per un miracolo, efficacia 1, moltiplicatore magico 1, favore al livello richiesto:

| Fede | Prima: 15–30 × (1 + Fede/100) | Adesso: a = 22,5, b = 0,225 |
|---|---|---|
| 0 | da 15 a 30 (media 22,5) | 22,5 |
| 100 | da 30 a 60 (media 45) | 45 |
| 500 | da 90 a 180 (media 135) | 135 |
| 1000 | da 165 a 330 (media 247,5) | 247,5 |

Esempio con più valori (nei test): danno 200, Bruciatura 40 a turno, cura 80–120 → `a = 200`, `b = 2`; danno 100%, Bruciatura 20%, cura 50%. Con Fede 250: 700, 140, 350, come `× 3,5` di prima.

Che cosa non è più uguale, e perché:
- un intervallo o dei dadi diventano la loro media: il valore non oscilla più;
- il modello «incantesimo» valeva `× efficacia × moltiplicatore magico`: per un miracolo vale 22,5 e non cresce con il grado né con il moltiplicatore magico (D27: nessun moltiplicatore di chi invoca);
- il favore non moltiplica più.

## Cosa cambia al tavolo

L'elenco completo è in [SCHEMA.md](../SCHEMA.md) §12, punti 400–411. In breve:

1. **Evoluzioni, varianti, specializzazioni e miracoli dei giocatori passano dalle Richieste**, con accetta / accetta con modifiche / rifiuta.
2. **Quando un'abilità arriva al grado X ti arriva da sola la richiesta di specializzazione.**
3. **Il giocatore propone dalla scheda**: l'evoluzione di una skill, la variante di un incantesimo.
4. **I miracoli non hanno più requisiti** e la loro potenza è `a + b × Fede`.
5. **Il favore non conta più da solo**: se vuoi, dai uno status che alza o abbassa la potenza.
6. **Fino al passo 7c un miracolo del catalogo si vede ma non si usa in scontro** (come ogni abilità del catalogo). Il calcolo è pronto e provato nel motore.

## Verifica sui dati reali (25/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura alle 03:00, quando era alla revisione 0011.

- **Migrazione**, due copie: dalla 0011 e dal database com'era prima di ogni revisione. In tutti e due i casi fino alla `0014`, e `python -m migrations verifica` risponde «Tutto a posto».
- **Confronto delle risposte**, stesso copione dei passi 6a–7b. Prima = programma di prima (commit `65481fe`), dopo = programma nuovo, tutti e due alla `0014`. Su 835.337 valori confrontati le differenze sono 77, tutte volute:
  - 74: ogni modello della galleria porta in più la sua versione per un miracolo;
  - 1: la base nuova «Potenza del miracolo (a + b × Fede)»;
  - 1: il modificatore nuovo degli status «potenza dei miracoli»;
  - 1: il passo del wizard si chiama «Potenza e costo» invece di «Requisiti e costo».
- **Nei dati reali** non ci sono miracoli sulle schede (0), né nella libreria della Forgia (0), né richieste di evoluzione del vecchio flusso (0): nessun personaggio cambia.

## Prova nel browser

Su un database di prova, leggendo la pagina (il pannello non dava immagini: ho letto testi ed elementi).

- **Giocatore**, scheda di Kelvin → Abilità:
  - «Cura» aperta mostra la riga «Potenza»;
  - «Spada» al grado X → «Proponi l'evoluzione» → «Una skill nuova» → «Spada: Iaido» → «Proposta inviata»;
  - «Dardo Arcano» → «Proponi una variante» → l'editor ridotto si apre anche per il giocatore → un effetto → inviata.
- **Giocatore**, Richieste: vede la sua richiesta di miracolo con «Potenza 40 + 0,2 × Fede» e «Con la Fede di Kelvin: Fede 120 → 64»; vede la specializzazione di «Spada» fra le cose da leggere. Il wizard «Richiedi un miracolo» ha il passo «Potenza e costo».
- **Master**, Richieste, ognuna accettata con modifiche:
  - evoluzione: rinominata in «Spada: Battojutsu» → il ramo nasce con quel nome;
  - variante: aggiunto un secondo effetto → «Dardo Arcano» ha 1 variante;
  - specializzazione: senza effetti l'invio è rifiutato («almeno un effetto»); con un effetto → «Spada» grado I, un ciclo chiuso, 1 specializzazione;
  - miracolo: `a` da 40 a 60 → sulla scheda «Mano di Solaria»: «60 + 0,2 × Fede 120 = 84».
- Nessuno scroll orizzontale nella scheda a 1024 punti.

Non provati nel browser: il rifiuto e l'accettazione semplice (coperti dai test), il modulo di una combinazione di status, il wizard del miracolo passo per passo e i modelli convertiti nell'editor, l'editor del catalogo con la base «Potenza», la larghezza da telefono, un miracolo usato in scontro (arriva con il 7c).

## Test

- Backend: 766 test (751 di prima, meno i 4 del vecchio «Definisci evoluzione» che non esiste più, undici aggiornati, più 19 in `tests/test_passo7d.py`).
- Frontend: controllo dei tipi (`tsc -b`) senza errori, 99 test (92 di prima, uno aggiornato, più 7 in `tests/richiesteAbilita.test.ts`).

## Da collegare quando entra il passo 7c

Il passo 7c fa leggere a scontri e «Usa abilità» le abilità del catalogo. Due agganci, una riga ciascuno:

1. **La potenza nell'abilità passata al motore.** Il motore la legge da `ab["potenza"]` (`{a, b, fede}`). `pg_abilita.di` la dà già per ogni miracolo (chiave `potenza`), e `pg_abilita.potenza_di(db, istanza)` la calcola per una sola istanza. Senza, un effetto con base `potenza` vale 0 e il registro lo dice.
2. **La richiesta di specializzazione quando l'uso fa salire il grado.** Dopo aver cambiato il grado di un'istanza: `richieste_abilita.alla_chiusura(db, istanza)`. Non fa nulla se non è al grado X o se la richiesta c'è già.

## Rimane da fare

- **Due domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md): quale dio concede «Cura» (passo 7a, ancora aperta) e se il grado di un miracolo deve contare nella potenza (passo 7d).
- **Il miracolo «Cura» di partenza** nasce da solo appena si scrive la chiave del suo dio in `abilita.SEED_MIRACOLI`. Nei database esistenti lo scriverà una revisione con gli stessi valori.
- **I modificatori veri sulla potenza** (`imposta`, `somma`, `aumenta` da passive e titoli) arrivano con il passo 8. Oggi c'è solo lo status.
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 7d».
