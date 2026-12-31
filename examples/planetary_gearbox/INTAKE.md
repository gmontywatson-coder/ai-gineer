# PG23-5 intake (2026-12-31)
Source: one message from the requester. They could not answer questions ("use your judgment and take it all the way to finished parts"), so this
is a "just go" build: every unsettled choice is in the SPEC's OPEN list, and the challenge list goes to them with the result.

## Purpose
Turn a small turntable with a stepper that is not strong enough alone, for a long time without wear.

## The job, restated
A 5.000:1 gearbox that bolts to a NEMA 23 stepper's face and turns a small table through a 1/2 in shaft. It should last. The housing is machined
aluminum with ribs; about four are made. No mass, size, table weight, speed or life was given.

## Wants
- It lasts (their reason for the walls and the steel).
- It can be made in a run of four with no tooling.

## Proposals that were questioned
- 1/4 in walls. Want under it: it lasts. Conflict: walls are not what wears; they add 0.25 lb and 0.3 in of width. Not followed: 0.100 wall and ribs.
- Everything inside in steel. Want under it: it lasts. Right for teeth, pins and shaft; plain steel is not enough for the sun, so sun and planets are nitrided. The pilot ring is aluminum.

## Functions, loads, service, interfaces
See spec.py (FUNCTIONS, LOADS, SERVICE, INTERFACES). Loads marked (est) are mine.

## Defaults used (no answer given)
STEPPERONLINE 23HS30-2804S as the motor; 25 lbf of table and 25 lbf of side push; 600 rpm and 2,000 h; #10-32 throughout; keyed shaft with an end thread.
