# Spec: il viaggio nel tempo e il socket temporale

Stato al 14/12/2026. Documento di specifica, non di decisione: raccoglie ciò che l'autore ha deciso, ciò che ha detto in
discussione e non è ancora registrato, e ciò che resta aperto. La fonte di verità restano le decisioni
(`docs/migrazione/DECISIONI_GAME_DESIGN.md`); lo studio è `docs/STUDIO_TEMPO_ASINCRONO.md` §10–§11; il confronto con la
letteratura è `reports/Viaggio nel tempo analogie e giochi.md`.

Ogni punto porta uno di questi segni:

| Segno | Significato |
|---|---|
| **[D5xx]** | Deciso e registrato |
| **[detto 14/12]** | Detto dall'autore in discussione, da registrare (D550 e seguenti) |
| **[ipotesi]** | Proposta che l'autore non ha ancora confermato |
| **[aperto]** | Domanda per l'autore |
| **[verifica]** | Da controllare nel codice prima di costruire |
| **[misura]** | Problema possibile: si misura in una campagna vera, si decide solo se compare |

Nel codice oggi ci sono il presente di ogni PG, la frontiera, le letture che osservano e il recupero (D540–D542); le
copie del seme D543 sono nel ramo `Post_Migrazione_1_istantanee`. Tempus, il ramo, il merge, il paradosso e il socket
non esistono ancora nel codice.

## 1. Termini

| Termine | Significato |
|---|---|
| Presente | La data a cui è un PG (D468) |
| Frontiera | Il minimo dei presenti di chi conta; va solo avanti **[D470, D549]** |
| Storia fissata | Il tempo sotto la frontiera |
| Zona in movimento | Dalla frontiera al presente più avanzato |
| Tempo proprio | Il tempo vissuto da chi viaggia; va solo avanti **[D545]** |
| Giocato | Ciò che un PG ha visto o toccato dopo una data **[D542, D544]** |
| Socket temporale | Ciò che un viaggio lascia in attesa: un ramo con il suo registro di eventi e le loro condizioni **[detto 14/12]** |
| Finestra | Le condizioni di un socket non ancora verificate, con la loro scadenza **[detto 14/12]** |
| Spatium | Il viaggio nel presente (nello spazio); non apre un socket **[detto 14/12]** |
| Viaggio nell'ipotetico | Il viaggio oltre il presente più avanzato **[ipotesi: il nome]**; «prestito» è già un termine del vocabolario |

## 2. Dove si può andare

| Zona | Chi ci entra | Che cosa lascia |
|---|---|---|
| Sotto la portata della passiva | Nessuno: le copie del mondo sono buttate **[D549]** | — |
| Storia fissata | Solo chi ha una passiva, entro la sua portata **[D549]** | Un socket verso il passato |
| Zona in movimento, indietro | Tempus basta **[D549]** | Un socket verso il passato |
| Avanti fino al presente più avanzato | Tempus: lo usa il PG o qualcuno nel futuro lo porta avanti. Il salto non fa vivere il tempo: niente rigenerazione né ricariche, quindi conviene poco. Senza Tempus c'è il recupero **[detto 14/12, D541]** | Niente: chi salta è solo più avanti |
| Oltre il presente più avanzato | Solo con una passiva, entro la sua portata **[detto 14/12]** | Un socket verso il futuro |
| Oltre l'ora del mondo | Si può; il Master riceve una richiesta per preparare quel tratto, il gioco va avanti **[detto 14/12]** | — |

- Una portata più lunga ottenuta dopo non recupera copie già buttate: vale da quando la si ha **[ipotesi]**.
- I PNG che viaggiano nel tempo sono rimandati all'arrivo dell'LLM, per limitarne il deus ex machina **[detto 14/12]**.

## 3. Il socket temporale

### 3.1 Le parti

