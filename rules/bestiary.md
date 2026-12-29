# Bestiary

Every creature of the series, one entry each. The models live in `tools\blender\bestiary`. When all stories are finished, this becomes the "Full bestiary of H. P. Lovecraft".

**How to write an entry**
- Keep three things apart: what Lovecraft wrote, what we add, and what is still open. Then nobody mistakes our ideas for his.
- Quote the English original. Translations change details.
- Name relatives: creatures in other stories that could share a skeleton, skin or movement. Look here before modelling a new one.

| Creature | Story | Skeleton | Model |
|---|---|---|---|
| [Cave Beast](#cave-beast) | The Beast in the Cave (1905) | human, distorted | not started |

---

## Cave Beast

**Story:** The Beast in the Cave, written in 1905. **Place:** Mammoth Cave, Kentucky.
**File:** `tools\blender\bestiary\cave_beast.py` (not written yet)
**The name is ours.** Lovecraft says "the beast", "the creature", "the thing".

**What it really is:** a man who has lived in the dark for a very long time. The story tells us only in its last words: it "was, or had at one time been a MAN!!!" Who he was, and how long he was there, is never told.

### What Lovecraft wrote

| Part | His words | For the model |
|---|---|---|
| Size | "an anthropoid ape of large proportions" | big, no number given |
| Colour | "whiter even than the gleaming limestone itself" | the brightest thing in the arena |
| Why so white | "the bleaching action of a long existence within the inky confines of the cave" | bleached, not painted white |
| Hair | "snow-white", "surprisingly thin, being indeed largely absent save on the head" | almost bare body |
| Hair on the head | "of such length and abundance that it fell over the shoulders" | a long mane |
| Limbs | "The inclination of the limbs was very singular" | they join and lean in a strange way |
| Walking | "sometimes all four, and on other occasions but two" | must work both ways |
| Hands and feet | "not prehensile" | they can't grip |
| Claws | "long rat-like claws", from the tips of fingers or toes | thin and long, not a lion's |
| Tail | "No tail seemed to be present" | none |
| Face | "less prognathous than that of the average ape, and infinitely less hairy" | jaws stick out less than an ape's; nearly bare |
| Nose | "quite distinct" | a human nose, the first hint |
| Lips | "thick lips" | thick |
| Eyes | "deep jetty black", "deeply sunken in their orbits", "entirely destitute of iris" | black in deep hollows, no coloured ring |

### How it moves and sounds

| Moment | His words |
|---|---|
| Coming closer | steps "soft, and stealthy, as of the paws of some feline"; four falls, sometimes two; "a singular lack of unison betwixt hind and fore feet" |
| Breathing | laboured and tired |
| First stone | "I heard the thing jump, landing at a distance away, where it seemed to pause" |
| Second stone | "a complete collapse", then "prone and unmoving", still breathing |
| Found by the light | lies almost directly on its face, so we don't see the face at first |
| Voice | "a kind of deep-tone chattering", "not like the normal note of any known species of simian" |
| Dying | "The paws went through a convulsive motion, and the limbs contracted"; it rolls over and shows its face |
| Last | the thick lips open, "several sounds issued from them", and it relaxes in death |

The guide draws his pistol, but never fires. At the end fear turns into "wonder, awe, compassion, and reverence".

### Corrections to our older notes
The notes were made from the Russian translation. The original differs:
- **Lips are thick**, not thin.
- **The jaws aren't called weak.** They only stick out less than an ape's.
- **The nose is "distinct"**, not "regular".
- **The hair is thin in the sense of sparse.** Fine hair is our reading.

### What the narrator believes before he sees it
None of this is true, but the sounds and scene 9 use it: a mountain lion; an animal that lost its way; an ape escaped from a travelling menagerie. He imagines it living on eyeless fish, bats and rats. He also remembers the consumptives who once lived in the cave.

### What we add (ideas, not Lovecraft)
- Starved and bony, with veins showing through thin skin.
- Eyes that catch the lantern light.
- The human must be readable underneath. It should terrify first, and make us sorry afterwards.

### Decided for the game
- The face is shown. Human faces never are.
- The arena rock is darker than the Beast, so it stands out white.
- It comes from the north mouth of the arena, drawn by the shouts, and falls near the hero.
- Its last sound plays alone: no voice, no music, no ambience.

### Model plan
- **Skeleton:** the shared human one from `people\skeleton.py` with other `Sizes`: long forearms, bent spine, limbs set at odd angles. Same bone names, because it is a man. Claws and extra bones come through `extra`.
- **Animations needed:** steps on four and on two, jump, collapse, laboured breathing, convulsion and rolling over, last breath with the lips.
- **Still open:** size, how much of the man we see in the face, the hair (cards or solid locks), what the last sound is.

### Relatives
- **The Lurking Fear (1922):** "a filthy whitish gorilla thing with sharp yellow fangs and matted fur", also people who degenerated, and it looks at the narrator as it dies. The closest relative: same skeleton and skin, with fangs and fur added.