import { Outlet } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import Navbar from '../components/Navbar';

const MainLayout = () => (
  <div style={{ display: 'flex', minHeight: '100vh', background: '#020617' }}>
    <Sidebar />
    <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0, overflow: 'hidden' }}>
      <Navbar />
      <main style={{ flex: 1, overflowY: 'auto', padding: '28px 28px', background: '#020617' }}>
        <Outlet />
      </main>
    </div>
  </div>
);

export default MainLayout;
