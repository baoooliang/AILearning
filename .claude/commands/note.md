# /note — Save Previous Q&A as a Side Note in notes.md

Take the most recent question the user asked and the answer you gave, distill them into
a concise side note, and insert it into the correct section of `notes.md`.

## Step-by-step procedure

### 1. Identify the Q&A to save

Look at the conversation immediately before the user typed `/note` (or "note"):
- **Question**: the user's last substantive message (ignore the "note" command itself)
- **Answer**: your most recent response to that question

### 2. Determine the target section

Read `notes.md` to see the existing sections (Week / Lesson headings).
Map the Q&A topic to the most relevant section using this priority:
1. If the topic is clearly about a specific lesson (1-1 through 2-5 or later), insert under that lesson's heading.
2. If the topic spans multiple lessons or is a cross-cutting pattern, insert under `## Key Cross-Cutting Patterns`.
3. If no existing section fits, append a new subsection at the end of the closest week.

### 3. Compose the side note

Distill the Q&A into a concise blockquote with the `**Side note**` prefix.
- Keep it short: 3-8 lines max.
- Preserve key terms, code snippets, or tables if they are essential to the answer.
- Do not copy the full answer verbatim — summarize the core insight.

Format:
```
> **Side note — <topic title>:** <1-sentence summary or table>
> <additional lines as needed>
```

### 4. Insert the side note

Place the blockquote directly **after** the section heading and any intro sentence,
but **before** the first bullet or code block in that section — so it reads as an
annotation on the section, not embedded in a list.

If the section already has one or more side notes, append the new one after the last
existing side note block.

Edit `notes.md` using the Edit tool (never rewrite the whole file).

### 5. Confirm

Print one line: `Added side note to <section name> in notes.md.`

## Rules

- Never alter existing content — only insert new blockquote lines.
- Always answer in English regardless of what the source material contains.
- If the topic genuinely does not fit any section, say so and ask the user which section to use before editing.
