<template>
  <q-page class="q-pa-none user-detail-page">
    <!-- User Profile Hero Section -->
    <UserHero
      v-if="user"
      :user="user"
      :league-stats="leagueStats"
      :game-stats-count="gameStats.length"
      :loading="loadingStats"
    />
    <div
      v-else-if="loadingUser"
      class="profile-hero-skeleton bg-primary q-pa-md"
    >
      <div
        class="max-width-container q-mx-auto row items-center q-col-gutter-md"
      >
        <div class="col-12 col-md-auto flex justify-center">
          <q-skeleton type="QAvatar" size="100px" />
        </div>
        <div class="col-12 col-md column items-center items-md-start">
          <q-skeleton type="text" width="200px" height="40px" />
          <q-skeleton type="text" width="150px" height="24px" class="q-mt-sm" />
        </div>
      </div>
    </div>

    <div
      v-if="loadingUser && !user"
      class="q-px-md q-py-lg max-width-container q-mx-auto"
    >
      <div class="row q-col-gutter-lg">
        <div class="col-12 col-md-4">
          <q-skeleton
            type="rect"
            height="200px"
            class="q-mb-lg rounded-borders"
          />
          <q-skeleton type="rect" height="300px" class="rounded-borders" />
        </div>
        <div class="col-12 col-md-8">
          <q-skeleton
            type="rect"
            height="48px"
            class="q-mb-lg rounded-borders"
          />
          <div class="row q-col-gutter-md">
            <div v-for="i in 6" :key="i" class="col-12 col-sm-6 col-md-4">
              <q-skeleton type="rect" height="100px" class="rounded-borders" />
            </div>
          </div>
        </div>
      </div>
    </div>

    <div
      v-else-if="user"
      class="max-width-container q-mx-auto"
      :class="isMobile ? 'q-px-sm q-py-sm' : 'q-px-md q-py-lg'"
    >
      <div
        class="row"
        :class="isMobile ? 'q-col-gutter-sm' : 'q-col-gutter-lg'"
      >
        <!-- Left Column: User Summary & Actions -->
        <div class="col-12 col-md-4">
          <div class="sticky-top">
            <!-- Overall Performance Summary -->
            <div v-if="loadingStats" :class="isMobile ? 'q-mb-sm' : 'q-mb-lg'">
              <q-skeleton type="rect" height="350px" class="rounded-borders" />
            </div>
            <UserPerformance
              v-else
              :class="isMobile ? 'q-mb-sm' : 'q-mb-lg'"
              :overall-stats="overallStats"
              :elo="eloData"
            />

            <!-- User Settings for logged-in user -->
            <UserSettingsCard v-if="isMe" />
          </div>
        </div>

        <!-- Right Column: Tabs for detailed view & Settings -->
        <div class="col-12 col-md-8">
          <q-tabs
            v-model="tab"
            dense
            class="text-grey-7 surface-card user-profile-tabs"
            :class="isMobile ? 'q-mb-sm' : 'q-mb-lg'"
            active-color="primary"
            indicator-color="primary"
            align="justify"
            narrow-indicator
          >
            <q-tab name="games" icon="sports_esports" label="Games" />
            <q-tab name="matches" icon="sports_kabaddi" label="Matches" />
            <q-tab name="picks" icon="push_pin" label="Picks" />
            <q-tab name="seasons" icon="emoji_events" label="Seasons" />
          </q-tabs>

          <q-tab-panels v-model="tab" animated class="bg-transparent">
            <!-- Games Tab -->
            <q-tab-panel name="games" class="q-pa-none">
              <div v-if="loadingStats">
                <div class="row q-col-gutter-md">
                  <div v-for="i in 6" :key="i" class="col-12 col-sm-6 col-md-4">
                    <q-skeleton
                      type="rect"
                      height="150px"
                      class="rounded-borders"
                    />
                  </div>
                </div>
              </div>
              <UserGamesTab
                v-else
                v-model:game-search="gameSearch"
                :top-games="topGames"
                :records="records"
                :filtered-game-stats="filteredGameStats"
                :profile-id="user?.profile?.id || user?.profile_id"
                :profile-name="user?.profile?.name || user?.username"
              />
            </q-tab-panel>

            <!-- Matches Tab -->
            <q-tab-panel name="matches" class="q-pa-none">
              <UserMatchesTab
                :matches="playerMatches"
                :profile-id="user?.profile?.id || user?.profile_id"
                :profile-name="user?.profile?.name || user?.username"
                :loading="loadingMatches"
              />
            </q-tab-panel>

            <!-- Picks Tab -->
            <q-tab-panel name="picks" class="q-pa-none">
              <div v-if="loadingStats">
                <q-skeleton
                  type="rect"
                  height="200px"
                  class="rounded-borders"
                />
              </div>
              <UserPicks
                v-else
                v-model:selected-year="selectedYear"
                :picked-games="pickedGames"
                :max-game-limit="maxGameLimit"
                :available-years="availableYears"
                @update:selected-year="fetchStatistics(user.id)"
              />
            </q-tab-panel>

            <!-- Seasons Tab -->
            <q-tab-panel name="seasons" class="q-pa-none">
              <div v-if="loadingSeasons">
                <q-skeleton
                  v-for="i in 3"
                  :key="i"
                  type="rect"
                  height="80px"
                  class="q-mb-md rounded-borders"
                />
              </div>
              <UserSeasonsTab v-else :user-season-list="userSeasonList" />
            </q-tab-panel>
          </q-tab-panels>
        </div>
      </div>
    </div>

    <div v-else class="flex flex-center q-my-xl text-grey-6">
      <div class="column items-center">
        <q-icon name="person_off" size="64px" class="q-mb-md opacity-20" />
        <div class="text-h6">Player not found</div>
        <KennerButton
          flat
          color="primary"
          label="Go back"
          icon="arrow_back"
          class="q-mt-md"
          @click="router.back()"
        />
      </div>
    </div>
  </q-page>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useUserStore } from 'stores/userStore';
