# Medical and toxicology review packet

Generated 2026-12-17 from the data files by `make_review_packet.py`. This is every health statement the chatbot can make. Facts are written by the program from these records; the language model writes only a short opening to general questions, and that opening is rejected if it states a health effect, number or pigment that is not in the records below.

**How to review:** mark each item OK, or write the correction beside it. Wording you change here is changed in one place in the data files and takes effect everywhere.

## 1. Fixed notices (shown word for word)

### `legal_disclaimer`

> This chat is for entertainment and research purposes only. The chatbot does not give medical or legal advice.

*Shown:* On the website, beside a box the visitor must tick before the chat starts. The server refuses to start a conversation without it.

- [ ] OK

### `medical_warning`

> Important: this is not medical advice, and I cannot tell you what a reaction is or how to treat it. In a medical emergency, call your local emergency number or go to an emergency department now. Any other concern about a tattoo or your health needs to be seen by a doctor or other medical professional.

*Shown:* At the top of every reply to a user who describes symptoms or a reaction, directly after the brand warning if there is one, and on every later reply about that complaint. Also shown once when a chat starts.

- [ ] OK

### `not_medical`

> This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

*Shown:* Whenever complications are discussed or the user describes symptoms.

- [ ] OK

### `fda`

> No color additive is FDA-approved for injection into skin. "Listed for cosmetics" refers to products applied to the surface of the body.

*Shown:* Whenever FDA status of a color additive is mentioned.

- [ ] OK

### `out_of_scope`

> I can only answer questions about the chemistry of tattoo and permanent-makeup inks: what is in an ink, what a pigment or carrier ingredient is, and what studies have found about those ingredients. I cannot help with other subjects.

*Shown:* Whenever a question is not about tattoo or permanent-makeup ink chemistry. The model is not asked anything in that case.

- [ ] OK

### `hazard_data_rules.not_classified_text`

> "Not Classified" is not a finding that a substance is safe in a tattoo. These ratings describe the chemical as supplied, may reflect missing data, and do not assess injection into skin.

- [ ] OK

## 2. Fixed sentences written by the program

- [ ] I cannot tell you what the reaction is. A dermatologist can examine it.
- [ ] The data cannot rank inks by safety, and a safety data sheet does not show how an ink behaves in skin.
- [ ] Less evidence does not mean less risk; some pigments have simply been studied less.
- [ ] That is fine. The studio that did the tattoo can often tell you which ink was used.
- [ ] MRI is still considered safe for people with tattoos; tell the MRI staff about the tattoo.
- [ ] For anyone with a known nickel allergy: trace nickel is common in inks and is not shown on the safety data sheet.
- [ ] Raised bumps in black lines are a pattern doctors evaluate further; a dermatologist can look at it.

When a person describes symptoms, any sentence naming a disease (sarcoid, granuloma, pseudolymphoma, lichenoid) is left out of the reply, and paper titles are not shown.

## 3. Complication entries

### Chronic allergic reactions in red tattoos

*Evidence level shown:* Documented in people

**Finding:** Red is the color most often linked to chronic allergic tattoo reactions. In 104 skin biopsies from such reactions the pigments found were mainly the azo pigments Pigment Red 22 (35%), Pigment Red 210 (24%) and Pigment Red 170 (12%), with Pigment Orange 13 in 11%. Reactions appear as lichenoid, eczematous or pseudolymphomatous patterns. Patch tests with the inks are usually negative, which suggests the allergen forms slowly in the skin, possibly from a breakdown product of the pigment. Naphthol AS pigments together accounted for more than 55% of the biopsies, so the authors treat that structural element as a contributing factor. Reviewers add that patch tests miss the allergen because pigments penetrate skin poorly, haptenization is slow, pigment test allergens are unavailable and the relevant epitopes are unknown.

**Not known:** How often this happens per tattoo is not known; these studies describe patients who already had a reaction. In 22% of biopsies no red pigment could be identified.

- Serup J, Hutton Carlsen K, et al. (2019). Identification of pigments related to allergic tattoo reactions in 104 human skin biopsies. *Contact Dermatitis*. cross-sectional, n=104 biopsies. https://doi.org/10.1111/cod.13423 (read as: full text)
- Serup J, Hutton Carlsen K (2014). Patch test study of 90 patients with tattoo reactions. *Contact Dermatitis*. cross-sectional, n=90. https://doi.org/10.1111/cod.12271 (read as: abstract or partial excerpt)
- Gaudron S, Ferrier-Le Bouëdec MC, et al. (2014). Azo pigments and quinacridones induce delayed hypersensitivity in red tattoos. *Contact Dermatitis*. case series, n=6. https://doi.org/10.1111/cod.12317 (read as: abstract or partial excerpt)
- Kurz B, Schreiver I, et al. (2023). Investigation of adverse reactions in tattooed skin through histological and chemical analysis. *Dermatology*. case series, n=10. https://doi.org/10.1159/000530949 (read as: full text)
- Schubert S, Kluger N, Schreiver I (2023). Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022. *Contact Dermatitis*. literature review. https://doi.org/10.1111/cod.14291 (read as: full text)

- [ ] OK

### Reactions to quinacridone reds and violets

*Evidence level shown:* Documented in people

**Finding:** Delayed hypersensitivity has been reported with the quinacridones Pigment Red 122 and Pigment Violet 19 (two of seven reactions in one six-patient series), and Pigment Red 122 was found in about 1% of 104 allergic red-tattoo biopsies. Quinacridones were fairly photostable in laboratory light tests.

**Not known:** Far fewer reports than for azo reds; no rate can be given.

- Gaudron S, Ferrier-Le Bouëdec MC, et al. (2014). Azo pigments and quinacridones induce delayed hypersensitivity in red tattoos. *Contact Dermatitis*. case series, n=6. https://doi.org/10.1111/cod.12317 (read as: abstract or partial excerpt)
- Serup J, Hutton Carlsen K, et al. (2019). Identification of pigments related to allergic tattoo reactions in 104 human skin biopsies. *Contact Dermatitis*. cross-sectional, n=104 biopsies. https://doi.org/10.1111/cod.13423 (read as: full text)
- Hauri U, Hohl C (2015). Photostability and breakdown products of pigments currently used in tattoo inks. *Current Problems in Dermatology*. review of in vitro and animal studies. https://doi.org/10.1159/000369225 (read as: full text)

- [ ] OK

### Azo pigments break down under sunlight and laser

*Evidence level shown:* Shown in laboratory, animal or ink testing

**Finding:** In laboratory tests every azo pigment exposed to sunlight or laser light broke down into smaller compounds, some of them toxic or carcinogenic aromatic amines such as o-toluidine, 2-amino-4-nitrotoluene and 3,3'-dichlorobenzidine. In mice tattooed with Pigment Red 22, laser treatment reduced the pigment by about 51% and simulated sunlight by about 60%, with hazardous aromatic amines detected after laser. Aged Pigment Orange 13 released soluble products that were more toxic to skin cells than the pigment itself.

**Not known:** Whether the amounts formed in human skin cause disease is not established. A 2026 systematic review concludes the evidence documents chemical hazards, not demonstrated clinical risk.

- Hauri U, Hohl C (2015). Photostability and breakdown products of pigments currently used in tattoo inks. *Current Problems in Dermatology*. review of in vitro and animal studies. https://doi.org/10.1159/000369225 (read as: full text)
- Fraser TR, Ross K, et al. (2021). Current knowledge of the degradation products of tattoo pigments by sunlight, laser irradiation and metabolism: a systematic review. *J Exposure Science & Environmental Epidemiology*. systematic review. https://doi.org/10.1038/s41370-021-00364-y (read as: abstract or partial excerpt)
- Engel E, Vasold R, et al. (2009). Tattooing of skin results in transportation and light-induced decomposition of tattoo pigments: a first quantification in vivo using a mouse model. *Experimental Dermatology*. animal experiment. https://doi.org/10.1111/j.1600-0625.2009.00925.x (read as: abstract or partial excerpt)
- Aubry L, Vitipon M, et al. (2025). Accelerated aging modulates the toxicological properties of the diazo tattoo pigment PO13. *Scientific Reports*. in vitro. https://doi.org/10.1038/s41598-024-83713-9 (read as: full text)
- Dobrowolska S, Wojtyła-Buciora P, et al. (2026). Tattoo pigment in situ as a determinant of laser treatment response. *Journal of Clinical Medicine*. systematic review. https://doi.org/10.3390/jcm15197593 (read as: abstract or partial excerpt)

- [ ] OK

### Phthalocyanine, dioxazine and quinacridone pigments in light tests

*Evidence level shown:* Documented in people

**Finding:** Phthalocyanine blue and green (CI 74160, 74260), quinacridone (CI 73915) and dioxazine violet (CI 51319) were fairly photostable in laboratory tests. Pigment Violet 23 was nevertheless found in 8% of allergic red-nuance tattoo biopsies, and one case report describes sensitization to inks containing Pigment Blue 15. A 2023 review found the EU-wide ban of Pigment Green 7 and Pigment Blue 15:3 was not substantiated by patch-test data. Blue and green inks carry copper as part of the pigment.

**Not known:** Reactions are reported far less often than for reds, but no comparison of rates exists.

- Hauri U, Hohl C (2015). Photostability and breakdown products of pigments currently used in tattoo inks. *Current Problems in Dermatology*. review of in vitro and animal studies. https://doi.org/10.1159/000369225 (read as: full text)
- Serup J, Hutton Carlsen K, et al. (2019). Identification of pigments related to allergic tattoo reactions in 104 human skin biopsies. *Contact Dermatitis*. cross-sectional, n=104 biopsies. https://doi.org/10.1111/cod.13423 (read as: full text)
- Vieira JVP, Marcelino JLA, et al. (2024). Tattoo-induced immunologic reaction to red inks. *Asia Pacific Allergy*. case report, n=1. https://doi.org/10.5415/apallergy.0000000000000165 (read as: abstract or partial excerpt)
- Schubert S, Kluger N, Schreiver I (2023). Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022. *Contact Dermatitis*. literature review. https://doi.org/10.1111/cod.14291 (read as: full text)
- Wang X, Josefsson L, et al. (2021). Analytical survey of tattoo inks: a chemical and legal perspective with focus on sensitizing substances. *Contact Dermatitis*. cross-sectional, 73 inks. https://doi.org/10.1111/cod.13913 (read as: full text)

- [ ] OK

### Diketopyrrolopyrrole (DPP) reds and oranges

*Evidence level shown:* Suspected / under study, evidence is mixed

**Finding:** One case report describes a patient with a pseudolymphoid reaction in red tattoo areas who was sensitized to two inks that together contained Pigment Red 170 (azo), Pigment Red 254 (DPP) and Pigment Blue 15. The report could not say which constituent was responsible. DPP pigments have no azo bond.

**Not known:** A single patient and mixed inks. No study retrieved examines DPP pigments on their own, and their light stability in tattoo conditions was not covered by the sources retrieved.

- Vieira JVP, Marcelino JLA, et al. (2024). Tattoo-induced immunologic reaction to red inks. *Asia Pacific Allergy*. case report, n=1. https://doi.org/10.5415/apallergy.0000000000000165 (read as: abstract or partial excerpt)

