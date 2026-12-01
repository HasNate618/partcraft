# How open-ended requests are generated

A request says **what to build** and **what it has to fit**. Context is optional flavour; the
requirement is the payload.

```
<part> that <action> <target>, <interface and key dimensions>, <constraints>
```

> A pipe clamp that holds a 30 mm copper pipe 50 mm off the wall, with two 4.5 mm screw holes
> through the back plate.
>
> I need a tray that holds six AA batteries side by side, 15 mm apart, in a 90 × 60 × 20 mm box.
>
> A hinge with two 40 × 25 mm leaves and a 3 mm pin, 0.3 mm clearance, prints in place.

An earlier draft of this document was organised by *situation* ("snapped", "doesn't fit",
"in the way"). That produced narrative prompts — "this broke, can you redo it" — which read well
but state almost nothing checkable, and leave the model to invent every dimension. Situations are
kept at the bottom as a flavour axis, not the structure.

## The four axes

**1. Object** — what the thing is. This is the noun the request opens with, and the axis that
actually varies most in the corpus.

| | | | |
|---|---|---|---|
| bracket | clamp | tray | rack |
| stand | cradle | sleeve | adaptor |
| cap | cover | knob | dial |
| hook | clip | divider | spacer |
| guide | chute | hinge | latch |
| spool | spindle | jig | housing |

**2. Action** — what it must do to its target. Pairs 1:1 with the object most of the time but
not always (`bracket` can hold, locate or join).

hold · clamp · locate · guide · join · cover · space · divide · hinge · latch · retain · align

**3. Interface** — the thing it meets and the numbers that follow. Roughly a third of requests
should name a target explicitly (`30 mm pipe`, `a 90 × 60 mm board`), because that is what makes
the part derivable rather than arbitrary, and it is where the model's failures are legible.

**4. Specificity** — how much of the geometry the request states.

| Level | Example | Share |
|---|---|---|
| **Full** | "180 × 90 × 45 mm outside, 2.5 mm walls, two dividers splitting the long side" | 40% |
| **Partial** | "holds a 30 mm pipe, about 50 mm off the wall" | 40% |
| **Bare** | "a rack for my spanners, the longest is 240 mm" | 20% |

Partial and bare are not laziness — they are what forces the interview to ask, and they are the
only way the corpus contains requests that cannot be built correctly from the prompt alone.

## Constraints that change the answer

These are the ones that make two prompts with the same object into different problems:

- **Printing** — one part only, prints in place, no supports, must fit 250 × 210 × 210 mm,
  strength in one axis, 3 mm minimum feature.
- **Mating** — clearances for sliding, pressing, or snapping; 0.2 / 0.3 / 0.4 mm.
- **Load** — decorative, light duty, "has to survive a 5 kg child", structural.
- **Environment** — indoor, outdoors and UV, wet, hot, food contact, vibration.
- **Fastening** — M3/M4/M5 screw holes, countersunk, nut traps, zip ties, adhesive.
- **Mechanism** — none, snap fit, press fit, sliding rail, living hinge, pin hinge, captive pin,
  screw thread, compliant clip, ratchet.

## Scale, assemblies, revisions, material

Four axes were added after measuring the first 200 samples and finding the corpus wide but
shallow: every part came out the teacher's default size, nothing assembled, nothing iterated.

- **Scale.** A `full` request states actual dimensions, and a part that spans its target follows
  that target — a lid for a 70 mm jar is about 70 mm. Parts that are small fittings on a large
  target (a latch on a 400 mm drawer front) are sized by their own class instead, because the
  number describes the target, not the part. Objects also declare the scales they exist at: a
  knob is pocket-sized, a rack is not.
- **Assemblies.** 70% single part, 20% mated pair, 10% lid and body. The last is restricted to
  objects that contain something — tray, housing, rack — because a two-part hinge is a hinge.
