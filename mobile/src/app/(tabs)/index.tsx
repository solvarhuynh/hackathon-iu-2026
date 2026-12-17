import { View, useWindowDimensions } from "react-native";
import { router } from "expo-router";
import Svg, { Circle } from "react-native-svg";
import { useField } from "@/lib/context";
import {
  Txt,
  Page,
  Icon,
  Press,
  apart,
  line,
  Action,
  Card,
} from "@/components/ui";
import { Brand } from "@/components/brand";
import { PatternArt } from "@/components/pattern";
import { Fabric } from "@/components/fabric";
import { code, label, number, wasteM2 } from "@/lib/model";

export default function Home() {
  const {
    sheet: s,
    ids,
    c,
    practice,
    blocked,
    mark,
    select,
    dark,
  } = useField();
  const { width, fontScale } = useWindowDimensions();
  const small = width < 370 || fontScale > 1.22;
  const count = s.completed.length,
    next = ids.find((id) => !s.completed.includes(id));
  const open = () => {
    select(null);
    router.navigate("/board");
  };
  const work = () => router.navigate("/work");
  const stats = [
    ["Số bộ", number(s.n)],
    ["Số mảnh", number(s.placements.length)],
    ["Tận dụng", number(s.util * 100, 2) + "%"],
  ];
  return (
    <Page title={Brand}>
      <View
        style={{
          borderRadius: 29,
          borderCurve: "continuous",
          backgroundColor: dark ? "#211f1e" : "#fff",
          overflow: "hidden",
        }}
      >
        <Press
          label="Mở sơ đồ cắt"
          onPress={open}
          style={{ width: "100%", overflow: "hidden", alignItems: "stretch" }}
        >
          <View
            style={{
              position: "absolute",
              right: -6,
              top: 0,
              bottom: 0,
              width: small ? "45%" : "53%",
            }}
            pointerEvents="none"
          >
            <PatternArt />
          </View>
          <View
            style={{
              padding: 20,
              alignItems: "flex-start",
              gap: 5,
              width: "68%",
            }}
          >
            <Txt weight="500" size={14} tone={c.muted}>
              {practice ? "Thực hành" : "Đang sản xuất"}
            </Txt>
            <Txt
              lines={2}
              size={small ? 23 : 28}
              weight="700"
              style={{ letterSpacing: -0.8 }}
            >
              {label(s.name)}
            </Txt>
            <Txt size={14} tone={c.muted}>
              {number(s.L)} × {number(s.W)} mm
            </Txt>
            <View
              style={{
                ...line,
                gap: 5,
                marginTop: 10,
                backgroundColor: dark ? "#ffffff17" : "#f2f2f7",
                borderRadius: 24,
                paddingVertical: 9,
                paddingHorizontal: 14,
              }}
            >
              <Txt size={15} weight="600">
                Mở sơ đồ
              </Txt>
              <Icon name="chevron-forward" size={14} />
            </View>
          </View>
        </Press>
      </View>
      <View
        style={{ ...apart, paddingHorizontal: 4, gap: 8, flexWrap: "wrap" }}
      >
        {stats.map(([title, value], i) => (
          <View key={title} style={{ gap: 4, alignItems: "flex-start" }}>
            <Txt size={14} weight="500" tone={c.muted}>
              {title}
            </Txt>
            <Txt
              size={small ? 22 : 26}
              weight="600"
              style={{ letterSpacing: -0.8 }}
              tone={i === 2 ? c.accent : c.ink}
            >
              {value}
            </Txt>
          </View>
        ))}
      </View>
      <View style={{ gap: 6 }}>
        <View style={apart}>
          <Txt weight="700" size={23} style={{ letterSpacing: -0.55 }}>
            Tiến độ
          </Txt>
          <Press
            label="Chi tiết tiến độ"
            onPress={work}
            style={{ ...line, gap: 3 }}
          >
            <Txt tone={c.accent} size={16}>
              Chi tiết
            </Txt>
            <Icon name="chevron-forward" color={c.accent} size={16} />
          </Press>
        </View>
        <Card style={{ padding: 16, gap: 14 }}>
          <View style={{ ...line, gap: small ? 9 : 15 }}>
            <View
              style={{
                width: 60,
                height: 60,
                justifyContent: "center",
                alignItems: "center",
              }}
            >
              <View style={{ position: "absolute" }}>
                <Svg width={60} height={60} viewBox="0 0 60 60">
                  <Circle
                    cx={30}
                    cy={30}
                    r={26}
                    stroke={c.raised}
                    strokeWidth={6}
                    fill="none"
                  />
                  {count > 0 && (
                    <Circle
                      cx={30}
                      cy={30}
                      r={26}
                      stroke={c.green}
                      strokeWidth={6}
                      fill="none"
                      strokeLinecap="round"
                      strokeDasharray={[(count / s.n) * 163.36, 164]}
                      rotation={-90}
                      origin="30,30"
                    />
                  )}
                </Svg>
              </View>
              <Icon
                name={count === s.n ? "checkmark" : "cut-outline"}
                color={count === s.n ? c.green : c.ink}
                size={25}
              />
            </View>
            <View style={{ gap: 4, flex: 1 }}>
              <Txt size={small ? 16 : 19} weight="600">
                {count === s.n ? "Hoàn thành" : `Đã cắt ${count} / ${s.n} bộ`}
              </Txt>
              <Txt tone={s.issue ? c.red : c.muted} size={15} lines={2}>
                {s.issue ||
                  `Còn ${s.placements.filter((p) => !s.completed.includes(p.set_id)).length} mảnh`}
              </Txt>
            </View>
            <Txt weight="600" size={20} tone={c.muted}>
              {Math.round((count * 100) / s.n)}%
            </Txt>
          </View>
          {next !== undefined ? (
            <Action
              title={"Đã cắt bộ " + code(next)}
              icon="checkmark-circle-outline"
              disabled={blocked}
              onPress={() => mark(next)}
            />
          ) : (
            <Action
              title="Xem các bộ đã cắt"
              icon="checkmark-done-outline"
              quiet
              onPress={work}
            />
          )}
        </Card>
      </View>
      <View style={{ gap: 5 }}>
        <Press label="Xem toàn bộ sơ đồ" onPress={open} style={apart}>
          <Txt weight="700" size={23} style={{ letterSpacing: -0.55 }}>
            Sơ đồ cắt
          </Txt>
          <Icon name="expand-outline" color={c.accent} size={21} />
        </Press>
        <Press
          label="Xem chi tiết mảnh"
          onPress={open}
          style={{
            backgroundColor: c.panel,
            borderRadius: 24,
            padding: 16,
            gap: 10,
            alignItems: "stretch",
          }}
        >
          <View
            style={{
              width: "100%",
              aspectRatio: Math.min(4, Math.max(2, s.L / s.W)),
              borderRadius: 6,
              overflow: "hidden",
            }}
          >
            <Fabric sheet={s} all />
          </View>
          <View style={{ ...apart, flexWrap: "wrap", gap: 4 }}>
            <Txt size={15} tone={c.muted}>
              Diện tích thừa
            </Txt>
            <Txt size={15} weight="600">
              {number(wasteM2(s), 3)} m²
            </Txt>
          </View>
          <View style={{ ...apart, flexWrap: "wrap", gap: 4 }}>
            <Txt size={15} tone={c.muted}>
              Khe nhỏ nhất
            </Txt>
            <Txt size={15} weight="600">
              {s.minGap === null ? "—" : number(s.minGap, 3) + " mm"}
            </Txt>
          </View>
          {!!s.method && (
            <View style={{ ...apart, flexWrap: "wrap", gap: 4 }}>
              <Txt size={15} tone={c.muted}>
                Cách xếp
              </Txt>
              <Txt size={15} weight="600" style={{ maxWidth: "100%" }}>
                {s.method}
              </Txt>
            </View>
          )}
        </Press>
      </View>
      {!practice && (
        <View style={{ ...line, justifyContent: "center" }}>
          <Icon name="time-outline" size={17} color={c.muted} />
          <Txt size={14} tone={c.muted}>
            Phiếu đến hạn{" "}
            {new Date(s.expires * 1000).toLocaleString("vi-VN", {
              hour: "2-digit",
              minute: "2-digit",
              day: "2-digit",
              month: "2-digit",
            })}
          </Txt>
        </View>
      )}
    </Page>
  );
}
