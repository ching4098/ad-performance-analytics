# adperf desktop prototype

`index.html` is a clickable prototype of the adperf desktop app (Tauri 2, Windows 11 and macOS), built from `docs/design/interface.md`. Open it in any browser. It is one file with no external scripts, fonts or images.

**Its numbers are made up.** They are design data for showing layouts and states, not results. Nothing analytical may be read from them. The engine's real results are in `docs/findings/`.

## Controls (the dark bar at the top, not part of the app)

- **macOS / Windows 11**: the two skins. Same screens, different chrome, materials, command layout and focus rings.
- **Light / Dark.**
- **Starts on Overview / Brief**: the open product decision about the first screen.
- **Startup**: Running, Starting (plays the three steps), or one of three failures: data folder in use, engine missing, contract mismatch.
- **Reduce transparency, Reduce motion, High contrast**: simulate the OS settings the shell will read.
- **Show routes**: labels every screen with the route and contract type it reads. Amber dashed labels are engine work that does not exist yet.

URL parameters set the same things, used for screenshots: `?os=win&theme=dark&screen=brief&src=on`. Others: `camp=spring|summer`, `tab=seg`, `hz=30`, `sheet=pick|map`, `insp=c-2231-pt`, `boot=starting|locked|missing|version`, `jobs=1`, `trans=1`, `hc=1`.

## What to try

1. **Brief.** Approve or reject advice; the badge and the floating control (macOS) update. Read "How earlier advice went".
2. **Overview.** Click a campaign row, or a number (opens the inspector).
3. **Changes.** Real shift, steady and too early rows.
4. **Campaign.** The Early and 30-day tabs. Spring Sale's 30-day forecast is unavailable with a reminder; Summer Clearance (open it from the URL `?screen=campaign&camp=summer&hz=30`) shows one. The Segments tab shows "too close to call" as normal.
5. **Upload.** "Choose export", pick a file, read the mapping, Upload. The toolbar shows "Updating answers", then Spring Sale's numbers roll and its bar moves.
6. **Track Record, Data.**
7. **Shortcuts.** Cmd or Ctrl plus 1 to 5 switch screens, plus O opens the upload sheet, Escape closes things.

## What it does not test

- Real vibrancy and Mica. A web page cannot draw them; the prototype fakes them with translucent or tinted layers. Window-level Liquid Glass is real on macOS 26 and later (Tauri's `liquidGlassRegular` window effect), but a browser cannot show it, and per-control glass on in-page controls stays a web imitation.
- Fonts: it names SF Pro and Segoe UI Variable first, but a browser on another OS falls back. On Windows, the macOS skin therefore shows Segoe UI.
- Safari, WebView2 and WKWebView, a screen reader, real Windows contrast themes (High contrast here is a simulation), and the OS reduce-transparency and reduce-motion settings.
- Startup against a real `adperf serve`. The steps and failures are scripted.
- Time travel, Settings, the command search, native menus and notifications are described in the design but not drawn.
