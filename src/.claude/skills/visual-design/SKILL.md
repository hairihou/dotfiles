---
name: visual-design
description: Carry a visual surface's structure in its layout instead of in text that names the structure, in boxes and lines drawn around it, or in decoration added for emphasis, and take its colors, type, and spacing from the design system or brand in use rather than a stock look. Use when building or revising anything people look at, such as UI screens and components, dashboards, stories, artifacts, slides, and diagrams, alongside any chart or page-design skill that also applies, and when reviewing one just written. Not for prose documents, whose structure is their headings.
---

# Visual Design

What belongs together, what comes first, and what matters most are shown by proximity, alignment, order, and size or weight. Text that names that structure makes the reader read what they could already see. Visible text is for meaning the layout cannot carry.

## Removal Test

After composing, go through every piece of visible text that names or introduces something rather than being the content itself: eyebrows (`01 // FEATURES`), captions, a `Label:` before a value, table column headers, step numbers, legends, helper text. Page titles and section headings are outside this test and stay visible. For each, picture the surface without it and name what a reader would then get wrong. Keep it only when you can name that error. Otherwise remove it, and if the grouping turns unclear, fix the grouping with spacing, alignment, order, or weight rather than restoring the text. Table column headers are judged as one row: keep the whole row when any column needs its header, and drop it only when every column reads on its own. In a table of records, some column almost always needs its header, so the row usually stays. When a narrow layout stacks each row into a block, the header row is gone, and each field's label is judged on its own like a `Label:` before a value.

### Errors That Justify Keeping Text

- A form control loses its visible label. A placeholder is not a label. A search field is labeled by a Search button or search icon directly beside it and needs no other visible label
- An input loses the format it requires (`MM/YY`), and its label does not state it
- A value loses its unit, its basis, or what it is compared against, and the value alone does not show it. When the source does not give that basis, leave it out and say so in the reply rather than inventing one
- Two groups that look alike differ in a way their content does not show

"It reads clearer" without a named error does not justify keeping text, and neither does a template that had a title in that spot.

## Separators

Separate groups with the lightest means that works, in this order: space, then a line, then a background fill. Each step adds something the reader has to look past, so move to the next only when you can name what a reader would misgroup without it.

- Space: the gap between groups is larger than every gap inside a group. Get this right before adding anything else
- Line: only where adjacent groups hold different kinds of information and space alone leaves the boundary unclear
  - Not between items of the same kind, except table rows, where one neutral rule per row (not alternating row fills) keeps a row's cells together across columns. A list of records stacked as blocks is not a table, even when one value such as a total is right-aligned across records: space separates its records
  - A dot or pipe between inline values (`Dec 5 · 6 items`) is a line drawn in text: put the values on separate lines or in separate columns first. A comma inside one phrase (`Delivered, $5.00 refunded`) is punctuation, not a separator. So is a `・` joining parallel words in one Japanese phrase (`書名・著者名`), while a `・` between separate values (`佐藤 健・12月18日`) is a separator
- Background fill: only where lines would pile up, or one region must stand apart from the rest of the surface. Never inside another filled or bordered region

This order governs how groups are separated. A control's own surface (a button's or chip's fill, an input's border, a hover or selected state) shows that it can be operated and is judged under Emphasis, so a filled chip may sit inside a bordered box.

A template that boxes every section does not justify a box, and neither does a page background tinted only so white cards stand out against it, unless a design system in use sets that tint as the page background. With no design system in view, the tint fails.

## Emphasis

Size, weight, color, and decoration tell the reader what matters most. Spend them only where you can name what a reader would misread without them: which item matters, or what state it is in. Prefer the content itself to say it (a word, a status chip, whether an action is offered) before adding emphasis on top. Emphasis added so the surface looks designed carries no information and competes with the content.

### Decorations That Fail

- A stripe on one edge of a card, row, or panel (an edge thicker or in a different color than its other edges, which its siblings do not share) or a tab or notch protruding from its top edge, to mark it as important, current, or selected. When nothing else shows that state, such as the current item in a navigation list, mark the whole item with weight or a fill instead of one edge. A neutral divider every sibling has is a separator, not a stripe
- A gradient, glow, or blurred color blob, such as a diagonal gradient on a button or an aurora behind a hero, unless a design system in use sets it. Use one flat color wherever it carries the same meaning
- An emoji in a heading, navigation link, button label, or list item. Where an icon is used instead, take every icon from one icon set at one stroke weight, in the surrounding text color and no taller than the font size of the text beside it. A text glyph standing in for an icon (`→`, `✓`, `×`) and an icon drawn by hand beside the set each count as a second set. With no icon library in view, icons drawn inline are one set when they share a viewBox, a stroke weight, and line caps
- A rank, index, or step number set much larger, in a different color, or zero-padded ("01") to look editorial. When the order already shows it, the removal test drops it; when it stays, write it at the item's text size ("1. Title")
- A status badge or indicator for a state that cannot be otherwise on that surface, such as `LIVE` on a static page, `ACTIVE` on an account that is always active, or `SYSTEM READY`. Show a status only when it can differ and the reader acts on the difference (`DISCONNECTED`, `SYNCING (3 left)`), and animate it only while work is actually running
- An animation that plays because an element scrolled into view or the page loaded, such as a fade-up on each section. Animate only what changed in response to the reader's action or to new data, so the motion shows what changed and where it came from
- A container restyled to draw attention or to tell states apart (a tinted fill, a colored border, a shadow), such as the one metric tile that needs action, or a "your turn" panel tinted while the "their turn" panel stays gray. When a word, a status chip, or whether an action is offered already shows the state, keep every container the same; color may tint that text, not the container. A data mark, such as a meter's fill or a bar, is not a container: its color and geometry come from the chart skill in use, and with none in view it keeps one neutral fill while the text beside it carries the state
- The same emphasis repeated on every item of a list or table, so it no longer tells any item apart, such as a red chip on every row of a list that only holds overdue rows

