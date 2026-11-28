<template>
  <q-card v-if="results.length > 0" flat class="match-results-card">
    <q-card-section
      v-if="displayGameName"
      class="q-py-sm q-px-md row items-center bg-grey-1"
    >
      <div class="text-subtitle1 text-weight-bold text-grey-9 ellipsis">
        {{ selectedGame.game_name }}
      </div>
      <q-space />
      <div class="row items-center q-gutter-xs">
        <q-badge
          v-if="matchWinConditionName"
          color="indigo-1"
          text-color="indigo-8"
          class="stat-badge elegant-badge"
        >
          <q-icon name="flag_circle" size="14px" class="q-mr-xs shrink-0" />
          <span class="ellipsis">{{ matchWinConditionName }}</span>
          <KennerTooltip>
            <span class="text-weight-bold">Win condition:</span>
            {{ matchWinConditionName }}
          </KennerTooltip>
        </q-badge>
        <q-badge rounded color="grey-3" text-color="grey-7" class="q-px-sm">
          {{ results.length }} players
        </q-badge>
        <q-btn
          v-if="gameLink"
          :href="gameLink"
          target="_blank"
          rel="noopener noreferrer"
          flat
          dense
          no-caps
          color="primary"
          icon="open_in_new"
          label="Game link"
        />
      </div>
    </q-card-section>

    <q-separator v-if="displayGameName" />

    <q-list class="q-py-none">
      <q-item
        v-for="result in results"
        :key="result.id"
        class="match-result-item"
        :class="rowClass(result)"
      >
        <!-- Rank / Position -->
        <q-item-section side class="q-pr-sm">
          <div
            class="rank-display column items-center justify-center"
            :class="rankClass(result.position)"
          >
            <span class="text-weight-bolder">{{ result.position ?? '-' }}</span>
          </div>
        </q-item-section>

        <!-- Name + optional note + tie-breaker + Stats -->
        <q-item-section>
          <div class="row items-center full-width wrap content-container">
            <div class="player-name-col">
              <div class="row items-center no-wrap">
                <q-icon
                  v-if="result.position != null && result.position <= 3"
                  :name="rankIcon(result.position)"
                  :color="rankColor(result.position)"
                  size="20px"
                  class="q-mr-xs shrink-0 podium-icon"
                />
                <span
                  class="text-subtitle2 text-weight-bold ellipsis name-text"
                >
                  {{ result.profile_name }}
                </span>
              </div>

              <div
                v-if="result.notes || result.decisive_tie_breaker"
                class="text-caption text-grey-6 row items-center wrap q-mt-xs note-line"
              >
                <template v-if="result.notes">
                  <q-icon name="notes" size="14px" class="q-mr-xs shrink-0" />
                  <span class="note-text">{{ result.notes }}</span>
                </template>
                <span
                  v-if="result.notes && result.decisive_tie_breaker"
                  class="q-mx-xs opacity-50 shrink-0"
                  >•</span
                >
                <template v-if="result.decisive_tie_breaker">
                  <q-icon name="balance" size="14px" class="q-mr-xs shrink-0" />
                  <span class="text-weight-medium text-grey-8 shrink-0"
                    >TB:</span
                  >
                  <span class="q-ml-xs text-grey-7 note-text"
                    >{{ result.decisive_tie_breaker }} ({{
                      result.tie_breaker_value
                    }})</span
                  >
                </template>
              </div>
            </div>

            <!-- Stats -->
            <div
              class="stats-col-new row items-center wrap justify-end q-gutter-sm"
            >
              <!-- Win Condition / Option badge -->
              <q-badge
                v-if="shouldShowWinCondition(result)"
                color="indigo-1"
                text-color="indigo-8"
                class="stat-badge elegant-badge"
              >
                <q-icon
                  name="flag_circle"
                  size="14px"
                  class="q-mr-xs shrink-0"
                />
                <span
                  class="ellipsis win-condition-text"
                  :title="
                    result.win_condition_option_name ||
                    result.win_condition_name
                  "
                >
                  {{
                    result.win_condition_option_name ||
                    result.win_condition_name
                  }}
                </span>
                <KennerTooltip v-if="result.win_condition_name">
                  <span class="text-weight-bold">Win condition:</span>
                  {{ result.win_condition_name
                  }}<template v-if="result.win_condition_option_name">
                    — {{ result.win_condition_option_name }}</template
                  >
                </KennerTooltip>
              </q-badge>

              <q-badge
                v-if="
                  result.points != null && selectedGame.has_points !== false
                "
                :color="
                  result.is_record
                    ? 'deep-orange-1'
                    : result.position === 1
                    ? 'amber-1'
                    : 'grey-2'
                "
                :text-color="
                  result.is_record
                    ? 'deep-orange-9'
                    : result.position === 1
                    ? 'amber-9'
                    : 'grey-8'
                "
                class="stat-badge elegant-badge"
                :class="{ 'record-badge-glow': result.is_record }"
              >
                <q-icon
                  :name="result.is_record ? 'local_fire_department' : 'stars'"
                  size="14px"
                  class="q-mr-xs"
                />
                <span class="text-weight-bold">{{ result.points }}</span>
                <span
                  v-if="result.is_record"
                  class="text-weight-bolder q-ml-xs text-uppercase"
                  style="font-size: 0.65rem"
                >
                  Record
                </span>
                <KennerTooltip v-if="result.is_record">
                  All-time record score for {{ selectedGame.game_name }}
                </KennerTooltip>
              </q-badge>

              <q-badge
                v-if="result.starting_position"
                color="grey-2"
                text-color="grey-7"
                class="stat-badge elegant-badge"
              >
                <q-icon name="start" size="14px" class="q-mr-xs" />
                {{ result.starting_position }}
              </q-badge>

              <q-badge
                v-if="result.starting_points != null"
                color="blue-grey-1"
                text-color="blue-grey-7"
                class="stat-badge elegant-badge"
              >
                <q-icon name="bolt" size="14px" class="q-mr-xs" />
                {{ result.starting_points }}
              </q-badge>

              <!-- Multiple Factions Displayed by Level -->
              <q-badge
                v-for="faction in result.factions"
                :key="faction.id"
                color="deep-purple-1"
                text-color="deep-purple-8"
                class="stat-badge elegant-badge"
              >
                <q-icon name="shield" size="14px" class="q-mr-xs shrink-0" />
                <span class="ellipsis max-faction-width" :title="faction.name">
                  {{ faction.name }}
                </span>
              </q-badge>
            </div>
          </div>
        </q-item-section>
      </q-item>
    </q-list>
  </q-card>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { storeToRefs } from 'pinia';
