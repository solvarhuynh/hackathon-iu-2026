// NativeTabs already adjusts the first iOS ScrollView. Android covers the
// bottom edge only. The floating web dock is drawn inside the page.
export const brandSpacing = 14;

export function scrollInsets(
  platform: string,
  safe: { top: number; bottom: number },
  branded: boolean,
) {
  const ios = platform === "ios";
  return {
    behavior: ios ? ("automatic" as const) : ("never" as const),
    top: (ios ? 0 : safe.top) + (branded ? brandSpacing : 19),
    bottom: platform === "web" ? 115 + safe.bottom : branded && ios ? 14 : 20,
  };
}
