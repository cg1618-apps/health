// Frontend: the route table.
//
// There is no route guard and no /edit prefix as in food: health is behind
// Cloudflare Access as a whole, so every page, reading or writing, is the
// owner's.
import { Route, Routes } from 'react-router-dom'

import Layout from './components/layout/Layout'
import Home from './pages/Home'
import NotFound from './pages/NotFound'

export default function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
