# Riepilogo del 4 dicembre

Quello che ho fatto mentre eri via e quello che resta a te. Tutto è committato in locale: non ho fatto nessun push e non ho toccato il database vero.

## Fatto

| Commit | Che cosa |
|---|---|
| `38d0db0` | Il backlash come dati. Probabilità e gravità vengono dagli stessi punti di rischio. Pesi e soglie sono regole, i fattori della situazione sono modificatori di status e passive. Si tira un d100 al lancio, e ogni fascia è uno status (D391, revisione 0095). |
| `7f9ba1f` | Il regolamento della magia riscritto. Contiene la composizione libera, il livello richiesto e lo scarto, la teoria al Grado X, l'astrazione come contratto, la memoria dei progenitori solo attraverso lo studio, l'apoteosi. Ho tolto gli elenchi di incantesimi del 2022, gli echi e le coscienze dei progenitori, il blocco «Tools per Claude» con il d20 e le fasce di personalità. Progressione e Glossario sono allineati (D392–D394). |
| `547a77b` | Un incantesimo può avere quante sfere vuoi. Lo status Apoteosi porta il rischio di backlash a 0. Il rischio scritto nella meccanica entra nei punti del backlash (revisione 0096). |
| `bd760ca` | Lo stato del prodotto aggiornato. |
| `71da5bb` | Le correzioni dei bug trovati nelle prove al tavolo: 7 corretti, 1 era la documentazione, 1 aspetta una tua scelta. Suite completa: 1709 test passati. |

Rapporti scritti, non committati:
- [TRIZ sul progetto](TRIZ%20sul%20progetto.md): 10 contraddizioni in ciò che esiste, il Risultato Finale Ideale, una classifica di ottimizzazioni e 6 domande per te.
- [Prove al tavolo](Prove%20al%20tavolo/): Magia, Serata, Crescita. Tre agenti hanno giocato sull'API vera, con un database nuovo.

Il database vero è alla revisione 0094. Al prossimo avvio del server passerà da solo alla 0095 e alla 0096, con la sua copia di sicurezza.

## Le domande per te, in ordine di peso

### Magia: che cosa le prove hanno fatto emergere
1. **Il Mana si paga sul livello richiesto o sul grado?** Oggi la bomba termobarica del Grado I costa 840 Mana (livello 7). Un mago con 300 Mana non riesce nemmeno a tentarla: il canone «posso crearla al livello 1 e rischio il backlash» si ferma prima del backlash. Si può:
   - pagare il livello richiesto, che è l'ambizione e quindi costa cara;
   - pagare il grado, cioè l'energia mossa davvero;
   - pagare qualcosa in mezzo.
2. **Che cosa fa l'incantesimo quando il backlash avviene?** Oggi colpisce comunque per intero. Si può:
   - fallire;
   - ridursi;
   - farlo decidere alla fascia.
3. **Le fasce non hanno effetti meccanici.** Con «Backlash maggiore» i punti vita restano pieni. Va dato loro un effetto minimo di partenza (danno, malus) come dato modificabile?
4. **Apoteosi con altri fattori.** Le somme si applicano dopo l'«imposta 0» (D17), quindi con l'Apoteosi e «Concentrazione spezzata» il backlash resta al 30%, e nella prova è avvenuto davvero. Il backlash deve essere impossibile in ogni caso?
5. **La teoria nel programma (D392 contro D112).** Una specializzazione oggi concede solo una passiva o un'attiva, senza gradi: una teoria con i gradi nasce solo come evoluzione, con due richieste. Chi lancia passando dalla teoria al Grado I va in overcast. Che cos'è una teoria nel programma: un nodo con i suoi gradi, concesso dalla specializzazione?
6. **Improvvisare senza lasciare un'abilità.** Oggi l'unica strada è la richiesta, e il risultato è permanente: anche l'origine «improvvisato» diventa una skill. Per le tre scene (combattimento, studio, imitazione) mancano tre pezzi:
   - un uso senza definizione, con sfere, livello e meccanica dati al momento;
   - una fusione di incantesimi noti;
   - un dato «visto» da citare per imitare.
7. **L'imitazione per nome.** Una proposta con lo stesso nome di un incantesimo esistente lo riusa in silenzio (D1), e così il giocatore riceve la definizione del nemico.
8. **I quattro punti aperti di D391:**
   - la protezione: −1 fisso o scalata sull'intensità;
   - la durata delle fasce;
   - la correzione del Master: deve mettere o togliere da sola lo status;
   - le reazioni: devono tirare il backlash.

### Canone
9. **Risonanza emotiva delle sfere.** Il documento dice che Ignis rende passionali, Aqua protettivi, e così via. È il carattere della sfera (resta) o la personalità del progenitore (va tolta)?
10. **Nomi doppi:**
    - Tempio di Morwyn o di Malachar;
    - Cratere o Cripta di Igna;
    - «Dardo Magico» (classe e codice) o «Dardo arcano» (canone).
11. **Il Mago di partenza** non ha né il Dardo né una sfera, anche se la classe li promette. Diamo Vis al Grado I con il Dardo e il Grimorio Basilare?
12. **La riduzione del danno con più sfere** (×0,85 e ×0,75) è nel documento come proposta, ma non è nel codice. La adottiamo o la togliamo? E il «nucleo magico», che oggi non è definito da nessuna parte?

### Tavolo e tempo
13. **Il tempo asincrono.** La prova della serata conferma il pezzo che manca: l'app non registra il presente di un singolo PG. Se un PG va avanti da solo e agisce su un PNG, quel PNG resta nel futuro per tutti. È la radice che conoscevi già: R-2 resta in pausa.
14. **Dalla serata:**
    - un tavolo che sa chi è presente (il riposo «del gruppo» ha fatto riposare 6 PG assenti);
    - un contenuto di partenza giocabile (le classi promettono abilità che non danno, il bestiario del seed è vuoto);
    - la chiusura dello scontro con EXP e bottino come dati.

