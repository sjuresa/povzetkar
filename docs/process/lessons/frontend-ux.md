# Frontend & UX Design Patterns

## Auditory Feedback & Asset Minimization (POV-171)
When adding auditory feedback (toasts, alerts), the traditional approach of using `.mp3` or `.wav` files introduces bundle size and latency overheads.
- **The Standard:** Use the **Native Web Audio API (`OscillatorNode`)** to synthesize UI sounds dynamically in the browser. 
  - **Zero-Byte Footprint:** 0KB asset overhead.
  - **Instant Feedback:** No network latency.
  - **Absolute Control:** Frequencies and durations are adjustable in code.
  - **Autoplay Handling:** Initialize the `AudioContext` only on the first user interaction to comply with browser security policies.

## Gamified Onboarding & Persistence (POV-177)
Implementation of multi-step interactive checklists requires balancing visibility with non-intrusivity.
- **Progressive Disclosure:** Use a "Pill" or "Badge" collapsed state for the checklist to save screen real estate while keeping it accessible. Expand only on explicit user click.
- **Hybrid State Persistence:** Use `zustand/persist` for the master state.
  - **Reliability:** Implement a `checkCorruption()` effect that resets the store to defaults if critical keys are missing or malformed in `localStorage`.
  - **Synchronization:** If the state is partially derivable from the DB (e.g. `activeTopics > 0` -> Step 1 Complete), perform a manual sync to the store during the Dashboard's `useEffect` to ensure a consistent experience for users across devices.
- **Celebration UI:** Use a dedicated overlay or card for 100% completion. Use a **Manual Dismiss Button** (e.g., "Finish Guide") instead of auto-dismiss timers. This respects user reading speeds and provides a clear "Success" milestone that doesn't disappear unexpectedly.

## Vite, React & Tailwind v4
Tailwind CSS 4 introduces a 'CSS-first' approach.
- **The Trap:** Trying to configure Tailwind 4 using a legacy `tailwind.config.js` with unsupported internal plugins.
- **The Standard:** Leverage `@tailwindcss/vite` and import Tailwind directly in your CSS: `@import 'tailwindcss';`. Keep configurations in CSS variables where possible.

### Bundle Visualization (POV-176)
- **The Trap:** Unknowingly introducing bloated duplicate libraries.
- **The Standard:** Use `vite-bundle-visualizer`. It acts as a zero-config integration point to visually dissect chunk proportions. Run `npm run build:stats` to immediately review payload distribution and safeguard the 1.1MB budget when merging UX enhancements.

## API Integration (Orval & Axios)

### Strict Linting in API Clients
When building production-grade API clients with strict ESLint rules (2025 standards):
- **The Trap:** Using `any` for raw JSON payloads from `JSON.parse` or environment variables (e.g., `import.meta.env`).
- **The Standard:** Always use `unknown` as the initial type and perform explicit casting via specialized interfaces or `Record<string, string>`. 

### Type-Safe Error Handling in Envelopes
Our backend returns all errors wrapped in an `ApiEnvelope` containing a `code` and `message`.
- **The Standard:** In the Axios response interceptor, reject the promise with a proper `Error` object. To preserve the API error code, use an intersection type `(error as Error & { code?: string }).code = apiCode;`. This allows downstream components to use the standard `error.message` while still having access to the specific error code for conditional logic.

### Header Normalization for Axios
Orval generates `options.headers` as `HeadersInit`. Axios expects a plain object.
- **The Standard:** Always use a normalization helper in the custom fetcher to convert `HeadersInit` to `Record<string, string>`.

### Axios Cancellation & Global Logging
- **The Trap:** Logging all failed requests in a global Axios interceptor without checking for cancellations. In React 18 (Strict Mode), requests are frequently aborted by design (e.g., component unmount).
- **The Standard:** Always check `axios.isCancel(error)` in the error interceptor. These should be ignored or logged at `debug` level, never as `error`.

## Frontend Routing & Auth (TanStack Router + Zustand)

### Eliminating "Flash of Unauthenticated Content" (FOUC)
- **The Trap:** Checking auth status only inside components causes the "Unauthenticated" view (like a Landing Page) to flicker before the app realizes the user is logged in.
- **The Standard:** Use TanStack Router's `beforeLoad` hook with a state-based "isLoaded" flag. Perform the silent auth check inside `beforeLoad` if the state is not yet loaded.

### ESLint & TanStack Router Redirects
- **The Trap:** `redirect()` returns a special object intended to be thrown. Some ESLint rules flag this because it's not a subclass of `Error`.
- **The Standard:** Use `// eslint-disable-next-line @typescript-eslint/only-throw-error` for lines throwing `redirect()`.

## Frontend Real-time & Notifications (SSE)

