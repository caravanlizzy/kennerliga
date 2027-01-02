<template>
  <div class="user-matches-tab">
    <div v-if="loading" class="q-gutter-md">
      <q-skeleton type="rect" height="56px" class="rounded-borders" />
      <q-skeleton type="rect" height="120px" class="rounded-borders" />
    </div>

    <div v-else-if="matchups.length === 0" class="empty-state q-pa-xl text-center">
      <q-icon name="sports_kabaddi" size="40px" color="grey-5" />
      <div class="text-subtitle1 text-weight-bold q-mt-sm">No match history yet</div>
      <div class="text-body2 text-grey-6">
        Completed matches with this player will appear here.
      </div>
    </div>

    <template v-else>
      <div class="row q-col-gutter-sm q-mb-md">
        <div class="col-12 col-sm-4">
          <q-select
            v-model="selectedOpponentId"
            :options="opponents"
            option-label="name"
            option-value="id"
            emit-value
            map-options
            clearable
            dense
            outlined
            label="Filter by opponent"
            placeholder="Choose a player"
            color="primary"
            class="opponent-select"
          >
            <template #prepend>
              <q-icon name="person_search" />
            </template>
          </q-select>
        </div>
        <div class="col-12 col-sm-4">
          <q-select
            v-model="selectedGameId"
            :options="games"
            option-label="name"
            option-value="id"
            emit-value
            map-options
            clearable
            dense
            outlined
            label="Filter by game"
            color="primary"
          >
            <template #prepend>
              <q-icon name="sports_esports" />
            </template>
          </q-select>
        </div>
        <div class="col-12 col-sm-4">
          <q-select
            v-model="selectedYear"
            :options="yearOptions"
            emit-value
            map-options
            clearable
            dense
            outlined
            label="Filter by year"
            color="primary"
          >
            <template #prepend>
              <q-icon name="event" />
            </template>
          </q-select>
        </div>
      </div>

      <div class="text-caption text-grey-6 q-mb-md">
        Showing {{ selectedOpponentId == null ? filteredHistory.length : filteredMatches.length }}
        of {{ matchups.length }} matches involving {{ profileName }}
      </div>

      <template v-if="selectedOpponentId != null">
        <div class="text-h6 text-weight-bold q-mb-md">
          Head-to-head vs {{ selectedOpponentName }}
        </div>

        <div class="row q-col-gutter-sm q-mb-lg">
          <div
            v-for="stat in summaryStats"
            :key="stat.label"
            class="col-6 col-sm-3"
          >
            <q-card flat class="summary-card q-pa-md text-center">
              <div class="text-h5 text-weight-bolder" :class="stat.textClass">
                {{ stat.value }}
              </div>
              <div class="text-caption text-grey-6">{{ stat.label }}</div>
            </q-card>
          </div>
        </div>

        <div v-if="filteredMatches.length === 0" class="empty-state q-pa-lg text-center">
          No shared matches found with this opponent.
        </div>
        <q-card
          v-for="match in filteredMatches"
          :key="match.selectedGame.id"
          flat
          class="match-card q-mb-sm"
        >
          <q-card-section class="row items-center q-col-gutter-sm">
            <div class="col">
              <div class="text-subtitle1 text-weight-bold ellipsis">
                {{ match.selectedGame.game_name || `Game #${match.selectedGame.game}` }}
              </div>
              <div class="text-caption text-grey-6">
                {{ match.selectedGame.season_name || 'Season' }}
                <span v-if="match.selectedGame.league_level != null">
                  · League {{ match.selectedGame.league_level }}
                </span>
              </div>
            </div>
            <div class="col-auto">
              <q-badge
                :color="outcomeColor(match.outcome)"
                :text-color="outcomeTextColor(match.outcome)"
                class="q-px-sm q-py-xs"
              >
                {{ outcomeLabel(match.outcome) }}
              </q-badge>
            </div>
            <div class="col-12">
              <div class="row items-center justify-between q-gutter-sm">
                <div class="result-player">
                  <span class="text-caption text-grey-6">{{ profileName }}</span>
                  <div class="text-body2 text-weight-bold">
                    Place {{ match.playerResult.position ?? '—' }}
                    <span v-if="match.playerResult.points != null" class="text-grey-6">
                      · {{ match.playerResult.points }} pts
                    </span>
                  </div>
                </div>
                <q-icon name="compare_arrows" color="grey-5" />
                <div class="result-player text-right">
                  <span class="text-caption text-grey-6">{{ selectedOpponentName }}</span>
                  <div class="text-body2 text-weight-bold">
                    Place {{ match.opponentResult.position ?? '—' }}
                    <span v-if="match.opponentResult.points != null" class="text-grey-6">
                      · {{ match.opponentResult.points }} pts
                    </span>
                  </div>
                </div>
                <div class="col-auto">
                  <q-btn
                    flat
                    dense
                    no-caps
                    color="primary"
                    icon-right="arrow_forward"
                    label="Scoreboard"
                    :to="{
                      name: 'match-result-detail',
                      params: { id: match.selectedGame.id },
                    }"
                  />
                </div>
              </div>
            </div>
          </q-card-section>
        </q-card>
      </template>

      <template v-else>
        <div v-if="filteredHistory.length === 0" class="empty-state q-pa-lg text-center">
          No matches found with these filters.
        </div>
        <q-card
          v-for="match in filteredHistory"
          :key="match.selectedGame.id"
          flat
          class="match-card q-mb-sm"
        >
          <q-card-section>
            <div class="row items-center q-col-gutter-sm q-mb-sm">
              <div class="col">
                <div class="text-subtitle1 text-weight-bold ellipsis">
                  {{ match.selectedGame.game_name || `Game #${match.selectedGame.game}` }}
                </div>
                <div class="text-caption text-grey-6">
                  {{ match.selectedGame.season_name || 'Season' }}
                  <span v-if="match.selectedGame.season_year != null">
                    · {{ match.selectedGame.season_year }}
                  </span>
                  <span v-if="match.selectedGame.league_level != null">
                    · League {{ match.selectedGame.league_level }}
                  </span>
                </div>
              </div>
              <div class="col-auto">
                <q-btn
                  flat
                  dense
                  no-caps
                  color="primary"
                  icon-right="arrow_forward"
                  label="Scoreboard"
                  :to="{
                    name: 'match-result-detail',
                    params: { id: match.selectedGame.id },
                  }"
                />
              </div>
            </div>
            <div v-if="match.results.length" class="row q-col-gutter-sm">
              <div
                v-for="result in match.results"
                :key="result.id"
                class="col-12 col-sm-6"
              >
                <div class="result-player">
                  <span class="text-caption text-grey-6">
                    {{ result.player_profile_name || `Player #${result.player_profile}` }}
                    <span v-if="result.player_profile === profileId">(you)</span>
                  </span>
                  <div class="text-body2 text-weight-bold">
                    Place {{ result.position ?? '—' }}
                    <span v-if="result.points != null" class="text-grey-6">
                      · {{ result.points }} pts
                    </span>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="text-body2 text-grey-6">
              Results are not available for this match.
            </div>
          </q-card-section>
        </q-card>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import {
  filterPlayerMatches,
  getHeadToHeadMatches,
  getPlayerMatchFilterOptions,
  getPlayerMatchHistory,
  type TMatchOutcome,
  type TPlayerMatchFilters,
} from 'src/composables/userMatches';
import type { TSelectedGameDto } from 'src/types';