A number set large stays when the number is itself the value the reader came to read, such as a metric, with its label beside it.

## Visual Style

Take color, typeface, and backdrop from the design system, brand, or other design skill or guide in use. With none in view, use neutral colors at high contrast, the platform's system typeface, and a plain backdrop, and add color only where Emphasis calls for it. Do not pick a look so the surface seems less generated: the look reached for then is the next stock one, such as an oatmeal background, an editorial serif paired with a monospace face, and a terracotta or sage accent in place of an indigo gradient. Fit the style to the medium and the domain: a business inventory tool does not dress as a print catalog. A second typeface, such as a brand serif kept for marketing headlines, appears only where the design system assigns it.

## Scales

Spacing, text size, and corner radius each take their values from a scale: the design system's when one is in use, otherwise one set before composing, such as spacing in multiples of 4px and three text sizes. A value off the scale (18px of padding where the scale steps from 16 to 20) differs from its neighbors by too little to mean anything and reads as a misalignment. Replace it with the nearest step. The spacing scale covers padding, margin, and gap. Border and outline widths and offsets are strokes, not spacing, and lengths inside a data mark (the gap between a meter's segments) follow the chart skill in use. A nudge that lines one element up with its neighbor (`margin-top: 2px` on a radio) is spacing: align the two through the layout (baseline or center alignment) instead.

- Text size: a larger size only where Emphasis names what a reader would misread without it. Try the regular size in a lighter neutral for secondary text, or a heavier weight for a heading, before a new size. A one-line prompt above a single input does not take the page-title size. When a metric or a name inside the page lands on the page title's size, keep the scale and set it at regular weight so the title stays the heaviest text at that size. A dialog's title is a heading inside the page: it takes the heading size and weight, not the page title's, whichever element marks it up
- Corner radius: where a rounded element sits inside a rounded container, the container's radius is the element's radius plus the padding between them, with the two radii and the padding picked so each is a step of its scale. With equal radii the gap between the two curves is wider at the corners than along the edges. When no steps fit because the padding is larger than the largest radius step (a button 24px inside a dialog), the two curves are too far apart to read as a pair, and the container takes its radius from the scale on its own
- Token name: a token added to the system is named for its role (`button-hover`), not for a mood (`quiet`), so its next use can be checked against the name

## Japanese Text

- Line height: Japanese characters fill their em box, so lines set at a spacing tuned for Latin text run together. With no design system setting it, keep body text at 1.5 or more, about 1.7 at 16px, and set headings tighter than body: 1.5 at 20 to 32px, 1.4 above that
- Weight: some Japanese fonts ship only regular and bold, and a weight between them renders as one of the two. Carry a hierarchy level on a medium or semibold weight only when the font in use has it
- Line breaks: shorten a heading or button label, or give it more width, before controlling where it breaks. `word-break: auto-phrase` can still split a compound word in a long title in a narrow column, so keep it only where the rendered result breaks better than without it
- Length: a full-width character takes about twice the width of a half-width one, so fill a field to its character limit with full-width text when checking the rendered surface

## Removing Text Is Not Removing Semantics

Assistive technology may still need what the removal test took off the screen. An icon-only control keeps its accessible name. Check this after the removal test, not in place of it.

## Checking the Rendered Surface

Grouping and emphasis are judged on what the reader sees, and source code does not show where gaps collapse or groups wrap into each other. When a browser or screenshot tool is available, render the surface at the widest and narrowest widths it is meant to work at and look for groups that run together or split apart, and emphasis that lands on something other than the intended item. When it cannot be rendered, because no tool exists or its use is refused, say in the reply that the layout was not viewed.

Fill the surface with values the data can actually hold, not the best case: the longest name the schema allows, an empty list, a zero, the number with the most digits, a series with gaps and spikes. When the schema or the API's limits are in view, read them for those bounds, and count the length of a value written to sit at a limit instead of estimating it: a name meant to be 120 characters that runs to 125 is a record the schema cannot hold. A text value at its length limit is a record that will arrive, so it stays in the sample that ships. Only a numeric bound no real record would reach, such as an order total at the integer maximum, may be exercised in a temporary copy instead; name in the reply the bounds checked that way. A layout checked only against short names and smooth curves breaks on the first real record. When the surface cannot be refilled, because a review must leave the file as it is or no schema is in view, name in the reply the bounds that were not exercised.

## Reviewing Instead of Writing

Run the removal test against the diff, or against the whole surface when there is no diff. For each piece of text that fails it, report what in the layout already carries its meaning, or the layout change that would. Do the same for each border, divider, and filled container against the separator order, for each enlarged, colored, or decorated element against Emphasis, for the colors, typefaces, and backdrop against Visual Style, and for each spacing, text size, and radius value against Scales.
