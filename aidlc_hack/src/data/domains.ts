export interface Domain {
  id: string;
  name: string;
  icon: string;
  color: string;
  description: string;
}

export const domains: Domain[] = [
  { id: 'school', name: 'School', icon: '/icons/school.svg', color: '#7c3aed', description: 'Practice reading with classroom words, subjects, and everyday school topics.' },
  { id: 'art', name: 'Art', icon: '/icons/art.svg', color: '#ec4899', description: 'Get creative with colors, shapes, drawing techniques, and famous artworks.' },
  { id: 'music', name: 'Music', icon: '/icons/music.svg', color: '#06b6d4', description: 'Explore rhythms, instruments, songs, and the language of sound.' },
  { id: 'stories', name: 'Stories', icon: '/icons/stories.svg', color: '#8b5cf6', description: 'Dive into adventures, characters, and tales that spark your imagination.' },
  { id: 'animals', name: 'Animals', icon: '/icons/animals.svg', color: '#f59e0b', description: 'Learn about pets, wildlife, habitats, and creatures big and small.' },
  { id: 'sports', name: 'Sports', icon: '/icons/sports.svg', color: '#10b981', description: 'Read about games, teams, athletes, and staying active outdoors.' },
  { id: 'movies', name: 'Movies', icon: '/icons/movies.svg', color: '#f43f5e', description: 'Discover films, scenes, characters, and the magic of cinema.' },
  { id: 'travel', name: 'Travel', icon: '/icons/travel.svg', color: '#3b82f6', description: 'Explore places, cultures, journeys, and adventures around the world.' },
  { id: 'food', name: 'Food', icon: '/icons/food.svg', color: '#ef4444', description: 'Discover meals, recipes, ingredients, and tasty treats from everywhere.' },
  { id: 'games', name: 'Games', icon: '/icons/games.svg', color: '#a855f7', description: 'Level up with puzzles, challenges, strategy, and fun wordplay.' },
  { id: 'space', name: 'Space', icon: '/icons/space.svg', color: '#6366f1', description: 'Journey through planets, stars, galaxies, and the mysteries beyond.' },
  { id: 'friends', name: 'Friends', icon: '/icons/friends.svg', color: '#d946ef', description: 'Practice with words about people, sharing, kindness, and having fun together.' }
];
