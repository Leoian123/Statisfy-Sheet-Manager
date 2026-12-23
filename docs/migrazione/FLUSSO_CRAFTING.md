# Flusso del crafting: che cosa è sopravvissuto alla discussione (23/12)

Stato: **bozza per l'autore**. Nessuna decisione è registrata e nessun codice è scritto.
Prende il posto della proposta di [STUDIO_CRAFTING.md](STUDIO_CRAFTING.md) (§3, §5 e §6). Di quello studio restano
validi l'inventario di ciò che c'è già (§1) e la regola del costo (§4).

Ogni regola porta un segno:

- **[A]** l'ha detta l'autore;
- **[I]** è un'ipotesi di chi assiste: non è confermata, anche se nessuno l'ha contestata.

**In breve.** Chi crea dice che cosa l'oggetto deve saper fare. Ogni promessa è un problema da risolvere con
un'abilità e con del tempo. I tiri dicono quanto bene è fatto; maestria, statistica e materiale dicono quanto è potente.

---

## 1. Il flusso

```mermaid
flowchart TD
    A[Che cosa voglio creare?] --> B{Conosco la ricetta?}
    B -- sì, premo il bottone --> C[Passa il tempo, i materiali spariscono]
    C --> D[Oggetto della ricetta, qualità base. Riesce sempre]
    B -- sì, lo faccio a mano --> G
    B -- no, lo invento --> E[Scrivo le promesse e scelgo i materiali]
    E --> F[Il Master approva: difficoltà e abilità ammesse]
    F --> G[Scelgo una promessa e quanto lavorare]
    G --> H[Il programma tira: ogni passaggio dà o toglie punti]
    H --> I{Come va?}
    I -- promessa rovinata --> J[Materiali nuovi, si riparte da zero]
    J --> G
    I -- voglio di più --> K{Ho ancora forze?}
    K -- sì --> G
    K -- no --> L[Riposo, oppure insisto da stanco]
    L --> G
    I -- mi fermo --> M[Qualità e potenza, il Master conferma la rarità]
    M --> N[Oggetto, con i suoi pregi e i suoi difetti]
    N -- era un'invenzione riuscita --> O[Diventa una mia ricetta]
```

## 2. I passi, uno per uno

### Passo 1. Scegliere la strada

| Strada | Quando | Risultato |
|---|---|---|
| **Bottone** | conosco la ricetta | riesce sempre **[A]**, a qualità base **[I]** |
| **A mano, con ricetta** | conosco la ricetta e voglio di più | migliore, o almeno più expertise **[A]**; mai sotto la base **[I]** |
| **Invenzione** | non c'è ricetta | può fallire **[I]** |

Una ricetta è una richiesta di crafting già accettata: rispettati materiali e passi, l'esito è positivo **[A]**.

### Passo 2. Progettare (solo per un'invenzione)

- Il giocatore compone il lavoro: quali passaggi e quanti li decide lui **[A]**.
- Scrive le **promesse**, cioè che cosa l'oggetto deve saper fare. Ogni promessa è un problema da risolvere. Ciò che
  non promette, l'oggetto non ce l'ha **[I]**. È la difesa contro chi vende fumo: promettere costa lavoro, tacere costa
  una mancanza.
- Per ogni promessa indica l'abilità e la statistica che usa. Problemi diversi chiedono competenze diverse **[A]**:
  battere usa Forza, incastonare Destrezza, calcolare Intelligenza **[I]**.
- Le promesse sono libere, non un elenco, così non escono sempre le solite spade **[I]**. Il Master le traduce in
  abilità dell'oggetto con i pezzi che esistono già (D119).

### Passo 3. L'approvazione del Master

- È una richiesta, come per un incantesimo improvvisato (D13, D543) **[I]**. Non blocca il gioco.
- Il Master dà la **difficoltà** di ogni promessa e dice quali abilità sono ammesse **[I]**.
- Se manca qualcosa può aggiungerlo, fare una domanda, o tenerlo per dopo: la porta che un giorno non chiude più **[I]**.
- Non serve un LLM: il programma confronta scelte e dati, non legge il racconto **[I]**.

### Passo 4. Lavorare

- Ogni passaggio costa tempo **[A]**, e il programma ne tira più d'uno con un gesto solo **[I]**.
- Un passaggio riuscito dà 1, 2 o 3 punti alla promessa; uno mancato ne **toglie** **[A]** altrettanti **[I]**.
- Il tiro contiene una parte di caso che va da −x a +x e che la maestria riduce, fino a farne solo un bonus **[A]**. Il
  principiante può avere fortuna; il maestro non ne ha bisogno.
