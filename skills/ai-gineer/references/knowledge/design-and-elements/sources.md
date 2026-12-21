# Sources: design-and-elements

Researched Dec 17 2026 (read only; nothing bought, signed up for or sent). Rules in rules.md, selection.md and checks.md
cite these tags. Prefixes: ID industrial design and CMF, BR bearings, FA fasteners, PT power transmission
(gears, belts, chain, shafts, springs, seals), FC FRC COTS and design for assembly. A (gen) tag in the other files means
general engineering practice that no fetched source confirmed: treat it as a starting value to confirm.

## Industrial design, CMF, markings (ID)
- [ID1] https://www.core77.com/posts/12752/a-periodic-table-of-form-the-secret-language-of-surface-and-meaning-in-product-design-by-gray-holland-12752 : Core77, edge continuity (G0/G1/G2) and what it communicates
- [ID2] https://www.designreview.byu.edu/collections/lenses-to-interpret-the-visual-form-of-products-and-why-it-matters : BYU design review, major vs minor form, form language
- [ID3] https://www.whipsaw.com/latest/visual-design-language-hardware-products : Whipsaw, visual design language for hardware families
- [ID4] https://www.whipsaw.com/latest/the-strategy-of-color-material-finish : Whipsaw, CMF strategy (color count, texture, color coding)
- [ID5] https://ixdf.org/literature/article/dieter-rams-10-timeless-commandments-for-good-design : Dieter Rams' ten principles
- [ID6] https://www.onshape.com/en/resource-center/tech-tips/how-and-when-to-use-fillets-in-onshape : Onshape tech tip, circular vs conic vs curvature fillets
- [ID7] https://cad.onshape.com/help/Content/fillet.htm : Onshape Fillet help (cross sections, variable, partial, width)
- [ID8] https://help.autodesk.com/cloudhelp/2019/ENU/Alias-Tutorials/files/GUID-E1BDFBD0-33CC-44C4-866D-5F367105A050.htm : Autodesk Alias, G1/G2/G3 blends
- [ID9] https://www.autodesk.com/products/fusion-360/blog/get-smart-with-fusion-360-fillet-best-practices/ : Fusion fillet order best practices
- [ID10] https://support.shapr3d.com/hc/en-us/articles/13079184714780 : Shapr3D, primary vs secondary fillets
- [ID11] https://www.protolabs.com/resources/blog/fillets-and-chamfers/ : Protolabs, exterior fillets vs chamfers, 0.010 in edge break
- [ID12] https://blog.fictiv.com/articles/fillets-when-to-use-em-when-to-lose-em : Fictiv, fillet cost and when to skip
- [ID13] https://hackaday.com/2023/08/07/enhance-your-enclosures-with-a-shadow-line : Hackaday, shadow line joints
- [ID14] https://makersmakingchange.github.io/OpenAT_Design_Guide/Design_Elements_For_3D_Printed_Parts/Shadow-Lines.html : shadow line dimensions for printed enclosures
- [ID15] https://moldmakingtechnology.com/articles/deliberate-mismatches-for-easier-mold-manufacture-improves-part-appearance : deliberate step vs hook at parting lines (also engineersedge reveal thread: https://ns2.engineersedge.com/engineering-forum/showthread.php/5058-Injection-Molding-Part-Design-Reveal-Part-Mismatch)
- [ID16] https://toylab.mit.edu/toobers/cad/sweat-the-details : MIT Toy Lab, rounds and parting-line chamfers
- [ID17] https://attackshark.com/blogs/knowledges/metal-keyboard-case-seam-consistency-guide : vendor blog, seam step perception, Type III growth per surface (lower confidence)
- [ID18] https://www.protolabs.com/resources/guides-and-trend-reports/enhancing-cosmetic-appearance-on-molded-parts/ : Protolabs, molded cosmetics (parting lines, gates, texture)
- [ID19] https://www.protolabs.com/resources/design-tips/mold-texture-standards-and-finishes/ : Protolabs, SPI/Mold-Tech, 1 deg draft per 0.0005-0.0006 in texture depth
- [ID20] https://www.xometry.com/resources/injection-molding/choosing-the-right-finish-for-your-injection-molded/ : Xometry, VDI 3400 Ra table, MT-11010/11020/11030 draft
- [ID21] https://www.xometry.com/resources/machining/aluminum-anodizing : Xometry, anodize type thicknesses and color notes
- [ID22] https://www.fictiv.com/?p=2196 : Fictiv, anodize growth (~50%), edge breaks, batch color
- [ID23] https://www.finishing.com/433/01.shtml : finishing.com, 6061 vs 7075 blue anodize mismatch
- [ID24] https://www.xometry.com/resources/machining/bead-blasting-guide/ : Xometry, bead blast media, masking, callouts
- [ID25] https://www.hubs.com/knowledge-base/what-is-powder-coating/ : Hubs, powder coat thickness and design tips
- [ID26] https://bicycleretailer.com/product-tech/2022/01/11/cerakote-has-its-moment-bike-industry : Cerakote vs paint vs powder thickness
- [ID27] https://formlabs.com/support/Ceramic-coating-with-Cerakote/ : Formlabs, Cerakote on resin/Nylon 12
- [ID28] https://www.xometry.com/resources/materials/physical-vapor-deposition/ : Xometry, PVD thickness and colors
- [ID29] https://www.xometry.com/ultimate-guide/direct-part-marking/ : Xometry, laser mark vs engrave, 0.030 in engraving depth
- [ID30] https://www.protocase.com/products/graphics-markings/engrave-fill/ : Protocase, engrave-and-fill minimums
- [ID31] https://amadaweldtech.com/blog/4-tips-for-laser-marking-anodized-aluminum/ : Amada, white laser marks on anodize
- [ID32] https://www.protolabs.com/services/cnc-machining/cnc-milling/design-guidelines/ : Protolabs CNC text stroke/depth
- [ID33] https://www.protolabs.com/resources/design-tips/adding-text-into-part-design/ : Protolabs, text on molded parts
- [ID34] https://www.xometry.com/resources/3d-printing/ultimate-guide-to-3d-printed-text/ : Xometry, SLS/FDM/PolyJet text minimums
- [ID35] https://en.wikipedia.org/wiki/Isogrid : isogrid vs orthogrid
- [ID36] https://www.afiparts.com/?p=44995 : machined weight reduction (R >= D/3, uniform walls, isogrid ribs)
- [ID37] https://www.wevolver.com/article/design-guidelines-for-manufacturing-and-assembly-reducing-the-quantity-and-type-of-fasteners : fastener standardization and reduction
- [ID38] https://www.ifixit.com/News/64609/the-six-things-that-make-or-break-repairability : iFixit, reusable standard fasteners, modularity
- [ID39] https://bostondynamics.com/webinars/form-function-enterprise-humanoid-design : Boston Dynamics, robot form, cladding, service access
- [ID40] https://blog.thebluealliance.com/2015/07/22/frc-electrical-form-versus-function/ : FRC wiring neatness vs serviceability
- [ID41] https://formlabs.com/blog/sls-post-processing-media-blasting/ : Formlabs, SLS post-processing options
- [ID42] https://www.fictiv.com/?p=1085 : Fictiv, how to specify CMF on drawings
- [ID43] https://magnesium.stihl.com/surface-treatment.aspx : Stihl, magnesium die-cast powder coat process

