import { useState, useMemo, useEffect } from "react";
import { View, TextInput } from "react-native";
import { router } from "expo-router";
import { useField } from "@/lib/context";
import {
  Txt,
  Card,
  Page,
  Press,
  Action,
  apart,
  line,
  Icon,
} from "@/components/ui";
import { Segments } from "@/components/segments";
import { code, label } from "@/lib/model";
export default function Work() {
  const {
    ids,
    sheet: s,
    c,
    blocked,
    mark,
    report,
    practice,
    select,
    draftAt,
    setDraftAt,
    setCenterAt,
  } = useField();
  const [note, edit] = useState(s.issue),
    [show, expand] = useState(false);
  const [at, attach] = useState(s.issueAt ?? null);
  const reported = s.issueAt == null ? undefined : s.placements[s.issueAt];
  const piece = at === null ? undefined : s.placements[at];
  const unchanged =
    note.trim() === s.issue && (at ?? null) === (s.issueAt ?? null);
  const [page, move] = useState(0),
    [filter, choose] = useState(0);
  useEffect(() => {
    edit(s.issue);
    attach(s.issueAt ?? null);
    move(0);
  }, [s.placements, s.issue, s.issueAt]);
  useEffect(() => {
    if (draftAt === null) return;
    if (s.placements[draftAt]) {
      attach(draftAt);
      expand(true);
    }
    setDraftAt(null);
  }, [draftAt, setDraftAt, s.placements]);
  const targets = useMemo(
    () =>
      ids.filter(
        (id) => filter === 0 || s.completed.includes(id) === (filter === 2),
      ),
    [ids, s.completed, filter],
  );
  const last = Math.max(0, Math.ceil(targets.length / 12) - 1),
    current = Math.min(last, page);
  const go = (id: number) => {
    select(id);
    router.navigate("/board");
  };
  return (
    <Page title="Tiến độ" key={at ?? "general"}>
      <View style={{ gap: 12 }}>
        <View style={apart}>
          <Txt size={18} weight="600" lines={1} style={{ flex: 1 }}>
            {label(s.name)}
          </Txt>
          <Txt tone={c.muted} weight="500" size={16}>
            {s.completed.length} / {s.n} bộ
          </Txt>
        </View>
        <View style={{ height: 7, borderRadius: 4, backgroundColor: c.raised }}>
          <View
            style={{
              height: 7,
              borderRadius: 4,
              width: `${(s.completed.length / s.n) * 100}%`,
              backgroundColor: c.accent,
            }}
          />
        </View>
      </View>
      <Card style={{ paddingVertical: 6, gap: 8 }}>
        <Press
          label="Báo lỗi"
          style={{ ...apart, minHeight: 46 }}
          onPress={() => expand((v) => !v)}
        >
          <Icon name="flag-outline" color={s.issue ? c.red : c.accent} />
          <View style={{ flex: 1, gap: 3 }}>
            <Txt size={17}>{s.issue ? "Lỗi đã báo" : "Báo lỗi"}</Txt>
            {!!s.issue && !show && (
              <Txt size={14} tone={c.muted} lines={2}>
                {s.issue}
              </Txt>
            )}
          </View>
          <Icon
            name={show ? "chevron-down" : "chevron-forward"}
            color={c.muted}
            size={16}
          />
        </Press>
        {!show && reported && s.issueAt !== null && s.issueAt !== undefined && (
          <Press
            label="Xem mảnh báo lỗi"
            style={apart}
            onPress={() => {
              select(reported.set_id, s.issueAt);
              setCenterAt(s.issueAt ?? null);
              router.navigate("/board");
            }}
          >
            <Txt tone={c.accent} weight="500" style={{ flex: 1 }} lines={2}>
              Xem mảnh {reported.piece_id} · Bộ {code(reported.set_id)}
            </Txt>
            <Icon name="expand-outline" color={c.accent} size={17} />
          </Press>
        )}
        {show && (
          <View style={{ gap: 14, paddingBottom: 12 }}>
            {piece && (
              <View style={apart}>
                <Txt size={15} tone={c.muted} style={{ flex: 1 }} lines={2}>
                  Bộ {code(piece.set_id)} · {piece.piece_id}
                </Txt>
                <Press label="Bỏ vị trí mảnh" onPress={() => attach(null)}>
                  <Icon name="close" size={18} />
                </Press>
              </View>
            )}
            <TextInput
              multiline
              accessibilityLabel="Mô tả lỗi"
              maxLength={300}
              placeholder="Ví dụ, bộ 03 thiếu một mảnh"
              placeholderTextColor={c.muted}
              textAlignVertical="top"
              value={note}
              onChangeText={edit}
              style={{
                fontSize: 17,
                color: c.ink,
                minHeight: 95,
                borderRadius: 15,
                padding: 14,
                backgroundColor: c.raised,
              }}
            />
            <Action
              title={
                unchanged && s.issue
                  ? "Đã ghi nhận"
                  : s.issue && !note.trim()
                    ? "Xóa báo lỗi"
                    : practice
                      ? "Lưu thử"
                      : "Gửi báo lỗi"
              }
              disabled={blocked || unchanged || (!s.issue && !note.trim())}
              onPress={async () => {
                if (await report(note, at)) expand(false);
              }}
            />
          </View>
        )}
      </Card>
      <Segments
        value={filter}
        change={(v) => {
          choose(v);
          move(0);
        }}
        items={["Tất cả", "Chưa cắt", "Đã cắt"]}
      />
      <Card style={{ paddingVertical: 0, paddingHorizontal: 12, gap: 0 }}>
        {targets.slice(current * 12, (current + 1) * 12).map((id, k) => {
          const on = s.completed.includes(id);
          return (
            <View key={id} style={{ ...line, gap: 5 }}>
              <Press
                disabled={blocked}
                label={`Bộ ${id} · ${on ? "đã cắt" : "chưa cắt"}`}
                onPress={() => mark(id)}
              >
                {on ? (
                  <Icon name="checkmark-circle" size={31} color={c.accent} />
                ) : (
                  <View
                    style={{
                      borderWidth: 1.6,
                      width: 25,
                      height: 25,
                      borderColor: c.muted,
                      borderRadius: 15,
                    }}
                  />
                )}
              </Press>
              <View
                style={{
                  ...line,
                  gap: 0,
                  flex: 1,
                  borderTopWidth: k ? 0.6 : 0,
                  borderColor: c.line,
                }}
              >
                <Press
                  label={`Đánh dấu bộ ${id}`}
                  onPress={() => mark(id)}
                  disabled={blocked}
                  style={{ flex: 1, alignItems: "flex-start", minHeight: 57 }}
                >
                  <Txt size={17} tone={on ? c.muted : c.ink}>
                    Bộ {code(id)}
                  </Txt>
                </Press>
                <Press
                  label={`Xem bộ ${id}`}
                  onPress={() => go(id)}
                  style={{ ...line, gap: 8, paddingHorizontal: 5 }}
                >
                  <Txt tone={c.muted} size={15}>
                    {s.placements.length / s.n} mảnh
                  </Txt>
                  <Icon name="chevron-forward" color={c.muted} size={15} />
                </Press>
              </View>
            </View>
          );
        })}
        {!targets.length && (
          <View style={{ padding: 26, alignItems: "center", gap: 12 }}>
            <Icon name="checkmark-circle-outline" size={32} color={c.muted} />
            <Txt tone={c.muted}>
              {filter === 1 ? "Đã cắt đủ bộ" : "Chưa cắt bộ nào"}
            </Txt>
          </View>
        )}
        {last > 0 && (
          <View style={{ ...apart, borderTopWidth: 0.5, borderColor: c.line }}>
            <Press
              label="Trang trước"
              onPress={() => move(current - 1)}
              disabled={!current}
            >
              <Icon name="chevron-back" color={c.accent} />
            </Press>
            <Txt tone={c.muted} size={15}>
              {current + 1} / {last + 1}
            </Txt>
            <Press
              label="Trang sau"
              onPress={() => move(current + 1)}
              disabled={current >= last}
            >
              <Icon name="chevron-forward" color={c.accent} />
            </Press>
          </View>
        )}
      </Card>
    </Page>
  );
}
