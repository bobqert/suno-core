# Bundled fonts

The approved design uses **Inter** (UI text) and **JetBrains Mono**
(code/JSON content). This folder is empty by default — the app runs fine
without it, falling back to close system substitutes (see
`task_platform/ui/design/fonts.py`).

To get pixel-accurate typography matching the prototype, drop the actual
font files here:

- `Inter-Regular.ttf`, `Inter-Medium.ttf`, `Inter-SemiBold.ttf`, `Inter-Bold.ttf`
  (or the variable-weight `Inter[opsz,wght].ttf`)
- `JetBrainsMono-Regular.ttf`, `JetBrainsMono-Medium.ttf`, `JetBrainsMono-SemiBold.ttf`

Both are open-source (SIL Open Font License) and available from Google
Fonts or the upstream projects. Any `.ttf`/`.otf` placed in this folder is
registered automatically at startup — no code change needed.