## Bearings (BR)
- [BR1] JTEKT/Koyo, Fit selection: https://www.jtekt.co.jp/products/bearing/en/support/bearing-knowledge/9-3000.html
- [BR2] NHBB, Shaft and housing fits: https://www.nhbb.com/knowledge-center/engineering-reference/ball-roller-bearings/shaft-housing-fits
- [BR3] Autodesk Inventor, Radial bearing shaft tolerances by condition: https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-Help/files/GUID-C6E1640B-55C9-42CC-ADEE-7785D72D3704.htm
- [BR4] Autodesk Inventor, Radial bearing housing bore tolerances: https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-Help/files/GUID-AF93AE01-96A2-4B0F-9C7A-FF9EE708356B.htm
- [BR5] Simply Bearings, ISO 286 limits and fits: https://simplybearings.co.uk/shop/Info-Pages-ISO-Limits/c4746_4779/index.html
- [BR6] Engineers Edge, ABEC tolerances: https://engineersedge.com/bearing/ball_bearings_tolerances.htm
- [BR7] SMB Bearings, Shaft and housing fit: https://smbbearings.com/technical/bearing-shaft-housing-fit.html
- [BR8] NSK, Technical insight P_TI-0001 (fits): https://nsk.com/content/dam/nsk/eu/en_gb/documents/P_TI-0001_EN.pdf
- [BR9] Kaydon Reali-Slim catalog (hosted copy): https://www.militarysystems-tech.com/sites/militarysystems/files/supplier_docs//Reali-Slim%20Ball%20and%20Roller%20Bearings.pdf
- [BR10] RBC four-point X-type thin-section: https://www.rbcbearings.com/pdfs/aero/Rolling/089_143/TSBB_4PtCntct_Xtype.pdf
- [BR11] Kaydon, Precision tolerances and recommended fits: https://pdf.directindustry.com/pdf/kaydon/precision-tolerances-recommended-fits/14280-529343.html
- [BR12] NSK 6008 series page: https://www.nsk.com/engineering/6008-dgbb-sr.html
- [BR13] NTN 608 product page: https://eshop.ntn-snr.com/en/product/608-NTN/608
- [BR14] Coolen Bearings, Static load selection: https://coolenbearings.com/tech/rolling-bearings/bearing-size/bearing-size-selection-based-static-load
- [BR15] NSK, Preload: https://www.nsk.com/am-en/tools-resources/knowledge-center/bearing-abcs/preload/
- [BR16] Machine Design, Sealed bearing speed limits: https://www.machinedesign.com/motors-drives/article/21828920/lowdown-on-sealed-bearing-speed-limits
- [BR17] igus, iglidur tolerances: https://www.igus.eu/plain-bearing/wiki/tolerances
- [BR18] Henkel Loctite retaining compounds catalog: https://dm.henkel-dam.com/is/content/henkel/LOCTITE-Catalog-Retaining-Compounds
- [BR19] McMaster-Carr, Loctite retaining compounds: https://www.mcmaster.com/loctite-retaining-compounds
- [BR20] Rotor Clip, Retaining ring load capacity: https://www.rotorclip.com/formulas-retaining-ring-load-capacity/

