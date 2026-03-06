import { Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import Dashboard from './pages/Dashboard';
import Layer1 from './pages/Layer1';
import Layer2 from './pages/Layer2';
import WhatIf from './pages/WhatIf';
import Trains from './pages/Trains';
import Parking from './pages/Parking';
import Operators from './pages/Operators';
import Predictions from './pages/Predictions';

export default function App() {
  return (
    <>
      <Navbar />
      <div className="container">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/layer1" element={<Layer1 />} />
          <Route path="/layer2" element={<Layer2 />} />
          <Route path="/whatif" element={<WhatIf />} />
          <Route path="/trains" element={<Trains />} />
          <Route path="/parking" element={<Parking />} />
          <Route path="/operators" element={<Operators />} />
          <Route path="/predictions" element={<Predictions />} />
        </Routes>
      </div>
    </>
  );
}
