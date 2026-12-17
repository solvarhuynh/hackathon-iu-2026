import { NativeTabs } from "expo-router/native-tabs";
import { Slot, router, usePathname } from "expo-router";
import Animated, { useReducedMotion } from "react-native-reanimated";
import { Platform, View } from "react-native";
import { useField } from "@/lib/context";
import { Glass, Press, Icon, Txt, line } from "@/components/ui";
const tabs = [
  ["index", "Phiếu cắt", "doc.text.fill", "description", "document-text"],
  ["board", "Sơ đồ", "square.grid.2x2.fill", "grid_view", "grid"],
  ["work", "Tiến độ", "checklist", "checklist", "list"],
  ["scan", "Quét QR", "qrcode.viewfinder", "qr_code_scanner", "scan"],
] as const;
function WebDock() {
  const path = usePathname();
  const { c, dark } = useField();
  const reduce = useReducedMotion();
  const activeIndex = Math.max(
    0,
    tabs.findIndex(([name]) => path === (name === "index" ? "/" : "/" + name)),
  );
  return (
    <View style={{ flex: 1, backgroundColor: c.bg }}>
      <Slot />
      <Glass
        style={{
          backgroundColor: c.dock,
          position: "absolute",
          alignSelf: "center",
          bottom: 14,
          padding: 5,
          width: "91%",
          maxWidth: 420,
          borderRadius: 38,
          boxShadow: dark ? "0 5px 26px #0007" : "0 5px 22px #23233224",
        }}
      >
        <View accessibilityRole="tablist" style={{ ...line, gap: 0 }}>
          <Animated.View
            pointerEvents="none"
            style={{
              position: "absolute",
              top: 0,
              bottom: 0,
              width: "25%",
              left: `${25 * activeIndex}%`,
              borderRadius: 28,
              backgroundColor: c.indicator,
              transitionProperty: "left",
              transitionDuration: reduce ? 0 : 240,
              transitionTimingFunction: "ease-out",
            }}
          />
          {tabs.map(([route, text, , , icon], i) => {
            const href = route === "index" ? "/" : "/" + route,
              active = activeIndex === i;
            const tone = active ? c.accent : c.ink;
            return (
              <Press
                key={route}
                label={text}
                tabSelected={active}
                onPress={() => router.navigate(href)}
                style={{
                  flex: 1,
                  gap: 3,
                  minHeight: 54,
                  borderRadius: 28,
                }}
              >
                <Icon name={icon} color={tone} size={23} />
                <Txt size={11} tone={tone} weight="600">
                  {text}
                </Txt>
              </Press>
            );
          })}
        </View>
      </Glass>
    </View>
  );
}
export default function Navigation() {
  const { c, dark, reduced } = useField();
  if (Platform.OS === "web") return <WebDock />;
  return (
    <NativeTabs
      tintColor={c.accent}
      iconColor={{ default: c.ink, selected: c.accent }}
      labelStyle={{ default: { color: c.ink }, selected: { color: c.accent } }}
      backgroundColor={reduced || Platform.OS === "android" ? c.panel : c.dock}
      blurEffect={
        reduced ? "none" : dark ? "systemMaterialDark" : "systemMaterialLight"
      }
      shadowColor={c.line}
      indicatorColor={c.indicator}
      disableTransparentOnScrollEdge
    >
      {tabs.map(([name, label, sf, md]) => (
        <NativeTabs.Trigger
          key={name}
          name={name}
          contentStyle={{ backgroundColor: c.bg }}
        >
          <NativeTabs.Trigger.Icon sf={sf} md={md} />
          <NativeTabs.Trigger.Label>{label}</NativeTabs.Trigger.Label>
        </NativeTabs.Trigger>
      ))}
    </NativeTabs>
  );
}
