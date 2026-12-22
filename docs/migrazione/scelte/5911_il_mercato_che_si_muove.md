# Scelte tecniche: Il mercato che si muove (D624–D627, 22/12) (5911–5920)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Il mercato che si muove (D624–D627, 22/12) (5911–5920)

5911. **Il mercato ha un modulo e delle rotte sue** (`app/mercato.py`, `routers/mercato.py`), e nel prezzo e nello
  scambio entra in tre punti soli: lavori in parallelo toccano gli stessi file il meno possibile.
5912. **I conti del mercato sono frazioni esatte**; nella tabella la pressione è un numero con la virgola a sei cifre.
5913. **La vista Mondo mostra tutti i mercati in una tabella sola**, con un filtro per luogo: una riga per luogo e
  categoria.
5914. **Scrivere la pressione si apre dalla riga**, con le copie e il motivo; «Azzera» è scriverla a zero.
5915. **Pesi delle misure e giri delle categorie si scrivono nella vista Mondo**, dentro «Che cosa fa il mercato»,
  chiuso finché non serve; le tre regole si cambiano fra le regole, come le altre.
5916. **La percentuale della riga del mercato ha due decimali**, e la riga dice «la media di N copie» quando le copie
  sono più di una.
5917. **«Ricostruisci dal registro» è un pulsante del Master**, non un gesto automatico: serve se un conto non torna.
5918. **I giri del seme** (da 0,1 copie al giorno per gli scudi a 32 per cibo e bevande, in un luogo di 1000 abitanti)
  sono valori di partenza provvisori (D26).
5919. **L'interfaccia è stata provata con due server temporanei** (8061 e 5191) su un DB di prova fuori da `backend/`;
  non sono rimasti in `.claude/launch.json`.
5920. **Il riassorbimento è una lista di tratti di tempo** (D626), ognuno con la sua durata e il suo giro: oggi la
  lista ha sempre un tratto solo, e nessun risultato cambia. Il conto rifatto dal registro ridà lo stesso numero solo
  se ciò che ha cambiato il giro è scritto con le sue date: una misura cambiata a mano non ha data, e vale quella di oggi.
