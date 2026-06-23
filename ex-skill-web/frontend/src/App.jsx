import { Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import Create from './pages/Create';
import List from './pages/List';
import Chat from './pages/Chat';
import LetGo from './pages/LetGo';
import Intake from './pages/Intake';

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/create" element={<Create />} />
          <Route path="/intake" element={<Intake />} />
          <Route path="/list" element={<List />} />
          <Route path="/chat/:id" element={<Chat />} />
          <Route path="/let-go/:id" element={<LetGo />} />
        </Routes>
      </main>
      <footer className="text-center py-6 text-xs text-gray-300">
        ex-skill — 将回忆蒸馏成 Skill · 不是为了挽回，是为了记住
      </footer>
    </div>
  );
}
