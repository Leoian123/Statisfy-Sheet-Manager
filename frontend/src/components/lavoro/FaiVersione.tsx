/* Una versione di una ricetta che si sa (D671, D718): si sceglie che cosa migliora e che cosa peggiora, poi la si fa a mano. Che cosa si
   può spostare, di quanto, e perché no, lo dice il server. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { lavoroApi, type SaFare, type SezVersioni } from "../../api/lavoro";
import { mancaVersione, vociVersione } from "../../lib/lavoro";
import type { RifPortatore } from "../../lib/portatori";
import { InlineError, Loading } from "../Status";
import { ApriLavoro } from "./ApriLavoro";

export function FaiVersione({ chi, p, luogo, chiudi, onAperto }: { chi: RifPortatore; p: SaFare["progetti"][number]; luogo: number | null; chiudi: () => void; onAperto: (id: number) => void }) {
  const { tipo, id } = chi;
  const [voci, setVoci] = useState<SezVersioni["voci"] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [migliora, setMigliora] = useState("");
  const [peggiora, setPeggiora] = useState("");
  useEffect(() => {
    let vivo = true;
    lavoroApi.versioni({ tipo, id }, p.id).then((r) => { if (vivo) setVoci(r.voci); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [tipo, id, p.id]);
  const campo = (verso: "migliora" | "peggiora", nome: string, value: string, set: (v: string) => void, altra: string) => (
    <div className="field"><label className="label" htmlFor={`lv-v-${verso}`}>{nome}</label>
      <select className="input" id={`lv-v-${verso}`} value={value} onChange={(e) => set(e.target.value)}>
        <option value="">— scegli —</option>
        {vociVersione(voci ?? [], verso, altra).map((v) => <option key={v.voce} value={v.voce} disabled={v.ferma}>{v.testo}</option>)}
      </select></div>
  );
  return (
    <ApriLavoro chi={chi} progetti={[p]} fisso={p.id} copie={p.copie} cerca={p.raccoglie ? p.base_id : null} luogo={luogo} smonta={p.smonta}
                versione={{ migliora, peggiora }} guasto={mancaVersione(migliora, peggiora)} chiudi={chiudi} onAperto={onAperto}>
      {voci ? <>{campo("migliora", "Che cosa migliora", migliora, setMigliora, peggiora)}{campo("peggiora", "Che cosa peggiora", peggiora, setPeggiora, migliora)}</> : !err && <Loading />}
      <p className="small muted">Si fa a mano, pezzo per pezzo. Se riesce la ricetta nuova è tua; se va male perdi i materiali, e quella che sai resta.</p>
      <InlineError message={err} />
    </ApriLavoro>
  );
}
