<template>
  <div :class="{ 'live-action-feed--fit': fitToHeight }">
    <div v-if="loading" class="flex flex-center q-pa-md">
      <q-spinner-puff color="primary" size="2em" />
    </div>
    <div
      v-else-if="filteredEvents.length === 0"
      class="text-center q-pa-md text-grey-6 italic"
    >
      {{ emptyText }}
    </div>
    <div
      v-else
      ref="fitContent"
      :class="[
        compact ? 'q-pa-none' : 'q-pa-sm',
        { 'live-action-feed__content--fit': fitToHeight },
      ]"
    >
      <!-- League Filters -->
      <div
        v-if="!hideFilters && !leagueId && availableLeagues.length > 1"
        ref="fitFilters"
        class="row q-gutter-xs q-mb-md q-px-xs"
      >
        <q-chip
          clickable
          dense
          :outline="!isAllSelected"
          :color="isAllSelected ? 'primary' : 'grey-7'"
          text-color="white"
          size="sm"
          class="text-weight-bold"
          style="border-radius: 4px"
          @click="toggleAllLeagues"
        >
          All
        </q-chip>
        <q-chip
          v-for="lvl in availableLeagues"
          :key="lvl"
          clickable
          dense
          :outline="!selectedLeagues.has(lvl)"
          :color="selectedLeagues.has(lvl) ? 'primary' : 'grey-7'"
          text-color="white"
          size="sm"
          class="text-weight-bold"
          style="border-radius: 4px"
          @click="toggleLeagueFilter(lvl)"
        >
          L{{ lvl }}
        </q-chip>
      </div>

      <div
        ref="fitViewport"
        class="column live-action-feed__viewport"
        :class="{
          'live-action-feed__viewport--fit': fitToHeight,
          'live-action-feed__viewport--expanded': fitToHeight && showAll,
        }"
        :style="fitViewportStyle"
      >
        <template v-for="(event, index) in displayedEvents" :key="event.id">
          <div
            class="live-action-feed__entry"
            :class="
              compact
                ? 'q-py-xs q-px-none column justify-center'
                : 'q-py-md q-px-sm column justify-center'
            "
          >
            <div
              class="flex justify-between items-center text-grey-7"
              :class="compact ? 'q-mb-none' : 'q-mb-xs'"
              style="font-size: 0.65rem"
            >
              <span class="row items-center q-gutter-x-xs">
                <q-badge
                  v-if="!leagueId"
                  :color="getLeagueColor(Number(event.leagueLevel))"
                  class="text-weight-bold"
                  style="
                    font-size: 0.65rem;
                    border-radius: 4px;
                    padding: 2px 6px;
                  "
                >
                  L{{ event.leagueLevel }}
                </q-badge>

                <q-badge
                  :style="{
                    color: getColorHex(event),
                    backgroundColor: `color-mix(in srgb, ${getColorHex(
                      event
                    )} ${$q.dark.isActive ? '22%' : '14%'}, transparent)`,
                    fontSize: compact ? '0.6rem' : '0.65rem',
                    letterSpacing: '0.08em',
                    borderRadius: '4px',
                    fontWeight: '700',
                  }"
                  class="text-bold text-uppercase"
                  :class="compact ? 'q-px-xs q-py-none' : 'q-px-sm q-py-xs'"
                >
                  <q-icon
                    :name="getEventIcon(event)"
                    :size="compact ? '10px' : '12px'"
                    class="q-mr-xs"
                  />
                  {{ getEventDisplayType(event) }}
                </q-badge>
              </span>
              <span v-if="!hideTimestamp" style="opacity: 0.85">{{
                formatTime(event.timestamp)
              }}</span>
            </div>
            <div
              :class="compact ? 'q-mt-none text-grey-9' : 'q-mt-xs text-grey-9'"
              :style="{
                fontSize: compact ? '0.78rem' : '0.9rem',
                lineHeight: compact ? '1.3' : '1.45',
              }"
            >
              <span v-if="event.type === 'PICK'">
                <strong class="text-primary">{{
                  event.data.playerName
                }}</strong>
                picks
                <strong class="text-primary">{{ event.data.gameName }}</strong>
              </span>
              <span v-else-if="event.type === 'BAN'">
                <template v-if="!event.data.skippedBan && event.data.gameName">
                  <strong class="text-primary">{{
                    event.data.playerName
                  }}</strong>
                  bans
                  <strong class="text-primary">{{
                    event.data.gameName
                  }}</strong>
                </template>
                <template v-else>
                  <strong class="text-primary">{{
                    event.data.playerName
                  }}</strong>
                  skips their ban
                </template>
              </span>
              <span v-else-if="event.type === 'GAME_FINISHED'">
                <div class="row items-center no-wrap">
                  <div class="row items-center no-wrap ellipsis">
                    <strong class="text-primary">{{
                      event.data.winner
                    }}</strong>
                    <span class="q-mx-xs">wins</span>
                    <strong class="text-primary">{{
                      event.data.gameName
                    }}</strong>
                    <q-badge
                      v-if="event.data.has_record || event.data.is_record"
                      color="deep-orange-1"
                      text-color="deep-orange-9"
                      class="q-ml-xs text-weight-bolder shrink-0"
                      style="font-size: 0.65rem; padding: 2px 4px"
                    >
                      <q-icon
                        name="local_fire_department"
                        size="11px"
                        class="q-mr-xs"
                      />
                      RECORD
                    </q-badge>
                  </div>
                  <q-space />
                  <div
                    class="row items-center no-wrap q-gutter-x-xs shrink-0 q-ml-xs"
                    @click.stop
                  >
                    <KennerButton
                      v-if="getSelectedGameId(event)"
                      flat
                      dense
                      round
                      size="xs"
                      color="primary"
                      icon="visibility"
                      :to="{
                        name: 'match-result-detail',
                        params: { id: getSelectedGameId(event)! },
                      }"
                    >
                      <KennerTooltip>View match result</KennerTooltip>
                    </KennerButton>
                    <q-btn
                      v-if="event.data.gameLink"
                      :href="event.data.gameLink"
                      target="_blank"
                      rel="noopener noreferrer"
                      flat
                      dense
                      round
                      size="xs"
                      color="primary"
                      icon="open_in_new"
                    >
                      <KennerTooltip>Game link</KennerTooltip>
                    </q-btn>
                  </div>
                </div>
                <div
                  v-if="event.data.results"
                  :class="compact ? 'q-mt-xs q-pa-none' : 'q-mt-sm q-pa-xs'"
                  :style="{
                    borderLeft: '1px solid var(--kenner-border-subtle)',
                  }"
                >
                  <table
                    class="full-width"
                    style="border-collapse: collapse; font-size: 0.72rem"
                  >
                    <tbody>
                      <tr
                        v-for="(res, idx) in event.data.results"
                        :key="idx"
                        :style="{
                          borderBottom:
                            idx === event.data.results.length - 1
                              ? 'none'
                              : '1px dashed var(--kenner-border-subtle)',
                        }"
                      >
                        <td
                          class="q-pr-xs text-grey-6"
                          style="width: 18px; font-weight: 500"
                        >
                          {{ res.position || idx + 1 }}.
                        </td>
                        <td class="ellipsis" style="max-width: 120px">
                          <span
                            :class="{
                              'text-weight-bold text-deep-orange-9':
                                res.is_record,
                            }"
                          >
                            {{ res.playerName }}
                          </span>
                        </td>
                        <td
                          class="text-right q-pl-xs"
                          :class="
                            res.is_record
                              ? 'text-deep-orange-8 text-weight-bolder'
                              : 'text-grey-6'
                          "
                          v-if="res.points"
                        >
                          {{ res.points }} VP
                          <q-icon
                            v-if="res.is_record"
                            name="local_fire_department"
                            size="12px"
                            color="deep-orange-6"
                            class="q-ml-xs"
                          />
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </span>
              <span v-else-if="event.type === 'LEAGUE_RUNNING'">
                League {{ event.data.leagueLevel || event.leagueLevel }} is on!
                Games:
                <div
                  v-if="event.data.games && event.data.games.length"
                  :class="compact ? 'q-mt-xs q-pa-none' : 'q-mt-sm q-pa-xs'"
                  :style="{
                    borderLeft: '1px solid var(--kenner-border-subtle)',
                  }"
                >
                  <table
                    class="full-width"
                    style="border-collapse: collapse; font-size: 0.72rem"
                  >
                    <tbody>
                      <tr
                        v-for="(g, idx) in event.data.games"
                        :key="idx"
                        :style="{
                          borderBottom:
                            idx === event.data.games.length - 1
                              ? 'none'
                              : '1px dashed var(--kenner-border-subtle)',
                        }"
                      >
                        <td class="q-pr-xs text-grey-6" style="width: 18px">
                          {{ idx + 1 }}.
                        </td>
                        <td class="ellipsis" style="max-width: 120px">
                          <strong class="text-primary">{{ g.gameName }}</strong>
                          <span class="text-grey-6">
                            &mdash; {{ g.playerName }}</span
                          >
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </span>
              <span v-else-if="event.type === 'LEAGUE_FINISHED'">
                <template
                  v-if="event.data.winners && event.data.winners.length > 1"
                >
                  Decider game:
                  <strong class="text-primary">{{
                    event.data.winners?.join(' vs ')
                  }}</strong>
                </template>
                <template v-else>
                  League
                  {{ event.data.leagueLevel || event.leagueLevel }} finishes!
                  Winner:
                  <strong class="text-primary">{{
                    event.data.winners?.[0]
                  }}</strong>
                </template>
              </span>
              <span v-else-if="event.type === 'SEASON_FINISHED'">
                Season {{ event.data.seasonName }} finishes! Shout out to
                <strong class="text-primary">{{
                  event.data.seasonWinner
                }}</strong
                >!
              </span>
            </div>
          </div>
          <q-separator
            v-if="index < displayedEvents.length - 1"
            class="q-my-xs"
          />
        </template>
      </div>

      <!-- Progressive disclosure toggle -->
      <div v-if="showToggle" ref="fitToggle" class="text-center q-pt-sm">
        <KennerButton
          flat
          dense
          size="sm"
          color="primary"
          :icon="showAll ? 'expand_less' : 'expand_more'"
          :label="showAll ? 'Show less' : `Show more (${hiddenEventCount})`"
          @click="showAll = !showAll"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue';
