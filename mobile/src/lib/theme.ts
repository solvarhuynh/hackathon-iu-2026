import * as SecureStore from "expo-secure-store";
const key = "sn-theme";
export async function readTheme() {
  return SecureStore.getItemAsync(key);
}
export async function saveTheme(dark: boolean) {
  await SecureStore.setItemAsync(key, dark ? "dark" : "light");
}
