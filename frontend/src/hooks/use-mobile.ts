import { useSyncExternalStore } from "react";
const query = "(max-width: 767px)";
function subscribe(sync: () => void) {
  const media = window.matchMedia(query);
  media.addEventListener("change", sync);
  return () => media.removeEventListener("change", sync);
}
export function useIsMobile() {
  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia(query).matches,
    () => false,
  );
}
