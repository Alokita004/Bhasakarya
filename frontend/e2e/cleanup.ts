export default async function cleanup() {
  const database = process.env.BK_E2E_DATABASE ?? ''
  if (!/^test-p007-[0-9a-f]{16}$/.test(database)) throw new Error('Invalid isolated test database name.')
  const address = 'http://127.0.0.1:8080/emulator/v1/projects/demo-bhashakarya/databases/'
  const response = await fetch(address+database+'/documents',{
    method:'DELETE',
    signal:AbortSignal.timeout(10_000),
  })
  if (!response.ok) throw new Error('Could not clear the isolated browser test documents.')
}