import { useQuasar } from 'quasar';
import { leagueColors } from 'src/composables/leagueColors';
import { TLiveEvent, TLiveEventType } from 'src/types';
import { fetchLiveActionEvents } from 'src/services/seasonService';
import { useUpdateStore } from 'stores/updateStore';
import { useCachedResource } from 'src/composables/cachedResource';
import KennerButton from 'components/base/KennerButton.vue';
import KennerTooltip from 'components/base/KennerTooltip.vue';

interface Props {
  leagueId?: number;
  seasonId?: number;
  hideFilters?: boolean;
  hideTimestamp?: boolean;
  compact?: boolean;
  maxItems?: number;
  fitToHeight?: boolean;
  emptyText?: string;
}

const props = withDefaults(defineProps<Props>(), {
  leagueId: undefined,
  seasonId: undefined,
  hideFilters: false,
  hideTimestamp: false,
  compact: false,
  maxItems: undefined,
  fitToHeight: false,
  emptyText: 'No live actions yet.',
});

const $q = useQuasar();
const updateStore = useUpdateStore();
const { getLeagueColor } = leagueColors();
const showAll = ref(false);
const fitContent = ref<HTMLElement | null>(null);
const fitFilters = ref<HTMLElement | null>(null);
const fitViewport = ref<HTMLElement | null>(null);
const fitToggle = ref<HTMLElement | null>(null);
const fitHasMore = ref(false);
const fitVisibleCount = ref(0);
const fitListHeight = ref<number | null>(null);
let fitResizeObserver: ResizeObserver | null = null;
let fitAnimationFrame: number | null = null;

