# Scelte tecniche: Il prezzo e lo scambio (D616–D619, 22/12) (5889–5900)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Il prezzo e lo scambio (D616–D619, 22/12) (5889–5900)

5889. **«Produce» è scritto come uno sconto positivo** (20 = −20%): la tabella delle regole non ammette numeri negativi, e
  il segno lo mette il programma.
5890. **Il calcolo del valore di mercato torna una frazione esatta a sei cifre**: il calcolo di sempre lavora con la
  virgola, e senza questo 47,50 × 1,10 darebbe 52,25000000000001, che l'arrotondamento a sfavore porterebbe a 52,30.
5891. **Le righe dello scarto non dicono i nomi** («il Commercio della controparte»): un giocatore non legge dal prezzo il
  nome vero di un PNG che conosce con un altro nome (D508).
5892. **Il livello dei prezzi è solo quello del luogo dello scambio**, non di ciò che lo contiene: i prezzi alti della
  città non passano da soli alla bottega. Più misure con il flag danno più righe.
5893. **Un'offerta al prezzo scambia solo oggetti**: niente doni né missione. Chi li vuole insieme fa due offerte.
5894. **Uno scambio alla pari non muove monete**, e un conguaglio che arrotondato fa zero nemmeno (chi vende per meno
  della moneta più piccola non incassa nulla: è l'arrotondamento a suo sfavore).
5895. **La tolleranza è una percentuale del prezzo visto**, sul conguaglio prima dell'arrotondamento.
5896. **Chi ha offerto rivede il prezzo con un gesto suo** (`POST …/prezzo`): quello di adesso diventa quello visto, e lì
  può confermare il resto che manca. Chi accetta non può farlo al suo posto.
5897. **L'offerta al prezzo si crea anche se alle borse manca qualcosa** (le monete della controparte, per esempio): ciò
  che impedisce si legge nell'anteprima e ferma solo l'esecuzione. Non si crea se manca un prezzo stimato.
5898. **Tutta l'esecuzione sta in un punto di salvataggio, cambio di stato compreso**: se qualcosa fallisce a metà,
  l'offerta resta aperta anche quando chi chiama non annulla.
5899. **Le righe del prezzo salvate sono testo, com'erano all'esecuzione** (D263): se poi cambia il nome di un regno o di
  una misura, lo scambio dice ancora quello che si leggeva allora.
5900. **Anche lo scambio di un'offerta non al prezzo dice da quale offerta viene e chi erano le due parti**; il prezzo e
  lo scarto restano vuoti, perché li hanno scritti le parti.
