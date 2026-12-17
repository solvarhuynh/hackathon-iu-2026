import Svg, {
  Defs,
  LinearGradient,
  Stop,
  Path,
  G,
  Circle,
  Rect,
  Pattern,
} from "react-native-svg";

// Illustrated sewing pattern, distinct from the true-scale interactive layout.
export function PatternArt() {
  const body =
    "M96 -36 L224 -36 Q219 4 239 44 L260 274 L57 274 L65 98 Q94 93 96 41 Z";
  const pocket = "M117 32 L201 36 L197 107 Q176 111 153 126 Q137 112 113 101 Z";
  return (
    <Svg
      width="100%"
      height="100%"
      viewBox="0 0 230 214"
      preserveAspectRatio="xMidYMid slice"
    >
      <Defs>
        <LinearGradient id="fabric" x1="0%" y1="0%" x2="95%" y2="70%">
          <Stop offset="0" stopColor="#ffcf86" />
          <Stop offset=".34" stopColor="#ff9b4f" />
          <Stop offset="1" stopColor="#ec591b" />
        </LinearGradient>
        <LinearGradient id="fold" x1="0%" y1="0%" x2="100%" y2="100%">
          <Stop offset="0" stopColor="#ffd99f" />
          <Stop offset=".9" stopColor="#ff8e37" />
        </LinearGradient>
        <Pattern id="weave" patternUnits="userSpaceOnUse" width="4" height="4">
          <Path
            d="M-1 1 L1 -1 M-1 5 L5 -1 M3 5 L5 3"
            stroke="#fff3cd"
            strokeWidth=".7"
            opacity=".36"
          />
          <Path
            d="M-1 3 L3 -1 M1 5 L5 1"
            stroke="#8e2500"
            strokeWidth=".5"
            opacity=".23"
          />
        </Pattern>
      </Defs>
      <G transform="rotate(17 130 115)">
        <Path d="M54 -4 H220 V252 H33 L33 139 Q61 118 54 -4Z" fill="#a74620" />
        <Path
          d="M60 0 V85 Q60 133 39 142 V246"
          fill="none"
          stroke="#ffb480"
          strokeDasharray="3 2"
        />
        <Path d={body} fill="url(#fabric)" stroke="#ffd499" strokeWidth="1.1" />
        <Path
          d="M103 -36 V45 Q101 94 72 102 L67 230 M108 -36 V45 Q105 99 78 106 L73 230"
          fill="none"
          stroke="#ffe3b3"
          strokeWidth="1.2"
          strokeDasharray="3 2"
        />
        <Path d="M96 9 L229 2 L230 6 L96 13 Z" fill="#a23a0c" opacity=".36" />
        <Path
          d="M96 5 L228 -2 M95 14 L229 8"
          stroke="#ffdfae"
          strokeWidth="1.4"
          strokeDasharray="3 2"
        />
        <Path
          d={pocket}
          fill="#953800"
          transform="translate(-1 3)"
          opacity=".36"
        />
        <Path
          d={pocket}
          fill="url(#fold)"
          stroke="#ffe3ad"
          strokeWidth="1.35"
        />
        <Path
          d="M121 37 L197 41 L193 103 Q174 107 153 121 Q137 108 117 99Z M116 48 L199 52 M116 51 L199 55 M122 66 C139 66 140 87 154 87 C169 87 173 69 193 69"
          fill="none"
          stroke="#fff0c5"
          strokeWidth="1.12"
          strokeDasharray="3 2"
        />
        <Path d={body} fill="url(#weave)" />
        <Rect
          x="116"
          y="-27"
          width="16"
          height="44"
          rx="1"
          fill="url(#fold)"
          stroke="#fae5ae"
        />
        <Path
          d="M119 -24 V16 M129 -24 V16"
          stroke="#ad500c"
          strokeDasharray="2 2"
          opacity=".7"
        />
        {[123, 194].map((x, i) => (
          <G key={x}>
            <Circle cx={x} cy={i ? 44 : 41} r="2.7" fill="#ac4519" />
            <Circle cx={x + 0.2} cy={i ? 43.3 : 40.3} r="2.2" fill="#ffe6b5" />
          </G>
        ))}
      </G>
    </Svg>
  );
}
