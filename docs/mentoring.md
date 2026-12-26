**English** | [Português](pt-BR/mentoring.md)

# Mentoring guide: GRARED

Read the README first, answer alone, then compare with the decision records.

## Senior engineer

| Question | A good answer contains |
|---|---|
| Why must the loop close, and what does a closed loop **not** prove? | Two readings of one place give the drift. The line passes through both by construction, so a wrong clock or height still closes at 0.000 |
| Normal gravity was once wrong by 2,000 mGal and nobody noticed. Which test catches it? | A known value at the equator and at the pole, not a comparison of the program with itself |
| The old test "repeated stations agree" could not fail. Why? | It grouped by name, and the only repeated name was the base, which agrees by construction. Places are the right key |
| One of three readings has two digits exchanged. Where do you catch it? | Before the mean, with a limit far above real scatter, and with the line in the message |

## Principal engineer

| Question | A good answer contains |
|---|---|
| How do you prove that a rewrite did not change a scientific result? | Golden values frozen before the first change, on a grid that reaches the edges, with a tolerance that has a reason |
| Golden values keep old errors alive. What else do you need? | An independent method: another ephemeris for the tide, the worked example of the maker for the table, a hidden truth for the chain |
| Row 2400 of meter 965 looks wrong by one digit. Do you correct it? | The evidence, the missing source, the cost of being wrong, and a warning that travels with the result |
| When is a warning better than an error? | When the input can be right. Too many warnings are ignored, so each one needs a limit that can be defended |

## Principal architect

| Question | A good answer contains |
|---|---|
| A newer standard moves all anomalies by 0.1436 mGal. Do you adopt it? | Who joins these maps with others, a constant shift against a local change, one date for all, and old data reduced again |
| Who owns the calibration tables? | A named owner in the laboratory, a source for each number, versions, and a rule for doubts |
| Where should the next month of work go: tide model, positioning or density? | The error budget: 0.0061, 0.0983 and 10.2914 mGal at the summit. Then the question that the map must answer |
| How would another laboratory repeat this work in ten years? | Locked versions, data beside the code, results that a command writes again, and limits in plain sight |
