# Studex — Dashboard (Main Screen) Design Spec

Build target: the **main dashboard** of Studex, an academic research credibility platform for university students. Desktop (laptop) first. Tablet and phone behavior is defined here but is secondary and can be built after laptop is approved.

Reference mockup: https://claude.ai/artifact/4bz6ajewAYCgALDJfmUapX (file `Main.dc.html`). If this document and the mockup disagree, this document wins.

---

## 1. Product context

- Users: university students in Indonesia, Malaysia and Singapore doing literature review and thesis work.
- Hierarchy: **Workspace → Project → Papers**. A workspace (for example "Social Computing thesis") contains several projects (for example "Chapter 2 literature review"). A project contains the papers being checked for credibility.
- The dashboard answers two questions: "Which workspace do I want to work in?" and "Which project was I last working on?"
- Languages: English (EN) and Bahasa Melayu (BM), switchable from the top bar. Light mode only. No dark mode.

## 2. Design principles

1. Editorial and paper-like, premium SaaS. It should feel like a well-set journal page, not a generic admin template.
2. Flat. Depth comes from 1px hairline borders, never from shadows.
3. Generous whitespace. One idea per section, large serif headings, quiet UI text.
4. Green is the only accent. Amber and red appear only as status colors.
5. Status is never conveyed by color alone: every status badge has a dot and a text label.

## 3. Design tokens

### 3.1 Color

| Token | Hex | Use |
|---|---|---|
| `--bg` | `#F6F5F0` | Page background |
| `--surface` | `#FFFFFF` | Cards, inputs, active nav item |
| `--ink` | `#1A1A18` | Primary text, strong borders, active toggle |
| `--ink-2` | `#3F3E38` | Secondary text (purpose, sub-menu items, body copy) |
| `--muted` | `#5C5B53` | Eyebrows, meta lines, placeholder-level text (6:1 on `--bg`) |
| `--line` | `#DCDAD0` | Hairline borders (cards, sidebar, top bar) |
| `--line-soft` | `#E6E4DA` | Row dividers inside a card |
| `--hover` | `#ECEBE4` | Hover background for nav and sub-menu items |
| `--accent` | `#0E6F59` | Primary button, links, focus ring, avatar, sub-menu hover text |
| `--ok-fg / bg / border` | `#0E6F59 / #EAF4F0 / #9CCBBE` | Status: Verified, Completed |
| `--warn-fg / bg / border` | `#8A5A00 / #FBF3DF / #E3C98A` | Status: In review |
| `--bad-fg / bg / border` | `#A3291F / #FBECEA / #E2A9A3` | Status: Needs check |
| `--idle-fg / bg / border` | `#4A4940 / #F0EFE8 / #CFCDC2` | Status: Draft |
| `--dashed` | `#B9B7AB` | Dashed borders for empty slots |

All text and meaningful UI must reach 4.5:1 contrast (3:1 for text at 24px and above). Do not lighten `--muted`.

### 3.2 Typography

| Role | Family | Fallback |
|---|---|---|
| Display / headings / card titles / empty states | **Newsreader** (opsz 6..72, weights 400 and 500) | Georgia, serif |
| UI text | **Inter** (400, 500, 600) | system-ui, sans-serif |
| Eyebrows, meta, data labels, badges, DOIs, toggle | **JetBrains Mono** (400, 500) | ui-monospace, monospace |

Load all three from Google Fonts with `display=swap`.

| Style | Font | Size / line-height | Weight | Extras |
|---|---|---|---|---|
| Page title (H1) | Newsreader | 48 / 1.08 | 400 | letter-spacing -0.02em |
| Section title (H2) | Newsreader | 28 / 1.2 | 400 | letter-spacing -0.01em |
| Workspace name | Newsreader | 22 / 1.2 | 400 | |
| Project title | Newsreader | 18 / 1.3 | 400 | |
| Lead paragraph | Inter | 16 / 1.5 | 400 | color `--ink-2`, max-width 560px |
| Body / UI | Inter | 14 / 1.45 | 400 | |
| Nav item | Inter | 14 | 400 (active 600) | |
| Sub-menu item | Inter | 13.5 | 400 | |
| Eyebrow | JetBrains Mono | 11 | 400 | uppercase, letter-spacing 0.12em, `--muted` |
| Meta line | JetBrains Mono | 11 to 12 | 400 | `--muted` |
| Badge | JetBrains Mono | 11 | 400 | uppercase, letter-spacing 0.06em |

### 3.3 Spacing, radius, borders

- Spacing scale (px): 4, 8, 10, 12, 16, 20, 24, 40. Page content padding is 40.
- Radius: 6 for buttons, inputs, nav items and the language toggle; 8 for cards; 99 for badges; 50% for the avatar.
- Borders: always `1px solid`. Card border `--line`. Dashed `--dashed` only for empty slots.
- Shadows: none. Never add `box-shadow`.

