import { initializeApp } from 'firebase/app'
import { connectAuthEmulator, getAuth } from 'firebase/auth'
import { config } from './config'

const app = initializeApp({ projectId: config.projectId, apiKey: 'demo-emulator-key' })
export const auth = getAuth(app)
connectAuthEmulator(auth, config.authEmulator, { disableWarnings: true })
