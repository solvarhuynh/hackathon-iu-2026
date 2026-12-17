import React from "react";
import { Platform } from "react-native";
import { SymbolView } from "expo-symbols";
import Ionicons from "@expo/vector-icons/Ionicons";
type Name = React.ComponentProps<typeof Ionicons>["name"];
const sf = {
  "sunny-outline": "sun.max",
  "moon-outline": "moon",
  "expand-outline": "arrow.up.left.and.arrow.down.right",
  "arrow-forward": "arrow.right",
  "chevron-forward": "chevron.right",
  "chevron-back": "chevron.left",
  "camera-outline": "camera",
  "flag-outline": "flag",
  "qr-code-outline": "qrcode",
  scan: "qrcode.viewfinder",
  "checkmark-circle-outline": "checkmark.circle",
  "checkmark-done-outline": "checkmark.circle.fill",
  "refresh-outline": "arrow.clockwise",
  "time-outline": "clock",
  add: "plus",
  remove: "minus",
  close: "xmark",
  "contract-outline": "arrow.down.right.and.arrow.up.left",
  checkmark: "checkmark",
  "checkmark-circle": "checkmark.circle.fill",
  "cut-outline": "scissors",
  "layers-outline": "square.stack.3d.up",
  "list-outline": "list.bullet",
  "arrow-up-outline": "arrow.up",
  "clipboard-outline": "doc.on.clipboard",
  "grid-outline": "square.grid.2x2",
  "alert-circle-outline": "exclamationmark.circle",
  "chevron-down": "chevron.down",
  "arrow-undo-outline": "arrow.uturn.backward",
  "swap-horizontal-outline": "arrow.left.and.right",
  "speedometer-outline": "gauge.with.dots.needle.50percent",
} as const;
export function SystemIcon({
  name,
  size,
  color,
}: {
  name: Name;
  size: number;
  color: string;
}) {
  const symbol = sf[name as keyof typeof sf];
  if (Platform.OS === "ios" && symbol)
    return (
      <SymbolView
        name={symbol}
        tintColor={color}
        size={size}
        weight="medium"
        type="monochrome"
      />
    );
  return <Ionicons name={name} size={size} color={color} />;
}
