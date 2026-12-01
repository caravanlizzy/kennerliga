<template>
  <ContentSection
    v-if="isMePickingGame && leagueId"
    title="Game Selection"
    color="primary"
    icon="ads_click"
    v-bind="$attrs"
  >
    <GameSelectionView
      :leagueId="leagueId"
      :profileId="myProfileId"
      :memberCount="memberCount"
      @onSuccess="handleSuccess"
    />
  </ContentSection>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { storeToRefs } from 'pinia';
import ContentSection from 'components/base/ContentSection.vue';
import GameSelectionView from 'components/game/selectedGame/GameSelectionView.vue';
import { useMyLeagueStore } from 'src/composables/myLeague';
import { useUpdateStore } from 'stores/updateStore';

const myLeagueStore = useMyLeagueStore();
const updateStore = useUpdateStore();
const { isMePickingGame, myProfileId, leagueId, members } =
  storeToRefs(myLeagueStore);
const { updateLeagueData } = myLeagueStore;

const memberCount = computed(() => (members.value ?? []).length);

async function handleSuccess() {
  await updateLeagueData();
  void updateStore.emit('/league/');
}
</script>

<style scoped lang="scss"></style>
