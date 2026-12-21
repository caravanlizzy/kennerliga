<template>
  <div class="season-champion-placements">
    <div class="placements-list column q-gutter-y-xs">
      <div
        v-if="remainingPlacements === null"
        class="text-caption text-grey-6"
      >
        Standings are unavailable.
      </div>
      <div
        v-else-if="remainingPlacements.length === 0"
        class="text-caption text-grey-6"
      >
        No other positions recorded.
      </div>
      <template v-else>
        <div
          v-for="placement in remainingPlacements"
          :key="placement.player.player_profile_id"
          class="placement-row row items-center no-wrap q-gutter-x-xs"
        >
          <span class="placement-rank text-caption text-grey-7">
            {{ placement.position }}.
          </span>
          <UserAvatar
            :display-username="
              placement.player.profile_name || placement.player.username || ''
            "
            :navigation-name="placement.player.username || undefined"
            :shape="placement.player.avatar_shape"
            :color="placement.player.avatar_color"
            size="20px"
          />
          <span class="placement-name ellipsis text-caption">
            {{ placement.player.profile_name || placement.player.username }}
          </span>
          <q-badge
            v-if="placement.player.unresolved_tie_group"
            color="orange-2"
            text-color="orange-10"
            label="Unresolved tie"
            class="placement-tie"
          />
          <span class="placement-points text-caption text-grey-7">
            {{ formatPoints(placement.player.total_league_points) }} pts
          </span>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { TFullStandingsRow } from 'src/types';
import UserAvatar from 'components/ui/UserAvatar.vue';
import { useUserProfileDisplay } from 'src/composables/userProfileDisplay';

type TSeasonChampionPlacement = {
  position: number;
  player: TFullStandingsRow;
};

const props = defineProps<{
  championProfileId: number;
  standings?: TFullStandingsRow[];
}>();

const { formatPoints } = useUserProfileDisplay();
const remainingPlacements = computed(() =>
  getRemainingPlacements(props.standings, props.championProfileId)
);

function getRemainingPlacements(
  standings: TFullStandingsRow[] | undefined,
  championProfileId: number
): TSeasonChampionPlacement[] | null {
  if (!standings?.length) return null;

  const championIndex = standings.findIndex(
    (row) => row.player_profile_id === championProfileId
  );
  if (championIndex === -1) return null;

  return standings.slice(championIndex + 1).map((player, index) => ({
    position: championIndex + index + 2,
    player,
  }));
}
</script>

<style scoped>
.season-champion-placements {
  min-width: 0;
}
.placements-list {
  padding: 4px 6px;
  border: 1px solid var(--kenner-border-color);
  border-radius: 6px;
  background: var(--kenner-surface-subtle);
}
.placement-row {
  min-width: 0;
}
.placement-rank {
  width: 18px;
  flex: 0 0 18px;
  text-align: right;
}
.placement-name {
  min-width: 0;
  flex: 1;
}
.placement-points {
  flex-shrink: 0;
}
.placement-tie {
  flex-shrink: 0;
  font-size: 0.62rem;
}
</style>