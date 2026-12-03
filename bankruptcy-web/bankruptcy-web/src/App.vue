<script setup lang="ts">
import { computed, watch } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import type { View } from './types'
import AppNavigation from './components/AppNavigation.vue'
import AppIcon from './components/ui/AppIcon.vue'
import { provideModelCatalog } from './composables/useModelCatalog'
import { navigationBusy } from './composables/useNavigationLock'
import { toasts, dismiss } from './composables/useToast'
const { catalog, connecting, connectionError, connect } = provideModelCatalog()
const route = useRoute()
const router = useRouter()
const view = computed(() => route.name as View)
const section = computed<View>(() => view.value === 'analysis' ? 'history' : view.value)
const title = computed(() => ({
  home: 'Kezdőlap', risk: 'Csődkockázat vizsgálata', cost: 'Következő évi költségarány', models: 'Modellek és mérések',
  history: 'Elemzések és vállalatok', analysis: 'Mentett elemzés',
}[view.value] ?? 'Vállalati elemző'))
const status = computed(() => connecting.value ? 'Kapcsolódás…' : connectionError.value ? 'Az API nem érhető el'
  : catalog.value.length ? `API csatlakoztatva · ${catalog.value.length} modell` : 'Nincs betöltött modell')
watch(title, value => { document.title = `${value} · Vállalati elemző` }, { immediate: true })
</script>

<template>
  <a class="skip-link" href="#main-content">Ugrás a tartalomra</a>
  <div class="app-layout">
    <aside class="sidebar">
      <RouterLink :to="{ name: 'home' }" class="brand" :class="{ disabled: navigationBusy }" @click="navigationBusy && $event.preventDefault()">
        <span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 32 32" fill="none"><path d="M6 25V17M16 25V7M26 25V12" stroke="currentColor" stroke-width="4" stroke-linecap="round"/><path d="M4 29H28" stroke="currentColor" stroke-width="2"/></svg></span>
        <span>Vállalati elemző<small>Pénzügyi döntéstámogatás</small></span>
      </RouterLink>
      <AppNavigation :view="section" :disabled="navigationBusy" @select="router.push({ name: $event })" />
      <div class="sidebar-footer">
        <span class="connection-status" :class="{ offline: connectionError, waiting: connecting }" role="status"><i aria-hidden="true"></i>{{ status }}</span>
        <p>Helyi feldolgozás. A fájl és az eredmény csak mentéskor kerül a Python-projekt analyses mappájába.</p>
      </div>
    </aside>
    <main id="main-content" tabindex="-1">
      <header class="page-header"><h1>{{ title }}</h1></header>
      <div v-if="connectionError" class="notice error" role="alert">
        <AppIcon name="alert" />
        <div><strong>{{ connectionError }}</strong><br>Indítás: <code>scripts/14_web_api.py</code> a bankruptcy-dss projektben, utána válaszd az Újracsatlakozás gombot.</div>
        <button :disabled="connecting" @click="connect"><AppIcon name="refresh" />Újracsatlakozás</button>
      </div>
      <RouterView />
    </main>
  </div>
  <div class="toast-host" aria-live="polite">
    <div v-for="toast in toasts" :key="toast.id" :class="['toast', toast.kind]">
      <AppIcon :name="toast.kind === 'error' ? 'alert' : toast.kind === 'info' ? 'info' : 'check'" />
      <span>{{ toast.text }}</span>
      <button class="icon-button" aria-label="Értesítés bezárása" @click="dismiss(toast.id)"><AppIcon name="close" :size="16" /></button>
    </div>
  </div>
</template>
