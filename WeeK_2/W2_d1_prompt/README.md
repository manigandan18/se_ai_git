# Week 2 Day 1: Reusable 7-Day Meal Plan Prompt

`meal_plan_prompt.md` is the finished prompt. To reuse it, edit only the FOR block, then paste the whole file into any AI chat.

## The two runs
| | Run 1 | Run 2 |
|---|---|---|
| Activity level | low | high |
| Allergies | none | nuts (peanuts and all tree nuts); coconut is fine |
| Everything else | same | same |

FOR block for Run 2:

```
# FOR (edit only this block)
- Age: 35
- Goal: gradual, healthy weight loss
- Activity level: high           (low / moderate / high)
- Allergies: nuts (peanuts and all tree nuts); coconut is fine
- Dislikes: bitter gourd
- Health conditions: none        (e.g. diabetes, kidney disease, pregnancy)
- Weekday cooking time: 30 minutes per meal
- Eating at the table: family of 4, everyone shares the same dishes
- City and month: Chennai, December
```

## What changed after the first run, and why
1. The first run used "1 bowl", "a handful" and "1 serving", and left out portions for side dishes. I fixed the units and asked for one portion per item.
2. It guessed at "sundal", "fruit" and "dal", and offered mango without knowing the month. I made it name every ingredient and added city, month, cooking time and family to the FOR block.
3. It had no rule for hidden nuts or for how activity changes the portions. I added an allergy rule that covers garnish and oil, and a portion table by activity level.

This is a prompt-writing exercise. The output is a draft to think about, not dietary advice.
