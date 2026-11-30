# Decisions

Version 2 of this project left three decisions open, and I made them on November 30, 2026. For each one this
file gives the question, the options, what each costs and gains, where the evidence is, and my decision. Part 2 lists the choices
already built in, with their reasons, so you can defend them or change them.

Every number here was first measured in the build of November 23, 2026. I ran the whole pipeline again on
my own Windows laptop on November 30, 2026, from fresh downloads of the same two CMS publications, and all
454 numbers and the 47,214-row target list came out the same. So the numbers below are mine, dated
November 30, 2026. Part 1 now holds my three decisions, made that day.

## Part 1. The three decisions

### Decision 1. The drug class, the brand and the target rule

**The question.** The prescribing layer studies one drug class and one brand in it, and builds a target
list from a rule. Which class, which brand, which rule? All three are settings in `settings.json`.

**The build's setting.** The direct oral anticoagulants (apixaban, rivaroxaban, dabigatran, edoxaban),
with Xarelto as the brand: the second of two large brands, at 20.0% of the class's claims, so share and
a target list mean something. The rule: class claims at or above the 75th percentile, and a brand share
of at most 25%.

**What the rule gives, and what moving it does.** At the 75th percentile and 25%: 47,214 prescribers,
17.1% of all, holding 51.5% of the class's claims and giving the brand 15.0% of them. A higher volume
floor gives a shorter list of larger prescribers. A lower share ceiling gives prescribers who barely use
the brand, and more of them have no brand row at all (4,313 here), where the share is only known to be
at most 10 claims' worth.

**What to weigh.** A class needs two or more brands with real volume, or "share" says nothing. A brand
with a few percent of the class leaves most prescribers under the publication floor of 11 claims. And a
target list should be short enough for the people who would work it: 47,214 is a segment, not a call
list.

**To change it.** Edit `settings.json`, then run steps 10 to 14 again. The class is a list of generic
names for the prescribing file and a list of product names for the payments file.

**My decision (November 30, 2026).** I kept the class and the brand: the direct oral anticoagulants, with
Xarelto. The class has two large brands, so share means something, and my run reproduced every number of
the build on it. I changed the rule: class claims at or above the 75th percentile (108 claims) and a brand
share of **at most 20%**, down from 25%. 20% is the brand's own share of the whole class in 2024. At 25%,
prescribers who already give the brand more than its national share were on the list, which is not what
"low brand share" means. The list is now 36,105 prescribers (13.1% of all), holding 39.5% of the class's
claims at a 12.8% brand share. 4,313 of them have no brand row, so their share is at most 8.5%. It is still
a segment, not a call list: the volume floor is the setting to raise if it has to be shorter.

### Decision 2. The name-match cut-off

**The question.** When two sources share no key, people are matched by name. How similar must two names
be to count as the same person?

**The options.** Measured on 8,000 payment recipients against 276,655 prescribers, with the NPI as the
answer key. 5,319 of the 8,000 really are in the prescriber file.

| Rule | Matches made | Right | Wrong | Precision | Recall |
|---|---|---|---|---|---|
| Exact cleaned name and state | 4,884 | 4,841 | 43 | 99.1% | 91.0% |
| Similarity at least 0.98 | 4,989 | 4,930 | 59 | 98.8% | 92.7% |
| Similarity at least 0.96 | 5,033 | 4,954 | 79 | 98.4% | 93.1% |
| Similarity at least 0.94 | 5,099 | 4,993 | 106 | 97.9% | 93.9% |
| Similarity at least 0.92 (the build's setting) | 5,163 | 5,006 | 157 | 97.0% | 94.1% |
| Similarity at least 0.90 | 5,280 | 5,010 | 270 | 94.9% | 94.2% |
| Similarity at least 0.85 | 5,837 | 5,014 | 823 | 85.9% | 94.3% |

**What each choice costs and gains.** From exact matching down to 0.92, each step buys real matches:
165 more people found for 114 more wrong matches. Below 0.92 the trade collapses: going to 0.90 finds 4
more people and makes 113 more mistakes. Recall stops near 94% whatever the cut-off, because the rest
are people whose name or state differs too much between the files.

**What to weigh.** What does a wrong match cost here? If a match puts one person's payments on another
person's record, precision matters most and exact matching, or 0.96, is the answer. If matches go to a
person for review, recall matters more and 0.92 is defensible. Nothing below 0.92 is.

**My decision (November 30, 2026).** 0.96. The question is what a wrong match costs, and in payment
transparency a payment put on the wrong person's record is worse than a missed match, which goes to a person
to look at. 0.96 keeps precision at 98.4% and finds 93.1% of true matches, 2 points more than exact
matching. 0.92 finds one point more and doubles the wrong matches, 79 to 157. Below 0.92 almost every
added match is wrong. The rates come from one sample of 8,000 recipients, so I quote them as that.

### Decision 3. Each monitor's limit and owner

**The question.** Fifteen monitors each need a limit, an owner, and a consequence: stop the tables or
warn. In the build, `monitors.json` held placeholders, and every owner read "to be named".

**What is there now.** [results/monitors.md](results/monitors.md) lists each monitor with its value and
its limit. The limits were set around the first measured values, so the first run passes all fifteen by
construction. Five are set to stop the job: too few payment rows read, a prescribing file that grew or
shrank by more than 15%, a duplicate key, a malformed NPI, and a row under the publication floor.

**What to weigh.** A limit that never fails is not a monitor, and one that fails every quarter gets
ignored. For each: how much does this number move between two good publications, and who would act if
it moved more? The year-over-year monitors are the ones to think about hardest: the class's claims grew
10.8% in a year, inside a 15% limit that has no history behind it.

**My decision (November 30, 2026).**

*The five stop monitors stay as built.* Four are hard rules of the files: no duplicate prescriber and drug,
every NPI ten digits, no row under 11 claims, and at least 14 million payment rows read. If one fails, the
file itself is wrong. The fifth, prescribing rows within 15% of last year, I checked against history: the
class's rows grew 7.3%, 5.1%, 3.9%, 4.2% and 5.6% a year from 2019 to 2024 (my count from CMS's data
service). 15% is twice the largest of those, and a halved file fails it by a wide margin, as my planted
defect showed.

