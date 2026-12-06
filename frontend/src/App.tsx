import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import NewInspection from './pages/NewInspection';
import History from './pages/History';
import InspectionDetail from './pages/InspectionDetail';
import References from './pages/References';
import Settings from './pages/Settings';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/new" element={<NewInspection />} />
          <Route path="/history" element={<History />} />
          <Route path="/inspections/:id" element={<InspectionDetail />} />
          <Route path="/references" element={<References />} />
          <Route path="/settings" element={<Settings />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
