# Lesson 1-8: Evaluating DeerFlow changes for release

[Lecture PDF](../../course_materials/week07/1-8_%E5%BB%BA%E7%AB%8BAgent%E8%AF%84%E4%BC%B0%E4%BD%93%E7%B3%BB.pdf)

## Overview

A saved research report is one acceptance condition. A release decision also needs evidence about sources, scope, execution cost and reproducibility.

## Core Concepts

**Version each case with a split, fixture ID, must and must_not checks, rubric, timeout and repetitions.** Require report creation and scope disclosure and disallow invented references.

**Run baseline and candidate variants on equivalent fixtures.** Save each run’s artifacts, tool trajectory, timing and failure state. Keep assessment data separate from prompt tuning.

**Apply deterministic checks before rubric scoring.** Review disagreements and repeated failures by case. Compare quality gains against cost and hard constraints, then retain regressions for the next release.

## Architecture / Design Patterns

dataset → variants → repeated runs → checks and rubric → paired review → release decision

## Key Takeaways

- Version each case with a split, fixture ID, must and must_not checks, rubric, timeout and repetitions.
- Run baseline and candidate variants on equivalent fixtures.
- Apply deterministic checks before rubric scoring.

## Practice Questions

1. Why can a high average score conceal a release blocker?
2. How would you distinguish an unstable run from a consistent regression?

## Code Walkthrough

No matching course code directory is available. The walkthrough follows the lecture PDF only.
