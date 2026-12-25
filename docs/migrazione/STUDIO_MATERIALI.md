# Studio — i materiali: segreti, leghe, equilibrio (25/12)

Stato: **aperto, proposta da confermare**. Nessun codice e nessuna decisione. **[A]** l'ha detto l'autore il 25/12, **[I]** è
un'ipotesi. La formula è A30 in [ALGORITMI.md](ALGORITMI.md).

## Che cosa ha chiesto l'autore

- **[A]** Un materiale ha un campo segreto, nascosto alla visione, con il suo bonus: «sta anche al giocatore capire il come ed
  il dove».
- **[A]** Il segreto ha condizioni sui materiali: «Ferro: se una o più promesse si compongono con il ferro allora x».
- **[A]** «I materiali da soli sono quasi sempre dannosi. Quindi il cuore sta nel rendere quasi obbligatorio nelle promesse
  bilanciare i materiali».

## Il modello [I]

1. **Un materiale spinge su due assi.** Tempra: molle ↔ fragile. Peso: leggero ↔ pesante. Sono numeri da −3 a +3.
2. **Un pezzo è una lega**: fino a 4 parti, di cui almeno metà di un materiale che fa da **corpo** (ferro, osso, legno). Carbone e
   stagno correggono, non fanno da corpo.
3. **La promessa sposta il punto d'equilibrio di un passo.** «Taglia» vuole un po' di durezza, «regge» un po' di elasticità. Il
   verso lo propone chi crea e lo conferma il Master, come l'abilità (D664): il programma non legge la frase.
4. **Fuori equilibrio il lavoro è più difficile.** In equilibrio non c'è nessun premio: è la difficoltà normale. Così D659 resta
   com'è, perché nessun materiale abbassa la difficoltà di base.
5. **Ogni prova lascia un indizio**: «troppo molle», «troppo pesante». Mai di quanto.
6. **Ciò che avanza dice quale difetto rischia**: una lega fragile che va male lascia un difetto di fragilità (D647).
7. **Sopra l'equilibrio stanno i segreti**: passive del materiale con una condizione fatta di cose che si contano (quali materiali ci
   sono, quale abilità, quale fascia, quante promesse). Sono pochi, e danno il premio. Il giocatore legge che qualcosa ha
   risposto, non che cosa (come D640).

Una spada vera è già così: filo duro e fragile, anima morbida. Sono due pezzi (D669) con due leghe, perché le due promesse
tirano in versi opposti.

## La prova

Otto materiali d'esempio, 288 mischie possibili, cinque promesse. I valori sono un catalogo trovato a macchina, non un consiglio.

| Materiale | Tempra | Peso | | Materiale | Tempra | Peso |
|---|---|---|---|---|---|---|
| Ferro | −3 | +1 | | Legno nero | −2 | −1 |
| Rame | −2 | +1 | | Ossidiana | +3 | 0 |
| Argento | −1 | +2 | | Carbone (corregge) | +2 | 0 |
| Osso | +3 | −3 | | Stagno (corregge) | +1 | −3 |

| Domanda | Risultato |
|---|---|
| Un materiale basta da solo? | Mai. In media è fuori di 3,7 passi |
| Mischiando a caso? | In equilibrio 3 volte su 100 |
| C'è una lega buona per tutto? | No: 25 mischie servono a qualcosa, nessuna a più di due promesse su cinque |
| C'è un materiale che serve sempre? | No: il più usato sta nel 37% delle leghe buone |
| È obbligatorio? | Quasi. Grado IV, opera Comune: riesce sempre anche col ferro puro. Opera Rara: da 73% a circa 1 su 6 (ferro puro, «regge»: 22%) |
| Quanto si prova per capire? | Con l'indizio 6 leghe per la prima promessa, 3 per la seconda, 2 per la terza. Senza indizio 20 ogni volta |

L'ultima riga è il gioco: **si imparano i materiali, non la ricetta**. Chi conosce il ferro parte avanti su ogni opera nuova. Le prove
sono di un giocatore che ragiona senza sbagliare e trova sempre i materiali: al tavolo saranno di più.

## Che cosa non regge

- **Scrivere i materiali a occhio non funziona.** Su 82.000 cataloghi inventati a caso, il 7% permette ogni promessa e non ha un
  materiale che basta da solo; meno del 2% è anche vario. Serve un controllo che avvisi il Master mentre scrive (D10).
- **Tre assi con l'equilibrio esatto**, la prima versione, sono caduti: quasi nessun catalogo funzionava.
- **Se il calcolo del tiro mostra i numeri** (D499), il segreto finisce alla prima prova: si mostra il totale e l'indizio.
- **Un giocatore può tenersi la lista**, e va bene: è conoscenza guadagnata. Un personaggio nuovo però non la conosce.
- **Il costo delle prove**: ogni lega sbagliata consuma materiali. Va visto al tavolo se frena o annoia.

## Le tracce

| Fonte | Che cosa se ne prende |
|---|---|
| [TerraFirmaCraft](https://terrafirmacraft.github.io/Field-Guide/20/en_us/getting_started/primitive_alloys.html) (letto in un estratto) | il bronzo esiste solo fra 88 e 92% di rame e 8 e 12% di stagno: lega come intervallo, da cui la tolleranza |
| [Star Wars Galaxies](https://swgr.org/wiki/crafting) | la stessa risorsa vale per uno schema e non per un altro |
| [Alchemists](https://lehi-innovation.github.io/boardgame-rules/rules/alchemists/) | otto ingredienti con assi a segno opposto, dedotti provando |
| [Evil Islands](https://www.gamedeveloper.com/design/farlands-systemic-crafting-of-evil-islands) | il limite dichiarato è non poter mischiare i materiali |
| [La lama giapponese](https://www.metmuseum.org/essays/the-japanese-blade-technology-and-manufacture) (letto in un estratto) | poco carbonio molle, troppo fragile |

## Che cosa servirebbe al programma

- **C'è già:** le passive con condizione, la visione (D354), le richieste, le versioni che chiedono una scoperta (D671).
- **Pezzi nuovi, da approvare prima del codice:** gli assi, come voci del catalogo che il Master può cambiare; i valori di un
  materiale sugli assi; se fa da corpo; il verso di una promessa; condizioni che leggono il lavoro; la visione sui segreti di un
  materiale.

## Domande per l'autore

1. L'equilibrio è la normalità, e il premio viene solo dai segreti? *Ipotesi: sì.*
2. L'indizio dice il verso («troppo molle») ma non di quanto? *Ipotesi: sì.*
