import React, { useCallback, useEffect, useState } from "react";
import { router } from "expo-router";
import { Platform, View } from "react-native";
import { Gesture, GestureDetector } from "react-native-gesture-handler";
import Animated, {
  useSharedValue,
  useAnimatedStyle,
  withSpring,
  ReduceMotion,
  cancelAnimation,
} from "react-native-reanimated";
import { scheduleOnRN } from "react-native-worklets";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Fabric } from "@/components/fabric";
import {
  Txt,
  line,
  apart,
  Icon,
  Press,
  Glass,
  SyncNotice,
} from "@/components/ui";
import { hit, code, number, spot } from "@/lib/model";
import { useField } from "@/lib/context";

const clamp = (x: number, limit: number) => {
  "worklet";
  return Math.min(limit, Math.max(-limit, x));
};
const spring = {
  duration: 330,
  dampingRatio: 1,
  reduceMotion: ReduceMotion.System,
};
export default function Board() {
  const {
    sheet: s,
    selected,
    ids,
    select,
    c,
    blocked,
    mark,
    picked,
    centerAt,
    setCenterAt,
    setDraftAt,
  } = useField();
  const safe = useSafeAreaInsets();
  const [box, setBox] = useState({ width: 0, height: 0 });
  const vertical = s.L > s.W === box.height > box.width;
  const ratio = vertical ? s.W / s.L : s.L / s.W;
  const width = Math.min(box.width, box.height * ratio),
    height = width / ratio;
  const x = useSharedValue(0),
    y = useSharedValue(0),
    z = useSharedValue(1);
  const x0 = useSharedValue(0),
    y0 = useSharedValue(0),
    z0 = useSharedValue(1),
    fx = useSharedValue(0),
    fy = useSharedValue(0);
  const reset = useCallback(() => {
    x.set(0);
    y.set(0);
    z.set(1);
  }, [x, y, z]);
  useEffect(() => {
    if (!height || !width) return;
    const level = Math.min(
      3,
      Math.max(1, box.width / width, box.height / height),
    );
    z.set(level);
    x.set(0);
    y.set(0);
  }, [x, y, z, width, height, box.width, box.height, s.placements]);
  useEffect(() => {
    if (centerAt === null || !width || !height) return;
    const pos = spot(s, centerAt, vertical);
    if (pos) {
      const level = Math.min(
        4,
        Math.max(2, box.width / width, box.height / height),
      );
      z.set(level);
      x.set(
        clamp(
          (0.5 - pos.x) * width * level,
          Math.max(0, (width * level - box.width) / 2),
        ),
      );
      y.set(
        clamp(
          (0.5 - pos.y) * height * level,
          Math.max(0, (height * level - box.height) / 2),
        ),
      );
    }
    setCenterAt(null);
  }, [
    centerAt,
    setCenterAt,
    vertical,
    s,
    width,
    height,
    box.width,
    box.height,
    x,
    y,
    z,
  ]);
  const locator = useAnimatedStyle(() => {
    const field = Math.max(1, height * z.get());
    const length = Math.min(1, box.height / field);
    return {
      transform: [{ translateY: (-y.get() / field) * 124 }, { scaleY: length }],
    };
  });
  const pick = useCallback(
    (a: number, b: number) => {
      const piece = hit(s, a, b, vertical);
      select(piece?.set_id ?? null, piece ? s.placements.indexOf(piece) : null);
    },
    [s, select, vertical],
  );
  const tap = Gesture.Tap().onEnd((e, ok) => {
    if (!ok) return;
    scheduleOnRN(
      pick,
      0.5 + (e.x - box.width / 2 - x.get()) / (width * z.get()),
      0.5 + (e.y - box.height / 2 - y.get()) / (height * z.get()),
    );
  });
  function animate(by: number) {
    const level = Math.max(1, Math.min(9, z.get() * by));
    x.set(
      withSpring(
        clamp(
          (x.get() * level) / z.get(),
          Math.max(0, (width * level - box.width) / 2),
        ),
        spring,
      ),
    );
    y.set(
      withSpring(
        clamp(
          (y.get() * level) / z.get(),
          Math.max(0, (height * level - box.height) / 2),
        ),
        spring,
      ),
    );
    z.set(withSpring(level, spring));
  }
  const pan = Gesture.Pan()
    .maxPointers(1)
    .minDistance(6)
    .onStart(() => {
      cancelAnimation(x);
      cancelAnimation(y);
      x0.set(x.get());
      y0.set(y.get());
    })
    .onUpdate((e) => {
      const a = Math.max(0, (width * z.get() - box.width) / 2),
        b = Math.max(0, (height * z.get() - box.height) / 2);
      const u = x0.get() + e.translationX,
        v = y0.get() + e.translationY;
      x.set(clamp(u, a) * 0.86 + u * 0.14);
      y.set(clamp(v, b) * 0.86 + v * 0.14);
    })
    .onFinalize((e, ok) => {
      if (!ok) return;
      const a = Math.max(0, (width * z.get() - box.width) / 2),
        b = Math.max(0, (height * z.get() - box.height) / 2);
      x.set(
        withSpring(clamp(x.get() + e.velocityX * 0.11, a), {
          ...spring,
          velocity: e.velocityX,
          overshootClamping: true,
        }),
      );
      y.set(
        withSpring(clamp(y.get() + e.velocityY * 0.11, b), {
          ...spring,
          velocity: e.velocityY,
          overshootClamping: true,
        }),
      );
    });
  const pinch = Gesture.Pinch()
    .onStart((e) => {
      cancelAnimation(z);
      cancelAnimation(x);
      cancelAnimation(y);
      z0.set(z.get());
      x0.set(x.get());
      y0.set(y.get());
      fx.set(e.focalX - box.width / 2);
      fy.set(e.focalY - box.height / 2);
    })
    .onUpdate((e) => {
      const level = Math.max(1, Math.min(9, z0.get() * e.scale));
      z.set(level);
      x.set(
        clamp(
          e.focalX - box.width / 2 - ((fx.get() - x0.get()) * level) / z0.get(),
          Math.max(0, (width * level - box.width) / 2),
        ),
      );
      y.set(
        clamp(
          e.focalY -
            box.height / 2 -
            ((fy.get() - y0.get()) * level) / z0.get(),
          Math.max(0, (height * level - box.height) / 2),
        ),
      );
    });
  const style = useAnimatedStyle(() => ({
    transform: [
      { translateX: x.get() },
      { translateY: y.get() },
      { scale: z.get() },
    ],
  }));
  const sel = selected === null ? -1 : ids.indexOf(selected);
  const done = selected !== null && s.completed.includes(selected);
  return (
    <View
      style={{
        flex: 1,
        paddingTop: safe.top + 19,
        paddingHorizontal: 15,
        paddingBottom: Platform.OS === "web" ? 96 : safe.bottom + 67,
        backgroundColor: c.bg,
        gap: 12,
      }}
    >
      <View style={apart}>
        <Txt
          style={{ paddingLeft: 5, flex: 1 }}
          size={box.width > 0 && box.width < 320 && picked !== null ? 27 : 34}
          weight="700"
        >
          Sơ đồ
        </Txt>
        <Glass style={{ ...line, gap: 0 }}>
          {picked !== null && (
            <Press
              label="Báo lỗi mảnh này"
              disabled={blocked}
              onPress={() => {
                setDraftAt(picked);
                router.navigate("/work");
              }}
            >
              <Icon name="flag-outline" color={c.accent} />
            </Press>
          )}
          <Press label="Thu nhỏ" onPress={() => animate(1 / 1.7)}>
            <Icon name="remove" />
          </Press>
          <Press label="Vừa màn hình" onPress={reset}>
            <Icon name="contract-outline" size={19} />
          </Press>
          <Press label="Phóng to" onPress={() => animate(1.7)}>
            <Icon name="add" />
          </Press>
        </Glass>
      </View>
      <SyncNotice />
      <GestureDetector
        gesture={Gesture.Race(pinch, pan, tap)}
        touchAction="none"
      >
        <View
          collapsable={false}
          accessibilityLabel="Vùng vải"
          onLayout={(e) => setBox(e.nativeEvent.layout)}
          style={{
            flex: 1,
            alignItems: "center",
            justifyContent: "center",
            borderRadius: 21,
            overflow: "hidden",
            backgroundColor: c.mat,
          }}
        >
          {width > 0 && (
            <Animated.View
              pointerEvents="none"
              style={[{ width, height, backgroundColor: "#222224" }, style]}
            >
              <Fabric
                sheet={s}
                vertical={vertical}
                selected={selected}
                picked={picked}
              />
            </Animated.View>
          )}
          {height > 0 && vertical && (
            <View
              pointerEvents="none"
              style={{
                position: "absolute",
                right: 10,
                bottom: 12,
                padding: 4,
                backgroundColor: "#151518cf",
                borderWidth: 1,
                borderColor: "#ffffff55",
                borderRadius: 10,
              }}
            >
              <View style={{ width: 31, height: 124 }}>
                <Fabric sheet={s} vertical all />
                <Animated.View
                  style={[
                    {
                      position: "absolute",
                      height: 124,
                      width: 31,
                      top: 0,
                      borderRadius: 2,
                      backgroundColor: "#ffffff3b",
                      borderColor: "#fff",
                      borderWidth: 2,
                    },
                    locator,
                  ]}
                />
              </View>
            </View>
          )}
        </View>
      </GestureDetector>
      <View
        style={{ ...apart, justifyContent: "center", gap: 3, minHeight: 53 }}
      >
        <Press
          label="Bộ trước"
          onPress={() => select(ids[sel <= 0 ? ids.length - 1 : sel - 1])}
        >
          <Icon name="chevron-back" />
        </Press>
        <Press
          label="Hiện tất cả"
          style={{ flex: 1, gap: 3 }}
          onPress={() => select(null)}
        >
          <Txt weight="600" size={17}>
            {selected === null
              ? `Tất cả ${s.n} bộ`
              : `Bộ ${code(selected)} · ${s.placements.filter((p) => p.set_id === selected).length} mảnh`}
          </Txt>
          <Txt size={13} tone={c.muted} lines={1}>
            {selected === null
              ? `${number(s.L)} × ${number(s.W)} mm`
              : picked !== null
                ? s.placements[picked]?.piece_id
                : "Hiện tất cả"}
          </Txt>
        </Press>
        <Press
          label="Bộ sau"
          onPress={() => select(ids[(sel + 1) % ids.length])}
        >
          <Icon name="chevron-forward" />
        </Press>
        {selected !== null && (
          <Press
            disabled={blocked}
            label={done ? "Hoàn tác" : "Đã cắt"}
            style={{
              ...line,
              borderRadius: 24,
              paddingHorizontal: 12,
              backgroundColor: done ? c.raised : c.action,
            }}
            onPress={() => mark(selected)}
          >
            <Txt size={14} weight="600" tone={done ? c.ink : "#121212"}>
              {done ? "Hoàn tác" : "Đã cắt"}
            </Txt>
          </Press>
        )}
      </View>
    </View>
  );
}
