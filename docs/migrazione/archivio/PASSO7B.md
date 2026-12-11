# Passo 7b — Le abilità dei personaggi

Seconda parte del [piano del passo 7](PASSO7_PIANO.md). Applica [DECISIONI.md](../DECISIONI.md) D1, D2, D10, D11, D13, D20, D32 e D59. Le scelte di costruzione sono le righe 213–233 di «Scelte tecniche».

## Cosa è stato migrato

Revisione `0014`. Nessun valore dei personaggi cambia: nascono due tabelle vuote.

- **L'istanza**: «questo personaggio conosce quella abilità del catalogo».
  - Indica l'abilità con il suo riferimento, mai con il nome. Non ha né nome né meccanica: si leggono dal catalogo.
  - Ha solo i dati suoi: grado, percentuale, cicli chiusi, quante volte è stata usata, quando l'ha imparata.
  - La conosce un PG oppure un PNG. Una sola volta per ciascuno.
  - Un ramo («Spada: Iaido») sta sotto la skill da cui nasce. Il database garantisce che i due siano dello stesso personaggio.
- **Le particolarità**: ciò che un personaggio ha di suo su un'abilità.
  - Variante oppure specializzazione (D32).
  - Di ognuna: che cosa aggiunge, chi l'ha concessa, a che grado e in quale ciclo è nata, e per i miracoli una nota sul dio.
- **Le abilità scritte sulle schede non si toccano** (D59): le 139 di oggi restano dove sono, e non diventano istanze.

## Cosa fa ora il programma

- **Sulla scheda c'è la sezione «Abilità».**
  - Mostra l'albero: ogni skill con i suoi rami sotto. Di ognuna grado, percentuale, cicli chiusi, varianti e specializzazioni.
  - Righe compatte. Passando sopra si legge il dettaglio, con un clic si apre la riga.
  - La vedono il Master e il proprietario. C'è anche sulla plancia di gioco e, per i PNG, in Mondo → PNG.
- **Il Master dà un'abilità dal catalogo.**
  - La cerca per nome, tipo o categoria. Sceglie il grado di partenza: I se non lo indica.
  - La toglie. Ne corregge grado, percentuale e cicli chiusi.
  - Apre un ramo: sceglie fra le skill del catalogo che derivano da quella.
  - Aggiunge una variante o una specializzazione, con l'editor delle meccaniche ridotto a ciò che si può aggiungere.
- **L'abilità effettiva si calcola ogni volta.**
  - È la meccanica del catalogo più ciò che aggiungono le varianti del personaggio.
  - Le specializzazioni stanno accanto, ognuna una passiva.
  - Non si salva: se la definizione cambia nel catalogo, cambia subito per tutti quelli che la conoscono.
- **Le regole che il programma fa rispettare**, ognuna con un test:
  - una skill non ha varianti;
  - una specializzazione nasce solo al grado X dell'abilità (10 se non indicato), e chiude il ciclo: i cicli chiusi crescono di uno e l'abilità riparte dal grado I;
  - la variante di un miracolo la concede solo un Master;
  - una particolarità aggiunge e basta: se indica costo, ricarica, durata o un altro campo della base, viene rifiutata;
  - un ramo si dà solo a chi conosce la skill madre, e la sua definizione deriva da quella della madre;
  - il catalogo non lascia cambiare «deriva da» a una skill che qualcuno conosce.
- **La Forgia assegna dal catalogo.**
  - «Assegna a un PG» dà al personaggio la definizione che la Forgia ha già scritto nel catalogo.
  - Sulla scheda non si scrive più nessuna copia. Vale anche per un incantesimo approvato da una richiesta.
  - Una voce della libreria salvata prima del catalogo ci entra quando la assegni.
- **Le abilità vecchie restano leggibili.**
  - Le quattro sezioni della scheda sono segnate «vecchie» e non hanno più il pulsante «Modifica».
  - Scontri e «Usa abilità» le usano ancora, come prima.

## Cosa cambia al tavolo

L'elenco completo è in [SCHEMA.md](../SCHEMA.md) §12, punti 63–73. In breve:

1. **C'è una sezione nuova sulla scheda, «Abilità»**, con le abilità del catalogo che il personaggio conosce.
2. **Ciò che assegni dalla Forgia va lì**, e non più fra le skill della scheda.
3. **Fino al passo 7c un'abilità del catalogo si vede ma non si usa.** Scontri e «Usa abilità» leggono ancora le abilità vecchie. Prima di questo passo un'abilità assegnata dalla Forgia era subito usabile.
4. **Le abilità vecchie dalla scheda non si modificano più.** Si usano ancora.
5. **Un'abilità vecchia con lo stesso nome non blocca più** la Forgia né una richiesta di incantesimo.

## Verifica sui dati reali (25/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura alle 02:10, quando era alla revisione 0011.

