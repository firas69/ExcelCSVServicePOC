# M01 label review

Check each identity and pricing decision against the two source records. Both runs declare USD, tax-exclusive quotes per each and a shared SKU namespace. Report corrections by split and record ordinals, or confirm both manifest hashes with a review date. A matching hash identifies the exact bytes inspected.

## dev

Manifest SHA-256 `e4b614cbca92b2ec283c675e32f076c42e8719e17d261ba184c1d7a2a86c5c7c`

Prices follow the product name. Catalog rows show cost then selling price. Supplier rows show quoted cost. The final fields give currency, quote unit and optional model.

| Catalog record | Supplier record | Identity | Price eligible | Evidence |
|---|---|---|---|---|
| #14 412810 · Ruban de masquage, 4 units · 8.00 · 15.00 · USD · each | #5 261443 · Pack of 4 Masking tape · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 4 |
| #14 412810 · Ruban de masquage, 4 units · 8.00 · 15.00 · USD · each | #3 362676 · Pack of 8 Masking tape · 8.00 · USD · each | non_equivalent | False | Pack 4 vs 8 |
| #5 699536 · Pinceau plat · 8.00 · 15.00 · USD · each · C2 | #12 845397 · Flat paintbrush · 9.50 · USD · each · C2 | equivalent | True | Equivalent product and model C2 |
| #5 699536 · Pinceau plat · 8.00 · 15.00 · USD · each · C2 | #2 210611 · Flat paintbrush · 8.00 · USD · each · C2X | non_equivalent | False | Model C2 vs C2X |
| #1 207007 · Ciseau à bois, 12 units · 8.00 · 15.00 · USD · each | #1 744870 · Pack of 12 Woodworking chisel · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 12 |
| #1 207007 · Ciseau à bois, 12 units · 8.00 · 15.00 · USD · each | #9 179050 · Pack of 24 Woodworking chisel · 8.00 · USD · each | non_equivalent | False | Pack 12 vs 24 |
| #9 178645 · Étau d'établi · 8.00 · 15.00 · USD · each · A7 | #10 138916 · Bench vise · 9.50 · USD · each · A7 | equivalent | True | Equivalent product and model A7 |
| #9 178645 · Étau d'établi · 8.00 · 15.00 · USD · each · A7 | #14 801819 · Bench vise · 8.00 · USD · each · A7X | non_equivalent | False | Model A7 vs A7X |
| #6 306149 · Pince à bec long, 8 units · 8.00 · 15.00 · USD · each | #24 421739 · Pack of 8 Long nose pliers · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 8 |
| #6 306149 · Pince à bec long, 8 units · 8.00 · 15.00 · USD · each | #21 966127 · Pack of 16 Long nose pliers · 8.00 · USD · each | non_equivalent | False | Pack 8 vs 16 |
| #10 998534 · Scie à dos · 8.00 · 15.00 · USD · each · M4 | #13 457708 · Backsaw · 9.50 · USD · each · M4 | equivalent | True | Equivalent product and model M4 |
| #10 998534 · Scie à dos · 8.00 · 15.00 · USD · each · M4 | #6 690917 · Backsaw · 8.00 · USD · each · M4X | non_equivalent | False | Model M4 vs M4X |
| #2 802480 · Serre-joint rapide, 4 units · 8.00 · 15.00 · USD · each | #7 188943 · Pack of 4 Quick grip clamp · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 4 |
| #2 802480 · Serre-joint rapide, 4 units · 8.00 · 15.00 · USD · each | #11 299547 · Pack of 8 Quick grip clamp · 8.00 · USD · each | non_equivalent | False | Pack 4 vs 8 |
| #13 556857 · Niveau à bulle · 8.00 · 15.00 · USD · each · C2 | #23 431230 · Spirit level · 9.50 · USD · each · C2 | equivalent | True | Equivalent product and model C2 |
| #13 556857 · Niveau à bulle · 8.00 · 15.00 · USD · each · C2 | #4 259558 · Spirit level · 8.00 · USD · each · C2X | non_equivalent | False | Model C2 vs C2X |
| #12 00123 · Carte SD 1 TB · 8.00 · 15.00 · USD · each | #17 00123 · SD card 2 TB · 8.00 · USD · each | non_equivalent | False | Same SKU but 1 TB vs 2 TB |
| #12 00123 · Carte SD 1 TB · 8.00 · 15.00 · USD · each | #8 893176 · 1000 GB SD card · 8.00 · USD · each | equivalent | True | Decimal capacity equivalence |
| #7 NA · Peinture 0.5 L · 8.00 · 15.00 · USD · each | #25 NA · Paint 500 ml · 8.00 · USD · each | equivalent | True | Common text SKU and equivalent volume |
| #3 565434 · Peinture 2 L · 8.00 · 15.00 · USD · each | #22 105697 · 2 L Paint · 8.00 · EUR · each | equivalent | False | Equivalent volume, EUR quote vs USD declaration |
| #4 531714 · Rouleau · 8.00 · 15.00 · USD · each | #15 986340 · red Paint roller · 8.00 · USD · each | unresolvable | False | Catalog omits variant colour |
| #4 531714 · Rouleau · 8.00 · 15.00 · USD · each | #20 937381 · blue Paint roller · 8.00 · USD · each | unresolvable | False | Catalog omits variant colour |
| #8 731637 · Perceuse électr. sans fil · 8.00 · 15.00 · USD · each | #19 424736 · Cordless electric drill · 8.00 · USD · each | equivalent | True | Translation with abbreviation or typo, single variant |

