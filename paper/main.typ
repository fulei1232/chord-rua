#let navy = rgb("#132d40")
#let green = rgb("#006f68")
#let fog = rgb("#ecf6f4")
#let muted = rgb("#4c6575")
#let sans = "DejaVu Sans"
#let repo = "https://github.com/fulei1232/chord-rua"
#let site = "https://fulei1232.github.io/chord-rua/"
#let small(body) = text(font:sans, size:8.3pt, fill:muted,body)
#let flag(body) = text(font:sans, weight:"bold", size:8.5pt, fill:green,tracking:.56pt,body)
#let rule = line(length:100%,stroke:.65pt+rgb("#bcd0d6"))
#set document(title:"ChordRUA: What should a robot test before it presses?", keywords:("robot-use agents","MuJoCo","active testing","bimanual manipulation"))
#set page(paper:"a4",margin:(x:22mm,top:22mm,bottom:20mm),
  header:[#flag[CHORDRUA] #h(1fr) #small[ROBOT-USE AGENTS  /  SIMULATION STUDY] #v(-5pt) #rule],
  footer:[#rule #v(-4pt) #small[Research preprint   /   12 December 2026] #h(1fr) #small[#context counter(page).display("1 / 1",both:true)]])
#set text(font:"Libertinus Serif",size:10.85pt,fill:navy,lang:"en")
#set par(justify:true, leading:.56em,spacing:.83em)
#set heading(numbering:"1.1")
#show heading.where(level:1): it => block(above:13pt,below:11pt)[#text(font:sans,size:15pt,weight:"bold")[#if it.numbering!=none [#text(green,context counter(heading).display("1")) #h(.28em)] #it.body]]
#show heading.where(level:2): it => block(above:10pt,below:6pt)[#text(font:sans,size:10.3pt,weight:"bold",fill:green,it.body)]
#show link: set text(fill:green)
#show cite: set text(fill:green)
#set figure(gap:5pt)
#show figure.caption: it => block[#set par(justify:false,leading:.32em); #small(it)]
#let entry(body) = block(fill:fog,inset:11pt,radius:3pt,width:100%,body)
#let cell(body) = text(size:8.1pt,font:sans,body)
#set table(stroke:none,inset:(x:5pt,y:3.1pt),fill:(x,y)=>if y==0 {navy} else if calc.odd(y){rgb("#f0f5f6")})
#show table.cell.where(y:0): set text(fill:white,weight:"bold")
#show table.cell: set text(size:8.1pt,font:sans)
#v(4mm)
#flag[RESEARCH ARTICLE   /   ROBOTICS]
#v(4mm)
#text(font:sans,weight:"bold",size:31pt,fill:navy)[ChordRUA]
#v(2mm)
#text(font:sans,size:19pt,weight:"bold")[What should a robot test before it presses?]
#v(2mm)
#text(font:sans,size:11pt,fill:muted)[Goal-directed probing with two dexterous hands and hidden wiring]
#v(6mm)
#grid(columns:(1fr,1fr),gutter:4pt,image("../docs/omni.jpg",width:100%),image("../docs/hands.jpg",width:100%))
#v(1mm)
#small[Omni with Revo2 hands during a shallow probe (left) and the final press (right). The three illuminated indicators match the requested lamps A, B and E. MuJoCo replay of trial 10,000.]
#v(5mm)
#flag[ABSTRACT]
#v(1mm)
#set text(size:11.6pt)
#set par(leading:.63em)
A robot operating unfamiliar controls may need to learn only which keys produce the requested effect. We study an eight-key panel with a hidden one-to-one wiring, noisy lamp readings and a penalty for premature activation. A robot-use agent can probe several keys at once before committing to a single chord. We group possible wirings by their required chord and score probes with a truncated pairwise bound on decision error. In 2,400 paired MuJoCo trials with 35% missing readings and 3% flips among visible readings, five four-finger probes achieved 89.7% success, compared with 85.0% for a fixed parity code and 89.5% for an adaptive entropy baseline. Two live GPT-6.3 Astra coding sessions motivated a follow-up under a 14-touch cap. On 2,400 new trials, a schedule that adapted after two probes achieved 85.6% success versus 79.9% for a different schedule that adapted after three. Replaying another trial's probe sequence reduced success by 11.9 percentage points on a separate diagnostic split. At four times nominal mechanical variation, a contact-triggered limit reduced premature activation from 9.4% with retuned fixed amplitudes to 3.9%. The results support adapting the probe sequence to feedback. Several adaptive scoring rules performed similarly. These tests use a calibrated fixture and discrete sensor readings.
#v(4mm)
#entry[
  #flag[RESEARCH MATERIALS] #v(2pt)
  #text(font:sans,size:9.3pt)[#link(site)[Interactive panel and video]   #h(6mm) #link(repo)[Code and trial logs]   #h(6mm) #link(repo+"/blob/main/SURVEY.zh.md")[Literature review]]
]
#pagebreak()
#set text(size:10.85pt)
#set par(leading:.56em)
#include "chapters/01_intro.typ"
#v(4mm)
#flag[WORKED EXAMPLE   /   TRIAL 10,000]
#v(2pt)
#align(center,table(columns:(.65fr,1.6fr,1.6fr,1.3fr,1.3fr),align:(left,center,center,center,right),
  [Round],[Keys pressed],[Lamps A to H],[Best chord],[Probability],
  [1],[1  3  5  7],[`?0??10??`],[0  1  3],[2.44%],
  [2],[2  3  6  7],[`000011?1`],[0  3  4],[14.93%],
  [3],[4  5  6  7],[`1?011010`],[0  4  7],[43.81%],
  [4],[1  3  4  6],[`0011?011`],[0  5  7],[99.68%],
  [5],[1  2  5  6],[`?01??1?0`],[0  5  7],[99.79%]))
