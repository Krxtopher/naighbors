# UI design notes

Standing decisions for the building UI. Add new ones as short sections.

## Icons: use Lucide

Use the [Lucide](https://lucide.dev) icon set for every icon the UI needs
(buttons, status badges, controls, menus). Don't mix in other icon sets,
emoji, or hand-drawn one-off SVGs.

- Use the Lucide icon that matches the meaning, and keep the same icon for the
  same meaning everywhere.
- Keep Lucide's defaults (24px grid, 2px stroke, round caps and joins) unless
  a size change is needed; set colour with `currentColor` so icons follow the
  surrounding text.
- If Lucide has no icon for something, say so before drawing a custom one, and
  match Lucide's style (stroke-based, same grid and stroke width).
- Exception: the agent logos on the banners (Kiro's ghost, Claude
  Code's Clawd) are brand marks, not UI icons, so they keep their own artwork.
