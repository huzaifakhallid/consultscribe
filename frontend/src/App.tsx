import { ConsultationList } from './components/ConsultationList'
import { ConsultationPage } from './components/ConsultationPage'
import { Layout } from './components/Layout'
import { NewConsultation } from './components/NewConsultation'
import { useRoute } from './lib/route'

export default function App() {
  const route = useRoute()
  return (
    <Layout>
      {route.page === 'consultation' ? (
        <ConsultationPage key={route.id} id={route.id} />
      ) : (
        <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
          <ConsultationList />
          <NewConsultation />
        </div>
      )}
    </Layout>
  )
}
