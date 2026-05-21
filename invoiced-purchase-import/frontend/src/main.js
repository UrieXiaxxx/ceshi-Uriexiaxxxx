import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import ImportView from './views/Import.vue'
import PreviewView from './views/Preview.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'import', component: ImportView },
    { path: '/preview', name: 'preview', component: PreviewView }
  ]
})

const app = createApp(App)
app.use(router)
app.use(ElementPlus)
app.mount('#app')