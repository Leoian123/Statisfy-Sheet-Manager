# Scelte tecniche: La pagina dello scontro, i bersagli dal nucleo e il riconoscimento del combattente (17–18/12) (5833–5835)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### La pagina dello scontro, i bersagli dal nucleo e il riconoscimento del combattente (17–18/12) (5833–5835)

5833. **La pagina dello scontro ha zone ad altezza fissa e nessun riquadro sopra un altro** (artefatto A006; estende
  D501). Dal tavolo di gruppo del 16/12 (Sessione 01, rilievo 5): effetti in attesa, reazioni, la scheda di chi si
  tocca, l'ordine dei turni che andava a capo e il segno «bersaglio» spingevano giù i comandi, e il primo clic andava a
  vuoto. Ora:
  - l'ordine dei turni (da chi ha il turno in poi) e gli effetti in corso stanno ciascuno in una riga che non va a capo,
    con «+N» per ciò che non ci sta (`RigaFissa`);
  - campo, finestre dei comandi e conferma hanno un'altezza fissa, e «Passa» sta in fondo alla finestra dei comandi;
  - il segno «bersaglio» / «a terra» ha sempre la sua riga;
  - la reazione prende il posto del sottomenu;
  - la scheda del combattente, il Registro e i comandi del Master sono linguette di un pannello laterale, che va sotto
    la conferma sotto i 1100 px;
  - un bersaglio non valido toccato mentre si mira scrive il motivo nella conferma invece di aprire la scheda;
  - mentre uno scontro è aperto, gli avvisi vanno nella riga «Ultimo» della conferma (`useToastSink`) invece che nel
    riquadro in basso a destra.

  Nessuna regola cambia.
5834. **I bersagli che un'abilità può scegliere li dice il nucleo** (D224; tavolo di gruppo del 16/12, Sessione 01,
  rilievo 1). Il client ricopiava la regola (`targetPool`) e teneva solo chi è in piedi: una cura non sceglieva
  l'alleato a terra che il motore rialza (D399). Ora la regola sta in un punto solo, `engine.bersagli_possibili`, che
  `pick_targets` usa. Ciò che entra:
  - il lato dell'effetto;
  - i propri pet (D378);
  - lo scambio dei lati sotto charme;
  - la resurrezione fra gli alleati a terra;
  - chi è «non bersagliabile», escluso dal bersaglio singolo, di catena o a caso;
  - gli alleati a terra rialzabili per una cura (D399).

  Come arriva al client:
  - lo stato dello scontro la manda con ogni abilità (`CombatAbility.bersagli`, dal primo effetto come `bersaglio`;
    vuoto per «se»);
  - un improvvisato (D401), che nasce nel client, la chiede a `POST /api/scontri/{id}/bersagli`.

  Il client mostra quell'elenco e non lo ricalcola. Provocazione e confusione restano fuori dall'elenco: non cambiano
  chi si può scegliere, ma chi viene colpito, e lo dice il registro.

  Un giocatore che vede un nemico non selezionabile ne deduce uno status «non bersagliabile» anche se gli è nascosto
  (D53). Lo deduceva già prima dal rifiuto del motore («non può essere scelto come bersaglio»).

  Nessuna regola cambia.

5835. **Correzioni di costruzione dal tavolo di gruppo del 16/12** (Sessione 01; numeri dei rilievi del Supervisor in
  `docs/sessioni/Gruppo/Sessione_01/supervisor-fine-100.md`). Nessuna regola cambia, nessun dato nuovo.
  - **Rilievo 9, la correzione del Master e la visione (D354).** «Master: Lupo — HP 230» arrivava a ogni lettore.
    Ora la riga di `adjust` porta la riserva del registro (`ris`, già usata dal motore): chi non vede esatto il campo
    di quel combattente legge «HP corretti» senza il numero. Il campo è «vita» se la correzione tocca gli HP,
    altrimenti «risorse». Se la stessa correzione tocca HP e MP, la riserva segue la vita: chi vede la vita ma non
    le risorse legge anche l'MP. Caso raro, accettato. La riga «Master: ultima azione annullata.» resta a tutti: se
    nasconderla è una domanda all'autore (DOMANDE_IN_SOSPESO, «Dal tavolo di gruppo del 16/12»).
  - **Rilievo 2, «Passa» perso.** Se il server risponde 409 perché lo scontro è cambiato nel frattempo (una
    correzione del Master), il client rilegge lo scontro e, se è ancora lo stesso round e lo stesso turno, ripete
    «Passa» con la versione nuova. Se il turno è cambiato, l'errore resta. La causa del rilievo è un'ipotesi: il 409
    era l'unico modo di perdere il clic che il codice mostra.
  - **Rilievo 6.** La riga di ogni compagno nella finestra di stato mostra scudo e status con la durata (il dettaglio
    nel title); sul campo, il gettone dice «✦ n status» quando non dice «bersaglio» o «a terra».
  - **Rilievo 7.** Accanto a un'abilità che ora non si usa si legge il motivo che `blocked()` già calcolava; un
    comando spento dice perché nel title.
  - **Rilievo 11.** Quando un lato non ha nessuno in piedi, il Master vede «Chiudi lo scontro» nella barra in alto:
    apre la stessa conferma del pannello Master. Lo scontro non si chiude da solo (D10: il Master giudica).
  - **Rilievo 12.** Lo scarto dei Presenti dice «oltre la frontiera» o «dietro la frontiera».
  - **Rilievo 20.** In Gioca una pila mostra la quantità («× 120 · nella borsa»).
  - **Rilievo 21.** La descrizione della razza sta in un tooltip che si apre anche con la tastiera (`TipRow`).
  - **Rilievo 24.** Il modulo del Diario non usa più il controllo del browser: il titolo vuoto lo dice il messaggio
    accanto al pulsante, e il cursore torna sul titolo.
  - **Rilievo 30.** «+ Dai talento» si apre senza un talento scelto.
  - **Rilievo 31.** Dopo «Conferma distribuzione» la conferma resta accanto al pulsante, oltre all'avviso.
  - «Per stordire» (D506) si offre solo quando l'anteprima stima un danno, non per una cura.
  - **Rilievo 26 non toccato.** «Il tempo passa» parte già da chi è al tavolo (D510: la sessione in corso, o chi conta
    nel tempo); al tavolo i sei PG del seme contavano nel tempo, e senza una sessione aperta venivano proposti. È un
    dato (chi conta), non un difetto del pannello.

---