| Parte | Che cos'è |
|---|---|
| Innesto | Il momento in cui parte il viaggio (l'origine del ramo) |
| Direzione | Passato o futuro |
| Registro di eventi | Ciò che chi viaggia fa: ogni evento ha una data, un effetto, delle condizioni |
| Condizione di ritorno | Quando il viaggio finisce |
| Finestra | Dall'innesto alla data dell'ultima condizione; aperta finché la frontiera non la supera |

Tutto **[detto 14/12]**. Il socket è il ramo di D549 completato: non un pezzo accanto al ramo **[ipotesi]**.
Regola di dove vive ciò che esiste: **il mondo contiene solo ciò che è confermato; il socket contiene ciò che attende**.
Niente sta in due posti.

### 3.2 Le condizioni

- Un solo tipo: **uno stato o un ruolo letto a una data** («la promessa del re è morta il 305», «l'amante di Valeric il
  320 è Erica»). Conta lo stato, non la strada: «Valeric è morto», non importa come **[detto 14/12]**.
- Un ruolo conteso lo vince **chi lo occupa il giorno in cui serve**, non chi ci è arrivato per primo: Jermaine seduce
  Valeric, Erica lo riseduce, il giorno del matrimonio l'amante è Erica **[detto 14/12]**.
- Due fonti:
  - **di sistema**, ricavate in modo deterministico: ciò che l'evento cita esiste ancora, ciò che è unico è ancora
    libero, valgono le condizioni della concessione nel catalogo **[detto 14/12]**;
  - **narrate**, scritte dal Master quando il socket nasce; quelle che si scrivono come stato le controlla il sistema;
    il Master giudica solo quelle che non diventano dati («il popolo ama Lucia») **[detto 14/12]**.
- Il Master agisce sulle condizioni narrate, non su quelle di sistema. Motivo: chi conduce, anche un LLM, non deve poter
  riscrivere gli eventi a suo comodo **[detto 14/12]**. È un'eccezione voluta al principio 9 (D10, D30): qui il sistema
  decide da solo se un fatto accade, e va scritta come tale.
- Per default le condizioni sono quelle di sistema più quelle narrate; mai la fotografia intera del mondo, che farebbe
  divergere tutto per una tassa **[ipotesi]**.

### 3.3 La verifica

- Una condizione si controlla quando **la frontiera** passa la sua data, leggendo il mondo di quel giorno (`leggi_a`,
  D543) **[ipotesi; la domanda «frontiera o ora del mondo» è in SAL, il testo della domanda 2 lascia intendere la
  frontiera]**.
- La finestra si chiude un evento alla volta: la contesa sulla seduzione è chiusa quando la frontiera passa il 320, anche
  se il 345 è lontano **[ipotesi]**.
- Il sistema non simula mondi alternativi: tiene le righe del socket e controlla una condizione solo quando la frontiera
  supera la sua data.

### 3.4 Gli esiti

| Esito | Che cosa succede |
|---|---|
| Confermato | L'effetto entra nel mondo come fatto datato (come D546) |
| Divergente | L'effetto non entra; il socket chiude l'evento con le condizioni cadute e il Master riceve una richiesta (D13), da riusare nel racconto **[detto 14/12]** |
| Riaperto | Un viaggiatore ha toccato le sue condizioni: si rilegge (§5) |

- Ogni evento del registro si applica da solo, in ordine, se le sue condizioni reggono **[ipotesi]**.
- Gli effetti sono scritti sui ruoli, non sulle persone («alla morte di Valeric la corona va al consorte», non «Erica è
  regina»): così chi occupa il ruolo eredita l'effetto senza che nessuno decida **[ipotesi]**.

## 4. Il ritorno

- Chi torna porta ciò che è del tempo proprio: esperienza, livelli, conoscenza, segreti **[detto 14/12]**.
- I fatti del mondo valgono dalla loro data: il titolo di Re di Valeria preso al 345 vale dal 345; dal 100 al 345 niente
  bonus **[detto 14/12]**.
- Il viaggio nel futuro serve ad acquisire informazioni e ad assicurarsi «l'interesse composto di un cambio»; finisce
  nell'ipotetico; gli unici imprevedibili sono i giocatori **[detto 14/12]**.
- La fatica temporale resta finché non si passa un turno intero al presente dell'istanza più vecchia **[D545]**.

## 5. Conflitti e paradosso

- Il paradosso pesa per chi l'ha visto, per la fatica temporale e per quanto cambia **[D545]**. «Quanto cambia» si misura
  come **il numero di condizioni che cambiano esito a cascata**, calcolato dal sistema **[detto 14/12]**.
- Chi ha la passiva e scende sotto la frontiera riapre le condizioni dei socket che vive e vede nel viaggio
  **[detto 14/12]**.
- Che cosa tocca chi scende **[detto 14/12]**:
  - un evento con un socket di un altro viaggiatore: il socket si riapre, è il conflitto fra viaggiatori;
  - un evento naturale: le regole del viaggio nel passato (merge, giocato, D544);
  - una catena che passa per entrambi: ogni anello segue la regola del suo tipo.
- **La ricorsione è il conflitto fra viaggiatori**: Erica corregge Jermaine, Jermaine corregge Erica, e così via. Più
  volte si riapre lo stesso socket, più costa **[detto 14/12]**; il moltiplicatore per riapertura è un seme D26
  **[ipotesi]**.
- Chi è stato corretto non se ne accorge subito: se ne accorge alla prossima volta che guarda (lettura che osserva,
  D542) **[detto 14/12]**. La riapertura non manda annunci; gli annunci di D548 restano per gli eventi pubblici.
- Un allarme è possibile con una passiva o un innesco messi da chi ha viaggiato («quando un mio socket viene riaperto»);
  solo allora ha senso la risposta immediata **[detto 14/12]**. L'evento «socket riaperto» non esiste in `mech.EVENTS`:
  è grammatica nuova **[aperto]**.

## 6. Come si rendono le conseguenze

| Chi | Dove | Quando |
|---|---|---|
| Il mondo | Solo ciò che è confermato | Alla verifica |
| Chi ha viaggiato | Il suo diario: eventi del socket in quattro stati, ipotetico, confermato, divergente, riaperto | Quando guarda |
| Il Master | La finestra: condizioni aperte, scadenze, chi occupa ora i ruoli contesi; le divergenze come richieste | Sempre |
| Tutti | La cronaca: ogni conferma, divergenza e riapertura con il segno del socket | Sempre |

Tutto **[ipotesi]**, salvo la scoperta per osservazione **[detto 14/12]**.

## 7. Incoerenze da sciogliere

| # | Incoerenza | Fra | Proposta |
|---|---|---|---|
| I1 | Un evento con socket, confermato e quindi giocato, toccato da chi scende: per D544 decide il Master, per il socket si rileggono le condizioni | D544 e §3.2 | Precedenza: un evento con socket si risolve rileggendo le condizioni; D544 resta per gli eventi naturali; se un anello naturale va al Master, le condizioni dei socket si rileggono sullo stato che ne esce |
| I2 | Un ramo aperto sopra la frontiera si fonde dopo che la frontiera l'ha superato: scrive nella storia fissata senza passiva | D549 con sé stessa | La frontiera conta anche le origini dei rami aperti e delle differite non atterrate; oppure la fusione tardiva vale come viaggio con la passiva |
| I3 | Un PG rimesso nella conta sotto la frontiera | D470 e D549 | Rientra alla frontiera con il recupero (D541) |
| I4 | Conferma con l'ora del mondo: un PG indietro smentirebbe un fatto già confermato | D468 e §3.3 | Conferma con la frontiera |
| I5 | L'annuncio della riapertura | D548 e §5 | Ritirato: la riapertura si scopre guardando |

## 8. Domande aperte

Le domande 1–8 sono poste nella sessione SAL, una alla volta; qui solo l'elenco.

1. Frontiera o ora del mondo per la conferma (I4).
2. Chi stabilisce la smentita: risposta in corso, vedi §3.2.
3. Il ramo aperto che la frontiera supera (I2).
4. Il rientro nella conta (I3).
5. Che cosa fanno gli altri PG nella proiezione del futuro (routine approvate D381, fermi, assenti); un tiro di dado del
   mondo è previsione o smentita.
6. Che cosa vale mentre un conflitto aspetta il Master.
7. Una regola cambiata dal Master vale da quando o da sempre.
8. La portata ottenuta dopo (§2).

In più, emerse dopo:

9. La precedenza fra socket e D544 (I1).
10. L'evento «socket riaperto» nella grammatica (§5).
11. Gli eventi del registro si applicano uno per uno; gli effetti sui ruoli (§3.4).
12. Esperienza guadagnata in un futuro che diverge: resta (tempo proprio) e quindi si può «farmare»; basta la fatica?
13. Il giocato conta l'entità vista o il valore visto (D542).

## 9. Verifiche nel codice

- Le routine e la vita pigra dei PNG tirano dadi? Se sì, due letture dello stesso mondo divergono e il merge vede
  conflitti che nessuno ha causato.
- Durante un ricalcolo (A, B, una lettura passata, una verifica di socket) possono partire inneschi, annunci o righe di
  cronaca? Compreso `status_istanze._prima_del_commit` dentro un punto di salvataggio annullato.
- Il denaro può scendere sotto zero? Se no, le somme di D548 non sono libere per i prelievi nel passato.
- Come si rapportano oggi ora del mondo e frontiera.
- Test da scrivere (alla SyncTest di GGPO): dalla copia a T si rivive fino a oggi e si confronta con lo stato vero.

## 10. Da misurare

Distanza massima fra frontiera e chi è più avanti; tetto ai rami aperti; profondità del salto come costo; falsi merge
puliti (un titolo unico, un regno citato che sparisce); copie a intervalli regolari. Si misurano quanti merge vanno al
Master, quanti socket restano aperti, quante divergenze nascono, quanto costa una lettura passata.

## 11. Che cosa regge della letteratura

| Analogia | Esito |
|---|---|
| Frontiera come «ormai fissato» (Belnap) | Regge |
| Tempo proprio come tempo personale (Lewis 1976) | Regge |
| Fatti datati e cronaca come dati bitemporali | Regge, se la cronaca solo si aggiunge |
| Socket come scrittura provvisoria con controllo di dipendenza (Bayou) | Regge; il socket è più ricco: un registro, ruoli contesi, cascata |
| Frontiera come GVT (Time Warp) | A metà: il GVT conta anche ciò che è in volo (I2) |
| Viaggio nel passato come Deutsch | Sbagliata: il ramo è di Lewis, la fusione è di Novikov |
| Conferma come post-selezione (Lloyd) | Rovesciata: noi lasciamo agire e scartiamo la previsione |
| Pratiche sociali di Versu | Regge come forma: condizioni valutate sullo stato; noi le usiamo per confermare un futuro, non per costruire una scena |
