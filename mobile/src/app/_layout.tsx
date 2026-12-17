import { Slot } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useLayoutEffect, useMemo } from "react";
import { ActivityIndicator, Appearance, Platform, View } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { Provider, useField } from "@/lib/context";
import {
  ThemeProvider,
  DarkTheme,
  DefaultTheme,
} from "expo-router/react-navigation";
import { Txt } from "@/components/ui";
function Shell() {
  const { ready, c, dark } = useField();
  const scheme = dark ? "dark" : "light";
  const theme = useMemo(() => {
    const base = dark ? DarkTheme : DefaultTheme;
    return {
      ...base,
      colors: {
        ...base.colors,
        background: c.bg,
        card: c.panel,
        text: c.ink,
        primary: c.accent,
        border: c.line,
      },
    };
  }, [c, dark]);
  useLayoutEffect(() => {
    if (!ready) return;
    // UIKit draws the tab bar, keyboard and glass outside React Navigation.
    if (Platform.OS !== "web") {
      Appearance.setColorScheme(scheme);
      return;
    }
    const root = document.documentElement;
    root.style.colorScheme = scheme;
    root.style.backgroundColor = document.body.style.backgroundColor = c.bg;
    let meta = document.querySelector<HTMLMetaElement>(
      'meta[name="theme-color"]',
    );
    if (!meta) {
      meta = document.createElement("meta");
      meta.name = "theme-color";
      document.head.appendChild(meta);
    }
    meta.content = c.bg;
  }, [ready, scheme, c]);
  return (
    <ThemeProvider value={theme}>
      <StatusBar style={dark ? "light" : "dark"} />
      {ready ? (
        <Slot />
      ) : (
        <View
          style={{
            flex: 1,
            backgroundColor: c.bg,
            alignItems: "center",
            justifyContent: "center",
            gap: 14,
          }}
        >
          <ActivityIndicator color={c.accent} />
          <Txt>Đang mở phiếu cắt…</Txt>
        </View>
      )}
    </ThemeProvider>
  );
}
export default function Root() {
  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <Provider>
        <Shell />
      </Provider>
    </GestureHandlerRootView>
  );
}
