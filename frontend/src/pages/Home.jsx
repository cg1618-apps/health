// Frontend: the home page. The app has no modules yet, so it says so - an
// empty state rather than a blank page - and shows whether the server can
// serve, through the same query, loading and error states every later page
// uses.
import { endpoints } from '../api/endpoints'
import { Section } from '../components/ui/primitives'
import { Empty, ErrorNote, Loading } from '../components/ui/states'
import { useApiQuery } from '../hooks/useApi'

function ServerStatus() {
  // retry: false - a 503 is an answer, not a blip to retry through.
  const { data, error, isPending } = useApiQuery(endpoints.health(), null, { retry: false })
  if (isPending) return <Loading>確認伺服器狀態…</Loading>
  if (error) return <ErrorNote>伺服器目前無法服務（{error.status ?? '連線失敗'}）。</ErrorNote>
  return (
    <p role="status" className="text-sm text-ok">
      伺服器正常（{data.status}）。
    </p>
  )
}

export default function Home() {
  return (
    <div className="space-y-8">
      <h1 className="text-3xl font-bold">健康</h1>
      <Empty>這裡還沒有任何功能。身體數據與運動紀錄會在之後加入。</Empty>
      <Section title="狀態">
        <ServerStatus />
      </Section>
    </div>
  )
}
