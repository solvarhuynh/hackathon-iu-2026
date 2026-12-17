const key = "sn-theme";
export async function readTheme() {
  return localStorage.getItem(key);
}
export async function saveTheme(dark: boolean) {
  localStorage.setItem(key, dark ? "dark" : "light");
}
