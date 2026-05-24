import { Routes, Route } from 'react-router-dom'
import { ManagerDashboard } from './pages/ManagerDashboard'
import { ResidentPortal } from './pages/ResidentPortal'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<ManagerDashboard />} />
      <Route path="/resident" element={<ResidentPortal />} />
    </Routes>
  )
}
