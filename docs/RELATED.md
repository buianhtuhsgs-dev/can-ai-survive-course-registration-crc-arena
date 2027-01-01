# What CRC Arena measures alongside prior work

CRC stands for Course Registration Challenge. The proposed contribution is a controlled combination of shared section capacity, combinatorial completion, asynchronous execution, stale private feedback, independent drops and late cancellation. A second contribution is a way to inspect exactly which complete timetables disappear after a particular event. Each component has precedents.

| Primary source | Shared problem | Design choice in CRC |
|---|---|---|
| [MultiAgentBench](https://aclanthology.org/2025.acl-long.421/) | Milestones in collaboration and competition between LLM agents | Separate final completion from the feasibility of recovering a timetable after each event. CRC does not include negotiation |
| [Market-Bench](https://aclanthology.org/2026.acl-long.1853/) | Competition for limited supply and the distribution of outcomes | Examine how one change of strategy affects the other students sharing a queue |
| [StuLife, §A.4](https://arxiv.org/html/2508.19005v6) | Course selection with degree constraints and limited priority resources | Focus one session on two interactive entrants trying to secure individual seats from the same live pool |
| [The 2001 Trading Agent Competition](https://cdn.aaai.org/AAAI/2002/AAAI02-138.pdf) | Competitors acquire complementary scarce goods | Capacity is allocated in server order. No prices or bidding |
| [Realtime-Bench](https://arxiv.org/abs/2610.22155) | Delayed actions can change what remains achievable | Separate an equal simulated cost per move from measured round-trip latency |
| [Where Does Exactly-Once Live?](https://arxiv.org/abs/2609.29095) | A failed acknowledgement can mask a completed action | A simulated timeout forces a login before another write. No double booking per course. Recovery here is much simpler |
| [τ-bench](https://arxiv.org/abs/2406.12045) | Task completion and consistency through interaction | Score settled enrollments. Pair mirrored runs within each sampled world |
| [AI Agents That Matter](https://arxiv.org/abs/2407.01502) | Cost, reproducibility, holdouts and optimization against the benchmark | Record model usage where available, freeze the judge and draw fresh worlds after development |

This is a small set of design references. It does not establish priority or exhaustive novelty. To challenge the contribution, look for an existing release combining binding seat transactions in one live queue, all-course timetable feasibility and a paired evaluation under response loss. Comparisons across benchmark scores would have no common denominator.

[Perspective in English](PERSPECTIVE.md) · [Bản tiếng Việt](PERSPECTIVE.vi.md) · [Class-wide replay](BASELINES.md#who-else-gets-a-complete-timetable)
