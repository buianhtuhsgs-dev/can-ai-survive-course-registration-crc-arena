# If everyone has AI, who gets into Calculus II?

*CRC Arena · An author’s perspective · [Tiếng Việt](PERSPECTIVE.vi.md) · [Back to the project](../README.md)*

> I am pleased to present the fruits of one exhausting morning of course registration.

Before 8 a.m., I wanted a weekday off, very few early starts and an early trip home.

At 8 a.m., I wanted an education.

A little later, I wanted to see the CAPTCHA.

While I waited, I pictured myself standing outside a storehouse in the dead of winter. Inside, people were eating. Every time the chewing stopped, my hopes rose. Ah. They were just looking around to see what else they might like.

I stroked the minutes gently, coaxing a thousand theories out of them.

*Maybe they’re mostly talking.*

*Maybe they’re only eating things I don’t like.*

*Maybe just a few more minutes.*

Eventually, I got in.

I registered for all my courses. I stopped chewing.

I looked around to see if I could get a nicer timetable.

Those of you still outside may be wondering what I’ve done to make amends. I wrote a simulator so the whole thing could happen several thousand more times.

## 1. Where did those five extra points go?

Suppose a model gets 80 questions right on a 100-question test. The new version gets those same 80 right, plus the five hardest questions on the test. That’s a real advance, and I want a benchmark that measures it accurately.

Now I take out my phone. I ask the model to read an email, find the sections that fit my timetable and draft a text asking a friend about swapping lab sessions. If I spend the entire semester asking for things both versions already do equally well, where am I supposed to notice those five extra points?

**A benchmark designer has good reason to seek out questions that tell two models apart. I just ask whatever I need to ask.**

I suspect this is one reason ordinary users sometimes struggle to notice real progress on the hardest tasks AI can handle. A good test for ranking the strongest models may deliberately make room for situations that rarely come up in my day. The more models master my usual requests, the more reason the test designer has to look further afield.

