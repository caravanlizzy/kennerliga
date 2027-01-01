<template>
  <ContentSection
    id="seasons"
    icon="military_tech"
    title="Seasons"
    class="col-12 full-height"
    color="primary"
    no-margin
  >
    <template #title>
      <div class="row items-center no-wrap q-gutter-x-sm">
        <span class="text-h5 text-weight-bold text-primary">Seasons</span>
        <div
          v-if="isLiveSeason || isRunningSeason"
          class="season-live-badge row items-center no-wrap q-gutter-x-xs"
        >
          <span class="status-dot" />
          <span class="live-text">Running</span>
        </div>
      </div>
    </template>

    <template #header-extra>
      <div
        class="row items-center justify-end q-gutter-x-sm q-gutter-y-xs q-ml-sm col flex-wrap"
      >
        <div :style="{ minWidth: isMobile ? '80px' : '110px' }">
          <KennerSelect
            :model-value="selectedSeasonYear"
            :options="seasonYearOptions"
            label="Year"
            emit-value
            map-options
            :disable="loading"
            @update:model-value="$emit('update:selectedSeasonYear', $event)"
          />
        </div>
        <div :style="{ minWidth: isMobile ? '80px' : '110px' }">
          <KennerSelect
            :model-value="selectedSeasonMonth"
            :options="seasonMonthOptions"
            label="Month"
            emit-value
            map-options
            :disable="loading"
            @update:model-value="$emit('update:selectedSeasonMonth', $event)"
          />
        </div>
        <KennerButton
          v-if="currentSeasonId && !isLiveSeason && !loading"
          outline
          color="positive"
          icon="today"
          :label="isMobile ? '' : 'Current'"
          :round="isMobile"
          :class="isMobile ? 'q-ml-xs' : 'q-ml-md'"
          aria-label="Jump to current season"
          @click="$emit('selectCurrentSeason')"
        >
          <KennerTooltip>Jump to current season</KennerTooltip>
        </KennerButton>
        <KennerButton
          v-if="selectedSeasonId && !loading"
          outline
          color="primary"
          icon="visibility"
          :label="isMobile ? '' : 'Overview'"
          :round="isMobile"
          :to="{ name: 'season-overview', params: { id: selectedSeasonId } }"
          :class="isMobile ? 'q-ml-xs' : 'q-ml-md'"
          aria-label="Season Overview"
        >
          <KennerTooltip v-if="isMobile">Season Overview</KennerTooltip>
        </KennerButton>
      </div>
    </template>

    <!-- Selected season context and progress -->
    <div
      v-if="selectedSeasonId && selectedSeasonLabel"
      class="season-header q-mb-md"
    >
      <div class="row items-center justify-between no-wrap q-gutter-x-sm">
        <div class="row items-center no-wrap q-gutter-x-sm">
          <q-icon name="calendar_month" color="primary" size="20px" />
          <span class="text-subtitle1 text-weight-bold">{{
            selectedSeasonLabel
          }}</span>
        </div>
        <div class="row items-center no-wrap">
          <KennerButton
            v-if="hasPreviousSeason"
            flat
            dense
            round
            size="sm"
            color="primary"
            icon="chevron_left"
            aria-label="Previous season"
            @click="homeSeasonStore.selectAdjacentSeason(-1)"
          >
            <KennerTooltip>Previous season</KennerTooltip>
          </KennerButton>
          <KennerButton
            v-if="hasNextSeason"
            flat
            dense
            round
            size="sm"
            color="primary"
            icon="chevron_right"
            aria-label="Next season"
            @click="homeSeasonStore.selectAdjacentSeason(1)"
          >
            <KennerTooltip>Next season</KennerTooltip>
          </KennerButton>
        </div>
      </div>
      <SeasonProgressBar
        v-if="isRunningSeason && selectedSeasonProgress"
        class="season-header__progress"
        :progress="selectedSeasonProgress"
        :status="selectedSeason?.status"
      />
    </div>

    <!--
      Stale-while-revalidate: as soon as we have a `selectedSeasonId`, keep
      rendering SeasonStandings — even if the store is currently `refreshing`
      in the background — so cached data stays visible during navigation.
      Only when we truly have nothing to show yet (first load, no cache) do we
      fall back to the loading spinner.
    -->
    <SeasonStandings
      v-if="selectedSeasonId"
      :seasonId="selectedSeasonId"
      class="col-12"
    />
    <div v-else-if="loading" class="flex flex-center q-pa-xl">
      <LoadingSpinner text="Loading seasons..." />
    </div>
  </ContentSection>
