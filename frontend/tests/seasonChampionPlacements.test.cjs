const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const ts = require('typescript');

const componentPath = 'src/components/season/SeasonChampionPlacements.vue';
const formatterPath = 'src/composables/userProfileDisplay.ts';

function loadPointsFormatter() {
  const source = fs.readFileSync(formatterPath, 'utf8');
  const code = ts.transpile(
    `${source}\nexports.__test = useUserProfileDisplay;`,
    { module: ts.ModuleKind.CommonJS }
  );
  const exports = {};

  vm.runInNewContext(code, {
    exports,
    require(name) {
      if (name === 'vue') return { computed: (getter) => getter() };
      if (name === 'pinia') return { storeToRefs: () => ({ user: { value: null } }) };
      if (name === 'stores/userStore') return { useUserStore: () => ({}) };
      throw new Error(`Unexpected import: ${name}`);
    },
  });

  return exports.__test().formatPoints;
}

function loadPlacements(props = {}) {
  const component = fs.readFileSync(componentPath, 'utf8');
  const script = component.match(/<script setup lang="ts">([\s\S]*?)<\/script>/);
  assert.ok(script, 'SeasonChampionPlacements script setup should exist');

  const source = `${script[1]}\nexports.__test = {
    getRemainingPlacements,
    remainingPlacements,
  };`;
  const code = ts.transpile(source, { module: ts.ModuleKind.CommonJS });
  const exports = {};

  vm.runInNewContext(code, {
    exports,
    defineProps: () => props,
    require(name) {
      if (name === 'vue') {
        return {
          computed: (getter) => ({ get value() { return getter(); } }),
        };
      }
      if (name === 'components/ui/UserAvatar.vue') return {};
      if (name === 'src/composables/userProfileDisplay') {
        return { useUserProfileDisplay: () => ({ formatPoints: loadPointsFormatter() }) };
      }
      throw new Error(`Unexpected import: ${name}`);
    },
  });

  return exports.__test;
}

function standing(profileId, profileName, points, extra = {}) {
  return {
    player_profile_id: profileId,
    profile_name: profileName,
    total_league_points: String(points),
    total_wins: '0',
    games: {},
    ...extra,
  };
}

test('placements list follows the champion and retains points and unresolved ties', () => {
  const standings = [
    standing(1, 'Champion', 40),
    standing(2, 'Guest Player', 30, { unresolved_tie_group: 'tie-1' }),
    standing(3, 'alice', 20, { username: 'alice' }),
  ];
  const { getRemainingPlacements } = loadPlacements();
  const placements = getRemainingPlacements(standings, 1);

  assert.deepEqual(
    Array.from(placements, ({ position, player }) => [
      position,
      player.player_profile_id,
      player.profile_name,
      player.total_league_points,
      player.unresolved_tie_group ?? null,
    ]),
    [
      [2, 2, 'Guest Player', '30', 'tie-1'],
      [3, 3, 'alice', '20', null],
    ]
  );
});

test('missing standings or champion return unavailable; last-place champion has no remaining rows', () => {
  const { getRemainingPlacements } = loadPlacements();
  const standings = [standing(1, 'Champion', 10)];

  assert.equal(getRemainingPlacements(undefined, 1), null);
  assert.equal(getRemainingPlacements([], 1), null);
  assert.equal(getRemainingPlacements(standings, 2), null);
  assert.deepEqual(
    Array.from(getRemainingPlacements(standings, 1)),
    []
  );
});

test('shared points formatter removes trailing zeroes but retains fractional points', () => {
  const formatPoints = loadPointsFormatter();

  assert.equal(formatPoints('14.00'), '14');
  assert.equal(formatPoints('14.25'), '14.25');
  assert.equal(formatPoints('14.256'), '14.26');
});

test('placement rows are always visible in a compact box, navigate only with usernames, and flag ties', () => {
  const component = fs.readFileSync(componentPath, 'utf8');

  assert.match(component, /:navigation-name="placement\.player\.username \|\| undefined"/);
  assert.match(component, /label="Unresolved tie"/);
  assert.match(component, /formatPoints\(placement\.player\.total_league_points\)/);
  assert.match(component, /class="placements-list column q-gutter-y-xs"/);
  assert.match(component, /border:\s*1px solid var\(--kenner-border-color\)/);
  assert.doesNotMatch(component, /placements-heading|>\s*Other positions\s*</);
  assert.doesNotMatch(component, /q-btn|q-slide-transition|v-show|expanded|toggleExpanded/);
});