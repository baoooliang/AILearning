# Lesson 1-2: DeerFlow lead agent factory and tool assembly

[Lecture PDF](../../course_materials/week07/1-2_%E4%B8%BBAgent%E5%B7%A5%E5%8E%82%E4%B8%8E%E5%B7%A5%E5%85%B7%E7%BB%84%E8%A3%85.pdf)

## Overview

Identical questions can produce different actions when the host assembles different capabilities. Trace the configuration that reached the running graph.

## Core Concepts

**Begin at make_lead_agent in agents/lead_agent/agent.py.** Inspect model selection, feature flags and get_available_tools for the request.

**Compare the actual tool names, descriptions and argument schemas with the system prompt.** Advertising a capability without binding its tool leaves the model unable to execute it.

**Follow assemble_lead_agent and create_deerflow_agent through the factory.** Inspect middleware order, extra middleware and the checkpointer separately from the model’s choice to invoke a tool.

## Architecture / Design Patterns

configuration → feature selection → tools and prompt → factory → runnable graph

## Key Takeaways

- Begin at make_lead_agent in agents/lead_agent/agent.py.
- Compare the actual tool names, descriptions and argument schemas with the system prompt.
- Follow assemble_lead_agent and create_deerflow_agent through the factory.

## Practice Questions

1. How would you distinguish a missing tool from an unused tool?
2. What must be held constant when comparing two runs?

## Code Walkthrough

No matching course code directory is available. The walkthrough follows the lecture PDF only.