import { fetchUser, fetchUserStatistics } from 'src/services/userService';
import { fetchParticipantsForProfile } from 'src/services/seasonService';
import UserHero from 'components/user/UserHero.vue';
import UserPicks from 'components/user/UserPicks.vue';
import UserPerformance from 'components/user/UserPerformance.vue';
import UserGamesTab from 'components/user/UserGamesTab.vue';
import UserMatchesTab from 'components/user/UserMatchesTab.vue';
import UserSeasonsTab from 'components/user/UserSeasonsTab.vue';
import UserSettingsCard from 'components/user/UserSettingsCard.vue';
import KennerButton from 'components/base/KennerButton.vue';
import { useResponsive } from 'src/composables/responsive';
import { fetchSelectedGames } from 'src/services/gameService';
import type {
  TUserDto,
  TSeasonParticipantDto,
  TSeasonDto,
  TPlayerGameStat,
  TPlayerPickedGame,
  TPlayerGameRecord,
  TUserEloData,
  TSelectedGameDto,
} from 'src/types';

const { isMobile } = useResponsive();
const route = useRoute();
const router = useRouter();
const userStore = useUserStore();
const loadingUser = ref(true);
const loadingStats = ref(true);
const loadingSeasons = ref(true);
const loadingMatches = ref(true);
const user = ref<TUserDto | null>(null);

const isMe = computed(() => {
  return userStore.username === user.value?.username;
});
const userSeasonList = ref<
  (TSeasonParticipantDto & { season_details?: TSeasonDto })[]
>([]);
const gameSearch = ref('');
const tab = ref('games');

const leagueStats = ref({
  totalLeagues: 0,
});
const overallStats = ref({
  total_games: 0,
  wins: 0,
  podiums: 0,
  avg_pos: 0,
  positions: {} as Record<number, number>,
});
const eloData = ref<TUserEloData | undefined>(undefined);
const gameStats = ref<TPlayerGameStat[]>([]);
const playerMatches = ref<TSelectedGameDto[]>([]);
const topGames = ref<TPlayerGameStat[]>([]);
const records = ref<TPlayerGameRecord[]>([]);
const pickedGames = ref<TPlayerPickedGame[]>([]);
const maxGameLimit = ref(2);
const selectedYear = ref<number | string>(new Date().getFullYear());
const availableYears = ref<number[]>([new Date().getFullYear()]);

async function load() {
  loadingUser.value = true;
  loadingStats.value = true;
  loadingSeasons.value = true;
  loadingMatches.value = true;
  user.value = null;
  userSeasonList.value = [];
  playerMatches.value = [];

  const username = String(route.params.username || '');
  try {
    const foundUser = await fetchUser(username);

    if (foundUser) {
      user.value = foundUser;
      loadingUser.value = false;
      const profileId = foundUser.profile?.id || foundUser.profile_id;

      if (profileId) {
        // Trigger background loads
        fetchStatistics(foundUser.id);
        fetchSeasonParticipation(profileId);
        fetchPlayerMatches(profileId);
      } else {
        loadingStats.value = false;
        loadingSeasons.value = false;
        loadingMatches.value = false;
      }
    } else {
      loadingUser.value = false;
      loadingStats.value = false;
      loadingSeasons.value = false;
      loadingMatches.value = false;
    }
  } catch (err) {
    console.error('Failed to load user details:', err);
    loadingUser.value = false;
    loadingStats.value = false;
    loadingSeasons.value = false;
    loadingMatches.value = false;
  }
}

