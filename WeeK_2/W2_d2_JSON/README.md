# Week 2 · Day 2: JSON Prompting for Tamil Visuals

**Scene in one sentence:** before sunrise at Mattuthavani flower market in Madurai, on the eve of Meenakshi Thirukalyanam, a flower seller in a Madurai Sungudi cotton sari ties unopened jasmine buds into a string.

`tamil_prompt.json` is the reusable template. Every output below comes from it.

| Output | Prompt | Field changed |
|---|---|---|
| Image 1 | `prompts/image_1_base.json` | none (base template) |
| Image 2 | `prompts/image_2_golden_hour.json` | `location.setting.time_of_day` → "golden hour" |
| Image 3 | `prompts/image_3_close_up.json` | `composition.camera.shot` → close-up of her hands |
| Video | `prompts/video_motion.json` | added the `motion` block |

## Framework: SCALE

| Letter | Block in the JSON | Fields inside |
|---|---|---|
| **S** Subject | `subject` | who she is, what she wears |
| **C** Composition | `composition` | `camera` (shot, lens, angle), `aspect_ratio` |
| **A** Action | `action` | what she is doing; the video adds a `motion` block |
| **L** Location | `location` | `setting` (place, era, `time_of_day`) |
| **E** Aesthetic | `aesthetic` | `lighting`, `palette`, `style` |

The `avoid` list sits outside SCALE because the assignment asks for it. All field names from the assignment are kept, only grouped under the SCALE letters.

## Why these details

- **Place:** Mattuthavani is a real working market, so the setting is concrete stalls, jute sacks and a weighing scale.
- **Textile:** Madurai Sungudi is the city's own tie-dyed cotton, known for its tiny dots.
- **Flower:** Madurai malli is traded as closed buds, so open flowers are on the avoid list.
- **Avoid list:** blocks the postcard version (gopuram, silk, jewellery, posing).
- **Lighting:** names the light source, not the hour. That way `time_of_day` can change without contradicting it.

## Rebuild the prompts

```bash
python3 build_prompts.py
```

Edit only `tamil_prompt.json`, then run this. It needs no packages, and it stops if a variant changes any field it should not.
