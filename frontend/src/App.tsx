import { Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { Loading } from './components/ui'
import Adoption from './pages/Adoption'
import Assistant from './pages/Assistant'
import Login from './pages/Login'
import Overview from './pages/Overview'
import Prompts from './pages/Prompts'
import Readiness from './pages/Readiness'
import Training from './pages/Training'
import UseCases from './pages/UseCases'
import { useApp } from './state'

export default function App() {
  const { me, ready } = useApp()
  if (!ready) return <Loading />
  if (!me) return <Login />
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Overview />} />
        <Route path="/readiness" element={<Readiness />} />
        <Route path="/use-cases" element={<UseCases />} />
        <Route path="/training" element={<Training />} />
        <Route path="/prompts" element={<Prompts />} />
        <Route path="/adoption" element={<Adoption />} />
        <Route path="/assistant" element={<Assistant />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  )
}