const fitViewportStyle = computed(() => {
  if (!props.fitToHeight || showAll.value || fitListHeight.value === null) {
    return undefined;
  }

  return {
    clipPath: `inset(0 0 calc(100% - ${fitListHeight.value}px) 0)`,
  };
});

const cacheKey = computed(() => {
  if (props.leagueId) return `live-action-league-${props.leagueId}`;
  if (props.seasonId) return `live-action-season-${props.seasonId}`;
  return 'live-action-feed';
});

// Stale-while-revalidate cache with a module-level `cacheKey`, so events
// survive component unmount/remount (e.g. navigating away and back). Without
// this, the local refs would be recreated on each mount and the feed would
// flash the blocking spinner every time.
const {
  data: eventsData,
  loading,
  load: loadEvents,
} = useCachedResource<'live', TLiveEvent[]>(
  () =>
    fetchLiveActionEvents({
      seasonId: props.seasonId,
      leagueId: props.leagueId,
    }),
  { cacheKey: cacheKey.value }
);
const events = computed<TLiveEvent[]>(() => eventsData.value ?? []);

const selectedLeagues = ref<Set<number | string>>(new Set());
let unsubscribe: (() => void) | null = null;

const availableLeagues = computed(() => {
  const lvls = events.value
    .map((e) => e.leagueLevel)
    .filter((lvl): lvl is number | string => lvl !== undefined);
  return Array.from(new Set(lvls)).sort((a, b) => Number(a) - Number(b));
});

