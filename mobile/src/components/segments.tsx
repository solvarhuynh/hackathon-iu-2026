import { View } from "react-native";
import { line, Txt, Press } from "./ui";
import { useField } from "@/lib/context";
export function Segments({
  value,
  change,
  items,
}: {
  value: number;
  change: (n: number) => void;
  items: string[];
}) {
  const { dark, c } = useField();
  return (
    <View
      style={{
        ...line,
        gap: 0,
        padding: 3,
        borderRadius: 23,
        backgroundColor: dark ? c.panel : "#e6e6eb",
      }}
    >
      {items.map((text, i) => (
        <Press
          key={text}
          label={text}
          style={{
            flex: 1,
            minHeight: 38,
            padding: 4,
            borderRadius: 20,
            backgroundColor:
              i === value ? (dark ? "#414143" : "#fff") : "transparent",
            boxShadow: i === value ? "0 1px 5px #0001" : undefined,
          }}
          onPress={() => change(i)}
        >
          <Txt weight={value === i ? "600" : "400"} size={14}>
            {text}
          </Txt>
        </Press>
      ))}
    </View>
  );
}