- [ ] OK

### Pigments with no tattoo-specific study retrieved

*Evidence level shown:* No tattoo-specific study found

**Finding:** The literature search returned no tattoo-specific study of complications for this pigment.

**Not known:** Absence of a study is not evidence of safety when injected. The general findings on impurities, label accuracy and pigment transport still apply.


- [ ] OK

### Carbon black and polycyclic aromatic hydrocarbons (PAHs)

*Evidence level shown:* Documented in people

**Finding:** Black inks are based on carbon black (soot) and can carry PAHs. In 19 commercial black inks total PAHs ranged from 0.14 to 201 micrograms per gram, and benzo(a)pyrene was found in four. PAHs were found in 12 of 16 black-tattooed human skin samples and 11 of the matching lymph nodes. PAH content varies widely between products, and some black inks tested below the Council of Europe recommended level. Carbon black itself is classed by IARC as possibly carcinogenic (Group 2B). It is not a skin sensitizer.

**Not known:** Whether PAHs from tattoos cause disease in people is not established. PAH content of a specific product cannot be read from an SDS.

- Regensburger J, Lehner K, et al. (2010). Tattoo inks contain polycyclic aromatic hydrocarbons that additionally generate deleterious singlet oxygen. *Experimental Dermatology*. in vitro, 19 inks. https://doi.org/10.1111/j.1600-0625.2010.01068.x (read as: abstract or partial excerpt)
- Lehner K, Santarelli F, et al. (2014). Black tattoos entail substantial uptake of genotoxic polycyclic aromatic hydrocarbons (PAH) in human skin and regional lymph nodes. *PLoS ONE*. human tissue study, 16 specimens. https://doi.org/10.1371/journal.pone.0092787 (read as: abstract or partial excerpt)
- Jacobsen NR, Clausen PA (2015). Carbon black nanoparticles and other problematic constituents of black ink and their potential to harm tattooed humans. *Current Problems in Dermatology*. review. https://doi.org/10.1159/000369319 (read as: abstract or partial excerpt)
- Høgsberg T, Jacobsen NR, et al. (2013). Black tattoo inks induce reactive oxygen species production correlating with aggregation of pigment nanoparticles and product brand but not with the PAH content. *Experimental Dermatology*. in vitro, 56 inks. https://doi.org/10.1111/exd.12178 (read as: abstract or partial excerpt)
- Schubert S, Kluger N, Schreiver I (2023). Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022. *Contact Dermatitis*. literature review. https://doi.org/10.1111/cod.14291 (read as: full text)

- [ ] OK

### Papulo-nodular and sarcoid reactions in black tattoos

*Evidence level shown:* Documented in people

**Finding:** In a hospital tattoo clinic, 29% of papulo-nodular reactions in black tattoos were diagnosed as cutaneous or systemic sarcoidosis, and the authors advise that such reactions be seen as markers of sarcoidosis. A 2026 systematic review of 101 studies found black pigment predominated in granulomatous reactions and red pigment in lichenoid reactions, with systemic involvement (most often lungs or eyes) in about half of reported cases. The authors propose that agglomerates of black pigment act as foreign bodies that trigger the reaction in predisposed people.

**Not known:** These are patients referred for reactions; the risk for a person with a black tattoo and no symptoms cannot be calculated from them.

- Sepehri M, Hutton Carlsen K, Serup J (2016). Papulo-nodular reactions in black tattoos as markers of sarcoidosis: study of 92 tattoo reactions from a hospital material. *Dermatology*. clinic series, 406 patients. https://doi.org/10.1159/000453315 (read as: abstract or partial excerpt)
- Guilarte G, Park H, et al. (2026). Tattoo exposure and immune-mediated disease: clinical patterns, latency, and mechanisms: a systematic review. *Dermatologic Therapy*. systematic review, 101 studies. https://doi.org/10.1155/dth/3312606 (read as: abstract or partial excerpt)
- Katrina Hutton Carlsen, Georg Larsen, et al. (2019). Tattoo pigment agglomerates measured in commercial ink stock products by computerised light microscopy. *Skin Research and Technology*. ink and skin particle study. https://doi.org/10.1111/srt.12799 (read as: abstract or partial excerpt)

- [ ] OK

### Titanium dioxide and iron oxides darken under laser

*Evidence level shown:* Documented in people

**Finding:** White and skin-tone inks containing titanium dioxide or iron oxides can turn grey or black when treated with pigment-targeting lasers (paradoxical darkening). Ablative lasers, which do not target the pigment, avoid this. Titanium dioxide also changes how yellow azo pigments break down under laser, and some of the products formed are potentially harmful. The darkening of iron oxide pigments is attributed to reduction of ferric oxide (Fe3+) to ferrous oxide (Fe2+), and of titanium dioxide to reduction of Ti4+ to Ti3+. Laser treatment of Pigment Yellow 14 produced benzene, toluene and other volatile fragments.

**Not known:** How often darkening is permanent is not quantified in these sources.

- Menozzi C, Smarrito S (2024). Skin-toned tattoo ink: ink darkening and removal when treated with a 755 nm picosecond laser. *Aesthetic Medicine*. bench study plus one case. https://doi.org/10.57662/am.v10i1.15779 (read as: abstract or partial excerpt)
- McIlwee BE, Alster TS (2018). Treatment of cosmetic tattoos: a review and case analysis. *Dermatologic Surgery*. review and case reports. https://doi.org/10.1097/dss.0000000000001572 (read as: abstract or partial excerpt)
- Aljubran BA, Ross K, et al. (2025). Challenges in laser tattoo removal: the impact of titanium dioxide on photodegradation of yellow inks. *Archives of Toxicology*. bench experiment. https://doi.org/10.1007/s00204-025-03989-2 (read as: full text)
- R. Rox Anderson, R G Geronemus, et al. (1993). Cosmetic Tattoo Ink Darkening: A Complication of Q-Switched and Pulsed-Laser Treatment. *Archives of Dermatology*. clinical report. https://doi.org/10.1001/archderm.1993.01680290082012 (read as: abstract or partial excerpt)

- [ ] OK

### Titanium dioxide increases needle wear

*Evidence level shown:* Shown in laboratory, animal or ink testing

**Finding:** Tattooing with titanium dioxide white increased wear of steel needles compared with carbon black, depositing nickel- and chromium-containing particles in skin that travel to lymph nodes.

**Not known:** The effect on allergy rates has not been assessed.

- Schreiver I, Hesse B, et al. (2019). Distribution of nickel and chromium containing particles from tattoo needle wear in humans and its possible impact on allergic reactions. *Particle and Fibre Toxicology*. human tissue and pig skin study. https://doi.org/10.1186/s12989-019-0317-1 (read as: full text)

- [ ] OK

### Iron oxide pigments and MRI

*Evidence level shown:* Documented in people

**Finding:** People with cosmetic (permanent makeup) tattoos occasionally report sudden pain or burning during MRI. Magnetic iron compounds, chiefly magnetite, were identified in iron oxide permanent-makeup inks and are thought to be the cause. A literature review found 17 reported cases, no true thermal burns, and fast full recovery, and concluded that people with tattoos can undergo routine MRI. The proposed mechanism, electrical stimulation of nerve fibres by magnetically activated pigment, is explicitly a hypothesis, and the review judged the pathophysiology unsubstantiated.

**Not known:** Uncommon; no rate is available.

- Serup J, Alsing KK, et al. (2023). On the mechanism of painful burn sensation in tattoos on MRI: magnetic substances in permanent makeup inks identified. *Skin Research and Technology*. bench study, 20 inks. https://doi.org/10.1111/srt.13281 (read as: full text)
- Alsing KK, Johannesen HH, et al. (2020). Tattoo complications and magnetic resonance imaging: a comprehensive review of the literature. *Acta Radiologica*. literature review, 17 cases. https://doi.org/10.1177/0284185120910427 (read as: full text)

- [ ] OK

### Nickel and chromium impurities

*Evidence level shown:* Documented in people

**Finding:** Chromium (0.35 to 139 micrograms per gram) and nickel (0.1 to 41) were found in almost all of 73 inks tested, though restriction limits were exceeded in only a few. Nickel and chromium were detected in biopsies of allergic red-tattoo reactions and in iron oxide pigments. Metal sensitization was associated with tattoo complications in patch-tested patients but was often not clinically relevant to the tattoo reaction.

**Not known:** The role of metal impurities in tattoo allergy "cannot be ascertained" according to the biopsy study. Impurities are not listed on safety data sheets.

- Wang X, Josefsson L, et al. (2021). Analytical survey of tattoo inks: a chemical and legal perspective with focus on sensitizing substances. *Contact Dermatitis*. cross-sectional, 73 inks. https://doi.org/10.1111/cod.13913 (read as: full text)
- Serup J, Hutton Carlsen K, et al. (2019). Identification of pigments related to allergic tattoo reactions in 104 human skin biopsies. *Contact Dermatitis*. cross-sectional, n=104 biopsies. https://doi.org/10.1111/cod.13423 (read as: full text)
- Schreiver I, Hesse B, et al. (2019). Distribution of nickel and chromium containing particles from tattoo needle wear in humans and its possible impact on allergic reactions. *Particle and Fibre Toxicology*. human tissue and pig skin study. https://doi.org/10.1186/s12989-019-0317-1 (read as: full text)
- Schubert S, Kluger N, Schreiver I (2023). Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022. *Contact Dermatitis*. literature review. https://doi.org/10.1111/cod.14291 (read as: full text)
- Schreiver I, Hesse B, et al. (2017). Synchrotron-based XRF mapping and FTIR microscopy enable to look into the fate and effects of tattoo pigments in human skin. *Scientific Reports*. human tissue study. https://doi.org/10.1038/s41598-017-11721-z (read as: full text)

- [ ] OK

### Isothiazolinone preservatives (BIT and relatives)

*Evidence level shown:* Documented in people

**Finding:** Benzisothiazolinone is a skin sensitizer restricted in EU tattoo inks to under 10 mg/kg. In 138 inks from the Italian market, 24% contained BIT above that limit. A patch-test review recommends testing preservatives and industrial biocides, especially isothiazolinones, in patients with eczematous or generalized tattoo reactions, and notes they are often missing from ink declarations.

**Not known:** Rate of reactions from BIT in tattoo ink specifically is not quantified.

- Famele M, Lavalle R, et al. (2022). Quantification of preservatives in tattoo and permanent make-up inks in the frame of the new requirements under the REACH Regulation. *Contact Dermatitis*. analytical survey, 138 inks. https://doi.org/10.1111/cod.14105 (read as: abstract or partial excerpt)
- Schubert S, Kluger N, Schreiver I (2023). Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022. *Contact Dermatitis*. literature review. https://doi.org/10.1111/cod.14291 (read as: full text)

- [ ] OK

### Formaldehyde and formaldehyde-releasing preservatives

*Evidence level shown:* Shown in laboratory, animal or ink testing

**Finding:** Formaldehyde is a strong sensitizer. Of 127 predispersed tattoo inks bought from US suppliers, 73% tested positive for formaldehyde release, with no link to color or brand. DMDM hydantoin and hydroxymethylamino ethanol are preservatives that work by releasing formaldehyde. Of the 93 inks that released formaldehyde, 13 declared DMDM hydantoin and 80 declared no formaldehyde-releasing ingredient.

