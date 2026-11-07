import { useSession } from './api/hooks'
import { ConsultationList } from './components/ConsultationList'
import { ConsultationPage } from './components/ConsultationPage'
import { Layout } from './components/Layout'
import { Login } from './components/Login'
import { NewConsultation } from './components/NewConsultation'
import { ErrorBox, Loading } from './components/ui'
import { useRoute } from './lib/route'

export default function App() {
  const route = useRoute()
  const session = useSession()
  if (session.isPending) return <Layout><Loading what="the session" /></Layout>
  if (session.isError) return <Layout><ErrorBox title="Cannot start" message={session.error.message} /></Layout>
  if (!session.data.logged_in) return <Layout><Login /></Layout>
  return (
    <Layout>
      {route.page === 'consultation' ? (
        <ConsultationPage key={route.id} id={route.id} />
      ) : (
        <div className="stagger grid items-start gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
          <ConsultationList />
          <NewConsultation />
        </div>
      )}
    </Layout>
  )
}
