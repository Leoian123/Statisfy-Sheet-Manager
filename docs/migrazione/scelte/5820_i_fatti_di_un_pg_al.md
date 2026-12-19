# Scelte tecniche: I fatti di un PG al suo presente (D540, 13/12) (5820–5829)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### I fatti di un PG al suo presente (D540, 13/12) (5820–5829)

5820. **La ricarica di un'idea improvvisata si conta sull'asse della data dell'uso**: per un PG il suo presente, per
  un PNG o un esemplare l'orologio (`uso._adesso_di`). Prima si contava sull'orologio, che per un PG avanti o
  indietro è un altro asse; resta il «più lungo» di D442 con i secondi vissuti. L'orologio che passa senza che il PG
  lo viva non gli ricarica l'idea (D469, D472).
5821. **I secondi vissuti dopo un lancio improvvisato (`vissuto_s`, D442) non fanno parte della definizione**:
  `uso.definizione_di` li toglie quando l'API mostra l'uso e quando lo si consolida (con la pratica o nel grimorio).
  Prima un PG che viveva del tempo con un'idea in ricarica non poteva più consolidarla («campo non ammesso») e la
  lista dei suoi improvvisati non rispettava il suo modello di risposta.
5822. **I test che facevano passare l'orologio per un PG** con `tempo.avanza_orologio` ora gli fanno vivere il tempo
  («Il tempo passa» per lui, `test_d401_d405.vive`): è il tempo che conta per le sue ricariche.
5823. **Il tempo fra un blocco e l'altro è riposo** (risposta del 12/12): si vive nel contesto con il flag del riposo;
  gli status con `rimosso_dal_riposo` cadono solo se quel tratto dura almeno quanto il riposo che il contesto propone
  (D56). Senza un contesto di riposo nel catalogo il salto è rifiutato.
5824. **Il tempo di un blocco che i passi non riempiono** (l'ultimo giro che non ci sta) resta nel contesto della
  routine; dopo una condizione di stop, il resto del blocco è riposo.
5825. **Un'abilità che va su un nemico, senza una preda, non si usa**: il passo vive il suo tempo e lo dice un avviso.
  Le altre abilità si usano su di sé, con il gesto preparato e applicato per conto del Master che decide il salto.
5826. **Gli usi portano il presente del PG nel salto** (D540): ogni uso è all'ora in cui il PG lo fa, dentro il
  blocco.
5827. **La richiesta di progresso** ha una riga per istanza (id dell'istanza, dell'abilità, il nome solo per
  mostrarla, le volte, i punti vuoti); accettarla senza punti è rifiutato, una riga vuota non avanza. Destinatario:
  il giocatore del PG, che la vede.
5828. **Il salto scrive una riga nel resoconto** del PG (da quando a quando, le routine vissute) e il suo esito resta
  nella richiesta accettata; nessuna tabella nuova.
5829. **Le mete proposte al giocatore** sono l'ora del mondo e il presente più avanti del suo gruppo, se diverso; non i
  presenti degli altri PG uno per uno, che sono del Master (D470). `fino_a` resta libero per il Master.
5830. **D542: la visione scritta dal Master osserva** (`presenti.osserva_dato`, chiamata da `PUT /api/visione`): se
  chi guarda è un PG e il grado non è «nulla», il PG legge al suo presente l'entità del dato. Vale per ogni fonte
  scritta da quella rotta (il Master, saperlo da un altro). Le visioni scritte da altri moduli (l'autore di un
  legame, chi conosce una missione, chi propone un evento) sono narrativo senza un'entità condivisa e non osservano.
5831. **L'entità di un dato** (`presenti.entita_del_dato`): un portatore sé stesso, un'istanza di status il suo
  portatore, un altro nome di un PNG il PNG, la posizione di un possedimento il luogo, un regno sé stesso; il resto del
  narrativo nulla. Chi guarda e non è un PG (un PNG, un'organizzazione) non ha un presente: nessun segno.
5832. **La scheda di un luogo** non ha oggi una lettura del giocatore (la rotta `GET /api/regni/possedimenti/{id}` è
  del Master): il giocatore vede i luoghi dentro la scheda del regno, che osserva già (D481). Quando il giocatore
  avrà la scheda di un luogo, la sua lettura chiamerà `presenti.osserva`.

---

