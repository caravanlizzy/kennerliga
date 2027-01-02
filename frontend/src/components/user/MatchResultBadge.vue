<template>
  <div class="result-badge" :class="positionClass">
    <div class="badge-player">
      <span class="player-name">{{ profileName }}</span>
      <span v-if="isCurrentUser" class="you-label">(you)</span>
    </div>
    <div class="badge-position">{{ positionText }}</div>
    <div v-if="showPoints" class="badge-points">{{ pointsText }}</div>
  </div>
</template>

<script setup lang="ts">
const props = defineProps<{
  result: {
    position: number | null;
    points: number | null;
  };
  profileName: string;
  isCurrentUser: boolean;
}>();

const positionText = computed(() => {
  if (props.result.position === null) return '—';
  if (props.result.position === 1) return '1st';
  if (props.result.position === 2) return '2nd';
  if (props.result.position === 3) return '3rd';
  return '4th+';
});

const positionClass = computed(() => {
  if (props.result.position === 1) return 'badge-gold';
  if (props.result.position === 2) return 'badge-silver';
  if (props.result.position === 3) return 'badge-bronze';
  return 'badge-accent';
});

const pointsText = computed(() => {
  if (props.result.points === null) return '';
  return `${props.result.points} pts`;
});

const showPoints = computed(() => {
  return props.result.points !== null;
});
</script>

<style scoped lang="scss">
.result-badge {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 6px 10px;
  border-radius: 8px;
  font-size: 0.65rem;
  min-width: 80px;
}

.badge-player {
  display: flex;
  align-items: center;
  gap: 4px;
}

.player-name {
  font-weight: 600;
  color: var(--kenner-text-color);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 90px;
}

.you-label {
  font-size: 0.6rem;
  color: var(--kenner-text-muted);
}

.badge-position {
  font-weight: 700;
  font-size: 0.9rem;
  color: var(--kenner-text-color);
}

.badge-points {
  font-weight: 600;
  color: var(--kenner-text-muted);
}

.badge-gold {
  background: var(--kenner-gold-bg);
  border: 1px solid var(--kenner-gold-border);
}

.badge-silver {
  background: var(--kenner-silver-bg);
  border: 1px solid var(--kenner-silver-border);
}

.badge-bronze {
  background: var(--kenner-bronze-bg);
  border: 1px solid var(--kenner-bronze-border);
}

.badge-accent {
  background: var(--kenner-accent-bg);
  border: 1px solid var(--kenner-border-subtle);
}
</style>