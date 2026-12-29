/** L'app installabile sul telefono (D727): registra public/sw.js, solo nella versione compilata. In sviluppo no:
 *  resterebbe attivo sull'indirizzo di vite. I browser lo ammettono solo su HTTPS o su localhost. */
export function registraApp(): void {
  if (!import.meta.env.PROD || !("serviceWorker" in navigator)) return;
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => { /* il programma funziona lo stesso, senza la schermata offline */ });
  });
}
