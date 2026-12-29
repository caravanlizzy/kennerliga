<template>
  <div
    class="stats-toggle-banner row items-center no-wrap cursor-pointer"
    role="button"
    tabindex="0"
    :aria-expanded="expanded"
    @click="$emit('toggle')"
    @keydown.enter.prevent="$emit('toggle')"
    @keydown.space.prevent="$emit('toggle')"
  >
    <q-icon :name="icon" size="20px" color="primary" />

    <span class="stats-toggle-banner__title">{{ title }}</span>

    <span class="stats-toggle-banner__action text-primary">
      {{ expanded ? 'Hide' : 'Show' }}
    </span>
    <q-icon
      name="keyboard_arrow_down"
      size="20px"
      color="primary"
      class="stats-toggle-banner__chevron"
      :class="{ 'stats-toggle-banner__chevron--expanded': expanded }"
    />
  </div>
</template>

<script setup lang="ts">
defineProps<{
  title: string;
  icon: string;
  expanded: boolean;
}>();

defineEmits<{
  (event: 'toggle'): void;
}>();
</script>

<style scoped>
.stats-toggle-banner {
  width: 100%;
  gap: 12px;
  padding: 10px 20px;
  background: var(--kenner-bg-glass-card);
  border: 1px solid var(--kenner-border-color);
  border-radius: 16px;
  transition: background-color 150ms ease, border-color 150ms ease;
}

.stats-toggle-banner:hover {
  background-color: rgba(99, 102, 241, 0.06);
  border-color: var(--q-primary);
}

.stats-toggle-banner:focus-visible {
  outline: 2px solid var(--q-primary);
  outline-offset: 2px;
}

.stats-toggle-banner__title {
  flex: 1;
  min-width: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--kenner-text-color);
  white-space: nowrap;
}

.stats-toggle-banner__action {
  font-size: 12px;
  font-weight: 600;
}

.stats-toggle-banner__chevron {
  margin-left: -8px;
  transition: transform 150ms ease;
}

.stats-toggle-banner__chevron--expanded {
  transform: rotate(180deg);
}
</style>
