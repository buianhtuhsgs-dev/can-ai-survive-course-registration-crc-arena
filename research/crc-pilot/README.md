# CRC Arena · research supplement and problem kit 0.1

This folder is a standalone supplement to a specific version of CRC Arena. It contains the new problem, observation, code, the revealed five-policy dry run and the underlying reanalyses. The engine comes from the linked public repository. No real enrollment platform, student records, network calls during evaluation, model accounts or third-party Python dependencies are needed.

Start with **TASK.md** (rules), **opening.json** (participant input), **BLIND.md** (how to enter). The original RC3 distribution freezes a registration judge labeled RC2. Use the checkout below for this supplement. The two tasks and their scores are distinct.

## Làm thử

Giải nén để có thư mục `crc-pilot`. Đặt thư mục git `crc-arena` bên cạnh. Dùng CPython 3.12.16 để khớp phiên bản chấm đã lưu. Các lệnh dưới chạy từ thư mục cha rồi chuyển vào `crc-arena`. Sau khi có mã nguồn, toàn bộ phép thử chạy ngoại tuyến. Điểm ở bài mới là xác suất hoàn thành chín môn trên hai kiểu đám đông. Điểm thắng đối đầu thuộc bài gốc.

```sh
git clone https://github.com/buianhtuhsgs-dev/can-ai-survive-course-registration-crc-arena.git crc-arena
cd crc-arena
git checkout --detach 7d2085f038ea2cf717f0a03fae4dd302be0acd4d
git rev-parse 'HEAD^{tree}'
python3 ../crc-pilot/blind.py early --seed 23
python3 ../crc-pilot/blind.py guest:make --seed 23
```

Expected tree `693f0aae5aadd436132c8dec42a49de3d9083ad1`. The tests used a local checkout with exactly this tree. Filenames are case sensitive. Run in a clean checkout. Leave Python assertions enabled. Only load reviewed Python code. This directory does not contain a secure service for third-party submissions.

## Recheck the revealed trial

These five deterministic entrants are First, Early, Late, Repair and Guest. Guest was written by a separate AI coding session given the public rules and entrant guide, then fixed before this draw. It generated a program once. No LLM chose actions during the trial. No human control, provider attribution or independent execution environment is claimed. The local manifest digest was recorded before running, without external timestamping. The trial is now revealed and must be treated as public development data.

```sh
P=../crc-pilot
python3 "$P/exam.py" verify "$P/trial" --jobs 4 --expect 7baf9ade79118dae183e21f834a0dddc0236cc4b52ac95a57b7b87bd34ecc092
python3 "$P/scorecheck.py"
python3 "$P/witness.py"
python3 "$P/probe.py"
python3 "$P/ablation.py"
```

The first command reruns all 1,920 legs. It verifies code and Python fingerprints, each initial observation, per-leg ordered observation/action digests, outcomes and report. Histories are digests of canonical JSON messages, not full transcripts. The upstream CLI's audit traces offer event-level inspection under its own rules. The scorecheck formula independently computes scores with rational arithmetic from the original terminal holdings, sharing only the world generator. It does not verify how the holdings were acquired. The remaining diagnostics print JSON matching the adjacent files. Probe and ablation are post hoc.

```sh
python3 -m unittest discover -v
python3 -m tools.check_release --jobs 4
python3 -m tools.panel examples/panel --verify --jobs 4
python3 "$P/reproduce.py" . --jobs 4
```

Reproduce reruns all ten original files of the supporting experiments in a temporary directory and compares parsed CSV and JSON content. It does not overwrite inputs. It checks that the tracked tree is clean. The commands validate different objects. Test suites include unrelated extension tests. None provides a guarantee about an untrusted entrant.

## Evaluation design and prior exposure