const isAllSelected = computed(() => selectedLeagues.value.size === 0);

const filteredEvents = computed(() => {
  if (props.leagueId || isAllSelected.value) return events.value;
  return events.value.filter(
    (e) =>
      e.leagueLevel !== undefined && selectedLeagues.value.has(e.leagueLevel)
  );
});

const displayedEvents = computed(() => {
  if (props.fitToHeight) return filteredEvents.value;
  if (!props.maxItems || showAll.value) return filteredEvents.value;
  return filteredEvents.value.slice(0, props.maxItems);
});

const showToggle = computed(() => {
  if (props.fitToHeight) return showAll.value || fitHasMore.value;
  return !!props.maxItems && filteredEvents.value.length > props.maxItems;
});

const hiddenEventCount = computed(() => {
  if (props.fitToHeight) {
    return Math.max(0, filteredEvents.value.length - fitVisibleCount.value);
  }

  return Math.max(0, filteredEvents.value.length - (props.maxItems ?? 0));
});

async function updateFitLayout() {
  if (
    !props.fitToHeight ||
    loading.value ||
    !fitContent.value ||
    !fitViewport.value
  ) {
    fitHasMore.value = false;
    fitVisibleCount.value = filteredEvents.value.length;
    fitListHeight.value = null;
    return;
  }

  await nextTick();

  const content = fitContent.value;
  const viewport = fitViewport.value;
  const entries = Array.from(
    viewport.querySelectorAll<HTMLElement>('.live-action-feed__entry')
  );
  const viewportTop = viewport.getBoundingClientRect().top;
  const contentBottom = content.getBoundingClientRect().bottom;
  const paddingBottom =
    parseFloat(getComputedStyle(content).paddingBottom) || 0;
  const availableHeight = Math.max(
    0,
    contentBottom - paddingBottom - viewportTop
  );
  const lastEntry = entries[entries.length - 1];
  const needsToggle =
    !!lastEntry &&
    lastEntry.getBoundingClientRect().bottom >
      viewportTop + availableHeight + 0.5;

  if (fitHasMore.value !== needsToggle) {
    fitHasMore.value = needsToggle;
    await nextTick();
  }

  if (!needsToggle || showAll.value) {
    fitVisibleCount.value = entries.length;
    fitListHeight.value = null;
    return;
  }

  const toggleHeight = fitToggle.value?.getBoundingClientRect().height ?? 0;
  const visibleHeight = Math.max(0, availableHeight - toggleHeight);
  let visibleCount = 0;
  let listHeight = 0;

  for (const entry of entries) {
    const entryBottom = entry.getBoundingClientRect().bottom - viewportTop;
    if (entryBottom > visibleHeight + 0.5) break;
    visibleCount += 1;
    listHeight = entryBottom;
  }

  fitVisibleCount.value = visibleCount;
  fitListHeight.value = listHeight;
}

function scheduleFitUpdate() {
  if (!props.fitToHeight || typeof requestAnimationFrame === 'undefined')
    return;

  if (fitResizeObserver) {
    [
      fitContent.value,
      fitFilters.value,
      fitViewport.value,
      fitToggle.value,
    ].forEach((element) => {
      if (element) fitResizeObserver?.observe(element);
    });
  }

  if (fitAnimationFrame !== null) cancelAnimationFrame(fitAnimationFrame);
  fitAnimationFrame = requestAnimationFrame(() => {
    fitAnimationFrame = null;
    void updateFitLayout();
  });
}

watch(
  [() => props.fitToHeight, loading, filteredEvents, showAll],
  scheduleFitUpdate,
  { flush: 'post' }
);

function toggleLeagueFilter(lvl: number | string) {
  if (selectedLeagues.value.has(lvl)) {
    selectedLeagues.value.delete(lvl);
  } else {
    selectedLeagues.value.add(lvl);
  }

  // If all individual leagues are selected, automatically switch to "All" (empty set)
  if (selectedLeagues.value.size === availableLeagues.value.length) {
    selectedLeagues.value.clear();
  }
}

function toggleAllLeagues() {
  selectedLeagues.value.clear();
}

function fetchEvents() {
  // SWR is handled by `useCachedResource`: the blocking `loading` flag is
  // only true until the first payload; subsequent calls run in the
  // background so cached events stay on screen.
  void loadEvents('live');
}

