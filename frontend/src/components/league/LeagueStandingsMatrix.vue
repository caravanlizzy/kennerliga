<template>
  <div class="standings-matrix-wrapper">
    <!-- Table / states -->
    <div class="overflow-auto">
      <q-table
        v-if="
          standings &&
          (standings.standings.length > 0 ||
            (standings.selected_games && standings.selected_games.length > 0))
        "
        :rows="tableRows"
        :columns="tableColumns"
        row-key="player_profile_id"
        flat
        dense
        hide-pagination
        :pagination="{ rowsPerPage: 0 }"
        class="text-caption"
      >
        <template #no-data>
          <!-- This slot will not be used because of v-if above, but good practice -->
          <div class="hidden"></div>
        </template>
        <template #header="props">
          <q-tr :props="props">
            <q-th
              v-for="col in props.cols"
              :key="col.name"
              :props="props"
              :class="[
                'text-uppercase text-weight-bold text-grey-8',
                col.name === 'profile_name' ? 'text-left' : 'text-center',
                col.name.startsWith('game_') ? 'game-column-heading' : '',
              ]"
              :style="
                col.name.startsWith('game_')
                  ? isMobile
                    ? 'max-width: 68px; white-space: normal; line-height: 1.15; padding: 6px 4px;'
                    : 'min-width: 80px; white-space: normal; line-height: 1.2; padding: 12px 8px;'
                  : isMobile
                  ? 'padding: 6px 8px;'
                  : 'padding: 12px 8px;'
              "
            >
              <div
                v-if="col.name === 'total'"
                class="row items-center justify-end q-gutter-x-xs"
              >
                <q-icon
                  v-if="!isMobile"
                  name="stars"
                  color="primary"
                  size="14px"
                />
                <span class="text-weight-bolder">{{ col.label }}</span>
              </div>
              <div
                v-else-if="col.name.startsWith('game_')"
                class="column items-center relative-position"
                :class="{ 'cursor-pointer': isMobile }"
              >
                <div class="row items-center no-wrap justify-center full-width">
                  <span
                    class="text-center"
                    :class="{ ellipsis: isMobile }"
                    :style="
                      isMobile
                        ? { maxWidth: '56px', display: 'inline-block' }
                        : undefined
                    "
                  >
                    {{ col.label }}
                  </span>
                  <q-icon
                    v-if="!isMobile && col.settings && col.settings.length > 0"
                    name="settings"
                    size="10px"
                    color="grey-4"
                    class="q-ml-xs cursor-pointer hover-settings-icon"
                  >
                    <q-tooltip
                      class="bg-white text-grey-9 shadow-4 q-pa-sm"
                      style="
                        border: 1px solid var(--kenner-border-strong);
                        max-width: 200px;
                      "
                    >
                      <div
                        class="text-weight-bold q-mb-xs text-primary"
                        style="font-size: 0.75rem"
                      >
                        {{ col.gameName || col.label }} Settings
                      </div>
                      <div
                        v-for="s in col.settings"
                        :key="s.name"
                        class="row no-wrap q-gutter-x-sm"
                        style="font-size: 0.7rem; line-height: 1.4"
                      >
                        <span class="text-grey-7">{{ s.name }}:</span>
                        <span class="text-weight-medium">{{ s.value }}</span>
                      </div>
                    </q-tooltip>
                  </q-icon>
                </div>
                <div
                  v-if="col.platformName || col.gameLink"
                  class="text-grey-7 text-weight-medium row items-center no-wrap justify-center"
                  :style="{
                    fontSize: '0.55rem',
                    lineHeight: 1,
                    marginTop: '2px',
                  }"
                >
                  <span
                    v-if="col.platformName"
                    :class="{ ellipsis: isMobile }"
                    :style="isMobile ? { maxWidth: '44px' } : {}"
                  >
                    {{ col.platformName }}
                  </span>
                  <a
                    v-if="col.gameLink"
                    :href="col.gameLink"
                    target="_blank"
                    class="text-primary q-ml-xs decoration-none link-icon-hover"
                    @click.stop
                  >
                    <q-icon name="open_in_new" size="10px" />
                  </a>
                </div>
                <div
                  v-if="!isMobile && col.selectedByName"
                  class="text-grey-6"
                  :class="{ ellipsis: isMobile }"
                  :style="{
                    fontSize: '0.6rem',
                    fontWeight: 'normal',
                    marginTop: '2px',
                    ...(isMobile ? { maxWidth: '56px' } : {}),
                  }"
                >
                  <span class="text-grey-5">by </span>{{ col.selectedByName }}
                </div>

                <!-- Closable details & settings popup for mobile -->
                <q-menu
                  v-if="isMobile"
                  anchor="bottom middle"
                  self="top middle"
                  :offset="[0, 6]"
                  class="bg-white text-grey-9 shadow-6 q-pa-sm rounded-borders"
                  style="
                    border: 1px solid var(--kenner-border-strong);
                    min-width: 190px;
                    max-width: 260px;
                  "
                >
                  <div class="row items-start justify-between no-wrap q-mb-xs">
                    <div
                      class="text-weight-bold text-primary q-pr-xs"
                      style="
                        font-size: 0.8rem;
                        line-height: 1.25;
                        word-break: break-word;
                      "
                    >
                      {{ col.gameName || col.label }}
                    </div>
                    <KennerButton
                      flat
                      round
                      dense
                      size="xs"
                      icon="close"
                      color="grey-6"
                      v-close-popup
                      class="q-ml-xs"
                    />
                  </div>

                  <div
                    v-if="col.platformName || col.gameLink || col.selectedByName"
                    class="q-mb-xs text-caption text-grey-7"
                    style="font-size: 0.7rem; line-height: 1.3"
                  >
                    <div v-if="col.platformName">
                      <span class="text-grey-5">Platform:</span>
                      {{ col.platformName }}
                      <a
                        v-if="col.gameLink"
                        :href="col.gameLink"
                        target="_blank"
                        class="text-primary q-ml-xs decoration-none link-icon-hover"
                        @click.stop
                      >
                        <q-icon name="open_in_new" size="12px" />
                      </a>
                    </div>
                    <div v-else-if="col.gameLink">
                      <span class="text-grey-5">Game Link:</span>
                      <a
                        :href="col.gameLink"
                        target="_blank"
                        class="text-primary q-ml-xs decoration-none link-icon-hover"
                        @click.stop
                      >
                        <q-icon name="open_in_new" size="12px" />
                      </a>
                    </div>
                    <div v-if="col.selectedByName">
                      <span class="text-grey-5">Selected by:</span>
                      {{ col.selectedByName }}
                    </div>
                  </div>

                  <template v-if="col.settings && col.settings.length > 0">
                    <q-separator class="q-my-xs" />
                    <div
                      class="text-weight-bold text-grey-8 q-mb-xs"
                      style="font-size: 0.72rem"
                    >
                      Settings
                    </div>
                    <div
                      v-for="s in col.settings"
                      :key="s.name"
                      class="row no-wrap justify-between q-py-xs"
                      style="
                        font-size: 0.7rem;
                        line-height: 1.3;
                        border-bottom: 1px dashed var(--kenner-border-subtle);
                      "
                    >
                      <span class="text-grey-7 q-pr-sm">{{ s.name }}</span>
                      <span class="text-weight-medium text-right">{{
                        s.value
                      }}</span>
                    </div>
                  </template>
                </q-menu>
              </div>
              <div
                v-else-if="col.name === 'profile_name'"
                class="row items-center"
              >
                <LeagueLevel
                  :level="level"
                  shape
                  size="26px"
                  fontSize="11px"
                  v-if="level"
                />
                <span v-else>{{ col.label }}</span>
              </div>
              <span v-else>{{ col.label }}</span>
            </q-th>
          </q-tr>
        </template>

        <template #body-cell-profile_name="props">
          <q-td
            :props="props"
            class="text-left"
            :class="isMobile ? 'q-py-xs q-px-xs' : 'q-py-sm q-px-md'"
          >
            <div class="row items-center no-wrap">
              <template v-if="props.row.username">
                <div class="row items-center no-wrap q-gutter-x-sm">
                  <UserAvatar
                    :display-username="props.row.username"
                    :subtitle="
                      props.row.profile_name &&
                      props.row.profile_name !== props.row.username
                        ? props.row.profile_name
                        : undefined
                    "
                    :size="isMobile ? '26px' : '28px'"
                    :shape="props.row.avatar_shape"
                    :color="props.row.avatar_color"
                  />
                  <div v-if="!isMobile" class="column">
                    <span
                      class="text-subtitle2 text-weight-bold cursor-pointer username-link"
                      @click="goToPlayer(props.row.username)"
                    >
                      {{ props.row.username }}
                    </span>
                    <span
                      v-if="
                        props.row.profile_name &&
                        props.row.profile_name !== props.row.username
                      "
                      class="text-caption text-grey-6"
                      style="font-size: 0.7rem; line-height: 1"
                    >
                      {{ props.row.profile_name }}
                    </span>
                  </div>
                </div>
              </template>
              <template v-else>
                <div class="row items-center no-wrap q-gutter-x-sm">
                  <UserAvatar
                    :display-username="props.value"
                    :size="isMobile ? '26px' : '28px'"
                    :shape="props.row.avatar_shape"
                    :color="props.row.avatar_color"
                  />
                  <span v-if="!isMobile" class="text-weight-bold">{{
                    props.value
                  }}</span>
                </div>
              </template>

              <!-- League Leader Celebration (First Row - only when season is completed) -->
              <div
                v-if="
                  !isMobile &&
                  props.rowIndex === 0 &&
                  standings?.is_season_completed &&
                  standings?.selected_games &&
                  standings.selected_games.length > 0
                "
                class="leader-crown q-ml-sm"
              >
                <q-icon name="emoji_events" color="amber-8" size="18px" />
                <KennerTooltip>League Winner</KennerTooltip>
              </div>

              <!-- Tie Group Indicator -->
              <template v-if="props.row.unresolved_tie_group">
                <span
                  class="text-orange q-ml-xs cursor-pointer"
                  style="font-size: 1.1rem; line-height: 1"
                >
                  *
                  <KennerTooltip>unresolved tie</KennerTooltip>
                </span>
              </template>
              <template v-else-if="props.row.resolved_tie_reason">
                <span
                  class="text-green q-ml-xs cursor-pointer"
                  style="font-size: 1.1rem; line-height: 1"
                >
                  *
                  <KennerTooltip>{{
                    props.row.resolved_tie_reason
                  }}</KennerTooltip>
                </span>
              </template>
            </div>
          </q-td>
        </template>

        <!-- Total column -->
        <template #body-cell-total="props">
          <q-td :props="props" class="text-right" style="padding: 4px 8px">
            <div
              class="total-lp-pill"
              :class="{
                'total-lp-pill--leader':
                  props.rowIndex === 0 &&
                  standings?.selected_games &&
                  standings.selected_games.length > 0,
              }"
            >
              {{ formatNumber(props.value) }}
            </div>
          </q-td>
        </template>

        <!-- All game columns -->
        <template #body-cell="props">
          <q-td
            v-if="
              props.col.name !== 'profile_name' && props.col.name !== 'total'
            "
            :props="props"
            class="q-px-xs q-py-xs text-center relative-position overflow-hidden"
            style="padding: 4px 6px"
            :class="getRankBgClass(props.value?.rank)"
          >
            <!-- Tie Breaker Info Tooltip -->
            <KennerTooltip v-if="props.value?.decisive_tie_breaker_name">
              Resolved by {{ props.value.decisive_tie_breaker_name }}:
              {{ props.value.tie_breaker_value }}
            </KennerTooltip>

            <div
              v-if="
                props.value &&
                (props.value.display_value != null ||
                  props.value.points != null ||
                  props.value.league_points != null)
              "
              class="column items-center"
              style="line-height: 1.1"
            >
              <div
                v-if="
                  props.value.display_value != null ||
                  props.value.points != null
                "
                class="text-weight-bold row items-baseline"
                style="font-size: 0.9rem"
                :class="{
                  'text-deep-orange-9 text-weight-bolder':
                    props.value?.is_record,
                }"
              >
                <span>{{ displayPointsValue(props.value) }}</span>
                <span
                  v-if="props.col.hasPoints"
                  class="text-weight-medium q-ml-xs"
                  style="font-size: 0.6rem; opacity: 0.7"
                  >VP</span
                >
                <q-icon
                  v-if="props.value?.is_record"
                  name="local_fire_department"
                  color="deep-orange-6"
                  size="14px"
                  class="q-ml-xs cursor-pointer"
                >
                  <KennerTooltip
                    >All-time record score:
                    {{ formatNumber(props.value.points) }} VP</KennerTooltip
                  >
                </q-icon>
              </div>
              <div
                v-if="Number(props.value.league_points) > 0"
                class="score-league-points"
              >
                +{{ formatNumber(props.value.league_points) }} LP
              </div>
            </div>
            <div v-else class="flex flex-center">
              <q-icon name="circle" size="6px" color="grey-4" />
            </div>
          </q-td>
        </template>
      </q-table>

      <!-- Loading state -->
      <LoadingSpinner v-else-if="loading" text="Loading standings..." />

      <!-- Empty state -->
      <div
        v-else-if="
          standings &&
          standings.standings.length === 0 &&
          standings.selected_games.length === 0
        "
        class="column items-center q-pa-xl text-grey-6 bg-grey-1"
      >
        <q-icon name="upcoming" size="40px" class="q-mb-sm opacity-50" />
        <div class="text-subtitle2">No participants yet</div>
        <div class="text-caption">
          The standings will appear here once the season starts.
        </div>
      </div>

      <!-- Unresolved Tie Info (only when the league is fully played) -->
      <div
        v-if="
          leagueId &&
          standings?.all_games_finished &&
          standings?.tie_groups?.some((g) => g.unresolved)
        "
        class="q-mt-md q-mb-md"
      >
        <UnresolvedTieBanner
          :tie-groups="standings.tie_groups"
          @resolve-tie="onResolveTie"
        />
      </div>

      <q-dialog v-model="showResolveDialog" persistent>
        <q-card
          style="
            min-width: 320px;
            max-width: 520px;
            width: 100%;
            border-radius: 16px;
          "
        >
          <q-card-section class="row items-center justify-between q-pb-none">
            <div class="text-subtitle1 text-weight-bold">Resolve Tie Group</div>
            <q-btn icon="close" flat round dense v-close-popup />
          </q-card-section>
          <q-card-section>
            <ResolveTieForm
              v-if="selectedTieGroup && leagueId"
              :league-id="leagueId"
              :group-key="selectedTieGroup.group_key"
              :members="selectedTieGroup.members"
              @on-success="onTieResolved"
            />
          </q-card-section>
        </q-card>
      </q-dialog>

      <!-- Footer Actions -->
      <!--      <div v-if="standings && standings.season_id" class="row justify-end q-mt-md">-->
      <!--        <KennerButton-->
      <!--          flat-->
      <!--          color="primary"-->
      <!--          icon="visibility"-->
      <!--          label="View Season Overview"-->
      <!--          size="sm"-->
      <!--          :to="{ name: 'season-overview', params: { id: standings.season_id } }"-->
      <!--        />-->
      <!--      </div>-->

      <!--      &lt;!&ndash; Error state &ndash;&gt;-->
      <!--      <div-->
      <!--        v-else-if="error"-->
      <!--        class="column items-center q-pa-md bg-standings-table rounded-borders"-->
      <!--      >-->
      <!--        <q-icon name="error_outline" size="24px" color="negative" />-->
      <!--        <span class="q-mt-xs text-negative text-caption">-->
      <!--          Error loading standings-->
      <!--        </span>-->
      <!--        <KennerButton-->
      <!--          outline-->
      <!--          color="dark"-->
      <!--          label="Retry"-->
      <!--          size="sm"-->
      <!--          class="q-mt-sm"-->
      <!--          @click="fetchStandings"-->
      <!--        />-->
      <!--      </div>-->
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import { fetchLeagueFullStandings } from 'src/services/standingsService';
import type { TFullStandings, TGameStandingCell } from 'src/types';
import LoadingSpinner from 'components/base/LoadingSpinner.vue';
import KennerButton from 'components/base/KennerButton.vue';
import UserAvatar from 'components/ui/UserAvatar.vue';
import type { QTableColumn } from 'quasar';
import { useResponsive } from 'src/composables/responsive';
import KennerTooltip from 'components/base/KennerTooltip.vue';
import LeagueLevel from 'components/season/LeagueLevel.vue';
import UnresolvedTieBanner from 'components/league/UnresolvedTieBanner.vue';
import ResolveTieForm from 'components/league/manager/ResolveTieForm.vue';
import { useUpdateStore } from 'stores/updateStore';
import { useUserProfileDisplay } from 'src/composables/userProfileDisplay';
import type { TTieGroup } from 'src/types';