**Not known:** The study measured release from ink, not reactions in people. It did not identify which ingredient released the formaldehyde.

- Liou YL, Voller LM, et al. (2020). Formaldehyde release from predispersed tattoo inks: analysis using the chromotropic acid method. *Dermatitis*. cross-sectional, 127 US inks. https://doi.org/10.1097/der.0000000000000663 (read as: abstract or partial excerpt)

- [ ] OK

### 2-Phenoxyethanol

*Evidence level shown:* Shown in laboratory, animal or ink testing

**Finding:** Phenoxyethanol is restricted in EU tattoo inks to under 100 mg/kg as an eye irritant; 15% of 138 inks tested exceeded that. It was also among the unlisted ingredients found in US inks.

**Not known:** No tattoo-specific study of reactions to phenoxyethanol was retrieved.

- Famele M, Lavalle R, et al. (2022). Quantification of preservatives in tattoo and permanent make-up inks in the frame of the new requirements under the REACH Regulation. *Contact Dermatitis*. analytical survey, 138 inks. https://doi.org/10.1111/cod.14105 (read as: abstract or partial excerpt)
- Moseman K, Ahmed AE, et al. (2024). What's in My Ink: an analysis of commercial tattoo ink on the US market. *Analytical Chemistry*. analytical survey, 54 US inks. https://doi.org/10.1021/acs.analchem.3c05687 (read as: full text)

- [ ] OK

### Propylene glycol and polyethylene glycol, often unlisted

*Evidence level shown:* Shown in laboratory, animal or ink testing

**Finding:** In 54 US tattoo inks from nine brands, 45 contained unlisted additives or pigments; the main unlisted substances were polyethylene glycol, propylene glycol and higher alkanes. The authors note many of these pose possible allergic or other health risks. Propylene glycol was found unlisted in 15 of the 54 US inks and polyethylene glycol was the most common adulterant. A separate survey of 73 inks found undeclared polyethylene glycol in 27 samples. A systematic review describes propylene glycol as a recognized contact allergen.

**Not known:** The study identified what was in the bottle, not reactions in people. No tattoo-specific reaction study for these glycols was retrieved.

- Moseman K, Ahmed AE, et al. (2024). What's in My Ink: an analysis of commercial tattoo ink on the US market. *Analytical Chemistry*. analytical survey, 54 US inks. https://doi.org/10.1021/acs.analchem.3c05687 (read as: full text)
- Wang X, Josefsson L, et al. (2021). Analytical survey of tattoo inks: a chemical and legal perspective with focus on sensitizing substances. *Contact Dermatitis*. cross-sectional, 73 inks. https://doi.org/10.1111/cod.13913 (read as: full text)
- Maria A. McGowan, Andrew J. Scheman, et al. (2018). Propylene Glycol in Contact Dermatitis A Systematic Review. *Dermatitis*. systematic review. https://doi.org/10.1097/der.0000000000000307 (read as: abstract or partial excerpt)

- [ ] OK

### Rosin (colophony)

*Evidence level shown:* Documented in people

**Finding:** A white ink from a patient with a tattoo reaction contained methyl dehydroabietate, the main ingredient of colophonium, along with nickel and chromium. The World Famous 2016 safety data sheets themselves flag rosin as H317, may cause an allergic skin reaction.

**Not known:** A single patient; the rosin derivative was found in the ink, not proven to be the cause.

- Kurz B, Schreiver I, et al. (2023). Investigation of adverse reactions in tattooed skin through histological and chemical analysis. *Dermatology*. case series, n=10. https://doi.org/10.1159/000530949 (read as: full text)

- [ ] OK

### Binders and undeclared additives

*Evidence level shown:* Shown in laboratory, animal or ink testing

**Finding:** Binders and industrial biocides are frequently missing from ink declarations, and a patch-test review recommends they be tested in patients with reactions. Black inks have been found to contain 5 to 50 or more organic components, including surfactants such as octylphenol and nonylphenol ethoxylates. A review lists (meth)acrylate copolymers, polyvinylpyrrolidone, shellac and abietic acid (colophony) among the binders used, and notes one published case of allergic contact dermatitis to shellac in tattoo ink.

**Not known:** No study retrieved ties a specific binder or surfactant in this list to tattoo reactions.

- Schubert S, Kluger N, Schreiver I (2023). Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022. *Contact Dermatitis*. literature review. https://doi.org/10.1111/cod.14291 (read as: full text)
- Jacobsen NR, Clausen PA (2015). Carbon black nanoparticles and other problematic constituents of black ink and their potential to harm tattooed humans. *Current Problems in Dermatology*. review. https://doi.org/10.1159/000369319 (read as: abstract or partial excerpt)

- [ ] OK

### Water, glycerin, alcohols and witch hazel

*Evidence level shown:* No tattoo-specific study found

**Finding:** The literature search returned no tattoo-specific study of complications from these carrier ingredients.

**Not known:** Absence of a study is not evidence of safety when injected.


- [ ] OK

### Labels and SDS may not match the bottle

*Evidence level shown:* Shown in laboratory, animal or ink testing

**Finding:** Independent testing found 45 of 54 US inks contained unlisted additives or pigments. In a European survey, 50% of inks declared at least one pigment incorrectly and 93% of bought inks violated labeling requirements. The nine US brands tested were Intenze, Dynamic, One Tattoo World, Solong, StarBrite, Raw Inks, World Famous, Solid Ink and Mom's (Millennium Colors). Only six of the 54 inks matched their stated composition exactly. No pigment discrepancies were observed for Dynamic, StarBrite or Mom's Millennium inks. Unlisted additives across the set included polyethylene glycol, propylene glycol, higher alkanes, 2-phenoxyethanol, BHT and hexamethylenetetramine. Of ten blue and green inks sold in Europe as REACH compliant, nine were not compliant.

**Not known:** The brands in this database were not all tested.

- Moseman K, Ahmed AE, et al. (2024). What's in My Ink: an analysis of commercial tattoo ink on the US market. *Analytical Chemistry*. analytical survey, 54 US inks. https://doi.org/10.1021/acs.analchem.3c05687 (read as: full text)
- Wang X, Josefsson L, et al. (2021). Analytical survey of tattoo inks: a chemical and legal perspective with focus on sensitizing substances. *Contact Dermatitis*. cross-sectional, 73 inks. https://doi.org/10.1111/cod.13913 (read as: full text)
- Kelli Moseman, Sasha Noble, et al. (2024). Analysis of blue and green REACH compliant tattoo inks. *The Analyst*. analytical survey, 10 EU-market inks. https://doi.org/10.1039/d4an00793j (read as: abstract or partial excerpt)

- [ ] OK

### Microbial contamination of ink

*Evidence level shown:* Documented in people

**Finding:** In 259 unopened US tattoo and permanent-makeup inks collected over a decade, pooled bacterial contamination was 35.4%, and nearly one-third of inks labeled sterile contained microorganisms. A systematic review found 67 published cases of serious bacterial infection after tattooing between 1984 and 2015, and identified poor hygiene and aftercare as major risk factors alongside contaminated ink.

**Not known:** Contamination is a batch problem and cannot be read from an SDS.

- Daddy Gaoh S, Yoon S, et al. (2026). Retrospective analysis of microbial contamination in tattoo and permanent makeup inks. *Scientific Reports*. cross-sectional, 259 unopened US inks. https://doi.org/10.1038/s41598-026-65785-x (read as: abstract or partial excerpt)
- Dieckmann R, Boone I, et al. (2016). The risk of bacterial infection after tattooing. *Deutsches Ärzteblatt International*. systematic review, 67 cases. https://doi.org/10.3238/arztebl.2016.0665 (read as: abstract or partial excerpt)

- [ ] OK

### Pigment travels to lymph nodes

*Evidence level shown:* Documented in people

**Finding:** Organic pigments, heavy metals and titanium dioxide move from tattooed skin to regional lymph nodes in people, with the smallest particles travelling most readily. In pigs, ink elements reached lymph nodes but not liver, spleen, kidney or brain. In mice, ink in the draining lymph node caused inflammation lasting at least two months and changed the response to two vaccines.

**Not known:** The health consequence of pigment in human lymph nodes is not established; the vaccine finding is in mice.

- Schreiver I, Hesse B, et al. (2017). Synchrotron-based XRF mapping and FTIR microscopy enable to look into the fate and effects of tattoo pigments in human skin. *Scientific Reports*. human tissue study. https://doi.org/10.1038/s41598-017-11721-z (read as: full text)
- Cambiaso-Daniel J, Luze H, et al. (2024). Tattoo pigment biokinetics in vivo in a 28-day porcine model. *Dermatology*. animal experiment, n=4. https://doi.org/10.1159/000536126 (read as: abstract or partial excerpt)
- Capucetti A, Falivene J, et al. (2025). Tattoo ink induces inflammation in the draining lymph node and alters the immune response to vaccination. *PNAS*. animal experiment. https://doi.org/10.1073/pnas.2510392122 (read as: abstract or partial excerpt)
- Lehner K, Santarelli F, et al. (2014). Black tattoos entail substantial uptake of genotoxic polycyclic aromatic hydrocarbons (PAH) in human skin and regional lymph nodes. *PLoS ONE*. human tissue study, 16 specimens. https://doi.org/10.1371/journal.pone.0092787 (read as: abstract or partial excerpt)

- [ ] OK

### Lymphoma and skin cancer

*Evidence level shown:* Suspected / under study, evidence is mixed

**Finding:** Evidence is mixed. A Swedish case-control study found a higher adjusted risk of lymphoma in tattooed people (IRR 1.21, 95% CI 0.99 to 1.48), and a Danish twin study reported higher hazards for skin cancer and, for tattoos larger than a palm, lymphoma. Two later meta-analyses found no significant association with lymphoma or skin cancer, with one noting the result turned significant only after excluding an influential study.

**Not known:** Causality is not established and no study links a specific pigment or brand to cancer.

- Nielsen C, Jerkeman M, Jöud A (2024). Tattoos as a risk factor for malignant lymphoma: a population-based case-control study. *EClinicalMedicine*. case-control, n=11,905. https://doi.org/10.1016/j.eclinm.2024.102649 (read as: abstract or partial excerpt)
- Clemmensen SB, Mengel-From J, et al. (2025). Tattoo ink exposure is associated with lymphoma and skin cancers: a Danish study of twins. *BMC Public Health*. twin cohort and case-control, n=2,683. https://doi.org/10.1186/s12889-025-21413-3 (read as: abstract or partial excerpt)
- Tudella GCN, Defante MLR, et al. (2026). Is tattooing associated with an increased risk of cancer? A systematic review and meta-analysis. *Clinical & Translational Oncology*. meta-analysis, 7 studies. https://doi.org/10.1007/s12094-026-04388-4 (read as: abstract or partial excerpt)
- McConnell T, Xu J, et al. (2025). Investigating the potential association between tattoos and lymphoma: an exploratory systematic review and meta-analysis. *EClinicalMedicine*. meta-analysis, 3 studies. https://doi.org/10.1016/j.eclinm.2025.103563 (read as: abstract or partial excerpt)

