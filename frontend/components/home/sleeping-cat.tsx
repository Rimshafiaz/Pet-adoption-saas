const INK = "var(--color-ink)";
const FUR = "color-mix(in oklab, var(--color-coral) 78%, var(--color-cream))";
const FUR_SHADE = "color-mix(in oklab, var(--color-coral) 70%, var(--color-coral-ink))";
const BLUSH = "color-mix(in oklab, var(--color-coral) 45%, var(--color-sand))";
const CUSHION = "color-mix(in oklab, var(--color-yellow) 80%, var(--color-cream))";
const OUTLINE = "color-mix(in oklab, var(--color-coral-ink) 55%, var(--color-coral))";
const BACKDROP = "color-mix(in oklab, var(--color-sand) 60%, var(--color-cream))";

const LINE = {
  stroke: OUTLINE,
  strokeWidth: 1.5,
  strokeOpacity: 0.6,
  strokeLinecap: "round",
  strokeLinejoin: "round",
} as const;

export function SleepingCat({ className }: { className?: string }) {
  return (
    <div className={className} aria-hidden="true">
      <svg viewBox="0 0 480 380" className="cat-scene" focusable="false">
        <defs>
          <filter id="cat-hand" x="-5%" y="-5%" width="110%" height="110%">
            <feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="1" seed="7" />
            <feDisplacementMap in="SourceGraphic" scale="1.6" />
          </filter>
          <filter id="cat-grain">
            <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3" stitchTiles="stitch" />
            <feColorMatrix values="0 0 0 0 0.13  0 0 0 0 0.12  0 0 0 0 0.11  0 0 0 0.55 0" />
          </filter>
          <clipPath id="cat-backdrop">
            <path d="M250 32c90 3 166 63 168 156 2 91-62 162-163 164C152 354 78 290 76 197 74 106 155 30 250 32Z" />
          </clipPath>
        </defs>

        <path
          d="M250 32c90 3 166 63 168 156 2 91-62 162-163 164C152 354 78 290 76 197 74 106 155 30 250 32Z"
          style={{ fill: BACKDROP }}
        />
        <rect width="480" height="380" filter="url(#cat-grain)" clipPath="url(#cat-backdrop)" opacity="0.07" />
        <ellipse cx="246" cy="334" rx="160" ry="9" style={{ fill: "var(--color-coral-ink)" }} opacity="0.07" />

        <g filter="url(#cat-hand)">
          <path
            d="M72 283c-1-41 49-56 174-57 124-1 174 13 174 55 1 41-49 51-175 51-124 1-172-8-173-49Z"
            style={{ fill: CUSHION }}
            {...LINE}
          />
          <path
            d="M100 286c1-27 43-37 146-38 102 0 145 9 146 36 0 27-44 33-147 33-102 1-145-5-145-31Z"
            fill="none"
            stroke="var(--color-yellow-ink)"
            strokeWidth="1.25"
            strokeDasharray="1.5 8"
            strokeLinecap="round"
            opacity="0.4"
          />
          <path
            d="M72 283l-12-7M72 283l-13 5M420 282l12-7M420 282l13 5"
            fill="none"
            stroke={FUR_SHADE}
            strokeWidth="2.25"
            strokeLinecap="round"
          />

          <g className="cat-body">
            <path
              d="M151 271c-9-57 47-93 120-91 75 3 109 39 101 81-6 27-41 33-109 33-66 1-105-2-112-23Z"
              style={{ fill: FUR }}
              {...LINE}
            />
            <path
              d="M263 190c5 11 6 22 1 31M291 192c6 11 6 22 2 31M318 199c5 9 5 18 1 26"
              fill="none"
              stroke={FUR_SHADE}
              strokeWidth="3.5"
              strokeLinecap="round"
              opacity="0.7"
            />
          </g>

          <g className="cat-tail">
            <path
              d="M366 262c26 28-6 44-66 42-42-2-72-2-86-10"
              fill="none"
              stroke={OUTLINE}
              strokeOpacity={0.6}
              strokeWidth="19"
              strokeLinecap="round"
            />
            <path
              d="M366 262c26 28-6 44-66 42-42-2-72-2-86-10"
              fill="none"
              style={{ stroke: FUR }}
              strokeWidth="16"
              strokeLinecap="round"
            />
            <path d="M238 302c-11-1-18-4-24-8" fill="none" style={{ stroke: FUR_SHADE }} strokeWidth="16" strokeLinecap="round" opacity="0.6" />
          </g>

          <g className="cat-paw">
            <path d="M187 286c0-7 10-11 21-11 12 0 22 4 22 11s-10 11-22 11c-11 0-21-4-21-11Z" style={{ fill: FUR }} {...LINE} />
            <path d="M197 283v5M206 284v5" fill="none" {...LINE} strokeWidth="1.25" />
          </g>

          <g className="cat-head">
            <path d="M131 209c-9-13-11-31-3-37 10-4 22 10 30 22Z" style={{ fill: FUR }} {...LINE} />
            <path d="M182 192c8-12 18-24 26-22 8 4 6 26 1 41Z" style={{ fill: FUR }} {...LINE} />
            <path d="M136 200c-4-8-4-18 0-20 5 0 10 8 13 14Z M191 189c4-6 9-11 13-10 3 3 2 14-1 22Z" style={{ fill: FUR_SHADE }} opacity="0.6" />
            <path
              d="M122 238c-2-30 18-45 44-46 27 0 45 17 43 45-1 26-19 39-44 39-24 0-41-12-43-38Z"
              style={{ fill: FUR }}
              {...LINE}
            />
            <ellipse cx="139" cy="250" rx="7" ry="5" style={{ fill: BLUSH }} opacity="0.55" />
            <ellipse cx="193" cy="250" rx="7" ry="5" style={{ fill: BLUSH }} opacity="0.55" />
            <g className="cat-eyes-closed">
              <path d="M140 236q7 5.5 14 0M176 236q7 5.5 14 0" fill="none" {...LINE} stroke={INK} strokeOpacity={0.85} strokeWidth="1.6" />
            </g>
            <g className="cat-eyes-open">
              <ellipse cx="147" cy="235" rx="3" ry="4" fill={INK} />
              <ellipse cx="183" cy="235" rx="3" ry="4" fill={INK} />
            </g>
            <path d="M162.5 247h7l-3.5 4Z" fill="var(--color-coral-ink)" opacity="0.85" />
            <path d="M166 251q-4 4-8 1.5M166 251q4 4 8 1.5" fill="none" {...LINE} stroke={INK} strokeOpacity={0.7} strokeWidth="1.25" />
            <path
              d="M137 254l-22-2.5M137 258l-20 3.5M195 254l22-2.5M195 258l20 3.5"
              fill="none"
              stroke={INK}
              strokeWidth="0.9"
              strokeLinecap="round"
              opacity="0.45"
            />
          </g>
        </g>
      </svg>
    </div>
  );
}
