# Situations: how open-ended requests are generated

A user does not arrive with a function ("hold, guide, protect"). They arrive with something
that is wrong. The corpus therefore samples **situations**, not functions, and lets the
function fall out of the situation.

Each situation below names what the user has in front of them, which image slot kind it needs,
and three sample requests in a real user's voice. The samples are deliberately uneven: one
precise, one vague, one mid-sentence correction. They exist to be vetoed or kept, not shipped
as-is.

Slot kinds come from `partcraft/images.py`: `problem` and `existing_part` are situations the
user photographs, `sketch` is their own drawing, `finished_part` is derived after the build.

---

## 1. Snapped

Something broke and they want the same thing again, usually without the flaw that broke it.

- **User has:** the broken pieces, often both halves.
- **Image:** `problem` — the two pieces on a table, snapped face visible.
- **Commonly:** a bracket, clip, foot, knob, lever. Occasionally a mechanism, which is where it
  gets hard.

> The hinge on my bathroom cabinet snapped — here's both halves {{image:s1a-problem}}. Can you
> make me a new one? The door is light, it's only a mirror cabinet.
>
> My bike's rear light mount sheared off {{image:s1b-problem}}. I don't have the broken bit any
> more, just the light and the seatpost it clamps to. Make something that holds the light on the
> post.
>
> this broke {{image:s1c-problem}} can you redo it but thicker, it keeps breaking in the same spot

## 2. Doesn't fit

They bought or own something that almost works, and the gap between "almost" and "works" is the part.

- **User has:** two objects and a mismatch.
- **Image:** `existing_part` — both objects side by side, or the mismatch itself.
- **Commonly:** adapters, collars, shims, replacement feet, offset brackets.

> I got a new kitchen tap but the hole in the sink is a size too big {{image:s2a-existing}}.
> Something that fills the gap and still lets the tap sit flush.
>
> My new office chair wheels are 11 mm stems and the old base takes 10 mm. I need a sleeve.
> Eight of them, because I'll lose some.
>
> The shelf pins I bought are too short for the cabinet wall {{image:s2b-existing}}, they only
> go in about half way and the shelf sags.

## 3. In the way

Something keeps getting in the way and they want it moved, held, or routed.

- **User has:** an annoyance, sometimes no object at all.
- **Image:** `problem` — the cluttered spot.
- **Commonly:** clips, hooks, guides, cable routers, holders. Rarely a mechanism.

> The cable from my monitor keeps sliding off the back of the desk {{image:s3a-problem}}. I want
> something that holds it at the edge, the desk is 20 mm thick.
>
> Can you make a thing that sticks to the tile and holds my shower squeegee? It keeps falling in
> the tray.
>
> my headphones are always on the desk taking up space, some kind of hook for the side of the
> monitor stand would be good

## 4. Can't reach

Two things need to meet and don't — a gap, an offset, a height difference.

- **User has:** two reference points they can measure.
- **Image:** `problem` (the gap) or none.
- **Commonly:** spacers, risers, standoffs, extenders, offset brackets.

> My soundbar sits lower than the TV and the remote sensor is blocked. I need feet that raise it
> 30 mm, it's 900 mm wide and about 12 mm deep at the base.
>
> There's a 45 mm gap between the fence post and the gate hinge {{image:s4a-problem}} and the
> latch won't reach. Make a block that fills it, it has to take a screw from each side.
>
> I want my laptop screen a bit higher. Roughly two inches? It's a 14 inch laptop.

## 5. Won't stay

Something slips, rolls, tips, or slides and needs to be held.

- **User has:** the moving object.
- **Image:** `existing_part` — the object being held.
- **Commonly:** cradles, chocks, clamps, trays, friction feet.

> My water bottle rolls off the bench every time {{image:s5a-existing}}. A little cradle for it,
> bottle is 70 mm across.
>
> The keyboard slides back when I type. Something grippy that goes under the front edge without
> raising it much.
>
> My daughter's scooter keeps falling over in the garage, a stand for it would be great, the
> deck is about 120 mm wide

## 6. Wears out

A part exists but is consumable or too weak, and they want it remade better.

- **User has:** the worn original.
- **Image:** `existing_part` — the worn part, wear visible.
- **Commonly:** replacement with a reinforced design: ribs, thicker sections, a different
  orientation. This is the situation most likely to produce a printability argument.

