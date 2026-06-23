import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import PersonaCard from '../components/PersonaCard';
import { listPersonas, deletePersona, letGoPersona } from '../services/api';

export default function List() {
  const navigate = useNavigate();
  const [personas, setPersonas] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(null);
  const [confirmLetGo, setConfirmLetGo] = useState(null);

  const load = async () => {
    try {
      setLoading(true);
      const data = await listPersonas();
      setPersonas(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleDelete = async () => {
    if (!confirmDelete) return;
    try {
      await deletePersona(confirmDelete.id);
      setConfirmDelete(null);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleLetGo = async () => {
    if (!confirmLetGo) return;
    try {
      await letGoPersona(confirmLetGo.id);
      setConfirmLetGo(null);
      load();
    } catch (err) {
      setError(err.message);
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12 text-center text-gray-400">
        加载中...
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 animate-fade-in">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-gray-900">所有前任</h1>
        <span className="text-sm text-gray-400">{personas.length} 个</span>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm">
          {error}
        </div>
      )}

      {personas.length === 0 ? (
        <div className="text-center py-20">
          <div className="text-5xl mb-4">📭</div>
          <p className="text-gray-400 mb-4">还没有创建任何前任 Skill</p>
          <button
            onClick={() => navigate('/create')}
            className="px-5 py-2 bg-primary-500 hover:bg-primary-600 text-white rounded-lg font-medium transition-all"
          >
            创建第一个
          </button>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {personas.map(p => (
            <PersonaCard
              key={p.id}
              persona={p}
              onClick={() => navigate(`/chat/${p.id}`)}
              onDelete={(p) => setConfirmDelete(p)}
              onLetGo={(p) => setConfirmLetGo(p)}
            />
          ))}
        </div>
      )}

      {/* 删除确认弹窗 */}
      {confirmDelete && (
        <Modal onClose={() => setConfirmDelete(null)}>
          <div className="text-center">
            <div className="text-4xl mb-3">⚠️</div>
            <p className="font-semibold text-gray-900 mb-1">确认删除</p>
            <p className="text-sm text-gray-500 mb-4">
              将永久删除「{confirmDelete.name}」及其所有聊天记录。此操作不可撤销。
            </p>
            <div className="flex gap-3 justify-center">
              <button
                onClick={() => setConfirmDelete(null)}
                className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg transition-all"
              >
                取消
              </button>
              <button
                onClick={handleDelete}
                className="px-4 py-2 text-sm bg-red-500 hover:bg-red-600 text-white rounded-lg transition-all"
              >
                确认删除
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* 放下确认弹窗 */}
      {confirmLetGo && (
        <Modal onClose={() => setConfirmLetGo(null)}>
          <div className="text-center">
            <div className="text-4xl mb-3">🕊️</div>
            <p className="font-semibold text-gray-900 mb-1">放下「{confirmLetGo.name}」</p>
            <p className="text-sm text-gray-500 mb-4">
              回忆不会被删除，但将标记为「已放下」。你仍然可以查看，但无法继续对话。
            </p>
            <div className="flex gap-3 justify-center">
              <button
                onClick={() => setConfirmLetGo(null)}
                className="px-4 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg transition-all"
              >
                取消
              </button>
              <button
                onClick={handleLetGo}
                className="px-4 py-2 text-sm bg-amber-500 hover:bg-amber-600 text-white rounded-lg transition-all"
              >
                放下
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}

function Modal({ children, onClose }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm" onClick={onClose}>
      <div className="bg-white rounded-2xl p-6 mx-4 max-w-sm w-full shadow-xl" onClick={e => e.stopPropagation()}>
        {children}
      </div>
    </div>
  );
}