#small[Each row shows the agent's best estimate for lighting A, B and E after that probe. A question mark denotes a missing reading. The fourth probe changes the decision from keys 0, 4 and 7 to keys 0, 5 and 7. The policy still spends its full budget. A zero is a visible off reading.]
#v(1mm)
== A failure under the same policy
In trial 10,009 the requested lamps were A, C and G. After five probes the most probable chord still had only 46.8% posterior mass. The policy pressed keys 1, 3 and 5, lighting C, G and H. Key 7 would have replaced H with A. A fixed probe budget forces a decision even when uncertainty remains high.
#pagebreak()
#block[
  #set text(size:10.1pt)
  #set par(leading:.42em,spacing:.63em)
  #include "chapters/02_method.typ"
]
#pagebreak()
#block[
  #set text(size:10.45pt)
  #set par(leading:.47em,spacing:.71em)
  #include "chapters/03_setup.typ"
]
#v(1mm)
#figure(
  table(columns:(1.3fr,.7fr,1fr,1.35fr,1fr,.86fr),align:(left,right,right,right,right,right),inset:(x:4pt,y:2.2pt),
    [Policy],[Touches],[Success],[95% CI],[Wiring],[CPU, ms],
    [Serial],[5],[29.25%],[27.46 to 31.10],[3.83%],[0.76],
    [Fixedsingle],[14],[66.71%],[64.80 to 68.57],[44.00%],[0.75],
    [Fullsingle],[14],[77.42%],[75.70 to 79.04],[63.67%],[1.37],
    [Entsingle],[14],[77.71%],[76.00 to 79.33],[64.58%],[3.20],
    [Sparse],[14],[78.88%],[77.20 to 80.46],[63.08%],[0.75],
    [Focus],[14],[79.63%],[77.97 to 81.19],[58.21%],[1.36],
    [Independent],[20],[55.08%],[53.09 to 57.06],[11.38%],[0.23],
    [Random],[20],[74.25%],[72.46 to 75.96],[57.08%],[0.79],
    [Binary],[20],[75.63%],[73.87 to 77.30],[57.38%],[0.75],
    [ECC],[20],[85.00%],[83.52 to 86.37],[74.54%],[0.75],
    [Map],[20],[88.50%],[87.16 to 89.72],[80.71%],[1.63],
    [Agnostic],[20],[89.50%],[88.21 to 90.66],[81.50%],[1.71],
    [Entropy],[20],[89.50%],[88.21 to 90.66],[81.38%],[3.21],
    [Active],[20],[89.71%],[88.43 to 90.86],[80.71%],[1.65]),
  caption:[Five probes in 2,400 paired main worlds per policy. Success includes contact and hold requirements. Wiring requires all eight assignments correct. CPU is mean policy time per episode, excluding physics.])
#pagebreak()
#include "chapters/04_results.typ"
#figure(image("figures/guard.pdf",width:94%),caption:[Effect of the contact guard with active probes. Nominal uses the original amplitude and retuned uses 90%. Intervals are pointwise Wilson intervals across 1,200 worlds at 3.5× and 900 at 4×. Premature activations account for only part of the failures.])
#pagebreak()
= What the coding sessions changed
== Two live sessions

We ran two separate GPT-6.3 Astra coding sessions on the same batch of 24 natural-language requests. Each session issued five batches of shallow actions and a sixth batch of deep chords. The interface returned eight noisy bits per world, with explicit missing entries. A session could write and run code between batches. We instructed the agents to use only the interface and their own scripts, plus the inference library for one session. This restriction relied on compliance with instructions. Both sessions parsed all 24 target sets correctly.

The session with the focus tool solved 19 requests. The other wrote a planner and solved 22. Each session had a limit of 14 touches per world. With just one session per condition, this comparison motivated another experiment. It cannot estimate the effect of providing a tool.

== Reserving touches for later probes

The independently written Astra program started with masks 7 and 25. They partition the keys into groups of one, two, two and three. It then combined information about the goal chord with response entropy, and evaluated the expected probability of a correct chord for the final probe. Its last two probes could vary in size. The program enumerated ternary lamp responses and averaged 13.88 touches in the follow-up. It merged probe candidates related by exchanges of keys with identical histories. For intermediate decisions it omitted rows and columns in the joint table of chords and noiseless lamp patterns with marginal mass at or below $10^(-7)$. It used the full table for the last probe.