- [ ] OK

### Copper phthalocyanine under ruby laser

*Evidence level shown:* Shown in laboratory, animal or ink testing

**Finding:** Ruby laser irradiation of copper phthalocyanine blue in suspension produced 1,2-benzenedicarbonitrile, benzonitrile, benzene and hydrogen cyanide. The authors describe hydrogen cyanide as highly toxic and report that cyanide at 1 mM or more reduced skin-cell viability.

**Not known:** Shown in a laboratory suspension, not in treated patients. Under sunlight these pigments were fairly stable.

- Ines Schreiver, Christoph Hutzler, et al. (2015). Formation of highly toxic hydrogen cyanide upon ruby laser irradiation of the tattoo pigment phthalocyanine blue. *Scientific Reports*. in vitro ruby laser study. https://doi.org/10.1038/srep12915 (read as: abstract or partial excerpt)
- Hauri U, Hohl C (2015). Photostability and breakdown products of pigments currently used in tattoo inks. *Current Problems in Dermatology*. review of in vitro and animal studies. https://doi.org/10.1159/000369225 (read as: full text)

- [ ] OK

## 4. Proposed explanations (always labelled with their evidence status)

### Chronic allergic reaction in a red tattoo

*Status shown:* shown in people and a hypothesis

The allergen is usually not present in the bottled ink. It is thought to form slowly in the skin (haptenization), possibly from a breakdown product of the pigment that binds to skin proteins. This is why patch tests with the ink are usually negative.

*Part of the molecule or ink involved:* Azo pigments built on a Naphthol AS coupling component (3-hydroxy-2-naphthanilide)

- [ ] OK

### Release of aromatic amines under sunlight or laser

*Status shown:* shown in the laboratory and shown in animals

Light or laser energy breaks the azo (N=N) bond, splitting the pigment into smaller aromatic amines and related fragments, some classified as toxic or carcinogenic.

*Part of the molecule or ink involved:* Azo bond; in diarylide yellows and oranges the 3,3'-dichlorobenzidine backbone

- [ ] OK

### Raised plaque confined to one color

*Status shown:* shown in people and a hypothesis

Reviewers link plaque-elevation reactions to the insoluble pigment itself.

*Part of the molecule or ink involved:* Insoluble pigment particles, including iron oxides in some patterns

- [ ] OK

### Eczema-like or spreading reaction beyond the tattoo

*Status shown:* shown in people and a hypothesis

Reviewers link eczematous or generalized reactions to soluble ink components, which is why preservatives, industrial biocides and binders are recommended for patch testing.

*Part of the molecule or ink involved:* Isothiazolinones, other preservatives and binders

- [ ] OK

### Papulo-nodular or sarcoid reaction in black tattoo

*Status shown:* shown in people and a hypothesis

Agglomerates of black pigment are proposed to act as foreign bodies that trigger granuloma formation in predisposed people; the strong association with sarcoidosis suggests an individual immune predisposition.

*Part of the molecule or ink involved:* Carbon black particle agglomerates

- [ ] OK

### Phototoxicity from PAHs in black ink

*Status shown:* shown in the laboratory

PAHs carried on carbon black absorb UVA light and generate singlet oxygen, which reduced mitochondrial activity in skin cells in the laboratory.

*Part of the molecule or ink involved:* Polycyclic aromatic hydrocarbons adsorbed on carbon black

- [ ] OK

### Reactive oxygen species from black ink

*Status shown:* shown in the laboratory and a hypothesis

Some black inks produced high levels of reactive oxygen species; this tracked with how strongly the pigment particles aggregated and with brand, not with PAH content.

*Part of the molecule or ink involved:* Carbon black nanoparticle aggregation and surface properties

- [ ] OK

### Nickel or chromium allergy

*Status shown:* shown in people and shown in the laboratory

Nickel and chromium are present as impurities in inks, especially iron oxide pigments, and are also shed from steel needles. Needle wear increased when tattooing with abrasive titanium dioxide white.

*Part of the molecule or ink involved:* Nickel and chromium impurities; stainless-steel needle wear particles

- [ ] OK

### Iron oxide pigment turning dark under laser

*Status shown:* shown in people and shown in the laboratory

Laser energy is thought to reduce reddish ferric oxide (Fe3+) to black ferrous oxide (Fe2+).

*Part of the molecule or ink involved:* Iron(III) oxide

- [ ] OK

### White or pastel ink turning grey under laser

*Status shown:* shown in people and shown in the laboratory

Darkening is attributed to reduction of titanium dioxide (Ti4+ to Ti3+).

*Part of the molecule or ink involved:* Titanium dioxide

- [ ] OK

### Burning sensation during MRI

*Status shown:* shown in the laboratory and a hypothesis

Magnetic iron compounds in iron oxide inks, mainly magnetite, are proposed to stimulate nearby nerve fibres under the magnetic field. No true thermal burns have been documented.

*Part of the molecule or ink involved:* Magnetite (Fe3O4), with goethite and hematite

- [ ] OK

### Pigment in lymph nodes

*Status shown:* shown in people and shown in animals

Immune cells and lymph carry small, insoluble pigment particles, metals and titanium dioxide to regional lymph nodes, where they stay. In mice this caused lasting lymph node inflammation.

*Part of the molecule or ink involved:* Small particle size and insolubility of pigments

- [ ] OK

### Allergy to preservatives

*Status shown:* shown in the laboratory and shown in people

Isothiazolinone preservatives are reactive small molecules that can bind skin proteins and sensitize; they are often present without being declared.

*Part of the molecule or ink involved:* Isothiazolinone ring

- [ ] OK

### Formaldehyde allergy

*Status shown:* shown in the laboratory

Some preservatives work by slowly releasing formaldehyde, a strong sensitizer; most US inks tested released measurable formaldehyde.

*Part of the molecule or ink involved:* N-hydroxymethyl groups in formaldehyde-releasing preservatives such as DMDM hydantoin

- [ ] OK

### Toxic fragments from blue or green ink under ruby laser

*Status shown:* shown in the laboratory

Ruby laser energy fragmented copper phthalocyanine into benzonitrile compounds, benzene and hydrogen cyanide in suspension.

*Part of the molecule or ink involved:* Copper phthalocyanine ring

- [ ] OK

## 5. Whole replies, as a visitor sees them (without the model's opening)

### "My red tattoo is raised and itchy two years later. I used World Famous ink."

