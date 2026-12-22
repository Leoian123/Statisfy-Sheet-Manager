# Precedenti nei giochi: memoria delle osservazioni

Ricerca web del 2026-12-14. [P] = fonte primaria, [S] = secondaria, [M] = solo dalla mia memoria, **non verificato in questa ricerca**. Ogni voce: problema → dato tenuto → vecchiaia → scambio/falsità → **STATISFY**.

## 1. Nebbia di guerra e «ultimo visto»

**StarCraft / Warcraft / AoE.** Tre stati: mai visto, esplorato, visibile. Nell'esplorato restano terreno ed edifici «all'ultima posizione e nell'ultimo stato noti», anche se poi distrutti; unità ed edifici nuovi restano nascosti. Dato: un'istantanea per casella, senza data. Vecchiaia: solo il grigio (binaria, nessuna età). Nessuno scambio, nessun falso (salvo allucinazioni/esche). [S] https://liquipedia.net/starcraft2/Fog_of_war · [P] https://news.blizzard.com/en-us/starcraft2/4546768/game-guide-map-elements · [S] https://warcraft.wiki.gg/wiki/Fog_of_War
→ **Prendere**: «il valore mostrato è quello dell'ultima osservazione, non quello vero». **Non prendere**: la vecchiaia binaria; a noi serve la data di gioco.

**DCSS.** Il codice separa nettamente verità e conoscenza: `env.map_knowledge` è una griglia di `map_cell` con terreno, oggetto, mostro e nube *ricordati*, più flag sul **come** lo si sa: `SEEN`, `MAGIC_MAPPED`, `DETECTED_MONSTER/ITEM`, `INVISIBLE_MONSTER`, `OLD_INVIS_MONSTER` (ultima posizione nota di chi non c'è più). Comandi: esamina l'ultimo stato ricordato, cancella la memoria dei mostri, dimentica/ripristina la mappa. Nessuna data. [P] https://github.com/crawl/crawl/blob/master/crawl-ref/source/map-cell.h · [P] help.txt 0.34 (sources.debian.org)
→ **Prendere**: è il precedente più vicino a «grado + perché» salvato *nell'osservazione* (visto ≠ rilevato ≠ mappato per magia).

**NetHack.** La pergamena d'amnesia faceva dimenticare mappe dei livelli e identità degli oggetti; nella versione recente non più (ora toglie abilità/incantesimi e l'identità dei mostri del livello). Cioè: la perdita di mappa è stata **tolta** perché punitiva. [S] https://nethackwiki.com/wiki/Scroll_of_amnesia. Glifo «I» del mostro ricordato non visto: [M].
→ **Non prendere**: l'oblio forzato come regola di sistema (semmai un contenuto del Master).

**Brogue.** Solo conferma minima: oggetti rilevati per magia descritti «ricordi di aver visto qui» se già visti (CE 1.8). [S] https://newreleases.io/project/github/tmewett/BrogueCE/release/v1.8. Il resto [M].

**Civilization.** Caselle rivelate mostrano risorse nuove ma non unità né accampamenti attuali [S, forum] https://forums.civfanatics.com/threads/revealed-tiles.562665/. Scambio di mappe fra civiltà (Civ III/IV) e la sua assenza in Civ VI: [M], non confermato da fonte primaria. Esiste un mod di «decadimento» della mappa [S] https://forums.civfanatics.com/threads/map-fog-of-war-decay-modmod.699860/
→ Lo scambio di mappa è una **copia in blocco senza provenienza**: da non imitare.

**Europa Universalis IV.** Terra incognita; con Mare Nostrum si chiede a una nazione amica di condividere le mappe di una regione (costo in prestigio, i colonizzatori rifiutano). [P] https://forum.paradoxplaza.com/forum/threads/eu4-development-diary-24th-march-2016.915482/. «Rubare mappe» con lo spionaggio: solo commento di forum, non verificato.
→ **Prendere**: la mappa si cede **per regione** e il rapporto col cedente conta.

**Neptune's Pride.** Raggio di scansione = tecnologia + 2 anni luce [S, forum ufficiale] https://forum.ironhelmet.com/t/scanning-range-not-extended-at-level-2/303. Gli alleati formali condividono **tutta** la scansione, movimenti compresi [P] https://triton.ironhelmet.com/help/alliances. Fuori raggio: non ho trovato se mostra l'ultimo dato. **Subterfuge**: nulla di verificato.
→ Visione condivisa in diretta ≠ memoria: è la nostra «visione», non lo strato nuovo.

