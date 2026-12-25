import type { CriterionId, Status } from '../engine/types.ts'

/** The published anchors in shorter words, best first. tests/protocol.test.mjs keeps every number and gate in step with research/PROTOCOL.md. */
export const RULES: Record<CriterionId, { how: 'rated' | 'computed'; note: string; steps: [4 | 3 | 2 | 1 | 0, string][] }> = {
  function: { how: 'rated', note: 'What the ingredient does in this product: color, tartness, texture, flavor or a processing job.', steps: [
    [4, 'Does a job the base recipe cannot easily do otherwise, shown in this product type or written into its rules, at a practical level.'],
    [3, 'A clear job at a practical level, shown in a close model or a long-standing equivalent food.'],
    [2, 'Real but partial. Needs a partner, masking or a high dose.'],
    [1, 'Weak, decorative or redundant.'],
    [0, 'Works against this product.']] },
  stability: { how: 'rated', note: 'How much of the useful property is left after processing and storage.', steps: [
    [4, 'At least 80% kept under conditions as hard as this product.'],
    [3, '50 to 79% kept, or at least 80% under somewhat gentler conditions.'],
    [2, '20 to 49% kept, or shown only cold, dark or for a short time.'],
    [1, 'Under 20% kept.'],
    [0, 'Shown to fail.']] },
  handling: { how: 'rated', note: 'What a factory has to do to use it.', steps: [
    [4, 'Dissolves or disperses, comes in a standard format, needs no special step.'],
    [3, 'One ordinary adjustment.'],
    [2, 'Needs a stabilizer, milling or homogenizing, or leaves visible sediment.'],
    [1, 'A frozen chain, special equipment or a strong off-taste.'],
    [0, 'Unworkable.']] },
  delivery: { how: 'computed', note: 'The best measured nutrient in one serving, as a share of the FDA Daily Value. We use the lowest lot measured, never the best sample.', steps: [
    [4, '20% of a Daily Value or more.'], [3, '10 to 19%.'], [2, '5 to 9%.'], [1, '1 to 4%.'], [0, 'Under 1%.']] },
  human: { how: 'computed', note: 'Trials in people that tested this form of the ingredient. A trial of a different form earns one point at most.', steps: [
    [4, 'Three or more controlled trials, most of them favorable, at a dose that fits in two servings.'],
    [3, 'Two such trials.'],
    [2, 'One favorable controlled trial, or more with mixed results or a dose that does not fit.'],
    [1, 'Only uncontrolled, single-dose, very small or unfavorable studies.'],
    [0, 'We searched and found none.']] },
  supply: { how: 'computed', note: 'Whether a buyer could order it every year.', steps: [
    [4, 'A US-grown commodity, or grown in three or more countries, with at least 10,000 t a year published.'],
    [3, 'Farmed for sale in two or more countries, or at least 1,000 t a year in one.'],
    [2, 'Farmed or gathered for sale at small scale in one region.'],
    [1, 'Wild harvest only, or documented scarcity.'],
    [0, 'No commercial supply found.']] },
  open: { how: 'computed', note: 'How few of 466,727 US packaged foods already name it. The scale is logarithmic: the first ten labels cost about as much as the next ninety.', steps: [
    [4, 'No US label names it.'], [3, 'About 5 labels.'], [2, 'About 30.'], [1, 'About 180.'], [0, '1,000 or more.']] },
}

/** The food-use gate, in the order it is shown. */
export const GATES: { id: string; name: string; say: string; list: Status[] }[] = [
  { id: 'open', name: 'Open', say: 'A public US document covers this form in this kind of food. It can be recommended.', list: ['listed', 'no-questions', 'conventional'] },
  { id: 'held', name: 'Held', say: 'Something is missing: the wrong form, the wrong food, a notice that was dropped, or no document at all. It is scored and shown, and never recommended.', list: ['other-use', 'withdrawn', 'crop-only', 'none-found'] },
  { id: 'closed', name: 'Closed', say: 'A US authority has said no.', list: ['not-permitted'] },
]

export type Credit = { what: string; who: string; license: string; url: string }
/** Everything the site is built from that somebody else made. */
export const CREDITS: Credit[] = [
  { what: 'Native and introduced ranges', who: 'Govaerts R (ed.), World Checklist of Vascular Plants, version 16, Royal Botanic Gardens, Kew, 2026', license: 'CC BY 3.0', url: 'https://doi.org/10.34885/egs6-cp24' },
  { what: 'Region outlines', who: 'World Geographical Scheme for Recording Plant Distributions, second edition, Biodiversity Information Standards (TDWG)', license: 'Open standard', url: 'https://github.com/tdwg/wgsrpd' },
  { what: 'Collection points', who: 'Herbarium records from the GBIF network, limited to CC0 and CC BY 4.0 records', license: 'CC0 and CC BY 4.0', url: 'https://www.gbif.org/occurrence/search?basis_of_record=PRESERVED_SPECIMEN' },
  { what: 'Coastlines and lakes', who: 'Natural Earth, 1:50 million', license: 'Public domain', url: 'https://www.naturalearthdata.com/about/terms-of-use/' },
  { what: 'Land relief', who: 'Terrain Tiles on AWS, assembled by Mapzen. At this scale: SRTM and GMTED2010 courtesy of the U.S. Geological Survey, ETOPO1 from NOAA', license: 'Attribution', url: 'https://github.com/tilezen/joerd/blob/master/docs/attribution.md' },
  { what: 'US food labels', who: 'USDA FoodData Central, Branded Foods, release of October 29, 2026', license: 'Public domain (CC0)', url: 'https://fdc.nal.usda.gov/' },
  { what: 'US food rules', who: 'Electronic Code of Federal Regulations and FDA inventories', license: 'Public domain', url: 'https://www.ecfr.gov/current/title-21' },
  { what: 'Photograph of 14 butterfly pea drinks', who: 'Lakshan and others, 2019, Evidence-Based Complementary and Alternative Medicine, figure 7, cropped', license: 'CC BY 4.0', url: 'https://pmc.ncbi.nlm.nih.gov/articles/PMC6545798/#fig7' },
  { what: 'Small molecules', who: 'ChEBI, EMBL-EBI', license: 'CC BY 4.0', url: 'https://www.ebi.ac.uk/chebi/' },
  { what: 'Miraculin and RuBisCO', who: 'AlphaFold Protein Structure Database, entries P13087 and A9L9A4, Google DeepMind and EMBL-EBI', license: 'CC BY 4.0', url: 'https://alphafold.ebi.ac.uk/entry/P13087' },
  { what: 'Starch coil', who: 'Gessler K and others, 1999, entry 1C58, RCSB Protein Data Bank', license: 'CC0', url: 'https://www.rcsb.org/structure/1C58' },
  { what: 'Typefaces', who: 'Ibarra Real Nova by José María Ribagorda and Octavio Pardo. Archivo by Omnibus-Type', license: 'SIL Open Font License 1.1', url: 'https://openfontlicense.org/' },
]