- Conta l'abilità principale, con piccoli bonus dalle ausiliarie; la formula può essere cambiata da altre fonti
  (talenti, status, luoghi) **[A]**. Un'ausiliaria vale solo dove c'entra, e tutte insieme non superano mai la
  principale **[I]**: altrimenti un maestro XXX di Forgia batterebbe un orafo al suo primo anello.
- Se una promessa scende troppo è **rovinata**: materiali nuovi e si riparte **[I]**.

### Passo 5. Stancarsi

- La Vitalità dice quanti passaggi si reggono in un giorno; l'artigiano combatte la stanchezza oltre al tempo **[A]**.
- Oltre il limite si può insistere, con un malus che si somma **[I]**. La stanchezza è uno status che il riposo toglie
  (D56) **[I]**.

### Passo 6. L'oggetto finito

> **Potenza = maestria × statistica × materiale × qualità**

- Le statistiche contano senza tetto, anche oltre 1000: non dicono *se* ci riesci, ma *quanto lo fai meglio degli
  altri* **[A]**. Moltiplicarle per la maestria è **[I]**, sul modello dei miracoli (D67).
- La **qualità** viene dai punti ed è quella della promessa riuscita peggio **[I]**. Anche la potenza parte dalla
  promessa più debole **[I]**.
- La potenza propone una **rarità**, sulla scala che il gioco usa già per il valore degli oggetti; il Master conferma
  (D10) **[I]**.
- Il danno segue la potenza, così gli oggetti scalano **[A]** nel principio, **[I]** nella formula.
- Una promessa rimasta aperta è un **difetto**. «La spada si spezza, perché?» ha una risposta, e risolverlo è un nuovo
  lavoro, anche di un altro artigiano **[I]**, a partire dall'idea dell'autore di ragionare per problemi e soluzioni.

### Passo 7. Dopo

- L'invenzione riuscita diventa una ricetta di chi l'ha creata **[I]**.
- Il costo dell'oggetto è quello dei materiali più il lavoro pagato ad altri ([studio](STUDIO_CRAFTING.md) §4) **[I]**.
- Il programma mostra il guadagno per giorno di lavoro: otto mesi su una spada devono ripagarsi **[A]** nella domanda,
  **[I]** nel modo.

## 3. Che cosa regge tutto

- **Una regola sola per ogni mestiere [A].** «Craft» è l'azione padre, Forgiare e Cucinare i figli **[A]**; i figli sono
  voci del catalogo, non codice **[I]**.
- **Le classi di produzione hanno un gioco loro [A]**: ricette, invenzioni, materiali da cercare. Non sono classi
  ausiliarie.
- **Articolato, non pesante [A]**: chi vuole preme un bottone, chi vuole entra nell'expertise sommersa.
- **Il programma non recita il passo dopo passo [A]**: tira e fa i conti, il racconto resta al tavolo.

## 4. Un esempio intero

