# Scelte tecniche: I pagamenti a scadenza e la cassa (D624–D627, 22/12) (5911–5918)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### I pagamenti a scadenza e la cassa (D624–D627, 22/12) (5911–5918)

5911. **Il pagamento si registra fra le azioni degli inneschi quando l'applicazione monta le rotte**, non da
  `inneschi.azioni()`: importarlo da lì allargava il ciclo degli import oltre il cricchetto (5800–5802).
5912. **Le Scadenze sono la terza vista della sezione Economia**, accanto a Scambio e Registro (come 5901).
5913. **Il modulo per scrivere una scadenza sta chiuso** finché il Master non lo apre: la vista serve prima a vedere
  che cosa è scattato.
5914. **L'importo si scrive nella valuta più piccola, a valore**, e chi paga lo paga con le monete che ha; per pagare
  in un oggetto preciso (anche una moneta) lo si sceglie.
5915. **«Scattata N volte: si devono …» lo calcola il server** e la pagina lo mostra com'è, come il motivo per cui un
  pagamento non è avvenuto.
5916. **L'arretrato nella vista rimanda alle Richieste**: si decide lì, con gli altri tipi, non in un secondo posto.
5917. **Chiudere una scadenza chiede una conferma**; fermarla e riprenderla no, perché si disfa con un clic.
5918. **Il giro di prova nel browser usa due server temporanei** su un DB di prova fuori da `backend/`, aggiunti a
  `.claude/launch.json` e tolti a giro finito (come 5910).