const props = defineProps<{
  leagueId: number;
  prefetchedData?: TFullStandings | null;
  level?: number | string;
}>();

const emit = defineEmits(['resolve-tie', 'updated']);

const { isMobile } = useResponsive();
const router = useRouter();
const { resolveAvatarShape, resolveAvatarColor } = useUserProfileDisplay();

const showResolveDialog = ref(false);
const selectedTieGroup = ref<TTieGroup | null>(null);

const onResolveTie = (group?: TTieGroup) => {
  if (group) {
    selectedTieGroup.value = group;
    showResolveDialog.value = true;
  }
};

const onTieResolved = async () => {
  showResolveDialog.value = false;
  selectedTieGroup.value = null;
  loading.value = true;
  try {
    standings.value = await fetchLeagueFullStandings(props.leagueId);
  } catch (e) {
    console.error('Error fetching standings:', e);
  } finally {
    loading.value = false;
  }
  emit('updated');
};

function goToPlayer(username?: string | null): void {
  if (!username) return;
  router.push({ name: 'user-detail', params: { username } });
}

/**
 * Quasar's column type plus the game metadata this table hangs off each
 * column, so the template can read them without casting through `any`.
 */
type TStandingsColumn = QTableColumn & {
  gameName?: string;
  selectedByName?: string | null;
  platformName?: string | null;
  gameLink?: string | null;
  hasPoints?: boolean;
  settings?: { name: string; value: string }[];
};