watch(
  () => [props.leagueId, props.seasonId],
  () => {
    fetchEvents();
  }
);

function formatTime(timestamp: string) {
  const date = new Date(timestamp);
  const now = new Date();
  const diff = now.getTime() - date.getTime();

  if (diff < 60000) return 'Just now';
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;

  return date.toLocaleDateString([], { month: 'short', day: 'numeric' });
}

function getEventDisplayType(event: TLiveEvent) {
  const { type, data } = event;
  switch (type) {
    case 'PICK':
      return 'PICK';
    case 'BAN':
      return data?.skippedBan ? 'SKIP BAN' : 'BAN';
    case 'LEAGUE_RUNNING':
      return 'RUNNING';
    case 'GAME_FINISHED':
      return 'WIN';
    case 'LEAGUE_FINISHED':
      return data?.winners && data.winners.length > 1 ? 'DECIDER' : 'COMPLETE';
    case 'SEASON_FINISHED':
      return 'SEASON';
    default:
      return type ? type.replace('_', ' ') : '';
  }
}

onMounted(() => {
  if (props.fitToHeight && typeof ResizeObserver !== 'undefined') {
    fitResizeObserver = new ResizeObserver(() => scheduleFitUpdate());
  }

  fetchEvents();
  const unsubSeason = updateStore.subscribe('/season/', fetchEvents);
  const unsubLeague = updateStore.subscribe('/league/', fetchEvents);
  unsubscribe = () => {
    unsubSeason();
    unsubLeague();
  };

  scheduleFitUpdate();
});

onUnmounted(() => {
  if (unsubscribe) unsubscribe();
  fitResizeObserver?.disconnect();
  if (fitAnimationFrame !== null) cancelAnimationFrame(fitAnimationFrame);
});

// High-contrast variants so tinted badge text stays crisp and readable on dark surfaces
const darkColorHex: Partial<Record<TLiveEventType, string>> = {
  PICK: '#93c5fd',
  BAN: '#f87171',
  LEAGUE_RUNNING: '#60a5fa',
  GAME_FINISHED: '#4ade80',
  LEAGUE_FINISHED: '#fb923c',
  SEASON_FINISHED: '#38bdf8',
};

function getColorHex(event: TLiveEvent) {
  const isDark = $q.dark.isActive;
  if (event.type === 'BAN' && event.data?.skippedBan) {
    return isDark ? '#fbbf24' : '#d97706';
  }
  if (isDark) return darkColorHex[event.type] ?? '#bdbdbd';
  switch (event.type) {
    case 'PICK':
      return '#334155';
    case 'BAN':
      return '#dc2626';
    case 'LEAGUE_RUNNING':
      return '#1d4ed8';
    case 'GAME_FINISHED':
      return '#15803d';
    case 'LEAGUE_FINISHED':
      return '#d97706';
    case 'SEASON_FINISHED':
      return '#0284c7';
    default:
      return '#64748b';
  }
}

function getSelectedGameId(event: TLiveEvent): number | null {
  if (event.data?.selectedGameId) {
    return event.data.selectedGameId;
  }
  if (event.id.startsWith('finish-') || event.id.startsWith('pick-')) {
    const parts = event.id.split('-');
    const num = Number(parts[1]);
    return isNaN(num) ? null : num;
  }
  return null;
}

function getEventIcon(event: TLiveEvent) {
  if (event.type === 'BAN' && event.data?.skippedBan) {
    return 'redo';
  }
  switch (event.type) {
    case 'PICK':
      return 'check_circle';
    case 'BAN':
      return 'block';
    case 'LEAGUE_RUNNING':
      return 'sports_esports';
    case 'GAME_FINISHED':
      return 'emoji_events';
    case 'LEAGUE_FINISHED':
      return 'workspace_premium';
    case 'SEASON_FINISHED':
      return 'military_tech';
    default:
      return 'bolt';
  }
}
</script>

<style scoped lang="scss">
.shrink-0 {
  flex-shrink: 0;
}

.live-action-feed--fit {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  min-height: 0;
}

.live-action-feed__content--fit {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  min-height: 0;
}

.live-action-feed__viewport--fit {
  flex: 1 1 auto;
  min-height: 0;
  overflow: hidden;
}

.live-action-feed__viewport--expanded {
  overflow-y: auto;
}

.live-action-feed__entry {
  flex-shrink: 0;
}
</style>
