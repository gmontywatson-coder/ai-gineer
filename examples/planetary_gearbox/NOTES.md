# PG23-5 notes: where the numbers came from (2026-12-31)
- Motor: STEPPERONLINE 23HS30-2804S datasheet, https://files.omc-stepperonline.com/23HS30-2804S_Full_Datasheet.pdf (47.14 mm square, 5.2 mm holes, 38.1 +0/-0.05 mm pilot x 1.6 mm,
  6.35 +0/-0.012 mm shaft 21 +/-1 mm long, 5.85 mm over a 15 mm flat). Flange thickness and corner notches are not on it.
- Stock gearbox for the make-or-buy question: STEPPERONLINE EG23-G5-D8 product page, $34.09, read 2026-12-31 from a 2026-12-30 copy.
- R188-2RS: 186 lbf dynamic, 84 static (Bearings Canada). R8: 885 and 500 (National Precision Bearing; the page has typing errors elsewhere). McMaster lists R8-2RS 60355K691 at 1,140 dynamic.
- Retaining ring SH-50: Rotor Clip product page (groove 0.466 to 0.470 x 0.039 to 0.042, ring 0.033 to 0.037 thick). Shim: McMaster 3088A342.
- Contact stress, nitrided through-hardened steel, 83.5 HR15N: 150,000 psi grade 1, 163,000 grade 2 (AGMA table on Engineers Edge).
- Planetary rules (ring = sun + 2 planets; (sun + ring)/planets whole; neighbors clear) and keyseat stress raisers: the plugin's design-and-elements rules.
- Internal mesh: ring tips at 0.9722 stay outside the 0.9637 radius where the planet's involute starts, so nothing needs trimming. Checked by overlap through a full pitch as well.

## Workarounds for the library (none change what is checked)
- gearteeth.py: the library has no internal gear and draws sharp roots.
- feafast.py: stress.fea's default direct solver took over ten minutes per mesh on the housing; conjugate gradients on the same equations, checked against it and beam theory.
