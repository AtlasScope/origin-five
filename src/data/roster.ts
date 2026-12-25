/**
 * The 24 plates in published order. Append only: shared links store positions in this list.
 * `home` is one point inside the native range on Kew's map, used to place the pin (tested).
 */
export type Plate = { id: string; name: string; latin: string; part: string; home: [lat: number, lon: number]; tint: string; benchmark?: true }

export const ROSTER: Plate[] = [
  { id: 'butterfly-pea', name: 'Butterfly pea', latin: 'Clitoria ternatea', part: 'Flower', home: [-6.4, 35.8], tint: '#4b46b9' },
  { id: 'baobab', name: 'Baobab', latin: 'Adansonia digitata', part: 'Dry fruit pulp', home: [14.5, -14.6], tint: '#a88a48' },
  { id: 'finger-lime', name: 'Finger lime', latin: 'Citrus australasica', part: 'Juice vesicles', home: [-28.2, 152.8], tint: '#7f9c3a' },
  { id: 'black-carrot', name: 'Black carrot', latin: 'Daucus carota subsp. sativus', part: 'Root', home: [34.4, 68.6], tint: '#6a2c5a' },
  { id: 'sea-buckthorn', name: 'Sea buckthorn', latin: 'Hippophae rhamnoides', part: 'Berry', home: [47.4, 96.6], tint: '#e07f1c' },
  { id: 'cacao-pulp', name: 'Cacao pulp', latin: 'Theobroma cacao', part: 'White pulp around the seed', home: [-1.6, -77.6], tint: '#c4622d' },
  { id: 'purple-sweet-potato', name: 'Purple sweet potato', latin: 'Ipomoea batatas', part: 'Root', home: [15.4, -90.4], tint: '#7b41a1' },
  { id: 'tart-cherry', name: 'Tart cherry', latin: 'Prunus cerasus', part: 'Fruit', home: [43.6, 43.4], tint: '#c2263a', benchmark: true },
  { id: 'jagua', name: 'Jagua', latin: 'Genipa americana', part: 'Unripe fruit', home: [-3.6, -52.6], tint: '#34527f' },
  { id: 'grains-of-paradise', name: 'Grains of paradise', latin: 'Aframomum melegueta', part: 'Seed', home: [6.6, -1.6], tint: '#97502e' },
  { id: 'yerba-santa', name: 'Yerba santa', latin: 'Eriodictyon californicum', part: 'Leaf', home: [39.2, -122.6], tint: '#7f83ba' },
  { id: 'miracle-fruit', name: 'Miracle fruit', latin: 'Synsepalum dulcificum', part: 'Berry', home: [7.4, 4.6], tint: '#d02f2f' },
  { id: 'water-lentil', name: 'Water lentil', latin: 'Lemna minor', part: 'Whole plant', home: [51.4, 9.8], tint: '#5e9a3a' },
  { id: 'breadfruit', name: 'Breadfruit', latin: 'Artocarpus altilis', part: 'Fruit', home: [7.5, 134.6], tint: '#93a83f' },
  { id: 'canary-seed', name: 'Hairless canary seed', latin: 'Phalaris canariensis', part: 'Hulled grain', home: [31.6, -7.4], tint: '#c7a546' },
  { id: 'kokum', name: 'Kokum', latin: 'Garcinia indica', part: 'Fruit rind', home: [15.4, 74.4], tint: '#8a1f3c' },
  { id: 'gac', name: 'Gac', latin: 'Momordica cochinchinensis', part: 'Red aril', home: [20.6, 105.4], tint: '#e4512a' },
  { id: 'haskap', name: 'Haskap', latin: 'Lonicera caerulea', part: 'Berry', home: [43.4, 142.8], tint: '#41509c' },
  { id: 'roxburgh-rose', name: 'Roxburgh rose', latin: 'Rosa roxburghii', part: 'Hip', home: [27.2, 107.0], tint: '#dca21f' },
  { id: 'kakadu-plum', name: 'Kakadu plum', latin: 'Terminalia ferdinandiana', part: 'Fruit', home: [-13.6, 132.6], tint: '#a3b248' },
  { id: 'sansho', name: 'Sansho', latin: 'Zanthoxylum piperitum', part: 'Pericarp', home: [34.2, 135.6], tint: '#6f8f3a' },
  { id: 'waxflower', name: 'Geraldton wax', latin: 'Chamelaucium uncinatum', part: 'Leaf', home: [-28.7, 115.4], tint: '#c86a94' },
  { id: 'lucuma', name: 'Lucuma', latin: 'Lucuma bifera', part: 'Fruit', home: [-11.6, -75.2], tint: '#e09a2c' },
  { id: 'acerola', name: 'Acerola', latin: 'Malpighia emarginata', part: 'Fruit', home: [20.4, -88.8], tint: '#d8412f', benchmark: true },
]
export const IDS = ROSTER.map((p) => p.id)
export const BY_ID = Object.fromEntries(ROSTER.map((p, i) => [p.id, { ...p, no: i + 1 }])) as Record<string, Plate & { no: number }>
