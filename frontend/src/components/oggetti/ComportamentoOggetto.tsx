/* Il posto del pacchetto B degli oggetti nella scheda di una definizione (Mondo → Catalogo → Oggetti).
   Il pacchetto C lo lascia vuoto di proposito: qui il pacchetto B monta i suoi editor, con gli stessi pezzi delle
   altre fonti, senza toccare il resto della scheda (pages/catalogo/Oggetti.tsx):
   - «Ciò che concede»: concessioni con la condizione «indossato» o «posseduto» (D164), come ConcessioniEditor;
   - «Statistiche che dà» (D113 §5), come StatisticheFonte;
   - «Uso»: la meccanica sulla definizione, il consumo dichiarato, le cariche (D165, D166).
   La definizione è indicata per id (`ogg.id` è la voce del catalogo, cioè la fonte). Un oggetto appena creato non ha
   ancora un id: finché non si salva la sezione dice che arriva dopo. */
import type { DefinizioneOggetto } from "../../api/oggetti";
import { Win } from "../Win";

export function ComportamentoOggetto({ ogg }: { ogg: DefinizioneOggetto | null }) {
  return (
    <Win title="Ciò che dà e l'uso" className="ogg-comportamento">
      <p className="small muted">
        {ogg
          ? "Ciò che l'oggetto concede (mentre è indossato o posseduto), le statistiche che dà e il suo uso arrivano con il prossimo passo degli oggetti."
          : "Salva l'oggetto: poi qui si scriverà ciò che concede, le statistiche che dà e il suo uso."}
      </p>
    </Win>
  );
}