const standings = ref<TFullStandings | null>(props.prefetchedData || null);
const loading = ref(!props.prefetchedData);
const error = ref(false);

const fetchStandings = async () => {
  if (props.prefetchedData) return;
  loading.value = true;
  error.value = false;
  try {
    standings.value = await fetchLeagueFullStandings(props.leagueId);
  } catch (e) {
    console.error('Error fetching standings:', e);
    error.value = true;
  } finally {
    loading.value = false;
  }
};

watch(
  () => props.prefetchedData,
  (newVal) => {
    if (newVal) {
      standings.value = newVal;
      loading.value = false;
    }
  },
  { immediate: true }
);

const updateStore = useUpdateStore();
let unsubSeason: (() => void) | null = null;
let unsubLeague: (() => void) | null = null;

const refreshStandings = async () => {
  if (!props.prefetchedData) {
    await fetchStandings();
  }
};

onMounted(() => {
  if (!props.prefetchedData) {
    unsubSeason = updateStore.subscribe('/season/', refreshStandings);
    unsubLeague = updateStore.subscribe('/league/', refreshStandings);
  }
});

onUnmounted(() => {
  if (unsubSeason) unsubSeason();
  if (unsubLeague) unsubLeague();
});

// initial load
if (!props.prefetchedData) {
  fetchStandings();
}

