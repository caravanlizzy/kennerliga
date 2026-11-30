<template>
  <div class="user-games-tab">
    <!-- Game Records Highlight -->
    <div v-if="records && records.length > 0" class="q-mb-xl">
      <div class="row items-center q-mb-md">
        <q-icon
          name="local_fire_department"
          color="deep-orange-6"
          size="24px"
          class="q-mr-sm"
        />
        <div class="text-h5 text-weight-bolder text-heading tracking-tighter">
          Game Records
        </div>
        <q-space />
        <div
          class="text-caption text-grey-6 text-uppercase text-weight-bold letter-spacing-1"
        >
          All-time High Scores
        </div>
      </div>
      <div class="row q-col-gutter-md">
        <div
          v-for="record in records"
          :key="'record-' + record.game_id"
          class="col-12 col-sm-6 col-md-4"
        >
          <q-card
            flat
            class="record-game-card relative-position overflow-hidden"
            :class="{ 'cursor-pointer': record.game_id }"
            @click="onRecordClick(record)"
          >
            <div
              class="record-badge absolute-top-left q-pa-sm text-weight-bolder shadow-2 row items-center"
            >
              <q-icon
                name="local_fire_department"
                size="14px"
                class="q-mr-xs"
              />
              RECORD
            </div>
            <q-card-section class="q-pt-xl q-pb-md text-center">
              <div
                class="text-subtitle1 text-weight-bolder text-heading ellipsis q-mb-xs"
              >
                {{ record.game_name }}
              </div>
              <div
                v-if="record.platform"
                class="text-caption text-grey-6 q-mb-xs"
              >
                {{ record.platform }}
              </div>
              <div class="row justify-center items-baseline q-mt-sm">
                <div class="text-h4 text-weight-bolder text-deep-orange-7">
                  {{ record.record_score }}
                </div>
                <div
                  class="text-caption text-grey-6 text-weight-bolder q-ml-xs"
                >
                  VP
                </div>
              </div>
            </q-card-section>
            <div class="card-footer-accent bg-deep-orange-6" />
          </q-card>
        </div>
      </div>
    </div>

    <!-- Top Games Highlight -->
    <div v-if="topGames.length > 0" class="q-mb-xl">
      <div class="row items-center q-mb-md">
        <q-icon name="stars" color="amber-8" size="24px" class="q-mr-sm" />
        <div class="text-h5 text-weight-bolder text-heading tracking-tighter">
          Hall of Fame
        </div>
        <q-space />
        <div
          class="text-caption text-grey-6 text-uppercase text-weight-bold letter-spacing-1"
        >
          Best Winrates
        </div>
      </div>
      <div class="row q-col-gutter-md">
        <div
          v-for="(game, idx) in topGames"
          :key="'top-' + game.name"
          class="col-12 col-sm-4"
        >
          <q-card
            flat
            class="top-game-card relative-position overflow-hidden"
            :class="`rank-${idx + 1}`"
          >
            <div
              class="rank-badge absolute-top-left q-pa-sm text-weight-bolder shadow-2"
            >
              <q-icon
                v-if="idx === 0"
                name="emoji_events"
                size="14px"
                class="q-mr-xs"
              />
              #{{ idx + 1 }}
            </div>
            <q-card-section class="q-pt-xl q-pb-md text-center">
              <div
                class="text-subtitle1 text-weight-bolder text-heading ellipsis q-mb-xs"
              >
                {{ game.name }}
              </div>
              <div class="row justify-center q-gutter-x-md q-mt-sm">
                <div class="column">
                  <div
                    class="text-h5 text-weight-bolder"
                    :class="idx === 0 ? 'text-positive' : 'text-grey-9'"
                  >
                    {{ game.winRate.toFixed(0) }}%
                  </div>
                  <div
                    class="text-caption text-grey-6 text-uppercase text-weight-bolder"
                    style="font-size: 0.55rem"
                  >
                    Winrate
                  </div>
                </div>
                <q-separator
                  vertical
                  class="q-my-xs opacity-30"
                  style="height: 30px"
                />
                <div class="column">
                  <div
                    class="text-h5 text-weight-bolder"
                    :class="idx === 0 ? 'text-primary' : 'text-grey-9'"
                  >
                    #{{ game.avgPos.toFixed(1) }}
                  </div>
                  <div
                    class="text-caption text-grey-6 text-uppercase text-weight-bolder"
                    style="font-size: 0.55rem"
                  >
                    Avg Pos
                  </div>
                </div>
              </div>
              <q-chip
                dense
                outline
                color="grey-4"
                text-color="grey-7"
                class="q-mt-md text-weight-bold"
                :class="{ 'cursor-pointer hover-scale': game.id || game.game_id }"
                style="font-size: 0.65rem"
                @click="onTopGameClick(game)"
              >
                {{ game.count }} {{ game.count === 1 ? 'PLAY' : 'TOTAL PLAYS' }}
                <KennerTooltip v-if="game.id || game.game_id">
                  View {{ profileName ? `${profileName}'s` : 'all' }} plays
                </KennerTooltip>
              </q-chip>
            </q-card-section>
            <div class="card-footer-accent" :class="`bg-rank-${idx + 1}`" />
          </q-card>
        </div>
      </div>
    </div>

    <!-- All Games Statistics -->
    <div>
      <div class="row items-center justify-between q-mb-md q-gutter-y-sm">
        <div class="row items-center">
          <q-icon
            name="grid_view"
            color="primary"
            size="24px"
            class="q-mr-sm"
          />
          <div class="text-h5 text-weight-bolder text-heading tracking-tighter">
            Games Library
          </div>
        </div>
        <div class="search-input-wrapper">
          <q-input
            :model-value="gameSearch"
            outlined
            dense
            rounded
            placeholder="Search your library..."
            class="search-input"
            @update:model-value="$emit('update:gameSearch', $event)"
          >
            <template #prepend>
              <q-icon name="search" size="xs" color="grey-5" />
            </template>
            <template v-if="gameSearch" #append>
              <q-icon
                name="close"
                size="xs"
                class="cursor-pointer"
                @click="$emit('update:gameSearch', '')"
              />
            </template>
          </q-input>
        </div>
      </div>

      <div
        v-if="filteredGameStats.length === 0"
        class="text-center q-pa-xl surface-card rounded-borders-12 empty-state-container"
      >
        <div class="column items-center">
          <q-icon name="search_off" size="64px" class="q-mb-md text-grey-3" />
          <div class="text-h6 text-weight-bold text-grey-8">
            No matching games
          </div>
          <div class="text-caption text-grey-6">
            Try adjusting your search terms
          </div>
          <KennerButton
            v-if="gameSearch"
            flat
            color="primary"
            label="Clear Search"
            class="q-mt-md"
            @click="$emit('update:gameSearch', '')"
          />
        </div>
      </div>

      <div v-else class="row q-col-gutter-md">
        <div
          v-for="game in filteredGameStats"
          :key="game.name"
          class="col-12 col-sm-6 col-md-4"
        >
          <UserGameCard
            :game="game"
            :record-score="recordsMap[game.name]"
            :profile-id="profileId"
            :profile-name="profileName"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { useRouter } from 'vue-router';