async function fetchStatistics(userId: number) {
  loadingStats.value = true;
  try {
    const data = await fetchUserStatistics(userId, {
      year: selectedYear.value,
    });
    leagueStats.value = data.league_stats;
    overallStats.value = data.overall_stats;
    eloData.value = data.elo;
    if (user.value && data.elo) {
      user.value.elo_rating = data.elo.rating;
      user.value.elo_rank = data.elo.rank;
    }
    gameStats.value = data.game_stats;
    topGames.value = data.top_games || [];
    records.value = data.records || [];
    pickedGames.value = data.picked_games || [];
    maxGameLimit.value = data.max_game_limit || 2;
    availableYears.value = data.available_years || [new Date().getFullYear()];
  } catch (err) {
    console.error('Failed to load statistics:', err);
  } finally {
    loadingStats.value = false;
  }
}

async function fetchSeasonParticipation(profileId: number) {
  loadingSeasons.value = true;
  try {
    userSeasonList.value = await fetchParticipantsForProfile(profileId);
  } catch (err) {
    console.error('Failed to load season participation:', err);
  } finally {
    loadingSeasons.value = false;
  }
}

async function fetchPlayerMatches(profileId: number) {
  loadingMatches.value = true;
  try {
    playerMatches.value = await fetchSelectedGames({
      has_results: true,
      participant_profile: profileId,
    });
  } catch (err) {
    console.error('Failed to load player matches:', err);
  } finally {
    loadingMatches.value = false;
  }
}

const filteredGameStats = computed(() => {
  if (!gameSearch.value) return gameStats.value;
  const search = gameSearch.value.toLowerCase();
  return gameStats.value.filter((g) => g.name.toLowerCase().includes(search));
});

onMounted(load);
</script>

<style scoped lang="scss">
/* ---- Theme tokens (light defaults) ---- */
.user-detail-page {
  --page-bg: var(--kenner-bg-page-accent);
  --surface-bg: var(--kenner-card-bg);
  --surface-header-bg: var(--kenner-surface-subtle);
  --surface-header-text: rgba(15, 23, 42, 0.7);
  --surface-border: rgba(15, 23, 42, 0.12);
  --surface-border-strong: rgba(15, 23, 42, 0.2);
  --surface-shadow: 0 1px 3px rgba(0, 0, 0, 0.05), 0 1px 2px rgba(0, 0, 0, 0.03);
  --stat-tile-bg: var(--kenner-surface-subtle);
  --text-heading: var(--kenner-text-color);
  --divider: rgba(15, 23, 42, 0.08);

  .body--dark & {
    --surface-header-text: rgba(241, 245, 249, 0.7);
    --surface-border: var(--kenner-border-strong);
    --surface-border-strong: rgba(255, 255, 255, 0.24);
    --divider: var(--kenner-border-color);
  }

  background: var(--page-bg);
  min-height: 100vh;
}

.profile-hero-skeleton {
  min-height: 160px;
  background: linear-gradient(135deg, var(--q-primary) 0%, #1e293b 100%);
}

/* ---- Shared surface utilities ---- */
.sticky-top {
  @media (min-width: 1024px) {
    position: sticky;
    top: 24px;
    z-index: 10;
  }
}

.surface-card {
  background: var(--surface-bg) !important;
  border: 1px solid var(--surface-border) !important;
  border-radius: 12px;
  box-shadow: var(--surface-shadow);
}

.surface-card-header {
  background: var(--surface-header-bg);
  color: var(--surface-header-text);
  border-bottom: 1px solid var(--divider);
}

.stat-tile {
  background: var(--stat-tile-bg);
  border: 1px solid var(--surface-border) !important;
  border-radius: 12px;
}

@media (max-width: 599px) {
  .profile-hero-skeleton {
    padding: 16px 16px !important;
    min-height: 140px;
  }
}

.max-width-container {
  max-width: var(--kenner-max-width);
}

.empty-state {
  border: 1px dashed var(--surface-border-strong);
}

.z-index-1 {
  z-index: 1;
}
.z-index-2 {
  z-index: 2;
}
</style>