</template>

<script setup lang="ts">
defineOptions({ name: 'HomeSeasonSection' });
import { computed } from 'vue';
import { storeToRefs } from 'pinia';
import ContentSection from 'components/base/ContentSection.vue';
import KennerSelect from 'components/base/KennerSelect.vue';
import KennerButton from 'components/base/KennerButton.vue';
import KennerTooltip from 'components/base/KennerTooltip.vue';
import SeasonStandings from 'components/season/SeasonStandings.vue';
import SeasonProgressBar from 'components/season/SeasonProgressBar.vue';
import LoadingSpinner from 'components/base/LoadingSpinner.vue';
import { useResponsive } from 'src/composables/responsive';
import { useHomeSeasonStore } from 'stores/homeSeasonStore';

type SelectOption = { label: string | number; value: number };

const props = defineProps<{
  selectedSeasonYear: number | null;
  selectedSeasonMonth: number | null;
  selectedSeasonId: number | null;
  currentSeasonId?: number | null;
  seasonYearOptions: SelectOption[];
  seasonMonthOptions: SelectOption[];
  loading: boolean;
  // Non-blocking background refresh indicator. The section keeps rendering
  // cached data while this is true; consumers may optionally surface a subtle
  // hint in the header if they wish.
  refreshing?: boolean;
}>();

defineEmits<{
  (e: 'update:selectedSeasonYear', value: number | null): void;
  (e: 'update:selectedSeasonMonth', value: number | null): void;
  (e: 'selectCurrentSeason'): void;
}>();

const { isMobile } = useResponsive();
const homeSeasonStore = useHomeSeasonStore();
const {
  selectedSeason,
  selectedSeasonProgress,
  hasPreviousSeason,
  hasNextSeason,
} = storeToRefs(homeSeasonStore);

const selectedSeasonLabel = computed(() => {
  if (props.selectedSeasonYear == null || props.selectedSeasonMonth == null) {
    return '';
  }

  return new Intl.DateTimeFormat(undefined, {
    month: 'long',
    year: 'numeric',
  }).format(
    new Date(props.selectedSeasonYear, props.selectedSeasonMonth - 1, 1)
  );
});

const isRunningSeason = computed(
  () => selectedSeason.value?.status === 'RUNNING'
);

const isLiveSeason = computed(
  () =>
    props.currentSeasonId != null &&
    props.selectedSeasonId != null &&
    props.currentSeasonId === props.selectedSeasonId
);
</script>

<style scoped>
.season-header {
  padding: 12px 14px;
  border: 1px solid var(--kenner-border-subtle);
  border-radius: 12px;
  background: var(--kenner-surface-subtle, rgba(0, 0, 0, 0.025));
}

.season-header__progress {
  margin-top: 10px;
}

.season-live-badge {
  background: color-mix(in srgb, #15803d 14%, transparent);
  color: #15803d;
  font-size: 0.65rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  border-radius: 4px;
  padding: 2px 6px;
  border: none;
  line-height: 1.3;
}

.status-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background-color: currentColor;
  opacity: 0.9;
  display: inline-block;
}

body.body--dark .season-live-badge,
.body--dark .season-live-badge {
  background: color-mix(in srgb, #4ade80 22%, transparent);
  color: #4ade80;
  border: none;
}
</style>
