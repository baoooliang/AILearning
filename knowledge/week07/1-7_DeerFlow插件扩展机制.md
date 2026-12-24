# Lesson 1-7: Extending DeerFlow through plugins

[Lecture PDF](../../course_materials/week07/1-7_DeerFlow%E6%8F%92%E4%BB%B6%E6%89%A9%E5%B1%95%E6%9C%BA%E5%88%B6.pdf)

## Overview

Choose an extension according to the change needed. A reusable procedure, a callable operation and a lifecycle hook have different integration points.

## Core Concepts

**Use a skill for instructions, a tool for an operation and middleware for behavior around execution.** Prefer the public deerflow-extension-api contract for packaged integrations.

**Follow installation, discovery, configuration and registry contributions.** Check enabled flags and required dependencies before constructing a service or registering middleware.

**Verify startup, registry visibility and actual invocation with a minimal example.** Exercise disabled and invalid configurations and confirm the host behaves as expected after removal.

## Architecture / Design Patterns

package → discovery → config validation → registry → host assembly → invocation

## Key Takeaways

- Use a skill for instructions, a tool for an operation and middleware for behavior around execution.
- Follow installation, discovery, configuration and registry contributions.
- Verify startup, registry visibility and actual invocation with a minimal example.

## Practice Questions

1. How can a package install successfully yet contribute nothing?
2. Which test demonstrates that a hook actually ran?

## Code Walkthrough

No matching course code directory is available. The walkthrough follows the lecture PDF only.
