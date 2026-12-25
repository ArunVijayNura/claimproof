# Decisions and limits

## Decisions

**Block when unsure.** A wrong "yes" can reach thousands of people. A wrong "no" costs a review. So the settings were chosen to let the fewest bad claims through first, and to reduce waiting second.

**Readable rules before a model.** Numbers, markets and dates are checked by plain rules, so the reason is always clear: "The evidence does not say 30". The model only judges meaning.

**Small local models, not a large hosted one.** Unreleased ad copy is sensitive, and checks must be cheap enough to run on every variant. A larger model would probably make fewer good claims wait. That is the first upgrade to test.

**Search method.** On tricky wording the right evidence came first for 87% of claims with word search, 89% with meaning search, 89% with both, and 100% after re-ranking.

## How it was tested

146 labelled lines in [claims.csv](../data/claims.csv):

| Set | Lines | Used for |
|---|--:|---|
| dev | 30 | Building and tuning |
| hard | 30 | Built to break the first version; then used for tuning |
| test | 46 | Reporting. Ordinary wording |
| final | 40 | Reporting. Tricky wording, written before the proof check was first run |

## What this does not prove

- **I wrote both the claims and the evidence**, and labelled them alone. Real ads will be messier, and results will be worse.
- The sets are small. 0 of 47 does not mean 0%.
- English only.
- A slogan rule skips lines like "Make this your year". A clever false claim worded as a slogan could slip past.
- It checks claims against *your* evidence. If the evidence is wrong, the verdict is wrong.
