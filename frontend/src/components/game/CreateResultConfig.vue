<template>
  <div class="q-pa-md">
    <div class="text-subtitle1 text-weight-medium q-mb-md">
      Configure results
    </div>

    <div class="q-mt-lg q-pa-md bg-grey-2 rounded-borders">
      <q-card flat bordered class="rounded-borders">
        <div class="column q-pa-sm">
          <!-- Starting Order -->
          <div class="row items-center justify-between q-pl-sm q-pr-sm">
            <div>
              <div class="text-body2">Starting order</div>
              <div class="text-caption text-grey-7">
                Who starts the first round?
              </div>
            </div>
            <SmoothSwitch
              v-model="hasStartingPlayerOrder"
              :options="[
                { label: 'Off', value: false },
                { label: 'On', value: true }
              ]"
              hide-labels
            />
          </div>

          <q-separator spaced />

          <!-- Points -->
          <div class="row items-center justify-between q-pl-sm q-pr-sm">
            <div>
              <div class="text-body2">Points scoring</div>
              <div class="text-caption text-grey-7">
                Enable victory points / scoring
              </div>
            </div>
            <SmoothSwitch
              v-model="hasPoints"
              :options="[
                { label: 'Off', value: false },
                { label: 'On', value: true }
              ]"
              hide-labels
            />
          </div>

          <!-- Point system -->
          <div class="q-pl-sm q-pr-sm q-mt-xs">
            <div v-if="loadingSystems" class="q-mt-sm">
              <q-skeleton type="QInput" />
            </div>

            <KennerSelect
              v-else
              class="full-width q-mt-sm"
              v-model="startingPointSystem"
              :options="startingPointSystemOptions"
              option-label="code"
              label="Starting point system"
              :disable="!hasPoints"
            />

            <div class="text-caption text-grey-7 q-mt-xs">
              {{ pointsDescription }}
            </div>
          </div>

          <q-separator spaced />

          <!-- Asymmetric -->
          <div class="row items-center justify-between q-pl-sm q-pr-sm">
            <div>
              <div class="text-body2">Asymmetric</div>
              <div class="text-caption text-grey-7">
                Different factions / starting conditions
              </div>
            </div>
            <SmoothSwitch
              v-model="isAsymmetric"
              :options="[
                { label: 'Off', value: false },
                { label: 'On', value: true }
              ]"
              hide-labels
            />
          </div>

          <div v-if="isAsymmetric" class="q-pl-sm q-pr-sm q-mt-sm">
            <div
              v-for="(levelData, index) in factionLevels"
              :key="levelData.id"
              class="q-mb-md"
            >
              <div class="row items-center justify-between q-mb-xs">
                <div class="text-subtitle2">
                  {{ index === 0 ? 'Primary' : 'Secondary' }} Factions (Level
                  {{ index }})
                </div>
                <KennerButton
                  v-if="index > 0"
                  flat
                  dense
                  round
                  icon="delete"
                  color="negative"
                  size="sm"
                  @click="removeFactionLevel(index)"
                >
                  <q-tooltip>Remove level {{ index }}</q-tooltip>
                </KennerButton>
              </div>
              <ListCreator
                :button-label="`Add level ${index} faction`"
                :initial-list="levelData.factions"
                @update-list="(updatedList: string[]) => (levelData.factions = updatedList)"
              />
            </div>

            <div class="row justify-center q-mt-sm">
              <KennerButton
                flat
                dense
                icon="add"
                label="Add faction level"
                color="primary"
                @click="addFactionLevel"
              />
            </div>

            <div
              v-if="!factionLevels.some((l) => l.factions.length)"
              class="text-caption text-grey-7 q-mt-xs"
            >
              No factions added yet.
            </div>
          </div>

          <q-separator spaced />

          <!-- Win Conditions -->
          <div class="q-pl-sm q-pr-sm q-mt-sm">
            <div class="row items-center justify-between q-mb-xs">
              <div>
                <div class="text-body2">Win conditions</div>
                <div class="text-caption text-grey-7">
                  Each win condition carries its own tie-breakers and (for
                  list-based wins) selectable outcomes.
                </div>
              </div>
              <KennerButton
                flat
                dense
                icon="add"
                label="New win condition"
                color="primary"
                @click="addWinCondition"
              />
            </div>

            <div
              v-if="!winConditionsUi.length"
              class="text-caption text-grey-7 q-mt-xs"
            >
              No win conditions defined yet.
            </div>

            <div v-else class="q-mt-sm">
              <q-card
                v-for="(wc, wcIdx) in winConditionsUi"
                :key="wc.id"
                flat
                bordered
                class="q-mb-md q-pa-sm rounded-borders bg-white"
              >
                <!-- WC header -->
                <div class="row items-center q-col-gutter-sm">
                  <div class="col-auto">
                    <div class="column">
                      <KennerButton
                        flat
                        round
                        dense
                        size="xs"
                        icon="keyboard_arrow_up"
                        :disable="wcIdx === 0"
                        @click="moveWinCondition(wcIdx, 'up')"
                      />
                      <KennerButton
                        flat
                        round
                        dense
                        size="xs"
                        icon="keyboard_arrow_down"
                        :disable="wcIdx === winConditionsUi.length - 1"
                        @click="moveWinCondition(wcIdx, 'down')"
                      />
                    </div>
                  </div>

                  <div class="col" v-if="wc.condition_type !== 'POINTS'">
                    <KennerInput
                      v-model="wc.name"
                      label="Win condition name"
                      placeholder="e.g. Most VP, Conquered the capital..."
                    />
                  </div>

                  <div class="col-auto">
                    <SmoothSwitch
                      v-model="wc.condition_type"
                      :options="[
                        { label: 'Points', value: 'POINTS' },
                        { label: 'Outcome', value: 'OPTION' }
                      ]"
                      @update:model-value="(val) => onConditionTypeChange(wc, val)"
                    />
                  </div>

                  <div class="col-auto">
                    <KennerButton
                      flat
                      round
                      dense
                      icon="delete"
                      color="negative"
                      @click="removeWinCondition(wc.id)"
                    />
                  </div>
                </div>

                <!-- Outcomes (only for OPTION type) -->
                <div
                  v-if="wc.condition_type === 'OPTION'"
                  class="q-mt-md q-pl-md"
                >
                  <div class="row items-center justify-between q-mb-xs">
                    <div class="text-subtitle2">Outcomes</div>
                    <KennerButton
                      flat
                      dense
                      icon="add"
                      label="Add outcome"
                      color="primary"
                      size="sm"
                      @click="addWinConditionOption(wc)"
                    />
                  </div>

                  <div
                    v-if="!wc.options.length"
                    class="text-caption text-grey-7 q-mt-xs"
                  >
                    No outcomes defined yet.
                  </div>

                  <div v-else>
                    <div
                      v-for="(opt, optIdx) in wc.options"
                      :key="opt.id"
                      class="row items-center q-col-gutter-sm q-mb-xs"
                    >
                      <div class="col-auto">
                        <div class="column">
                          <KennerButton
                            flat
                            round
                            dense
                            size="xs"
                            icon="keyboard_arrow_up"
                            :disable="optIdx === 0"
                            @click="moveWinConditionOption(wc, optIdx, 'up')"
                          />
                          <KennerButton
                            flat
                            round
                            dense
                            size="xs"
                            icon="keyboard_arrow_down"
                            :disable="optIdx === wc.options.length - 1"
                            @click="moveWinConditionOption(wc, optIdx, 'down')"
                          />
                        </div>
                      </div>
                      <div class="col">
                        <KennerInput
                          v-model="opt.name"
                          label="Outcome name"
                          placeholder="e.g. Built the wonder, Eliminated all rivals..."
                          dense
                        />
                      </div>
                      <div class="col-auto">
                        <KennerButton
                          flat
                          round
                          dense
                          icon="delete"
                          color="negative"
                          @click="removeWinConditionOption(wc, opt.id)"
                        />
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Tie-breakers nested under WC -->
                <div class="q-mt-md q-pl-md">
                  <div class="row items-center justify-between q-mb-xs">
                    <div>
                      <div class="text-subtitle2">Tie-breakers</div>
                      <div class="text-caption text-grey-7">
                        Applied in order (top is checked first) when this win
                        condition produces a tie.
                      </div>
                    </div>
                    <KennerButton
                      flat
                      dense
                      icon="add"
                      label="New tie-breaker"
                      color="primary"
                      size="sm"
                      @click="addTieBreaker(wc)"
                    />
                  </div>

                  <div
                    v-if="!wc.tieBreakers.length"
                    class="text-caption text-grey-7 q-mt-xs"
                  >
                    No tie-breakers defined yet.
                  </div>

                  <div v-else>
                    <div
                      v-for="(tb, tbIdx) in wc.tieBreakers"
                      :key="tb.id"
                      class="q-mb-sm q-pa-sm bg-grey-1 rounded-borders"
                    >
                      <div class="row items-center q-col-gutter-sm">
                        <div class="col-auto">
                          <div class="column">
                            <KennerButton
                              flat
                              round
                              dense
                              size="xs"
                              icon="keyboard_arrow_up"
                              :disable="tbIdx === 0"
                              @click="moveTieBreaker(wc, tbIdx, 'up')"
                            />
                            <KennerButton
                              flat
                              round
                              dense
                              size="xs"
                              icon="keyboard_arrow_down"
                              :disable="tbIdx === wc.tieBreakers.length - 1"
                              @click="moveTieBreaker(wc, tbIdx, 'down')"
                            />
                          </div>
                        </div>
                        <div class="col">
                          <KennerInput
                            v-model="tb.name"
                            label="Tie-breaker name"
                            placeholder="e.g. Most coins, Strength..."
                            dense
                          />
                        </div>
                        <div class="col-auto">
                          <q-checkbox
                            dense
                            v-model="tb.lowerWins"
                            label="Lower wins"
                            color="primary"
                          />
                        </div>
                        <div class="col-auto">
                          <KennerButton
                            flat
                            round
                            dense
                            icon="delete"
                            color="negative"
                            @click="removeTieBreaker(wc, tb.id)"
                          />
                        </div>
                      </div>
                      <div class="text-caption text-grey-7 q-mt-xs q-ml-xl">
                        {{
                          tb.lowerWins
                            ? 'Lower numbers win'
                            : 'Higher numbers win'
                        }}
                      </div>
                    </div>
                  </div>
                </div>
              </q-card>
            </div>
          </div>
        </div>
      </q-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue';
