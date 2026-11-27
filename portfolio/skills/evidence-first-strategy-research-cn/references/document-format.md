# Formal Chinese research-report Word format

Use this format when the user asks for a formal Chinese research article or report and has not supplied a template.

The intent is a restrained black-and-white research document, not a colorful executive slide deck.

## Page

- Size: A4 portrait, 210 × 297 mm.
- Margins: 25 mm on all sides.
- Header/footer distance: 12 mm.
- Cover: separate first page.
- Body: continuous article layout; do not force every first-level section onto a new page.
- Page number: centered in the footer, black, 10.5 pt.
- Running header: none by default.

## Fonts

- Chinese body: 宋体, 12 pt.
- Latin letters and Arabic numbers: Times New Roman, 12 pt.
- Body color: black `#000000`.
- Emphasis: bold black; no colored emphasis.
- First-level heading: 黑体, 15 pt, bold, black, left-aligned.
- Second-level heading: 黑体, 14 pt, bold, black, left-aligned.
- Caption: 宋体, 10.5 pt, bold, black, centered.
- Reference entries: 宋体 / Times New Roman, 10.5 pt, black.

Set both Latin and East Asian font properties in OOXML. Do not rely only on the visible font name in `python-docx`.

## Paragraphs

- Alignment: justified.
- First-line indent: 24 pt, equivalent to two 12 pt Chinese characters.
- Line spacing: fixed 20 pt.
- Paragraph spacing: 0 pt before and after for body paragraphs.
- First-level heading: 0 pt before, 12 pt after.
- Second-level heading: 10 pt before, 6 pt after.
- Keep headings with the following paragraph.
- Use widow/orphan control.

## Cover

Use text, not a full-page image.

- “研究报告”: 16 pt 黑体, centered.
- Main title: 22 pt 黑体, centered.
- Subtitle: 16 pt 黑体, centered.
- Organization and date: 12 pt 宋体, centered.
- All text black.
- No color bar, gradient, full-page illustration, decorative rule, or brand-card layout.

## Tables

- Use only for genuine comparison.
- Caption above the table.
- Table text: 10.5 pt 宋体 / Times New Roman.
- Header: bold black text on white.
- Body: black text on white.
- Borders: thin black lines.
- No zebra fill or brand colors.
- Set exact DXA table and cell widths.
- Repeat the header row on page breaks.
- Do not use fixed row heights.
- Prevent a row from splitting when practical.
- Keep cell margins sufficient for legibility.

## Figures

- Keep figures rare and evidence-led.
- Figure title below the figure unless a supplied template says otherwise.
- Use black/gray only unless color is necessary to interpret data.
- Every figure must remain readable when printed.
- Add source notes for externally derived data.

## References

- Use sequential numeric citations when the report uses `[1]`, `[2]`, and ranges.
- Follow the currently effective GB/T 7714 standard at execution time.
- Include authors or institution, title, source/venue, year, pages where applicable, DOI or original URL.
- Use a hanging indent of about 7.4 mm.
- Use single-column references for formal article layout.
- Do not replace visible URLs with the placeholder text “原文链接.”

## Validation

Before delivery, inspect the DOCX structure:

- no non-black text runs;
- no non-white table fills;
- body, heading, caption, and reference styles carry the specified fonts and sizes;
- A4 page size and 25 mm margins are encoded in every section;
- every table has fixed DXA geometry;
- references are complete and contiguous;
- no placeholder text remains.

Render to page images and inspect every page when a renderer is available. If the rendering engine is unavailable, use Word-native pagination plus structural audits and disclose that limitation.