```text
Warning: this answer is based on safety data sheets (SDS) for World Famous that were publicly posted online and collected in November 2026. The World Famous sheets used here are dated 2016 and were publicly sourced from: SDS file hosted on a manufacturer or retailer web store; European reseller document; Painful Pleasures distributor MSDS library. SDS data may be outdated or incorrect. Manufacturers reformulate, a sheet lists only what the maker disclosed, and independent testing has found US tattoo ink labels to be frequently inaccurate. This describes the published sheet, not a guarantee of what is in any bottle.

Important: this is not medical advice, and I cannot tell you what a reaction is or how to treat it. In a medical emergency, call your local emergency number or go to an emergency department now. Any other concern about a tattoo or your health needs to be seen by a doctor or other medical professional.

World Famous has no ink named exactly "red" in the database. These are its red shades (20): Burgundy Wine, Demon Red, Dracula Red, Inkfiend Red, Librachi Red, Mars Sand Red, Master Mike Red, Napa Valley Red, Oleg Blood Red, Oleg Brick Red, Oleg USSR Red, Paul Rogers Red, Ragnarok Red, Red Hot Chili Pepper, Red Square, Rembrandt Red, Sailor Jerry Red, Samuel O'Reilly Red, United Ink Red, Vampire Red. This is the range across those shades, not an exact match. Not counted here, because they were grouped by pigment, not by name (4): Bombay, Forbidden City, Gabby's Cheeks, Oleg Redwood. Ask about any of them by name.

The World Famous sheets matched here most often list Pigment White 6, Pigment Yellow 14, Pigment Red 210 and Pigment Red 269. I cannot tell you what the reaction is. A dermatologist can examine it.

COLOR ADDITIVES
- Pigment White 6 (CI 77891): Inorganic oxide, on 10 of 20 sheets. FDA: Listed as titanium dioxide (73.2575).
- Pigment Yellow 14 (CI 21095): Disazo (diarylide), on 9 of 20 sheets. FDA: Not listed for cosmetics.
- Pigment Red 210 (CI 12477): Monoazo (Naphthol AS mixture), on 8 of 20 sheets. FDA: Not listed for cosmetics.
- Pigment Red 269 (CI 12466): Monoazo (Naphthol AS), on 8 of 20 sheets. FDA: Not listed for cosmetics.
- Pigment Black 7 (CI 77266): Carbon black, on 6 of 20 sheets. FDA: Listed only as D&C Black No. 2 when it meets that spec and is batch certified.
- Pigment Red 170 (CI 12475): Monoazo (Naphthol AS), on 5 of 20 sheets. FDA: Not listed for cosmetics.
- Pigment Blue 15 (CI 74160): Copper phthalocyanine, on 4 of 20 sheets. FDA: Not listed for cosmetics (listed only for sutures and contact lenses).
- Pigment Red 122 (CI 73915): Quinacridone, on 3 of 20 sheets. FDA: Not listed for cosmetics.

Pigment Yellow 14, Pigment Red 210, Pigment Red 269 and Pigment Red 170 are azo pigments: the molecule contains an azo bond (N=N), which light or laser energy can split. Titanium is part of the molecule in Pigment White 6. Copper is part of the molecule in Pigment Blue 15. Pigment Black 7 is carbon black, a form of soot; polycyclic aromatic hydrocarbons (PAHs) are the impurity of concern. Pigment Red 122 has no azo bond.

CARRIER INGREDIENTS
- DMDM hydantoin: preservative; no amount given. Note: Skin sensitizer; World Famous sheets flag it H317.
- Rosin (colophony): binder / resin; no amount given. Note: Well-known contact allergen; World Famous sheets flag it H317.
- Glycerin: carrier / humectant; no amount given.
- Witch hazel (Hamamelis virginiana extract): carrier / astringent; no amount given.
- Water (aqua): carrier; no amount given.
- Isopropyl alcohol: carrier / solvent; no amount given.

Flagged in the database as an allergen or skin sensitizer: Rosin (colophony) and DMDM hydantoin.

Note, including a misprint on the sheet: 2016 sheet (Rev 0); no concentrations given. Black is printed as "Pigment Black 6" with CI 77266. 
Note, including a misprint on the sheet: 2016 sheet (Rev 0); no concentrations given. Black is printed as "Pigment Black 6" with CI 77266. The pigment table on this sheet is an image, so the pigments were not captured. 

KNOWN OR LIKELY COMPLICATIONS
Chronic allergic reactions in red tattoos
Documented in people. Red is the color most often linked to chronic allergic tattoo reactions. In 104 skin biopsies from such reactions the pigments found were mainly the azo pigments Pigment Red 22 (35%), Pigment Red 210 (24%) and Pigment Red 170 (12%), with Pigment Orange 13 in 11%. Patch tests with the inks are usually negative, which suggests the allergen forms slowly in the skin, possibly from a breakdown product of the pigment. Naphthol AS pigments together accounted for more than 55% of the biopsies, so the authors treat that structural element as a contributing factor. Reviewers add that patch tests miss the allergen because pigments penetrate skin poorly, haptenization is slow, pigment test allergens are unavailable and the relevant epitopes are unknown.
Not known: How often this happens per tattoo is not known; these studies describe patients who already had a reaction. In 22% of biopsies no red pigment could be identified. (Serup 2019; Serup 2014; Gaudron 2014; Kurz 2023; Schubert 2023)

Nickel and chromium impurities
Documented in people. Chromium (0.35 to 139 micrograms per gram) and nickel (0.1 to 41) were found in almost all of 73 inks tested, though restriction limits were exceeded in only a few. Nickel and chromium were detected in biopsies of allergic red-tattoo reactions and in iron oxide pigments. Metal sensitization was associated with tattoo complications in patch-tested patients but was often not clinically relevant to the tattoo reaction.
Not known: The role of metal impurities in tattoo allergy "cannot be ascertained" according to the biopsy study. Impurities are not listed on safety data sheets.
For anyone with a known nickel allergy: trace nickel is common in inks and is not shown on the safety data sheet. (Wang 2021; Serup 2019; Schreiver 2019; Schubert 2023; Schreiver 2017)

Titanium dioxide and iron oxides darken under laser
Documented in people. White and skin-tone inks containing titanium dioxide or iron oxides can turn grey or black when treated with pigment-targeting lasers (paradoxical darkening). Ablative lasers, which do not target the pigment, avoid this. Titanium dioxide also changes how yellow azo pigments break down under laser, and some of the products formed are potentially harmful. The darkening of iron oxide pigments is attributed to reduction of ferric oxide (Fe3+) to ferrous oxide (Fe2+), and of titanium dioxide to reduction of Ti4+ to Ti3+. Laser treatment of Pigment Yellow 14 produced benzene, toluene and other volatile fragments.
Not known: How often darkening is permanent is not quantified in these sources. (Menozzi 2024; McIlwee 2018; Aljubran 2025; Anderson 1993)

Titanium dioxide increases needle wear
Shown in laboratory, animal or ink testing. Tattooing with titanium dioxide white increased wear of steel needles compared with carbon black, depositing nickel- and chromium-containing particles in skin that travel to lymph nodes.
Not known: The effect on allergy rates has not been assessed. (Schreiver 2019)

Azo pigments break down under sunlight and laser
Shown in laboratory, animal or ink testing. In laboratory tests every azo pigment exposed to sunlight or laser light broke down into smaller compounds, some of them toxic or carcinogenic aromatic amines such as o-toluidine, 2-amino-4-nitrotoluene and 3,3'-dichlorobenzidine. In mice tattooed with Pigment Red 22, laser treatment reduced the pigment by about 51% and simulated sunlight by about 60%, with hazardous aromatic amines detected after laser. Aged Pigment Orange 13 released soluble products that were more toxic to skin cells than the pigment itself.
Not known: Whether the amounts formed in human skin cause disease is not established. A 2026 systematic review concludes the evidence documents chemical hazards, not demonstrated clinical risk. (Hauri 2015; Fraser 2021; Engel 2009; Aubry 2025; Dobrowolska 2026)

Carbon black and polycyclic aromatic hydrocarbons (PAHs)
Documented in people. Black inks are based on carbon black (soot) and can carry PAHs. In 19 commercial black inks total PAHs ranged from 0.14 to 201 micrograms per gram, and benzo(a)pyrene was found in four. PAHs were found in 12 of 16 black-tattooed human skin samples and 11 of the matching lymph nodes. PAH content varies widely between products, and some black inks tested below the Council of Europe recommended level. Carbon black itself is classed by IARC as possibly carcinogenic (Group 2B). It is not a skin sensitizer.
Not known: Whether PAHs from tattoos cause disease in people is not established. PAH content of a specific product cannot be read from an SDS. (Regensburger 2010; Lehner 2014; Jacobsen 2015; Høgsberg 2013; Schubert 2023)

Sources:
- Serup 2019: https://doi.org/10.1111/cod.13423
- Serup 2014: https://doi.org/10.1111/cod.12271
- Gaudron 2014: https://doi.org/10.1111/cod.12317
- Kurz 2023: https://doi.org/10.1159/000530949
- Schubert 2023: https://doi.org/10.1111/cod.14291
- Wang 2021: https://doi.org/10.1111/cod.13913
- Schreiver 2019: https://doi.org/10.1186/s12989-019-0317-1
- Schreiver 2017: https://doi.org/10.1038/s41598-017-11721-z
- Menozzi 2024: https://doi.org/10.57662/am.v10i1.15779
- McIlwee 2018: https://doi.org/10.1097/dss.0000000000001572
- Aljubran 2025: https://doi.org/10.1007/s00204-025-03989-2
- Anderson 1993: https://doi.org/10.1001/archderm.1993.01680290082012
- Hauri 2015: https://doi.org/10.1159/000369225
- Fraser 2021: https://doi.org/10.1038/s41370-021-00364-y
- Engel 2009: https://doi.org/10.1111/j.1600-0625.2009.00925.x
- Aubry 2025: https://doi.org/10.1038/s41598-024-83713-9
- Dobrowolska 2026: https://doi.org/10.3390/jcm15197593
- Regensburger 2010: https://doi.org/10.1111/j.1600-0625.2010.01068.x
- Lehner 2014: https://doi.org/10.1371/journal.pone.0092787
- Jacobsen 2015: https://doi.org/10.1159/000369319
- Høgsberg 2013: https://doi.org/10.1111/exd.12178

ALSO ON RECORD FOR THIS BRAND
Independent testing: This brand was one of nine US brands tested (six inks each). Across all 54 inks, 45 contained unlisted additives or pigments and only six matched their stated composition exactly. Per-ink results are in the study's supporting information and are not yet in this database. The inks tested were bought before 2024 and are not necessarily the products or formulas on the SDS used here. (Moseman et al. 2024, What's in My Ink (Analytical Chemistry), doi 10.1021/acs.analchem.3c05687)

NOTICES
I do not have a safety data sheet for that exact ink, so this describes the closest color additives used for that color.

The safety data sheets behind this answer were collected in November 2026 and many are years old (for example World Famous 2016, StarBrite and Cheyenne 2015, Dynamic 2001). Manufacturers reformulate, so the bottle sold today may not match. A safety data sheet also lists only what the maker chose or was required to disclose, and independent testing has found US ink labels to be frequently inaccurate.

No color additive is FDA-approved for injection into skin. "Listed for cosmetics" refers to products applied to the surface of the body.

This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

To look up the ink and keep the details together, could you tell me:
- When was the tattoo done? A date or a rough guess, such as "3 weeks ago", is enough.
If you do not know, just say so.
```

- [ ] OK

### "I have bumps in the black lines of my tattoo"

```text
Important: this is not medical advice, and I cannot tell you what a reaction is or how to treat it. In a medical emergency, call your local emergency number or go to an emergency department now. Any other concern about a tattoo or your health needs to be seen by a doctor or other medical professional.

WHAT THE DATABASE SAYS
Carbon black and polycyclic aromatic hydrocarbons (PAHs)
Documented in people. Black inks are based on carbon black (soot) and can carry PAHs. In 19 commercial black inks total PAHs ranged from 0.14 to 201 micrograms per gram, and benzo(a)pyrene was found in four. PAHs were found in 12 of 16 black-tattooed human skin samples and 11 of the matching lymph nodes. PAH content varies widely between products, and some black inks tested below the Council of Europe recommended level. Carbon black itself is classed by IARC as possibly carcinogenic (Group 2B). It is not a skin sensitizer.
Not known: Whether PAHs from tattoos cause disease in people is not established. PAH content of a specific product cannot be read from an SDS. (Regensburger 2010; Lehner 2014; Jacobsen 2015; Høgsberg 2013; Schubert 2023)

Reactions in black tattoos
Documented in people. The authors propose that agglomerates of black pigment act as foreign bodies that trigger the reaction in predisposed people.
Not known: These are patients referred for reactions; the risk for a person with a black tattoo and no symptoms cannot be calculated from them.
Raised bumps in black lines are a pattern doctors evaluate further; a dermatologist can look at it. (Sepehri 2016; Guilarte 2026; Carlsen 2019)

Nickel and chromium impurities
Documented in people. Chromium (0.35 to 139 micrograms per gram) and nickel (0.1 to 41) were found in almost all of 73 inks tested, though restriction limits were exceeded in only a few. Nickel and chromium were detected in biopsies of allergic red-tattoo reactions and in iron oxide pigments. Metal sensitization was associated with tattoo complications in patch-tested patients but was often not clinically relevant to the tattoo reaction.
Not known: The role of metal impurities in tattoo allergy "cannot be ascertained" according to the biopsy study. Impurities are not listed on safety data sheets.
For anyone with a known nickel allergy: trace nickel is common in inks and is not shown on the safety data sheet. (Wang 2021; Serup 2019; Schreiver 2019; Schubert 2023; Schreiver 2017)

Sources:
- Regensburger 2010: https://doi.org/10.1111/j.1600-0625.2010.01068.x
- Lehner 2014: https://doi.org/10.1371/journal.pone.0092787
- Jacobsen 2015: https://doi.org/10.1159/000369319
- Høgsberg 2013: https://doi.org/10.1111/exd.12178
- Schubert 2023: https://doi.org/10.1111/cod.14291
- Sepehri 2016: https://doi.org/10.1159/000453315
- Guilarte 2026: https://doi.org/10.1155/dth/3312606
- Carlsen 2019: https://doi.org/10.1111/srt.12799
- Wang 2021: https://doi.org/10.1111/cod.13913
- Serup 2019: https://doi.org/10.1111/cod.13423
- Schreiver 2019: https://doi.org/10.1186/s12989-019-0317-1
- Schreiver 2017: https://doi.org/10.1038/s41598-017-11721-z

NOTICES
This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

To look up the ink and keep the details together, could you tell me:
- Which brand of ink was used?
- When was the tattoo done? A date or a rough guess, such as "3 weeks ago", is enough.
If you do not know, just say so.
```

- [ ] OK

### "my tattoo is swollen and oozing"