import KennerButton from 'components/base/KennerButton.vue';
import KennerTooltip from 'components/base/KennerTooltip.vue';
import UserGameCard from 'components/user/UserGameCard.vue';
import type { TPlayerGameStat, TPlayerGameRecord } from 'src/types';

const router = useRouter();

const props = defineProps<{
  topGames: TPlayerGameStat[];
  filteredGameStats: TPlayerGameStat[];
  gameSearch: string;
  records?: TPlayerGameRecord[];
  profileId?: number | null;
  profileName?: string;
}>();

defineEmits<{
  (e: 'update:gameSearch', value: string): void;
}>();

const recordsMap = computed(() => {
  const map: Record<string, number> = {};
  if (props.records) {
    for (const r of props.records) {
      map[r.game_name] = r.record_score;
    }
  }
  return map;
});

function onTopGameClick(game: TPlayerGameStat) {
  const gId = game.id ?? game.game_id;
  if (!gId) return;
  const query: Record<string, string> = { tab: 'matches', unify_related: 'true' };
  if (props.profileId != null) {
    query.player = String(props.profileId);
  } else if (props.profileName) {
    query.player = props.profileName;
  }
  void router.push({
    name: 'game-detail',
    params: { id: gId },
    query,
  });
}

function onRecordClick(record: TPlayerGameRecord) {
  if (!record.game_id) return;
  const query: Record<string, string> = { tab: 'matches', unify_related: 'true' };
  if (props.profileId != null) {
    query.player = String(props.profileId);
  } else if (props.profileName) {
    query.player = props.profileName;
  }
  void router.push({
    name: 'game-detail',
    params: { id: record.game_id },
    query,
  });
}
</script>

