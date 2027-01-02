<template>
  <div class="user-matches-tab">
    <div v-if="loading && !hasHistory && !error" class="q-gutter-md">
      <q-skeleton type="rect" height="56px" class="rounded-borders" />
      <q-skeleton type="rect" height="120px" class="rounded-borders" />
    </div>

    <div v-else-if="error && !hasHistory" class="empty-state q-pa-xl text-center">
      <q-icon name="cloud_off" size="40px" color="negative" />
      <div class="text-subtitle1 text-weight-bold q-mt-sm">Could not load match history</div>
      <div class="text-body2 text-grey-6">{{ error }}</div>
      <q-btn class="q-mt-md" color="primary" label="Retry" @click="$emit('retry')" />
    </div>

    <div v-else-if="!hasHistory" class="empty-state q-pa-xl text-center">
      <q-icon name="sports_kabaddi" size="40px" color="grey-5" />
      <div class="text-subtitle1 text-weight-bold q-mt-sm">No match history yet</div>
      <div class="text-body2 text-grey-6">
        Completed matches with this player will appear here.
      </div>
    </div>

    <template v-else>
      <div v-if="error" class="q-mb-md text-negative" role="alert">
        {{ error }}
        <q-btn flat dense color="primary" label="Retry" @click="$emit('retry')" />
      </div>
      <div class="row q-col-gutter-sm q-mb-md">
        <div class="col-12 col-sm-4">
          <q-select
            :model-value="filters.opponentId"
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
            @update:model-value="updateFilter('opponentId', $event)"
          >
            <template #prepend>
              <q-icon name="person_search" />
            </template>
          </q-select>
        </div>
        <div class="col-12 col-sm-4">
          <q-select
            :model-value="filters.gameId"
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
            @update:model-value="updateFilter('gameId', $event)"
          >
            <template #prepend>
              <q-icon name="sports_esports" />
            </template>
          </q-select>
        </div>
        <div class="col-12 col-sm-4">
          <q-select
            :model-value="filters.seasonYear"
            :options="yearOptions"
            emit-value
            map-options
            clearable
            dense
            outlined
            label="Filter by year"
            color="primary"
            @update:model-value="updateFilter('seasonYear', $event)"
          >
            <template #prepend>
              <q-icon name="event" />
            </template>
          </q-select>
        </div>
      </div>

      <div class="text-caption text-grey-6 q-mb-md">
        Showing {{ selectedOpponentId == null ? count : summary.matches }}
        {{ (selectedOpponentId == null ? count : summary.matches) === 1 ? 'match' : 'matches' }}
        involving {{ profileName }}
      </div>

      <div v-if="loading" class="text-caption text-grey-6 q-mb-sm">Loading matches…</div>

      <template v-if="filters.opponentId != null">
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
          <q-card-section class="match-card-section">
            <div class="row items-center q-col-gutter-sm q-mb-sm">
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

            <div class="match-results-row">
              <MatchResultBadge
                :result="match.playerResult"
                :profile-name="profileName"
                :is-current-user="true"
              />
              <q-icon name="compare_arrows" color="grey-5" class="vs-divider" />
              <MatchResultBadge
                :result="match.opponentResult"
                :profile-name="selectedOpponentName"
                :is-current-user="false"
              />
            </div>
          </q-card-section>
        </q-card>
      </template>

      <template v-else>
        <div v-if="matchups.length === 0 && !loading" class="empty-state q-pa-lg text-center">
          No matches found with these filters.
        </div>
        <q-card
          v-for="match in matchups"
          :key="match.selectedGame.id"
          flat
          class="match-card q-mb-sm"
        >
          <q-card-section class="match-card-section">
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
                  color="grey-8"
                  icon-right="arrow_forward"
                  label="Scoreboard"
                  :to="{
                    name: 'match-result-detail',
                    params: { id: match.selectedGame.id },
                  }"
                />
              </div>
            </div>
            <div v-if="match.results.length" class="match-results-row">
              <MatchResultBadge
                v-for="result in match.results"
                :key="result.id"
                :result="result"
                :profile-name="result.player_profile_name || `Player #${result.player_profile}`"
                :is-current-user="result.player_profile === profileId"
              />
            </div>
            <div v-else class="text-body2 text-grey-6 text-center q-py-sm">
              Results are not available for this match.
            </div>
          </q-card-section>
        </q-card>
      </template>

      <div v-if="hasMore" class="text-center q-mt-md">
        <q-btn
          outline
          color="grey-8"
          label="Load more matches"
          :loading="loading"
          :disable="loading"
          @click="$emit('load-more')"
        />
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import {
  getHeadToHeadMatches,
  getPlayerMatchHistory,
  type TPlayerMatchFilters,
} from 'src/composables/userMatches';
import type {
  TPlayerMatchHistoryFilters,
  TPlayerMatchHistoryGameDto,
  TPlayerMatchHistorySummary,
} from 'src/types';
import MatchResultBadge from './MatchResultBadge.vue';

const props = defineProps<{
  matches: TPlayerMatchHistoryGameDto[];
  profileId?: number;
  profileName: string;
  loading: boolean;
  error?: string | null;
  filters: TPlayerMatchFilters;
  filterOptions: TPlayerMatchHistoryFilters;
  summary: TPlayerMatchHistorySummary;
  count: number;
  hasMore: boolean;
}>();

const emit = defineEmits<{
  (event: 'filter-change', filters: TPlayerMatchFilters): void;
  (event: 'load-more'): void;
  (event: 'retry'): void;
}>();

const matchups = computed(() =>
  getPlayerMatchHistory(props.matches, props.profileId)
);
const opponents = computed(() => props.filterOptions.opponents);
const games = computed(() => props.filterOptions.games);
const yearOptions = computed(() =>
  props.filterOptions.years.map((year) => ({ label: String(year), value: year }))
);
const hasHistory = computed(() => props.filterOptions.games.length > 0);
const selectedOpponentId = computed(() => props.filters.opponentId);

const selectedOpponentName = computed(
  () =>
    opponents.value.find((opponent) => opponent.id === selectedOpponentId.value)
      ?.name ?? 'Opponent'
);

const filteredMatches = computed(() =>
  getHeadToHeadMatches(
    matchups.value,
    props.profileId ?? -1,
    props.filters.opponentId
  )
);

const summaryStats = computed(() => [
  {
    label: 'Matches',
    value: props.summary.matches,
    textClass: 'text-primary',
  },
  {
    label: 'Ahead',
    value: props.summary.ahead,
    textClass: 'text-positive',
  },
  {
    label: 'Tied',
    value: props.summary.tied,
    textClass: 'text-grey-7',
  },
  {
    label: 'Behind',
    value: props.summary.behind,
    textClass: 'text-negative',
  },
]);

function updateFilter(
  field: keyof TPlayerMatchFilters,
  value: number | null
) {
  const filters = { ...props.filters, [field]: value };
  emit('filter-change', filters);
}


<style scoped lang="scss">
.empty-state {
  border: 1px dashed var(--kenner-border-color);
  border-radius: 12px;
  color: var(--kenner-text-color);
}

.summary-card,
.match-card {
  border: 1px solid var(--kenner-border-color);
  border-radius: 10px;
  background: var(--kenner-card-bg);
}

.match-card-section {
  padding: 10px 14px;
}

.vs-divider {
  font-size: 16px;
  opacity: 0.5;
}

.match-results-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
</style>