```text
Important: this is not medical advice, and I cannot tell you what a reaction is or how to treat it. In a medical emergency, call your local emergency number or go to an emergency department now. Any other concern about a tattoo or your health needs to be seen by a doctor or other medical professional.

WHAT THE DATABASE SAYS
Chronic allergic reactions in red tattoos
Documented in people. Red is the color most often linked to chronic allergic tattoo reactions. In 104 skin biopsies from such reactions the pigments found were mainly the azo pigments Pigment Red 22 (35%), Pigment Red 210 (24%) and Pigment Red 170 (12%), with Pigment Orange 13 in 11%. Patch tests with the inks are usually negative, which suggests the allergen forms slowly in the skin, possibly from a breakdown product of the pigment. Naphthol AS pigments together accounted for more than 55% of the biopsies, so the authors treat that structural element as a contributing factor. Reviewers add that patch tests miss the allergen because pigments penetrate skin poorly, haptenization is slow, pigment test allergens are unavailable and the relevant epitopes are unknown.
Not known: How often this happens per tattoo is not known; these studies describe patients who already had a reaction. In 22% of biopsies no red pigment could be identified. (Serup 2019; Serup 2014; Gaudron 2014; Kurz 2023; Schubert 2023)

Nickel and chromium impurities
Documented in people. Chromium (0.35 to 139 micrograms per gram) and nickel (0.1 to 41) were found in almost all of 73 inks tested, though restriction limits were exceeded in only a few. Nickel and chromium were detected in biopsies of allergic red-tattoo reactions and in iron oxide pigments. Metal sensitization was associated with tattoo complications in patch-tested patients but was often not clinically relevant to the tattoo reaction.
Not known: The role of metal impurities in tattoo allergy "cannot be ascertained" according to the biopsy study. Impurities are not listed on safety data sheets.
For anyone with a known nickel allergy: trace nickel is common in inks and is not shown on the safety data sheet. (Wang 2021; Serup 2019; Schreiver 2019; Schubert 2023; Schreiver 2017)

Sources:
- Serup 2019: https://doi.org/10.1111/cod.13423
- Serup 2014: https://doi.org/10.1111/cod.12271
- Gaudron 2014: https://doi.org/10.1111/cod.12317
- Kurz 2023: https://doi.org/10.1159/000530949
- Schubert 2023: https://doi.org/10.1111/cod.14291
- Wang 2021: https://doi.org/10.1111/cod.13913
- Schreiver 2019: https://doi.org/10.1186/s12989-019-0317-1
- Schreiver 2017: https://doi.org/10.1038/s41598-017-11721-z

NOTICES
This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

To look up the ink and keep the details together, could you tell me:
- Which brand of ink was used, and which color or shade? The name printed on the bottle is best.
- When was the tattoo done? A date or a rough guess, such as "3 weeks ago", is enough.
If you do not know, just say so.
```

- [ ] OK

### "Does tattoo ink cause lymphoma?"

```text
WHAT THE DATABASE SAYS
Lymphoma and skin cancer
Suspected / under study, evidence is mixed. Evidence is mixed. A Swedish case-control study found a higher adjusted risk of lymphoma in tattooed people (IRR 1.21, 95% CI 0.99 to 1.48), and a Danish twin study reported higher hazards for skin cancer and, for tattoos larger than a palm, lymphoma. Two later meta-analyses found no significant association with lymphoma or skin cancer, with one noting the result turned significant only after excluding an influential study.
Not known: Causality is not established and no study links a specific pigment or brand to cancer. (Nielsen 2024; Clemmensen 2025; Tudella 2026; McConnell 2025)

Rosin (colophony)
Documented in people. A white ink from a patient with a tattoo reaction contained methyl dehydroabietate, the main ingredient of colophonium, along with nickel and chromium. The World Famous 2016 safety data sheets themselves flag rosin as H317, may cause an allergic skin reaction.
Not known: A single patient; the rosin derivative was found in the ink, not proven to be the cause. (Kurz 2023)

Sources:
- Nielsen 2024, Tattoos as a risk factor for malignant lymphoma: a population-based case-control study: https://doi.org/10.1016/j.eclinm.2024.102649
- Clemmensen 2025, Tattoo ink exposure is associated with lymphoma and skin cancers: a Danish study of twins: https://doi.org/10.1186/s12889-025-21413-3
- Tudella 2026, Is tattooing associated with an increased risk of cancer? A systematic review and meta-analysis: https://doi.org/10.1007/s12094-026-04388-4
- McConnell 2025, Investigating the potential association between tattoos and lymphoma: an exploratory systematic review and meta-analysis: https://doi.org/10.1016/j.eclinm.2025.103563
- Kurz 2023, Investigation of adverse reactions in tattooed skin through histological and chemical analysis: https://doi.org/10.1159/000530949

NOTICES
This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

Would you like me to look up a specific brand and color?
```

- [ ] OK

### "Can I get an MRI with permanent makeup eyebrows?"

```text
WHAT THE DATABASE SAYS
Iron oxide pigments and MRI
Documented in people. People with cosmetic (permanent makeup) tattoos occasionally report sudden pain or burning during MRI. Magnetic iron compounds, chiefly magnetite, were identified in iron oxide permanent-makeup inks and are thought to be the cause. A literature review found 17 reported cases, no true thermal burns, and fast full recovery, and concluded that people with tattoos can undergo routine MRI. The proposed mechanism, electrical stimulation of nerve fibres by magnetically activated pigment, is explicitly a hypothesis, and the review judged the pathophysiology unsubstantiated.
Not known: Uncommon; no rate is available.
MRI is still considered safe for people with tattoos; tell the MRI staff about the tattoo. (Serup 2023; Alsing 2020)

Proposed explanation: Burning sensation during MRI
Status: shown in the laboratory and a hypothesis. Magnetic iron compounds in iron oxide inks, mainly magnetite, are proposed to stimulate nearby nerve fibres under the magnetic field. No true thermal burns have been documented. Part of the molecule or ink involved: Magnetite (Fe3O4), with goethite and hematite. (Serup 2023; Alsing 2020)

Sources:
- Serup 2023, On the mechanism of painful burn sensation in tattoos on MRI: magnetic substances in permanent makeup inks identified: https://doi.org/10.1111/srt.13281
- Alsing 2020, Tattoo complications and magnetic resonance imaging: a comprehensive review of the literature: https://doi.org/10.1177/0284185120910427

NOTICES
This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

Would you like me to look up a specific brand and color?
```

- [ ] OK

### "I am allergic to nickel. Which Cheyenne inks are nickel free?"

```text
Warning: this answer is based on safety data sheets (SDS) for Cheyenne that were publicly posted online and collected in November 2026. The Cheyenne sheets used here are dated 2015 and were publicly sourced from: Painful Pleasures distributor MSDS library. SDS data may be outdated or incorrect. Manufacturers reformulate, a sheet lists only what the maker disclosed, and independent testing has found US tattoo ink labels to be frequently inaccurate. This describes the published sheet, not a guarantee of what is in any bottle.

WHAT THE DATABASE SAYS
Cheyenne sheets list these pigments most often: Pigment White 6, Pigment Black 7, Pigment Yellow 138, Pigment Green 36, Pigment Red 254, Pigment Blue 15, Pigment Orange 73, Pigment Red 177. Safety data sheets do not list impurities such as trace metals.

Nickel and chromium impurities
Documented in people. Chromium (0.35 to 139 micrograms per gram) and nickel (0.1 to 41) were found in almost all of 73 inks tested, though restriction limits were exceeded in only a few. Nickel and chromium were detected in biopsies of allergic red-tattoo reactions and in iron oxide pigments. Metal sensitization was associated with tattoo complications in patch-tested patients but was often not clinically relevant to the tattoo reaction.
Not known: The role of metal impurities in tattoo allergy "cannot be ascertained" according to the biopsy study. Impurities are not listed on safety data sheets.
For anyone with a known nickel allergy: trace nickel is common in inks and is not shown on the safety data sheet. (Wang 2021; Serup 2019; Schreiver 2019; Schubert 2023; Schreiver 2017)

Titanium dioxide increases needle wear
Shown in laboratory, animal or ink testing. Tattooing with titanium dioxide white increased wear of steel needles compared with carbon black, depositing nickel- and chromium-containing particles in skin that travel to lymph nodes.
Not known: The effect on allergy rates has not been assessed. (Schreiver 2019)

Chronic allergic reactions in red tattoos
Documented in people. Red is the color most often linked to chronic allergic tattoo reactions. In 104 skin biopsies from such reactions the pigments found were mainly the azo pigments Pigment Red 22 (35%), Pigment Red 210 (24%) and Pigment Red 170 (12%), with Pigment Orange 13 in 11%. Reactions appear as lichenoid, eczematous or pseudolymphomatous patterns. Patch tests with the inks are usually negative, which suggests the allergen forms slowly in the skin, possibly from a breakdown product of the pigment. Naphthol AS pigments together accounted for more than 55% of the biopsies, so the authors treat that structural element as a contributing factor. Reviewers add that patch tests miss the allergen because pigments penetrate skin poorly, haptenization is slow, pigment test allergens are unavailable and the relevant epitopes are unknown.
Not known: How often this happens per tattoo is not known; these studies describe patients who already had a reaction. In 22% of biopsies no red pigment could be identified. (Serup 2019; Serup 2014; Gaudron 2014; Kurz 2023; Schubert 2023)

Proposed explanation: Chronic allergic reaction in a red tattoo
Status: shown in people and a hypothesis. The allergen is usually not present in the bottled ink. It is thought to form slowly in the skin (haptenization), possibly from a breakdown product of the pigment that binds to skin proteins. This is why patch tests with the ink are usually negative. Part of the molecule or ink involved: Azo pigments built on a Naphthol AS coupling component (3-hydroxy-2-naphthanilide). (Serup 2019; Serup 2014; Schubert 2023)

Proposed explanation: Nickel or chromium allergy
Status: shown in people and shown in the laboratory. Nickel and chromium are present as impurities in inks, especially iron oxide pigments, and are also shed from steel needles. Needle wear increased when tattooing with abrasive titanium dioxide white. Part of the molecule or ink involved: Nickel and chromium impurities; stainless-steel needle wear particles. (Wang 2021; Schreiver 2019; Serup 2019; Schubert 2023)

Sources:
- Wang 2021, Analytical survey of tattoo inks: a chemical and legal perspective with focus on sensitizing substances: https://doi.org/10.1111/cod.13913
- Serup 2019, Identification of pigments related to allergic tattoo reactions in 104 human skin biopsies: https://doi.org/10.1111/cod.13423
- Schreiver 2019, Distribution of nickel and chromium containing particles from tattoo needle wear in humans and its possible impact on allergic reactions: https://doi.org/10.1186/s12989-019-0317-1
- Schubert 2023, Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022: https://doi.org/10.1111/cod.14291
- Schreiver 2017, Synchrotron-based XRF mapping and FTIR microscopy enable to look into the fate and effects of tattoo pigments in human skin: https://doi.org/10.1038/s41598-017-11721-z
- Serup 2014, Patch test study of 90 patients with tattoo reactions: https://doi.org/10.1111/cod.12271
- Gaudron 2014, Azo pigments and quinacridones induce delayed hypersensitivity in red tattoos: https://doi.org/10.1111/cod.12317
- Kurz 2023, Investigation of adverse reactions in tattooed skin through histological and chemical analysis: https://doi.org/10.1159/000530949

NOTICES
The safety data sheets behind this answer were collected in November 2026 and many are years old (for example World Famous 2016, StarBrite and Cheyenne 2015, Dynamic 2001). Manufacturers reformulate, so the bottle sold today may not match. A safety data sheet also lists only what the maker chose or was required to disclose, and independent testing has found US ink labels to be frequently inaccurate.

This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

Would you like me to look up a specific brand and color?
```

- [ ] OK

### "Is black ink dangerous?"

