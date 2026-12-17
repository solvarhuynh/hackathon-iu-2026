import { useState, useCallback } from "react";
import { View, TextInput } from "react-native";
import { router, useFocusEffect } from "expo-router";
import { Scanner } from "@/components/scanner";
import {
  Action,
  Card,
  Icon,
  Press,
  apart,
  line,
  Txt,
  Page,
} from "@/components/ui";
import { useField } from "@/lib/context";
import { label, tokenOf } from "@/lib/model";
import * as Clipboard from "expo-clipboard";

export default function Scan() {
  const [active, enable] = useState(false),
    [input, setInput] = useState(""),
    [closing, confirm] = useState(false),
    [message, notice] = useState("");
  const { practice, busy, open, c, sheet, pending, expired, reset } =
    useField();
  useFocusEffect(
    useCallback(
      () => () => {
        enable(false);
        confirm(false);
      },
      [],
    ),
  );
  function type(text: string) {
    setInput(text);
    notice("");
  }
  async function receive(text: string) {
    enable(false);
    if (!tokenOf(text)) {
      notice("Mã không hợp lệ. Hãy quét lại hoặc kiểm tra liên kết phiếu cắt.");
      return;
    }
    notice("");
    if (await open(text)) {
      type("");
      router.navigate("/");
    }
  }
  async function paste() {
    try {
      const text = await Clipboard.getStringAsync();
      if (!text.trim()) {
        notice("Chưa có liên kết trong bộ nhớ tạm.");
        return;
      }
      type(text);
    } catch {
      notice("Hãy chạm vào ô liên kết rồi chọn Dán.");
    }
  }
  return (
    <Page title="Quét QR">
      {active ? (
        <View style={{ borderRadius: 28, overflow: "hidden", padding: 8 }}>
          <Scanner onCode={receive} />
        </View>
      ) : (
        <View
          style={{
            alignItems: "center",
            paddingTop: 34,
            paddingBottom: 10,
            gap: 17,
          }}
        >
          <View
            accessibilityElementsHidden
            style={{
              width: 138,
              height: 138,
              justifyContent: "center",
              alignItems: "center",
            }}
          >
            <Icon name="qr-code-outline" size={84} color={c.ink} />
            <View style={{ position: "absolute" }}>
              <Icon name="scan" size={151} color={c.accent} />
            </View>
          </View>
          <Txt size={24} weight="700">
            Nhận phiếu cắt
          </Txt>
          <Txt
            size={16}
            tone={c.muted}
            style={{ textAlign: "center", maxWidth: 310, lineHeight: 22 }}
          >
            Quét mã trong mục Giao việc trên web hoặc dán liên kết bên dưới.
          </Txt>
        </View>
      )}
      <Action
        icon={active ? "close" : "camera-outline"}
        title={active ? "Đóng camera" : "Mở camera"}
        disabled={busy || pending}
        onPress={() => enable((v) => !v)}
      />
      <View style={{ gap: 9, marginTop: 12 }}>
        <Txt size={15} weight="500" tone={c.muted} style={{ paddingLeft: 15 }}>
          Liên kết phiếu cắt
        </Txt>
        <Card style={{ gap: 0, paddingVertical: 4 }}>
          <View style={apart}>
            <TextInput
              accessibilityLabel="Liên kết phiếu cắt"
              placeholder="Dán liên kết"
              placeholderTextColor={c.muted}
              value={input}
              onChangeText={type}
              autoCapitalize="none"
              autoCorrect={false}
              returnKeyType="go"
              onSubmitEditing={() => {
                if (input.trim() && !busy && !pending) void receive(input);
              }}
              style={{
                fontSize: 17,
                paddingVertical: 14,
                flex: 1,
                color: c.ink,
              }}
            />
            <Press
              label={input.trim() ? "Xóa" : "Dán"}
              onPress={input.trim() ? () => type("") : paste}
            >
              <Icon
                name={input.trim() ? "close" : "clipboard-outline"}
                color={c.accent}
                size={22}
              />
            </Press>
          </View>
          {!!input.trim() && (
            <Press
              label="Mở phiếu"
              disabled={busy || pending}
              onPress={() => receive(input)}
              style={{
                ...apart,
                minHeight: 51,
                borderTopWidth: 0.5,
                borderColor: c.line,
              }}
            >
              <Txt tone={c.accent} size={17}>
                {busy ? "Đang nhận…" : "Mở phiếu"}
              </Txt>
              <Icon name="arrow-forward" color={c.accent} />
            </Press>
          )}
        </Card>
        {message && (
          <Txt tone={c.muted} size={14}>
            {message}
          </Txt>
        )}
      </View>
      <Card style={{ paddingVertical: 5, gap: 0, marginTop: 10 }}>
        <View style={{ ...line, minHeight: 48 }}>
          <Icon name="layers-outline" color={c.muted} />
          <Txt lines={1} size={17} style={{ flex: 1 }}>
            {practice ? "Thực hành" : label(sheet.name)}
          </Txt>
          <Txt tone={c.muted} size={16}>
            {sheet.n} bộ
          </Txt>
        </View>
        <Press
          label="Đóng phiếu"
          style={{
            minHeight: 48,
            borderTopWidth: 0.5,
            borderColor: c.line,
            alignItems: "flex-start",
          }}
          disabled={busy || (pending && !expired)}
          onPress={async () => {
            if (!closing) {
              confirm(true);
              return;
            }
            if (await reset()) router.navigate("/");
          }}
        >
          <Txt tone={c.red} size={17}>
            {closing
              ? "Xác nhận xóa bản lưu"
              : practice
                ? "Đặt lại mẫu thực hành"
                : "Đóng phiếu trên máy"}
          </Txt>
        </Press>
        {closing && (
          <Press label="Hủy" onPress={() => confirm(false)}>
            <Txt>Hủy</Txt>
          </Press>
        )}
      </Card>
    </Page>
  );
}
