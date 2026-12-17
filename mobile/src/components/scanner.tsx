import { CameraView, useCameraPermissions } from "expo-camera";
import { useEffect, useRef } from "react";
import { ActivityIndicator, View, Linking } from "react-native";
import { Action, Txt } from "./ui";
export type Props = { onCode: (code: string) => void };
export function Scanner({ onCode }: Props) {
  const [permission, request] = useCameraPermissions();
  const asked = useRef(false),
    read = useRef(false);
  useEffect(() => {
    if (
      !asked.current &&
      permission &&
      !permission.granted &&
      permission.canAskAgain
    ) {
      asked.current = true;
      void request();
    }
  }, [permission, request]);
  if (!permission) return <ActivityIndicator />;
  if (!permission.granted)
    return (
      <View style={{ gap: 12 }}>
        <Txt>Cho phép camera để quét mã hoặc dán liên kết bên dưới.</Txt>
        <Action
          quiet
          title={permission.canAskAgain ? "Cho phép camera" : "Mở cài đặt"}
          onPress={() => {
            if (permission.canAskAgain) void request();
            else void Linking.openSettings();
          }}
        />
      </View>
    );
  return (
    <CameraView
      style={{ aspectRatio: 1, width: "100%" }}
      facing="back"
      barcodeScannerSettings={{ barcodeTypes: ["qr"] }}
      onBarcodeScanned={({ data }) => {
        if (read.current) return;
        read.current = true;
        onCode(data);
      }}
    />
  );
}