const tableColumns = computed<TStandingsColumn[]>(() => {
  if (!standings.value) return [];

  const cols: TStandingsColumn[] = [
    {
      name: 'profile_name',
      label: '',
      field: 'profile_name',
      align: 'left',
      sortable: false,
    },
  ];

  standings.value.selected_games?.forEach((game) => {
    cols.push({
      name: `game_${game.id}`,
      // 🔹 short name on mobile, full name otherwise
      label:
        isMobile.value && game.game_short_name
          ? game.game_short_name
          : game.game_name,
      field: `game_${game.id}`,
      align: 'center',
      gameName: game.game_name,
      selectedByName: game.selected_by_name,
      platformName: game.platform_name,
      gameLink: game.game_link,
      hasPoints: game.has_points,
      settings: game.settings,
    });
  });

  cols.push({
    name: 'total',
    label: 'LP',
    field: 'total',
    align: 'right',
    sortable: false,
  });

  return cols;
});

const tableRows = computed(() => {
  if (!standings.value) return [];

  return standings.value.standings.map((standing) => {
    const shape = resolveAvatarShape(
      standing.player_profile_id,
      standing.username,
      standing.avatar_shape
    );

    const color = resolveAvatarColor(
      standing.player_profile_id,
      standing.username,
      standing.avatar_color
    );

    const row: Record<string, unknown> = {
      player_profile_id: standing.player_profile_id,
      profile_name: standing.profile_name,
      username: standing.username,
      avatar_shape: shape,
      avatar_color: color,
      total: standing.total_league_points,
      unresolved_tie_group: standing.unresolved_tie_group,
      resolved_tie_reason: (() => {
        const group = standings.value?.tie_groups?.find(
          (g) => g.group_key === standing.unresolved_tie_group
        );
        return group && !group.unresolved
          ? group.resolution?.reason_display
          : undefined;
      })(),
    };

    standings.value.selected_games?.forEach((game) => {
      const gameData = standing.games[game.id.toString()];
      row[`game_${game.id}`] = gameData || null;
    });

    return row;
  });
});

