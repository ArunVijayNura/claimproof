# PRD: ClaimProof

## Problem

Writing ad copy has become almost free. Checking it has not. Teams either review everything by hand and lose speed, or skip the review and find out from a rejected ad or an angry customer.

## Users

| User | What they need |
|---|---|
| **Performance marketer** testing many variants | An answer in seconds, and what to change |
| **Brand or legal reviewer** | To see only the doubtful lines, with the evidence beside them |
| **Ads platform or app store policy team** | Advertisers who fix claims *before* they submit |

*These needs are my starting assumptions. Before building for real, I would sit with 5 reviewers and time how they check copy today.*

## Goals and non-goals

**Goal:** no false factual claim goes live, and most good ads need no human.

**Not in v1:** images and video, tone of voice, legal advice, or rewriting the ad.

## Requirements

| # | Requirement | Priority |
|---|---|---|
| 1 | Check each claim separately and name the one that fails | Must |
| 2 | Show the evidence next to every backed claim | Must |
| 3 | Catch wrong numbers, wrong market and expired offers | Must |
| 4 | When unsure, send it to a person. Never guess "yes" | Must |
| 5 | Leave slogans alone ("Start today") | Must |
| 6 | Check a batch of variants together | Should |
| 7 | Let reviewers add missing evidence as they decide | Next |

## Metrics

- **North star:** share of ads that go live the same day with every claim proven.
- **Guardrail 1:** bad claims let through. Test result: 0 of 47. Even so, with a sample this small the true rate could be about 6%.
- **Guardrail 2:** good claims made to wait. Test result: 28%. Target: under 15%.
- **Health:** evidence entries past their end date.

## Launch plan

1. **Shadow, 2 weeks.** Run beside human review and compare. Collect at least 300 real labelled claims.
2. **Assist.** Reviewers see its verdicts but still decide everything.
3. **Auto-pass backed claims**, with a random 5% still checked by a person.
4. **Bring the waiting share down** by adding the evidence wordings reviewers keep approving.

**Stop and rethink if** any false health or price claim is auto-passed.
