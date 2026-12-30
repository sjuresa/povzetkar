# Development Methodology Comparison

## Revision History
| Version | Date              | Author       | Changes                                                                                                                                         |
|---------|-------------------|--------------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| 2.6     | 2026-12-30        | Povzetkar AI | Section 7: v0.23 outcome of the negative-test and gate-cost proposals (POV-268). |
| 2.5     | 2026-12-25        | Povzetkar AI | Section 7: v0.22 outcome of the negative-test and gate-cost proposals (POV-256). |
| 2.4     | 2026-12-12        | Povzetkar AI | Section 7: both v0.21.0 proposals (estimates, review sessions) marked as dropped by the PO at the v0.22.0 initialisation (POV-240). |
| 2.3     | 2026-12-05        | Povzetkar AI | Section 7: v0.21 outcome of the v0.19 proposals and two new candidate proposals from the v0.21.0 retrospective (estimates, review sessions) (POV-239). |
| 2.2     | 2026-10-10        | Povzetkar AI | One retrospective per version (task notes + synthesis) in "Asynchronous Ceremonies" and Lean "Amplify Learning"; Section 7: the review-round stopping rule and the v0.20.0 proposals marked as applied by POV-226. |
| 2.1     | 2026-10-10        | Povzetkar AI | Section 7: v0.20.0 outcome of the three v0.19 proposals; pointer to the v0.20.0 process-weight proposals (POV-225). |
| 2.0     | 2026-09-27        | Povzetkar AI | Section 7 refilled with three proposals from the v0.19.0 retrospective (POV-211): a negative test for every control, a stopping rule for review rounds, measuring the cost of the process gates. |
| 1.9     | June 26 2026      | Povzetkar AI | Refreshed for the task-first model (POV-191, v0.18.0): updated Scrum "Sprint Backlog"/time-box and "Asynchronous Ceremonies" (two-level retrospective) and Lean "Amplify Learning"/"See the Whole" to reflect task-first delivery and the new `docs/versions/vX.Y.Z/` artifact structure. Section 7 remains empty. |
| 1.8     | March 18, 2026    | Povzetkar AI | Removed "Automated Dependency Vulnerability Scanning" from proposed practices as it was adopted in v0.12.0. |
| 1.7     | February 20, 2026 | Povzetkar AI | Removed "Architectural Decision Records (ADRs)" from proposed practices as it was adopted in v0.10.0.           |
| 1.6     | January 20, 2026  | Povzetkar AI | Removed "Codified Testing Patterns" from proposed practices as it was adopted in v0.8.0.                                                        |
| 1.5     | January 17, 2026  | Povzetkar AI | Updated "Amplify Learning" section to reflect the adopted Project-Wide Documentation Review practice.                                           |
| 1.4     | January 6, 2026   | Povzetkar AI | Added "Codified Testing Patterns" to proposed improvements based on v0.6.2 retrospective.                                                       |
| 1.3     | November 1, 2025  | Povzetkar AI | Integrated adopted practices (Retrospectives, Value Stream Focus) into the core methodology. Section 7 now only contains proposed improvements. |
| 1.2     | September 9, 2025 | Povzetkar AI | Refined Section 7 to clarify the adoption status of new practices.                                                                              |
| 1.1     | September 1, 2025 | Povzetkar AI | Added section on adopted practices for improvement.                                                                                             |
| 1.0     | September 1, 2025 | Povzetkar AI | Initial version of the methodology comparison.                                                                                                  |

## 1. Introduction

> **Note:** This document provides the historical context and rationale for our chosen approach. For the definitive, operational guide on *how* we work today, please refer to **[`docs/process/methodology.md`](../process/methodology.md)**.

---

This document analyzes our current development process by comparing it to established agile methodologies. The goal is to understand the strengths of our hybrid approach and identify what makes it effective for our specific context.

