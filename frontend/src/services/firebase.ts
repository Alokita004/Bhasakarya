import { initializeApp } from 'firebase/app'
import { connectAuthEmulator, getAuth } from 'firebase/auth'
import { config } from './config'

const app = initializeApp(config.firebase)
export const auth = getAuth(app)
if (import.meta.env.MODE !== 'cloud' && config.mode === 'local') {
  connectAuthEmulator(auth, config.authEmulator, { disableWarnings: true })
}