## 4. Layout (laptop, 1280 to 1440 wide)

```
┌──────────────┬─────────────────────────────────────────────┐
│ Sidebar 248  │ Top bar (search · EN/BM · Add new research) │
│ (sticky,     ├─────────────────────────────────────────────┤
│  full height)│ Content (max-width 1080, padding 40)        │
│              │   Welcome                                   │
│              │   Your workspaces (3 cards)                 │
│              │   Recent research (5 rows)                  │
│ [Account]    │                                             │
└──────────────┴─────────────────────────────────────────────┘
```

- The shell is a flex row. The sidebar has a fixed 248px basis; the main area takes the rest (`flex: 999 1 560px; min-width: 0`).
- Content is a vertical stack with 40px gap between sections, max-width 1080px, left-aligned inside the main area.
- There is **no indicator or statistics strip** on this screen. Do not add papers-checked, average-credibility, flagged or retraction counters. The screen goes straight from the welcome block to Your workspaces.

## 5. Components

### 5.1 Sidebar

- Width 248, padding 24 16, right border 1px `--line`, no background fill (sits on `--bg`).
- **Sticky on laptop and above (min-width 900px):** `position: sticky; top: 0; height: 100vh; align-self: flex-start; overflow-y: auto`. It stays in view while the page content scrolls.
- Top: logo block. A 28x28 square with a 1px `--ink` border, radius 6, serif "S" in `--accent`, followed by the wordmark "Studex" in Newsreader 24.
- Nav items in order:
  1. **Dashboard** (active on this screen)
  2. **Research** (dropdown, see 5.2)
  3. **File converter** (replaces the old "PDF Studio")
  4. **Rubric**
  5. **Settings**
- Nav item: 16px stroke icon (1.4px stroke, `currentColor`), 10px gap, padding 9 12, radius 6, transparent 1px border. Hover: `--hover` background. Active: `--surface` background, `--line` border, weight 600.
- A flexible spacer pushes the account card to the bottom.
- **Account card (pinned to the bottom-left of the screen):** `--surface` card, padding 10 12, 32px circular avatar in `--accent` with white mono initials (12px), name in Inter 13.5 weight 600, and a mono 11px line "Student · Free plan" in `--muted`. It never scrolls away and is always the last element of the sidebar.

### 5.2 Research dropdown (inside the sidebar)

- Trigger: a nav-styled `<button>` with a search icon, the label "Research", and a 12px chevron on the right (down when closed, up when open). It carries `aria-expanded`.
- Default state on the dashboard: **open**, so the options are visible.
- Options, in this exact order, each a block link with padding 7 12 7 40 (indented under the icon), 13.5px, color `--ink-2`:
  1. New research
  2. Literature search
  3. My library
  4. Workspace
  5. Research assistant
  6. History
- Hover: `--hover` background and `--accent` text. Items are 1px apart in a vertical stack, with 4px bottom margin after the group.
- Open and close are instant (no height animation needed). If animated, 150ms ease-out, and respect `prefers-reduced-motion`.

### 5.3 Top bar

- Padding 16 40, bottom border 1px `--line`, flex row with wrap and 12px gap.
- **Search input** (flex: 1 1 260px): `--surface`, 1px `--line` border, radius 6, 16px search icon on the left in `--muted`, placeholder "Search papers, DOIs or authors". Always has a visually hidden `<label>`.
- **Language toggle** "EN / BM": segmented control, two mono 12px buttons in a 1px `--line` bordered group, radius 6. Active segment is `--ink` background with white text; inactive is white with `--ink` text. Exposed as `role="group"` with `aria-label="Language"`.
- **Add new research** button: primary button (see 5.8) with a 14px plus icon. Sits at the far right of the bar.

### 5.4 Welcome block

- Eyebrow: current date in mono, for example "Wednesday · 2 December 2026".
- H1: "Welcome back, {first name}." in Newsreader 48. Margin 10 0 8.
- Lead line under it: "Pick up where you left off, or open a workspace."
- The account name comes from the signed-in user's first name.

### 5.5 Your workspaces

- Section header row: H2 "Your workspaces" on the left; on the right two text links in `--accent`, Inter 13.5 weight 500, 20px apart: "+ New workspace" and "View all".
- **Cards shown (max):** 3 on laptop. 2 on tablet and phone (breakpoint below). If the user has more workspaces than fit, show the most recently updated ones and rely on "View all".
- Grid: `display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px`. At max-width 1024px: 2 columns.
- Workspace card: `--surface`, 1px `--line` border, radius 8, padding 20, vertical stack with 14px gap. Whole card is a link (`color: inherit; no underline`).
  - Eyebrow: workspace type, for example "Thesis", "Coursework", "Review".
  - Name: Newsreader 22, for example "Social Computing thesis".
  - Meta (mono 12, `--muted`, pinned to the card bottom with `margin-top: auto`): "{n} projects · updated {today | date}".
