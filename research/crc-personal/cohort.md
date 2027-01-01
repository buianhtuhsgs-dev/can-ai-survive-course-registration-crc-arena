# Two approaches to course registration

The two populations share the same distribution of students. Each paired student has identical requirements and personal preferences in both conditions. Only the way the student turns those preferences into a registration list changes. All distributions and weights below are illustrative assumptions, with no empirical calibration.

## Student variation

With nine courses, a student requests seven, eight or nine with probabilities 25%, 50% and 25%. The student draws that many distinct courses uniformly and treats all sections of those courses as eligible. This models varying degree requirements and leaves prerequisites outside the model. Each requested course receives an independent urgency score uniform on [0, 1].

Each student draws a preferred period uniformly from [1, 10] on a continuous scale, a time sensitivity from [0.5, 1.5], and a busy-day penalty from [0.4, 1.2], independently and uniformly. One or two days are busy with equal probability for the two counts, sampled uniformly without replacement. Each slot has day index given by integer division by 12 and period index given by the remainder, both starting at zero. A slot costs the time sensitivity times its absolute distance from the preferred period divided by 11, plus the busy-day penalty on a busy day.

Section utility equals course urgency minus mean slot cost plus an independent uniform draw from [−0.1, 0.1] for unobserved section preferences. Averaging lets a long section compete on timing without a separate duration penalty. Higher utility ranks first, with section ID resolving exact ties. Busy days remain eligible. Samples use sorted identifiers for reproducibility.

## A. Follow personal preferences

The student tries sections in descending utility order. This models a student who wants to secure attractive choices immediately and handles timetable conflicts as they arise.

## B. Plan a timetable in advance

The student builds a tentative timetable before registration. At each step the student considers every section still compatible with the plan, excluding already planned courses. For each candidate, the student checks how many other currently feasible courses would lose all their options. For each other course that remains feasible, the student measures the increase in the rank of its favorite available option. Ranks are zero-based positions in the original personal list.

The student first minimizes the number of courses lost, then minimizes the candidate's own rank plus the sum of those rank increases, then prefers the candidate with the better personal rank. The student adds the winner and excludes its course and any overlapping sections from further planning. This repeats until no section can be added. The registration list starts with the plan in selection order, then includes every unplanned section in the original preference order. This approach values flexibility when an attractive section would displace other choices.

## Limits

Both lists are fixed before seat allocation. Neither student can see live demand or reserve seats while planning. A student can miss a requested course because sections fill, courses conflict, or earlier choices prevent a feasible combination. A multi-period section conflicts on any shared slot. The planner looks only one choice ahead and treats rank differences as equal increments. It can miss a complete timetable even when one exists. If a planned section fills, the student tries the remaining plan before any fallback, which can also cost a course. Neither behavior guarantees completion or superior outcomes.