### TRIZ: le 6 domande sono in fondo al rapporto
Riguardano:
- le derivate come catalogo;
- le rarità come catalogo;
- se togliere `mock.ts` e `dev:mock`;
- quando comprimere le revisioni;
- una tabella `portatore` unica;
- i documenti generati.

Le due ottimizzazioni che farei per prime, se mi dai il via:
- spostare nella tabella delle regole le costanti di mana, tempo di lancio e ricarica;
- togliere `mock.ts`.

## Bug delle prove: com'è finita

1. **Corretto.** Se accetti un incantesimo cambiando il livello, costo, tempo di lancio, ricarica e stima del backlash si rifanno sul livello nuovo. Il costo o la ricarica che scrivi tu restano i tuoi.
2. **Corretto.** Le righe «Paradigma» e «Overcast» del registro seguono la visione delle abilità di chi le legge.
3. **Corretto.** Se togli l'overcast, «avvenuto» si rilegge dallo stesso tiro. Lo status della fascia resta com'è (scelta 5115).
4. **Corretto.** Con lo scarto l'efficacia scende al grado più basso fra le sfere, minimo 1, e il registro lo dice. Il costo in Mana non cambia: è la domanda 1.
5. **Corretto, ma ho dovuto scegliere.** Una cura su un alleato a terra ora viene rifiutata invece di finire su chi la lancia: nel motore chi è a terra si raggiunge solo con «resuscita». **Domanda:** una cura deve poter raggiungere un alleato a terra?
6. **Era la documentazione.** D230 ha superato la vecchia regola: avviare uno scontro non azzera le ricariche. Ho corretto API.md.
7. **Non corretto, serve una tua scelta.** Le abilità della specie arrivano agli esemplari solo in lettura (D346, scelta 4325): il motore non le carica. Per farle funzionare in scontro bisogna decidere:
   - come si indica nel motore un'abilità senza istanza;
   - dove vive la sua ricarica (serve una revisione);
   - se l'uso si registra;
   - se contano anche le abilità proprie dell'esemplare.
8. **Corretto.** Una statistica che una fonte dà (per esempio la Fede del dio) nasce sulla scheda a zero, e la fonte conta da subito. Vale per ogni fonte.
9. **Corretto.** C'è una rotta nuova, `GET /api/routine/contesti`, per ogni utente.

## Le tue risposte (4 dicembre, sera)

**Magia**
1. **Mana:** si paga sul grado, cioè sull'energia mossa davvero (il grado più basso fra le sfere). La bomba del Grado I costa come un livello 1.
2. **Effetto quando il backlash avviene:** lo decide la fascia, come dato sul suo status. Partenza: con il Minore l'incantesimo parte, con il Moderato parte ridotto o rimbalza, dal Maggiore in su fallisce.
3. **Fasce:** ognuna ha un effetto minimo di partenza (mana, danno al mago, malus, cicatrice, a terra), come modificatori modificabili.
4. **Apoteosi:** il backlash è impossibile in ogni caso. Serve un'operazione «tetto» dei modificatori che vinca sulle somme, senza casi speciali.
5. **Teoria:** è un nodo con i suoi gradi I–X, concesso dalla specializzazione al X in una richiesta sola. Chi lancia dalla teoria vale almeno il grado della sfera madre più i gradi della teoria.
6. **Improvvisare:** si costruiscono tutti e quattro i pezzi:
   - l'uso senza definizione;
   - la fusione di incantesimi noti;
   - il «visto» come dato;
   - il consolidamento successivo (pratica o slot del grimorio).
7. **Stesso nome:** nasce una variante collegata all'originale, e il Master vede il confronto.
8. **I quattro punti di D391:**
   - la protezione scala con l'intensità;
   - le durate delle fasce vanno bene;
   - una correzione del Master sistema anche lo status;
   - le reazioni tirano il backlash.

**Canone**

9. **Risonanza emotiva:** è il carattere della sfera, non la personalità del progenitore. Si riscrive così.
10. **Nomi:**
    - il Tempio di Morwyn e il Tempio di Malachar (Piano Infernale) sono due luoghi diversi;
    - il Cratere e la Cripta di Igna esistono entrambi;
    - il nome resta **Dardo arcano** (cambiano classe, seme e codice).

**Classe Mago**

11. **Creazione:** la classe Mago concede Vis al Grado I, il Dardo arcano e il Grimorio Basilare (Dardo + 2 slot).

**Danno e nucleo**

12. **Riduzione con più sfere:** si toglie.
    **Nucleo magico:** diventa un'abilità con i suoi gradi, che i talenti affini concedono o potenziano.

**Tempo e tavolo**

13. **Tempo asincrono:** si apre lo studio (prima il modello e le domande, niente codice).
14. **Tavolo:** si costruiscono tutti e quattro i pezzi:
    - chi è presente;
    - il contenuto di partenza giocabile;
    - la chiusura dello scontro con EXP e bottino;
    - il racconto della sessione.

**Extra**
- **Cura su un alleato a terra:** lo cura e lo rialza. Contratto futuro: le skill di rianimazione annullano il conto alla rovescia dopo la morte e riportano nello scontro.
- **Esemplari:** usano in scontro le abilità della loro specie, con ricariche e usi registrati sull'esemplare.

**TRIZ**
- Approvato tutto:
  - le derivate nel catalogo;
  - le costanti nelle regole;
  - via `mock.ts`;
  - le rarità come catalogo;
  - il seme come catalogo JSON.
- **Prima dell'hosting:** una revisione unica e la tabella `portatore` unica.