import KennerSelect from 'components/base/KennerSelect.vue';
import KennerInput from 'components/base/KennerInput.vue';
import KennerButton from 'components/base/KennerButton.vue';
import ListCreator from 'components/lists/ListCreator.vue';
import SmoothSwitch from 'components/base/SmoothSwitch.vue';
import { fetchStartingPointSystems } from 'src/services/gameService';
import {
  TFaction,
  TResultConfig,
  TStartingPointSystemDto,
  TTieBreaker,
  TWinCondition,
  TWinConditionOption,
  TWinConditionType,
} from 'src/types';

const props = defineProps<{
  initialConfig?: TResultConfig;
}>();

const emit = defineEmits<{
  (event: 'updateResultConfig', resultConfig: TResultConfig): void;
}>();

type UiTieBreaker = {
  id: string;
  name: string;
  lowerWins: boolean; // checked => lower wins
};

type UiWinConditionOption = {
  id: string;
  name: string;
};

type UiWinCondition = {
  id: string;
  name: string;
  condition_type: TWinConditionType;
  options: UiWinConditionOption[];
  tieBreakers: UiTieBreaker[];
};

function newRef(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    // @ts-expect-error TS lib may not include randomUUID depending on config
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

const isAsymmetric = ref(props.initialConfig?.isAsymmetric ?? false);
const hasStartingPlayerOrder = ref(
  props.initialConfig?.hasStartingPlayerOrder ?? true
);
const hasPoints = ref(props.initialConfig?.hasPoints ?? true);

type UiFactionLevel = {
  id: string;
  factions: string[];
};

const factionLevels = ref<UiFactionLevel[]>([]);

// Initialize from props
if (props.initialConfig?.factions && props.initialConfig.factions.length > 0) {
  const maxLevel = Math.max(
    ...props.initialConfig.factions.map((f) => f.level ?? 0),
    0
  );
  for (let i = 0; i <= maxLevel; i++) {
    factionLevels.value.push({
      id: newRef(),
      factions: props.initialConfig.factions
        .filter((f) => (f.level ?? 0) === i)
        .map((f) => f.name),
    });
  }
} else {
  factionLevels.value = [{ id: newRef(), factions: [] }]; // Start with level 0
}

const winConditionsUi = ref<UiWinCondition[]>(
  (props.initialConfig?.winConditions ?? []).map((wc) => ({
    id: newRef(),
    name: wc.name,
    condition_type: wc.condition_type,
    options: (wc.options ?? []).map((o) => ({ id: newRef(), name: o.name })),
    tieBreakers: (wc.tieBreakers ?? []).map((tb) => ({
      id: newRef(),
      name: tb.name,
      lowerWins: !tb.higher_wins,
    })),
  }))
);

const loadingSystems = ref(true);
const startingPointSystemOptions = ref<TStartingPointSystemDto[]>([]);
const startingPointSystem = ref<TStartingPointSystemDto | null>(null);

try {
  startingPointSystemOptions.value = await fetchStartingPointSystems();

  if (props.initialConfig?.startingPointSystem) {
    startingPointSystem.value =
      startingPointSystemOptions.value.find(
        (s) => s.id === props.initialConfig?.startingPointSystem
      ) ||
      startingPointSystemOptions.value[0] ||
      null;
  } else {
    startingPointSystem.value = startingPointSystemOptions.value[0] || null;
  }
} finally {
  loadingSystems.value = false;
}

const pointsDescription = computed(() => {
  if (!hasPoints.value) return 'Points are disabled.';
  if (!startingPointSystem.value) return 'Select a point system.';
  return (
    startingPointSystem.value.description || 'Selected point system active.'
  );
});

function addWinCondition(): void {
  winConditionsUi.value.push({
    id: newRef(),
    name: '',
    condition_type: 'POINTS',
    options: [],
    tieBreakers: [],
  });
}

function removeWinCondition(id: string): void {
  winConditionsUi.value = winConditionsUi.value.filter((w) => w.id !== id);
}

function moveWinCondition(index: number, direction: 'up' | 'down') {
  const newIndex = direction === 'up' ? index - 1 : index + 1;
  if (newIndex < 0 || newIndex >= winConditionsUi.value.length) return;
  const temp = winConditionsUi.value[index];
  winConditionsUi.value[index] = winConditionsUi.value[newIndex];
  winConditionsUi.value[newIndex] = temp;
}

function onConditionTypeChange(
  wc: UiWinCondition,
  val: TWinConditionType
): void {
  if (val === 'OPTION' && wc.name === 'Points') {
    wc.name = '';
  }
}

function addWinConditionOption(wc: UiWinCondition): void {
  wc.options.push({ id: newRef(), name: '' });
}

function removeWinConditionOption(wc: UiWinCondition, id: string): void {
  wc.options = wc.options.filter((o) => o.id !== id);
}

function moveWinConditionOption(
  wc: UiWinCondition,
  index: number,
  direction: 'up' | 'down'
) {
  const newIndex = direction === 'up' ? index - 1 : index + 1;
  if (newIndex < 0 || newIndex >= wc.options.length) return;
  const temp = wc.options[index];
  wc.options[index] = wc.options[newIndex];
  wc.options[newIndex] = temp;
}

function addTieBreaker(wc: UiWinCondition): void {
  wc.tieBreakers.push({ id: newRef(), name: '', lowerWins: false });
}

function removeTieBreaker(wc: UiWinCondition, id: string): void {
  wc.tieBreakers = wc.tieBreakers.filter((t) => t.id !== id);
}

function moveTieBreaker(
  wc: UiWinCondition,
  index: number,
  direction: 'up' | 'down'
) {
  const newIndex = direction === 'up' ? index - 1 : index + 1;
  if (newIndex < 0 || newIndex >= wc.tieBreakers.length) return;
  const temp = wc.tieBreakers[index];
  wc.tieBreakers[index] = wc.tieBreakers[newIndex];
  wc.tieBreakers[newIndex] = temp;
}

function addFactionLevel(): void {
  factionLevels.value.push({ id: newRef(), factions: [] });
}

function removeFactionLevel(index: number): void {
  if (index > 0) {
    factionLevels.value.splice(index, 1);
  }
}

const factions = computed<TFaction[]>(() => {
  if (!isAsymmetric.value) return [];
  const allFactions: TFaction[] = [];

  factionLevels.value.forEach((levelData, level) => {
    levelData.factions.forEach((name) => {
      allFactions.push({ name, level });
    });
  });

  return allFactions;
});

const winConditions = computed<TWinCondition[]>(() => {
  return winConditionsUi.value.map((wc) => ({
    name: wc.condition_type === 'POINTS' ? 'Points' : wc.name,
    condition_type: wc.condition_type,
    options:
      wc.condition_type === 'OPTION'
        ? wc.options.map<TWinConditionOption>((o) => ({ name: o.name }))
        : [],
    tieBreakers: wc.tieBreakers.map<TTieBreaker>((tb) => ({
      name: tb.name,
      higher_wins: !tb.lowerWins,
    })),
  }));
});

const resultConfig = computed<TResultConfig>(() => ({
  isAsymmetric: isAsymmetric.value,
  hasPoints: hasPoints.value,
  startingPointSystem: startingPointSystem.value?.id ?? null,
  hasStartingPlayerOrder: hasStartingPlayerOrder.value,
  factions: factions.value,
  winConditions: winConditions.value,
}));

watch(
  resultConfig,
  (val) => {
    emit('updateResultConfig', val);
  },
  {
    immediate: true,
    deep: true,
  }
);
</script>