| Study | Sampling unit | What varies | Data |
| --- | --- | --- | --- |
| Public capacities | 150 + 90 Core worlds | Opening capacity classifier, equal priors | capacity.json |
| Public participation | 150 of the same worlds | Rival and 34 background participants active or removed | participation.json, participation_rows.json |
| Public controls | Other 90 worlds | Ten entrants across solo, queue, shared and upstream reference | pilot.csv, analysis.json |
| Matched supply | 96 additional worlds | Three supply levels, two priorities plus Repair, three inventory conditions | followup.csv, analysis.json |
| Stress test | Same 96 at 0.88 | Replace all background selection orders | sensitivity.csv, sensitivity.json |
| Mixed populations | 96 additional worlds | 0, 8, 17 or 26 background actors with strict priorities | mixtures.csv, mixtures.json, witness.json |
| Local exam | 96 additional worlds | Five deterministic entrants, 17 priority actors, identical opening across four legs | trial/legs.json, trial/scores.json |
| Follow-up | Same local exam | Passive classification and removal of two demand terms from Guest | probe.json, ablation.json |

A board number is local to its study. The seed and profile together identify a base world. The two main public panels and both later 96-world exploratory draws were checked for disjoint case seeds. Exam seeds are outside the previous range. One world retains its two seat orientations and all paired conditions in the uncertainty calculation. Percentile intervals are descriptive, not multiplicity adjusted. There was no external preregistration. The 17-of-34 comparison arose after the exploratory stress test. The matched task holds supply low across profiles and disables minima in all controlled arms. Both deviations are deliberate. This limits claims about cancellations and the original distribution.

### Field guide

- Each CSV row is a focal leg. `complete` is the all-nine indicator and `full` counts failed attempts on full sections. `coverage` is the weight fraction, `earned` is completion times quality. `seat` is the focal position. In the JSON trial `opening` and `history` are verification digests. `population` is a judge-only field.
- `alone` disables the other initial events. `queue` gives the focal player a separate capacity copy while other players share a queue with it. `shared` makes seats common again. Traffic can respond in each case. These total contrasts include downstream changes. `reference` restores the native minima and is checked against the published rows.
- `early` and `late` share one opening optimum and fallback. They attempt the first currently feasible target on their respective lists. Neither drops. E and L label the crowd, not the entrant. For the same number of treated actors, their priority lists differ while identities, timing class and release rules stay fixed. A comparison with the native crowd also changes the action selection rule. The 17 treated actors do not know the focal optimum.
- `estimates` uses 4,000 paired draws with replacement inside six strata and reports 100 times the value. Confidence limits use ordered values at zero-based indices 100 and 3899. The main score is the balanced mean, with exact ties sharing rank. No pairwise significance tests are used. The guest-versus-repair contrast is exploratory.
- `probe.py` never enrolls. It guesses a population by comparing occupied seats per course across the two priority blocks. Ties receive 0.5. `ablation.py` removes the block trend and course growth multipliers from the reviewed Guest source after matching its manifest fingerprint. This retains all other heuristics, including current availability. It tests two terms in one policy.

## Repeat with newly drawn worlds

The supplied `trial/sealed.json` is a **revealed** local record. Never reuse it for a final competition. To try a new round of the same five reviewed programs choose an unused directory. Record the printed digest separately before running. For an independent time record, publish only the digest and protocol before launching. Replace PLEDGE with that recorded value.

```sh
python3 "$P/exam.py" seal ../fresh --per-group 16
python3 "$P/exam.py" run ../fresh --expect PLEDGE
python3 "$P/exam.py" verify ../fresh --expect PLEDGE
```

Keep the entire directory private until all entries are final. A started marker prevents accidental reruns. Preserve failed runs. No leaderboard should accept self-reported JSON scores. For another single local participant use BLIND.md. Supporting an open event requires separate hosted execution, cost and submission limits, a dispute policy and new test worlds.

## Source and authorship

Code in this supplement is available under MIT. The upstream project retains its own MIT notice. The problem comes from the project creator's experience and research question. AI assistance was used for implementation, auditing, trial design, text and analysis. This supplement documents local simulations. It contains no external submission or official ranking.