import { useLeagueStore } from 'stores/leagueStore';
import { useUserStore } from 'stores/userStore';
import KennerTooltip from 'components/base/KennerTooltip.vue';

import { TSelectedGameDto, TMatchResultDto } from 'src/types';

const props = withDefaults(
  defineProps<{
    selectedGame: TSelectedGameDto;
    displayGameName: boolean;
    matchResults?: Record<number, TMatchResultDto[]>; // optional
  }>(),
  {
    displayGameName: true,
    matchResults: undefined,
  }
);

const { user } = storeToRefs(useUserStore());

const leagueStore = computed(() => {
  const leagueId = user.value?.myCurrentLeagueId;
  return leagueId != null ? useLeagueStore(leagueId)() : null;
});

const rawResults = computed(() => {
  let src: TMatchResultDto[] = [];

  if (props.matchResults) {
    src = Object.values(props.matchResults)
      .flat()
      .filter((r) => r.selected_game === props.selectedGame.id);
  } else if (
    props.selectedGame.results &&
    props.selectedGame.results.length > 0
  ) {
    src = props.selectedGame.results;
  } else {
    src =
      (leagueStore.value?.matchResultsBySelectedGame?.[
        props.selectedGame.id
      ] as TMatchResultDto[]) ?? [];
  }

  return src.map((r) => ({
    id: r.id,
    profile_name: r.player_profile_name,
    points: r.points ?? null,
    is_record: r.is_record ?? false,
    position: r.position ?? null,
    notes: r.notes ?? null,
    starting_position: r.starting_position ?? null,
    starting_points: r.starting_points ?? null,
    tie_breaker_value: r.tie_breaker_value ?? null,
    decisive_tie_breaker: r.decisive_tie_breaker?.name ?? null,
    win_condition_name: r.win_condition?.name ?? null,
    win_condition_option_name: r.win_condition_option?.name ?? null,
    // The API returns 'factions' as a list of objects with id, name/faction_name, level
    factions: (r.factions ?? [])
      .slice()
      .map(
        (f: {
          id?: number;
          name?: string;
          faction_name?: string;
          level?: number;
        }) => ({
          id: f.id ?? 0,
          name: f.name || f.faction_name || '',
          level: f.level ?? 0,
        })
      )
      .sort((a, b) => (a.level ?? 0) - (b.level ?? 0)),
  }));
});

const matchWinConditionName = computed(() => {
  const item = rawResults.value.find((r) => r.win_condition_name);
  return item?.win_condition_name ?? null;
});

const gameLink = computed(() => {
  if (props.selectedGame.game_link) {
    return props.selectedGame.game_link;
  }
  let src: TMatchResultDto[] = [];
  if (props.matchResults) {
    src = Object.values(props.matchResults)
      .flat()
      .filter((r) => r.selected_game === props.selectedGame.id);
  } else if (
    props.selectedGame.results &&
    props.selectedGame.results.length > 0
  ) {
    src = props.selectedGame.results;
  } else {
    src =
      (leagueStore.value?.matchResultsBySelectedGame?.[
        props.selectedGame.id
      ] as TMatchResultDto[]) ?? [];
  }
  return src[0]?.game_link ?? null;
});

const results = computed(() => {
  const mapped = rawResults.value.slice();

  // Primary sort by position (which handles ties/shared places), secondary by points
  mapped.sort((a, b) => {
    if (a.position != null && b.position != null) {
      return a.position - b.position;
    }
    if (a.points != null && b.points != null) {
      return b.points - a.points;
    }
    return 0;
  });

  return mapped;
});

