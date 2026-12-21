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
    defineProps: () => ({ seasonId: 1, standingsMap: {} }),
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
            formatPoints: (points) => {
              const value = Number(points);
              return value % 1 === 0 ? value.toFixed(0) : String(value);
            },
          }),
        };
      }
      if (
        name === 'components/season/LeagueLevel.vue' ||
        name === 'components/season/SeasonChampionPlacements.vue' ||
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

test('champions show always-visible standings summaries and formatted points', () => {
  const component = fs.readFileSync(winnersComponentPath, 'utf8');

  assert.equal((component.match(/<SeasonChampionPlacements/g) ?? []).length, 2);
  assert.match(component, /:standings="standingsMap\[championWinner\.leagueId\]\?\.standings"/);
  assert.match(component, /:standings="standingsMap\[item\.leagueId\]\?\.standings"/);
  assert.match(component, /formatPoints\(championWinner\.points\)/);
  assert.match(component, /formatPoints\(item\.points\)/);
  assert.doesNotMatch(component, /:league-id="(?:championWinner|item)\.leagueId"/);
});

test('league winners are emphasized above their placements with a small gap', () => {
  const component = fs.readFileSync(winnersComponentPath, 'utf8');

  assert.match(component, /size="32px"\s+border/);
  assert.match(component, /&__name\s*\{\s*font-size:\s*0\.9rem/);
  assert.match(component, /class="league-card__placements"/);
  assert.match(component, /&__placements\s*\{\s*margin-top:\s*4px/);
});

test('all-league overview defaults to standings and removes the cards view', () => {
  const page = fs.readFileSync('src/pages/season/SeasonOverviewPage.vue', 'utf8');

  assert.match(page, /const activeAllView = ref<AllViewMode>\('standings'\)/);
  assert.doesNotMatch(page, /SeasonLeagueCardsGrid|value:\s*'cards'/);
  assert.match(
    page,
    /if \(queryView === 'cards'\)\s*\{\s*activeAllView\.value = 'standings'/
  );
  assert.match(page, /value: 'picks'/);
  assert.match(page, /value: 'results'/);
});