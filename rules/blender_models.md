# Rules: Blender models

Read this before writing or changing any model script. It answers three questions: does it already exist, where does new code go, and how to change shared code without breaking older stories.

## 1. Look first, then write

1. Look in the tables in section 3.
2. Not there? Search `tools\blender` for the word (`lathe`, `sleeve`, `wheel`).
3. Found something close? Extend it, as section 4 says. Don't copy it.
4. Nothing? Write it, and add a line to the table in the same change.

## 2. Where code goes

| What | Where |
|---|---|
| A way to make a shape (turn, wrap, melt) | `tools\blender\shapes` |
| Something every person has (bones, joints, hands, posing) | `tools\blender\people` |
| A whole object that another story could use | `tools\blender\props` |
| A creature, any story | `tools\blender\bestiary`, described in `rules\bestiary.md` |
| One character's or one story's own sizes, colours, clothes, poses | `<story>\blender` |

- Shared code never imports from a story.
- Shapes are split by how they are made, not by material. Material is only a slot name; the real one is in Unreal.
- Start in the story. Move code to `tools` when a second model needs it, not "just in case".
- A shared prop doesn't save a file itself. Each story has a short script that builds it and saves the `.blend`, because `manage.py` looks for scenes only inside the story. Example: `tbitc\blender\props\hero_lantern.py`.
- One file, one job. If you need "and" to describe a file, split it.

## 3. What exists

### shapes: how things are made
| File | Use it for | Main functions |
|---|---|---|
| `mesh.py` | start and finish any mesh | `new_bmesh`, `grid`, `skin`, `finish` |
| `solid.py` | metal, glass, wood, buttons | `lathe`, `rod`, `ring`, `recess`, `dent` |
| `plate.py` | flat things with an outline: gun frames, keys, hinges | `plate`, `soften` |
| `cloth.py` | clothes, bags, blankets | `Wrap`, `cloth`, `patch`, `creases`, `crumple` |
| `flesh.py` | skin, limbs, sleeves, trouser legs | `limb`, `ball`, `melt`, `add_rows`, `split`, `close_top` |
| `curves.py` | numbers: smooth tables, soft paths | `blend`, `steps`, `bump`, `smooth_path` |
| `scene.py` | the .blend around a model | `reset_scene`, `make_slots`, `collection`, `fist`, `save` |

### people: what everybody shares
| File | Use it for | Main names |
|---|---|---|
| `skeleton.py` | the bones, from one person's sizes | `Sizes`, `build` |
| `weights.py` | which bone moves what, one rule per garment | `RULES`, `attach` |
| `figure.py` | putting the parts together | `Figure` |
| `hand.py` | a hand with nails | `hand`, `hand_joints`, `grip` |
| `poser.py` | posing, saving poses as actions | `Poser`, `store_all`, `CLOSED` |
| `head.py` | head with nose and ears, neck, short hair from one person's numbers | `head_and_neck`, `short_hair` |
| `ear.py` | an ear with rim, bowl and lobe | `ear` |
| `tailor.py` | pieces of clothes | `open_front`, `lapels`, `collar`, `buttons`, `taut_strap` |
| `garments.py` | whole garments | `trousers`, `sleeve` |
| `work_boots.py` | laced boots, with or without nails and iron heels | `work_boots` |
| `grips.py` | where fingers go round a thing | `LANTERN_HANDLE`, `WOODEN_HANDLE`, `REVOLVER` |

### props: whole objects
| File | What | Used by |
|---|---|---|
| `oil_lantern.py` | railway oil lantern, about 1900 | tbitc: `hero_lantern.py` |
| `bullseye_lantern.py` | railway signal lamp with a lens, light goes one way | tbitc: `guide_lantern.py` |
| `holster.py` | open belt holster for that revolver, part of the person's mesh | tbitc: `guide.py` |
| `revolver.py` | six-shot revolver, about 1902 | tbitc: `guide_revolver.py` |
| `tin_can.py` | round tin can with a lid, for a strap | tbitc: `guide_can.py` |

### textures: drawn by our own code (`tools\textures`)
| File | Use it for |
|---|---|
| `cloth_patterns.py` | tweed, twill, linen, leather, hair; a new pattern is one line in `PATTERNS` |
| `make_cloth_textures.py` | draws them all into a story's `textures` folder |

### bestiary: creatures
None modelled yet. What we know about each one is in `rules\bestiary.md`.

### Still inside a story, useful elsewhere
| File | What |
|---|---|
| `tbitc\blender\location\rock_shapes.py` | cave walls, tunnels, stones |
| `tbitc\blender\characters\hero_clothes.py` | tweed jacket, waistcoat, shirt, felt hat |
| `tbitc\blender\characters\guide_clothes.py` | work jacket with patch pockets, shirt, belt, flat cap |

## 4. Changing shared code

A shared file is used by several models, so a change can alter all of them at the next build. Their saved `.blend` files don't change until then.

- **Add, don't alter.** New behaviour comes as a new argument whose default keeps the old result: `rod(..., sides=10)`.
- **Don't change numbers in a shared prop for one story.** Add an argument, or make a new file next to it (`oil_lantern_small.py`).
- **Find who uses it** before changing it: search all stories for the function's name.
- **Rebuild those models** afterwards and compare the printed triangle counts with the old ones. Open one of them and look.
- **If an old model must change, say so** in the commit message.
- **Don't rebuild a released story.** Mark each release with a git tag (`git tag tbitc-1.0`). Then the exact old code can always be brought back.

## 5. A new person

1. In the story: `<name>.py` with their `Sizes`, colours and assembly. `hero.py` is the example.
2. Their own head, clothes and poses go into separate files beside it.
3. Keep the bone names. Then animations can be shared between people in Unreal.
4. Do they wear something the hero wears? Move that garment to `tools\blender\people` first, then use it for both.

## 6. A creature

1. Write its entry in `rules\bestiary.md` first: Lovecraft's words, our additions, open questions.
2. Look at its relatives there. Can it share a skeleton, skin or movement?
3. The model goes into `tools\blender\bestiary\<name>.py`. As with props, a short script in the story builds it and saves the `.blend`.
4. **Was it a person once?** Use `people\skeleton.py` with other `Sizes`, and the same bone names.
5. **Was it never human?** It gets its own bone list. How to build bones, blend joints and pose is common work: when the first such creature is made, that part of `skeleton.py` and `weights.py` moves to a file both can use.