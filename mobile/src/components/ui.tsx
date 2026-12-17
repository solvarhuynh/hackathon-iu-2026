import React from "react";
import {
  Platform,
  Text,
  View,
  Pressable,
  RefreshControl,
  type TextStyle,
  type ViewStyle,
} from "react-native";
import Svg, { Defs, LinearGradient, Rect, Stop } from "react-native-svg";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { brandSpacing, scrollInsets } from "@/lib/insets";
import { SystemIcon } from "./symbol";
import type Ionicons from "@expo/vector-icons/Ionicons";
import {
  GlassView,
  isLiquidGlassAvailable,
  isGlassEffectAPIAvailable,
} from "expo-glass-effect";
import { useField } from "@/lib/context";
import Animated, {
  useReducedMotion,
  useSharedValue,
  useAnimatedScrollHandler,
  type SharedValue,
} from "react-native-reanimated";

export type Glyph = React.ComponentProps<typeof Ionicons>["name"];
export function Icon({
  name,
  size = 21,
  color,
}: {
  name: Glyph;
  size?: number;
  color?: string;
}) {
  const { c } = useField();
  return <SystemIcon name={name} color={color ?? c.ink} size={size} />;
}
export function Txt({
  children,
  size = 16,
  weight = "400",
  tone,
  style,
  lines,
}: {
  children: React.ReactNode;
  size?: number;
  weight?: TextStyle["fontWeight"];
  tone?: string;
  style?: TextStyle;
  lines?: number;
}) {
  const { c } = useField();
  return (
    <Text
      numberOfLines={lines}
      style={[
        {
          color: tone ?? c.ink,
          fontWeight: weight,
          fontSize: size,
          fontVariant: ["tabular-nums"],
          letterSpacing: size >= 28 ? -1 : size > 15 ? -0.3 : 0,
        },
        style,
      ]}
    >
      {children}
    </Text>
  );
}
export const line: ViewStyle = {
  flexDirection: "row",
  alignItems: "center",
  gap: 10,
};
export const apart: ViewStyle = { ...line, justifyContent: "space-between" };
export function Card({
  children,
  style,
}: {
  children: React.ReactNode;
  style?: ViewStyle;
}) {
  const { c } = useField();
  return (
    <View
      style={[
        {
          borderRadius: 24,
          borderCurve: "continuous",
          backgroundColor: c.panel,
          padding: 18,
          gap: 16,
        },
        style,
      ]}
    >
      {children}
    </View>
  );
}
export function Glass({
  children,
  style,
}: {
  children: React.ReactNode;
  style?: ViewStyle;
}) {
  const { c, dark, reduced } = useField();
  if (
    !reduced &&
    Platform.OS === "ios" &&
    isGlassEffectAPIAvailable() &&
    isLiquidGlassAvailable()
  )
    return (
      <GlassView
        colorScheme={dark ? "dark" : "light"}
        glassEffectStyle="regular"
        style={[{ overflow: "hidden", borderRadius: 28 }, style]}
      >
        {children}
      </GlassView>
    );
  return (
    <View
      style={[
        {
          borderRadius: 28,
          backgroundColor: reduced ? c.panel : c.glass,
          borderColor: c.line,
          borderWidth: 1,
        },
        Platform.OS === "web"
          ? ({ backdropFilter: "blur(22px) saturate(160%)" } as ViewStyle)
          : null,
        style,
      ]}
    >
      {children}
    </View>
  );
}
const AnimatedPress = Animated.createAnimatedComponent(Pressable);
export function Press({
  children,
  label,
  onPress,
  style,
  tabSelected,
  disabled = false,
}: {
  children: React.ReactNode;
  label: string;
  onPress: () => void;
  tabSelected?: boolean;
  style?: ViewStyle;
  disabled?: boolean;
}) {
  const reduced = useReducedMotion();
  const [pressed, press] = React.useState(false);
  return (
    <AnimatedPress
      accessibilityRole={tabSelected === undefined ? "button" : "tab"}
      accessibilityLabel={label}
      aria-selected={tabSelected}
      disabled={disabled}
      accessibilityState={{ disabled, selected: tabSelected }}
      onPress={onPress}
      onPressIn={() => press(true)}
      onPressOut={() => press(false)}
      style={[
        {
          minHeight: 44,
          minWidth: 44,
          justifyContent: "center",
          alignItems: "center",
          transitionProperty: ["opacity", "transform"],
          transitionDuration: pressed ? 65 : 145,
          transitionTimingFunction: "ease-out",
          opacity: disabled ? 0.5 : pressed ? 0.7 : 1,
          transform: [{ scale: pressed && !reduced ? 0.974 : 1 }],
        },
        style,
      ]}
    >
      {children}
    </AnimatedPress>
  );
}
export function Action({
  title,
  icon,
  onPress,
  disabled,
  quiet = false,
}: {
  title: string;
  icon?: Glyph;
  onPress: () => void;
  disabled?: boolean;
  quiet?: boolean;
}) {
  const { c } = useField();
  const fg = quiet ? c.ink : "#201004";
  return (
    <Press
      label={title}
      disabled={disabled}
      onPress={onPress}
      style={{
        ...line,
        paddingHorizontal: 12,
        minHeight: 52,
        backgroundColor: quiet ? c.raised : c.action,
        borderRadius: 28,
      }}
    >
      {icon && <Icon name={icon} color={fg} size={21} />}
      <Txt
        size={16}
        weight="600"
        tone={fg}
        style={{ textAlign: "center", flexShrink: 1 }}
      >
        {title}
      </Txt>
    </Press>
  );
}
export function SyncNotice() {
  const { c, error, expired, conflict, pending, busy, sync, reload, reset } =
    useField();
  if (!error && !expired && !pending) return null;
  return (
    <View
      accessibilityLiveRegion="polite"
      style={{
        ...apart,
        paddingHorizontal: 13,
        backgroundColor: c.raised,
        borderRadius: 18,
        minHeight: 44,
      }}
    >
      <Txt tone={c.ink} size={14} style={{ flex: 1, paddingVertical: 10 }}>
        {error ||
          (expired
            ? "Phiếu hết hạn. Bản lưu chỉ để xem."
            : busy
              ? "Đang gửi tiến độ…"
              : "Tiến độ chưa gửi")}
      </Txt>
      {!busy && (
        <Press
          label={expired ? "Đóng phiếu" : conflict ? "Tải lại" : "Thử lại"}
          onPress={expired ? reset : conflict ? reload : sync}
        >
          <Txt tone={c.accent} size={14} weight="600">
            {expired ? "Đóng phiếu" : conflict ? "Tải lại" : "Thử lại"}
          </Txt>
        </Press>
      )}
    </View>
  );
}
export function Page({
  title,
  children,
}: {
  title: string | React.ComponentType<{ progress: SharedValue<number> }>;
  children: React.ReactNode;
}) {
  const { c, sync, practice, error, expired, sheet } = useField();
  const safe = useSafeAreaInsets();
  const Header = typeof title === "string" ? null : title;
  const insets = scrollInsets(Platform.OS, safe, !!Header);
  const [height, setHeight] = React.useState(57);
  const progress = useSharedValue(0);
  // NativeTabs adjusts the first iOS scroll view by the status bar inset.
  // The overlay lives outside it, so its origin is the screen edge.
  const offset = Platform.OS === "ios" ? safe.top : 0;
  const scroll =
    React.useRef<React.ComponentRef<typeof Animated.ScrollView>>(null);
  const hasNotice = Boolean(error || expired);
  // A new ticket or a sync failure needs to be readable above the fold.
  // Never reposition the page just because a progress update arrived.
  React.useEffect(() => {
    if (!Header) return;
    const frame = requestAnimationFrame(() => {
      scroll.current?.scrollTo({ y: -offset, animated: false });
    });
    return () => cancelAnimationFrame(frame);
  }, [Header, hasNotice, offset, sheet.created, sheet.name]);
  const track = useAnimatedScrollHandler((event) => {
    progress.value = Math.min(
      1,
      Math.max(0, (event.contentOffset.y + offset) / 40),
    );
  });
  return (
    <View style={{ flex: 1, backgroundColor: c.bg }}>
      <Animated.ScrollView
        ref={scroll}
        contentInsetAdjustmentBehavior={insets.behavior}
        automaticallyAdjustKeyboardInsets
        keyboardShouldPersistTaps="handled"
        onScroll={Header ? track : undefined}
        scrollEventThrottle={16}
        style={{ flex: 1 }}
        refreshControl={
          practice ? undefined : (
            <RefreshControl
              refreshing={false}
              onRefresh={() => void sync()}
              progressViewOffset={
                Header && Platform.OS === "android" ? height + brandSpacing : 0
              }
              tintColor={c.accent}
            />
          )
        }
        contentContainerStyle={{
          paddingTop: insets.top + (Header ? height + 14 : 0),
          paddingBottom: insets.bottom,
          paddingHorizontal: 20,
          alignSelf: "center",
          width: "100%",
          maxWidth: 690,
          gap: Header ? 12 : 16,
        }}
      >
        {typeof title === "string" && (
          <Txt size={34} weight="700" style={{ letterSpacing: -1.2 }}>
            {title}
          </Txt>
        )}
        <SyncNotice />
        {children}
      </Animated.ScrollView>
      {safe.top > 0 && (
        <View
          pointerEvents="none"
          style={{ position: "absolute", top: 0, width: "100%" }}
        >
          <Svg width="100%" height={safe.top + 15}>
            <Defs>
              <LinearGradient id="statusFade" x1="0" y1="0" x2="0" y2="1">
                <Stop offset="0" stopColor={c.bg} />
                <Stop offset="0.66" stopColor={c.bg} stopOpacity={0.99} />
                <Stop offset="1" stopColor={c.bg} stopOpacity={0} />
              </LinearGradient>
            </Defs>
            <Rect width="100%" height="100%" fill="url(#statusFade)" />
          </Svg>
        </View>
      )}
      {Header && (
        <View
          pointerEvents="box-none"
          onLayout={(e) => setHeight(e.nativeEvent.layout.height)}
          style={{
            position: "absolute",
            top: safe.top + brandSpacing,
            width: "100%",
            maxWidth: 690,
            alignSelf: "center",
            paddingHorizontal: 20,
          }}
        >
          <Header progress={progress} />
        </View>
      )}
    </View>
  );
}
