<template>
  <div>
    <KennerSelect
      v-model="selectedGameIds"
      :options="filteredOptions"
      label="Add platform variant"
      option-label="label"
      option-value="id"
      multiple
      use-input
      hide-selected
      emit-value
      map-options
      clearable
      @filter="filterOptions"
    >
      <template #no-option>
        <q-item>
          <q-item-section class="text-grey">No games found</q-item-section>
        </q-item>
      </template>
    </KennerSelect>

    <div v-if="selectedOptions.length > 0" class="q-mt-md">
      <div class="text-caption text-grey-7 q-mb-xs text-weight-bold">
        Selected platform variants:
      </div>
      <q-list bordered separator class="rounded-borders bg-white shadow-1">
        <q-item
          v-for="opt in selectedOptions"
          :key="opt.id"
          class="q-py-sm"
          dense
        >
          <q-item-section avatar>
            <q-icon name="sports_esports" color="primary" size="xs" />
          </q-item-section>
          <q-item-section>
            <q-item-label class="text-weight-medium">{{
              opt.label
            }}</q-item-label>
          </q-item-section>
          <q-item-section side>
            <q-btn
              flat
              round
              dense
              icon="delete"
              color="negative"
              size="sm"
              @click="removeGame(opt.id)"
            >
              <KennerTooltip>Remove variant</KennerTooltip>
            </q-btn>
          </q-item-section>
        </q-item>
      </q-list>
    </div>

    <div class="text-caption text-grey-7 q-mt-sm">
      Connect different platform versions of the same game. Linking
      two games to a third does not link them to each other.
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import KennerSelect from 'components/base/KennerSelect.vue';
import KennerTooltip from 'components/base/KennerTooltip.vue';
import { getRelatedGameOptions } from 'src/composables/relatedGames';
import type { TGameDto, TPlatform } from 'src/types';

const selectedGameIds = defineModel<number[]>({ default: () => [] });

const props = defineProps<{
  games: TGameDto[];
  platforms: TPlatform[];
  currentGameId?: number;
}>();

const searchText = ref('');
const allOptions = computed(() =>
  getRelatedGameOptions(props.games, props.platforms, props.currentGameId)
);

const selectedOptions = computed(() => {
  const selectedIds = new Set(selectedGameIds.value);
  return allOptions.value.filter((option) => selectedIds.has(option.id));
});

const filteredOptions = computed(() => {
  const selectedIds = new Set(selectedGameIds.value);
  const matchingOptions = getRelatedGameOptions(
    props.games,
    props.platforms,
    props.currentGameId,
    searchText.value
  );
  
  // Return options that are NOT already selected
  return matchingOptions.filter(opt => !selectedIds.has(opt.id));
});

function removeGame(id: number) {
  selectedGameIds.value = selectedGameIds.value.filter((itemId) => itemId !== id);
}

function filterOptions(value: string, update: (callback: () => void) => void) {
  update(() => {
    searchText.value = value;
  });
}
</script>
