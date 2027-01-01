<template>
  <ContentSection
    id="live-action"
    title="Live Action"
    icon="bolt"
    color="info"
    class="col-12 full-height"
    no-margin
  >
    <template #header-extra>
      <KennerButton
        flat
        dense
        size="sm"
        color="info"
        icon="open_in_new"
        label="All"
        :to="{ name: 'live' }"
      />
    </template>
    <LiveActionFeed fit-to-height />
  </ContentSection>
</template>

<script setup lang="ts">
defineOptions({ name: 'HomeLiveActionSection' });
import ContentSection from 'components/base/ContentSection.vue';
import LiveActionFeed from 'components/ui/LiveActionFeed.vue';
import KennerButton from 'components/base/KennerButton.vue';
</script>

<style scoped>
:deep(.section-content) {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

:deep(.live-action-feed--fit) {
  flex: 1 1 auto;
  min-height: 0;
}
</style>