<style scoped lang="scss">
.tracking-tighter {
  letter-spacing: -1px;
}
.letter-spacing-1 {
  letter-spacing: 1px;
}

.record-game-card {
  border-radius: 12px;
  background: var(--kenner-card-bg);
  border: 1px solid var(--surface-border);

  .record-badge {
    border-bottom-right-radius: 12px;
    font-size: 0.75rem;
    padding: 6px 12px;
    z-index: 2;
    background: #ffedd5;
    color: #c2410c;
  }

  .body--dark & {
    .record-badge {
      background: rgba(234, 88, 12, 0.25);
      color: #fb923c;
    }
  }
}

.top-game-card {
  border-radius: 12px;
  background: var(--kenner-card-bg);
  border: 1px solid var(--surface-border);

  .rank-badge {
    border-bottom-right-radius: 12px;
    font-size: 0.8rem;
    padding: 6px 14px;
    z-index: 2;
    font-weight: 900;
  }
  // Shared gold/silver/bronze palette with the statistics page.
  &.rank-1 .rank-badge {
    background: #f6d365;
    color: #7a5b00;
  }
  &.rank-2 .rank-badge {
    background: #d7dde8;
    color: #4b5563;
  }
  &.rank-3 .rank-badge {
    background: #d6a77a;
    color: #6b3f16;
  }

  .body--dark & {
    &.rank-1 .rank-badge {
      background: var(--kenner-gold-bg);
      color: var(--kenner-gold-text);
    }
    &.rank-2 .rank-badge {
      background: var(--kenner-silver-bg);
      color: var(--kenner-silver-text);
    }
    &.rank-3 .rank-badge {
      background: var(--kenner-bronze-bg);
      color: var(--kenner-bronze-text);
    }
  }
}

.bg-rank-1 {
  background: #f6d365;
}
.bg-rank-2 {
  background: #d7dde8;
}
.bg-rank-3 {
  background: #d6a77a;
}

.card-footer-accent {
  height: 4px;
  width: 100%;
  position: absolute;
  bottom: 0;
}

.surface-card {
  background: var(--surface-bg) !important;
  border-color: var(--surface-border) !important;
  border-radius: 16px;
}

.empty-state-container {
  border: 2px dashed var(--divider);
  background: transparent !important;
}

.search-input-wrapper {
  min-width: 280px;
  @media (max-width: 599px) {
    width: 100%;
  }
}

.search-input {
  transition: all 0.3s ease;
  :deep(.q-field__control) {
    border-color: var(--surface-border) !important;
    background: var(--kenner-card-bg) !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    &:hover {
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
    }
    &.q-field__control--focused {
      box-shadow: 0 4px 12px rgba(25, 118, 210, 0.15); // approximation of primary
    }
  }
}

.text-heading {
  color: var(--text-heading) !important;
}
</style>