## Fasteners, inserts, pins, galvanic (FA)
- [FA1] UW-Madison Physics shop, drill chart: https://www.physics.wisc.edu/ishop/drill%20chart.pdf
- [FA2] TR Fastenings, Tapping sizes and clearance holes: https://trfastenings.com/knowledge-base/fundamentals/tapping-sizes-and-clearance-holes
- [FA3] Fastenal, Torque-tension for ASTM A574 SHCS: https://crafter.fastenal.com/static-assets/pdfs/Torque-Tension_Relationship_for_ASTM_A574_Socket_Head_Cap_Screws.pdf
- [FA4] Unbrako engineering guide (hosted copy): https://wp.optics.arizona.edu/optomech/wp-content/uploads/sites/53/2016/08/UnBrako-fasteners.pdf
- [FA5] Nord-Lock, Thread engagement in a tapped hole: https://www.nord-lock.com/insights/bolting-tips/2015/the-experts-thread-engagement-in-a-tapped-hole/ ; Bossard length of engaged thread: https://www.bossard.com/ie-en/knowledge-hub/resources/technical-information/length-of-engaged-thread/
- [FA6] Protolabs, Threaded holes guidelines: https://www.protolabs.com/en-gb/services/cnc-machining/threaded-holes-guidelines/
- [FA7] Henkel Loctite threadlocker selector (Ellsworth): https://www.ellsworth.com/globalassets/literature-library/manufacturer/henkel-loctite/henkel-loctite-selector-guide-threadlocker-properties-chart.pdf
- [FA8] Fastenal, Loctite threadlocking guide: https://www.fastenal.com/content/documents/2014/08/Loctite-Threadlocking.pdf
- [FA9] Machine Design, Fastener selection against loosening: https://www.machinedesign.com/fastening-joining/article/21831938/proper-fastener-selection-and-application-are-key-to-bolted-joints-that-wont-loosen-or-lose-clamping-force
- [FA10] Albany County Fasteners, Heat-set insert specs: https://www.albanycountyfasteners.com/media/64/3d/5a/1764619189/heat-set-insert-specs.pdf
- [FA11] Xometry, Standard inserts: https://community.xometry.com/kb/articles/725-inserts
- [FA12] MISUMI USA, Helicoil tap and drill chart: https://blog.misumiusa.com/helicoil-tap-and-drill-size-chart/
- [FA13] Böllhoff HELICOIL Plus catalog: https://media.boellhoff.com/files/pdf1/0100-helicoil-plus-en.pdf
- [FA14] PEM, S/SS/CLS/CLSS/SP nuts: https://catalog.pemnet.com/ja/compare/nuts-types-s-ss-cls-clss-cla-sp/self-clinching-nuts-types-s-ss-cls-clss-sp-unified
- [FA15] PEM, CLA nuts: https://catalog.pemnet.com/el/compare/nuts-types-s-ss-cls-clss-cla-sp/self-clinching-nuts-type-cla-unified
- [FA16] PEM catalog: https://www.pemnet.com/wp-content/uploads/sites/2/2022/07/PEM-Catalog.pdf
- [FA17] Engineers Edge, Dowel pin hole tolerances: https://engineersedge.com/dowel_pin.htm
- [FA18] SPIROL, Hole preparation for press-fit pins: https://uk.spirol.com/assets/files/pins-wp-hole-preparation-for-press-fit-pins-uk.pdf
- [FA19] SPIROL, Pinning a shaft and hub: https://uk.spirol.com/assets/files/cldp-wp-how-to-properly-pin-a-shaft-and-hub-assembly-us.pdf
- [FA20] Bossard, Surface pressure under heads (VDI 2230): https://media.bossard.com/-/media/bossard-group/website/documents/technical-resources/en/f-040-en.pdf
- [FA21] Dynacast, Special design measures (galvanic, Mg fastening): https://www.dynacast.com/en-sg/die-casting/multiple-design-solutions/die-cast-design/assembly-methods/special-design-measures