Our process can be described as a **structured, asynchronous, single-flow process inspired by Agile principles**. It is tailored for a collaboration between a single developer (the AI) and a single product owner/technical lead (the user).

---

## 2. Comparison with Scrum

Scrum is a framework for developing complex products, emphasizing iterative progress in fixed-length iterations called Sprints.

### Similarities to Scrum

*   **Product Backlog:** Two documents share this role: `roadmap.md` holds the larger intentions (*Next*, *Later*; without an order), `docs/backlog/improvements.md` the small items, with a `## Priority` list the PO ranks.
*   **Sprint Backlog:** Historically (through v0.17.0), a per-version `docs/versions/vX.Y-tasks.md` file acted as a Sprint Backlog. As of the **task-first model** (POV-191, v0.18.0), the task — defined in `agent_logs/task.md` and closed out in the version hub `docs/versions/vX.Y.Z/version.md` — is the primary planning and delivery unit; the version is a retrospective label, not a pre-committed batch.
*   **Increment:** Each successfully completed version is a valuable, potentially shippable increment of the product.
*   **Roles:**
    *   You act as the **Product Owner**: You define the vision (`roadmap.md`), prioritize features, and provide feedback and approval.
    *   I act as the **Development Team**: I execute the plan and deliver the increment. I also embody some aspects of a **Scrum Master** by enforcing the process defined in `AGENT.md`.

*   **Definition of Done (DoD):** As of v0.6.1, we have formally adopted a DoD. This is an explicit checklist that a task must meet to be considered complete, ensuring quality and consistency.
### Differences from Scrum

*   **No Fixed Time-Boxes (Sprints):** We do not operate in fixed-length Sprints. Under the task-first model (POV-191), a version is declared complete by an explicit PO decision — not by exhausting a pre-defined task list. This provides flexibility.
*   **Asynchronous Ceremonies:** We do not have formal, synchronous meetings like Daily Scrums or Sprint Reviews. However, we have adopted an asynchronous, **two-layer retrospective** practice in one file per version (`docs/versions/vX.Y.Z/retrospective.md`): each task appends its notes as it closes, and a cross-task synthesis of trends and process health follows when the version is finalised. (Prior to v0.18.0 the retrospective was a single `docs/retrospectives/vX.Y-retrospective.md` file; v0.18.0–v0.20.0 kept a separate `POV-XXX-retrospective.md` per task; since v0.21.0 (POV-226) the task notes are back in the version file.)

---

## 3. Comparison with Kanban

Kanban is a method for managing knowledge work with an emphasis on continuous delivery and not overloading the development team.

### Similarities to Kanban

*   **Visualize the Workflow:** We use an external issue tracking system (YouTrack/Jira) with columns like `Submitted`, `In Progress`, and `Fixed`. This is a direct implementation of a Kanban board and serves as the primary tool for visualizing the state of work items.
*   **Limit Work In Progress (WIP):** This is a core principle of our process. Our WIP limit is strictly **1**. I only ever work on a single task at a time, from planning to execution. This ensures maximum focus and quality.
*   **Manage Flow:** We focus on getting one task from "planned" to "done" as efficiently as possible.
*   **Make Policies Explicit:** This is one of our greatest strengths. `AGENT.md` is the ultimate explicit policy document. It defines every rule of our engagement, leaving no room for ambiguity.
*   **Implement Feedback Loops & Improve Collaboratively:** Our entire interaction is a feedback loop. This discussion, which leads to process improvements, is a core tenet of Kanban (and Kaizen).

### Differences from Kanban

*   **Continuous Delivery vs. Batches:** A pure Kanban system often focuses on a continuous flow of small, individual items. We tend to batch our work into larger, cohesive "versions" (like v0.5). In this respect, we are slightly more like Scrum.

---

## 4. Comparison with Extreme Programming (XP)

Extreme Programming is a highly disciplined methodology focused on technical practices that produce high-quality code. Many of its core practices are surprisingly similar to our own.

### Similarities to XP

