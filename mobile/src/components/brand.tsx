import { BlurView } from "expo-blur";
import Animated, {
  useAnimatedStyle,
  useReducedMotion,
  type SharedValue,
} from "react-native-reanimated";
import { useEffect, useState } from "react";
import {
  ActivityIndicator,
  AppState,
  Platform,
  type ViewStyle,
  Text,
  View,
  useWindowDimensions,
} from "react-native";
import { useField } from "@/lib/context";
import { greeting } from "@/lib/model";
import { Glass, Icon, Press, Txt, line } from "./ui";

function Welcome() {
  const { c } = useField();
  const [text, setText] = useState(() => greeting(new Date().getHours()));
  useEffect(() => {
    const update = () => setText(greeting(new Date().getHours()));
    const timer = setInterval(update, 30000);
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "active") update();
    });
    return () => {
      clearInterval(timer);
      subscription.remove();
    };
  }, []);
  return (
    <Txt size={14} tone={c.muted} style={{ letterSpacing: -0.18 }}>
      {text}, <Text style={{ color: c.ink, fontWeight: "600" }}>ShipCODE</Text>
    </Txt>
  );
}
export function Brand({ progress }: { progress: SharedValue<number> }) {
  const { c, dark, toggle, sync, busy, practice, reduced } = useField();
  const { width, fontScale } = useWindowDimensions();
  const compact = width < 370;
  const size = compact ? 47 : 57;
  const stacked =
    width - 40 - size - (practice ? 46 : 90) - 18 < 180 * fontScale;
  const reduceMotion = useReducedMotion();
  const scale = Math.min(fontScale, 1.2);
  const rowHeight = Math.max(size, (stacked ? 37 : 54) * scale);
  const lift = useAnimatedStyle(() => ({
    transform: [
      { translateY: reduceMotion ? 0 : -progress.value * (rowHeight / 2 - 16) },
    ],
  }));
  const background = useAnimatedStyle(() => ({
    opacity: Math.min(1, progress.value * 1.85),
  }));
  const mark = useAnimatedStyle(() => ({
    transform: [
      { scale: reduceMotion ? 1 : 1 - progress.value * (1 - 36 / size) },
    ],
  }));
  const name = useAnimatedStyle(() => ({
    transform: [
      { translateX: reduceMotion ? 0 : -(size - 40) * progress.value },
      { translateY: reduceMotion || stacked ? 0 : 9 * scale * progress.value },
      { scale: reduceMotion ? 1 : 1 - progress.value * 0.27 },
    ],
  }));
  const greetingStyle = useAnimatedStyle(() => ({
    opacity: Math.max(0, 1 - progress.value * 2.5),
  }));
  const pillWidth = reduceMotion
    ? size + 38 + 138 * scale
    : 70 + (compact ? 86 : 101) * scale;
  const pillHeight = reduceMotion ? rowHeight + 8 : 46;
  return (
    <Animated.View pointerEvents="box-none" style={[{ gap: 5 }, lift]}>
      <View
        pointerEvents="box-none"
        style={{ ...line, gap: 9, minHeight: rowHeight }}
      >
        <View pointerEvents="none" style={{ flex: 1, ...line, gap: 9 }}>
          <Animated.View
            style={[
              {
                position: "absolute",
                left: -6,
                top: "50%",
                marginTop: -pillHeight / 2,
                height: pillHeight,
                width: pillWidth,
                maxWidth: "100%",
                borderRadius: pillHeight / 2,
                overflow: "hidden",
                backgroundColor:
                  reduced || Platform.OS === "android" ? c.panel : c.glass,
              },
              Platform.OS === "web" && !reduced
                ? ({ backdropFilter: "blur(24px) saturate(155%)" } as ViewStyle)
                : null,
              background,
            ]}
          >
            {Platform.OS === "ios" && !reduced && (
              <BlurView
                intensity={78}
                tint={dark ? "systemMaterialDark" : "systemMaterialLight"}
                style={{ flex: 1 }}
              />
            )}
          </Animated.View>
          <Animated.Image
            source={require("../../assets/shipcode.png")}
            accessibilityLabel="ShipCODE"
            resizeMode="contain"
            style={[
              { width: size, height: size, transformOrigin: "left center" },
              mark,
            ]}
          />
          <View style={{ flex: 1, gap: 1 }}>
            <Animated.View style={[{ transformOrigin: "left center" }, name]}>
              <Text
                accessibilityRole="header"
                style={{
                  color: c.ink,
                  fontWeight: "700",
                  fontSize: compact ? 24 : 29,
                  letterSpacing: -1.1,
                }}
                numberOfLines={1}
                maxFontSizeMultiplier={1.2}
                adjustsFontSizeToFit
                minimumFontScale={0.72}
              >
                Seam<Text style={{ color: c.accent }}>Nest</Text>
              </Text>
            </Animated.View>
            {!stacked && (
              <Animated.View style={greetingStyle}>
                <Welcome />
              </Animated.View>
            )}
          </View>
        </View>
        <Glass style={{ ...line, gap: 0 }}>
          {!practice && (
            <Press label="Đồng bộ" disabled={busy} onPress={sync}>
              {busy ? (
                <ActivityIndicator color={c.ink} />
              ) : (
                <Icon name="refresh-outline" />
              )}
            </Press>
          )}
          <Press label={dark ? "Chế độ sáng" : "Chế độ tối"} onPress={toggle}>
            <Icon name={dark ? "sunny-outline" : "moon-outline"} />
          </Press>
        </Glass>
      </View>
      {stacked && (
        <Animated.View pointerEvents="none" style={greetingStyle}>
          <Welcome />
        </Animated.View>
      )}
    </Animated.View>
  );
}