We tested eight schedules for each of two scoring rules on 900 development worlds with ideal press execution. The selected schedule, spread, starts with the same two masks and allocates three, three and two touches to the remaining rounds. It scores all masks of each required size by the pairwise rule. This reserves eight touches for adaptive probes, compared with two for focus.

On 2,400 new MuJoCo worlds, spread succeeded in 85.6% of trials, gaining 5.67 points over focus (95% interval 3.88 to 7.42) and 7.29 over sparse (5.42 to 9.21). Replacing goal pairs with all pairs yielded 85.3%, and marginal entropy yielded 85.9%. The frozen Astra program reached 86.5%, a 0.92-point difference from spread (−0.58 to 2.42). These comparisons leave the ranking among the adaptive scoring rules uncertain.

The Astra program achieved the goal on 726 trials where the most probable wiring was incorrect. These trials account for 35.0% of its 2,076 successes. Wiring accuracy here scores one lexicographically chosen maximum, including when several wirings tie. A wrong estimate need not imply that the true wiring had low posterior probability.

#figure(image("figures/wiring.pdf",width:96%),caption:[Recovering the full wiring and executing the requested chord in the 14-touch follow-up. Each line joins two rates for the same policy. Whiskers give Wilson intervals for success. The Astra program recovered 59.3% of wirings, yet met the goal in 86.5% of trials.])
#pagebreak()
== Does the probe sequence need the current readings?

We evaluated spread on 2,400 further worlds. A replay control took all five masks from a different world of the same goal size in the preceding experiment. The decoder still saw its own readings. Spread succeeded in 84.46% of worlds, compared with 72.54% for replay, a gain of 11.92 points (95% interval 10.00 to 13.79). A second replay pairing with a different goal size gave 73.42%. Sparse achieved 77.63%. The masks selected for one history can make a poor fixed code for another.

Rotating the goal by one lamp during probe selection alone reduced success to 80.42%. The final decoder still used the correct goal. The 4.04-point difference (2.71 to 5.38) isolates the value of directing this particular rule toward the requested lamps. It does not establish an advantage over entropy-based probing.

== Computation

We replayed the first 300 follow-up histories in a single process, randomizing method order within each world and checking the actions. Median CPU time for five probe choices, updates, decoding and a wiring estimate was 1.55~ms for spread and 179.07~ms for the frozen Astra program. This comparison reflects the supplied implementations, including their different enumerations and caching. It excludes simulation and language model inference.

#include "chapters/05_discussion.typ"
== Conclusion
At five rounds and 14 touches, spread outperformed focus. The schedules differ in initial masks, when adaptation begins and the sizes of later probes. The replay experiment isolates the benefit of using the current history. Joint decoding helped under missing readings, and local contact control reduced premature activation. A correct goal chord can suffice even when the most probable wiring is wrong.
#pagebreak()
#flag[REPRODUCIBILITY]
#v(2pt)
#block[
  #set text(size:10.1pt)
  Across ten suites, the data contain 103,200 scored simulations on 13,200 distinct world seeds. A world recurs under multiple policies. The 48 live case trajectories are separate. Main, milder noise, clean readout, probe budget, adjacent outage, moderate shift, severe shift and open fixture suites used 2,400, 900, 300, 900, 900, 1,200, 900 and 900 worlds respectively. The schedule follow-up and replay diagnostic each used 2,400 further worlds.

  The initial eight suites used 19 workers. The follow-up used 17, and the replay diagnostic used 12. Each simulator instance uses the implicitfast integrator and keeps the hands in a calibrated pose from the start. We disabled collisions other than contacts between non-thumb finger meshes and keys. The committed pose is never imposed on the keys. The task includes no approach motion, visual localization or balance test. Per-episode logs contain the probe masks, noisy readings, decision, peak probe depth and hold outcome.

  The simulator passed an offset seed for randomization and replay pairing. The supplied policies never used it to reconstruct wiring. This harness requires trusted code. A competition open to external submissions would need to withhold simulator seeds and isolate access to state.
]
#v(3mm)
#block[
  #set text(size:9.3pt)
  #set par(leading:.44em,spacing:.67em)
  #bibliography("refs.bib",style:"ieee",title:"References")
]
#v(3mm)
#flag[AVAILABILITY AND DISCLOSURE]
#v(1mm)
#small[This simulation preprint was developed with GPT-6.3 Astra coding and writing agents. The #link(repo)[repository] includes the algorithms, an open two-bank MuJoCo fixture, both live action logs, the paper source and all scored trial records. Reproducing the Omni runs requires a separately supplied Omni 31-DoF Revo2 model and meshes. The video uses renderer-only panels and labels. The agent receives discrete readings. No human authorship, institutional affiliation or peer review is asserted.]