*   **Pair Programming:** Our interaction is a form of **asynchronous pair programming**. You act as the "navigator," providing direction, reviewing plans, and catching strategic errors. I act as the "driver," focusing on the tactical implementation of the code. This separation of concerns is a key benefit of pairing.
*   **Test-Driven Development (TDD):** This is a non-negotiable part of my process, as mandated by `AGENT.md`. We write tests before or alongside the code, not after.
*   **Simple Design:** We actively strive to find the simplest solution that works, as demonstrated by our discussions to simplify the v0.5 migration plan. We avoid over-engineering.
*   **Refactoring:** We continuously refactor the code and even the documentation to improve clarity and maintainability.
*   **Small Releases:** Our version-based increments (v0.5, v0.6) are analogous to XP's concept of small, frequent releases that deliver value.
*   **Spike Tasks:** For features with significant technical unknowns (e.g., analyzing performance under load), we create dedicated, time-boxed "Spike" tasks. The deliverable is knowledge and a documented recommendation, which de-risks future development.

### Differences from XP

*   **On-site Customer:** XP traditionally calls for a customer to be on-site and available for immediate consultation. Our asynchronous model is a necessary adaptation.
*   **Collective Code Ownership:** While you have ultimate ownership, I am empowered to suggest and make changes across the entire codebase, which aligns with the spirit of collective ownership.

---

## 5. Alignment with Lean Software Development Principles

Lean is less of a methodology and more of a guiding philosophy. Our process aligns well with its core principles.

*   **Eliminate Waste:** Our decision to simplify the v0.5 migration script to a direct database write instead of building a throwaway API is a perfect example of eliminating waste (in this case, unnecessary, temporary code).
*   **Amplify Learning:** We have institutionalized this through two mechanisms:
    1.  **Per-Task Brainstorm, Walkthrough & Task Notes:** Each task captures scope rationale in `agent_logs/task.md` (Brainstorm) and closes with a walkthrough and its notes in the version retrospective, both in `docs/versions/vX.Y.Z/`. (Prior to the task-first model, rationale lived in per-version `docs/versions/*-planning-process.md` files.)
    2.  **Project-Wide Documentation Review:** A mandatory phase at the end of every version (Phase 3.2 in the checklist) where we systematically review and refresh core documentation (`docs/sdlc`, `docs/analysis`, etc.) to prevent knowledge rot.
*   **Decide as Late as Possible:** We have a high-level `roadmap.md` but make detailed, binding decisions only for the immediate version we are working on. This allows us to adapt as we learn more.
*   **Build Integrity In:** Our strict adherence to TDD and automated verification steps ensures that quality is built into the process from the beginning, not added as an afterthought.
*   **See the Whole:** During the per-task Brainstorm and PPP planning interviews, we explicitly consider how the task contributes to the overall project goals defined in `roadmap.md`. This ensures we maintain a long-term architectural vision and avoid local optimizations that harm the overall system.

---

## 6. Conclusion

Our methodology is a pragmatic **hybrid** that successfully combines:

*   The **structured planning and version-based increments** from **Scrum**.
*   The **flow management, WIP limits, and explicit policies** from **Kanban**.
*   The **disciplined technical practices (TDD, Pair Programming, Simple Design)** from **Extreme Programming**.
*   The **overarching philosophy of eliminating waste and amplifying learning** from **Lean**.

It deliberately omits the formal, synchronous ceremonies of Scrum, as they are designed for coordinating teams and are unnecessary in our one-to-one, asynchronous collaboration. This makes our process highly efficient and tailored to our unique working relationship.

---

## 7. Proposed Practices for Continuous Improvement

*Proposals from the v0.19.0 retrospective (POV-211), with their outcome — candidates unless marked applied:*

