const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const ts = require('typescript');

function loadUserMatches() {
  const source = fs.readFileSync('src/composables/userMatches.ts', 'utf8');
  const code = ts.transpile(source, { module: ts.ModuleKind.CommonJS });
  const exports = {};

  vm.runInNewContext(code, { exports });
  return exports;
}

function match(id, game, year, results, createdAt = `202${id}-01-01`) {
  return {
    id,
    game,
    game_name: `Game ${game}`,
    season_year: year,
    created_at: createdAt,
    results,
  };
}

function result(id, profile, position, points = null) {
  return {
    id,
    player_profile: profile,
    player_profile_name: `Player ${profile}`,
    position,
    points,
  };
}

const matches = [
  match(1, 10, 2024, [result(1, 1, 1, 50), result(2, 2, 2, 40)]),
  match(2, 20, 2025, [result(3, 1, null), result(4, 3, null)]),
  match(3, 10, 2025, [result(5, 1, 2), result(6, 2, 1)]),
  match(4, 99, undefined, [result(7, 1, null)]),
  match(5, 10, 2025, [result(8, 2, 1)]),
  match(6, 20, 2024, undefined),
  match(7, 20, 2025, [result(9, 1, 3), result(10, 2, 3)]),
];

test('player history shows every match with the player, including solo and unranked results', () => {
  const { getPlayerMatchHistory } = loadUserMatches();
  const history = getPlayerMatchHistory(matches, 1);

  assert.deepEqual(
    Array.from(history, ({ selectedGame }) => selectedGame.id),
    [7, 4, 3, 2, 1]
  );
});

test('filter options come from full history and filters can be combined', () => {
  const {
    filterPlayerMatches,
    getPlayerMatchFilterOptions,
    getPlayerMatchHistory,
  } = loadUserMatches();
  const history = getPlayerMatchHistory(matches, 1);
  const options = getPlayerMatchFilterOptions(history, 1);

  assert.deepEqual(Array.from(options.opponents, ({ id }) => id), [2, 3]);
  assert.deepEqual(Array.from(options.games, ({ id }) => id), [10, 20, 99]);
  assert.deepEqual(Array.from(options.years), [2025, 2024]);
  assert.deepEqual(
    Array.from(
      filterPlayerMatches(history, { opponentId: 2 }),
      ({ selectedGame }) => selectedGame.id
    ),
    [7, 3, 1]
  );
  assert.deepEqual(
    Array.from(
      filterPlayerMatches(history, { gameId: 10 }),
      ({ selectedGame }) => selectedGame.id
    ),
    [3, 1]
  );
  assert.deepEqual(
    Array.from(
      filterPlayerMatches(history, { seasonYear: 2025 }),
      ({ selectedGame }) => selectedGame.id
    ),
    [7, 3, 2]
  );
  assert.deepEqual(
    Array.from(
      filterPlayerMatches(history, {
        opponentId: 2,
        gameId: 10,
        seasonYear: 2025,
      }),
      ({ selectedGame }) => selectedGame.id
    ),
    [3]
  );
});

test('head-to-head results include outcomes and safely handle unranked or absent opponents', () => {
  const { getHeadToHeadMatches, getPlayerMatchHistory } = loadUserMatches();
  const history = getPlayerMatchHistory(matches, 1);
  const headToHead = getHeadToHeadMatches(history, 1, 2);

  assert.deepEqual(
    Array.from(headToHead, ({ selectedGame, outcome }) => [selectedGame.id, outcome]),
    [
      [7, 'tied'],
      [3, 'behind'],
      [1, 'ahead'],
    ]
  );
  assert.deepEqual(
    Array.from(getHeadToHeadMatches(history, 1, 3), ({ outcome }) => outcome),
    ['unranked']
  );
  assert.deepEqual(Array.from(getHeadToHeadMatches(history, 1, 4)), []);
});

test('empty player history and filters with no matches return empty arrays', () => {
  const { filterPlayerMatches, getPlayerMatchHistory } = loadUserMatches();
  const history = getPlayerMatchHistory(matches, 999);

  assert.deepEqual(Array.from(history), []);
  assert.deepEqual(
    Array.from(filterPlayerMatches(history, { seasonYear: 2020 })),
    []
  );
});