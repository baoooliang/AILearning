# /convert — Convert Course Materials to English Knowledge Files

Convert all unconverted PDF course lessons into English Markdown knowledge files
stored under `knowledge/`. Already-converted lessons are skipped automatically.

## Step-by-step procedure

### 1. Find pending lessons

```bash
python tools/convert_course.py list-pending
```

This prints a JSON array. Each entry has:
- `week` — e.g. `"week01"`
- `lesson` — e.g. `"1-3"`
- `pdf` — absolute path to the PDF
- `code_dir` — absolute path to the matching `course_code/<week>/<lesson>` dir, or null

If the array is empty, print "All lessons are up to date." and stop.

### 2. For each pending lesson, convert it

For **each** entry in the pending list:

**a. Extract raw PDF text**

```bash
python tools/pdf_to_markdown.py "<pdf_path>"
```

This outputs the raw content (likely Chinese). Keep it in memory — do not save it.

**b. Read all code files**

```bash
python tools/convert_course.py lesson-info <week> <lesson>
```

Read every file listed under `code_files`. These are the sample implementations
that accompany the lecture.

**c. Write the English knowledge document**

Create `knowledge/<week>/<lesson>.md` (create parent dirs as needed).

The document **must be entirely in English** — translate all Chinese content.
Use this structure:

```
# Lesson <lesson>: <Descriptive English Title>

## Overview
<2-4 sentence summary of what this lesson covers and why it matters>

## Core Concepts
<Bulleted or headed breakdown of every key idea from the PDF. Translate faithfully.>

## Architecture / Design Patterns
<If the lesson introduces a pattern (e.g. Agent Loop, Tool Runtime), describe it
clearly with a diagram in text/ASCII if helpful.>

## Code Walkthrough

For each code file from course_code/<week>/<lesson>/:

### `<filename>`
<1-2 sentences on what this file demonstrates>

```<language>
<full file content>
```

## Key Takeaways
<3-5 bullet points — the most important things to remember from this lesson>

## Practice Questions
<2-3 questions a learner should be able to answer after studying this lesson>
```

**d. Report progress**

After saving each file, print: `✓ knowledge/<week>/<lesson>.md`

### 3. Final summary

After processing all pending lessons print a summary:
```
Converted N lesson(s):
  - week01/1-2
  - week01/1-3
  ...
```

## Important rules

- **All output must be in English** — never leave Chinese text in the knowledge files.
- Do not skip or abbreviate code files — include the full content.
- If a PDF has no matching `course_code` directory, note that in the document and
  proceed with PDF content only.
- The `knowledge/` path is `<repo_root>/knowledge/`. Create it if it does not exist.
