import { useEffect, useRef, useState } from "react";
import { Txt } from "./ui";
import type { Props } from "./scanner";
export function Scanner({ onCode }: Props) {
  const video = useRef<HTMLVideoElement>(null);
  const [failed, setFailed] = useState(false);
  const onRead = useRef(onCode);
  onRead.current = onCode;
  useEffect(() => {
    let gone = false,
      stream: MediaStream | undefined,
      timer: number;
    const close = () => stream?.getTracks().forEach((t) => t.stop());
    async function scan() {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } },
        audio: false,
      });
      if (gone || !video.current) {
        close();
        return;
      }
      const el = video.current;
      el.srcObject = stream;
      await el.play();
      const { default: jsQR } = await import("jsqr");
      const canvas = document.createElement("canvas");
      const ctx = canvas.getContext("2d", { willReadFrequently: true })!;
      function decode() {
        if (gone) return;
        if (el.videoWidth && el.videoHeight) {
          const side = Math.min(el.videoWidth, el.videoHeight, 780);
          canvas.width = canvas.height = side;
          ctx.drawImage(
            el,
            (el.videoWidth - side) / 2,
            (el.videoHeight - side) / 2,
            side,
            side,
            0,
            0,
            side,
            side,
          );
          const code = jsQR(
            ctx.getImageData(0, 0, side, side).data,
            side,
            side,
          );
          if (code) {
            close();
            onRead.current(code.data);
            return;
          }
        }
        timer = window.setTimeout(decode, 230);
      }
      decode();
    }
    scan().catch(() => {
      close();
      if (!gone) setFailed(true);
    });
    return () => {
      gone = true;
      clearTimeout(timer);
      close();
    };
  }, []);
  return failed ? (
    <Txt>Không mở được camera. Hãy dán liên kết phiếu cắt bên dưới.</Txt>
  ) : (
    <video
      playsInline
      muted
      ref={video}
      style={{ width: "100%", aspectRatio: "1", objectFit: "cover" }}
    />
  );
}
