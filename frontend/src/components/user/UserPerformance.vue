<template>
  <q-card flat bordered class="rounded-borders overflow-hidden surface-card">
    <q-card-section
      class="surface-card-header text-weight-bold text-uppercase letter-spacing-1 q-py-sm row items-center justify-between"
    >
      <div class="row items-center q-gutter-x-sm">
        <q-icon name="insights" size="xs" />
        <div class="text-caption text-weight-bolder">Performance</div>
      </div>
      <div class="text-caption text-weight-bold opacity-60">
        {{ overallStats.total_games }} Games Total
      </div>
    </q-card-section>
    <q-card-section class="row items-center q-col-gutter-md q-pa-md">
      <div class="col-12 col-md-5">
        <div class="row q-col-gutter-sm">
          <div class="col-4">
            <q-card flat bordered class="column items-center q-pa-sm stat-tile">
              <div class="text-h5 text-weight-bolder text-heading">
                {{
                  (
                    (overallStats.wins / (overallStats.total_games || 1)) *
                    100
                  ).toFixed(0)
                }}<span class="text-caption text-weight-medium">%</span>
              </div>
              <div
                class="text-caption text-grey-6 text-uppercase text-weight-bolder letter-spacing-1 q-mt-xs"
                style="font-size: 0.65rem"
              >
                Win Rate
              </div>
            </q-card>
          </div>
          <div class="col-4">
            <q-card flat bordered class="column items-center q-pa-sm stat-tile">
              <div class="text-h5 text-weight-bolder text-heading">
                #{{ (overallStats.avg_pos || 0).toFixed(1) }}
              </div>
              <div
                class="text-caption text-grey-6 text-uppercase text-weight-bolder letter-spacing-1 q-mt-xs"
                style="font-size: 0.65rem"
              >
                Avg Pos
              </div>
            </q-card>
          </div>
          <div class="col-4">
            <q-card flat bordered class="column items-center q-pa-sm stat-tile">
              <div class="text-h5 text-weight-bolder text-heading">
                {{
                  elo?.rating !== undefined && elo?.rating !== null
                    ? Math.round(elo.rating)
                    : 1500
                }}
              </div>
              <div
                class="text-caption text-grey-6 text-uppercase text-weight-bolder letter-spacing-1 q-mt-xs"
                style="font-size: 0.65rem"
              >
                {{ elo?.rank ? `#${elo.rank} Elo` : 'Elo' }}
              </div>
            </q-card>
          </div>
        </div>
      </div>

      <div class="col-12 col-md-7">
        <div
          class="text-caption text-uppercase text-weight-bolder text-grey-6 q-mb-sm letter-spacing-1"
        >
          Rank Distribution
        </div>
        <div class="column q-gutter-y-xs">
          <div
            v-for="pos in [1, 2, 3, 4]"
            :key="pos"
            class="distribution-row row items-center q-col-gutter-sm q-py-xs"
          >
            <div class="col-2 text-weight-bold text-grey-7">
              {{ pos }}{{ getOrdinal(pos) }}
            </div>
            <div class="col">
              <q-linear-progress
                :value="
                  (overallStats.positions[pos] || 0) /
                  (overallStats.total_games || 1)
                "
                size="8px"
                :color="getPosColor(pos)"
                class="rounded-borders rank-progress-bar"
              />
            </div>
            <div class="col-3 text-right">
              <div class="text-weight-bolder" :class="getPosColorClass(pos)">
                {{ overallStats.positions[pos] || 0 }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </q-card-section>
  </q-card>
</template>

<script setup lang="ts">
import type { TUserEloData } from 'src/types';

defineProps<{
  overallStats: {
    total_games: number;
    wins: number;
    podiums: number;
    avg_pos: number;
    positions: Record<number, number>;
  };
  elo?: TUserEloData;
}>();

function getOrdinal(n: number) {
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return s[(v - 20) % 10] || s[v] || s[0];
}

function getPosColor(pos: number) {
  return pos === 1 ? 'primary' : 'blue-grey-4';
}

function getPosColorClass(pos: number) {
  return `text-${getPosColor(pos)}`;
}
</script>

<style scoped lang="scss">
.surface-card {
  background: var(--surface-bg) !important;
  border-color: var(--surface-border) !important;
  border-radius: 10px;
}

.surface-card-header {
  background: var(--surface-header-bg);
  color: var(--surface-header-text);
  border-bottom: 1px solid var(--divider);
}

.text-heading {
  color: var(--text-heading) !important;
}

.stat-tile {
  background: var(--stat-tile-bg, var(--kenner-surface-subtle));
  border: 1px solid var(--surface-border) !important;
  border-radius: 10px;
}

.distribution-row {
  transition: background 0.2s ease;
  border-radius: 4px;
  padding: 2px 4px;
  &:hover {
    background: var(--divider);
  }
}

.rank-progress-bar {
  :deep(.q-linear-progress__track) {
    background: var(--divider) !important;
    opacity: 1;
  }
}

.letter-spacing-1 {
  letter-spacing: 1px;
}
</style>