Kelvin ha Forgia V, Ignis III, Forza 100, Destrezza 80, Vitalità 20 (6 passaggi al giorno). Il capitano vuole una spada
che **tagli bene** (difficoltà 60, con Forza) e che **non si spezzi** (difficoltà 90, con Destrezza; qui Ignis c'entra).
Kelvin punta a eccellente: 9 punti per promessa.

| Giorno | Promessa | Passaggi | Punti |
|---|---|---|---|
| 1 | Taglia bene | 118, 94, 126, 101 | 3, 5, 8, **11** |
| 1 | Non si spezza | 126, 129 | 2, 4 |
| 2 | Non si spezza | 124, 117 | 6, 8 |
| 2 | Non si spezza | 87: colpo sbagliato | 7 |
| 2 | Non si spezza | 113 | **9** |

- **Qualità:** 11 e 9 punti, quindi eccellente (×1,25).
- **Potenza:** taglio 5 × 100 = 500; tenuta 5,6 × 80 = 448. Vale la più debole: 448 × 1,25 = **560**.
- **Risultato:** proposta «Raro», danno circa 85. Il Master conferma.

È una partita simulata scelta perché contenesse un errore. In 8.000 partite servono di solito 11 passaggi, circa due
giorni.

## 5. Numeri di partenza

Tutti **[I]** e modificabili dal Master (D26).

| Che cosa | Valore |
|---|---|
| Maestria | grado principale + 20% della migliore ausiliaria, 10% della seconda, 5% della terza |
| Tiro | 20 + 35 × radice della maestria + il dado, contro la difficoltà |
| Dado | da −36 a +38 al grado I, da 0 a +20 al grado X |
| Punti | margine sotto 20: 1; sotto 40: 2; oltre: 3. Gli stessi in negativo |
| Qualità | 3 punti base (×1), 6 buona (×1,1), 9 eccellente (×1,25), 12 capolavoro (×1,5) |
| Rovina | a −3 punti |
| Passaggi al giorno | 4 con Vitalità 10; +2 a ogni raddoppio (11 con 100, 17 con 1000) |
| Insistere da stanchi | −10 per ogni passaggio in più, che si somma |
| Danno dalla potenza | raddoppia a ogni gradino di rarità: 15 a potenza 10, circa 294 a 10.000, 757 a 90.000 |

## 6. Dove il flusso non regge ancora

Trovati montando i pezzi insieme, che finora erano stati provati separatamente.

1. **Il chiodo «Unico».** Un maestro (grado X, Forza 1000) ha potenza 10.000 anche quando fa un chiodo. *Ipotesi:* ogni
   opera dice quanto della potenza può accogliere, e il bottone dà l'oggetto com'è scritto nella ricetta.
2. **Il maestro è troppo veloce.** Un grado X con Vitalità 1000 finisce tre promesse difficili (90) a livello capolavoro
   in **un giorno**. La sfida deve crescere con lui: servono difficoltà più alte per le opere grandi.
3. **Otto mesi non li riempie nessuna spada.** Servono opere enormi, o un lavoro che renda ancora dopo il capolavoro.
4. **Scegliere l'abilità migliore è ovvio.** Le scelte vere sono che cosa promettere, quanto lavorare, se insistere da
   stanchi e a chi chiedere aiuto.
5. **La potenza non è il prezzo.** Se lo diventasse, chi ha solo una statistica enorme si arricchirebbe subito.
6. **La raccolta dei materiali** e **l'usura** non sono state discusse.

## 7. Che cosa è caduto, e perché

| Idea | Perché è caduta |
|---|---|
| Tabella delle proprietà dei materiali da compilare prima | troppo lavoro per il Master (primo dibattito) |
| Tre fasi uguali per tutto | i passaggi li decide chi progetta |
| Ogni passaggio più difficile del precedente | l'autore preferisce il caso che si riduce con la maestria |
| Un errore vale zero | bastava insistere per arrivare al capolavoro |
| Ausiliarie senza limite | il fabbro XXX batteva l'orafo di grado VI |
| Il Master scrive tutti i problemi | circa 24 campi per una casa (secondo dibattito) |
| Il giocatore scrive i problemi liberamente | si può vendere fumo; ora scrive promesse |
| Statistiche nel tiro, con un tetto di ±20 | le statistiche devono scalare senza fine e dire chi è migliore |
| La ricetta è per forza un'abilità | era un'assunzione di chi assiste: per l'autore è una richiesta già accettata |
| Un LLM che giudica i passaggi | non serve finché c'è un Master |

## 8. Che cosa serve al programma

- **C'è già:** le skill con i loro gradi, le richieste (D13), il tiro con soglia e margine (D499), il tempo e il riposo
  (D15, D56), la scala delle rarità con valore e danno (D456), il motore economico.
- **Manca:** il lavoro in corso, la promessa, la ricetta, una formula che legga il grado di un'abilità, e soprattutto
  **una copia con qualità, potenza e difetti suoi**: oggi due spade uguali sono identiche.

## 9. Che cosa deve decidere l'autore

In ordine: le prime tre cambiano il modello.

1. **Le promesse.** L'oggetto sa fare solo ciò che chi crea ha promesso e mantenuto?
   *Ipotesi: sì.*
2. **La potenza.** Maestria × statistica × materiale × qualità, con la rarità proposta e confermata dal Master?
   *Ipotesi: sì, con un limite dato dal tipo di opera (il chiodo).*
3. **«Craft» come padre.** Lo è delle azioni soltanto, o anche delle abilità? Nel secondo caso due mestieri si aiutano
   solo quando sono entrambi a X (D65).
   *Ipotesi: solo delle azioni.*
4. **La rovina.** Un lavoro andato troppo male consuma i materiali?
   *Ipotesi: sì.*
5. **La stanchezza.** Si può insistere oltre il limite?
   *Ipotesi: sì, a proprio rischio.*
6. **La crescita.** Lavorare a mano fa crescere l'abilità da sé, o decide il Master come oggi (D66)?
   *Ipotesi: decide il Master, con davanti un riepilogo dei lavori.*
7. **Chi non ha una classe di produzione** può usare una ricetta trovata?
   *Ipotesi: può provare, senza la riuscita garantita.*

**Prima del codice**, una prova su carta di una sera: dieci chiodi col bottone, una spada a mano, uno stufato con le
stesse regole, un'invenzione. Se lo stufato chiede regole sue, o un lavoro supera i cinque minuti, il flusso va rivisto.