*   **A negative test for every control.** v0.19's defects were controls that did not operate (unauthenticated `/q/metrics`, 13 ignored config keys, a non-blocking planning audit — POV-207, POV-208, POV-203). Proposal: every security control, config guard or CI gate ships with a test that shows the unwanted input being *rejected*, demonstrated red on the realistic historical failure rather than an invented typo (POV-208) — a candidate rule for `quality-mandates.md`. *v0.20:* practised without a rule — the scheduler test red with the defect put back (POV-213), the CI scan red on the vulnerable lockfile (POV-224), the SPA allow-list and the XHR 401 red before the fix (POV-221). Still a candidate. *v0.21:* the ER-diagram drift check in CI rejects a stale generated file (POV-231) and the generated API client is checked against every build's spec (POV-237); still no written rule. *v0.22:* the review-loop guards were each shown to reject the bypass (POV-246); the authorization tests for the Quarkus fix found no bypass on the old version, so they guard without proving the fix (POV-249). Still a candidate. *v0.23:* the wait step of CI was shown to fail without a database, and the key tests to fail without the exclusion that protects them (POV-262). Still a candidate.
*   **A stopping rule for review rounds.** Later review rounds showed diminishing returns and, once, a reversal of the previous round (POV-208, POV-209, POV-210); the PO had to stop each cascade. Proposal: after a round with no high-severity finding, the agent proposes to stop, listing why the remaining findings are cosmetic or only move code; the PO still decides (`workflow-mandatory.md` Step 7). *v0.20:* not adopted; the PO stopped or limited the rounds in every task (11 of 11). Carried into the v0.20 proposals below (#2). *Applied in v0.21 (POV-226)* in the PO's amended form: a further round runs only with the PO's confirmation, on the agent's proposal with reasons.
*   **Measure the cost of the process gates.** *Largely done in v0.20:* the task Time Logs and retrospectives recorded the process-weight evidence (POV-212 feed-forward) — the YouTrack-record time is missing for two tasks — and the v0.20 retrospective §3 puts it together with the booked work items. *v0.21:* the retrospective §3 sets estimates against booked times (70 % booked on average: 68 % before and 70 % after the POV-226 estimation rule). *v0.22:* 81 % booked over 15 tasks ([retrospective §3](../versions/v0.22.0/retrospective.md#3-process-health)). *v0.23:* 80 % booked over the eight tasks with an estimate ([retrospective §3](../versions/v0.23.0/retrospective.md#3-process-health)).

*Proposals from the v0.20.0 retrospective (POV-225):* the seven keep / reduce / drop proposals on the process gates, with the PO's decision per point, are in [the v0.20.0 retrospective §3](../versions/v0.20.0/retrospective.md#3-process-health). The adopted ones were applied by POV-226 (v0.21), partly amended in its Brainstorm: the first review round is the default with a justified-skip exception; the internal (independent) reviews of definition and plan stay the PO's choice without a written rule, while the agent's own self-review becomes mandatory; plus one retrospective per version and task time booked by span.

*Proposals from the v0.21.0 retrospective (POV-239) — both dropped by the PO at the v0.22.0 initialisation (POV-240, 2026-12-11): the estimate rule stays as it is (estimates err on the high side, which blocks nothing), and fresh sessions stay the default without a `--resume` comparison:*

*   **Estimates still overshoot.** Booked time was 70 % of the estimate over the ten tasks of v0.21 — 68 % before and 70 % after the "estimate from booked time of comparable tasks" rule (POV-226), so the rule did not move the average ([v0.21.0 retrospective §3](../versions/v0.21.0/retrospective.md#3-process-health)). Proposal: decide at the next version initialisation whether the estimate rule takes the booked share of past estimates into account.
*   **Cross-agent review: fresh sessions or `--resume`.** The automated loop (POV-238, `docs/protocols/cross-agent-review.md`) became the default pre-commit driver and, at the PO's request, also reviews the definition and the plan. Proposal: compare review quality and cost of fresh sessions against `--resume` over the next tasks and keep or drop the comparison (POV-238 feed-forward).