- Hover: border darkens to `--ink`, 120ms. No shadow, no lift.
- Empty state (no workspaces): a dashed `--dashed` 1px card spanning the grid, with a serif headline "Start your first workspace." and a primary button "New workspace".

### 5.6 Recent research

This section lists **projects**, not papers or journals. It shows the projects the user opened most recently, newest first.

- Section header: H2 "Recent research" on the left; on the right a mono eyebrow "Last opened · 5 newest". **There is no "View all" or expand control in this section.** It always shows at most **5** rows.
- Container: one `--surface` card, 1px `--line` border, radius 8, `overflow: hidden`.
- Column header row (eyebrow style, padding 12 20): **Project**, **Purpose**, **Status**.
- Each row is a flex row (wrap, gap 8 24, padding 16 20, top border 1px `--line-soft`) with three cells:
  1. Project (flex 3 1 280): title in Newsreader 18; under it a mono 11 meta line "{Workspace name} · {opened today | date}".
  2. Purpose (flex 2 1 200): one line of `--ink-2` text describing why the project exists, for example "Check source credibility before drafting". Truncate to two lines.
  3. Status (flex 0 0 120): status badge.
- The whole row is clickable and opens the project. Row hover: `--hover` background at 120ms.
- Empty state: serif headline "Nothing opened yet." with a one-line explanation "Projects you open will show up here." and a link "Add new research".

### 5.7 Status badge

Pill with a 6px dot (`currentColor`), 1px border, mono 11 uppercase, padding 3 9, radius 99, no wrapping.

| Status | Style | Meaning |
|---|---|---|
| Verified | ok | All sources passed the credibility checks |
| Completed | ok | Project finished |
| In review | warn | Being checked or reviewed |
| Needs check | bad | One or more sources need attention |
| Draft | idle | Not yet started or not yet checked |

### 5.8 Buttons and links

- Primary button: `--accent` fill and border, white text, Inter 13.5 weight 500, padding 9 14, radius 6, 8px icon gap.
- Secondary button: white fill, `--ink` 1px border, `--ink` text.
- Text link: `--accent`, weight 500, no underline; underline on hover.
- Focus ring on every interactive element: `outline: 2px solid --accent; outline-offset: 2px`.
- Minimum touch target is 44px on touch devices.

## 6. Responsive behavior

Laptop is the build target now. Tablet and phone are defined so the structure is not a surprise later.

| Width | Sidebar | Workspaces shown | Notes |
|---|---|---|---|
| 1280 and up (laptop, desktop) | Sticky, 248 wide, account pinned at bottom-left | **3** in 3 columns | Content max-width 1080 |
| 900 to 1279 | Sticky, 248 wide | 3 in 3 columns, or 2 columns from 1024 and below | Content padding 32 |
| 600 to 899 (tablet) | Collapses to a drawer opened from a menu button in the top bar | **2** in 2 columns | Account card stays at the bottom of the drawer |
| Under 600 (phone) | Drawer | **2** in 2 columns (1 column under 400 if titles wrap badly) | Top bar wraps: search on its own row; recent-research rows stack Project, Purpose, Status |

- Never let the page body scroll sideways.
- Content padding: 40 on laptop, 32 on tablet, 20 on phone. H1 scales to 36 on phone.

## 7. States and motion

- **Loading:** skeletons that match the final layout exactly: welcome block lines, 3 workspace card outlines with 3 bars each, and 5 row skeletons with a title bar, a purpose bar and a pill. Skeleton fill `--line-soft`, subtle opacity pulse 1.4s ease-in-out infinite. Disable the pulse under `prefers-reduced-motion`.
- **Scroll-reveal:** sections fade and rise by 8px over 300ms when entering the viewport, once only. Disabled under `prefers-reduced-motion`.
- **Hover:** background or border color change only, 120ms. No shadows, no scaling.
- **Error:** if a section fails to load, show a hairline card with the serif headline "We couldn't load this." and a "Try again" secondary button. Other sections keep rendering.
- **Retraction accent (brand motif, not used on this screen):** the tilted rubber-stamp "RETRACTION CAUGHT" (mono 10, uppercase, 1.5px `--bad-fg` border, rotated about -8 degrees) is reserved for paper detail and search results. Do not place it on the dashboard.

## 8. Accessibility