## Gears, belts, chain, shafts, springs, seals (PT)
- [PT1] KHK, Addendum modification and undercut: https://www.khkgears.us/media/1284/addendum-modification-and-undercut.pdf
- [PT2] KHK Gear Technical Reference (gear guide part 1): https://khkgears.us/media/izojpong/gear_guide1.pdf
- [PT3] Budynas/Shigley ch. 14, spur and helical gears (AGMA method summary): https://highered.mheducation.com/sites/dl/free/9814595284/1054140/Budynas_Chapter_14.pdf
- [PT4] Engineers Edge, AGMA spur/helical backlash: https://ns2.engineersedge.com/gears/determining_gear_backlash.htm
- [PT5] Engineers Edge, plastic spur gearing calculator (allowable stress, service factors): https://ns2.engineersedge.com/calculators/plastic_spur_gearing__15324.htm
- [PT6] SDP/SI, Design of plastic gears: https://sdp-si.com/Plastic/design-of-plastic-gears.php
- [PT7] Woodgears, planetary gear ratio calculations: https://woodgears.ca/gear/planetary.html
- [PT8] SDP/SI, timing belt design and installation suggestions: https://sdp-si.com/resources/beltdesignsuggestions.php
- [PT9] SDP/SI, timing belt drive operations: https://www.sdp-si.com/resources/beltdesignoperations.php
- [PT10] Gates Light Power & Precision drive design manual: https://www.maxiparts.com.au/Documents/Supplier/Gates/light-power-and-precision-manual.pdf
- [PT11] Misumi, chain drive selection: https://id.misumi-ec.com/pdf/tech/mech/p2815.pdf
- [PT12] Zoro, roller chain size chart: https://www.zoro.com/resourcehub/roller-chain-size-chart/
- [PT13] U.S. Tsubaki roller chain catalog (25 chain page): https://catalog.ustsubaki.com/view/304010177/12-13/
- [PT14] Engineers Edge, shaft diameter vs key size (ANSI B17.1): https://ns1.engineersedge.com/gears/shaft_diameter_vs_key_sizes_14411.htm
- [PT15] Machine Design, Setscrews: https://www.machinedesign.com/fasteners/setscrews
- [PT16] Miki Pulley, using hex socket set screws: https://www.mikipulley.co.jp/EN/Services/Tech_data/tech14.html
- [PT17] Shigley ch. 7, shafts (Kt estimates, slope/deflection table, critical speed): https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf
- [PT18] Rotor Clip, retaining ring load capacity formulas: https://www.rotorclip.com/formulas-retaining-ring-load-capacity/
- [PT19] Smalley, retaining ring groove design: https://www.smalley.com/node/8656
- [PT20] Smalley, single-turn wave springs for bearing preload: https://www.smalley.com/node/8609
- [PT21] Lee Spring, spring design general considerations: https://www.leespring.com/sites/default/files/pdf/Lee%20Spring%20-%20WhitePaper%20-%20Spring%20Design%20General%20Consideration_US.pdf
- [PT22] Cambridge EDC, helical compression spring design: https://www-mdp.eng.cam.ac.uk/web/library/enginfo/textbooks_dvd_only/DAN/springs/design/design.html
- [PT23] SKF, bearing preload: https://vehicleaftermarket.skf.com/binaries/pub12/Images/0901d1968065f1f4-Bearing-preload_tcm_12-299896.pdf
- [PT24] Marco Rubber, O-ring gland general design considerations: https://www.marcorubber.com/assets/site/userAssets/file/O-Ring_Gland_General_Design_Considerations02.pdf
- [PT25] Parker O-Ring Handbook ORD 5700 (copy): https://wp.optics.arizona.edu/optomech/wp-content/uploads/sites/53/2016/08/Parker-O-ring-handbook.pdf
- [PT26] Machine Design, Rough riders (shaft finish for lip seals): https://www.machinedesign.com/archive/rough-riders
- [PT27] Hammond Mfg, IEC 60529 IP ratings: https://www.hammfg.com/electrical/technical/iec
- [PT28] SPIROL, coiled spring pin 3/32 standard duty item: https://shop.spirol.com/item/coiled-spring-pins/inch-sizes-standard-duty/10955

