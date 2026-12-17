import { Host, Picker, Text } from "@expo/ui/swift-ui";
import { tag, pickerStyle } from "@expo/ui/swift-ui/modifiers";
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
  const { dark } = useField();
  return (
    <Host colorScheme={dark ? "dark" : "light"} style={{ height: 36 }}>
      <Picker
        selection={value}
        onSelectionChange={change}
        modifiers={[pickerStyle("segmented")]}
      >
        {items.map((text, i) => (
          <Text key={text} modifiers={[tag(i)]}>
            {text}
          </Text>
        ))}
      </Picker>
    </Host>
  );
}