## 2. Mappe e cartografi al tavolo

**West Marches (Robbins).** Mappa incisa sul tavolo della taverna: in gioco è un oggetto, fuori è carta millimetrata con fogli aggiunti, «forse mezza dozzina di giocatori» ci hanno messo mano. Accurata? «Non proprio», ma dà un riferimento comune. Più i resoconti scritti fra sessioni; gli indizi sparsi obbligano a condividere. [P] https://arsludi.lamemage.com/index.php/79/grand-experiments-west-marches-part-2-sharing-info/. Il Master non corregge mai la mappa: [S] forum.
→ **Prendere**: la mappa comune è un **artefatto dei personaggi**, distinta dalla verità e mai corretta dal sistema. Il nostro tavolo è asincrono come il suo.

**B2 Keep on the Borderlands.** Tabella di dicerie con le false marcate «F»; il Master può aggiungerne di false ma non di vere; l'esempio celebre è «bree-yark». [S] trascrizione https://fables.gg/worlds/the-keep-on-the-boarderlands-x4ukb5xe1vuo/lore/p-7-keep · [S] https://lichvanwinkle.blogspot.com/2023/09/the-first-rumor-tables.html · scansione [P] su archive.org non letta. Numeri esatti delle false non verificati.
→ **Prendere**: la verità della diceria la sa **solo il Master**; al giocatore arriva senza etichetta.

**The One Ring.** Ruoli di viaggio: Guida, Esploratore, Cacciatore, Vedetta; un ruolo scoperto toglie la difesa dai pericoli relativi. [S] https://en.wikipedia.org/wiki/The_One_Ring_Roleplaying_Game. **Ryuutama**: il Mapper fa la prova di direzione e tiene il foglio mappa [S] https://2d4chan.org/wiki/Ryuutama. **Forbidden Lands** (mappa nascosta, noti solo gli esagoni visitati e adiacenti: [S] debole), **Ultraviolet Grasslands**, mappe del tesoro come oggetti: [M], non verificati.
→ Il ruolo dà valore all'esploratore **durante** il viaggio, non lascia un dato rivendibile: è proprio il vuoto che la memoria colmerebbe. I ruoli fissi sono un elenco chiuso: non prenderli (D112).

## 3. Dicerie, segreti, conoscenza come dato

**Talk of the Town (Ryan, Summerville, Mateas, Wardrip-Fruin, AIIDE 2015).** Il modello più completo trovato. Ogni personaggio ha modelli mentali fatti di *faccette di credenza*: proprietario, soggetto, **valore**, predecessore, lista di **prove**, **forza** (somma delle prove), **accuratezza** (rispetto al vero). Tipi di prova: osservazione, affermazione, bugia, origliare, trasferimento, confabulazione, mutazione (memoria fallibile), oblio. [P] https://cdn.aaai.org/ojs/12825/12825-52-16341-1-2-20201228.pdf (letto in parte: struttura e tipologia; non le formule di decadimento). Nota: la simulazione esiste, il gioco no.
→ **Prendere**: valore creduto ≠ valore vero, con la prova che dice da dove viene. **Non prendere**: mutazione e confabulazione automatiche: al tavolo il falso lo decide il Master (D10).

**Dwarf Fortress.** Diceria = conoscenza di un evento storico; i testimoni sono la fonte, chi ascolta la ripassa; si diffonde fuori schermo quando chi la sa lascia l'area; il giocatore può diffondere le proprie imprese. [S] https://dwarffortresswiki.org/index.php/Rumor (solo estratto di ricerca: la pagina ha risposto 429). Falsità ed età delle dicerie: non verificate.
→ **Prendere**: la diceria punta a un **evento** con id, non a un testo libero.

**Caves of Qud.** I segreti sono «valuta di conoscenza» per categorie (luoghi, storie, pettegolezzi, ricette…), annotati nel diario; nel rito dell'acqua si scambiano, chi cede **conserva**; ogni segreto si scambia una volta sola (segno $ verde/nero); amnesia e mangia-memoria li tolgono. [S] https://wiki.cavesofqud.com/wiki/Secret · https://wiki.cavesofqud.com/wiki/Water_Ritual. Un'«accuratezza» nel diario **non l'ho trovata**: i segreti risultano sempre veri.
→ **Prendere**: vendere informazione è copiare, e la scarsità va cercata altrove (freschezza, grado). **Non prendere**: «una sola volta» (limite di sistema, D112).

