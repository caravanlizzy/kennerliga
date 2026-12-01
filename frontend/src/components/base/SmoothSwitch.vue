<template>
  <div
    class="smooth-switch"
    :class="{
      'smooth-switch--active': activeIndex > 0,
      'smooth-switch--hide-labels': hideLabels,
    }"
    role="tablist"
    @click="toggle"
  >
    <div class="smooth-switch__thumb" :style="thumbStyle" />
    <button
      v-for="opt in options"
      :key="String(opt.value)"
      ref="btnRefs"
      type="button"
      role="tab"
      :aria-selected="isActive(opt.value)"
      class="smooth-switch__option"
      :class="{ 'is-active': isActive(opt.value) }"
      @click.stop="select(opt.value)"
    >
      <q-icon
        v-if="opt.icon"
        :name="opt.icon"
        size="14px"
        :class="{ 'q-mr-xs': showLabels }"
      />
      <template v-if="showLabels">{{ opt.label }}</template>
    </button>
  </div>
</template>

<script setup lang="ts" generic="T extends string | number | boolean">
import { computed, nextTick, onMounted, ref, watch } from 'vue';

interface Option {
  label: string;
  value: T;
  icon?: string;
}

const props = withDefaults(
  defineProps<{
    options: Option[];
    hideLabels?: boolean;
  }>(),
  {
    hideLabels: false,
  }
);
const model = defineModel<T>({ required: true });

const btnRefs = ref<HTMLButtonElement[]>([]);
const thumbStyle = ref<Record<string, string>>({ opacity: '0' });

const activeIndex = computed(() =>
  props.options.findIndex((o) => o.value === model.value)
);

const showLabels = computed(() => !props.hideLabels);

function isActive(v: T) {
  return model.value === v;
}

function toggle() {
  if (props.options.length === 2) {
    const nextIndex = (activeIndex.value + 1) % 2;
    model.value = props.options[nextIndex].value;
  }
}

function select(v: T) {
  if (props.options.length === 2) {
    toggle();
  } else {
    model.value = v;
  }
}

function updateThumb() {
  const idx = activeIndex.value;
  const el = btnRefs.value[idx];
  if (!el) {
    thumbStyle.value = { opacity: '0' };
    return;
  }

  const isRound = !showLabels.value;

  thumbStyle.value = {
    transform: `translateX(${el.offsetLeft}px)`,
    width: `${el.offsetWidth}px`,
    height: isRound ? `${el.offsetWidth}px` : '18px',
    top: '50%',
    marginTop: isRound ? `-${el.offsetWidth / 2}px` : '-9px',
    borderRadius: isRound ? '50%' : '9px',
    opacity: '1',
  };
}

onMounted(() => {
  void nextTick(updateThumb);
  if (typeof ResizeObserver !== 'undefined') {
    const ro = new ResizeObserver(() => updateThumb());
    btnRefs.value.forEach((b) => b && ro.observe(b));
  }
  window.addEventListener('resize', updateThumb);
});

watch(
  () => [model.value, props.options.length],
  () => nextTick(updateThumb)
);
</script>

<style scoped lang="scss">
.smooth-switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  background: rgba(0, 0, 0, 0.08);
  transition: background-color 200ms ease;
  border-radius: 10px;
  height: 12px;
  padding: 0 2px;
  user-select: none;
  line-height: 1;
  overflow: visible;

  .body--dark & {
    background: rgba(255, 255, 255, 0.12);
  }

  &--active {
    background: rgba(0, 150, 136, 0.3);
  }

  .body--dark &--active {
    background: rgba(0, 150, 136, 0.5);
  }

  &--hide-labels {
    padding: 0;

    .smooth-switch__option {
      width: 22px;
      padding: 0;
    }
  }

  &__thumb {
    position: absolute;
    top: 50%;
    margin-top: -9px;
    height: 18px;
    left: 0;
    border-radius: 9px;
    background: #fff;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);

    .body--dark & {
      background: #fff;
      box-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
    }

    transition: transform 180ms cubic-bezier(0.4, 0, 0.2, 1),
      width 180ms cubic-bezier(0.4, 0, 0.2, 1), opacity 150ms ease;
    z-index: 0;
    will-change: transform, width;
  }

  &__option {
    position: relative;
    z-index: 1;
    appearance: none;
    border: 0;
    background: transparent;
    cursor: pointer;
    padding: 0 10px;
    height: 18px;
    border-radius: 9px;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.2px;
    color: var(--kenner-text-muted);
    white-space: nowrap;
    transition: color 200ms ease;
    display: inline-flex;
    align-items: center;
    justify-content: center;

    &:hover:not(.is-active) {
      color: #374151;

      .body--dark & {
        color: var(--kenner-text-color);
      }
    }

    &.is-active {
      color: #00897b;
    }

    &:focus-visible {
      outline: 2px solid var(--q-primary);
      outline-offset: 2px;
    }
  }
}
</style>