/** A row as produced by the `rawResults` mapping above. */
type ResultRow = ReturnType<typeof rawResults.value.at> extends infer R
  ? NonNullable<R>
  : never;

function shouldShowWinCondition(result: ResultRow) {
  if (result.win_condition_option_name) return true;
  if (!props.displayGameName && result.win_condition_name) {
    const lowerName = result.win_condition_name.toLowerCase().trim();
    return (
      lowerName !== 'points' &&
      lowerName !== 'victory points' &&
      lowerName !== 'score' &&
      lowerName !== 'point' &&
      lowerName !== 'punkte'
    );
  }
  return false;
}

function rankColor(position: number | null) {
  if (position === 1) return 'amber-7';
  if (position === 2) return 'blue-grey-5';
  if (position === 3) return 'brown-5';
  return 'grey-4';
}

function rankIcon(position: number | null) {
  if (position === 1) return 'emoji_events';
  if (position === 2) return 'workspace_premium';
  return 'military_tech';
}

function rankClass(position: number | null) {
  if (position === 1) return 'rank-1';
  if (position === 2) return 'rank-2';
  if (position === 3) return 'rank-3';
  return '';
}

function rowClass(result: ResultRow) {
  return {
    'is-first': result.position === 1,
    'is-podium': result.position != null && result.position <= 3,
    'is-record': result.is_record,
  };
}
</script>

<style scoped lang="scss">
.match-results-card {
  border-radius: 12px;
  overflow: hidden;
}

.match-result-item {
  padding: 8px 12px;
  border-radius: 10px;
  margin: 3px 6px;
  transition: all 0.2s ease;
  border: 1px solid transparent;
  border-top-color: var(--kenner-border-subtle);
  align-items: center;

  &:first-child {
    border-top-color: transparent;
  }

  &:hover {
    background: var(--kenner-surface-subtle);
    border-color: var(--kenner-border-color);
  }

  &.is-podium {
    margin-top: 4px;
    margin-bottom: 4px;
  }

  &.is-first {
    background: linear-gradient(
      to right,
      rgba(255, 193, 7, 0.05),
      rgba(255, 193, 7, 0.02)
    );
    border-color: rgba(255, 193, 7, 0.2);

    &:hover {
      background: linear-gradient(
        to right,
        rgba(255, 193, 7, 0.08),
        rgba(255, 193, 7, 0.04)
      );
      border-color: rgba(255, 193, 7, 0.3);
    }
  }

  &.is-record {
    background: linear-gradient(
      to right,
      rgba(249, 115, 22, 0.08),
      rgba(249, 115, 22, 0.02)
    );
    border-color: rgba(249, 115, 22, 0.28);

    &:hover {
      background: linear-gradient(
        to right,
        rgba(249, 115, 22, 0.12),
        rgba(249, 115, 22, 0.04)
      );
      border-color: rgba(249, 115, 22, 0.4);
    }
  }
}

.record-badge-glow {
  border: 1px solid rgba(249, 115, 22, 0.4) !important;
  box-shadow: 0 0 8px rgba(249, 115, 22, 0.15);
}

.rank-display {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: var(--kenner-surface-muted);
  color: var(--kenner-text-secondary);
  font-size: 0.9rem;

  &.rank-1 {
    background: #fff3bf;
    color: #f08c00;
    border: 1px solid #ffe066;

    .body--dark & {
      background: var(--kenner-gold-bg);
      color: var(--kenner-gold-text);
      border-color: var(--kenner-gold-border);
    }
  }
  &.rank-2 {
    background: var(--kenner-surface-muted);
    color: var(--kenner-text-secondary);
    border: 1px solid var(--kenner-surface-strong);
  }
  &.rank-3 {
    background: #fff4e6;
    color: #d9480f;
    border: 1px solid #ffd8a8;

    .body--dark & {
      background: var(--kenner-bronze-bg);
      color: var(--kenner-bronze-text);
      border-color: var(--kenner-bronze-border);
    }
  }
}

.podium-icon {
  filter: drop-shadow(0 1px 2px rgba(0, 0, 0, 0.1));
}

.name-text {
  letter-spacing: -0.01em;
}

.elegant-badge {
  padding: 4px 10px;
  border-radius: 6px;
  font-weight: 500;
  height: 26px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
}

.content-container {
  gap: 8px;
  row-gap: 4px;
}

.player-name-col {
  flex: 0 1 auto;
  min-width: 0;
}

.stats-col-new {
  flex: 1 1 auto;
  min-width: 0;
  max-width: 100%;
  row-gap: 4px;
}

.note-line {
  min-width: 0;
  row-gap: 2px;
}

.note-text {
  min-width: 0;
  max-width: 100%;
  overflow-wrap: break-word;
  word-break: break-word;
}

.win-condition-text {
  min-width: 0;
  max-width: 160px;
}

.max-faction-width {
  min-width: 0;
  max-width: 100px;
}

.shrink-0 {
  flex-shrink: 0;
}

.opacity-50 {
  opacity: 0.5;
}

@media (max-width: 600px) {
  .player-name-col {
    flex-basis: 100%;
  }
  .stats-col-new {
    width: 100%;
    justify-content: flex-start !important;
  }
}
</style>
