export function useIsMac() {
  return /mac|iphone|ipad|ipod/i.test(navigator.platform);
}