- **Revisions.** 15% of requests are a revision of the previous answer ("same thing but 10 mm
  wider"). It is the cheapest way to teach iteration and it is the tier the design already has.
- **Material.** 60 / 30 / 10 PLA / PETG / TPU. TPU is not a cosmetic difference: it makes
  compliant parts possible and wall rules different.

Each mechanism also states what it must survive — `opens 180 degrees`, `clips on and comes off 20
times without cracking`, `deflects 3 mm without yielding`. A mechanism that is only named is
vague, and vague mechanism prompts are exactly the ones that burn the output budget.

## Mechanisms deserve their own share

Every mechanism in that list is a class of part the current model cannot build reliably: the
hinge and chain-link prompts are exactly the ones that burn the whole token budget and return
nothing. If the corpus has no ratchets and no threads and no compliant clips, no amount of prompt
variety produces them.

Target: **≈35% of requests involve a mechanism**, against roughly 10% of real-world requests.
Deliberate over-representation, recorded as such.

## Sampled requests

Object × action × interface × specificity × constraint, sampled with rejection of near
duplicates. Twelve examples across domains, in the target voice:

> A wall bracket that holds a 30 mm copper pipe 50 mm off the wall. Two 4.5 mm screw holes
> through the back plate, countersunk. Must hold 10 kg.

> A tray that holds six AA cells side by side, 15 mm apart, inside 90 × 60 × 20 mm. 2 mm walls.

> I need a spanner rack for eight spanners, longest 240 mm, that sits in a 300 × 200 mm drawer.

> A lid for a 70 mm jar with a 45 mm thread, one turn to seal, 3 mm walls, no supports.

> A snap-fit collar that clips onto a 25 mm square rail and carries a 12 mm cable. 0.4 mm snap
> lip, needs to come off again without breaking.

> A phone stand 110 × 75 × 40 mm with a 12 mm slot angled back 15 degrees. One piece,
> print-in-place, PLA.

> A spacer that fits between a fence post and a gate hinge, 45 mm gap, screwed from both sides.

> A monitor riser 200 × 120 × 60 mm with 3 mm walls and a cable slot in the back. Has to take a
> 27 inch monitor, about 5 kg.

> A living-hinge box 80 × 60 × 25 mm outside, 2 mm walls, lid opening 180 degrees, must survive
> 500 open-close cycles.

> A clamp for a 32 mm handlebar holding a 20 mm light bar, M5 bolt, has to stay put on gravel.

> An insert for a 300 × 200 mm drawer that divides it into 4 × 3 compartments, 2 mm walls.

> A captive-pin hinge, leaves 40 × 25 mm, 3 mm pin, 0.3 mm clearance, prints in place and works
> straight off the bed.

## Flavour: why the user wants it (optional, ~1 in 4)

Context makes a request read like a person and changes nothing checkable. It is included at a
low rate so the corpus isn't uniformly robotic, and never as the only content.

> The bracket on my blind snapped {{image:r-problem}}. Same thing again, 60 mm arm, 30 mm spacing.

> I sketched it roughly {{image:r-sketch}} — a stand for a tablet at an angle, slot 10 mm,
> 140 mm across.

## Coherence is a constraint on the sample, not a check afterwards

Drawing the axes independently produced "a hook that joins a 27 inch monitor" and "a knob that
retains a 240 mm spanner". Each object therefore declares the actions it performs, object and
action together narrow the targets (a hinge hinges a lid, a knob retains a shaft), each
mechanism declares the objects it belongs to and the constraints that contradict it (a
screw-threaded cap has no snap clearance), and each object declares the constraints it can meet
(a compliant clip is the fastening, so it does not also get countersunk screws).

## Remaining open questions for the owner

1. Bare requests (20%) state almost nothing, so they can be graded on the interview and on
   sanity, not on dimensions. Is that trade wanted, or should every request carry at least one
   checkable number?
2. Revisions are one extra turn. Should they reuse the same target or move to a new one?
3. Nothing in the sample is deliberately impossible or self-contradictory yet. A small share of
   requests that cannot be satisfied would test whether the model notices.
