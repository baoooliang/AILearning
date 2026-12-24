# Lesson 1-5: DeerFlow subagents and reusable skills

[Lecture PDF](../../course_materials/week07/1-5_%E5%AD%90Agent%E5%8D%8F%E4%BD%9C%E4%B8%8ESkills%E5%A4%8D%E7%94%A8.pdf)

## Overview

A literature review can split paper extraction into batches. A shared method makes findings comparable while the lead agent remains responsible for the synthesis.

## Core Concepts

**Define an extraction schema with paper_id, method, finding, limitation and evidence_scope.** An abstract alone supports narrower conclusions than full text.

**Follow the task tool into SubagentExecutor and inspect the context snapshot.** Give each worker explicit sources, boundaries and output requirements. Check status and completeness before merging.

**SKILL.md captures the procedure and scripts can validate records.** Reconcile missing papers, duplicates and conflicting results against the sources before saving a report.

## Architecture / Design Patterns

lead agent → task batches → context snapshots → skill-guided extraction → validation → synthesis

## Key Takeaways

- Define an extraction schema with paper_id, method, finding, limitation and evidence_scope.
- Follow the task tool into SubagentExecutor and inspect the context snapshot.
- SKILL.md captures the procedure and scripts can validate records.

## Practice Questions

1. What should a worker report when only an abstract is available?
2. Why can a completed batch still be unusable?

## Code Walkthrough

No matching course code directory is available. The walkthrough follows the lecture PDF only.