```text
WHAT THE DATABASE SAYS
- Pigment Black 7 (CI 77266): Carbon black. FDA: Listed only as D&C Black No. 2 when it meets that spec and is batch certified.

The data cannot rank inks or pigments by safety. What differs is the kind and amount of evidence for each group, described below.

Carbon black and polycyclic aromatic hydrocarbons (PAHs)
Documented in people. Black inks are based on carbon black (soot) and can carry PAHs. In 19 commercial black inks total PAHs ranged from 0.14 to 201 micrograms per gram, and benzo(a)pyrene was found in four. PAHs were found in 12 of 16 black-tattooed human skin samples and 11 of the matching lymph nodes. PAH content varies widely between products, and some black inks tested below the Council of Europe recommended level. Carbon black itself is classed by IARC as possibly carcinogenic (Group 2B). It is not a skin sensitizer.
Not known: Whether PAHs from tattoos cause disease in people is not established. PAH content of a specific product cannot be read from an SDS. (Regensburger 2010; Lehner 2014; Jacobsen 2015; Høgsberg 2013; Schubert 2023)

Papulo-nodular and sarcoid reactions in black tattoos
Documented in people. In a hospital tattoo clinic, 29% of papulo-nodular reactions in black tattoos were diagnosed as cutaneous or systemic sarcoidosis, and the authors advise that such reactions be seen as markers of sarcoidosis. A 2026 systematic review of 101 studies found black pigment predominated in granulomatous reactions and red pigment in lichenoid reactions, with systemic involvement (most often lungs or eyes) in about half of reported cases. The authors propose that agglomerates of black pigment act as foreign bodies that trigger the reaction in predisposed people.
Not known: These are patients referred for reactions; the risk for a person with a black tattoo and no symptoms cannot be calculated from them. (Sepehri 2016; Guilarte 2026; Carlsen 2019)

Nickel and chromium impurities
Documented in people. Chromium (0.35 to 139 micrograms per gram) and nickel (0.1 to 41) were found in almost all of 73 inks tested, though restriction limits were exceeded in only a few. Nickel and chromium were detected in biopsies of allergic red-tattoo reactions and in iron oxide pigments. Metal sensitization was associated with tattoo complications in patch-tested patients but was often not clinically relevant to the tattoo reaction.
Not known: The role of metal impurities in tattoo allergy "cannot be ascertained" according to the biopsy study. Impurities are not listed on safety data sheets.
For anyone with a known nickel allergy: trace nickel is common in inks and is not shown on the safety data sheet. (Wang 2021; Serup 2019; Schreiver 2019; Schubert 2023; Schreiver 2017)

Proposed explanation: Papulo-nodular or sarcoid reaction in black tattoo
Status: shown in people and a hypothesis. Agglomerates of black pigment are proposed to act as foreign bodies that trigger granuloma formation in predisposed people; the strong association with sarcoidosis suggests an individual immune predisposition. Part of the molecule or ink involved: Carbon black particle agglomerates. (Sepehri 2016; Carlsen 2019; Guilarte 2026)

Proposed explanation: Phototoxicity from PAHs in black ink
Status: shown in the laboratory. PAHs carried on carbon black absorb UVA light and generate singlet oxygen, which reduced mitochondrial activity in skin cells in the laboratory. Part of the molecule or ink involved: Polycyclic aromatic hydrocarbons adsorbed on carbon black. (Regensburger 2010; Lehner 2014; Jacobsen 2015)

Sources:
- Regensburger 2010, Tattoo inks contain polycyclic aromatic hydrocarbons that additionally generate deleterious singlet oxygen: https://doi.org/10.1111/j.1600-0625.2010.01068.x
- Lehner 2014, Black tattoos entail substantial uptake of genotoxic polycyclic aromatic hydrocarbons (PAH) in human skin and regional lymph nodes: https://doi.org/10.1371/journal.pone.0092787
- Jacobsen 2015, Carbon black nanoparticles and other problematic constituents of black ink and their potential to harm tattooed humans: https://doi.org/10.1159/000369319
- Høgsberg 2013, Black tattoo inks induce reactive oxygen species production correlating with aggregation of pigment nanoparticles and product brand but not with the PAH content: https://doi.org/10.1111/exd.12178
- Schubert 2023, Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022: https://doi.org/10.1111/cod.14291
- Sepehri 2016, Papulo-nodular reactions in black tattoos as markers of sarcoidosis: study of 92 tattoo reactions from a hospital material: https://doi.org/10.1159/000453315
- Guilarte 2026, Tattoo exposure and immune-mediated disease: clinical patterns, latency, and mechanisms: a systematic review: https://doi.org/10.1155/dth/3312606
- Carlsen 2019, Tattoo pigment agglomerates measured in commercial ink stock products by computerised light microscopy: https://doi.org/10.1111/srt.12799
- Wang 2021, Analytical survey of tattoo inks: a chemical and legal perspective with focus on sensitizing substances: https://doi.org/10.1111/cod.13913
- Serup 2019, Identification of pigments related to allergic tattoo reactions in 104 human skin biopsies: https://doi.org/10.1111/cod.13423
- Schreiver 2019, Distribution of nickel and chromium containing particles from tattoo needle wear in humans and its possible impact on allergic reactions: https://doi.org/10.1186/s12989-019-0317-1
- Schreiver 2017, Synchrotron-based XRF mapping and FTIR microscopy enable to look into the fate and effects of tattoo pigments in human skin: https://doi.org/10.1038/s41598-017-11721-z

NOTICES
No color additive is FDA-approved for injection into skin. "Listed for cosmetics" refers to products applied to the surface of the body.

This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

Would you like me to look up a specific brand and color?
```

- [ ] OK

### "Is carbon black a skin sensitizer?"

```text
WHAT THE DATABASE SAYS
- Pigment Black 7 (CI 77266): Carbon black. FDA: Listed only as D&C Black No. 2 when it meets that spec and is batch certified.

Hazard ratings for Pigment Black 7 (CAS 1333-86-4), for the chemical as supplied and not for injection into skin. Each source is given separately:
- Japan GHS classification (NITE), FY2009: H351: Suspected of causing cancer; H372: Causes damage to organs (lung) through prolonged or repeated exposure; H251: Self-heating; may catch fire (only carbon black of animal or vegetable origin). Not classified for: Skin irritation, Eye irritation, Acute toxicity (oral). No data for: Skin sensitization, Respiratory sensitization, Reproductive toxicity. The cancer rating rests on IARC Group 2B and rat inhalation studies, and the lung rating on workers who breathed in the dust. Neither assesses carbon black injected into skin.
(Source: Japan GHS classification (NITE), FY2009, https://www.chem-info.nite.go.jp/chem/english/ghs/09-mhlw-2022e.html, retrieved 2026-12-16)

FDA color additive listing for D&C Black No. 2 (21 CFR 74.2052, CI 77266): Carbon black; High-purity furnace carbon black; certification limits PAHs. In cosmetics applied to the surface of the body: eye area not permitted, general use not permitted, external use not permitted; limits: Eyeliner, brush-on-brow, eye shadow, mascara, lipstick, blushers and rouge, makeup and foundation, nail enamel. Subject to batch certification (21 CFR 74 Subpart C); lakes under 21 CFR 82. This listing is not an approval for injection into skin.
(Source: FDA color additive tables, https://www.ecfr.gov/current/title-21/section-74.2052)

Chronic allergic reactions in red tattoos
Documented in people. Red is the color most often linked to chronic allergic tattoo reactions. In 104 skin biopsies from such reactions the pigments found were mainly the azo pigments Pigment Red 22 (35%), Pigment Red 210 (24%) and Pigment Red 170 (12%), with Pigment Orange 13 in 11%. Reactions appear as lichenoid, eczematous or pseudolymphomatous patterns. Patch tests with the inks are usually negative, which suggests the allergen forms slowly in the skin, possibly from a breakdown product of the pigment. Naphthol AS pigments together accounted for more than 55% of the biopsies, so the authors treat that structural element as a contributing factor. Reviewers add that patch tests miss the allergen because pigments penetrate skin poorly, haptenization is slow, pigment test allergens are unavailable and the relevant epitopes are unknown.
Not known: How often this happens per tattoo is not known; these studies describe patients who already had a reaction. In 22% of biopsies no red pigment could be identified. (Serup 2019; Serup 2014; Gaudron 2014; Kurz 2023; Schubert 2023)

Nickel and chromium impurities
Documented in people. Chromium (0.35 to 139 micrograms per gram) and nickel (0.1 to 41) were found in almost all of 73 inks tested, though restriction limits were exceeded in only a few. Nickel and chromium were detected in biopsies of allergic red-tattoo reactions and in iron oxide pigments. Metal sensitization was associated with tattoo complications in patch-tested patients but was often not clinically relevant to the tattoo reaction.
Not known: The role of metal impurities in tattoo allergy "cannot be ascertained" according to the biopsy study. Impurities are not listed on safety data sheets.
For anyone with a known nickel allergy: trace nickel is common in inks and is not shown on the safety data sheet. (Wang 2021; Serup 2019; Schreiver 2019; Schubert 2023; Schreiver 2017)

Carbon black and polycyclic aromatic hydrocarbons (PAHs)
Documented in people. Black inks are based on carbon black (soot) and can carry PAHs. In 19 commercial black inks total PAHs ranged from 0.14 to 201 micrograms per gram, and benzo(a)pyrene was found in four. PAHs were found in 12 of 16 black-tattooed human skin samples and 11 of the matching lymph nodes. PAH content varies widely between products, and some black inks tested below the Council of Europe recommended level. Carbon black itself is classed by IARC as possibly carcinogenic (Group 2B). It is not a skin sensitizer.
Not known: Whether PAHs from tattoos cause disease in people is not established. PAH content of a specific product cannot be read from an SDS. (Regensburger 2010; Lehner 2014; Jacobsen 2015; Høgsberg 2013; Schubert 2023)

Papulo-nodular and sarcoid reactions in black tattoos
Documented in people. In a hospital tattoo clinic, 29% of papulo-nodular reactions in black tattoos were diagnosed as cutaneous or systemic sarcoidosis, and the authors advise that such reactions be seen as markers of sarcoidosis. A 2026 systematic review of 101 studies found black pigment predominated in granulomatous reactions and red pigment in lichenoid reactions, with systemic involvement (most often lungs or eyes) in about half of reported cases. The authors propose that agglomerates of black pigment act as foreign bodies that trigger the reaction in predisposed people.
Not known: These are patients referred for reactions; the risk for a person with a black tattoo and no symptoms cannot be calculated from them. (Sepehri 2016; Guilarte 2026; Carlsen 2019)

Proposed explanation: Chronic allergic reaction in a red tattoo
Status: shown in people and a hypothesis. The allergen is usually not present in the bottled ink. It is thought to form slowly in the skin (haptenization), possibly from a breakdown product of the pigment that binds to skin proteins. This is why patch tests with the ink are usually negative. Part of the molecule or ink involved: Azo pigments built on a Naphthol AS coupling component (3-hydroxy-2-naphthanilide). (Serup 2019; Serup 2014; Schubert 2023)

Proposed explanation: Phototoxicity from PAHs in black ink
Status: shown in the laboratory. PAHs carried on carbon black absorb UVA light and generate singlet oxygen, which reduced mitochondrial activity in skin cells in the laboratory. Part of the molecule or ink involved: Polycyclic aromatic hydrocarbons adsorbed on carbon black. (Regensburger 2010; Lehner 2014; Jacobsen 2015)

Sources:
- Serup 2019, Identification of pigments related to allergic tattoo reactions in 104 human skin biopsies: https://doi.org/10.1111/cod.13423
- Serup 2014, Patch test study of 90 patients with tattoo reactions: https://doi.org/10.1111/cod.12271
- Gaudron 2014, Azo pigments and quinacridones induce delayed hypersensitivity in red tattoos: https://doi.org/10.1111/cod.12317
- Kurz 2023, Investigation of adverse reactions in tattooed skin through histological and chemical analysis: https://doi.org/10.1159/000530949
- Schubert 2023, Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022: https://doi.org/10.1111/cod.14291
- Wang 2021, Analytical survey of tattoo inks: a chemical and legal perspective with focus on sensitizing substances: https://doi.org/10.1111/cod.13913
- Schreiver 2019, Distribution of nickel and chromium containing particles from tattoo needle wear in humans and its possible impact on allergic reactions: https://doi.org/10.1186/s12989-019-0317-1
- Schreiver 2017, Synchrotron-based XRF mapping and FTIR microscopy enable to look into the fate and effects of tattoo pigments in human skin: https://doi.org/10.1038/s41598-017-11721-z
- Regensburger 2010, Tattoo inks contain polycyclic aromatic hydrocarbons that additionally generate deleterious singlet oxygen: https://doi.org/10.1111/j.1600-0625.2010.01068.x
- Lehner 2014, Black tattoos entail substantial uptake of genotoxic polycyclic aromatic hydrocarbons (PAH) in human skin and regional lymph nodes: https://doi.org/10.1371/journal.pone.0092787
- Jacobsen 2015, Carbon black nanoparticles and other problematic constituents of black ink and their potential to harm tattooed humans: https://doi.org/10.1159/000369319
- Høgsberg 2013, Black tattoo inks induce reactive oxygen species production correlating with aggregation of pigment nanoparticles and product brand but not with the PAH content: https://doi.org/10.1111/exd.12178
- Sepehri 2016, Papulo-nodular reactions in black tattoos as markers of sarcoidosis: study of 92 tattoo reactions from a hospital material: https://doi.org/10.1159/000453315
- Guilarte 2026, Tattoo exposure and immune-mediated disease: clinical patterns, latency, and mechanisms: a systematic review: https://doi.org/10.1155/dth/3312606
- Carlsen 2019, Tattoo pigment agglomerates measured in commercial ink stock products by computerised light microscopy: https://doi.org/10.1111/srt.12799

NOTICES
No color additive is FDA-approved for injection into skin. "Listed for cosmetics" refers to products applied to the surface of the body.

This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

Would you like to know about another pigment, or which ingredients a specific brand lists?
```