const props = defineProps<{
  matches: TSelectedGameDto[];
  profileId?: number;
  profileName: string;
  loading: boolean;
}>();

const selectedOpponentId = ref<number | null>(null);
const selectedGameId = ref<number | null>(null);
const selectedYear = ref<number | null>(null);

const matchups = computed(() =>
  getPlayerMatchHistory(props.matches, props.profileId)
);
const matchFilterOptions = computed(() =>
  getPlayerMatchFilterOptions(matchups.value, props.profileId ?? -1)
);
const opponents = computed(() => matchFilterOptions.value.opponents);
const games = computed(() => matchFilterOptions.value.games);
const yearOptions = computed(() =>
  matchFilterOptions.value.years.map((year) => ({ label: String(year), value: year }))
);
const selectedFilters = computed<TPlayerMatchFilters>(() => ({
  opponentId: selectedOpponentId.value,
  gameId: selectedGameId.value,
  seasonYear: selectedYear.value,
}));
const filteredHistory = computed(() =>
  filterPlayerMatches(matchups.value, selectedFilters.value)
);

const selectedOpponentName = computed(
  () =>
    opponents.value.find((opponent) => opponent.id === selectedOpponentId.value)
      ?.name ?? 'Opponent'
);

const filteredMatches = computed(() =>
  getHeadToHeadMatches(
    filteredHistory.value,
    props.profileId ?? -1,
    selectedOpponentId.value
  )
);

const summaryStats = computed(() => [
  {
    label: 'Matches',
    value: filteredMatches.value.length,
    textClass: 'text-primary',
  },
  {
    label: 'Ahead',
    value: filteredMatches.value.filter((match) => match.outcome === 'ahead').length,
    textClass: 'text-positive',
  },
  {
    label: 'Tied',
    value: filteredMatches.value.filter((match) => match.outcome === 'tied').length,
    textClass: 'text-grey-7',
  },
  {
    label: 'Behind',
    value: filteredMatches.value.filter((match) => match.outcome === 'behind').length,
    textClass: 'text-negative',
  },
]);

function outcomeLabel(outcome: TMatchOutcome): string {
  return {
    ahead: 'Finished ahead',
    tied: 'Tied place',
    behind: 'Finished behind',
    unranked: 'No places',
  }[outcome];
}

function outcomeColor(outcome: TMatchOutcome): string {
  return {
    ahead: 'green-1',
    tied: 'grey-3',
    behind: 'red-1',
    unranked: 'blue-grey-1',
  }[outcome];
}

function outcomeTextColor(outcome: TMatchOutcome): string {
  return {
    ahead: 'green-9',
    tied: 'grey-8',
    behind: 'red-9',
    unranked: 'blue-grey-8',
  }[outcome];
}
</script>

<style scoped lang="scss">
.empty-state {
  border: 1px dashed var(--kenner-border-color);
  border-radius: 12px;
  color: var(--kenner-text-color);
}

.summary-card,
.match-card {
  border: 1px solid var(--kenner-border-color);
  border-radius: 12px;
  background: var(--kenner-card-bg);
}

.result-player {
  min-width: 0;
}
</style>