- Contrast 4.5:1 for all text, 3:1 for text 24px and above and for UI borders that carry meaning.
- Use real elements: `<nav>`, `<main>`, `<header>`, `<aside>`, `<button>`, `<a href>`, `<input>` with `<label>`. Do not put click handlers on `div` or `span`.
- Icon-only buttons need `aria-label`. Decorative SVGs get `aria-hidden="true"`.
- The Research dropdown trigger uses `aria-expanded`; the language toggle uses a labelled group with the current language marked.
- Status is always text plus dot, never color alone.
- Full keyboard path: skip link, sidebar, top bar, workspaces, recent-research rows. Visible focus ring throughout.
- Document language switches with the EN/BM toggle (`lang="en"` or `lang="ms"`).

## 9. Copy (EN and BM)

| Key | EN | BM |
|---|---|---|
| nav.dashboard | Dashboard | Papan pemuka |
| nav.research | Research | Penyelidikan |
| research.new | New research | Penyelidikan baharu |
| research.literature | Literature search | Carian literatur |
| research.library | My library | Pustaka saya |
| research.workspace | Workspace | Ruang kerja |
| research.assistant | Research assistant | Pembantu penyelidikan |
| research.history | History | Sejarah |
| nav.converter | File converter | Penukar fail |
| nav.rubric | Rubric | Rubrik |
| nav.settings | Settings | Tetapan |
| topbar.search | Search papers, DOIs or authors | Cari kertas, DOI atau penulis |
| topbar.add | Add new research | Tambah penyelidikan baharu |
| welcome.title | Welcome back, {name}. | Selamat kembali, {name}. |
| welcome.lead | Pick up where you left off, or open a workspace. | Sambung dari tempat anda berhenti, atau buka ruang kerja. |
| ws.title | Your workspaces | Ruang kerja anda |
| ws.new | + New workspace | + Ruang kerja baharu |
| ws.viewall | View all | Lihat semua |
| ws.meta | {n} projects · updated {date} | {n} projek · dikemas kini {date} |
| recent.title | Recent research | Penyelidikan terkini |
| recent.eyebrow | Last opened · 5 newest | Dibuka terakhir · 5 terbaharu |
| recent.col.project | Project | Projek |
| recent.col.purpose | Purpose | Tujuan |
| recent.col.status | Status | Status |
| status.verified | Verified | Disahkan |
| status.completed | Completed | Selesai |
| status.review | In review | Dalam semakan |
| status.check | Needs check | Perlu semak |
| status.draft | Draft | Draf |
| empty.ws | Start your first workspace. | Mulakan ruang kerja pertama anda. |
| empty.recent | Nothing opened yet. | Belum ada yang dibuka. |

Keep proper nouns and DOIs untranslated.

## 10. Data model

```ts
type Status = 'verified' | 'completed' | 'in_review' | 'needs_check' | 'draft';

interface Workspace {
  id: string;
  name: string;            // "Social Computing thesis"
  type: string;            // eyebrow: "Thesis" | "Coursework" | "Review" | ...
  projectCount: number;
  updatedAt: string;       // ISO date
}

interface Project {
  id: string;
  workspaceId: string;
  title: string;           // "Chapter 2 literature review"
  purpose: string;         // one line, why the project exists
  status: Status;
  lastOpenedAt: string;    // ISO date, used to sort Recent research
}
```

- Workspaces card list: sort by `updatedAt` desc, take 3 (laptop) or 2 (tablet, phone).
- Recent research: sort projects by `lastOpenedAt` desc, take 5. The meta line shows the project's workspace name and the open date ("today" if same day).
- Welcome name: first name of the signed-in user.

## 11. Out of scope for this screen

- Statistics or indicator cards (papers checked, average credibility, flagged, retractions).
- The "RETRACTION CAUGHT" stamp.
- Dark mode.
- Search results and paper detail screens (designed separately).
- Login and sign-up screens (designed separately).

## 12. Acceptance checklist

- [ ] Sidebar is sticky on laptop; the account card stays pinned at the bottom-left while the page scrolls.
- [ ] Research dropdown lists exactly: New research, Literature search, My library, Workspace, Research assistant, History.
- [ ] "PDF Studio" does not appear anywhere; "File converter" does.
- [ ] No indicator strip between the welcome block and Your workspaces.
- [ ] Your workspaces shows at most 3 cards on laptop (2 on tablet and phone).
- [ ] Recent research shows at most 5 projects, with title, purpose and status, and has no "View all" control.
- [ ] Hairline borders only; no shadows anywhere.
- [ ] All three font families load; headings are serif, data labels are mono.
- [ ] EN/BM toggle swaps all strings in section 9.
- [ ] Contrast, focus rings and keyboard navigation pass section 8.
- [ ] Skeletons match the final layout; scroll-reveal and pulse respect reduced motion.