> This is the third one of these I've gone through {{image:s6a-existing}}, the tab always cracks
> within a month. Same fit but make it survive.
>
> The little clips that hold the dishwasher rack tines keep popping off. I've got one left.
>
> The rubber feet on my amp dissolve after a year {{image:s6b-existing}}. Anything that lasts?

## 7. Needs organising

A set of things needs dividing, stacking, or racking.

- **User has:** the set.
- **Image:** `existing_part` — the set laid out, which fixes count and spacing.
- **Commonly:** dividers, racks, trays, inserts. Usually easy geometry, useful as volume with
  known counts.

> Here's my spanner set {{image:s7a-existing}}, they live loose in a drawer and it drives me mad.
> A rack that keeps them in order, the biggest is 240 mm.
>
> I need something to hold eight of these glass vials upright in a box, they're 22 mm across.
>
> drawer insert for 12 pens, whatever fits a 300 by 200 drawer

## 8. Attach two things

Two different objects need to become one, and neither has a mounting point for the other.

- **User has:** both objects.
- **Image:** `problem` — the two objects, the intended join visible.
- **Commonly:** brackets, cradles with a flange, clamps with a bolt pattern. Frequently needs
  two-part thinking.

> I want to put this bike light on my helmet {{image:s8a-problem}}. The helmet has a vent slot
> about 8 mm wide, the light clips on a 20 mm bar.
>
> Can you make something that holds my phone on the treadmill's tablet shelf? It's 300 mm wide
> and the shelf lip is 15 mm.
>
> my grinder needs to hang off the wall next to the bench, it's heavy, about 3 kg

## 9. Sketch of an idea

The user has a shape in mind and has drawn it. The drawing is evidence of intent, never of
dimensions.

- **User has:** a sketch, usually with some numbers and some blanks.
- **Image:** `sketch` — hand drawing, uneven lines, missing dimensions.
- **Commonly:** anything. This is the situation the interview exists for.

> I drew what I'm after {{image:s9a-sketch}} — a stand that holds my tablet at an angle on the
> counter. Slot 10 mm, 140 across.
>
> Rough idea here {{image:s9b-sketch}}. It needs to sit over the arm of the sofa and hold a mug,
> no idea on sizes.
>
> sketch attached {{image:s9c-sketch}}, can you make this real? the proportions are right, ignore
> the scribbles

## 10. Replicate

They have one that works and need another, or a slightly different size.

- **User has:** a working original.
- **Image:** `existing_part` — the original, alone, well lit.
- **Commonly:** exact copies, scaled copies, mirrored copies. Deceptively hard: an exact copy is
  a measurement task, and the model tends to invent.

> This is the little spacer from my aquarium filter {{image:s10a-existing}}. I need four more,
> same size. I can measure anything you need.
>
> One of these jigsaw pieces is missing {{image:s10b-existing}}, can you make one? It doesn't
> have to look right, just fit the gap.
>
> the bracket on the left side of my blind is different from the right because the wall is
> uneven — mirror the good one {{image:s10c-existing}} and I'll shim it

---

## What this list is for

- **Prompts are written from a situation**, in the user's voice, and the function and mechanism
  are consequences rather than inputs. That is what stops "make a holder" appearing forty times.
- **Each situation constrains its image**, which is why the slot kind lives here rather than in
  the prompt writer.
- **Coverage is countable**: situation × domain × mechanism gives a table you can fill in and
  see the holes. A hole in "attach two things × compliant mechanism" is a gap in the corpus, not
  a gap in the sample.
- **Difficulty is uneven on purpose.** Situations 1, 7 and 10 are mostly easy. 8 and 9 are where
  the model currently fails, and they are deliberately over-represented relative to how often
  people need them.

## Open questions for the owner

1. Are there situations missing that you would actually hit? The list is meant to cover the
   ordinary reasons a person needs a part, not every possible one.
2. Is `sketch` too dominant a share to be realistic? Hand-drawn intent is rare in practice but it
   is the one input that most changes behaviour, so it is worth more than its natural frequency.
3. Should "replicate exactly" (10) be in the corpus at all? It is a measurement problem more than
   a design problem, and the model is bad at it for reasons training may not fix.