const formatNumber = (value: string | number): string => {
  const num = typeof value === 'string' ? parseFloat(value) : value;
  if ((num as number) === 0) return '0';
  if (!num) return '-';
  return (num as number) % 1 === 0 ? (num as number).toFixed(0) : String(num);
};

function displayPointsValue(gameData: TGameStandingCell | null) {
  if (!gameData) return '-';
  if (gameData.display_value != null) {
    return gameData.display_value;
  }
  if (gameData.display_rank != null) {
    return gameData.display_rank;
  }
  return formatNumber(gameData.points ?? '');
}

function getRankBgClass(rank: number | undefined) {
  if (!rank) return '';
  switch (rank) {
    case 1:
      return 'rank-1';
    case 2:
      return 'rank-2';
    case 3:
      return 'rank-3';
    default:
      return '';
  }
}
</script>

<style scoped lang="scss">
.standings-matrix-wrapper {
  width: 100%;
}

.rank-1 {
  background-color: color-mix(in srgb, #f59e0b 13%, transparent);
}

.rank-2 {
  background-color: color-mix(in srgb, #94a3b8 13%, transparent);
}

.rank-3 {
  background-color: color-mix(in srgb, #b7794b 13%, transparent);
}

.score-league-points {
  margin-top: 2px;
  color: var(--q-grey-7);
  font-size: 0.62rem;
  font-weight: 500;
  line-height: 1;
}

.total-lp-pill {
  display: inline-flex;
  min-width: 28px;
  justify-content: center;
  padding: 3px 8px;
  border-radius: 999px;
  background: color-mix(in srgb, #64748b 10%, transparent);
  font-weight: 700;
  line-height: 1.2;
}

.total-lp-pill--leader {
  background: color-mix(in srgb, var(--q-primary) 16%, transparent);
  color: var(--q-primary);
}

:deep(.q-table__container),
:deep(.q-table__card) {
  background: transparent !important;
  box-shadow: none !important;
  border-radius: 0 !important;
  border: none !important;
}

:deep(.q-table__middle) {
  -webkit-overflow-scrolling: touch;
  touch-action: pan-x pan-y;
  overscroll-behavior-x: contain;
}

:deep(table) {
  border-collapse: separate;
  border-spacing: 0;
}

:deep(th),
:deep(td) {
  border-bottom: 1px solid var(--kenner-border-subtle);
}

:deep(thead th) {
  background-color: color-mix(
    in srgb,
    #64748b 7%,
    var(--kenner-card-bg, #ffffff)
  );
}

:deep(.game-column-heading) {
  color: #64748b;
  font-size: 0.68rem;
  letter-spacing: 0.035em;
}

:deep(tbody tr:last-child td) {
  border-bottom: none;
}

:deep(th:first-child),
:deep(td:first-child) {
  position: sticky;
  left: 0;
  z-index: 2;
  background: var(--kenner-card-bg, #ffffff);
  border-right: 1px solid var(--kenner-border-subtle);
}

:deep(th:first-child) {
  z-index: 3;
}

.body--dark {
  :deep(th:first-child),
  :deep(td:first-child) {
    background: var(--kenner-surface-card, #1e293b);
  }

  :deep(thead th) {
    background-color: color-mix(
      in srgb,
      #ffffff 5%,
      var(--kenner-surface-card, #1e293b)
    );
  }

  :deep(.game-column-heading) {
    color: #94a3b8;
  }

  .rank-1 {
    background-color: color-mix(in srgb, #f59e0b 21%, transparent);
  }

  .rank-2 {
    background-color: color-mix(in srgb, #94a3b8 19%, transparent);
  }

  .rank-3 {
    background-color: color-mix(in srgb, #b7794b 20%, transparent);
  }

  .total-lp-pill {
    background: color-mix(in srgb, #94a3b8 17%, transparent);
  }

  .total-lp-pill--leader {
    background: color-mix(in srgb, #f59e0b 28%, transparent);
    color: #fde68a;
    box-shadow: inset 0 0 0 1px color-mix(in srgb, #f59e0b 45%, transparent);
  }

  .score-league-points {
    color: #94a3b8;
  }
}

.username-link {
  transition: color 0.2s ease;
}
.username-link:hover {
  color: var(--q-primary);
  text-decoration: underline;
}
.hover-settings-icon {
  transition: color 0.2s ease;
}
.hover-settings-icon:hover {
  color: var(--q-primary) !important;
}
.link-icon-hover {
  transition: opacity 0.2s ease;
  opacity: 0.7;
}
.link-icon-hover:hover {
  opacity: 1;
}
.decoration-none {
  text-decoration: none;
}
</style>