Consider two ways to study real conversations. [Chatterji et al. (2025)](https://www.nber.org/papers/w34255) classified ChatGPT messages and found three leading categories of use — practical guidance, seeking information and writing. [Lin et al. (2024)](https://arxiv.org/abs/2406.04770) built WildBench by selecting 1,024 challenging tasks from over a million conversations. Both started with real users. One group wanted to know what people usually do. The other wanted requests that could distinguish one model from another.

The topic of a message tells us little about how hard it is. An email might contain a single line spelling out the exception that determines whether I qualify for a course exemption. If the upgrade finally catches that line, I might ask the question once in my life and still feel I got my money’s worth.

So when a score goes up, I want to know **which tasks now turn out differently, how often I encounter them and what it cost me the last time the AI got one wrong**. Even with the answer unchanged, I’d value saving three rounds of clarification or getting a reply before registration closes. [Kapoor et al. (2024)](https://arxiv.org/abs/2407.01502) raise a related concern from an application developer’s point of view. A leaderboard that rewards accuracy alone can hide the cost of achieving it.

Here’s one way to test my hunch. With consent, randomly sample tasks a group of people actually gave their assistants over a month. Give both versions each task. Hide their identities and randomize the order in which people judge the outputs. Record which results people could use immediately, how long corrections took and which errors made them give up. Keep a separate set of hard questions to measure frontier capability. If the newer model also helps people finish substantially more of their own tasks, needs fewer corrections and regularly stands out in blind evaluations, my hunch loses ground, at least for those users.

## 2. Both got the answer right. One got into the class.

If I send an AI a timetable and ask it to find a combination of sections without conflicts, I have a wonderfully clean test. I can save the timetable, give it to several models and write a program to check every answer. That’s the appeal of many single-agent tests. It’s easy to standardize the conditions and check each solution again. When a model fails, I have a chance of tracing the problem to a misread time slot, a forgotten constraint or a calculation error.

How hard a task is and how many people get to act are separate questions. A single-agent test can capture everyday life beautifully. A contest among hundreds of AI agents can feel remote from anything a user cares about. One small change makes this particular scheduling problem worth trying both ways.

Now let the AI press the registration button for me.

While my assistant checks the last constraint, yours takes the last seat. Both can find the same correct solution in the same screenshot. Only one gets its student into the class.

In the five-point example, the difference between two models might never reach my daily life. Here, **upgrading your assistant alone could change my day**, even if I’m still running yesterday’s version.

As [Leibo et al. (2021) put it in *Melting Pot*](https://proceedings.mlr.press/v139/leibo21a.html), “one agent’s behavior constitutes (part of) another agent’s environment.” In my case, the moment I sat there debating whether to drop my Thursday section, I became part of the problem the person outside had to solve.

*Multi-agent* also covers the moments when we need each other. I’m happy to swap lab sessions with you. We both stand to gain. But if the portal makes me release my seat before you can claim it, a third student can grab it in between. How the portal handles those two clicks determines whether we can carry out a deal that suits us both.

### When should we look in on the agents?

I like the way [MultiAgentBench (Zhu et al., 2025)](https://aclanthology.org/2025.acl-long.421/) scores intermediate milestones as language model agents cooperate or compete. For the class swap, did the assistants find a deal that benefited both students? Could they agree on it? Once they agreed, could the system carry it out? Knowing only that the swap fell through tells me very little about whether to improve planning, communication or the swap button itself. CRC currently models separate releases and claims. Testing the first two steps would require a channel for the agents to communicate.

[Market-Bench (Zheng et al., 2026)](https://aclanthology.org/2026.acl-long.1853/) follows agents through another kind of competition. Acting as retailers, they bid for limited inventory on a budget, then set prices and sell their goods. In simulations with 20 language model agents, only a small group consistently grew their capital, even when many retailers had similar semantic matching scores. I’d like to bring that habit of following the consequences back to registration. The test can keep running after an assistant tells its owner the job is done. Who’s still waiting?

## 3. How many people can one seat help?

I think the way agents interact will play a large part in deciding who gets which opportunities as AI grows more capable and people give it greater authority to act. I arrive at that prediction by way of a fairly mundane limit.

One day every student’s assistant might be better at scheduling than I am. The morning lab will still have only so many microscopes. And two equally skilled schedulers may both want the morning session for entirely different reasons.

Still, counting microscopes won’t tell us how many students can attend. Suppose there’s one place left in the morning and one in the afternoon. An can attend either session but prefers mornings. Bình works afternoons.

| Decision | Morning | Afternoon | Students who can attend |
|---|---|---|---:|
| An picks first and takes the preferred session | An | Empty | 1 |
| An agrees to move to the afternoon | Bình | An | 2 |

Nobody bought another microscope. A better match between students and places let both attend. Change one assumption and give An an afternoon commitment too. Now the cleverest algorithm in the world can only help decide who gets the morning seat. To fit both students in, something else has to change. The lab might offer another session at a time they can attend.

The distinction matters for AI. For their paper *Generative AI at Work*, [Brynjolfsson, Li and Raymond (2025)](https://doi.org/10.1093/qje/qjae044) studied 5,172 customer support agents at one company. The rollout of an AI assistant was associated with a 15% average increase in issues resolved per hour. Less experienced workers gained more. When skill and handling time limit output, helping people work better can increase the amount of service available to everyone.

When one group gets help competing for scarce opportunities, there’s good reason to check on everyone else. In a randomized experiment across 235 local labor markets in France, [Crépon et al. (2013)](https://doi.org/10.1093/qje/qjt001) found that, after eight months, some of the advantage in securing stable employment among people offered assistance appeared to come at the expense of other eligible job seekers. The intervention was job placement assistance. What I’m borrowing from the researchers is their choice of whom to observe.

**Interview only the people who got into the storehouse and you’ll write a wonderfully upbeat report on breakfast.**

## 4. Change one student’s algorithm, then take attendance

CRC Arena lets me do something I badly wanted to do that morning. Rewind to 8 a.m., keep the opening conditions and try a different strategy.

In the simulation, 36 students try to register for nine courses. Two seats go to competing agents. The other 34 students follow scripted rules. Each entrant sees its private information and the latest seat counts it received. Requests queue up. The server may have accepted a registration before the connection dropped. Sections with too few students can disappear at closing. I take attendance after those cancellations.

I revisited the public set of scenarios used to compare algorithms against a common opponent, Planner. I tried two strategies in the role of entrant A.

- **Anchor** comes close to what I did that morning. Its fixed priority list starts with Invertebrate Zoology, Calculus II and Organic Chemistry, in that order. It takes the first course on the list with an available, compatible section and picks the section that best fits the timetable so far.
- **Hybrid** considers complete nine-course timetables, tracks how quickly seats are disappearing and weighs timetable quality when deciding which section to secure first.

I kept the other 35 students’ rules and the sources of randomness fixed. As the available seats changed, so could their actual clicks. That was precisely what I wanted to observe.

### Still 15 students. But which 15?

On board 3, in the scarce group, A occupied seat 0. A got all nine courses in both runs. The number of students with complete timetables also stayed exactly the same, **15 out of 36**. Had I saved just those two figures, I’d have closed the file here.

| Student | A uses Anchor | A uses Hybrid |
|---|---|---|
| 09 | Missing Calculus II | All nine courses |
| 32 | Missing Supplementary Skills | All nine courses |
| 10 | All nine courses | Missing Analytical Chemistry |
| 14 | All nine courses | Missing Political Economy |

Thirteen students appeared on both lists of people with complete timetables. Four changed status. Even the courses in those four rows differ. It would be tempting to say student 09 took student 10’s seat. The table can’t tell us that. We’d have to trace the transactions to follow any particular seat.

Then there’s someone both lists miss. Student 01 was four courses short when A used Anchor and only two short when A used Hybrid. The completion column gave them a zero both times.

### How unusual was this case?

I picked it after seeing the results because I could tell the story in four rows. Here are all 90 boards, each played in both seat assignments, giving 180 paired comparisons. Each decision cost both competing agents 300 simulated milliseconds.

| Complete timetables | A uses Anchor | A uses Hybrid | Change |
|---|---:|---:|---:|
| A, out of 180 attempts | 121 | 163 | +42 |
| Other 35 students, out of 6,300 attempts | 2,629 | 2,618 | −11 |
| Whole class, out of 6,480 attempts | 2,750 | 2,781 | +31 |

That **−11** hides most of the action. Among the other students’ 6,300 attempts, 134 went from incomplete to complete and 145 went the other way. In 126 of 180 paired comparisons, at least one other student changed status. In **38 pairs**, the number of students with complete timetables stayed the same while the names changed.

A’s completion rate rose by 23.3 percentage points, from 67.2% to 90.6%. Across the class, the average change was an extra 0.17 students with complete timetables per run, with a 95% bootstrap interval from −0.03 to +0.36. The data remain consistent with a small decrease as well as an increase. I can tell you exactly who changed status in these simulations and still be unsure which way the class average would move on fresh boards.

This is an exploratory analysis of scripted algorithms on public scenarios. Both seat assignments share a board. The 6,480 student attempts represent repeated observations. The experiment also leaves open what would happen if all 36 students switched to Hybrid. I still owe you an answer to the question in the title.

## 5. Winning, getting the job done and being fair

If I went by the wins column alone, I could easily pick the wrong assistant for myself.

In a separate experiment, Hybrid faced Repair directly over 300 runs. Hybrid won 225, drew 18 and lost 57. Before choosing which one to entrust with my registration, I’d like one more line on the ballot.

**Hybrid got all nine courses 263 times. Repair did it 277 times.**

The scoring rule always gives a complete timetable priority in an individual contest. But both agents got all nine courses in 243 contests. Hybrid won 205 of those on timetable quality. There were plenty of opportunities for a nicer timetable to translate into a win. I might happily spend a semester turning up for the first class of the morning if it reduced my risk of missing a required course.

We now have three people with three perfectly reasonable questions. The tournament organizer wants to know who wins. I want to know whether I’ll get all my courses. The registrar wants to know how many students get in and who keeps losing out. A leaderboard can answer the first question beautifully and leave the other two untouched.

Even with the names of everyone left outside, we still have to argue about fairness. Suppose there’s one seat left. A student on schedule needs it to keep up with the cohort. A student who fell behind may need it to graduate this very semester. Giving each an equal chance, prioritizing imminent graduation and protecting students’ progress through the recommended sequence are three different judgments about what deserves protection. The current judge has no idea who’s about to graduate.

## 6. Do we really need a clicking contest?

One of my favorite objections to this whole project is that if we can put this much effort into writing AI to compete for seats, why don’t we put that effort into redesigning registration?

At Wharton, Course Match lets students express preferences and uses artificial budgets to allocate course bundles within capacity limits. [Budish et al. (2017), Table 7](https://ericbudish.org/files/Course-Match-A-Large-Scale-Implementation_Article.pdf#page=20) report that the share of survey respondents rating fairness 6 or 7 out of 7 rose from 28% under the old auction to 65% with Course Match. This before-and-after survey measured perceived fairness against an auction. It leaves open what another university would achieve by replacing first-come, first-served registration.

I like the example because it invites a basic question. Why did we give the speed of a request the power to decide who gets an education in the first place?

In their perspective *Agentic inequality*, [Sharp et al. (2026)](https://doi.org/10.1038/s42256-026-01318-5) distinguish three possible sources of inequality when people delegate to AI. Who has access to an agent? How capable is it? How many agents can they put to work? I immediately thought of a smaller question. If the university accepted one preference list per student any time until the end of the day, how much would it be worth having ten assistants standing by at 8 a.m.?

That arrangement might still favor people who are good at expressing preferences, understand the rules or have time to try out many combinations. As one advantage disappears, another may become apparent. That’s why I want to compare the rules as well as the players.

## 7. The next tests I’d like to see

For anyone interested in extending CRC Arena, here are three experiments I’d start with. Each calls for fresh scenarios, scoring rules fixed in advance and a willingness to publish results that go against our predictions.

1. **Introduce AI a few students at a time.** On copies of the same board, randomly assign 0, 9, 18, 27 or 36 students to the new strategy. Keep a common control policy for everyone else. Measure gains for adopters, changes for those still using the old policy and total completions separately. At full adoption, compare the whole class with the original class. I’d be delighted if the individual advantage faded while more students got all their courses.
2. **Change the rules while holding needs fixed.** Compare the current queue with a lottery for priority and a preference-based allocation. Keep capacities, individual availability and personal preferences fixed across mechanisms. Count complete timetables, empty seats and losses among students with the fewest options. We’ll need individual profiles for this. Both competing seats currently share the same preference weights on a given board.
3. **Follow the same students for several semesters.** Let missing a prerequisite today block enrollment in a later course. Count semesters spent waiting and check whether the same people keep waiting the longest. Two mechanisms might each leave 10% of students outside every term. I want to know whether it’s always the same 10%.

What would change my mind? If an agent’s results working alone predicted both its own performance and the consequences for others across a range of shortages and allocation rules, I’d gladly use the cheaper test. For now, I want to keep a copy of the world in which everyone else gets to press the button too.

That morning, standing outside, I wondered what was taking the people inside so long to eat.

When my turn came, I understood almost immediately.

Perhaps one of the people who feels the next AI upgrade most keenly will be someone who’s never used it.

**They just lost their seat to me.**

---

### Reproduction notes

Section 4 reuses the [public calibration panel](BASELINES.md), with 15 boards in each of six Core groups, seed 271828. The illustration uses `board=3`, `seatA=0`, group `scarce`, with zero-based indexing. The [analysis code](../tools/spillovers.py) checks both entrants’ scores against the original records and recomputes outcomes for the whole class. The [data file](../examples/spillovers.json) includes the paired comparisons. The intervals use 4,000 bootstrap resamples of boards within each group, keeping both seat assignments together. They capture variation across simulated boards and leave out uncertainty about the choice of behavioral model.

Section 5 draws on the [separate Hybrid vs Repair study](RESULTS.md) on 150 other Core boards. The repository includes [scoring rules](PROTOCOL.md) and a [guide to adding challenges](../CONTRIBUTING.md). To verify Section 4, run the following command from the repository root with Python 3.12.

```bash
python3 -m tools.spillovers --jobs 4 --check examples/spillovers.json
```
