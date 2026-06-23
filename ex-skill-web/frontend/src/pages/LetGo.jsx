import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { getPersona, letGoPersona } from '../services/api';

export default function LetGo() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [persona, setPersona] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);
  const [finalWords, setFinalWords] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      try {
        const data = await getPersona(id);
        setPersona(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    })();
  }, [id]);

  const handleLetGo = async () => {
    setSubmitting(true);
    try {
      const result = await letGoPersona(id);
      setDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-12 text-center text-gray-400">
        加载中...
      </div>
    );
  }

  if (done) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-20 text-center animate-fade-in">
        <div className="text-6xl mb-6">🕊️</div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">
          你放下了 {persona?.name}
        </h2>
        <p className="text-gray-500 mb-2">
          回忆没有被删除，它们只是换了一种方式存在。
        </p>
        <p className="text-gray-400 text-sm mb-8">
          感谢你曾经认真地对待过这段关系。
        </p>
        <Link
          to="/list"
          className="inline-block px-6 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg font-medium transition-all"
        >
          返回列表
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto px-4 py-12 animate-fade-in">
      <div className="bg-white rounded-2xl p-8 border border-gray-100 shadow-sm text-center">
        <div className="text-5xl mb-4">🕊️</div>
        <h1 className="text-2xl font-bold text-gray-900 mb-2">
          放下「{persona?.name}」
        </h1>
        <p className="text-gray-500 mb-6 leading-relaxed">
          这是一场温柔的告别仪式。<br />
          你不会删除任何回忆——它们仍然在这里，只是不再打扰你。
        </p>

        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm">
            {error}
          </div>
        )}

        {/* 回忆快照 */}
        <div className="bg-gray-50 rounded-xl p-4 text-left mb-6">
          <p className="text-xs text-gray-400 mb-2">关于 ta 的记忆快照</p>
          <div className="space-y-1 text-sm text-gray-600">
            {persona?.mbti && <p>🧩 MBTI: {persona.mbti}</p>}
            {persona?.zodiac && <p>⭐ 星座: {persona.zodiac}</p>}
            {persona?.tags?.length > 0 && (
              <p>🏷️ 标签: {persona.tags.join('、')}</p>
            )}
            <p>💬 聊天记录: {persona?.chat_count || 0} 条</p>
            <p>📅 创建于: {persona?.created_at ? new Date(persona.created_at).toLocaleDateString('zh-CN') : '未知'}</p>
          </div>
        </div>

        {/* 最后的留言 */}
        <div className="mb-6">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            有什么最后想说的话？（可选）
          </label>
          <textarea
            value={finalWords}
            onChange={e => setFinalWords(e.target.value)}
            placeholder="写在这里...如果你不想写，也可以直接放下"
            rows={3}
            className="w-full px-3 py-2 border border-gray-200 rounded-lg focus:ring-2 focus:ring-primary-200 focus:border-primary-300 outline-none resize-y text-sm"
          />
        </div>

        <div className="flex gap-3 justify-center">
          <Link
            to={`/chat/${id}`}
            className="px-4 py-2 text-sm text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-lg transition-all"
          >
            再聊一会儿
          </Link>
          <button
            onClick={handleLetGo}
            disabled={submitting}
            className="px-6 py-2 bg-amber-500 hover:bg-amber-600 disabled:bg-amber-300 text-white rounded-lg font-medium transition-all"
          >
            {submitting ? '处理中...' : '放下了'}
          </button>
        </div>
      </div>
    </div>
  );
}
