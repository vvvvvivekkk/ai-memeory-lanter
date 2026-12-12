import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { useEffect } from 'react';
import Home from './pages/Home';
import NewMemory from './pages/NewMemory';
import Session from './pages/Session';
import Weave from './pages/Weave';
import LanternWall from './pages/LanternWall';
import Models from './pages/Models';
import MemoryCard from './pages/MemoryCard';

export default function App() {
  const location = useLocation();
  useEffect(() => { window.scrollTo({ top: 0 }); }, [location.pathname]);
  // keying by path replays the page-enter animation on every navigation
  return (
    <div key={location.pathname} className="page-enter">
    <Routes location={location}>
      <Route path="/" element={<Home />} />
      <Route path="/new" element={<NewMemory />} />
      <Route path="/session/:memoryId" element={<Session />} />
      <Route path="/weave/:memoryId" element={<Weave />} />
      <Route path="/wall" element={<LanternWall />} />
      <Route path="/models" element={<Models />} />
      <Route path="/card/:memoryId" element={<MemoryCard />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </div>
  );
}
