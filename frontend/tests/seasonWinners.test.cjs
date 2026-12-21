const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const ts = require('typescript');

const winnersComponentPath = 'src/components/season/SeasonWinners.vue';

function loadSeasonWinners(winnersData) {
  const component = fs.readFileSync(winnersComponentPath, 'utf8');
  const script = component.match(/<script setup lang="ts">([\s\S]*?)<\/script>/);
  assert.ok(script, 'SeasonWinners script setup should exist');

  const source = `${script[1]}\nexports.__test = {\n  loadWinners,\n  winners,\n  championWinner,\n  otherLeagueWinners,\n};`;
  const code = ts.transpile(source, { module: ts.ModuleKind.CommonJS });
  const exports = {};

  vm.runInNewContext(code, {
    exports,
    defineProps: () => ({ seasonId: 1 }),
    require(name) {
      if (name === 'vue') {
        return {
          computed: (getter) => ({ get value() { return getter(); } }),
          onMounted() {},
          ref: (value) => ({ value }),
          watch() {},
        };
      }
      if (name === 'src/services/seasonService') {
        return {
          fetchSeasonLeagueWinners: async () => ({ winners: winnersData }),
        };
      }
      if (name === 'src/composables/userProfileDisplay') {
        return {
          useUserProfileDisplay: () => ({
            isCurrentUser: () => false,
            resolveAvatarShape: () => undefined,
            resolveAvatarColor: () => undefined,
          }),
        };
      }
      if (
        name === 'components/season/LeagueLevel.vue' ||
        name === 'components/ui/UserAvatar.vue'
      ) {
        return {};
      }
      throw new Error(`Unexpected import: ${name}`);
    },
  });

  return exports.__test;
}

function winner(level, profileName, username = null) {
  return {
    league: { id: level, level },
    winner: {
      profile_id: level,
      profile_name: profileName,
      username,
    },
    league_points: level * 10,
  };
}

test('shows all four league champions, including a profile-only season champion', async () => {
  const component = loadSeasonWinners([
    winner(1, 'Guest Champion'),
    winner(2, 'Alice', 'alice'),
    winner(3, 'Bob', 'bob'),
    winner(4, 'Carol', 'carol'),
  ]);

  await component.loadWinners();

  assert.equal(component.winners.value.length, 4);
  assert.equal(component.championWinner.value.profileName, 'Guest Champion');
  assert.equal(component.championWinner.value.username, '');
  assert.equal(component.otherLeagueWinners.value.length, 3);

  const template = fs.readFileSync(winnersComponentPath, 'utf8');
  assert.match(template, /:navigation-name="championWinner\.username"/);
  assert.match(template, /:navigation-name="item\.username"/);
});

test('ignores leagues without winner records but keeps profile-only winners', async () => {
  const component = loadSeasonWinners([
    { league: { id: 1, level: 1 }, winner: null, league_points: null },
    winner(2, 'Unaffiliated Player'),
  ]);

  await component.loadWinners();

  assert.equal(component.winners.value.length, 1);
  assert.equal(component.championWinner.value.profileName, 'Unaffiliated Player');
});

test('league card grid tracks do not stretch to fill excess vertical space', () => {
  const component = fs.readFileSync(
    'src/components/season/overview/SeasonLeagueCardsGrid.vue',
    'utf8'
  );

  assert.ok(
    /\.league-cards-grid\s*\{[^}]*align-content:\s*start;/s.test(component),
    'league grid should size rows to their contents'
  );
});