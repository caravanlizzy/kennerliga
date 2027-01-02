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
      <div class="row items-center q-col-gutter-md q-mb-md">
        <div class="col-12 col-sm-7">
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
        <div class="col-12 col-sm text-caption text-grey-6">
          {{ matchups.length }} completed
          {{ matchups.length === 1 ? 'match' : 'matches' }} involving
          {{ profileName }}
        </div>
      </div>

      <div v-if="selectedOpponentId == null" class="empty-state q-pa-lg text-center">
        <q-icon name="filter_alt" size="32px" color="grey-5" />
        <div class="text-body1 text-weight-medium q-mt-sm">
          Choose an opponent to see the shared matches and head-to-head record.
        </div>
      </div>

      <template v-else>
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
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import type { TMatchResultDto, TSelectedGameDto } from 'src/types';

type TMatchOutcome = 'ahead' | 'tied' | 'behind' | 'unranked';
type TMatchup = {
  selectedGame: TSelectedGameDto;
  playerResult: TMatchResultDto;
  opponentResult: TMatchResultDto;
  outcome: TMatchOutcome;
};

const props = defineProps<{
  matches: TSelectedGameDto[];
  profileId?: number;
  profileName: string;
  loading: boolean;
}>();

const selectedOpponentId = ref<number | null>(null);

const matchups = computed(() => {
  if (!props.profileId) return [];

  return props.matches
    .map((selectedGame) => ({
      selectedGame,
      results: selectedGame.results ?? [],
    }))
    .filter(({ results }) =>
      results.some((result) => result.player_profile === props.profileId)
    )
    .sort((a, b) => {
      const dateDifference =
        new Date(b.selectedGame.created_at ?? 0).getTime() -
        new Date(a.selectedGame.created_at ?? 0).getTime();
      return dateDifference || b.selectedGame.id - a.selectedGame.id;
    });
});

const opponents = computed(() => {
  const players = new Map<number, string>();
  matchups.value.forEach(({ results }) => {
    results.forEach((result) => {
      if (result.player_profile !== props.profileId) {
        players.set(
          result.player_profile,
          result.player_profile_name || `Player #${result.player_profile}`
        );
      }
    });
  });

  return [...players.entries()]
    .map(([id, name]) => ({ id, name }))
    .sort((a, b) => a.name.localeCompare(b.name));
});

const selectedOpponentName = computed(
  () =>
    opponents.value.find((opponent) => opponent.id === selectedOpponentId.value)
      ?.name ?? 'Opponent'
);

const filteredMatches = computed<TMatchup[]>(() => {
  if (selectedOpponentId.value == null) return [];

  return matchups.value.flatMap(({ selectedGame, results }) => {
    const playerResult = results.find(
      (result) => result.player_profile === props.profileId
    );
    const opponentResult = results.find(
      (result) => result.player_profile === selectedOpponentId.value
    );
    if (!playerResult || !opponentResult) return [];

    let outcome: TMatchOutcome = 'unranked';
    if (playerResult.position != null && opponentResult.position != null) {
      outcome =
        playerResult.position === opponentResult.position
          ? 'tied'
          : playerResult.position < opponentResult.position
          ? 'ahead'
          : 'behind';
    }

    return [{ selectedGame, playerResult, opponentResult, outcome }];
  });
});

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