| Side | Source record | Row label | Reason |
|---|---|---|---|
| internal | #16 DUP · Paint roller basic · 8.00 · 15.00 · USD · each | invalid | duplicate_sku |
| internal | #11 DUP · Paint roller mini · 8.00 · 15.00 · USD · each | invalid | duplicate_sku |
| supplier | #18 DUP · Paint roller basic · 8.00 · USD · each | invalid | duplicate_sku |
| supplier | #26 DUP · Paint roller mini · 8.00 · USD · each | invalid | duplicate_sku |
| internal | #15 721961 · Rouleau XL · TBD · 15.00 · USD · each | invalid | unparseable_cost |
| supplier | #16 131720 · Garden trowel · 8.00 · USD · each | supplier_only | no_catalog_equivalent |

## held_out

Manifest SHA-256 `008e1e5b57b373955b16f564446000bc818cbfea989c67c1981d5a448c860eb2`

Prices follow the product name. Catalog rows show cost then selling price. Supplier rows show quoted cost. The final fields give currency, quote unit and optional model.

| Catalog record | Supplier record | Identity | Price eligible | Evidence |
|---|---|---|---|---|
| #40 720762 · Enveloppe matelassée, 4 units · 8.00 · 15.00 · USD · each | #28 467785 · Pack of 4 Padded mailer · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 4 |
| #40 720762 · Enveloppe matelassée, 4 units · 8.00 · 15.00 · USD · each | #51 123268 · Pack of 8 Padded mailer · 8.00 · USD · each | non_equivalent | False | Pack 4 vs 8 |
| #20 358071 · Agrafeuse de bureau · 8.00 · 15.00 · USD · each · C2 | #67 266244 · Desk stapler · 9.50 · USD · each · C2 | equivalent | True | Equivalent product and model C2 |
| #20 358071 · Agrafeuse de bureau · 8.00 · 15.00 · USD · each · C2 | #58 202196 · Desk stapler · 8.00 · USD · each · C2X | non_equivalent | False | Model C2 vs C2X |
| #35 725993 · Intercalaires pour classeur, 12 units · 8.00 · 15.00 · USD · each | #70 400657 · Pack of 12 Binder index dividers · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 12 |
| #35 725993 · Intercalaires pour classeur, 12 units · 8.00 · 15.00 · USD · each | #16 140268 · Pack of 24 Binder index dividers · 8.00 · USD · each | non_equivalent | False | Pack 12 vs 24 |
| #33 637713 · Taille-crayon manuel · 8.00 · 15.00 · USD · each · A7 | #73 390216 · Manual pencil sharpener · 9.50 · USD · each · A7 | equivalent | True | Equivalent product and model A7 |
| #33 637713 · Taille-crayon manuel · 8.00 · 15.00 · USD · each · A7 | #63 499069 · Manual pencil sharpener · 8.00 · USD · each · A7X | non_equivalent | False | Model A7 vs A7X |
| #14 198714 · Gomme blanche, 8 units · 8.00 · 15.00 · USD · each | #44 446634 · Pack of 8 White pencil eraser · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 8 |
| #14 198714 · Gomme blanche, 8 units · 8.00 · 15.00 · USD · each | #24 490896 · Pack of 16 White pencil eraser · 8.00 · USD · each | non_equivalent | False | Pack 8 vs 16 |
| #2 824473 · Porte-badge souple · 8.00 · 15.00 · USD · each · M4 | #43 449987 · Flexible ID card holder · 9.50 · USD · each · M4 | equivalent | True | Equivalent product and model M4 |
| #2 824473 · Porte-badge souple · 8.00 · 15.00 · USD · each · M4 | #53 943480 · Flexible ID card holder · 8.00 · USD · each · M4X | non_equivalent | False | Model M4 vs M4X |
| #25 512105 · Ciseaux pour papier, 4 units · 8.00 · 15.00 · USD · each | #65 213174 · Pack of 4 Paper scissors · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 4 |
| #25 512105 · Ciseaux pour papier, 4 units · 8.00 · 15.00 · USD · each | #15 878315 · Pack of 8 Paper scissors · 8.00 · USD · each | non_equivalent | False | Pack 4 vs 8 |
| #31 411107 · Perforatrice de bureau · 8.00 · 15.00 · USD · each · C2 | #68 722433 · Desktop hole punch · 9.50 · USD · each · C2 | equivalent | True | Equivalent product and model C2 |
| #31 411107 · Perforatrice de bureau · 8.00 · 15.00 · USD · each · C2 | #41 907337 · Desktop hole punch · 8.00 · USD · each · C2X | non_equivalent | False | Model C2 vs C2X |
| #24 284279 · Tampon encreur noir, 12 units · 8.00 · 15.00 · USD · each | #48 847446 · Pack of 12 Black stamp pad · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 12 |
| #24 284279 · Tampon encreur noir, 12 units · 8.00 · 15.00 · USD · each | #33 654689 · Pack of 24 Black stamp pad · 8.00 · USD · each | non_equivalent | False | Pack 12 vs 24 |
| #27 892146 · Agrafes galvanisées · 8.00 · 15.00 · USD · each · A7 | #18 916180 · Galvanized staples · 9.50 · USD · each · A7 | equivalent | True | Equivalent product and model A7 |
| #27 892146 · Agrafes galvanisées · 8.00 · 15.00 · USD · each · A7 | #2 486082 · Galvanized staples · 8.00 · USD · each · A7X | non_equivalent | False | Model A7 vs A7X |
| #23 616153 · Planchette à pince, 8 units · 8.00 · 15.00 · USD · each | #32 606800 · Pack of 8 Writing clipboard · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 8 |
| #23 616153 · Planchette à pince, 8 units · 8.00 · 15.00 · USD · each | #34 892174 · Pack of 16 Writing clipboard · 8.00 · USD · each | non_equivalent | False | Pack 8 vs 16 |
| #30 770773 · Chemise à rabats · 8.00 · 15.00 · USD · each · M4 | #54 805625 · Flap folder · 9.50 · USD · each · M4 | equivalent | True | Equivalent product and model M4 |
| #30 770773 · Chemise à rabats · 8.00 · 15.00 · USD · each · M4 | #42 477696 · Flap folder · 8.00 · USD · each · M4X | non_equivalent | False | Model M4 vs M4X |
| #12 631042 · Bac à courrier, 4 units · 8.00 · 15.00 · USD · each | #52 136420 · Pack of 4 Letter tray · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 4 |
| #12 631042 · Bac à courrier, 4 units · 8.00 · 15.00 · USD · each | #4 613454 · Pack of 8 Letter tray · 8.00 · USD · each | non_equivalent | False | Pack 4 vs 8 |
| #22 462619 · Bloc de papier quadrillé · 8.00 · 15.00 · USD · each · C2 | #74 870119 · Squared paper pad · 9.50 · USD · each · C2 | equivalent | True | Equivalent product and model C2 |
| #22 462619 · Bloc de papier quadrillé · 8.00 · 15.00 · USD · each · C2 | #21 377991 · Squared paper pad · 8.00 · USD · each · C2X | non_equivalent | False | Model C2 vs C2X |
| #32 856101 · Punaises à tête ronde, 12 units · 8.00 · 15.00 · USD · each | #17 328467 · Pack of 12 Round head thumbtacks · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 12 |
| #32 856101 · Punaises à tête ronde, 12 units · 8.00 · 15.00 · USD · each | #12 753316 · Pack of 24 Round head thumbtacks · 8.00 · USD · each | non_equivalent | False | Pack 12 vs 24 |
| #37 338561 · Pince double clip · 8.00 · 15.00 · USD · each · A7 | #59 920001 · Foldback binder clip · 9.50 · USD · each · A7 | equivalent | True | Equivalent product and model A7 |
| #37 338561 · Pince double clip · 8.00 · 15.00 · USD · each · A7 | #61 690930 · Foldback binder clip · 8.00 · USD · each · A7X | non_equivalent | False | Model A7 vs A7X |
| #16 238763 · Onglets repositionnables, 8 units · 8.00 · 15.00 · USD · each | #25 645018 · Pack of 8 Removable index flags · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 8 |
| #16 238763 · Onglets repositionnables, 8 units · 8.00 · 15.00 · USD · each | #47 344125 · Pack of 16 Removable index flags · 8.00 · USD · each | non_equivalent | False | Pack 8 vs 16 |
| #26 595336 · Pochette à plastifier · 8.00 · 15.00 · USD · each · M4 | #27 653225 · Laminating pouch · 9.50 · USD · each · M4 | equivalent | True | Equivalent product and model M4 |
| #26 595336 · Pochette à plastifier · 8.00 · 15.00 · USD · each · M4 | #13 615726 · Laminating pouch · 8.00 · USD · each · M4X | non_equivalent | False | Model M4 vs M4X |
| #39 138047 · Craie blanche, 4 units · 8.00 · 15.00 · USD · each | #22 393557 · Pack of 4 White chalk · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 4 |
| #39 138047 · Craie blanche, 4 units · 8.00 · 15.00 · USD · each | #35 932768 · Pack of 8 White chalk · 8.00 · USD · each | non_equivalent | False | Pack 4 vs 8 |
| #17 951665 · Feutre effaçable · 8.00 · 15.00 · USD · each · C2 | #38 981721 · Dry erase marker · 9.50 · USD · each · C2 | equivalent | True | Equivalent product and model C2 |
| #17 951665 · Feutre effaçable · 8.00 · 15.00 · USD · each · C2 | #40 864723 · Dry erase marker · 8.00 · USD · each · C2X | non_equivalent | False | Model C2 vs C2X |
| #7 473934 · Élastique large, 12 units · 8.00 · 15.00 · USD · each | #11 786453 · Pack of 12 Wide rubber band · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 12 |
| #7 473934 · Élastique large, 12 units · 8.00 · 15.00 · USD · each | #71 128953 · Pack of 24 Wide rubber band · 8.00 · USD · each | non_equivalent | False | Pack 12 vs 24 |
| #4 804995 · Bâton de colle · 8.00 · 15.00 · USD · each · A7 | #29 783958 · Glue stick · 9.50 · USD · each · A7 | equivalent | True | Equivalent product and model A7 |
| #4 804995 · Bâton de colle · 8.00 · 15.00 · USD · each · A7 | #36 441112 · Glue stick · 8.00 · USD · each · A7X | non_equivalent | False | Model A7 vs A7X |
| #21 843505 · Étiquette autocollante, 8 units · 8.00 · 15.00 · USD · each | #46 615401 · Pack of 8 Self adhesive label · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 8 |
| #21 843505 · Étiquette autocollante, 8 units · 8.00 · 15.00 · USD · each | #20 463341 · Pack of 16 Self adhesive label · 8.00 · USD · each | non_equivalent | False | Pack 8 vs 16 |
| #15 723543 · Règle graduée · 8.00 · 15.00 · USD · each · M4 | #31 667905 · Graduated ruler · 9.50 · USD · each · M4 | equivalent | True | Equivalent product and model M4 |
| #15 723543 · Règle graduée · 8.00 · 15.00 · USD · each · M4 | #14 563542 · Graduated ruler · 8.00 · USD · each · M4X | non_equivalent | False | Model M4 vs M4X |
| #5 891903 · Compas à mine, 4 units · 8.00 · 15.00 · USD · each | #60 299486 · Pack of 4 Drawing compass · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 4 |
| #5 891903 · Compas à mine, 4 units · 8.00 · 15.00 · USD · each | #49 498094 · Pack of 8 Drawing compass · 8.00 · USD · each | non_equivalent | False | Pack 4 vs 8 |
| #28 337766 · Rapporteur transparent · 8.00 · 15.00 · USD · each · C2 | #7 110855 · Clear protractor · 9.50 · USD · each · C2 | equivalent | True | Equivalent product and model C2 |
| #28 337766 · Rapporteur transparent · 8.00 · 15.00 · USD · each · C2 | #57 192054 · Clear protractor · 8.00 · USD · each · C2X | non_equivalent | False | Model C2 vs C2X |
| #38 948354 · Papier carbone, 12 units · 8.00 · 15.00 · USD · each | #1 888419 · Pack of 12 Carbon transfer sheet · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 12 |
| #38 948354 · Papier carbone, 12 units · 8.00 · 15.00 · USD · each | #37 242519 · Pack of 24 Carbon transfer sheet · 8.00 · USD · each | non_equivalent | False | Pack 12 vs 24 |
| #9 418981 · Pochette perforée · 8.00 · 15.00 · USD · each · A7 | #9 907564 · Punched sheet protector · 9.50 · USD · each · A7 | equivalent | True | Equivalent product and model A7 |
| #9 418981 · Pochette perforée · 8.00 · 15.00 · USD · each · A7 | #55 977637 · Punched sheet protector · 8.00 · USD · each · A7X | non_equivalent | False | Model A7 vs A7X |
| #34 457088 · Dateur manuel, 8 units · 8.00 · 15.00 · USD · each | #3 230702 · Pack of 8 Handheld date stamp · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 8 |
| #34 457088 · Dateur manuel, 8 units · 8.00 · 15.00 · USD · each | #66 407056 · Pack of 16 Handheld date stamp · 8.00 · USD · each | non_equivalent | False | Pack 8 vs 16 |
| #1 119337 · Serre-livres en métal · 8.00 · 15.00 · USD · each · M4 | #45 106088 · Metal bookend · 9.50 · USD · each · M4 | equivalent | True | Equivalent product and model M4 |
| #1 119337 · Serre-livres en métal · 8.00 · 15.00 · USD · each · M4 | #19 488090 · Metal bookend · 8.00 · USD · each · M4X | non_equivalent | False | Model M4 vs M4X |
| #36 153506 · Buvard de bureau, 4 units · 8.00 · 15.00 · USD · each | #69 949671 · Pack of 4 Desk blotting paper · 9.50 · USD · each | equivalent | True | Equivalent product, pack of 4 |
| #36 153506 · Buvard de bureau, 4 units · 8.00 · 15.00 · USD · each | #39 826869 · Pack of 8 Desk blotting paper · 8.00 · USD · each | non_equivalent | False | Pack 4 vs 8 |
| #18 375898 · Panneau en liège · 8.00 · 15.00 · USD · each · C2 | #62 824479 · Cork notice board · 9.50 · USD · each · C2 | equivalent | True | Equivalent product and model C2 |
| #18 375898 · Panneau en liège · 8.00 · 15.00 · USD · each · C2 | #8 735378 · Cork notice board · 8.00 · USD · each · C2X | non_equivalent | False | Model C2 vs C2X |
| #13 00123 · SSD portable 1 TB · 8.00 · 15.00 · USD · each | #23 00123 · Portable SSD 2 TB · 8.00 · USD · each | non_equivalent | False | Same SKU but 1 TB vs 2 TB |
| #13 00123 · SSD portable 1 TB · 8.00 · 15.00 · USD · each | #30 293052 · 1000 GB Portable SSD · 8.00 · USD · each | equivalent | True | Decimal capacity equivalence |
| #19 NA · Encre 0.5 L · 8.00 · 15.00 · USD · each | #26 NA · Ink 500 ml · 8.00 · USD · each | equivalent | True | Common text SKU and equivalent volume |
| #6 404855 · Encre 2 L · 8.00 · 15.00 · USD · each | #6 501283 · 2 L Ink · 8.00 · EUR · each | equivalent | False | Equivalent volume, EUR quote vs USD declaration |
| #29 466149 · Stylo · 8.00 · 15.00 · USD · each | #5 967821 · red Pen · 8.00 · USD · each | unresolvable | False | Catalog omits variant colour |
| #29 466149 · Stylo · 8.00 · 15.00 · USD · each | #72 953680 · blue Pen · 8.00 · USD · each | unresolvable | False | Catalog omits variant colour |
| #11 723941 · Enreg. vocla numérique · 8.00 · 15.00 · USD · each | #64 859793 · Digital voice recorder · 8.00 · USD · each | equivalent | True | Translation with abbreviation or typo, single variant |

| Side | Source record | Row label | Reason |
|---|---|---|---|
| internal | #3 DUP · Pen basic · 8.00 · 15.00 · USD · each | invalid | duplicate_sku |
| internal | #8 DUP · Pen mini · 8.00 · 15.00 · USD · each | invalid | duplicate_sku |
| supplier | #10 DUP · Pen basic · 8.00 · USD · each | invalid | duplicate_sku |
| supplier | #56 DUP · Pen mini · 8.00 · USD · each | invalid | duplicate_sku |
| internal | #10 668109 · Stylo XL · TBD · 15.00 · USD · each | invalid | unparseable_cost |
| supplier | #50 337369 · Glass paperweight · 8.00 · USD · each | supplier_only | no_catalog_equivalent |
