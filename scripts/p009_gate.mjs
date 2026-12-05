import { readFileSync, writeFileSync } from 'node:fs'
import { VoiceActivity } from '../frontend/src/hooks/voiceActivity.ts'

const rows = JSON.parse(readFileSync(new URL('../.tools/p009/audio/manifest.json',import.meta.url),'utf8'))
const results = []
for (const row of rows.filter(item => item.levels)) {
  const activity = new VoiceActivity()
  const quiet = row.levels.slice(0,50)
  for (const level of quiet) activity.observeQuiet(level)
  let falseEpisodes = 0
  let first = null
  let lastFalse = -20
  for (let i = 50; i < row.levels.length; i++) {
    if (activity.detect(row.levels[i],i*20) === undefined) continue
    if (i < row.onset_frame) {
      if (i-lastFalse > 10) falseEpisodes++
      lastFalse = i
    } else if (first == null) first = (i-row.onset_frame)*20
  }
  const { levels:_, ...identifiers } = row
  results.push({ ...identifiers, false_episodes:falseEpisodes, first_detection_ms:first, missed:first==null })
}
writeFileSync(new URL('../evaluation-results/p009/gate.json',import.meta.url),JSON.stringify(results,null,2)+'\n')
console.log(`Measured ${results.length} production detector replays.`)
