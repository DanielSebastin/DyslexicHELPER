/**
 * Maps lesson title keywords to known working Unsplash photo IDs.
 * Falls back to a generic landscape if no keyword matches.
 *
 * When lesson titles change, this function picks the best matching image
 * based on keywords found in the title.
 */

const keywordToPhoto: Record<string, string> = {
  // Nature & outdoors
  park: 'photo-1501854140801-50d01698950b',
  nature: 'photo-1470071459604-3b5ec3a7fe05',
  ocean: 'photo-1507525428034-b723cf961d3e',
  mountain: 'photo-1464822759023-fed622ff2c3b',
  forest: 'photo-1448375240586-882707db888b',
  sky: 'photo-1534088568595-a066f410bcda',
  weather: 'photo-1534088568595-a066f410bcda',
  lake: 'photo-1439066615861-d1af74d74000',

  // Education & learning
  school: 'photo-1503676260728-1c00da094a0b',
  words: 'photo-1457369804613-52c61a468e7d',
  first: 'photo-1503676260728-1c00da094a0b',
  practice: 'photo-1456513080510-7bf3a84b82f8',
  daily: 'photo-1488521787991-ed7bbaae773c',
  home: 'photo-1513694203232-719a280e022f',

  // Science & tech
  science: 'photo-1462332420958-a05d1e002413',
  universe: 'photo-1462332420958-a05d1e002413',
  space: 'photo-1446776811953-b23d57bd21aa',
  future: 'photo-1451187580459-43490279c0fa',
  innovation: 'photo-1451187580459-43490279c0fa',
  technology: 'photo-1518770660439-4636190af475',

  // Culture & arts
  arts: 'photo-1511379938547-c1f69419868d',
  culture: 'photo-1533669955142-6a73332af4db',
  music: 'photo-1511379938547-c1f69419868d',
  mystery: 'photo-1532012197267-da84d127e765',
  discovery: 'photo-1532012197267-da84d127e765',
  stories: 'photo-1532012197267-da84d127e765',

  // People & community
  community: 'photo-1529156069898-49953e39b3ac',
  global: 'photo-1488646953014-85cb44e25828',
  perspectives: 'photo-1488646953014-85cb44e25828',
  friends: 'photo-1529156069898-49953e39b3ac',

  // Misc
  after: 'photo-1509062522246-3755977927d7',
  life: 'photo-1488521787991-ed7bbaae773c',
};

const fallbackPhoto = 'photo-1506744038136-46273834b3fb';

export function getLessonImage(title: string, width = 800, quality = 80): string {
  const words = title
    .toLowerCase()
    .replace(/[^a-z\s]/g, '')
    .split(/\s+/)
    .filter(w => w.length > 2);

  // Find first matching keyword
  for (const word of words) {
    if (keywordToPhoto[word]) {
      return `https://images.unsplash.com/${keywordToPhoto[word]}?w=${width}&auto=format&fit=crop&q=${quality}`;
    }
  }

  return `https://images.unsplash.com/${fallbackPhoto}?w=${width}&auto=format&fit=crop&q=${quality}`;
}