- **Migrazione**, due copie: dalla 0011 e dal database com'era prima di ogni revisione. In tutti e due i casi fino alla `0014`, e `python -m migrations verifica` risponde «Tutto a posto».
- **Confronto delle risposte**, stesso copione dei passi 6a–7a (schede, Forgia, simulatore, uso di abilità, uno scontro via API, i 74 modelli e un copione nel motore). Prima = programma del passo 7a alla `0013`, dopo = programma nuovo alla `0014`. Su 835.337 valori confrontati la sola differenza è l'elenco nuovo `abilita`, vuoto, sulle 22 schede lette.
- **Le differenze volute**, su un'altra copia:

  | Passo | Risultato |
  |---|---|
  | Abilità sulle schede prima e dopo | 93 skill e 46 attive, identiche; nessuna è diventata un'istanza |
  | «Dardo Arcano» dato a Kelvin (grado I) e a Eric (grado III) | due istanze, la stessa definizione |
  | Dato a Kelvin una seconda volta | rifiuto: «Kelvin conosce già…» |
  | Variante di Kelvin che applica Veleno | Kelvin: «…Infligge 2d6 Vis a un nemico. Applica Veleno a un nemico per 2 turni.» Eric: solo la base |
  | Variante che indica un costo | rifiuto: «Una particolarità aggiunge alla base e non la riscrive (D1): non può indicare i costi…» |
  | Specializzazione al grado I | rifiuto: «…nasce solo alla chiusura di un ciclo: … è al grado 1, il ciclo si chiude al grado 10.» |
  | Specializzazione al grado X | nata al grado 10, ciclo 1; cicli chiusi 1, grado I, 0% |
  | «Spada: Iaido» a chi non conosce «Spada» | rifiuto: «…Kelvin deve prima conoscere «Spada»» |
  | «Spada» e poi «Spada: Iaido» | il ramo sta sotto la skill; avviso: la madre non ha chiuso un ciclo |
  | Variante su una skill | rifiuto: «Una skill non ha varianti…» |
  | Togliere «Spada» con un ramo | rifiuto finché non si conferma di togliere anche il ramo |
  | «Spada» a un PNG (Marta la Locandiera), grado VI | la conosce |
  | Il proprietario apre la scheda di Kelvin | riceve le stesse abilità del Master |
  | Un giocatore prova a darsi un'abilità | rifiuto: «Operazione riservata al Master.» |

  Nella libreria reale della Forgia non ci sono skill, incantesimi o miracoli: l'assegnazione dalla Forgia è provata dai test.

## Prova nel browser

Su un database di prova, come Master, leggendo la pagina (le immagini della finestra non erano disponibili: ho letto testi e misure).

- Scheda di Kelvin: c'è la sezione «Abilità», prima delle quattro vecchie.
- «+ Dai un'abilità»: l'elenco del catalogo, con «Spada: Iaido» non selezionabile e la nota «ramo di Spada: prima serve quella».
- Dato «Spada» al grado X: la riga compare e si apre da sola.
- «Apri un ramo» → «Spada: Iaido»: compare sotto «Spada», rientrata.
- «+ Specializzazione»: la finestra mostra solo etichette ed effetti. Salvata: «Spada» passa a grado I, un ciclo chiuso, una specializzazione.
- «Skill (vecchie)»: c'è la nota «Abilità vecchie…» e manca il pulsante «Modifica».
- Plancia di gioco: c'è il riquadro «Abilità» con le due righe.
- A 375 punti di larghezza non c'è scroll orizzontale.

Non provati nel browser: varianti, correggere grado e percentuale, togliere, il riquadro dei PNG (il database di prova non ha PNG nati dai preset), l'assegnazione dalla Forgia. Sono coperti dai test del server.

## Test

- Backend: 730 test (712 di prima, tredici aggiornati, più 18 in `tests/test_passo7b.py`).
- Frontend: controllo dei tipi senza errori, 83 test (75 di prima più 8 in `tests/pgAbilita.test.ts`).

## Rimane da fare

- **Due domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 7b»: se chiuso un ciclo l'abilità riparte dal grado I, e se un ramo richiede un ciclo chiuso. La seconda è chiusa: risponde D2, applicata dal passo 7d.
- **Usare le abilità del catalogo** in scontro e da «Usa abilità» (passo 7c). Fino ad allora si usano solo quelle vecchie.
- **Le tre letture del grado** (complessivo, del nodo, padronanza) e il paradigma scelto all'uso (passo 7c).
- **Le richieste** di evoluzione, variante, specializzazione e miracolo (passo 7d). Useranno le funzioni di questo passo; oggi il Master fa tutto direttamente.
- **Le specializzazioni non agiscono ancora sui numeri**: arrivano con i modificatori (passo 8).
- **L'abilità di classe di un PG appena creato** è ancora scritta sulla scheda alla vecchia maniera.
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 7b».
