/* D486: l'icona di una classe, scelta dal Master fra quelle che il programma disegna (il vocabolario è sul server,
   `classi.ICONE`). Il colore è quello della classe; una chiave che qui non c'è, o vuota, mostra l'iniziale del nome. */

const DISEGNI: Record<string, JSX.Element> = {
  scudo: <><path d="M16 3l11 4v8c0 7-5 12-11 14C10 27 5 22 5 15V7z" fill="currentColor" /><path d="M16 8v15M11 13h10" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" /></>,
  pugnale: <><path d="M8 26L22 8l2 2L10 28z" fill="currentColor" /><path d="M20 6l6 6" stroke="currentColor" strokeWidth="3" strokeLinecap="round" /><circle cx="24" cy="24" r="4" fill="none" stroke="currentColor" strokeWidth="2" /></>,
  sole: <><circle cx="16" cy="16" r="6" fill="currentColor" /><path d="M16 3v4M16 25v4M3 16h4M25 16h4M7 7l3 3M22 22l3 3M25 7l-3 3M10 22l-3 3" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" /></>,
  stella: <path d="M16 3l3.5 8.5L28 13l-6.5 5.5L23.5 28 16 23l-7.5 5 2-9.5L4 13l8.5-1.5z" fill="currentColor" />,
  libro: <><path d="M5 7c4-2 8-2 11 1v18c-3-3-7-3-11-1z" fill="currentColor" /><path d="M27 7c-4-2-8-2-11 1v18c3-3 7-3 11-1z" fill="currentColor" opacity=".7" /></>,
  fiamma: <path d="M16 3c1 6 9 9 9 17a9 9 0 0 1-18 0c0-5 3-7 4-11 2 3 2 5 4 6 2-4 1-8 1-12z" fill="currentColor" />,
  foglia: <><path d="M6 26C6 13 14 5 27 5c0 13-8 21-21 21z" fill="currentColor" /><path d="M6 26L19 13" stroke="#fff" strokeWidth="2" strokeLinecap="round" /></>,
  teschio: <><path d="M16 4C9 4 5 9 5 15c0 4 2 6 4 7v5h14v-5c2-1 4-3 4-7 0-6-4-11-11-11z" fill="currentColor" /><circle cx="12" cy="15" r="2.6" fill="#fff" /><circle cx="20" cy="15" r="2.6" fill="#fff" /></>,
  arco: <><path d="M9 4c10 3 14 9 14 12s-4 9-14 12" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" /><path d="M9 4v24M5 16h22" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" /></>,
  pugno: <><rect x="7" y="9" width="18" height="14" rx="4" fill="currentColor" /><path d="M12 9v6M17 9v6M22 9v6" stroke="#fff" strokeWidth="1.6" /><rect x="10" y="23" width="12" height="5" rx="1.5" fill="currentColor" /></>,
};

/** Le icone che il programma sa disegnare (le stesse chiavi del server). */
export const ICONE_DISEGNATE = Object.keys(DISEGNI);

export function IconaClasse({ icona, nome, colore, size = 32, className }: {
  icona: string; nome: string; colore: string; size?: number; className?: string;
}) {
  const col = colore || "var(--muted)";
  const d = DISEGNI[icona];
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 32 32" style={{ color: col, flex: "none" }} aria-hidden="true">
      {d ?? (
        <>
          <circle cx="16" cy="16" r="13" fill="currentColor" />
          <text x="16" y="21.5" textAnchor="middle" fontSize="15" fontWeight="700" fill="#fff">{(nome.trim()[0] ?? "?").toUpperCase()}</text>
        </>
      )}
    </svg>
  );
}
