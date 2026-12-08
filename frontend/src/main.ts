import { createApp } from 'vue'
import { initializeAuth } from './stores/auth'
import App from './App.vue'
import router from './router'

import './styles/variables.css'
import './styles/main.css'

async function bootstrap()
{
    await initializeAuth()

    createApp(App)
        .use(router)
        .mount('#app')
}

bootstrap()


// createApp(App)
//     .use(router)
//     .mount('#app')