### EventSource Lifecycle Management
- **The Trap:** Initializing `EventSource` directly in a component body or incorrectly in a `useEffect` without proper cleanup and ref guards. This leads to double-connections on mount in Strict Mode.
- **The Standard:** Always use a `useRef<EventSource | null>(null)` guard alongside `useEffect`. The ref ensures no second stream is spawned.

### EventSource Closes for Good on a Refusal
- **The Trap:** Relying on the browser to reconnect. It retries only a dropped connection; after a 302 to another origin, a 401 or a 502 (measured in Chromium, POV-263) it sends one error, sets `readyState` to `CLOSED` and never tries again. The HTTP status is not available.
- **The Standard:** In `onerror`, check `readyState === EventSource.CLOSED`; ask the session through the API client (its 401 flow signs the user in again) and otherwise reopen the stream with a growing delay. Keep it single-flight and abort it on unmount.

### State-Driven Notifications vs Imperative Logic
- **The Trap:** Triggering `toast()` calls directly within a generic API fetcher. This makes it difficult to silence notifications for specific routes.
- **The Standard:** Decouple event processing from notification display using a store (e.g., Zustand `eventStore`). Let a specialized "Coordinator Hook" subscribe to the store and trigger notifications based on state transitions.

### Unstable Selectors & useSyncExternalStore
- **The Trap:** Creating selectors that return new objects or arrays (`.filter()`) inside a store hook without an equality function. This causes infinite render loops.
- **The Standard:** Always use `useShallow` from `zustand/react/shallow` when returning a non-primitive or a new collection from a selector.

## Frontend UX Resilience Strategy

### Three-Tier Resilience
1. **Network Resilience:** Integrate `axios-retry` at the global client level for transient network errors (502/503/504).
2. **UI Safety Nets:** Wrap the root `RouterProvider` in a React `ErrorBoundary` and integrate with TanStack Router's `defaultErrorComponent`.
3. **Bridge Async State:** Enable `throwOnError: true` in TanStack Query to propagate background fetch failures into the UI's error boundary.

## Theme & i18n Foundations

### CSS Variable Semantic Theming (Tailwind 4)
- **The Standard:** 
    1. Define **Semantic Variables** (e.g., `--color-background-base`, `--color-text-primary`) in a global `:root` block.
    2. Map these variables in the Tailwind `@theme` block.
    3. Use a `.dark` class to override these semantic variables. This allows the application to use classes like `bg-background-base` which automatically adapt to the theme.

### The "Universal Transition" Trap (POV-179)
- **The Trap:** Applying smooth theme easing globally via a universal selector (`*, *::before, *::after { transition: background-color 150ms... }`) to perfectly synchronize dark mode flashes.
- **The Impact:** This causes severe "Mounting Jank". Every time React mounts a new component (or even a loading spinner), the browser forces it to transition into its default colors. It also makes snappy interactive states feel floaty and unresponsive.
- **The Standard:** Only apply easing to the root elements or macro-containers (e.g., `html, body, #root`), explicitly transitioning both `background-color` and `color`. When the root containers transition smoothly, instant snaps on nested components are barely perceptible and maintain high interactivity.

### window.matchMedia Mocking in Vitest
`window.matchMedia` is not implemented in `JSDOM` by default.
- **The Standard:** Centralize the mock in `src/test/setup.ts`. Use `Object.defineProperty` and provide a full mock implementation of the `MediaQueryList` interface.

### i18next Hybrid Loading Strategy
- **The Standard:** Bundle the **default language** as static JSON. Use `i18next-http-backend` to **lazy-load additional languages**.

## Advanced Routing (TanStack Router)

### Structural ID Propagation in Types
- **The Trap:** Relying on the visual browser URL as the source of truth for the `from` property in `useParams` can lead to `TS2345` errors if the internal type tree is structured differently.
- **The Standard:** If `tsc` reports a mismatch, use `useParams({ strict: false })` as a pragmatic bypass for layout-heavy route trees.

## Typography & Layout

### Symmetrical Padding & .prose Layout
- **The Trap:** A container with `p-8` looks unbalanced if the first element inside it (like an `H2`) has a default `margin-top`.
- **The Standard:** Always apply a CSS override to ensure the first child of a `.prose` container has no top margin.

### "Executive-Grade" Print Standardization (POV-162)
- **The Standard:** Implement a dedicated **Black & White print-ready HTML export**. Use high-contrast serif typography (`Times New Roman`, `Georgia`). Ensure background colors are removed and text is strictly black.

## Client-Side SEO & Premium Export (POV-162)

