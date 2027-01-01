# Can AI Survive Course Registration? · CRC Arena 🐇

**Get all 9 courses in 30 simulated seconds.** There are 35 other students, one last seat and a server that just timed out. Did your request go through?

[Try the demo](#try-registration-in-a-minute) · [Connect an LLM](docs/RUN.md#connect-a-language-model) · [Read the Perspective](docs/PERSPECTIVE.md) · [Tiếng Việt](README.vi.md)

> Trân trọng giới thiệu sản phẩm sau một buổi đăng ký học phần mệt mỏi.

Before 8 a.m. I wanted a day off, a late start and an early finish. At 8 a.m. I wanted to take classes. A little later I just wanted the CAPTCHA to load.

After spending the morning trying to prove I wasn't a robot, I decided it was the robot's turn.

**CRC Arena** (Course Registration Challenge) is an experimental multi-agent benchmark for LLM agents and algorithms. Two entrants compete for the same seats alongside 34 simulated students. Each sees a private, potentially stale snapshot. Requests queue, seats reopen, logins fail and underfilled sections can disappear at closing. Every board is played twice with seats reversed.

Python 3.11+ · No dependencies or API key for the demo · [MIT](LICENSE) · Research preview 2.0.0-rc.3

[Benchmark card](docs/PROTOCOL.md) · [Run an evaluation](docs/RUN.md) · [Results](docs/RESULTS.md) · [Baselines](docs/BASELINES.md) · [Related work](docs/RELATED.md) · [Add a task](CONTRIBUTING.md)

**Who wins the most duels? Who gets the student all nine courses?** In 300 simulated rounds at 300 ms per decision, the Hybrid algorithm won **225** times. Repair won **57**. Yet Repair got all nine courses **14 more times** than Hybrid (277 vs 263). [See why](docs/RESULTS.md#the-winner-and-the-more-reliable-registrar-can-differ).

![Core results by decision clock](docs/core.svg)

## Can changing the crowd change the winner?

Two programs aimed for exactly the same timetable. One got all nine courses **188 times**. The other got them **187 times**. A tie, then? Only until you look at the other students. Moving three courses up the queue helped by 23.96 percentage points in one crowd and hurt by 23.44 in the other.

The reversal faded when students chose courses according to their own needs and tastes. We kept that result too. [See the matched experiments, test a policy and check the numbers](research/README.md) · `python3 research/check_results.py`

## Try registration in a minute

[Download the replay HTML](https://github.com/buianhtuhsgs-dev/can-ai-survive-course-registration-crc-arena/raw/refs/heads/main/examples/CRC_Replay.html) and open it locally, or generate it yourself with Python 3.11+.

```bash
git clone https://github.com/buianhtuhsgs-dev/can-ai-survive-course-registration-crc-arena.git crc-arena
cd crc-arena
python3 -m crc_arena demo
```

Open `runs/demo/CRC_Replay.html` locally. Step through the event log in English or Vietnamese. Use a browser with JavaScript enabled.

- [A schedule disappears and returns](examples/CRC_Replay.html) starts with 2,780 complete choices. The demo was selected to show recoveries after closures.
- [Rond vs Planner](examples/Rond_vs_Planner.html) shows one of two mirrored legs with fresh assistant sessions using a supervised text relay. Both legs drew. This single-world exercise demonstrates the interface only.

The viewer shows the server's perspective after the game. Competitors never receive the opponent's holdings or the opportunity counts from the judge.

## If everyone has an AI assistant, who gets into Calculus II?

A benchmark designer has good reason to look for questions that separate two models. I ask whatever comes up in my day. If a five-point gain comes entirely from problems I never face, I might miss the upgrade to my assistant.

I might notice the upgrade to **yours** the moment it takes the last seat.

We changed one student's strategy in a simulated class. That student got all nine courses both times. The class total stayed at **15 of 36** complete timetables. A check of the names revealed two students who gained a complete schedule and two who lost one.

[**Read the full Perspective**](docs/PERSPECTIVE.md) · [Tiếng Việt](docs/PERSPECTIVE.vi.md) · [Interactive roster in Vietnamese](examples/CRC_Arena_Goc_nhin.html) · [Inspect 180 paired comparisons](examples/spillovers.json)

## Build another challenge

RC3 lets authors reuse paired matches, private draws, model sessions, scoring and replay across tasks. Registration is the original application. [Parcel Dispatch](docs/DISPATCH.md) gives two couriers one shared order pool. [Permits](community/permits) demonstrates a standalone Python engine.

```bash
python3 -m crc_arena.tasks list --directory community
python3 -m crc_arena.tasks new my-task --engine registration --out community/my-task
python3 -m crc_arena.tasks check community/my-task/task.json
python3 -m crc_arena.tasks run dispatch greedy nearest --cases 2 --public-seed 7 --out runs/parcel
python3 -m crc_arena.tasks verify runs/parcel
```

Start with a [data-only scenario](docs/REGISTRATION_PACK.md) or implement [four engine functions](docs/TASK_API.md). Review any custom Python file before granting it permission to run. Read the [380 new trial results](docs/TASK_RESULTS.md) separately from the original study.

## Run a competition

```bash
python3 -m crc_arena duel anchor hybrid --cases 2 --public-seed 42 --audit --out runs/practice
python3 -m crc_arena report runs/practice --json
python3 -m crc_arena verify runs/practice --diagnostics runs/practice/paths.csv
python3 -m crc_arena replay runs/practice --board 0 --seat 1 --out runs/practice/replay.html
```

Use a new output folder for each run. Ten [reference policies](docs/RUN.md#choosing-an-entrant) span random choices, course anchoring, exact static optimization, beam search and adaptive repair. The optional `model` entrant supports one or two independent chat-completions endpoints. See the [private draw and connector instructions](docs/RUN.md) before making paid calls.

## What gets measured

| Question | Measurement |
|---|---|
| Who wins a leg? | Compare completion after settlement, weighted course coverage, then quality earned by a complete timetable |
| Who performs reliably? | Report completion rates, paired differences, and worlds completed in both seats on every repeat |
| Which choices vanished? | Count all clash-free full extensions preserving held classes. Flag last seats shared by every surviving plan |
| Does the opponent matter? | Replace one entrant with immediate withdrawal and rerun the same queue rules |
| Can a reviewer check the result? | Commit the manifest before play, reveal worlds afterward, recompute terminal scores and re-simulate decisions offline |

The [calibration panel](docs/BASELINES.md) compares all ten policies to one fixed opponent on 90 public Core worlds. The [reference study](examples/study) uses 225 public synthetic worlds across nine groups, reused for five pair/clock conditions. Its 2,250 scripted legs are development evidence. The [report](docs/RESULTS.md) separates six Core groups, two published distribution shifts and a cancellation diagnostic. It includes stratified paired bootstrap intervals and a counterfactual opponent check. Equal simulated costs and measured delays are distinct tracks.

## Verify this release

```bash
python3 -m unittest discover -v
python3 -m tools.check_release --quick
python3 -m tools.check_release --jobs 4
python3 -m tools.panel examples/panel --verify --jobs 4
```

The two full checks cover 4,050 scripted legs on 315 public worlds, the ablation and extra diagnostic CSV. The `tools` commands and examples are available in the source checkout. The optional package installation includes the core CLI and model prompt. [Historical RC1](archive/rc1) has its own frozen rules and verification command. Keep its results separate.

## Status and limitations

The release is a runnable evaluation protocol with public evidence. It has no externally administered leaderboard. No university traces were used to calibrate the simulator. New seeds do not prevent learning the generator. The text relay depends on a trusted operator. API tests in this release use local mock services. No external provider ranking has been established.

For a defensible new comparison, freeze prompts and systems, draw private worlds, record the commitment independently, use fresh sessions, report every attempt and follow the [submission checklist](docs/SUBMISSION.md). Reports and replay validate different layers. Neither can authenticate an endpoint operator.

The project is independent of university registration systems. All gameplay is simulated. The source is distributed under the [MIT License](LICENSE).