**Crusader Kings 3.** Il segreto nasce da un atto riprovevole; chi lo scopre sceglie fra esporre (tratto pubblico) e ricattare (gancio: forte se criminale, debole se solo malvisto); il gancio forte **si perde se il segreto viene esposto**. [P] diario 5, letto solo per estratti: https://forum.paradoxplaza.com/forum/threads/ck3-dev-diary-5-schemes-secrets-and-hooks.1289167 · [S] pcgamer/primagames. Lista «noto a» per segreto: plausibile, non verificata.
→ **Prendere**: il valore di un segreto dipende da **quanti lo sanno**; serve poter chiedere «chi lo sa».

**Shadows of Doubt.** Bacheca delle prove con fatti collegati; la memoria dei cittadini «si fa più confusa» col tempo; alcune prove spariscono. Solo [S] (gamesradar, tvtropes); devblog [P] https://colepowered.com/?p=33958 non letto. **Ultima Ratio Regum, Wildermyth**: non cercati.

## 4. Informazione nascosta e arbitro

**Kriegsspiel (Reisswitz 1824).** L'arbitro tiene la mappa vera; mostra solo le truppe in vista; ordini e rapporti scritti passano da lui, che può **trattenerli un turno o due, non consegnarli, o darli al nemico**. Nel Kriegsspiel libero (Verdy 1876) cadono tabelle e dadi: restano arbitro, nebbia e messaggi in ritardo. [S] https://en.wikipedia.org/wiki/Kriegsspiel · [S] https://kriegsspiel.org/faq/. Rapporti *sbagliati* per regola: non confermato.
→ **Prendere**: è il nostro Master. Il rapporto ha data d'invio e data d'arrivo distinte, e la sua consegna è un atto dell'arbitro; calza col «presente» diverso per ogni PG.

**Diplomacy, Battlestar Galactica/Lupi mannari, Cluedo, Hanabi.** [M], nessuna fonte consultata. Diplomacy: stato pubblico, promesse non vincolanti e fuori dal sistema. Cluedo: il taccuino del giocatore è la memoria, fuori dal gioco. Hanabi: l'unico che modella «so che cosa sai tu».
→ **Non prendere** la conoscenza di secondo ordine. Menzogne e promesse fra giocatori restano al tavolo.

## Tabella

| Gioco | Che cosa ricorda | Vecchiaia | Scambio | Può essere falso |
|---|---|---|---|---|
| StarCraft | istantanea edifici | grigio, senza età | no | solo per obsolescenza |
| DCSS | terreno/oggetto/mostro + come lo so | flag «vecchio» | no | per obsolescenza |
| EU4 | regioni scoperte | no | per regione, a costo | no |
| West Marches | mappa-oggetto + resoconti | no | libero, al tavolo | sì, per errore |
| B2 | dicerie | no | dal Master | sì, deciso dal Master |
| Talk of the Town | valore creduto + prove + forza | forza che cala, mutazione | affermazione/bugia | sì, automatico |
| Dwarf Fortress | evento + chi lo sa | n.v. | passaparola | n.v. |
| Qud | segreti nel diario | no | copia, una volta | no |
| CK3 | segreto + chi lo scopre | no | ricatto/esposizione | no |
| Kriegsspiel | rapporti scritti | ritardo di consegna | via arbitro | per ritardo/intercettazione |

## Limiti

- Nessuno dei giochi verificati salva insieme **data, grado e valore mostrato**: DCSS salva il «come», Talk of the Town valore e prove, Kriegsspiel il tempo. La combinazione sarebbe nostra, senza un precedente che ne provi la tenuta.
- Quasi tutti invecchiano in modo binario (visto ora / visto una volta). «Conoscenza che invecchia» con una data è rara: l'ho trovata solo come mod.
- Verificati su fonte primaria letta: DCSS, West Marches, Talk of the Town (parziale), alleanze di Neptune's Pride, EU4 (estratti). Il resto è secondario o [M] come indicato.