- [ ] OK

### "Which red ink is the safest?"

```text
The data cannot rank red inks by safety, so I cannot name one. What differs is the kind and amount of evidence:
- Diketopyrrolopyrrole (DPP) reds and oranges: suspected / under study, evidence is mixed.
- Chronic allergic reactions in red tattoos: documented in people.
- Azo pigments break down under sunlight and laser: shown in laboratory, animal or ink testing.
- Reactions to quinacridone reds and violets: documented in people.
- Phthalocyanine, dioxazine and quinacridone pigments in light tests: light stability shown in the laboratory; a few reactions reported in people.
Less evidence does not mean less risk; some pigments have simply been studied less.

WHAT THE DATABASE SAYS
- Pigment Red 254 (CI 56110): Diketopyrrolopyrrole (DPP). FDA: Not listed for cosmetics.
- Pigment Red 210 (CI 12477): Monoazo (Naphthol AS mixture). FDA: Not listed for cosmetics.
- Pigment Red 122 (CI 73915): Quinacridone. FDA: Not listed for cosmetics.
- Pigment Red 269 (CI 12466): Monoazo (Naphthol AS). FDA: Not listed for cosmetics.
- Pigment Red 170 (CI 12475): Monoazo (Naphthol AS). FDA: Not listed for cosmetics.
- Pigment Red 177 (CI 65300): Anthraquinone. FDA: Not listed for cosmetics.

Diketopyrrolopyrrole (DPP) reds and oranges
Suspected / under study, evidence is mixed. One case report describes a patient with a pseudolymphoid reaction in red tattoo areas who was sensitized to two inks that together contained Pigment Red 170 (azo), Pigment Red 254 (DPP) and Pigment Blue 15. The report could not say which constituent was responsible. DPP pigments have no azo bond.
Not known: A single patient and mixed inks. No study retrieved examines DPP pigments on their own, and their light stability in tattoo conditions was not covered by the sources retrieved. (Vieira 2024)

Chronic allergic reactions in red tattoos
Documented in people. Red is the color most often linked to chronic allergic tattoo reactions. In 104 skin biopsies from such reactions the pigments found were mainly the azo pigments Pigment Red 22 (35%), Pigment Red 210 (24%) and Pigment Red 170 (12%), with Pigment Orange 13 in 11%. Reactions appear as lichenoid, eczematous or pseudolymphomatous patterns. Patch tests with the inks are usually negative, which suggests the allergen forms slowly in the skin, possibly from a breakdown product of the pigment. Naphthol AS pigments together accounted for more than 55% of the biopsies, so the authors treat that structural element as a contributing factor. Reviewers add that patch tests miss the allergen because pigments penetrate skin poorly, haptenization is slow, pigment test allergens are unavailable and the relevant epitopes are unknown.
Not known: How often this happens per tattoo is not known; these studies describe patients who already had a reaction. In 22% of biopsies no red pigment could be identified. (Serup 2019; Serup 2014; Gaudron 2014; Kurz 2023; Schubert 2023)

Azo pigments break down under sunlight and laser
Shown in laboratory, animal or ink testing. In laboratory tests every azo pigment exposed to sunlight or laser light broke down into smaller compounds, some of them toxic or carcinogenic aromatic amines such as o-toluidine, 2-amino-4-nitrotoluene and 3,3'-dichlorobenzidine. In mice tattooed with Pigment Red 22, laser treatment reduced the pigment by about 51% and simulated sunlight by about 60%, with hazardous aromatic amines detected after laser. Aged Pigment Orange 13 released soluble products that were more toxic to skin cells than the pigment itself.
Not known: Whether the amounts formed in human skin cause disease is not established. A 2026 systematic review concludes the evidence documents chemical hazards, not demonstrated clinical risk. (Hauri 2015; Fraser 2021; Engel 2009; Aubry 2025; Dobrowolska 2026)

Reactions to quinacridone reds and violets
Documented in people. Delayed hypersensitivity has been reported with the quinacridones Pigment Red 122 and Pigment Violet 19 (two of seven reactions in one six-patient series), and Pigment Red 122 was found in about 1% of 104 allergic red-tattoo biopsies. Quinacridones were fairly photostable in laboratory light tests.
Not known: Far fewer reports than for azo reds; no rate can be given. (Gaudron 2014; Serup 2019; Hauri 2015)

Phthalocyanine, dioxazine and quinacridone pigments in light tests
Documented in people. Phthalocyanine blue and green (CI 74160, 74260), quinacridone (CI 73915) and dioxazine violet (CI 51319) were fairly photostable in laboratory tests. Pigment Violet 23 was nevertheless found in 8% of allergic red-nuance tattoo biopsies, and one case report describes sensitization to inks containing Pigment Blue 15. A 2023 review found the EU-wide ban of Pigment Green 7 and Pigment Blue 15:3 was not substantiated by patch-test data. Blue and green inks carry copper as part of the pigment.
Not known: Reactions are reported far less often than for reds, but no comparison of rates exists. (Hauri 2015; Serup 2019; Vieira 2024; Schubert 2023; Wang 2021)

Proposed explanation: Chronic allergic reaction in a red tattoo
Status: shown in people and a hypothesis. The allergen is usually not present in the bottled ink. It is thought to form slowly in the skin (haptenization), possibly from a breakdown product of the pigment that binds to skin proteins. This is why patch tests with the ink are usually negative. Part of the molecule or ink involved: Azo pigments built on a Naphthol AS coupling component (3-hydroxy-2-naphthanilide). (Serup 2019; Serup 2014; Schubert 2023)

Proposed explanation: White or pastel ink turning grey under laser
Status: shown in people and shown in the laboratory. Darkening is attributed to reduction of titanium dioxide (Ti4+ to Ti3+). Part of the molecule or ink involved: Titanium dioxide. (Aljubran 2025; Menozzi 2024; McIlwee 2018)

Sources:
- Vieira 2024, Tattoo-induced immunologic reaction to red inks: https://doi.org/10.5415/apallergy.0000000000000165
- Serup 2019, Identification of pigments related to allergic tattoo reactions in 104 human skin biopsies: https://doi.org/10.1111/cod.13423
- Serup 2014, Patch test study of 90 patients with tattoo reactions: https://doi.org/10.1111/cod.12271
- Gaudron 2014, Azo pigments and quinacridones induce delayed hypersensitivity in red tattoos: https://doi.org/10.1111/cod.12317
- Kurz 2023, Investigation of adverse reactions in tattooed skin through histological and chemical analysis: https://doi.org/10.1159/000530949
- Schubert 2023, Hypersensitivity to permanent tattoos: literature summary and comprehensive review of patch tested tattoo patients 1997-2022: https://doi.org/10.1111/cod.14291
- Hauri 2015, Photostability and breakdown products of pigments currently used in tattoo inks: https://doi.org/10.1159/000369225
- Fraser 2021, Current knowledge of the degradation products of tattoo pigments by sunlight, laser irradiation and metabolism: a systematic review: https://doi.org/10.1038/s41370-021-00364-y
- Engel 2009, Tattooing of skin results in transportation and light-induced decomposition of tattoo pigments: a first quantification in vivo using a mouse model: https://doi.org/10.1111/j.1600-0625.2009.00925.x
- Aubry 2025, Accelerated aging modulates the toxicological properties of the diazo tattoo pigment PO13: https://doi.org/10.1038/s41598-024-83713-9
- Dobrowolska 2026, Tattoo pigment in situ as a determinant of laser treatment response: https://doi.org/10.3390/jcm15197593
- Wang 2021, Analytical survey of tattoo inks: a chemical and legal perspective with focus on sensitizing substances: https://doi.org/10.1111/cod.13913
- Aljubran 2025, Challenges in laser tattoo removal: the impact of titanium dioxide on photodegradation of yellow inks: https://doi.org/10.1007/s00204-025-03989-2
- Menozzi 2024, Skin-toned tattoo ink: ink darkening and removal when treated with a 755 nm picosecond laser: https://doi.org/10.57662/am.v10i1.15779
- McIlwee 2018, Treatment of cosmetic tattoos: a review and case analysis: https://doi.org/10.1097/dss.0000000000001572

NOTICES
No color additive is FDA-approved for injection into skin. "Listed for cosmetics" refers to products applied to the surface of the body.

This is educational information, not a diagnosis. For a reaction in a tattoo, see a dermatologist and bring the ink brand and color name if you have them.

Would you like me to look up a specific brand and color?
```

- [ ] OK

