# 12 · Mobile client

The phone app in `mobile/`. React Native with Expo and TypeScript (D-23). Android first; iOS works from the same code once there is an Apple developer account.

## Stack, and why each piece is there

| Piece | Solves |
|---|---|
| **Expo** (dev build, not Expo Go) | One toolchain for Android and iOS; config plugins for the native bits below. A dev build because mDNS needs a native module |
| **expo-router** | One file per screen, so the folder reads like the canvas |
| **TanStack Query** | Polling, retries, "is it reachable", cache between tabs, optimistic toggles. Without it we would rewrite all of these by hand |
| **expo-secure-store** | Tokens in Android Keystore / iOS Keychain |
| **AsyncStorage** | The list of paired Batoceras (no secrets) |
| **react-native-zeroconf** | mDNS discovery (`_batovpn._tcp`) |
| **expo-network** | The phone's own IP, for the sweep fallback |
| **expo-font**, **expo-haptics** | Barlow and JetBrains Mono, as on the TV; a tap of feedback on connect |
| **openapi-typescript** (dev) | Types generated from `docs/api/remote-v1.yaml` |
| **Jest + Testing Library** (dev) | Tests against the fake client |

Not used: Redux or Zustand (server state lives in TanStack Query, the rest is one small context), a UI kit (12 screens, our own 10 components), push notifications (LAN only, no server to send them).

## Folders

```
mobile/
├── app.config.ts             name, icons, permissions, plugins
├── package.json  tsconfig.json  jest.config.js  eslint.config.js
├── app/                      screens, one file each (expo-router)
│   ├── _layout.tsx           fonts, QueryClient, DevicesProvider
│   ├── index.tsx             no paired Batocera → setup, else → tabs
│   ├── setup/
│   │   ├── welcome.tsx       board: Welcome
│   │   ├── find.tsx          board: Find your Batocera
│   │   └── pair.tsx          board: Pair
│   ├── (tabs)/
│   │   ├── _layout.tsx       the tab bar
│   │   ├── index.tsx         Home: connected · connecting · blocked · off · can't reach
│   │   ├── servers.tsx       board: Servers
│   │   ├── checks.tsx        board: Checks
│   │   └── settings.tsx      board: Settings
│   ├── providers.tsx         board: Provider (pushed from Servers)
│   └── devices.tsx           board: Your Batoceras
├── src/
│   ├── api/
│   │   ├── schema.d.ts       generated, never edited
│   │   ├── types.ts          friendly names for the generated types
│   │   ├── client.ts         interface BatoClient
│   │   ├── http-client.ts    fetch, token, timeouts, error envelope → ApiError
│   │   ├── fake-client.ts    scenarios: connected, off, blocked, login_rejected, unreachable
│   │   └── errors.ts         ApiError codes → what the screen does
│   ├── devices/
│   │   ├── store.ts          paired Batoceras + tokens (the only place that touches storage)
│   │   ├── DevicesContext.tsx  which Batocera is selected, its client
│   │   └── discovery/
│   │       ├── mdns.ts       react-native-zeroconf
│   │       ├── sweep.ts      /24 sweep of /v1/hello
│   │       └── index.ts      mdns first, sweep after 3 s, merged and de-duplicated by id
│   ├── state/
│   │   ├── queries.ts        useStatus, useServers, useProviders, useChecks, useLog, usePhones
│   │   ├── actions.ts        useConnect, useDisconnect, useToggle(killswitch|autoconnect|popups) …
│   │   └── home-view.ts      status → what Home shows (pure function)
│   └── ui/
│       ├── theme.ts          colours and type, from design/tokens.json
│       └── components/       StatusHero, InfoGrid, Row, Toggle, Button, TabBar,
│                             DevicePill, CodeBoxes, Keypad, CheckRow
└── tests/                    home-view, http-client, pairing flow, each screen on the fake client
```

Shared with the TV app: `design/tokens.json` (colours, radii, font names; `app/theme.py` reads it too) and the font files, which move from `app/assets/fonts` to `design/fonts`.

## Data flow

```
screen ──▶ hook (state/) ──▶ BatoClient (api/) ──▶ HTTP ──▶ Remote API
  ▲             │
  └── re-render ┘  TanStack Query cache, keyed by Batocera id
```

- Screens never call `fetch`, never touch storage. They use hooks.
- **`home-view.ts` holds the same rules as `HomeScreen.view()` in the TV app:** VPN off + kill switch on = **Internet blocked**; a running connect = **Connecting**; no answer for 2 polls = **Can't reach**. It is a pure function with a table test, and the test cases are the same as `tests/app/test_screens.py`, so the two UIs can't drift.
- Toggles are optimistic: the switch moves at once, the next status read confirms or puts it back with a message.
- `FakeClient` makes every screen work with no Batocera and no network: Storybook-free design review, screenshots for the docs, and tests.

## Talking to more than one Batocera

`store.ts` keeps `[{id, name, host, port, lastSeen}]`; the token for each id lives in secure storage. `DevicesContext` exposes the selected one and an `HttpClient` for it. Switching (the pill on Home, or Your Batoceras) changes the query keys, so each Batocera has its own cache and nothing leaks between them.

## Polling

| Situation | Status read |
|---|---|
| App in front, idle | every 3 s, `fast=1`; full read every 15 s while connected |
| Connecting | every 1 s, plus the job |
| App in background | nothing |
| No answer twice | Can't reach screen; try again every 5 s, search by id after 3 failures |

"Alert when the VPN drops" (Settings) is a comparison of two status reads: `on` → `off` without the user asking shows a banner and a vibration. It only works while the app is open, and the switch says so.

## Platform settings (`app.config.ts`)

| Platform | Setting | Why |
|---|---|---|
| Android | `usesCleartextTraffic: true` (expo-build-properties) | The API is plain HTTP on the LAN (D-20) |
| Android | `ACCESS_WIFI_STATE`, `CHANGE_WIFI_MULTICAST_STATE` | mDNS |
| iOS | `NSLocalNetworkUsageDescription` | iOS asks before any LAN access |
| iOS | `NSBonjourServices: ["_batovpn._tcp"]` | Allows the mDNS browse |
| iOS | `NSAppTransportSecurity.NSAllowsLocalNetworking: true` | Plain HTTP to local addresses only |

## Build and release

| Step | Command |
|---|---|
| Develop on a PC with no Batocera | `python3 -m remote --fake connected` and `npx expo start` (phone on the same Wi-Fi finds "PC (fake)") |
| Regenerate API types | `npm run api` (CI fails if the generated file differs) |
| Test | `npm test` · `npm run lint` · `npm run typecheck` |
| Android APK | `eas build -p android --profile preview` (sideload), Play Store later |
| iOS | `eas build -p ios` once there is an Apple developer account |

Versions: the mobile app has its own version (`mobile-v1.0.0` tags). It asks `/v1/hello` for `api` and refuses politely ("Update BatoVPN on Batocera to 0.2 or newer") if `1` isn't in the list.