*The two year-over-year warnings are set from history, not from one value.* CMS's Part D spending file
gives five years of claims. The class grew 8% to 10% every year from 2020 to 2024, and Xarelto moved
between -0.5% and +2.0%. So the class warns outside 0% to +20% (a fall, or twice the normal growth), and
the brand warns outside -5% to +5%. The build's ±10% on the brand was five times anything seen.

*The other eight stay where the build set them.* Each passes with room on my run, and I have only one year
of the joins to judge them by. They are the next limits to revisit when a second year is run.

*Owners are roles.* The Pipeline owner holds the volume, key and file-rule monitors, because a failure there
means the load went wrong. The Brand analytics lead holds the brand names and the two year-over-year
warnings, because a move there needs a business explanation before anyone reports it. The Data steward
holds the joins and the name, state and specialty agreement, because a failure there means people are being
matched wrongly. In this independent project I hold all three roles.

*What I would say about it:* one year of joins is thin history. The limits I can defend best are the ones
with five years behind them.

## Part 2. Decisions already built in

| # | The choice | Why | What it costs |
|---|---|---|---|
| 1 | The prescribing layer is a separate set of numbered steps | No number in the notebooks changes | Two ways of working sit in one repository: notebooks and scripts |
| 2 | The full payments file is read as a stream, and only the class's rows are kept | 15.5 million rows never touch the disk, and a physician's payments for these products are complete, unlike the notebooks' 10% sample | Only one drug class is complete. The notebooks' features still come from the sample |
| 3 | Prescribing data is asked for by generic name through CMS's data service | 413,000 rows are downloaded, not 28 million | The class has to be a list of names. The file has no class code |
| 4 | A missing brand row is treated as 0 to 10 claims, not zero | The file leaves out any prescriber and drug with 10 or fewer claims | Every share has an "at most" beside it, and small prescribers' shares are uncertain |
| 5 | The target rule uses the largest share a prescriber could have | Nobody is put on the list because of a hidden row | At low volumes the rule cannot be met by a hidden row at all |
| 6 | The year-over-year change is taken in a fixed order: data, leavers and joiners, mix, rate | The parts then add up exactly, and a data fault is found before a business story is told | The split between mix and rate depends on that order |
| 7 | Payments and prescribing are shown side by side, with no model | One year of two files cannot separate who is paid from what paying does | The table invites a causal reading, so the text beside it says what it cannot show |
| 8 | A payment counts for the brand when any of its five product fields names it | Records name up to five products | A record naming two products is counted whole for each |
| 9 | The target list is published without names | NPI, specialty, state and counts are enough to use it | A reader has to look a name up |
| 10 | Names are compared with Jaro-Winkler, written in plain Python | It is the standard measure for short names, and the code can be read | A library would be faster. 8,000 people take under a minute |
| 11 | Candidates must share a state and the first letter of the last name | It cuts 276,655 candidates to a few hundred for each person | A person who moved state, or whose last name starts differently in the two files, is never found |
| 12 | A tie between two candidates is broken by city, or no match is made | Two people in one state can share a name | Some true matches are left unmade |
| 13 | Monitors are a JSON file of limits, owners and consequences, apart from the code | A limit or an owner can change without touching code | Two files to keep in step. A test checks that every monitor is measured |
| 14 | In the job, the monitors run on bronze, before silver | A bad file is stopped before anything is built on it | Monitors that need the joins run in the pandas step, not in the job |
| 15 | One job file with a task argument, and a table writer that takes a schema or a folder | The same code runs in Databricks and on a laptop, so it can be tested on every push | Delta itself is only exercised in Databricks |
| 16 | The rule tiers and the Isolation Forest stay in the notebooks | The upgrade's job is the pipeline around new data, not a rewrite of version 1 | The job does not reproduce version 1's flags |

## Part 3. My own change, measured (November 30, 2026)

**The change.** Step 13 compares each payment recipient with the prescribers in the same state whose last
name starts with the same letter. I added the city to that block, so a candidate must also share the
recipient's city. Everything else stayed as step 13 has it: the same 8,000 recipients, the same similarity,
the same tie rule and the same scoring against the NPI. Script: `checks/change_city_blocking.py`. Result:
`results/change_city_blocking.md`.

**No prediction was written before it ran.** It is an observation, not a prediction that held.

**What it showed.** A block shrank from 199 candidates on average to 3. Precision rose and recall fell a lot:

| Rule | Without the city: precision, recall, wrong | With the city: precision, recall, wrong |
|---|---|---|
| Exact cleaned name | 99.1%, 91.0%, 43 | 99.9%, 79.3%, 4 |
| Similarity at least 0.96 (my cut-off) | 98.4%, 93.1%, 79 | 99.9%, 80.1%, 6 |
| Similarity at least 0.92 | 97.0%, 94.1%, 157 | 99.7%, 81.0%, 13 |

The reason is in one number: for people truly in both files, the city agrees only 82.8% of the time. A
payment goes to a practice address and a prescription to another, so about one true match in six is never
compared. The city removes most wrong matches, 79 to 6 at my cut-off, and loses 13 points of recall.

**Not adopted.** Matching stays on state and first letter. The city already breaks ties in step 13, which
is where it helps without hiding true matches. If a wrong match were very costly, the city block would be
the tighter rule to offer, with its recall said beside it.