## FRC COTS and design for assembly and service (FC)
- [FC1] REV ION system standards: https://docs.revrobotics.com/ion-build-system/system-standards
- [FC2] WCP SplineXS shaft (Kraken X60): https://docs.wcproducts.com/welcome/electronics/kraken-x60/kraken-x60-motor/overview-and-features/splinexs-shaft
- [FC2b] WCP Spline and MotionX system: https://docs.wcproducts.com/welcome/frc-build-system/spline-and-motionx-system
- [FC3] WCP Kraken X60 physical specs: https://docs.wcproducts.com/welcome/electronics/kraken-x60/kraken-x60-motor/overview-and-features/physical-specifications
- [FC4] WCP Kraken X44 physical specs: https://docs.wcproducts.com/welcome/electronics/kraken-x44/kraken-x44-motor/overview-and-features/physical-specifications
- [FC5] WCP gears: https://docs.wcproducts.com/frc-build-system/belts-chain-and-gears/gears
- [FC6] REV MAX Pattern plates: https://docs.revrobotics.com/ion-build/structure/max-pattern-plates
- [FC7] REV MAXTube 1x1: https://www.revrobotics.com/MAXTube-1x1/
- [FC8] REV MAXTube 2x1 MAX Pattern drawing: https://www.revrobotics.com/content/docs/MAXTube-2x1_MAX_Pattern-DR.pdf
- [FC8b] REV MAXTube 2x1 0.125 wall drawing: https://revrobotics.com/content/docs/MAXTube-2x1-0.125in_Wall-Max_Pattern-DR.pdf
- [FC9] WCP belts and pulleys: https://docs.wcproducts.com/welcome/frc-build-system/belts-chain-and-gears/belts-and-pulleys
- [FC10] REV shafts, spacers, collars: https://docs.revrobotics.com/ion-build/motion/shafts-spacers-collars
- [FC11] FIRST Compendium bearings / power transfer: https://frcdoneright.github.io/FIRSTCompendium/motion/bearings , https://frcdoneright.github.io/FIRSTCompendium/motion/power_transfer
- [FC12] SDS MK4i Assembly Guide Rev2: https://cdn.shopify.com/s/files/1/0065/4308/1590/files/MK4i_Assembly_Guide_Rev2.pdf
- [FC13] SDS MK5i (AndyMark listing): https://andymark.com/products/sds-mk5i-swerve-module.oembed
- [FC14] WCP hardware: https://docs.wcproducts.com/welcome/frc-build-system/hardware-and-tools/hardware
- [FC15] TTB 4 x 3.5 x 0.25 X-contact bearing: https://thethriftybot.com/products/4-od-x-3-5-id-x-25-x-contact-bearing
- [FC16] REV NEO v1.1 docs: https://docs.revrobotics.com/brushless/neo/v1.1
- [FC17] REV NEO drawing: https://www.revrobotics.com/content/docs/REV-21-1650-DR.pdf
- [FC18] AndyMark 1/2 hex hub: https://www.andymark.com/am-0096a
- [FC19] WCP Swerve X2 basic features: https://docs.wcproducts.com/welcome/gearboxes/wcp-swerve-x2/overview-and-features/basic-features
- [FC20] SDS MK4 manual: https://manuals.plus/swerve-drive-specialties/mk4-swerve-module-manual
- [FC21] CIM motor spec sheet (UF design lab): https://web.mae.ufl.edu/designlab/motors/5330%20RPM%20CIM%20Motor%20Specs.pdf
- [FC22] SDS MK4i (AndyMark listing): https://www.andymark.com/products/mk4i-swerve-modules
- [FC23] REV MAXSwerve: https://docs.revrobotics.com/ion-build-system/motion/maxswerve
- [FC24] WCP Swerve X2 general specs: https://docs.wcproducts.com/welcome/gearboxes/wcp-swerve-x2/overview-and-features/general-specs
- [FC25] Wikipedia, Design for assembly: https://en.wikipedia.org/wiki/Design_for_assembly
- [FC26] PALNI DFMA best practices, ch. 5: https://pressbooks.palni.org/designmanufactureassembly/chapter/chapter-5/
- [FC27] Fictiv, 10 DFA rules: https://www.fictiv.com/articles/keep-the-assembly-line-happy-10-design-for-assembly-rules-to-live-by
- [FC28] HFDS 2003 ch. 4, designing equipment for maintenance (fasteners, 4.6): https://corpora.tika.apache.org/base/docs/govdocs1/391/391051.pdf
- [FC28b] same doc, access openings 4.4.3 and labels 4.3.5.3
- [FC29] Unbrako inch socket screw data: https://wp.optics.arizona.edu/optomech/wp-content/uploads/sites/53/2016/08/UnBrako-fasteners.pdf
- [FC30] AMESWeb counterbore chart: https://amesweb.info/Screws/Counterbore-Hole-Dimensions-Chart.aspx
- [FC31] McMaster ball-tip L-key set 5709A28: https://www.mcmaster.com/product/5709A28/
- [FC32] Engineers Edge open-end wrench clearance: https://host.engineersedge.com/general_engineering/open-end-wrench_clearance.htm
- [FC33] Fictiv, self-locating and self-fixturing: https://www.fictiv.com/articles/how-to-design-assemblies-to-be-self-locating-and-self-fixturing
- [FC34] Assembly Magazine, press-fit best practices: https://www.assemblymag.com/articles/93984-best-practices-for-press-fit-assembly
- [FC35] Machine Design, poka-yoke designs: https://www.machinedesign.com/archive/poka-yoke-designs-make-assemblies-mistakeproof
- [FC36] Industrial Monitor Direct, pressed part chamfers: https://industrialmonitordirect.com/blogs/knowledgebase/pressed-part-chamfer-dimensions-for-burr-free-bushing-installation
- [FC37] Wevolver, worst case vs RSS: https://www.wevolver.com/article/tolerance-stack-up-analysis-worst-case-vs-rss-methods

## Not reached this pass (fill next)
- Kaydon per-size thin-section fit tables (catalog 300 section 3): thin-section fits here are a line-to-line rule from NHBB, not catalog values.
- Schaeffler drawn-cup needle housing fits; SKF da/Da shoulder tables for inch R-series bearings.
- Full Parker O-ring gland tables (face gland dims here are starting values); Gates HTD 5M rating tables; Tsubaki #25/#35 sheets.
- Numbered product write-ups from premium tool/robot makers (Festool, Milwaukee, Universal Robots): only Boston Dynamics found.
- MAXTube 2x1 standard wall, MAXSpline OD, MK5i wheel width, MK4i footprint; Kraken X60/X44 face hole count (check the vendor STEPs).