### Bundle-Aware Markdown Rendering (POV-176)
- **The Trap:** Using `ReactDOMServer.renderToString` in the browser to generate HTML from Markdown. This pulls the entire React serialization engine into the bundle (~150KB overhead).
- **The Standard:** Use the **unified processor** asynchronously (`.process()`). Reusing a shared module-level processor instance and awaiting the conversion ensures the main thread remains responsive even for large briefing payloads, while maintaining a minimal bundle footprint.

### Dynamic Metadata in SPAs (React Helmet)
- **The Standard:** Use `react-helmet-async` to inject dynamic tags (`og:title`, `og:description`) at the route level. Deriving metadata from the specific content item ensures rich social previews.

## Responsive Layout & Header Resilience (POV-170)

### The "flex-1 Wrap Trap"
- **The Trap:** Using `flex-1` on both a long title and its sibling. This causes premature wrapping.
- **The Standard:** In editorial headers, prioritize the text element with **`flex-1 min-w-0`** and set siblings to `flex-shrink-0`.

### Drop-Cap Safety (Pseudo-Element Side Effects)
- **The Trap:** Applying `first-letter:` styling directly to dynamic content. If the text starts with a space or symbol, the styling breaks.
- **The Standard:** Verify that the first non-whitespace character is alphabetic before applying drop-cap classes.

## High-Contrast Semantic Theming (POV-174)

### The "Zinc Palette" & Semantic Taxonomy
Migrating from color-specific variables (e.g., `--color-slate-50`) to semantic descriptors (e.g., `--color-bg-primary`) is essential for maintaining complex dark/light themes.
- **The Standard:** Always define variables based on their **role (BG, Text, Accent, Surface)** rather than their literal hue.
- **Contrast Guardrails:** In Light Mode, standard interactive accents like **Blue-600** often fail WCAG AA (4.5:1) when placed on secondary backgrounds like **Neutral-100**.
  - **The Standard:** Use **Blue-700 (#1d4ed8)** for Light Mode to guarantee a **5.0:1** contrast minimum across all branded surfaces.

### Icon/Surface Separation
- **The Trap:** Using a "Surface Deep" (Neutral-200) background for icons on a "BG Secondary" (Neutral-100) card. This results in muddy, low-contrast UI.
- **The Standard:** Use **BG Primary (White)** as the base for accent-colored icon squares on secondary surfaces. This reaches **6.5:1** contrast and creates a "Premium" clean look.

## 100% Monochromatic Design Hardening (POV-178)
When enforcing a strict monochromatic/institutional design identity:
- **The Trap:** Relying on browser-default colors for native form controls. Even with a correct label/border color, the native Checkbox or Radio "accent" remains the OS/browser default (often Blue).
- **The Standard:** Use the **`accent-color`** CSS property.
  - **Global Enforcement:** Set `input[type="checkbox"], input[type="radio"] { accent-color: var(--color-action-primary); }` in the global CSS base layer.
  - **Tailwind v4:** Use the `accent-[var(--color-action-primary)]` class on interactive inputs to ensure 100% monochromatic checkmarks.
- **Icon Taxonomy:** Replace all semantic status tints (Success-Green, Info-Blue) on non-critical icons with the primary action palette (Zinc). Reserved colors should only be used for critical failure/warning states (Red/Amber) to maintain semantic clarity.

## Pre-paint Theme, Undefined Breakpoints and i18n Key Removal (POV-220)
- **The Trap (flash):** a theme class set in a React `useEffect` arrives after the first paint; an unlayered inline `<style>` in `index.html` (a body gradient) silently beats the token background from `@layer base`, so every visitor saw a dark frame first.
- **The Standard:** apply theme and `<html lang>` in a small pre-paint `<script>` in `index.html` that mirrors the store's pure resolver (`resolveInitialTheme`, `resolveInitialLanguage`) and reads the persisted key; comment both sides. Test it in Playwright with `main.tsx` blocked (`page.route('**/src/main.tsx', r => r.abort())`) — then only the script can have set the class. A future CSP must allow it by hash.
- **The Trap (breakpoints):** Tailwind v4 has no `xs:` breakpoint; `hidden xs:block` compiles to "always hidden" without any warning (the public-view subtitle was never shown).
- **The Trap (i18n keys):** tests assert i18n *keys* (the global `t` mock returns them), so deleting or renaming a key breaks tests outside the component's folder (`src/test/App.test.tsx`). Before removing keys, grep **every** test and spec file for the key names, not only the component's tests.

---

## Related Documents
- [ADR-0004: Frontend Architecture](../../adr/0004-frontend-architecture.md)
- [v0.16.0 UI/UX Manifesto](../../versions/v0.16.0/v0.16.0-ui-ux-manifesto.md)
- [ADR-0006: Auditory Feedback Framework](../../adr/0006-auditory-feedback-framework.md)
