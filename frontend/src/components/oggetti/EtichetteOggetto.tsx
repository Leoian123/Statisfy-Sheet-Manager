/* Le etichette che un oggetto (o un'opera) porta (D477, solo Master): un modificatore «per gli oggetti con questa
   etichetta» vale per lui. Serve a esentare un personaggio dai requisiti di certi oggetti soltanto, anche di uno solo
   (D649). Ogni scelta si salva subito, per id. */
import { useEffect, useState } from "react";
import { catalogoApi, type EtichettaDef } from "../../api/catalogo";
import { errorText } from "../../api/client";
import { altezza, Scelte } from "../catalogo/Comuni";
import { Win } from "../Win";

export function EtichetteOggetto({ id, nome }: { id: number; nome: string }) {
  const [tutte, setTutte] = useState<EtichettaDef[] | null>(null);
  const [sue, setSue] = useState<number[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    Promise.all([catalogoApi.etichette(), catalogoApi.etichettePortate(id)])
      .then(([e, p]) => { if (vivo) { setTutte(e.etichette); setSue(p.etichette); } })
      .catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, [id]);
  async function cambia(v: string[]) {
    setBusy(true); setErr(null);
    try { setSue((await catalogoApi.impostaEtichettePortate(id, v.map(Number))).etichette); }
    catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  const voci = (tutte ?? []).filter((e) => !e.archiviata || sue.includes(e.id));
  return (
    <Win title={`Etichette · ${nome}`}>
      {err && <p className="small warn-t" role="alert">{err}</p>}
      {tutte && voci.length === 0 && <p className="small muted">Nessuna etichetta nel catalogo: si creano in Catalogo → Etichette.</p>}
      {voci.length > 0 && (
        <div className="scroll-y" style={altezza("160px")}>
          <Scelte legenda="Che etichette porta" opzioni={voci.map((e) => ({ key: String(e.id), label: e.nome, title: e.descrizione || e.nome }))}
                  scelte={sue.map(String)} disabled={busy} onChange={(v) => void cambia(v)} />
        </div>
      )}
      <p className="hint">Per esentare qualcuno dai requisiti di questo oggetto soltanto: dagli una passiva o uno status che cambia «Quota dei requisiti» per un'etichetta che porta solo lui. Si salva subito.</p>
    </Win>
  );
}
